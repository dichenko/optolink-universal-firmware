param(
    [string]$DistDirectory = (Join-Path $PSScriptRoot 'dist')
)

$ErrorActionPreference = 'Stop'
$project = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$python = Join-Path $project '.venv/Scripts/python.exe'
$work = Join-Path $project '.m0-cache/windows-flasher'
$buildArguments = @(
    '--noconfirm', '--onefile', '--windowed', '--noupx',
    '--name', 'OptoLink-M0-Flasher',
    '--collect-data', 'esptool',
    '--specpath', $work, '--workpath', $work, '--distpath', $DistDirectory,
    (Join-Path $PSScriptRoot 'flasher.py')
)
& $python -m PyInstaller @buildArguments
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller failed with exit code $LASTEXITCODE."
}
