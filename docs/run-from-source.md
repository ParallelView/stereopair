# Run from source

Most people should use the [apps](../README.md#install). Run from source to change the code, use Docker, or set your own options.

## Apple Silicon Mac

SHARP runs natively on Apple GPUs. Docker is not needed, and cannot use the Mac's GPU.

```bash
brew install uv ffmpeg
git clone https://github.com/ParallelView/stereopair.git
cd stereopair
```

```bash
./start_mac.sh
```

Open [Stereopair](http://localhost:8080). The first run creates `.venv` and installs the
dependencies. The first prediction downloads the 2.6 GB model.

- [MLX](https://github.com/ml-explore/mlx) runs the model, including on the M5's GPU neural
  accelerators, and a built-in Metal rasterizer replaces the CUDA-only `gsplat` package.
  Xcode is not required. Without MLX, SHARP falls back to slower PyTorch (MPS).
- VideoToolbox encodes MP4 output in hardware.
- Only this Mac can connect by default. Set `HOST=0.0.0.0` for LAN access, and
  `PORT` to use another port.
- Video decoding, prediction, rendering, and encoding overlap. Keep **Frames per batch** at 1,
  because larger batches do not run faster on a Mac.
- **Standard** and **Mixed precision** run the same 16-bit network on a Mac, so they are equally
  fast. Use **Draft** for the smoothest live view.

Measured on an M5 Pro with 24 GB, for a 1280 × 586 stereo video at default settings:

| Prediction mode | PyTorch (MPS) | MLX |
|-----------------|---------------|-----|
| Standard | 0.2 frames/s | 0.7 frames/s |
| Fewer tiles | 0.8 frames/s | 0.85 frames/s |
| Compact | 3.0 frames/s | 3.9 frames/s |
| Draft | 5.9 frames/s | 12 frames/s |

The command line works too: `.venv/bin/sharp predict -i photo.jpg -o output --render`.
Run the tests with `uv pip install -p .venv -e ".[dev]"` and `.venv/bin/python -m pytest`.

## Docker (NVIDIA)

From the repository root, build and run it on a host with NVIDIA Container
Toolkit configured.

```bash
docker build -t sharp-local:dev .
docker run -d --name sharp-dev --restart unless-stopped \
  --runtime=nvidia -e NVIDIA_VISIBLE_DEVICES=all \
  -p 127.0.0.1:8080:8080 sharp-local:dev
```

Open [Stereopair](http://localhost:8080) or [API docs](http://localhost:8080/docs).
For Compose, run `docker compose up --build -d`. Compose uses the local
image tag and mounts the configured data directory. See [.env.example](../.env.example).

## Settings

| Variable | Default | Description |
| --- | --- | --- |
| `PORT` | 8080 | Server port |
| `HOST` | 0.0.0.0, or 127.0.0.1 with `start_mac.sh` | Address to listen on |
| `OUTPUT_DIR` | `/tmp/sharp/output` | Where results are kept |
| `OUTPUT_RETENTION_SECONDS` | 86400 | How long results are kept |
| `GPU_IDLE_TIMEOUT` | 300 | Seconds before the model leaves memory |
| `MODEL_PATH` | Downloaded from Apple | Use another copy of the model |

## Build the apps

```bash
packaging/build_mac.sh 1.0.0
```

This creates `build/Stereopair-1.0.0-mac.dmg`. The [build workflow](../.github/workflows/build.yml) shows the Windows steps. Both also run in a public fork: open **Actions**, then **Build**, then **Run workflow**.
