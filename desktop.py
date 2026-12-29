"""Desktop launcher: set up on first run, start the local server, and open the browser.

The Mac app contains everything except the model. The Windows installer also leaves out the
NVIDIA libraries, because they are larger than GitHub allows for a release file.
"""

import argparse
import hashlib
import json
import os
import platform
import queue
import shutil
import socket
import ssl
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

NAME = "Stereopair"
ROOT = Path(__file__).resolve().parent
WINDOWS = sys.platform == "win32"
DATA_DIR = (
    Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local")) / NAME if WINDOWS
    else Path.home() / "Library/Application Support" / NAME
)
MODEL_URL = "https://ml-site.cdn-apple.com/models/sharp/sharp_2572gikvuh.pt"
MODEL_SIZE = 2809738232
MODEL_SHA256 = "94211a75198c47f61fca7d739ba08a215418d8d398d48fddf023baccc24f073d"
# PyTorch's own download folder, so that a source install shares the same copy.
MODEL_PATH = Path(
    os.environ.get("TORCH_HOME", Path.home() / ".cache/torch"), "hub/checkpoints",
    MODEL_URL.rsplit("/", 1)[1],
)
RUNTIME_DOWNLOAD_GB = 3.5
RUNTIME_INSTALLED_GB = 7
FIRST_PORT = 8080
# Windows tries IPv6 for "localhost" first, which delays each new connection by two seconds.
HOST_NAME = "127.0.0.1" if WINDOWS else "localhost"


def runtime_dir():
    """Return the folder for the NVIDIA libraries. A new requirements list gets a new folder."""
    requirements = (ROOT / "packaging/requirements-windows.txt").read_bytes()
    wheels = "".join(sorted(path.name for path in (ROOT / "wheels").glob("*.whl")))
    return DATA_DIR / f"runtime-{hashlib.sha256(requirements + wheels.encode()).hexdigest()[:12]}"


def needs_runtime():
    """Check whether the Windows libraries still have to be downloaded."""
    return WINDOWS and not (runtime_dir() / "ready").exists()


def needs_model():
    """Check whether the model still has to be downloaded."""
    return not MODEL_PATH.exists()


def hidden_window():
    """Keep helper programs from opening a console window on Windows."""
    return {"creationflags": subprocess.CREATE_NO_WINDOW} if WINDOWS else {}


def check_computer():
    """Explain a missing graphics card before a long download."""
    if not WINDOWS:
        return
    try:
        subprocess.run(["nvidia-smi", "-L"], check=True, capture_output=True, timeout=30, **hidden_window())
    except (OSError, subprocess.SubprocessError):
        raise RuntimeError(
            f"{NAME} needs an NVIDIA graphics card with a current driver, and Windows did not find one. "
            "If you have one, install the latest driver from nvidia.com and try again."
        ) from None


def check_space(folder, gigabytes):
    """Stop before a download that cannot fit."""
    folder.mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(folder).free / 1e9
    if free < gigabytes:
        raise RuntimeError(f"Setup needs {gigabytes:.0f} GB of free space, and {free:.1f} GB is free.")


def folder_size(folder):
    """Add up the files in a folder that is still changing."""
    total = 0
    for parent, _, names in os.walk(folder):
        for name in names:
            try:
                total += os.path.getsize(os.path.join(parent, name))
            except OSError:
                pass
    return total


def install_runtime(report):
    """Install PyTorch, CUDA, and the renderer next to the app's settings."""
    target = runtime_dir()
    check_space(DATA_DIR, 2 * RUNTIME_INSTALLED_GB)
    staging, cache = DATA_DIR / "runtime-staging", DATA_DIR / "download-cache"
    shutil.rmtree(staging, ignore_errors=True)
    environment = {**os.environ, "UV_CACHE_DIR": str(cache), "UV_HTTP_TIMEOUT": "300", "UV_NO_CONFIG": "1"}
    command = [
        str(ROOT / "bin/uv.exe"), "pip", "install", "--no-deps", "--link-mode", "hardlink",
        "--python", str(Path(sys.base_prefix, "python.exe")), "--target", str(staging),
        "--extra-index-url", "https://download.pytorch.org/whl/cu128",
        "--index-strategy", "unsafe-best-match",
        "-r", str(ROOT / "packaging/requirements-windows.txt"),
        *map(str, (ROOT / "wheels").glob("*.whl")),
    ]
    with open(DATA_DIR / "setup.log", "w", encoding="utf-8") as log:
        process = subprocess.Popen(
            command, env=environment, stdout=log, stderr=subprocess.STDOUT, **hidden_window()
        )
        while process.poll() is None:
            done = folder_size(cache) / 1e9
            # Unpacked size, so this is an estimate.
            report(f"Downloading the NVIDIA libraries ({done:.1f} GB unpacked)",
                   min(0.97, done / RUNTIME_INSTALLED_GB))
            time.sleep(2)
    if process.returncode:
        lines = (DATA_DIR / "setup.log").read_text(encoding="utf-8", errors="replace").splitlines()
        raise RuntimeError("The NVIDIA libraries could not be installed. " + " ".join(lines[-3:])[-400:])
    (staging / "ready").touch()
    staging.replace(target)
    for old in DATA_DIR.glob("runtime-*"):
        if old != target:
            shutil.rmtree(old, ignore_errors=True)
    shutil.rmtree(cache, ignore_errors=True)


