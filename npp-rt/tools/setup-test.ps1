# Notepad++ RT: Setup round trip on the build machine: silent install (a colour), check files and registry,
# silent uninstall, check that nothing is left. Writes only HKCU (and HKLM keys of our own CLSID when Explorer runs
# elevated, as on the build server), the test folder and the Start menu shortcut.
#   powershell -File setup-test.ps1 -Setup <Setup.exe> -Dir <test install folder> [-Colour blue]
param([Parameter(Mandatory = $true)][string]$Setup, [Parameter(Mandatory = $true)][string]$Dir, [string]$Colour = 'blue')
$ErrorActionPreference = 'Stop'
$clsid = '{6C0B1F57-3E26-4B7A-9F4E-5D2A8C7E41B3}'
function Show([string]$what, [bool]$ok) { '{0,-4} {1}' -f $(if ($ok) { 'ok' } else { 'FAIL' }), $what }
function KeyExists([Microsoft.Win32.RegistryKey]$root, [string]$path) { $k = $root.OpenSubKey($path); if ($k) { $k.Close(); $true } else { $false } }
$lnk = Join-Path ([Environment]::GetFolderPath('Programs')) 'Notepad++ RT.lnk'
$hkcu = [Microsoft.Win32.Registry]::CurrentUser
$hklm = [Microsoft.Win32.Registry]::LocalMachine

$p = Start-Process -FilePath $Setup -ArgumentList @('--silent', "`"$Dir`"", '--colour', $Colour) -Wait -PassThru
Show "silent install exit $($p.ExitCode)" ($p.ExitCode -eq 0)
$names = 'purple', 'blue', 'teal', 'green', 'orange', 'red', 'pink', 'gray'
$idx = [array]::IndexOf($names, $Colour.ToLower())
$theme = if ($idx -ge 0) { 'RT ' + (Get-Culture).TextInfo.ToTitleCase($names[$idx]) + '.xml' } else { 'RT Purple.xml' }
foreach ($f in 'notepad++.exe', 'uninstall.exe', 'NppShellRT.dll', 'updater\gup.exe', 'updater\gup.xml', 'plugins\Config\nppPluginList.dll', "themes\$theme", 'config.model.xml') {
    Show "file $f" (Test-Path (Join-Path $Dir $f))
}
$model = Get-Content (Join-Path $Dir 'config.model.xml') -Raw
if ($idx -ge 0) {
    Show "config.model.xml has colorTone $(8 + $idx) ($Colour) + $theme" ($model -match ('colorTone="' + (8 + $idx) + '"') -and $model -match [regex]::Escape($theme))
} else {
    Show "config.model.xml has the classic look (dark mode off)" ($model -match 'enable="no"')
}
Show 'uninstall entry' (KeyExists $hkcu 'Software\Microsoft\Windows\CurrentVersion\Uninstall\Notepad++ RT')
Show 'Open with: Notepad++RT.txt' (KeyExists $hkcu 'Software\Classes\Notepad++RT.txt\shell\open\command')
$menuUser = KeyExists $hkcu "Software\Classes\CLSID\$clsid\InprocServer32"
$menuMachine = KeyExists $hklm "Software\Classes\CLSID\$clsid\InprocServer32"
Show "context menu registered (user $menuUser, machine $menuMachine)" ($menuUser -or $menuMachine)
Show 'Start menu shortcut' (Test-Path $lnk)
# the icons of the look (NppRT-icons.dll): colour c has the program icon at (c + 1) * 100 + 99, the txt icon at + 1
$ic = if ($idx -ge 0) { $idx } else { 8 }
$dll = Join-Path $Dir 'NppRT-icons.dll'
Show 'file NppRT-icons.dll' (Test-Path $dll)
$saved = $null
$k = $hkcu.OpenSubKey('Software\Notepad++ RT'); if ($k) { $saved = $k.GetValue('IconColour'); $k.Close() }
Show "IconColour $saved (expected $ic)" ($saved -eq $ic)
$lnkIcon = (New-Object -ComObject WScript.Shell).CreateShortcut($lnk).IconLocation
Show "Start menu shortcut icon $lnkIcon" ($lnkIcon -ieq ('{0},-{1}' -f $dll, (($ic + 1) * 100 + 99)))
$txtIcon = $null
$k = $hkcu.OpenSubKey('Software\Classes\Notepad++RT.txt\DefaultIcon'); if ($k) { $txtIcon = $k.GetValue(''); $k.Close() }
Show "txt icon $txtIcon" ($txtIcon -ieq ('"{0}",-{1}' -f $dll, (($ic + 1) * 100 + 1)))

$p = Start-Process -FilePath (Join-Path $Dir 'uninstall.exe') -ArgumentList @('--uninstall', "`"$Dir`"", '--silent') -Wait -PassThru
Show "silent uninstall exit $($p.ExitCode)" ($p.ExitCode -eq 0)
Start-Sleep -Seconds 4   # the self-delete of uninstall.exe runs a moment later
$left = @()
if (Test-Path $Dir) { $left += Get-ChildItem $Dir -Recurse -Force | ForEach-Object { $_.FullName } }
Show "folder gone (left: $($left.Count))" ($left.Count -eq 0 -and -not (Test-Path $Dir))
Show 'uninstall entry gone' (-not (KeyExists $hkcu 'Software\Microsoft\Windows\CurrentVersion\Uninstall\Notepad++ RT'))
Show 'Open with gone' (-not (KeyExists $hkcu 'Software\Classes\Notepad++RT.txt'))
Show 'context menu gone' (-not (KeyExists $hkcu "Software\Classes\CLSID\$clsid") -and -not (KeyExists $hklm "Software\Classes\CLSID\$clsid") -and -not (KeyExists $hkcu 'Software\Classes\*\shellex\ContextMenuHandlers\Notepad++ RT') -and -not (KeyExists $hklm 'Software\Classes\*\shellex\ContextMenuHandlers\Notepad++ RT'))
Show 'HKCU\Software\Notepad++ RT gone' (-not (KeyExists $hkcu 'Software\Notepad++ RT'))
Show 'Start menu shortcut gone' (-not (Test-Path $lnk))
if ($left.Count) { $left | Select-Object -First 10 }
