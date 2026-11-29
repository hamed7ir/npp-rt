# Notepad++ RT: plugin smoke test (x64 test build on the build server). Starts notepad++.exe of a portable copy
# with all its plugins, records every dialog that comes up while it starts and while it closes (title, text,
# screenshot) and answers it (No to "remove this plugin?" and to "save?", otherwise OK), then lists the Plugins
# menu: a plugin with an entry there loaded.
#   python -I plugin-smoke.py <portable folder> <out folder> [seconds to watch the start, default 90]
import ctypes, json, os, subprocess, sys, time
sys.path.insert(0, r'F:\7zip-rt\src\7zip-rt\tools')
import winshot as ws

W = ws.W
u32 = ws.u32
folder, out = sys.argv[1], sys.argv[2]
watch = int(sys.argv[3]) if len(sys.argv) > 3 else 90
os.makedirs(out, exist_ok=True)
EnumChild = ctypes.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
u32.EnumChildWindows.argtypes = [W.HWND, EnumChild, W.LPARAM]
u32.SendMessageW.argtypes = [W.HWND, W.UINT, W.WPARAM, W.LPARAM]
u32.SendMessageW.restype = ctypes.c_ssize_t
u32.GetMenu.argtypes = [W.HWND]
u32.GetMenu.restype = W.HMENU
u32.GetSubMenu.argtypes = [W.HMENU, ctypes.c_int]
u32.GetSubMenu.restype = W.HMENU
u32.GetMenuItemCount.argtypes = [W.HMENU]
u32.GetMenuStringW.argtypes = [W.HMENU, W.UINT, W.LPWSTR, ctypes.c_int, W.UINT]


def text_of(h):
    n = u32.SendMessageW(h, 0x000E, 0, 0)   # WM_GETTEXTLENGTH
    b = ctypes.create_unicode_buffer(n + 1)
    u32.SendMessageW(h, 0x000D, n + 1, ctypes.cast(b, ctypes.c_void_p).value)   # WM_GETTEXT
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


def answer(h):
    if os.environ.get('NPPRT_SMOKE_ANSWER') == 'close':   # close every dialog (as Esc or its X button would)
        u32.PostMessageW(h, 0x0010, 0, 0)
        return 'WM_CLOSE'
    kids = children(h)
    buttons = {t.replace('&', '').lower(): c for c, cls, t in kids if cls == 'Button'}
    for want in ('no', "don't save", 'ok', 'close', 'cancel'):
        if want in buttons:
            u32.PostMessageW(buttons[want], 0x00F5, 0, 0)   # BM_CLICK
            return want
    u32.PostMessageW(h, 0x0010, 0, 0)
    return 'WM_CLOSE'


seen, dialogs = set(), []


def handle_dialogs(pid, phase):
    new = 0
    for h, title, cls in ws.windows_of(pid):
        if cls != '#32770' or h in seen:
            continue
        seen.add(h)
        new += 1
        body = ' | '.join(t for c, k, t in children(h) if k == 'Static' and t.strip())
        shot = os.path.join(out, '%s-%02d.png' % (phase, len(dialogs)))
        ws.shot(h, shot)
        time.sleep(0.2)
        did = answer(h)
        dialogs.append({'phase': phase, 'title': title, 'text': body, 'answer': did, 'shot': os.path.basename(shot)})
        print('%s dialog "%s": %s -> %s' % (phase, title, body[:160], did), flush=True)
    return new


def plugins_menu(main):
    m = u32.GetMenu(main)
    names = []
    for i in range(u32.GetMenuItemCount(m)):
        b = ctypes.create_unicode_buffer(128)
        u32.GetMenuStringW(m, i, b, 128, 0x400)   # MF_BYPOSITION
        if b.value.replace('&', '') == 'Plugins':
            sub = u32.GetSubMenu(m, i)
            for j in range(u32.GetMenuItemCount(sub)):
                b2 = ctypes.create_unicode_buffer(256)
                u32.GetMenuStringW(sub, j, b2, 256, 0x400)
                if b2.value and u32.GetSubMenu(sub, j):
                    names.append(b2.value.replace('&', ''))
    return names


