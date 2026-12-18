# CONVEXITY WINDOWS AUTOSTART

- **Task Name**: `ConvexityOOS_20261209`
- **Trigger**: `AtLogOn`
- **Action**: `powershell.exe -NoProfile -ExecutionPolicy Bypass -File C:\Users\piard\.gemini\antigravity\scratch\begonya_convexity_engine\scripts\convexity_launcher.ps1`
- **Settings**: `StartWhenAvailable = True`, `MultipleInstances = IgnoreNew`, `RestartCount = 3`, `RestartInterval = 1m`
- **State**: `Ready`
