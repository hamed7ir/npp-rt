# Notepad++ RT: writes npp-rt\PLUGINS.md - every plugin of upstream's plugin lists with its arm32 status.
#   python -I npp-rt\plugins\report.py <meta dir with all.json + gh.json> <results.json> [<more results.json> ...]
# Results of later runs (cmake builds, fixes) win over earlier ones.
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import recipes_load
RECIPES = recipes_load.load()

HERE = os.path.dirname(os.path.abspath(__file__))
meta = sys.argv[1]
allp = json.load(open(os.path.join(meta, 'all.json')))
gh = json.load(open(os.path.join(meta, 'gh.json')))
res = {}
for f in sys.argv[2:]:
    for k, v in json.load(open(f)).items():
        if k not in res or v['rc'] == 0 or res[k]['rc'] != 0:
            res[k] = v
BINARY_ONLY = {'AutoSave', 'LanguageHelp', 'MenuIcons', 'OpenSelection', 'RunMe', 'TakeNotes', 'TopMost',
               'BookmarksDook', 'MoarFavorites', 'PlanetCNCNpp32', 'PlanetCNCNpp64', 'RegexTrainer', 'DarkTheme'}
WHY = {
    'MarkdownReader': 'needs webview2. there is no webview2 on rt.',
    'NMD': 'needs webview2. there is no webview2 on rt.',
    'Markdown_with_Mermaid': 'needs webview2. there is no webview2 on rt.',
    'mdnotepad': 'needs webview2. there is no webview2 on rt.',
    'EnhanceAnyLexer': 'written in v. no arm32 windows v compiler.',
    'MahiMarkD++': 'rust, but a webview2 viewer: its webview2-com crate needs microsoft\'s webview2 loader, which has no arm32 build.',
    'BunyanLogViewer': 'its source repository is gone.',
}
# the off-github plugins without c/c++ source (npp-rt\..\plugins-sf\SOURCES.md, checked 11-26)
for n in ('ColorPicker', 'AutoCodepage', 'AutoEolFormat', 'CustomLineNumbers', 'ExtSettings', 'NppCalc'):
    WHY[n] = 'written in delphi. no compiler makes arm32 windows desktop code.'
for n in ('FingerText', 'lexamples', 'TagLEET', 'NppTFS', 'MusicPlaye_1.0.11x86r', 'MusicPlayer_1.0.11x64', 'Linefilter3',
          'SherloXplorer', 'ImgTag', 'QuickOpenPlugin', 'XPatherizerNPP', 'GrepBugsPluginNpp', 'NppScripts', 'deckcheck',
          'JsMapParser.NppPlugin'):
    WHY[n] = 'a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not.'
for n in ('rdmd-en-x64', 'rdmd-en-x86', 'rdmd-ja-x64', 'rdmd-ja-x86'):
    WHY[n] = 'written in d. no arm32 windows d compiler.'
for n in ('SQLinFormNpp', 'SQLinFormNpp64'):
    WHY[n] = 'closed source (java).'
for n in ('ShtirlitzNppPlugin', 'NppVoicePlugin'):
    WHY[n] = 'no source code published (binary only).'


def lang(g):
    e = g['languages']['edges'] if g else []
    return e[0]['node']['name'] if e else ''


rows = {'built': [], 'later': [], 'no': []}
for name, e in sorted(allp.items(), key=lambda x: x[0].lower()):
    g = gh.get(e['gh']) if e['gh'] else None
    r = res.get(name)
    rec = RECIPES.get(name, {})
    if rec.get('list') is False:
        why = rec.get('why', 'not offered.')
        (rows['later'] if why.rstrip().endswith('later.') else rows['no']).append((name, e['name'], e['ver'], why))
        continue
    if r and r['rc'] == 0:
        rows['built'].append((name, e['name'], rec.get('version', e['ver']), rec.get('note', '')))
        continue
    l = lang(g)
    if name in WHY:
        why = WHY[name]
        (rows['later'] if 'later' in why else rows['no']).append((name, e['name'], e['ver'], why))
    elif name in BINARY_ONLY:
        rows['no'].append((name, e['name'], e['ver'], 'no source code published (binary only).'))
    elif l == 'C#' or (g is None and name in ('3P', 'MarkdownViewerPlusPlus', 'NppToolBucket', 'PoorMansTSqlFormatterNppPlugin', 'CSScriptNpp')):
        rows['no'].append((name, e['name'], e['ver'], 'a .net plugin (c#, dllexport). those need .net native exports, which arm32 .net has not.'))
    elif l in ('Pascal', 'Delphi'):
        rows['no'].append((name, e['name'], e['ver'], 'written in pascal/delphi. no compiler makes arm32 windows desktop code.'))
    elif g is None:
        rows['later'].append((name, e['name'], e['ver'], 'source not on github (' + (e['home'] or 'no homepage') + '). later.'))
    elif r:
        kind = r['line'].split()[0]
        why = {'NOPROJ': 'needs its own build (cmake or other). later.', 'FAIL-CC': 'does not compile with clang yet. later.',
               'FAIL-RC': 'resource script problem. later.', 'FAIL-LINK': 'link problem. later.',
               'FAIL-CMAKE': 'cmake setup fails. later.', 'FAIL-BUILD': 'cmake build fails. later.'}.get(kind, kind)
        rows['later'].append((name, e['name'], e['ver'], why))
    else:
        rows['later'].append((name, e['name'], e['ver'], 'not tried yet.'))
out = ['# notepad++ rt plugins', '',
       'upstream\'s plugins admin list has %d plugins. this is where each one is for arm32.' % len(allp), '',
       '- built: %d. they are in the arm32 plugin list of plugins admin.' % len(rows['built']),
       '- later: %d. they could work, they need more work first.' % len(rows['later']),
       '- not possible: %d. the reason is next to each one.' % len(rows['no']), '',
       'the three plugins upstream ships (mime tools, converter, nppexport) come with setup.',
       'this list is for arm32. on x64, plugins admin shows upstream\'s own x64 plugin list.', '']
for key, title in (('built', 'built'), ('later', 'later'), ('no', 'not possible')):
    if not rows[key]:
        continue
    out += ['## ' + title, '', '| plugin | version | note |', '|---|---|---|']
    for name, disp, ver, why in rows[key]:
        out.append('| %s | %s | %s |' % (disp if disp == name else '%s (%s)' % (disp, name), ver, why))
    out.append('')
p = os.path.join(HERE, '..', 'PLUGINS.md')
open(p, 'w', encoding='utf-8', newline='\n').write('\n'.join(out))
print('built %d, later %d, not possible %d -> %s' % (len(rows['built']), len(rows['later']), len(rows['no']), os.path.normpath(p)))
