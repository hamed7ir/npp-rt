@echo off
rem Notepad++ RT test kit: if Notepad++ RT crashes, Windows writes a small crash dump into the "dumps" folder
rem next to this file. Needs an administrator (right-click > Run as administrator; with UAC off just double-click).
rem dumps-off.cmd undoes it.
setlocal EnableExtensions
set "PATH=%SystemRoot%\System32;%SystemRoot%"
cd /d "%~dp0"
whoami /groups | find "S-1-16-12288" >nul || (echo Please run this as administrator. & pause & exit /b 1)
set "LD=HKLM\SOFTWARE\Microsoft\Windows\Windows Error Reporting\LocalDumps"
reg query "%LD%" >nul 2>&1 || (reg add "%LD%" /f >nul & reg add "HKLM\SOFTWARE\NotepadPlusPlusRT-kit" /v KitMadeLocalDumpsKey /t REG_DWORD /d 1 /f >nul)
if not exist "%~dp0dumps" mkdir "%~dp0dumps"
reg add "%LD%\notepad++.exe" /v DumpFolder /t REG_EXPAND_SZ /d "%~dp0dumps" /f >nul
reg add "%LD%\notepad++.exe" /v DumpType /t REG_DWORD /d 1 /f >nul
reg add "%LD%\notepad++.exe" /v DumpCount /t REG_DWORD /d 5 /f >nul
echo Crash dumps for notepad++.exe now go to %~dp0dumps
pause
