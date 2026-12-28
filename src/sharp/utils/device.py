"""Device selection and memory helpers shared by the CUDA and Apple Metal backends."""

from __future__ import annotations

import gc
import sys
import time
from contextlib import contextmanager

import torch


METAL_MEMORY_ERRORS = (
    "MPS backend out of memory", "Invalid buffer size",  # PyTorch
    "Insufficient Memory", "[metal::malloc]", "[malloc_or_wait]",  # MLX
)


def default_device() -> torch.device:
    """Return the fastest available device."""
    if torch.cuda.is_available():
        return torch.device("cuda")
    if torch.backends.mps.is_available():
        # Metal shares system memory. PyTorch's default limit is 1.7 times the recommended
        # working set, which swaps heavily before it reports that memory is full.
        torch.mps.set_per_process_memory_fraction(1.0)
        return torch.device("mps")
    return torch.device("cpu")


def can_render(device: torch.device | str | None = None) -> bool:
    """Check that a Gaussian rasterizer exists for the device."""
    return torch.device(device or default_device()).type in {"cuda", "mps"}


def supports_bf16() -> bool:
    """Check for native BF16 inference on the default device."""
    if torch.cuda.is_available():
        return torch.cuda.is_bf16_supported(including_emulation=False)
    return default_device().type == "mps"


def empty_cache() -> None:
    """Return unused cached buffers to the system."""
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    elif torch.backends.mps.is_available():
        # Release tensors held by reference cycles in a failed attempt's traceback.
        gc.collect()
        torch.mps.empty_cache()
        if mx := sys.modules.get("mlx.core"):
            mx.clear_cache()


def synchronize() -> None:
    """Wait for queued GPU work."""
    if torch.cuda.is_available():
        torch.cuda.synchronize()
    elif torch.backends.mps.is_available():
        torch.mps.synchronize()


def memory_status() -> dict[str, float]:
    """Return allocated and reserved GPU memory in MB."""
    if torch.cuda.is_available():
        allocated, reserved = torch.cuda.memory_allocated(), torch.cuda.memory_reserved()
    elif torch.backends.mps.is_available():
        allocated, reserved = (
            torch.mps.current_allocated_memory(), torch.mps.driver_allocated_memory()
        )
        if mx := sys.modules.get("mlx.core"):  # MLX has a separate allocator.
            active = mx.get_active_memory()
            allocated, reserved = allocated + active, reserved + active + mx.get_cache_memory()
    else:
        return {}
    return {
        "gpu_memory_allocated_mb": round(allocated / 1024**2, 2),
        "gpu_memory_reserved_mb": round(reserved / 1024**2, 2),
    }


@contextmanager
def translate_memory_errors():
    """Raise torch.OutOfMemoryError for Metal's untyped allocation failures."""
    try:
        yield
    except torch.OutOfMemoryError:
        raise
    except RuntimeError as exc:
        message = str(exc)
        if any(text in message for text in METAL_MEMORY_ERRORS):
            raise torch.OutOfMemoryError(message) from exc
        raise


class PredictionTimer:
    """Time GPU work, without an extra synchronization on CUDA."""

    def __init__(self) -> None:
        """Create reusable timing events when CUDA is available."""
        self._events = (
            [torch.cuda.Event(enable_timing=True) for _ in range(2)]
            if torch.cuda.is_available() else None
        )
        self._start = self._end = 0.0

    def start(self) -> None:
        """Mark the start of the timed work."""
        if self._events:
            self._events[0].record()
        else:
            synchronize()
            self._start = time.perf_counter()

    def stop(self) -> None:
        """Mark the end of the timed work."""
        if self._events:
            self._events[1].record()
        else:
            synchronize()
            self._end = time.perf_counter()

    def seconds(self) -> float:
        """Read the duration. On CUDA, call this after the results reach the CPU."""
        if self._events:
            return self._events[0].elapsed_time(self._events[1]) / 1000
        return self._end - self._start
