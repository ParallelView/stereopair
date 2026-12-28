#!/bin/bash
# Build a small FFmpeg (LGPL) with Apple's hardware encoder and the dav1d AV1 decoder.
# Usage: build_ffmpeg.sh OUTPUT_FOLDER
set -euo pipefail
ffmpeg=9.1 dav1d=1.5.1 minimum=15.0
output=$(mkdir -p "$1" && cd "$1" && pwd)
[[ -x $output/ffmpeg && -x $output/ffprobe ]] && exit 0
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
curl -fsSL "https://ffmpeg.org/releases/ffmpeg-$ffmpeg.tar.xz" | tar xJ
curl -fsSL "https://downloads.videolan.org/pub/videolan/dav1d/$dav1d/dav1d-$dav1d.tar.xz" | tar xJ
export MACOSX_DEPLOYMENT_TARGET=$minimum
export PATH="$work/tools/bin:$PATH"
uv venv -q tools
uv pip install -q -p tools meson ninja pkgconf
tools/bin/meson setup dav1d-build "dav1d-$dav1d" --prefix "$work/prefix" --libdir lib --buildtype release \
    --default-library static -Denable_tools=false -Denable_tests=false >/dev/null
tools/bin/ninja -C dav1d-build install >/dev/null
cd "ffmpeg-$ffmpeg"
PKG_CONFIG_PATH="$work/prefix/lib/pkgconfig" ./configure --pkg-config=pkgconf --pkg-config-flags=--static \
    --disable-doc --disable-debug --disable-ffplay --disable-network --disable-autodetect \
    --enable-videotoolbox --enable-audiotoolbox --enable-zlib --enable-libdav1d >/dev/null
make -j"$(sysctl -n hw.ncpu)" >/dev/null 2>"$work/make.log" || { tail -30 "$work/make.log"; exit 1; }
strip ffmpeg ffprobe
codesign --force --sign - ffmpeg ffprobe
cp ffmpeg ffprobe "$output"
cp COPYING.LGPLv2.1 "$output/FFmpeg LICENSE.txt"
