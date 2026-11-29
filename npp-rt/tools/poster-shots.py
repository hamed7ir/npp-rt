# Notepad++ RT: the screenshots and icon pictures of the README poster (branding/poster/), from the x64 release build
# (its UI is the arm32 one). PrintWindow (7-Zip RT's tools\winshot.py), window messages only - no input.
#   python -I -X utf8 npp-rt\tools\poster-shots.py <x64 portable folder> <x64 Setup.exe> <release notes .md>
#          <icon sets folder (make-icon-sets.py output)> <work folder> <poster folder> [step ...]
# steps (default all): editors (purple: C++, tabs, function list; teal: Python), menu (the rt look as on RT 8.1:
# NPPRT_OLD_DARKMODE=1, the editor's right-click menu), prefs (Preferences > Dark Mode), update (the update dialog of
# a copy installed with Setup; a stand-in for GitHub on 127.0.0.1 answers with this release and its notes, the check
# compares as 8.9.9), setup (Setup's first page), icons (program icon, program + txt icons in every rt colour).
# Every notepad++ run has its own settings folder in <work>.
import ctypes, hashlib, http.server, json, os, re, shutil, subprocess, sys, threading, time
from ctypes import wintypes as W

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, r'F:\7zip-rt\src\7zip-rt\tools')
sys.path.insert(0, os.path.join(HERE, '..', 'branding'))
import winshot as ws
import icotool

app, setup, notes, sets, work, poster = sys.argv[1:7]
# (update: the task dialog stays light, so the 8.9.9.1 poster shows that feature as a panel; still here by name)
STEPS = set(sys.argv[7:]) or {'editors', 'menu', 'prefs', 'setup', 'icons'}
os.makedirs(work, exist_ok=True)
os.makedirs(poster, exist_ok=True)
SRC = os.path.normpath(os.path.join(HERE, '..', '..'))
NPP = os.path.join(app, 'notepad++.exe')
u32 = ctypes.WinDLL('user32', use_last_error=True)
u32.SetWindowPos.argtypes = [W.HWND, W.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, W.UINT]
u32.PostMessageW.argtypes = [W.HWND, W.UINT, W.WPARAM, W.LPARAM]
u32.SendMessageW.argtypes = [W.HWND, W.UINT, W.WPARAM, W.LPARAM]
u32.SendMessageW.restype = W.LPARAM
u32.GetDlgItem.argtypes = [W.HWND, ctypes.c_int]
u32.GetDlgItem.restype = W.HWND
u32.GetParent.argtypes = [W.HWND]
u32.GetParent.restype = W.HWND
EnumChild = ctypes.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
u32.EnumChildWindows.argtypes = [W.HWND, EnumChild, W.LPARAM]
TONES = ['purple', 'blue', 'teal', 'green', 'orange', 'red', 'pink', 'gray']


def wait_window(pid, cls=None, title=None, timeout=25, child_id=None):
    end = time.time() + timeout
    while time.time() < end:
        for h, t, c in ws.windows_of(pid):
            if (cls is None or c == cls) and (title is None or t.startswith(title)) and \
                    (child_id is None or u32.GetDlgItem(h, child_id)) and u32.IsWindowVisible(h):
                return h
        time.sleep(0.3)
    return None


def close_all(p):
    for _ in range(3):
        for h, t, c in ws.windows_of(p.pid):
            u32.PostMessageW(h, 0x0010, 0, 0)            # WM_CLOSE
        try:
            p.wait(5)
            return
        except subprocess.TimeoutExpired:
            pass
    print('  did not close: stopping it (pid %d, started here)' % p.pid)
    p.kill()


def settings(name, tone):
    """a settings folder whose config.xml is the package's model with dark mode in that rt colour"""
    d = os.path.join(work, 'set-' + name)
    if os.path.exists(d):
        shutil.rmtree(d)   # this script's own folder from an earlier run of it
    os.makedirs(d)
    model = open(os.path.join(app, 'config.model.xml'), encoding='utf-8').read()
    i = TONES.index(tone)
    line = '<GUIConfig name="DarkMode" enable="yes" colorTone="%d" darkThemeName="RT %s.xml" lightThemeName="" />' % (8 + i, tone.title())
    model, n = re.subn(r'<GUIConfig name="DarkMode"[^>]*/>', line, model)
    if n != 1:
        sys.exit('no DarkMode entry in config.model.xml')
    open(os.path.join(d, 'config.xml'), 'w', encoding='utf-8').write(model)
    return d


