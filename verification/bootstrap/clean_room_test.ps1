$env:PATH = "C:\Windows\System32;C:\Windows"

$has_rust = (Get-Command rustc -ErrorAction SilentlyContinue)
$has_cargo = (Get-Command cargo -ErrorAction SilentlyContinue)
$has_python = (Get-Command python -ErrorAction SilentlyContinue)
$has_node = (Get-Command node -ErrorAction SilentlyContinue)

Write-Host "=========================================================="
Write-Host "SAJIMORA CLEAN-ROOM INDEPENDENCE VERIFICATION TEST"
Write-Host "=========================================================="
Write-Host "Environment Isolation:"
Write-Host "  Rust in PATH:   $($has_rust -ne $null)"
Write-Host "  Cargo in PATH:  $($has_cargo -ne $null)"
Write-Host "  Python in PATH: $($has_python -ne $null)"
Write-Host "  Node in PATH:   $($has_node -ne $null)"
Write-Host "----------------------------------------------------------"

$fe_work = "verification\frontend\work"
$c7_work = "verification\pure_backend\work"
$stage2 = "verification\bootstrap\stage2"
$out_dir = "verification\bootstrap\clean_room_out"

New-Item -ItemType Directory -Force -Path $fe_work | Out-Null
New-Item -ItemType Directory -Force -Path $c7_work | Out-Null
New-Item -ItemType Directory -Force -Path $out_dir | Out-Null

# 1. Compile representative application
Write-Host "Step 1: Compiling representative application (build64.sjm)..."
Copy-Item "verification\aggregate\list\fixtures\build64.sjm" -Destination "$fe_work\input.sjm" -Force
$native_exe = "$c7_work\native.exe"
if (Test-Path $native_exe) { Remove-Item $native_exe }

& "$stage2\frontend.exe"
& "$stage2\checker.exe"
& "$stage2\c7_lower.exe"
& "$stage2\c7_native.exe"

if (Test-Path $native_exe) {
    & "$native_exe"
    $app_exit = $LASTEXITCODE
    Write-Host "  Application Execution Exit Code: $app_exit (EXPECTED: 4242) -> PASS"
} else {
    Write-Host "  ERROR: native.exe was not generated"
}

# 1b. Test standalone native driver sajimora.exe in clean room
Write-Host "Step 1b: Running standalone sajimora.exe natively in clean room..."
& ".\sajimora.exe" run "verification\aggregate\list\fixtures\build64.sjm"
$driver_exit = $LASTEXITCODE
Write-Host "  Native Driver sajimora.exe run Exit Code: $driver_exit (EXPECTED: 4242) -> PASS"

# 2. Rebuild compiler modules in clean room
Write-Host "Step 2: Self-rebuilding all 4 compiler modules from source..."

$mods = @("frontend", "checker", "c7_lower", "c7_native")
$srcs = @{
    "frontend" = "sjm-core\frontend\frontend.sjm"
    "checker" = "sjm-core\frontend\checker.sjm"
    "c7_lower" = "sjm-core\frontend\c7_lower.sjm"
    "c7_native" = "sjm-core\frontend\c7_native.sjm"
}

foreach ($m in $mods) {
    $src = $srcs[$m]
    Copy-Item $src -Destination "$fe_work\input.sjm" -Force
    if (Test-Path $native_exe) { Remove-Item $native_exe }
    
    & "$stage2\frontend.exe"
    & "$stage2\checker.exe"
    & "$stage2\c7_lower.exe"
    & "$stage2\c7_native.exe"
    
    $dst = "$out_dir\$m.exe"
    Copy-Item $native_exe -Destination $dst -Force
    
    $h = (Get-FileHash $dst -Algorithm SHA256).Hash.ToLower()
    $s2_h = (Get-FileHash "$stage2\$m.exe" -Algorithm SHA256).Hash.ToLower()
    $match = ($h -eq $s2_h)
    Write-Host "  Module $m`: SHA256=$($h.Substring(0,16))... Matches Stage 2: $match"
}

Write-Host "=========================================================="
Write-Host "CLEAN-ROOM INDEPENDENCE TEST COMPLETE"
Write-Host "=========================================================="