def https_context():
    """Use the system's certificates. The bundled Python has none of its own."""
    context = ssl.create_default_context()
    if sys.platform == "darwin" and Path("/etc/ssl/cert.pem").exists():
        context.load_verify_locations("/etc/ssl/cert.pem")
    return context


def download_model(report):
    """Download the model from Apple, continuing an interrupted download."""
    partial = MODEL_PATH.with_suffix(".download")
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    start = partial.stat().st_size if partial.exists() else 0
    check_space(MODEL_PATH.parent, (MODEL_SIZE - start) / 1e9 + 1)
    if start < MODEL_SIZE:
        headers = {"Range": f"bytes={start}-"} if start else {}
        request = urllib.request.Request(MODEL_URL, headers=headers)
        with urllib.request.urlopen(request, timeout=60, context=https_context()) as response:
            resumed = response.status == 206
            done = start if resumed else 0
            with open(partial, "ab" if resumed else "wb") as file:
                while chunk := response.read(1 << 20):
                    file.write(chunk)
                    done += len(chunk)
                    report(f"Downloading Apple's SHARP model ({done / 1e9:.1f} of {MODEL_SIZE / 1e9:.1f} GB)",
                           done / MODEL_SIZE)
    report("Checking the model", None)
    digest = hashlib.sha256()
    with open(partial, "rb") as file:
        while chunk := file.read(1 << 22):
            digest.update(chunk)
    if digest.hexdigest() != MODEL_SHA256:
        if partial.stat().st_size >= MODEL_SIZE:
            partial.unlink()
        raise RuntimeError("The model download was incomplete. Try again to continue it.")
    partial.replace(MODEL_PATH)


def prepare_environment():
    """Point the app at the bundled tools. This must run before it is imported."""
    os.environ["PATH"] = str(ROOT / "bin") + os.pathsep + os.environ.get("PATH", "")
    ffmpeg = ROOT / "bin" / ("ffmpeg.exe" if WINDOWS else "ffmpeg")
    if ffmpeg.exists():
        os.environ["IMAGEIO_FFMPEG_EXE"] = str(ffmpeg)
    os.environ.setdefault("OUTPUT_DIR", str(DATA_DIR / "Results"))
    paths = [ROOT, ROOT / "src"]
    if WINDOWS:
        paths.append(runtime_dir())
    else:
        # Each MLX build targets one macOS version. Version 26 adds the M5's neural accelerators.
        version = "26" if int(platform.mac_ver()[0].split(".")[0]) >= 26 else "15"
        paths.append(ROOT / f"mlx-{version}")
    sys.path[:0] = [str(path) for path in paths if path.exists()]


def start_server():
    """Start the web app on the first free port. Returns the module, server, and address."""
    prepare_environment()
    import app as web

    for port in range(FIRST_PORT, FIRST_PORT + 50):
        with socket.socket() as probe:
            if probe.connect_ex(("127.0.0.1", port)) == 0:
                continue
        try:
            server = web.create_server("127.0.0.1", port)
        except (OSError, SystemExit):
            continue
        threading.Thread(target=server.serve_forever, daemon=True).start()
        (DATA_DIR / "port").write_text(str(port))
        return web, server, f"http://{HOST_NAME}:{port}"
    raise RuntimeError(f"No free port between {FIRST_PORT} and {FIRST_PORT + 49}.")


def running_address():
    """Find a copy of the app that is already running."""
    try:
        port = int((DATA_DIR / "port").read_text())
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=2) as response:
            if json.load(response).get("service") == "sharp":
                return f"http://{HOST_NAME}:{port}"
    except (OSError, ValueError):
        pass
    return None


