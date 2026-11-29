# Notepad++ RT: lays out the program folder (the files Setup installs, = upstream's portable package layout from
# PowerEditor\installer\packageAll.bat), from the source tree + one build output.
#   python -I npp-rt\package\make-package.py <arch arm|x64> <build root, e.g. F:\npp-rt\out\arm-thinlto> <version>
#          <dest dir> [--plugins <plugins out dir>] [--portable] [--name NAME]
# --portable adds doLocalConf.xml (settings next to notepad++.exe: test kits). Plugins: every <name>\<name>.dll
# folder found in the plugins out dir is copied (with its data files) into plugins\.
INTERNAL = {'_list', '_work', '_cmake', '_rust', '_shim'}   # build folders, not plugins
import argparse, glob, os, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..', '..'))
PE = os.path.join(REPO, 'PowerEditor')
INST = os.path.join(PE, 'installer')

ap = argparse.ArgumentParser()
ap.add_argument('arch', choices=('arm', 'x64'))
ap.add_argument('build')
ap.add_argument('version')
ap.add_argument('dest')
ap.add_argument('--plugins')
ap.add_argument('--updater', help='folder with gup.exe (+ gup.xml ...)')
ap.add_argument('--shell', help='NppShellRT.dll (the "Edit with Notepad++ RT" context menu)')
ap.add_argument('--icons', help='NppRT-icons.dll (the program and file type icons in every look, npp-rt/branding)')
ap.add_argument('--portable', action='store_true')
ap.add_argument('--name')
ap.add_argument('--colour', default='purple',
                help='first-run look (config.model.xml): purple blue teal green orange red pink gray, or classic')
a = ap.parse_args()
COLOURS = ['purple', 'blue', 'teal', 'green', 'orange', 'red', 'pink', 'gray']
name = a.name or 'Notepad++-RT-%s-%s' % (a.version, 'arm32' if a.arch == 'arm' else 'x64')
out = os.path.join(a.dest, name)
if os.path.exists(out):
    sys.exit('%s exists (move it to the trash first)' % out)
os.makedirs(out)


def cp(src, dst_rel):
    d = os.path.join(out, dst_rel)
    os.makedirs(os.path.dirname(d), exist_ok=True)
    shutil.copyfile(src, d)


def cpglob(pattern, dst_dir):
    n = 0
    for f in sorted(glob.glob(pattern)):
        cp(f, os.path.join(dst_dir, os.path.basename(f)))
        n += 1
    return n


cp(os.path.join(REPO, 'LICENSE'), 'license.txt')
for f in ('readme.txt', 'change.log'):
    cp(os.path.join(PE, 'bin', f), f)
for f in ('langs.model.xml', 'stylers.model.xml', 'tabContextMenu_example.xml', 'toolbarButtonsConf_example.xml'):
    cp(os.path.join(PE, 'src', f), f)
cp(os.path.join(a.build, 'bin', 'notepad++.exe'), 'notepad++.exe')
if a.portable:
    cp(os.path.join(INST, 'xml4Config', 'doLocalConf.xml'), 'doLocalConf.xml')


def config_model(colour):
    """Notepad++ copies config.model.xml to config.xml on the first start: the RT colour (dark mode, RT tone,
    its editor theme) or the classic light look (upstream's default). Setup writes the same file."""
    if colour == 'classic':
        dm = '<GUIConfig name="DarkMode" enable="no" colorTone="8" darkThemeName="RT Purple.xml" lightThemeName="" />'
    else:
        i = COLOURS.index(colour)
        dm = ('<GUIConfig name="DarkMode" enable="yes" colorTone="%d" darkThemeName="RT %s.xml" lightThemeName="" />'
              % (8 + i, colour.capitalize()))
    return ('<?xml version="1.0" encoding="UTF-8" ?>\r\n<NotepadPlus>\r\n    <GUIConfigs>\r\n        %s\r\n'
            '    </GUIConfigs>\r\n</NotepadPlus>\r\n' % dm)


with open(os.path.join(out, 'config.model.xml'), 'w', encoding='utf-8', newline='') as f:
    f.write(config_model(a.colour))
counts = {
    'localization': cpglob(os.path.join(INST, 'nativeLang', '*.xml'), 'localization'),
    'autoCompletion': cpglob(os.path.join(INST, 'APIs', '*.xml'), 'autoCompletion'),
    'functionList': cpglob(os.path.join(INST, 'functionList', '*.xml'), 'functionList'),
    'themes': cpglob(os.path.join(INST, 'themes', '*.xml'), 'themes'),
    'userDefineLangs': cpglob(os.path.join(PE, 'bin', 'userDefineLangs', 'markdown._preinstalled*.udl.xml'), 'userDefineLangs'),
}
# Notepad++ RT's own themes (npp-rt\themes) next to upstream's
counts['themes'] += cpglob(os.path.join(REPO, 'npp-rt', 'themes', '*.xml'), 'themes')
if a.plugins and os.path.isdir(a.plugins):
    n = 0
    for d in sorted(os.listdir(a.plugins)):
        src = os.path.join(a.plugins, d)
        if d in INTERNAL or not os.path.isfile(os.path.join(src, d + '.dll')):
            continue
        shutil.copytree(src, os.path.join(out, 'plugins', d))
        n += 1
    counts['plugins'] = n
    lst = os.path.join(a.plugins, '_list', 'nppPluginList.dll')
    if os.path.isfile(lst):
        cp(lst, os.path.join('plugins', 'Config', 'nppPluginList.dll'))
if a.updater and os.path.isdir(a.updater):
    for f in os.listdir(a.updater):
        cp(os.path.join(a.updater, f), os.path.join('updater', f))
if a.shell:
    cp(a.shell, 'NppShellRT.dll')
if a.icons:
    cp(a.icons, 'NppRT-icons.dll')
print(out)
print(' '.join('%s=%d' % kv for kv in counts.items()))
