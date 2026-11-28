param(
    [string]$Firmware,
    [ValidatePattern('^[A-Fa-f0-9]{64}$')]
    [string]$ExpectedSha256,
    [string]$DistDirectory = (Join-Path $PSScriptRoot 'dist')
)

$ErrorActionPreference = 'Stop'
$project = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$python = Join-Path $project '.venv/Scripts/python.exe'
if (!$Firmware) {
    $Firmware = Join-Path $project '.m0-cache/optolink-m0-loopback-20261128.bin'
    if (!$ExpectedSha256) {
        $ExpectedSha256 = 'e0a40a345c821ec11c086e78235eb4dc0bd2b317a7a9453e5f3d3b37fb3251ce'
    }
}
if (!$ExpectedSha256) {
    throw 'Specify the expected SHA-256 for the selected OptoLink M0 factory image.'
}
$firmwarePath = (Resolve-Path -LiteralPath $Firmware).Path
if ((Get-FileHash -LiteralPath $firmwarePath -Algorithm SHA256).Hash -ne $ExpectedSha256) {
    throw 'The selected factory image does not match its expected SHA-256.'
}

$work = Join-Path $project '.m0-cache/windows-flasher'
$payload = Join-Path $work 'payload'
New-Item -ItemType Directory -Force -Path $payload | Out-Null
$bundledImage = Join-Path $payload 'firmware.factory.bin'
$bundledChecksum = Join-Path $payload 'firmware.factory.sha256'
Copy-Item -LiteralPath $firmwarePath -Destination $bundledImage -Force
Set-Content -LiteralPath $bundledChecksum -Encoding ascii -Value $ExpectedSha256.ToLowerInvariant()
$buildArguments = @(
    '--noconfirm', '--onefile', '--windowed', '--noupx',
    '--name', 'OptoLink-M0-Flasher',
    '--collect-data', 'esptool',
    '--add-data', "$bundledImage;.",
    '--add-data', "$bundledChecksum;.",
    '--specpath', $work, '--workpath', $work, '--distpath', $DistDirectory,
    (Join-Path $PSScriptRoot 'flasher.py')
)
& $python -m PyInstaller @buildArguments
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller failed with exit code $LASTEXITCODE."
}
