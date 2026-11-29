@echo off
rem Notepad++ RT: double-click this to publish the 152 ARM32 plugin zips that Plugins Admin downloads (the
rem pre-release 8.9.9.1 on github.com/hamed7ir/npp-rt). It runs publish-plugins.ps1 beside it, which checks
rem everything first and asks once before it starts.
title Notepad++ RT plugin zips
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0publish-plugins.ps1" %*
echo.
pause
