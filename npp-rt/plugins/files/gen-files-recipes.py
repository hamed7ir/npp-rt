# Notepad++ RT: recipes.d\zfiles.json (sorts last: it merges every earlier copy list) - the files upstream ships next to a plugin's DLL, copied from the plugin's
# own source tree (found by work\find-missing.py; the upstream zips are only the reference, nothing is shipped
# from them). Binaries (exe/dll found in a source tree are x86/x64 builds) are never copied: helper programs get
# an ARM32 build through "helpers".
import json, os, sys
sys.path.insert(0, r'F:\npp-rt\src\npp-rt\plugins')
import recipes_load
R = recipes_load.load()
loc = json.load(open(r'F:\npp-rt\work\missing-located.json'))
SKIP = {'PythonScript', 'TreeSitterLexer', 'pycalc', 'NotepadStarterPlugin', 'MZC8051'}
BIN = ('.exe', '.dll', '.pyd', '.lib', '.ocx', '.sys', '.obj')
out = {}
n = 0
for name, v in sorted(loc.items()):
    if name in SKIP:
        continue
    copies = [list(x) for x in R.get(name, {}).get('copy', [])]
    have = {c[1].replace('\\', '/').lower() for c in copies}
    for dst, srcrel, _ in v['files']:
        if not srcrel or dst.lower().endswith(BIN) or dst.lower() in have:
            continue
        copies.append([srcrel.replace('\\', '/'), dst])
        have.add(dst.lower())
        n += 1
    if copies:
        out[name] = {'copy': copies}
out['NotepadStarterPlugin'] = {'list': False, 'why': 'it replaces windows\' notepad.exe for the official notepad++ '
                               '(an image file execution options entry in hklm, written by its own NotepadStarter.exe '
                               'on every start). notepad++ rt\'s setup has "open with" instead.'}
out['TreeSitterLexer'] = {'list': False, 'why': 'its languages are about 60 separate tree-sitter grammar projects that '
                          'upstream compiles into dlls. none are built for arm32 yet, so it would highlight nothing.'}
out['MZC8051'] = {'list': False, 'why': 'it runs MZC8051.exe, the author\'s 8051 compiler and simulator, whose source '
                  'is not published.'}
out.setdefault('NppSaveAsAdmin', {})['helpers'] = [{'project': 'NppAdminAccess/NppAdminAccess.vcxproj',
                                                    'exe': 'NppAdminAccess.exe'}]
out.setdefault('ActiveX', {})['helpers'] = [{'project': 'ActiveX/RegisterActiveX/RegisterActiveX.vcxproj',
                                             'exe': 'RegisterActiveX.exe', 'to': 'ActiveX/RegisterActiveX.exe'}]
out['ActiveX']['patches'] = ['ActiveX.patch', 'ActiveX-RegisterActiveX.patch']   # sf.json's list + RegisterActiveX
# ctags.exe (Universal Ctags, npp-rt\plugins\ctags\build-ctags.py) for the two tag plugins, per architecture
CTAGS = 'F:/npp-rt/out/ctags-{arch}/'
EXTRA_COPY = {'NppTags': [[CTAGS + 'ctags.exe', 'ctags.exe'], [CTAGS + 'COPYING', 'ctags-COPYING.txt']],
              'TagsView': [[CTAGS + 'ctags.exe', 'TagsView/ctags.exe'], [CTAGS + 'COPYING', 'TagsView/ctags-COPYING.txt']],
              # NWScript-Npp checks for these at start (kit 11: "Error while copying NWScript files"); upstream's
              # release has them under these names, the source under its own
              'NWScript-Npp': [['src/Lexers/Config/autoComplete.xml', 'autoCompletion/nwscript.xml'],
                               ['src/Lexers/Config/functionList.xml', 'functionList/nwscript.xml']]}
for name, extra in EXTRA_COPY.items():
    copies = out.setdefault(name, {}).setdefault('copy', [list(x) for x in R.get(name, {}).get('copy', [])])
    for e in extra:
        if e[1].lower() not in {c[1].lower() for c in copies}:
            copies.append(e)
json.dump(out, open(r'F:\npp-rt\src\npp-rt\plugins\recipes.d\zfiles.json', 'w', encoding='utf-8'), indent=1)
print('%d plugins, %d new copy entries -> recipes.d\\zfiles.json' % (len(out), n))
