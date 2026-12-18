$ErrorActionPreference = "Stop"
$ProjectDir = "C:\Users\piard\.gemini\antigravity\scratch\begonya_convexity_engine"
$PythonExe = "C:\Users\piard\AppData\Local\Programs\Python\Python312\python.exe"
$LogDir = Join-Path $ProjectDir "logs\convexity_oos_supervisor"
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
Set-Location $ProjectDir
$env:PYTHONPATH = $ProjectDir
& $PythonExe -u (Join-Path $ProjectDir "analytics\convexity_supervisor.py") *>> (Join-Path $LogDir "supervisor.log")
