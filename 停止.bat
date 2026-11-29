@echo off
cd /d %~dp0
powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"Name='python.exe' OR Name='pythonw.exe'\" | Where-Object {$_.CommandLine -like '*voice_input*'} | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"
echo voice input stopped
