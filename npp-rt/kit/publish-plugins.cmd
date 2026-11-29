@echo off
rem Notepad++ RT: double-click this to publish the 152 ARM32 plugin zips that Plugins Admin downloads (the release
rem 8.9.9.1 of github.com/hamed7ir/npp-rt-plugins). It runs publish-plugins.ps1 beside it, which checks everything
rem first and asks once before it starts.
title Notepad++ RT plugin zips
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0publish-plugins.ps1" %*
echo.
pause
