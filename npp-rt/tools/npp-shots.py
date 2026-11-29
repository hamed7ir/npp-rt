# Notepad++ RT test helper (x64 test build on the build server): starts notepad++.exe, takes screenshots of its
# windows, optionally opens menu commands / dialogs or the editor's right-click menu, then closes it.
# Uses 7-Zip RT's winshot.py (PrintWindow).
#   python -I npp-shots.py <notepad++.exe> <out folder> [file to open] [name=command-id ...] [menu]
#   environment: NPPRT_OLD_DARKMODE=1 makes Notepad++ RT behave like on Windows RT 8.1 (no dark mode API)
import ctypes, os, subprocess, sys, time
sys.path.insert(0, r'F:\7zip-rt\src\7zip-rt\tools')
import winshot as ws
W = ws.W

exe, out = sys.argv[1], sys.argv[2]
args = sys.argv[3:]
files = [x for x in args if '=' not in x and x != 'menu']
steps = [(s, int(v)) for s, v in (x.split('=', 1) for x in args if '=' in x)]
os.makedirs(out, exist_ok=True)
p = subprocess.Popen([exe, '-nosession'] + files)
pid = p.pid
u32 = ws.u32
u32.SendMessageW.argtypes = [W.HWND, W.UINT, W.WPARAM, W.LPARAM]
u32.FindWindowExW.argtypes = [W.HWND, W.HWND, W.LPCWSTR, W.LPCWSTR]
u32.FindWindowExW.restype = W.HWND
try:
    time.sleep(5)
    wins = ws.windows_of(pid)
    main = None
    for i, (h, t, c) in enumerate(wins):
        ws.shot(h, os.path.join(out, 'main-%d.png' % i))
        print('window', i, c, t)
        if c == 'Notepad++ RT':
            main = h
    for name, cmd in steps:
        if main is None:
            break
        u32.PostMessageW(main, 0x0111, cmd, 0)
        time.sleep(3)
        for i, (h, t, c) in enumerate(ws.windows_of(pid)):
            if h != main:
                ws.shot(h, os.path.join(out, '%s-%d.png' % (name, i)))
                print(name, i, c, t)
                u32.PostMessageW(h, 0x0010, 0, 0)
        time.sleep(1)
    if 'menu' in args and main:
        sci = u32.FindWindowExW(main, None, 'Scintilla', None)
        r = W.RECT()
        u32.GetWindowRect(sci, ctypes.byref(r))
        x, y = r.left + 200, r.top + 150
        u32.PostMessageW(sci, 0x007B, sci, (y << 16) | (x & 0xFFFF))   # WM_CONTEXTMENU
        time.sleep(2)
        for i, (h, t, c) in enumerate(ws.windows_of(pid)):
            if c == '#32768':
                ws.shot(h, os.path.join(out, 'menu-%d.png' % i))
                print('menu', i, c)
        u32.keybd_event(0x1B, 0, 0, 0)
        u32.keybd_event(0x1B, 0, 2, 0)
        time.sleep(1)
finally:
    for h, t, c in ws.windows_of(pid):
        u32.PostMessageW(h, 0x0010, 0, 0)
    try:
        p.wait(10)
    except Exception:
        print('still running: pid', pid)
print('exit', p.poll())