class Window:
    """A small window that shows setup progress and keeps the server running."""

    def __init__(self):
        """Build the window and decide what setup is needed."""
        import tkinter
        from tkinter import ttk

        self.tk = tkinter.Tk()
        self.tk.title(NAME)
        self.tk.resizable(False, False)
        if WINDOWS and (ROOT / "packaging/icon.ico").exists():
            self.tk.iconbitmap(str(ROOT / "packaging/icon.ico"))
        frame = ttk.Frame(self.tk, padding=24)
        frame.grid()
        size = 11 if WINDOWS else 13
        ttk.Label(frame, text=NAME, font=("TkDefaultFont", size + 9, "bold")).grid(sticky="w")
        self.status = ttk.Label(frame, wraplength=470, width=60, justify="left",
                                font=("TkDefaultFont", size))
        self.status.grid(sticky="w", pady=(8, 14))
        self.bar = ttk.Progressbar(frame, length=470, maximum=1)
        self.bar.grid(sticky="we")
        buttons = ttk.Frame(frame)
        buttons.grid(sticky="e", pady=(18, 0))
        self.license = ttk.Button(buttons, text="Read model license", command=self.show_license)
        self.log = ttk.Button(buttons, text="Show log", command=lambda: open_path(DATA_DIR))
        self.quit_button = ttk.Button(buttons, text="Quit", command=self.quit)
        self.main = ttk.Button(buttons, default="active")
        for column, button in enumerate((self.license, self.log, self.quit_button, self.main)):
            button.grid(row=0, column=column, padx=(8, 0))
        self.tk.protocol("WM_DELETE_WINDOW", self.quit)
        if not WINDOWS:
            self.tk.createcommand("::tk::mac::Quit", self.quit)
            self.tk.createcommand("::tk::mac::ReopenApplication", self.reopen)
        self.events = queue.Queue()
        self.web = self.address = None
        self.log.grid_remove()
        if needs_runtime() or needs_model():
            self.offer_setup()
        else:
            self.run()
        self.tk.after(100, self.poll)

    def offer_setup(self):
        """Say what will be downloaded, and ask first."""
        parts, size = [], 0
        if needs_runtime():
            parts.append("the NVIDIA libraries")
            size += RUNTIME_DOWNLOAD_GB
        if needs_model():
            parts.append("Apple's SHARP model")
            size += MODEL_SIZE / 1e9
        self.status["text"] = (
            f"One-time setup: {NAME} needs to download {' and '.join(parts)}, about {size:.1f} GB. "
            "After that it works offline.\n\nApple licenses the model for non-commercial research "
            "use only. By downloading it, you accept that license."
        )
        self.bar.grid_remove()
        self.main.configure(text="Download", command=self.run)

    def show_license(self):
        """Open the model license in the default text viewer."""
        copy = DATA_DIR / "SHARP model license.txt"
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / "LICENSE_MODEL", copy)
        open_path(copy)

    def run(self):
        """Do the remaining setup and start the server in the background."""
        self.license.grid_remove()
        self.log.grid_remove()
        self.main.grid_remove()
        self.bar.grid()
        self.report("Starting", None)
        threading.Thread(target=self.work, daemon=True).start()

    def report(self, text, fraction):
        """Queue a progress update from any thread."""
        self.events.put(("progress", text, fraction))

    def work(self):
        """Run every step that is still needed."""
        try:
            if needs_runtime():
                check_computer()
                install_runtime(self.report)
            if needs_model():
                download_model(self.report)
            self.report("Starting", None)
            web, _, address = start_server()
            self.events.put(("ready", web, address))
        except Exception as exc:
            import traceback

            traceback.print_exc()
            self.events.put(("error", str(exc) or type(exc).__name__, None))

    def poll(self):
        """Show queued updates on the main thread."""
        while not self.events.empty():
            kind, first, second = self.events.get()
            if kind == "progress":
                self.status["text"] = first
                waiting = second is None
                if waiting != (str(self.bar["mode"]) == "indeterminate"):
                    self.bar.stop()
                    self.bar.configure(mode="indeterminate" if waiting else "determinate")
                    if waiting:
                        self.bar.start(15)
                if not waiting:
                    self.bar["value"] = second
            elif kind == "ready":
                self.web, self.address = first, second
                self.bar.stop()
                self.bar.grid_remove()
                self.status["text"] = (
                    f"{NAME} is open in your browser at {self.address}.\n"
                    "Keep this window open while you work. Your pictures stay on this computer."
                )
                self.main.configure(text="Open in browser", command=self.reopen)
                self.main.grid()
                self.reopen()
            else:
                self.bar.stop()
                self.bar.grid_remove()
                self.status["text"] = first
                self.main.configure(text="Try again", command=self.run)
                self.main.grid()
                self.log.grid()
        self.tk.after(100, self.poll)

    def reopen(self):
        """Show the web page."""
        if self.address:
            webbrowser.open(self.address)

    def quit(self):
        """Close the app, and ask first if it is converting something."""
        from tkinter import messagebox

        busy = self.web and (self.web.PREDICTION_LOCK.locked() or self.web.VIDEO_JOB_LOCK.locked())
        if busy and not messagebox.askokcancel(NAME, "A conversion is still running. Quit anyway?"):
            return
        (DATA_DIR / "port").unlink(missing_ok=True)
        os._exit(0)


