@echo off
rem Notepad++ RT: double-click this to publish the 8.9.9.1 release on github.com/hamed7ir/npp-rt (the source branch,
rem the tag, the Setups and portable zips). It runs publish-release.ps1 beside it, which checks everything first and
rem asks once before it starts.
title Notepad++ RT release
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0publish-release.ps1" %*
echo.
pause
