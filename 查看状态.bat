@echo off
chcp 65001 >nul
powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"Name='python.exe' OR Name='pythonw.exe'\" | Where-Object {$_.CommandLine -like '*voice_input*'} | Select-Object Name, ProcessId, CreationDate | Format-List"
echo --- last 10 lines of run.log ---
powershell -NoProfile -Command "Get-Content run.log -Tail 10 -Encoding UTF8"
pause