def editor(main):
    """the visible Scintilla of the main window"""
    found = []

    def cb(h, lp):
        cls = ctypes.create_unicode_buffer(32)
        u32.GetClassNameW(h, cls, 32)
        if cls.value == 'Scintilla' and u32.IsWindowVisible(h) and u32.GetParent(h) == main:
            found.append(h)
        return True
    u32.EnumChildWindows(main, EnumChild(cb), 0)
    return found[0] if found else None


def editor_shot(name, tone, files, line, size, panel=None, env=None, menu=False):
    p = subprocess.Popen([NPP, '-multiInst', '-nosession', '-settingsDir=' + settings(name, tone)] + files, env=env)
    main = wait_window(p.pid, 'Notepad++ RT')
    u32.SetWindowPos(main, None, 40, 40, size[0], size[1], 0x0004)   # SWP_NOZORDER
    time.sleep(2)
    if panel:
        u32.PostMessageW(main, 0x0111, panel, 0)
        time.sleep(2)
    sci = editor(main)
    if sci:
        u32.SendMessageW(sci, 2024, line, 0)                          # SCI_GOTOLINE
        u32.SendMessageW(sci, 2613, max(0, line - 3), 0)              # SCI_SETFIRSTVISIBLELINE
    time.sleep(1.5)
    ws.shot(main, os.path.join(poster, name + '.png'))
    if menu and sci:
        # the editor's right-click menu (WM_CONTEXTMENU at a point of the text) is its own window, #32768; where it
        # opened, relative to the main window, goes into <work>\<name>-menu.txt for the poster
        r = W.RECT()
        u32.GetWindowRect(sci, ctypes.byref(r))
        x, y = r.left + 330, r.top + 110
        u32.PostMessageW(sci, 0x007B, sci, ((y & 0xFFFF) << 16) | (x & 0xFFFF))
        m = wait_window(p.pid, '#32768', timeout=10)
        time.sleep(1.2)
        if m:
            ws.shot(m, os.path.join(poster, name + '-menu.png'))
            mr, wr = W.RECT(), W.RECT()
            u32.GetWindowRect(m, ctypes.byref(mr))
            u32.GetWindowRect(main, ctypes.byref(wr))
            open(os.path.join(work, name + '-menu.txt'), 'w').write('%d %d\n' % (mr.left - wr.left, mr.top - wr.top))
            u32.PostMessageW(m, 0x0100, 0x1B, 0)                      # WM_KEYDOWN Esc to the menu: it closes
            time.sleep(1)
        else:
            print('  no menu window')
    close_all(p)
    print(name)


def sources():
    srcs = os.path.join(work, 'files')
    os.makedirs(srcs, exist_ok=True)
    for f in ('PowerEditor/src/NppRtUpdate.cpp', 'npp-rt/plugins/make-list.py', 'npp-rt/RECIPE.md'):
        shutil.copyfile(os.path.join(SRC, f), os.path.join(srcs, os.path.basename(f)))
    return srcs


def shot_prefs():
    p = subprocess.Popen([NPP, '-multiInst', '-nosession', '-settingsDir=' + settings('prefs', 'purple')])
    wait_window(p.pid, 'Notepad++ RT')
    time.sleep(2)
    main = wait_window(p.pid, 'Notepad++ RT')
    u32.PostMessageW(main, 0x0111, 48011, 0)                         # IDM_SETTING_PREFERENCE
    dlg = wait_window(p.pid, '#32770', child_id=6002)                # IDC_LIST_DLGTITLE
    lst = u32.GetDlgItem(dlg, 6002)
    for i in range(u32.SendMessageW(lst, 0x018B, 0, 0)):             # LB_GETCOUNT
        b = ctypes.create_unicode_buffer(256)
        u32.SendMessageW(lst, 0x0189, i, ctypes.addressof(b))       # LB_GETTEXT
        if b.value.lower().replace('&', '') == 'dark mode':
            u32.SendMessageW(lst, 0x0186, i, 0)                      # LB_SETCURSEL
            u32.SendMessageW(dlg, 0x0111, (1 << 16) | 6002, lst)     # WM_COMMAND LBN_SELCHANGE
            break
    time.sleep(1.5)
    ws.shot(dlg, os.path.join(poster, 'prefs.png'))
    close_all(p)
    print('prefs')


