#!/bin/bash
# Pin the desktop apps' packages. Pass a constraints file to keep versions you have tested.
set -euo pipefail
cd "$(dirname "$0")/.."
constraints=(${1:+--constraint "$1"})
MACOSX_DEPLOYMENT_TARGET=15.0 uv pip compile packaging/requirements.in "${constraints[@]}" --no-annotate --no-header \
    --python-version 3.13 --python-platform aarch64-apple-darwin -o packaging/requirements-mac.txt
# gsplat needs a build that matches this PyTorch and CUDA version. See .github/workflows/build.yml.
printf 'torch==2.7.1+cu128\ntorchvision==0.22.1+cu128\njaxtyping\nrich\nninja\n' |
    uv pip compile packaging/requirements.in - --no-annotate --no-header \
    --extra-index-url https://download.pytorch.org/whl/cu128 --index-strategy unsafe-best-match \
    --python-version 3.12 --python-platform windows -o packaging/requirements-windows.txt