exe = os.path.join(folder, 'notepad++.exe')
CDB = r'D:\Windows Kits\10\Debuggers\x64\cdb.exe'
if '--cdb' in sys.argv:
    # under cdb: a heap corruption or crash logs the stacks (and a dump) to cdb.log; notepad++ is cdb's child
    dmp = os.path.join(out, 'crash.dmp').replace('\\', '/')   # cdb reads \t, \n ... in -c as escapes
    cmds = ('sxe -c "kb 60; g" bpe; sxe -c "~*kb 40; .dump /ma %s; qd" c0000374; '
            'sxe -c "~*kb 40; .dump /ma %s; qd" av; sxe -c "kb 300; .dump /ma %s; qd" sov; g' % (dmp, dmp, dmp))
    # NPPRT_SMOKE_CDB: more cdb commands before those (breakpoints, exception logging) to trace a problem
    cmds = os.environ.get('NPPRT_SMOKE_CDB', '') + cmds
    dbg = subprocess.Popen([CDB, '-G', '-lines', '-c', cmds, exe, '-nosession', '-multiInst'], cwd=folder,
                           stdout=open(os.path.join(out, 'cdb.log'), 'w'), stderr=subprocess.STDOUT)

    class Child:   # the notepad++.exe that cdb started
        def __init__(self):
            self.pid = None
            for _ in range(60):
                time.sleep(0.5)
                r = subprocess.run(['powershell', '-NoProfile', '-Command', '(Get-CimInstance Win32_Process -Filter '
                                    '"ParentProcessId=%d AND Name=\'notepad++.exe\'").ProcessId' % dbg.pid],
                                   capture_output=True, text=True)
                if r.stdout.strip().isdigit():
                    self.pid = int(r.stdout.strip())
                    break

        def poll(self):
            return dbg.poll()

        def kill(self):
            dbg.kill()
    p = Child()
else:
    p = subprocess.Popen([exe, '-nosession', '-multiInst'], cwd=folder)
main, quiet, t0, menu = None, 0, time.time(), []
try:
    while time.time() - t0 < watch:
        time.sleep(1)
        n = handle_dialogs(p.pid, 'start')
        main = main or next((h for h, t, c in ws.windows_of(p.pid) if c == 'Notepad++ RT'), None)
        quiet = 0 if n else quiet + 1
        if main and quiet >= 15:
            break
    menu = plugins_menu(main) if main else []
    print('plugins menu: %d plugin submenus' % len(menu), flush=True)
    if main:
        ws.shot(main, os.path.join(out, 'main.png'))
        u32.PostMessageW(main, 0x0010, 0, 0)
    t1 = time.time()
    while p.poll() is None and time.time() - t1 < 60:
        time.sleep(1)
        handle_dialogs(p.pid, 'close')
finally:
    if p.poll() is None:
        # it did not close: the stacks of all its threads (cdb, non-invasive) show which plugin holds it
        cdb = CDB
        if os.path.exists(cdb) and '--cdb' not in sys.argv:
            r = subprocess.run([cdb, '-pv', '-p', str(p.pid), '-y', folder, '-c', '~*k 30; qd'], capture_output=True,
                               text=True, errors='replace', timeout=180)
            open(os.path.join(out, 'hang-stacks.txt'), 'w', encoding='utf-8').write(r.stdout)
            print('stacks of the hung process -> hang-stacks.txt')
        p.kill()   # our own process
        print('killed pid %d (did not close in time)' % p.pid)
json.dump({'dialogs': dialogs, 'menu': menu, 'exit': p.poll()}, open(os.path.join(out, 'smoke.json'), 'w'), indent=1)
print('%d dialogs, %d plugin submenus, exit code %s' % (len(dialogs), len(menu), p.poll()))