def open_path(path):
    """Open a file or folder with the system's default app."""
    if WINDOWS:
        os.startfile(path)
    else:
        subprocess.run(["open", str(path)], check=False)


def self_test(photo):
    """Check an installed copy without the window. Used by the release builds."""
    def report(text, fraction, last=[None]):
        step = (text.split("(")[0], None if fraction is None else int(fraction * 10))
        if step != last[0]:
            last[0] = step
            print(text, flush=True)

    if needs_runtime():
        install_runtime(report)
    if photo and needs_model():
        download_model(report)
    _, _, address = start_server()
    for page in ("/health", "/", "/live", "/static/studio.js", "/api/gpu/status"):
        with urllib.request.urlopen(address + page, timeout=30) as response:
            print(page, response.status, len(response.read()))
    for tool in ("ffmpeg", "ffprobe"):
        found = shutil.which(tool)
        assert found and Path(found).is_relative_to(ROOT), f"{tool} is not bundled: {found}"
        print(subprocess.run([tool, "-version"], capture_output=True, text=True, check=True).stdout.splitlines()[0])
    encoders = subprocess.run(["ffmpeg", "-v", "error", "-encoders"], capture_output=True, text=True).stdout
    assert ("h264_nvenc" if WINDOWS else "h264_videotoolbox") in encoders
    from sharp.video_processing import swap_eyes

    clip, swapped = DATA_DIR / "test.gif", DATA_DIR / "swapped.partial"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                    "testsrc=size=320x120:duration=1", str(clip)], check=True)
    swap_eyes(clip, swapped)
    print("swapped GIF", swapped.stat().st_size, "bytes")
    clip.unlink()
    swapped.unlink()
    import torch

    print("torch", torch.__version__, torch.__file__)
    if WINDOWS:
        import gsplat.csrc

        print("gsplat", gsplat.csrc.__file__, "architectures", torch._C._cuda_getArchFlags())
    else:
        import mlx.core

        print("mlx", mlx.core.__file__)
    if photo:
        for mode in ("stereo", "scene"):
            boundary = "stereopair"
            body = b"".join([
                f'--{boundary}\r\nContent-Disposition: form-data; name="output_mode"\r\n\r\n{mode}\r\n'.encode(),
                f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="a.jpg"\r\n\r\n'.encode(),
                Path(photo).read_bytes(), f"\r\n--{boundary}--\r\n".encode(),
            ])
            request = urllib.request.Request(address + "/api/predict", body, {
                "Content-Type": f"multipart/form-data; boundary={boundary}"})
            start = time.perf_counter()
            with urllib.request.urlopen(request, timeout=300) as response:
                result = json.load(response)
            print(mode, f"{time.perf_counter() - start:.1f}s", result)
            url = result.get("stereo_url") or result["video_url"]
            with urllib.request.urlopen(address + url, timeout=30) as response:
                assert len(response.read()) > 10000
    print("Self-test passed", flush=True)
    os._exit(0)


def main():
    """Start the launcher."""
    parser = argparse.ArgumentParser(prog=NAME)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--photo", help="Also convert this photo in the self-test")
    options, _ = parser.parse_known_args()
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if options.self_test:
        self_test(options.photo)
    if address := running_address():
        webbrowser.open(address)
        return
    # Windowed Python on Windows has no output streams at all.
    log = open(DATA_DIR / "stereopair.log", "w", encoding="utf-8", buffering=1)
    sys.stdout = sys.stderr = log
    if WINDOWS:
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(NAME)
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    Window().tk.mainloop()


if __name__ == "__main__":
    main()
