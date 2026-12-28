# Build the Windows installer. Needs uv, Inno Setup 6, and the wheel from build_gsplat.ps1 in build\wheels.
# Usage: build_windows.ps1 -Version 1.0.0
param([string]$Version = '0.0.0')
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$ProgressPreference = 'SilentlyContinue'
$stage = "$PWD\build\win\Stereopair"
Remove-Item -Recurse -Force $stage -ErrorAction Ignore
New-Item -ItemType Directory -Force "$stage\app\bin", "$stage\app\packaging", "$stage\app\src" | Out-Null

uv python install --install-dir build\win\python 3.12
$python = Get-ChildItem build\win\python -Directory -Filter 'cpython-3.12.*-windows-x86_64-none' | Select-Object -First 1
Copy-Item -Recurse $python.FullName "$stage\python"
Remove-Item -Recurse -Force "$stage\python\include", "$stage\python\Lib\test", "$stage\python\Lib\idlelib", `
    "$stage\python\Lib\ensurepip", "$stage\python\Lib\turtledemo", "$stage\python\Lib\site-packages\*" -ErrorAction Ignore

$name = 'ffmpeg-n9.1-latest-win64-lgpl-shared-9.1'
if (-not (Test-Path "build\win\$name")) {
    Invoke-WebRequest "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/$name.zip" -OutFile build\win\ffmpeg.zip
    Expand-Archive build\win\ffmpeg.zip build\win
}
Copy-Item "build\win\$name\bin\*" "$stage\app\bin" -Exclude 'ffplay.exe'
Copy-Item "build\win\$name\LICENSE.txt" "$stage\app\bin\FFmpeg LICENSE.txt"
Copy-Item (Get-Command uv).Source "$stage\app\bin\uv.exe"

Copy-Item -Recurse app.py, gpu_manager.py, desktop.py, templates, static, LICENSE, LICENSE_MODEL, ACKNOWLEDGEMENTS "$stage\app"
Copy-Item -Recurse src\sharp "$stage\app\src\sharp"
Copy-Item packaging\requirements-windows.txt, packaging\icon.ico "$stage\app\packaging"
Copy-Item -Recurse build\wheels "$stage\app\wheels"
if (-not (Get-ChildItem "$stage\app\wheels\*.whl")) { throw 'The gsplat wheel is missing.' }

$iscc = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
& $iscc /Qp "/DVersion=$Version" packaging\windows.iss
Get-ChildItem build\*.exe
