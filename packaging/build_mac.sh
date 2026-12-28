#!/bin/bash
# Build Stereopair.app and its DMG on an Apple Silicon Mac. Needs uv and the command line tools.
# Usage: packaging/build_mac.sh [VERSION]
set -euo pipefail
cd "$(dirname "$0")/.."
version=${1:-0.0.0}
python=3.13
build=$PWD/build/mac
app=$build/Stereopair.app
contents=$app/Contents resources=$app/Contents/Resources
rm -rf "$app" "$build/dmg"
mkdir -p "$contents/MacOS" "$resources/app/packaging"

echo "Python"
uv python install -q --install-dir "$build/python" "$python"
cp -R "$(cd "$build"/python/cpython-$python.*-macos-aarch64-none && pwd -P)" "$resources/python"
rm -rf "$resources"/python/{include,share,lib/pkgconfig} "$resources"/python/lib/python$python/{test,idlelib,ensurepip,turtledemo}
rm -f "$resources"/python/lib/python$python/EXTERNALLY-MANAGED

echo "Packages"
packages=$resources/python/lib/python$python/site-packages
install() { uv pip install -q --no-deps --link-mode copy --python "$resources/python/bin/python$python" "$@"; }
MACOSX_DEPLOYMENT_TARGET=15.0 install --python-platform aarch64-apple-darwin --target "$packages" \
    -r packaging/requirements-mac.txt
# MLX ships a build for each macOS version. The launcher picks one.
for target in 15 26; do
    MACOSX_DEPLOYMENT_TARGET=$target.0 install --python-platform aarch64-apple-darwin \
        --target "$resources/app/mlx-$target" -r packaging/requirements-mlx.txt
done
# Developer files, and the FFmpeg that imageio brings along.
rm -rf "$packages"/{bin,torch/include,torch/bin/protoc*,torch/bin/test_*,torch/share,torch/testing/_internal/generated} \
    "$packages"/imageio_ffmpeg/binaries/ffmpeg-* "$resources"/app/mlx-*/{bin,mlx/include,mlx/share}
find "$packages" "$resources/app" -type d \( -name tests -o -name __pycache__ \) -prune -exec rm -rf {} +

echo "FFmpeg"
packaging/build_ffmpeg.sh "$build/ffmpeg"
cp -R "$build/ffmpeg" "$resources/app/bin"

echo "App"
cp -R app.py gpu_manager.py desktop.py templates static LICENSE LICENSE_MODEL ACKNOWLEDGEMENTS "$resources/app"
mkdir "$resources/app/src" && cp -R src/sharp "$resources/app/src/sharp"
find "$resources/app/src" -name __pycache__ -prune -exec rm -rf {} +
clang -O2 -Wall -mmacosx-version-min=15.0 packaging/launcher.c -o "$contents/MacOS/Stereopair"
iconset=$build/icon.iconset && mkdir -p "$iconset"
for size in 16 32 128 256 512; do
    sips -z $size $size packaging/icon.png --out "$iconset/icon_${size}x$size.png" >/dev/null
    sips -z $((2 * size)) $((2 * size)) packaging/icon.png --out "$iconset/icon_${size}x$size@2x.png" >/dev/null
done
iconutil -c icns "$iconset" -o "$resources/icon.icns"
cat > "$contents/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
    <key>CFBundleName</key><string>Stereopair</string>
    <key>CFBundleDisplayName</key><string>Stereopair</string>
    <key>CFBundleIdentifier</key><string>io.github.parallelview.stereopair</string>
    <key>CFBundleExecutable</key><string>Stereopair</string>
    <key>CFBundleIconFile</key><string>icon</string>
    <key>CFBundlePackageType</key><string>APPL</string>
    <key>CFBundleShortVersionString</key><string>$version</string>
    <key>CFBundleVersion</key><string>$version</string>
    <key>LSMinimumSystemVersion</key><string>15.0</string>
    <key>LSArchitecturePriority</key><array><string>arm64</string></array>
    <key>NSHighResolutionCapable</key><true/>
</dict></plist>
PLIST
# Compile now, because the app must not change after it is signed.
"$resources/python/bin/python$python" -m compileall -q -j 0 --invalidation-mode unchecked-hash \
    "$resources/python/lib/python$python" "$resources/app" >/dev/null || true
codesign --force --deep --sign - "$app"
codesign --verify --deep --strict "$app"

echo "Disk image"
mkdir "$build/dmg"
cp -Rc "$app" "$build/dmg/"
ln -s /Applications "$build/dmg/Applications"
dmg=$PWD/build/Stereopair-$version-mac.dmg
hdiutil create -quiet -ov -volname Stereopair -srcfolder "$build/dmg" -format ULMO "$dmg"
rm -rf "$build/dmg"
du -sh "$app" "$dmg"
