$Root = Split-Path -Parent $MyInvocation.MyCommand.Definition
$NativeExe = Join-Path $Root "sajimora.exe"

if (Test-Path $NativeExe) {
    & $NativeExe @args
    exit $LASTEXITCODE
} else {
    Write-Error "sajimora.exe not found at $NativeExe"
    exit 1
}
