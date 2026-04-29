param(
    [ValidateSet('quick', 'production')]
    [string]$Profile = 'production',
    [string]$OutDir = 'rare_event_coronary_flow'
)

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$pythonExe = "C:/Users/ARTHUR AMALIR/AppData/Local/Programs/Python/Python312/python.exe"

$cmd = "Set-Location '$projectRoot'; & '$pythonExe' -u src/main.py --profile $Profile --out-dir $OutDir"
Start-Process -FilePath "powershell.exe" -ArgumentList @("-NoExit", "-Command", $cmd)

Write-Host "Launched $Profile run in a new PowerShell window."
Write-Host "Output folder: outputs/$OutDir"