def shot_update():
    setups = {}
    for f in os.listdir(os.path.dirname(setup)):
        if re.match(r'.*-RT-Setup-.*\.exe$', f):
            b = open(os.path.join(os.path.dirname(setup), f), 'rb').read()
            setups[f] = (len(b), hashlib.sha256(b).hexdigest())
    release = {'tag_name': '8.9.9.1', 'html_url': 'https://github.com/hamed7ir/npp-rt/releases/tag/8.9.9.1',
               'body': open(notes, encoding='utf-8').read(),
               'assets': [{'name': n, 'size': s, 'digest': 'sha256:' + h,
                           'browser_download_url': 'https://github.com/hamed7ir/npp-rt/releases/download/8.9.9.1/' + n}
                          for n, (s, h) in setups.items()]}

    class Latest(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            data = json.dumps(release).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a):
            pass

    inst = os.path.join(work, 'installed')
    r = subprocess.run([setup, '--silent', inst, '--colour', 'purple'])
    print('install', r.returncode)
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8765), Latest)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    env = dict(os.environ, NPPRT_UPDATE_URL='http://127.0.0.1:8765/latest', NPPRT_UPDATE_TAG='8.9.9')
    p = subprocess.Popen([os.path.join(inst, 'notepad++.exe'), '-multiInst', '-nosession',
                          '-settingsDir=' + settings('update', 'purple')], env=env)
    d = wait_window(p.pid, '#32770', 'Notepad++ RT update', 40)
    time.sleep(1.5)
    if d:
        ws.shot(d, os.path.join(poster, 'update.png'))
        u32.PostMessageW(d, 0x0400 + 102, 2, 0)                      # TDM_CLICK_BUTTON IDCANCEL ("Later")
        print('update')
    else:
        print('no update dialog')
    time.sleep(1)
    close_all(p)
    srv.shutdown()
    r = subprocess.run([os.path.join(inst, 'uninstall.exe'), '--uninstall', inst, '--silent'])
    print('uninstall', r.returncode)
    time.sleep(4)


def shot_setup():
    p = subprocess.Popen([setup])
    h = wait_window(p.pid, None, None, 30)
    time.sleep(3)
    ws.shot(h, os.path.join(poster, 'setup.png'))
    close_all(p)
    print('setup')


def frame(ico, size):
    imgs = icotool.read_ico(ico)
    return min(imgs, key=lambda im: (abs(im['w'] - size), -im['w']))


def pictures():
    big = frame(os.path.join(sets, '0-purple', 'npp.ico'), 256)
    icotool.write_png(os.path.join(poster, 'icon.png'), big['w'], big['h'], big['rgba'])
    for i, t in enumerate(TONES):
        for stem, size, tag in (('npp', 64, 'app'), ('type1', 48, 'txt')):
            im = frame(os.path.join(sets, '%d-%s' % (i, t), stem + '.ico'), size)
            icotool.write_png(os.path.join(poster, 'colour-%d-%s.png' % (i, tag)), im['w'], im['h'], im['rgba'])
    print('icons')


srcs = sources()
if 'editors' in STEPS:
    editor_shot('editor-purple', 'purple', [os.path.join(srcs, 'RECIPE.md'), os.path.join(srcs, 'make-list.py'),
                                            os.path.join(srcs, 'NppRtUpdate.cpp')], 214, (1120, 660), panel=44084)
    editor_shot('editor-teal', 'teal', [os.path.join(srcs, 'make-list.py')], 54, (1000, 600))
if 'menu' in STEPS:
    editor_shot('editor-rt', 'purple', [os.path.join(srcs, 'NppRtUpdate.cpp')], 330, (1000, 600),
                env=dict(os.environ, NPPRT_OLD_DARKMODE='1'), menu=True)
if 'prefs' in STEPS:
    shot_prefs()
if 'update' in STEPS:
    shot_update()
if 'setup' in STEPS:
    shot_setup()
if 'icons' in STEPS:
    pictures()
print('\n'.join(sorted(os.listdir(poster))))
