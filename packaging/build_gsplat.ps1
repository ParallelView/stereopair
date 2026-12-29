# Build the gsplat renderer for the PyTorch and CUDA versions in requirements-windows.txt.
# The published Windows wheels stop at PyTorch 2.4, which does not support RTX 50 cards.
# Usage: build_gsplat.ps1 OUTPUT_FOLDER
param([Parameter(Mandatory)][string]$Output)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$ProgressPreference = 'SilentlyContinue'
$work = New-Item -ItemType Directory -Force "$PWD\build\gsplat"
$Output = (New-Item -ItemType Directory -Force $Output).FullName

$base = 'https://developer.download.nvidia.com/compute/cuda/redist'
$manifest = Invoke-RestMethod "$base/redistrib_12.8.1.json"
$cuda = New-Item -ItemType Directory -Force "$work\cuda"
foreach ($name in 'cuda_nvcc', 'cuda_cudart', 'cuda_cccl', 'cuda_nvtx', 'cuda_profiler_api',
                  'libcublas', 'libcusparse', 'libcusolver') {
    $package = $manifest.$name.'windows-x86_64'
    $zip = "$work\$name.zip"
    Invoke-WebRequest "$base/$($package.relative_path)" -OutFile $zip
    if ((Get-FileHash $zip).Hash -ne $package.sha256) { throw "$name has the wrong checksum" }
    tar -xf $zip -C $cuda --strip-components 1
    Remove-Item $zip
}

uv venv --python 3.12 "$work\venv"
$python = "$work\venv\Scripts\python.exe"
uv pip install --python $python 'torch==2.7.1+cu128' numpy setuptools wheel ninja jaxtyping rich `
    --extra-index-url https://download.pytorch.org/whl/cu128 --index-strategy unsafe-best-match
$source = (Invoke-RestMethod https://pypi.org/pypi/gsplat/1.5.3/json).urls | Where-Object packagetype -eq 'sdist'
Invoke-WebRequest $source.url -OutFile "$work\gsplat.tar.gz"
if ((Get-FileHash "$work\gsplat.tar.gz").Hash -ne $source.digests.sha256) { throw 'gsplat has the wrong checksum' }
tar -xf "$work\gsplat.tar.gz" -C $work

$vs = & "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe" -latest -property installationPath
$env:CUDA_HOME = $env:CUDA_PATH = $cuda.FullName
$env:DISTUTILS_USE_SDK = '1'
# gsplat needs cooperative groups that start with this generation (RTX 20 is 7.5).
$env:TORCH_CUDA_ARCH_LIST = '7.0;7.5;8.0;8.6;8.9;9.0;12.0'
$env:PATH = "$work\venv\Scripts;$cuda\bin;$env:PATH"
Push-Location "$work\gsplat-1.5.3"
cmd /c "`"$vs\VC\Auxiliary\Build\vcvars64.bat`" && `"$python`" setup.py bdist_wheel -d `"$Output`""
Pop-Location
Get-ChildItem $Output
