# Patch 0008 on an x64 test copy: a plugin's access violation (setInfo, NPPN_READY, every SCN_UPDATEUI, its menu
# command) gives one "Plugin Crash" message (turned off + exception + dump) and Notepad++ RT keeps running and closes
# normally. Without 0008 each of these ends the program. The test copy: an x64 portable Notepad++ RT with
# plugins\CrashTestAV\CrashTestAV.dll (CrashTestAV.cpp next to this file, built for x64). Pictures of the messages go
# to <copy>-shots. Needs winshot.py (7-Zip RT's tools folder).
#   python -I crash-guard-test.py <test copy>
import ctypes, glob, json, os, subprocess, sys, time
sys.path.insert(0, r'F:\7zip-rt\src\7zip-rt\tools')
import winshot as ws

W, u32 = ws.W, ws.u32
NPP = sys.argv[1] if len(sys.argv) > 1 else r'F:\npp-rt\test\crash-x64'
EnumChild = ctypes.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
u32.EnumChildWindows.argtypes = [W.HWND, EnumChild, W.LPARAM]
u32.SendMessageW.argtypes = [W.HWND, W.UINT, W.WPARAM, W.LPARAM]
u32.SendMessageW.restype = ctypes.c_ssize_t
u32.PostMessageW.argtypes = [W.HWND, W.UINT, W.WPARAM, W.LPARAM]
u32.FindWindowExW.argtypes = [W.HWND, W.HWND, W.LPCWSTR, W.LPCWSTR]
u32.FindWindowExW.restype = W.HWND
u32.GetMenu.argtypes = [W.HWND]
u32.GetMenu.restype = W.HMENU
u32.GetSubMenu.argtypes = [W.HMENU, ctypes.c_int]
u32.GetSubMenu.restype = W.HMENU
u32.GetMenuItemCount.argtypes = [W.HMENU]
u32.GetMenuItemID.argtypes = [W.HMENU, ctypes.c_int]
u32.GetMenuItemID.restype = W.UINT
u32.GetMenuStringW.argtypes = [W.HMENU, W.UINT, W.LPWSTR, ctypes.c_int, W.UINT]


def text_of(h):
    n = u32.SendMessageW(h, 0x000E, 0, 0)
    b = ctypes.create_unicode_buffer(n + 1)
    u32.SendMessageW(h, 0x000D, n + 1, ctypes.cast(b, ctypes.c_void_p).value)
    return b.value


def children(h):
    res = []

    def cb(c, _):
        cls = ctypes.create_unicode_buffer(64)
        u32.GetClassNameW(c, cls, 64)
        res.append((c, cls.value, text_of(c)))
        return True
    u32.EnumChildWindows(h, EnumChild(cb), 0)
    return res


def dialogs(pid, seen):
    got = []
    for h, title, cls in ws.windows_of(pid):
        if cls != '#32770' or h in seen:
            continue
        seen.add(h)
        kids = children(h)
        got.append({'title': title, 'text': ' | '.join(t for c, k, t in kids if k == 'Static' and t.strip())})
        if title == 'Plugin Crash':   # the dark message box paints its text: keep a picture of it
            ws.shot(h, r'' + NPP + r'-shots\%s-%d.png' % (os.environ.get('NPPRT_CRASHTEST_RUN', 'x'), len(seen)))
            time.sleep(0.3)
        ok = [c for c, k, t in kids if k == 'Button' and t.replace('&', '').lower() in ('ok', 'no')]
        if ok:
            u32.PostMessageW(ok[0], 0x00F5, 0, 0)
    return got


def menu_item(main, submenu, item):
    m = u32.GetMenu(main)
    for i in range(u32.GetMenuItemCount(m)):
        b = ctypes.create_unicode_buffer(128)
        u32.GetMenuStringW(m, i, b, 128, 0x400)
        if b.value.replace('&', '') != 'Plugins':
            continue
        plug = u32.GetSubMenu(m, i)
        for j in range(u32.GetMenuItemCount(plug)):
            b2 = ctypes.create_unicode_buffer(256)
            u32.GetMenuStringW(plug, j, b2, 256, 0x400)
            if b2.value.replace('&', '') == submenu:
                sub = u32.GetSubMenu(plug, j)
                for k in range(u32.GetMenuItemCount(sub)):
                    b3 = ctypes.create_unicode_buffer(256)
                    u32.GetMenuStringW(sub, k, b3, 256, 0x400)
                    if b3.value.split('\t')[0].replace('&', '') == item:
                        return u32.GetMenuItemID(sub, k)
    return None


def run(mode):
    env = dict(os.environ, NPPRT_CRASHTEST=mode)
    dumps_before = set(glob.glob(NPP + r'\dumps\*.dmp'))
    p = subprocess.Popen([NPP + r'\notepad++.exe', '-nosession', '-multiInst'], cwd=NPP, env=env)
    seen, got, main, t0 = set(), [], None, time.time()
    try:
        while time.time() - t0 < 20:
            time.sleep(1)
            got += dialogs(p.pid, seen)
            main = main or next((h for h, t, c in ws.windows_of(p.pid) if c == 'Notepad++ RT'), None)
            if main and time.time() - t0 > 6:
                break
        if main and mode == 'command':
            cid = menu_item(main, 'CrashTestAV', 'Crash test AV')
            if cid:
                for _ in range(2):   # twice: the second must do nothing (turned off)
                    u32.PostMessageW(main, 0x0111, cid, 0)
                    time.sleep(2)
                    got += dialogs(p.pid, seen)
        if main:
            sci = u32.FindWindowExW(main, None, 'Scintilla', None)
            for k in range(20):   # typing (WM_CHAR, no pointers across processes): SCN_UPDATEUI each time
                u32.PostMessageW(sci, 0x0102, ord('a') + k % 26, 0)
            time.sleep(2)
            got += dialogs(p.pid, seen)
            u32.SendMessageW(sci, 2004, 0, 0)   # SCI_CLEARALL, so close does not ask to save
            u32.SendMessageW(sci, 2175, 0, 0)   # SCI_EMPTYUNDOBUFFER
            u32.SendMessageW(sci, 2014, 0, 0)   # SCI_SETSAVEPOINT
            u32.PostMessageW(main, 0x0010, 0, 0)
        t2 = time.time()
        while p.poll() is None and time.time() - t2 < 20:
            time.sleep(1)
            got += dialogs(p.pid, seen)
    finally:
        killed = p.poll() is None
        if killed:
            p.kill()   # our own process
    new_dumps = sorted(set(glob.glob(NPP + r'\dumps\*.dmp')) - dumps_before)
    crashes = [d for d in got if d['title'] == 'Plugin Crash']
    res = {'mode': mode, 'main_window': bool(main), 'exit': p.poll(), 'killed': killed, 'crash_dialogs': len(crashes),
           'dialogs': got, 'new_dumps': [os.path.basename(d) for d in new_dumps]}
    print(json.dumps(res, indent=1), flush=True)
    return res


os.makedirs(r'' + NPP + r'-shots', exist_ok=True)
results = []
for m in ('setinfo', 'ready', 'updateui', 'command'):
    os.environ['NPPRT_CRASHTEST_RUN'] = m
    results.append(run(m))
ok = all(r['main_window'] and r['exit'] == 0 and not r['killed'] and r['crash_dialogs'] == 1 and r['new_dumps']
         for r in results)
print('RESULT', 'ok' if ok else 'FAIL')
