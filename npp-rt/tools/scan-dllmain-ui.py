# Notepad++ RT: heuristic scan - which offered ARM32 plugins show UI, start processes, wait or set up COM in DllMain
# (DLL_PROCESS_ATTACH / DETACH, each case up to its break), directly or one call deep. A message box in DllMain hangs
# Notepad++ RT on a tablet: the touch keyboard's text service (tiptsf) makes a COM call from it, the threads that call
# needs wait for the loader lock, and the main window never comes up (GOnpp, kit 8 dump). Prints candidates to read
# by hand (a function name used by several sources gives false hits).
#   python -I npp-rt\tools\scan-dllmain-ui.py      (needs the plugin sources and out\plugins-arm-plain\_list)
import json, os, re, sys

SRC = 'F:/npp-rt/plugins'
EXTRA = 'F:/npp-rt/plugins-sf'
sys.path.insert(0, 'F:/npp-rt/src/npp-rt/plugins')
import recipes_load

recipes = recipes_load.load()
fl = json.load(open(os.path.join(SRC, 'fetch-log.json'), encoding='utf-8'))
pairs = {name: os.path.join(SRC, f['repo'].replace('/', '__')) for f in fl for name in f['plugins']}
for d in os.listdir(EXTRA):
    if os.path.isdir(os.path.join(EXTRA, d)) and d not in ('_dl', '_tools'):
        pairs[d] = os.path.join(EXTRA, d)
lst = json.load(open('F:/npp-rt/out/plugins-arm-plain/_list/pl.arm32.json', encoding='utf-8'))
offered = [p['folder-name'] for p in lst['npp-plugins']]

BAD = re.compile(r'\b(MessageBox\w*|DialogBox\w*|CreateDialog\w*|CreateWindow\w*|ShellExecute\w*|CreateProcess\w*|'
                 r'CoCreateInstance|CoInitialize\w*|OleInitialize|WaitForSingleObject|WaitForMultipleObjects|'
                 r'CreateThread|_beginthread\w*|SendMessage\w*|LoadLibrary\w*|DestroyWindow|EndDialog|::show\w*)\s*\(')
CALL = re.compile(r'\b([A-Za-z_][A-Za-z0-9_:]*)\s*\(')
SKIP = {'if', 'switch', 'while', 'for', 'return', 'sizeof', 'case', 'DisableThreadLibraryCalls', 'UNREFERENCED_PARAMETER'}


def sources(repo):
    for r, ds, fs in os.walk(repo):
        ds[:] = [d for d in ds if d not in ('.git', 'test', 'tests')]
        for f in fs:
            if f.lower().endswith(('.c', '.cpp', '.cc', '.cxx', '.h', '.hpp')):
                p = os.path.join(r, f)
                try:
                    yield p, open(p, encoding='latin-1').read()
                except OSError:
                    pass


def body_after(text, pos, n=4000):
    # from a definition's opening brace to its matching closing brace (or n chars)
    i = text.find('{', pos)
    if i < 0:
        return ''
    depth = 0
    for j in range(i, min(len(text), i + n)):
        if text[j] == '{':
            depth += 1
        elif text[j] == '}':
            depth -= 1
            if depth == 0:
                return text[i:j + 1]
    return text[i:i + n]


for name in offered:
    repo = recipes.get(name, {}).get('src')
    repo = os.path.join(SRC, repo) if repo else pairs.get(name)
    if not repo or not os.path.isdir(repo):
        print('?? no source for', name)
        continue
    files = list(sources(repo))
    hits = []
    for p, t in files:
        for m in re.finditer(r'case\s+DLL_PROCESS_(ATTACH|DETACH)\s*:', t):
            end = len(t)
            nxt = re.search(r'\bbreak\s*;|\bcase\s+DLL_|\bdefault\s*:', t[m.end():])
            if nxt:
                end = m.end() + nxt.start()
            block = t[m.end():end]
            for b in BAD.finditer(block):
                hits.append('%s %s: %s' % (m.group(1), os.path.basename(p), b.group(1)))
            for c in set(x for x in CALL.findall(block) if x.split('::')[-1] not in SKIP):
                fn = c.split('::')[-1]
                if BAD.match(fn + '('):
                    continue
                dre = re.compile(r'^[\w:<>\*&\s]*\b' + re.escape(fn) + r'\s*\([^;{]*\)\s*(const\s*)?\{', re.M)
                for q, u in files:
                    for d in dre.finditer(u):
                        for b in BAD.finditer(body_after(u, d.start())):
                            hits.append('%s %s -> %s (%s): %s' % (m.group(1), os.path.basename(p), fn,
                                                                  os.path.basename(q), b.group(1)))
    if hits:
        print('== %s' % name)
        for h in sorted(set(hits))[:12]:
            print('   ' + h)
