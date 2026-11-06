$env:PATH = "C:\Windows\System32;C:\Windows"

$fe_work = "verification\frontend\work"
$c7_work = "verification\pure_backend\work"
$clean_tools = "verification\bootstrap\clean_room_out"
$gen2_dir = "verification\bootstrap\clean_room_gen2"
New-Item -ItemType Directory -Force -Path $gen2_dir | Out-Null

Copy-Item "sjm-core\frontend\c7_native.sjm" -Destination "$fe_work\input.sjm" -Force
$native_exe = "$c7_work\native.exe"
if (Test-Path $native_exe) { Remove-Item $native_exe }

& "$clean_tools\frontend.exe"
& "$clean_tools\checker.exe"
& "$clean_tools\c7_lower.exe"
& "$clean_tools\c7_native.exe"

$dst = "$gen2_dir\c7_native.exe"
Copy-Item $native_exe -Destination $dst -Force

$h_gen1 = (Get-FileHash "$clean_tools\c7_native.exe" -Algorithm SHA256).Hash.ToLower()
$h_gen2 = (Get-FileHash $dst -Algorithm SHA256).Hash.ToLower()
$match = ($h_gen1 -eq $h_gen2)

Write-Host "c7_native Gen 1: $h_gen1"
Write-Host "c7_native Gen 2: $h_gen2"
Write-Host "Clean-Room Self-Hosting Fixed Point Achieved: $match"
