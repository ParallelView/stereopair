<div align="center">

<img src="docs/images/icon.png" width="128" alt="Stereopair icon">

# Stereopair

**Turn any photo, video or GIF into 3D you can see with your bare eyes.**

Made for [r/ParallelView](https://www.reddit.com/r/ParallelView/) and [r/CrossView](https://www.reddit.com/r/CrossView/). Free, and it runs on your own computer.

[![Download for Mac](https://img.shields.io/badge/Download_for_Mac-1c1d1e?style=for-the-badge&logo=apple&logoColor=white)](https://github.com/ParallelView/stereopair/releases/latest)
[![Download for Windows (untested)](https://img.shields.io/badge/Download_for_Windows-untested-1a8f99?style=for-the-badge)](https://github.com/ParallelView/stereopair/releases/latest)

<table>
<tr>
<td width="33%"><img src="docs/images/fox.gif" alt="A red fox, moving slightly to show depth"></td>
<td width="33%"><img src="docs/images/astronaut.gif" alt="An astronaut floating above Earth, moving slightly to show depth"></td>
<td width="33%"><img src="docs/images/pearl.gif" alt="Girl with a Pearl Earring, moving slightly to show depth"></td>
</tr>
</table>

Each of these was one flat picture.

</div>

## Try it right now

<table>
<tr>
<th>Parallel view</th>
<td align="center"><img src="docs/images/fox-parallel.jpg" width="480" alt="Red fox stereo pair for parallel viewing"></td>
</tr>
<tr>
<th>Cross view</th>
<td align="center"><img src="docs/images/fox-cross.jpg" width="480" alt="Red fox stereo pair for cross-eyed viewing"></td>
</tr>
</table>

- **Parallel view:** relax your eyes as if you were looking at something far behind the screen, until the two pictures drift into one.
- **Cross view:** cross your eyes slightly until a third picture appears in the middle, then focus on that one.

New to this? Make the picture small, sit back, and give it a minute. Stop if your eyes feel strained.

## What it does

<img src="docs/images/app.jpg" alt="Stereopair with four converted pictures. The red fox is shown as a side-by-side pair.">

- **Photos, videos and GIFs**, one at a time or a whole folder at once.
- **Parallel or cross-eyed** with one click, even after converting.
- **Reddit mode** keeps images under 20 MB and GIFs under 100 MB, so uploads just work.
- **Depth you can feel out.** Move the slider and the photo follows right away, with no new conversion.
- **Check your work without free-viewing.** Preview as a wiggle, or in red/cyan for 3D glasses.
- **Live mode** turns a camera, window or screen into 3D as it moves.
- **3D scenes too.** Export a Gaussian splat (`.ply`) and an orbit video.
- **Private.** After setup it works offline, and your pictures never leave your computer.

<table>
<tr>
<td width="50%"><img src="docs/images/compare.jpg" alt="Six depths of the same painting side by side"></td>
<td width="50%"><img src="docs/images/anaglyph.jpg" alt="The astronaut in red and cyan"></td>
</tr>
<tr>
<td align="center">Compare six depths and pick one</td>
<td align="center">Red/cyan preview for 3D glasses</td>
</tr>
</table>

## Install

| | Mac | Windows (untested) |
| --- | --- | --- |
| **You need** | Apple silicon (M1 or later), macOS 15 or later | Windows 10 or 11, an NVIDIA RTX graphics card with a current driver |
| **Download** | [`.dmg` from the latest release](https://github.com/ParallelView/stereopair/releases/latest) | [`-setup.exe` from the latest release](https://github.com/ParallelView/stereopair/releases/latest) |
| **First launch gets** | The 3D model (2.8 GB) | The 3D model (2.8 GB) and NVIDIA libraries (about 3.5 GB) |

The apps are not signed with a paid developer certificate, so your computer warns you once. Only download them from this page.

<details>
<summary><b>Open it the first time on a Mac</b></summary>

1. Open the DMG and drag **Stereopair** to **Applications**.
2. Open the app. macOS says it could not be checked. Click **Done**.
3. Go to **System Settings › Privacy & Security**, scroll down, click **Open Anyway**, and confirm.

</details>

<details>
<summary><b>Open it the first time on Windows</b></summary>

1. Run the installer. If Windows shows a blue warning, click **More info**, then **Run anyway**.
2. Open **Stereopair** from the Start menu and click **Download**. Setup needs about 20 GB of free space while it works, and less afterwards.

**The Windows app is untested.** It installs and starts, but nobody has converted a picture with it on a real NVIDIA card yet. If something goes wrong, [open an issue](https://github.com/ParallelView/stereopair/issues) and attach the log that **Show log** opens.

</details>

AMD and Intel graphics cards are not supported yet. On Linux, [use Docker](docs/run-from-source.md#docker-nvidia).

## Your first post

1. Drop a photo on the page and click **Convert**. Pictures with a clear subject and something behind it work best.
2. Pick **Parallel** for r/ParallelView or **Cross-eyed** for r/CrossView.
3. Try a depth between 200% and 400%. If edges look smeared, lower it.
4. Turn on **Reddit mode** so the file is never too big.
5. Click **Download image** and post it.

For videos, start with the **Draft** quality to check the depth, then convert again with a better one.

## How fast is it?

| On a Mac with M5 Pro | |
| --- | --- |
| Stereo photo | About 2 seconds |
| New depth for a finished photo | About 0.05 seconds |
| Video, Draft | 12 frames per second |
| Video, Compact | 3.9 frames per second |
| Video, Standard (best) | 0.7 frames per second |

Measured with a 1280 × 586 video and default settings.

## How it works

[Apple's SHARP model](https://github.com/apple/ml-sharp) turns one picture into a cloud of over a million soft 3D points, called Gaussians. Stereopair then draws that cloud twice, from where each of your eyes would be. On a Mac it uses MLX and its own Metal renderer. On Windows and Linux it uses PyTorch and [gsplat](https://github.com/nerfstudio-project/gsplat).

It cannot see behind things, so very strong depth stretches the edges of objects.

## More

- [Run from source](docs/run-from-source.md): Mac, Docker, settings, and building the apps
- [Tips](docs/tips.md): batch downloads with the browser extension, and Live from a phone or headset
- [API](docs/api.md): REST API and MCP server
- [ComfyUI](comfyui/README.md): custom nodes and workflows

## License and credits

> [!IMPORTANT]
> Apple licenses the SHARP model for **non-commercial research use only**. The app downloads it from Apple and asks you to accept [that license](LICENSE_MODEL) first. Read it before you use the results for anything commercial.

The code is under [Apple's sample code license](LICENSE), like the projects it builds on. See the [acknowledgements](ACKNOWLEDGEMENTS) for other components. The apps include [FFmpeg](https://ffmpeg.org) under the LGPL.

- [apple/ml-sharp](https://github.com/apple/ml-sharp), the model and original code
- [neosun100/sharp](https://github.com/neosun100/sharp), the web app this started from
- Sample pictures, all public domain: [red fox](https://commons.wikimedia.org/wiki/File:Red_Fox_(28735336466).jpg) (U.S. Fish & Wildlife Service), [Bruce McCandless II](https://images.nasa.gov/details/S84-27562) (NASA), and [*Girl with a Pearl Earring*](https://commons.wikimedia.org/wiki/File:Meisje_met_de_parel.jpg) (Johannes Vermeer)

Stereopair is an independent project. It is not affiliated with or endorsed by Apple or Reddit.
