$Dir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$NativeExe = Join-Path $Dir "sajimora.exe"
if (-not (Test-Path $NativeExe)) {
    $NativeExe = Join-Path (Split-Path -Parent $Dir) "sajimora.exe"
}

if (Test-Path $NativeExe) {
    & $NativeExe @args
    exit $LASTEXITCODE
} else {
    Write-Error "sajimora.exe not found."
    exit 1
}
