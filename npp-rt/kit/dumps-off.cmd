@echo off
rem Notepad++ RT test kit: undoes dumps-on.cmd (run as administrator too). The dumps folder stays.
setlocal EnableExtensions
set "PATH=%SystemRoot%\System32;%SystemRoot%"
whoami /groups | find "S-1-16-12288" >nul || (echo Please run this as administrator. & pause & exit /b 1)
set "LD=HKLM\SOFTWARE\Microsoft\Windows\Windows Error Reporting\LocalDumps"
reg delete "%LD%\notepad++.exe" /f >nul 2>&1
reg query "HKLM\SOFTWARE\NotepadPlusPlusRT-kit" /v KitMadeLocalDumpsKey >nul 2>&1 && (
  for /f %%n in ('reg query "%LD%" 2^>nul ^| find /c "HKEY_"') do if %%n LEQ 1 reg delete "%LD%" /f >nul 2>&1
  reg delete "HKLM\SOFTWARE\NotepadPlusPlusRT-kit" /f >nul 2>&1
)
echo Crash dumps for notepad++.exe are off again.
pause
