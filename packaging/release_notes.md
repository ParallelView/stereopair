**Turn any photo, video or GIF into a stereo pair for r/ParallelView and r/CrossView.**

| Your computer | Download |
| --- | --- |
| Mac with Apple silicon, macOS 15 or later | `Stereopair-1.0.0-mac.dmg` |
| Windows 10 or 11 with an NVIDIA RTX graphics card (**untested**) | `Stereopair-1.0.0-windows-setup.exe` |

**First launch:** the app downloads Apple's SHARP model (2.8 GB). On Windows it also downloads the NVIDIA libraries (about 3.5 GB). After that it works offline. Apple licenses the model for non-commercial research use only.

**Opening it the first time:** the apps are not signed with a paid developer certificate, so your computer warns you once.

- **Mac:** click **Done**, then go to **System Settings › Privacy & Security** and click **Open Anyway**.
- **Windows:** click **More info**, then **Run anyway**.

**Mac:** tested on an M5 Pro with macOS 27.

**Windows: untested.** It installs and starts, but it has not converted anything on a real NVIDIA card yet.

If something does not work, please [open an issue](https://github.com/ParallelView/stereopair/issues).
