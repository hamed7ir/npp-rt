# Notepad++ RT: makes installer\build-installer.ps1 + csc-common.ps1 from 7-Zip RT's (exact replacements).
#   python -I npp-rt\installer\make-build-ps1.py <7-Zip RT installer folder> <out folder>
import os, sys

src, out = sys.argv[1], sys.argv[2]


def conv(name, subs):
    s = open(os.path.join(src, name), encoding='utf-8-sig').read()
    for old, new in subs:
        if s.count(old) < 1:
            sys.exit('%s: %r not found' % (name, old[:70]))
        s = s.replace(old, new)
    for w in ('7-Zip', '7zFM', 'SevenZip', '7zip-rt'):
        if w in s:
            bad = [l for l in s.splitlines() if w in l][:5]
            sys.exit('%s: leftover %s\n%s' % (name, w, '\n'.join(bad)))
    open(os.path.join(out, name), 'w', encoding='utf-8-sig', newline='\r\n').write(s)


conv('csc-common.ps1', [('$env:SEVENZIPRT_CSC', '$env:NPPRT_CSC'), ('Set SEVENZIPRT_CSC', 'Set NPPRT_CSC'), ('# 7-Zip RT installer:', '# Notepad++ RT installer:')])
build_subs = [
    ("$repo    = Split-Path -Parent $PSScriptRoot                    # the 7zip-rt project folder",
     "$repo    = Split-Path -Parent $PSScriptRoot                    # the npp-rt project folder"),
    ("$icon    = Join-Path $repo 'branding\\icons\\7zip-rt.ico'",
     "$icon    = Join-Path (Split-Path -Parent $repo) 'PowerEditor\\src\\icons\\npp-rt.ico'   # the purple program icon\n"
     "$logo    = Join-Path (Split-Path -Parent $repo) 'PowerEditor\\src\\icons\\npp.ico'      # the original: the wizard tints it"),
    ("    ('/resource:\"' + $icon + '\",setup.icon.ico'),",
     "    ('/resource:\"' + $icon + '\",setup.icon.ico'),\n    ('/resource:\"' + $logo + '\",setup.logo.ico'),"),
    ("(Join-Path $Package '7zFM.exe')", "(Join-Path $Package 'notepad++.exe')"),
    ('[assembly: AssemblyTitle("7-Zip RT Setup")]', '[assembly: AssemblyTitle("Notepad++ RT Setup")]'),
    ('[assembly: AssemblyProduct("7-Zip RT")]', '[assembly: AssemblyProduct("Notepad++ RT")]'),
    ('[assembly: AssemblyCompany("7-Zip RT (unofficial fork of 7-Zip by Igor Pavlov)")]',
     '[assembly: AssemblyCompany("Notepad++ RT (unofficial ARM32 port of Notepad++ by Don Ho)")]'),
    ('[assembly: AssemblyCopyright("7-Zip: Copyright (c) 1999-2026 Igor Pavlov; 7-Zip RT: Hamed Ghorbani")]',
     '[assembly: AssemblyCopyright("Notepad++: Copyright (c) Don Ho; Notepad++ RT: Hamed Ghorbani")]'),
    ('namespace SevenZipRtSetup', 'namespace NotepadPlusPlusRtSetup'),
    # Notepad++'s theme files have spaces in their names: the resource name needs its own quotes for csc
    ("$res.Add('/resource:\"' + $gz + '\",payload/' + $relf + '.gz')",
     "$res.Add('/resource:\"' + $gz + '\",\"payload/' + $relf + '.gz\"')"),
    ('("7-Zip-RT-Setup-$Version-$Flavor.exe")', '("Notepad++-RT-Setup-$Version-$Flavor.exe")'),
    ("    ('/r:\"' + (Join-Path $refs 'System.Windows.Forms.dll') + '\"')))",
     "    ('/r:\"' + (Join-Path $refs 'System.Windows.Forms.dll') + '\"'),\n    ('/r:\"' + (Join-Path $refs 'System.Xml.dll') + '\"')))"),
]
s = open(os.path.join(src, 'build-installer.ps1'), encoding='utf-8-sig').read()
for old, new in build_subs:
    if old not in s:
        sys.exit('build-installer.ps1: %r not found' % old[:80])
    s = s.replace(old, new)
# comments that still talk about 7-Zip RT: say Notepad++ RT
s = s.replace('7-Zip RT', 'Notepad++ RT').replace('7zFM', 'notepad++.exe').replace('7-Zip-RT', 'Notepad++-RT')
s = s.replace('F:\\7zip-rt', 'F:\\npp-rt').replace('26.06', '8.9.9.1')
for w in ('7-Zip', '7zFM', 'SevenZip', '7zip-rt'):
    if w in s:
        sys.exit('build-installer.ps1: leftover ' + w + '\n' + '\n'.join([l for l in s.splitlines() if w in l][:5]))
open(os.path.join(out, 'build-installer.ps1'), 'w', encoding='utf-8-sig', newline='\r\n').write(s)
print('ok')
