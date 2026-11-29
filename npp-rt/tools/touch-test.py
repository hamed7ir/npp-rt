# Notepad++ RT: touch test on a PC without a touch screen, with Windows' touch injection (InjectTouchInput):
#   - press and hold opens the context menu of the editor, of a tab and of the status bar,
#   - a tap moves the caret, a swipe scrolls the editor.
# Starts its own notepad++.exe (a portable copy), keeps it on top while it injects, closes it at the end.
#   python -I touch-test.py <notepad++.exe> <out folder> [old]     old = NPPRT_OLD_DARKMODE=1 (the RT 8.1 paint path)
import ctypes, os, subprocess, sys, time
sys.path.insert(0, r'F:\7zip-rt\src\7zip-rt\tools')
import winshot as ws

W = ws.W
u32 = ws.u32
exe, out = sys.argv[1], sys.argv[2]
old = 'old' in sys.argv[3:]
os.makedirs(out, exist_ok=True)


class POINTER_INFO(ctypes.Structure):
    _fields_ = [('pointerType', ctypes.c_uint32), ('pointerId', ctypes.c_uint32), ('frameId', ctypes.c_uint32),
                ('pointerFlags', ctypes.c_uint32), ('sourceDevice', W.HANDLE), ('hwndTarget', W.HWND),
                ('ptPixelLocation', W.POINT), ('ptHimetricLocation', W.POINT), ('ptPixelLocationRaw', W.POINT),
                ('ptHimetricLocationRaw', W.POINT), ('dwTime', W.DWORD), ('historyCount', ctypes.c_uint32),
                ('InputData', ctypes.c_int32), ('dwKeyStates', W.DWORD), ('PerformanceCount', ctypes.c_uint64),
                ('ButtonChangeType', ctypes.c_int)]


class POINTER_TOUCH_INFO(ctypes.Structure):
    _fields_ = [('pointerInfo', POINTER_INFO), ('touchFlags', ctypes.c_uint32), ('touchMask', ctypes.c_uint32),
                ('rcContact', W.RECT), ('rcContactRaw', W.RECT), ('orientation', ctypes.c_uint32),
                ('pressure', ctypes.c_uint32)]


PT_TOUCH = 2
INRANGE, INCONTACT, DOWN, UPDATE, UP = 0x2, 0x4, 0x10000, 0x20000, 0x40000
u32.InitializeTouchInjection.argtypes = [ctypes.c_uint32, W.DWORD]
u32.InjectTouchInput.argtypes = [ctypes.c_uint32, ctypes.POINTER(POINTER_TOUCH_INFO)]
u32.SendMessageW.argtypes = [W.HWND, W.UINT, W.WPARAM, W.LPARAM]
u32.SendMessageW.restype = ctypes.c_ssize_t
u32.FindWindowExW.argtypes = [W.HWND, W.HWND, W.LPCWSTR, W.LPCWSTR]
u32.FindWindowExW.restype = W.HWND
u32.SetWindowPos.argtypes = [W.HWND, W.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, W.UINT]
u32.ScreenToClient.argtypes = [W.HWND, ctypes.POINTER(W.POINT)]
assert ctypes.sizeof(POINTER_TOUCH_INFO) == (144 if ctypes.sizeof(ctypes.c_void_p) == 8 else 136)


def touch(x, y, flags):
    t = POINTER_TOUCH_INFO()
    t.pointerInfo.pointerType = PT_TOUCH
    t.pointerInfo.pointerFlags = flags
    t.pointerInfo.ptPixelLocation = W.POINT(x, y)
    t.touchMask = 0x7   # contact area, orientation, pressure
    t.rcContact = W.RECT(x - 4, y - 4, x + 4, y + 4)
    t.orientation, t.pressure = 90, 32000
    if not u32.InjectTouchInput(1, ctypes.byref(t)):
        raise OSError('InjectTouchInput failed, error %d' % ctypes.get_last_error())


def hold(x, y, seconds=2.0):
    touch(x, y, DOWN | INRANGE | INCONTACT)
    end = time.time() + seconds
    while time.time() < end:
        time.sleep(0.015)
        touch(x, y, UPDATE | INRANGE | INCONTACT)
    touch(x, y, UP)


def tap(x, y):
    touch(x, y, DOWN | INRANGE | INCONTACT)
    time.sleep(0.05)
    touch(x, y, UP)


def swipe(x, y0, y1, steps=25):
    touch(x, y0, DOWN | INRANGE | INCONTACT)
    for i in range(1, steps + 1):
        time.sleep(0.015)
        touch(x, y0 + (y1 - y0) * i // steps, UPDATE | INRANGE | INCONTACT)
    touch(x, y1, UP)


def rect(h):
    r = W.RECT()
    u32.GetWindowRect(h, ctypes.byref(r))
    return r


def menus(pid):
    return [h for h, t, c in ws.windows_of(pid) if c == '#32768']


def esc():
    for _ in range(2):
        u32.keybd_event(0x1B, 0, 0, 0)
        u32.keybd_event(0x1B, 0, 2, 0)
        time.sleep(0.3)


# a text long enough to scroll
doc = os.path.join(out, 'touch-test.txt')
with open(doc, 'w', encoding='utf-8') as f:
    f.write(''.join('line %d of the notepad++ rt touch test\n' % i for i in range(1, 401)))
env = dict(os.environ)
if old:
    env['NPPRT_OLD_DARKMODE'] = '1'
p = subprocess.Popen([exe, '-nosession', '-multiInst', doc], env=env)
results = []


def check(name, ok, info=''):
    results.append(ok)
    print(('ok   ' if ok else 'FAIL ') + name + ('  (%s)' % info if info else ''), flush=True)


try:
    main = None
    for _ in range(40):
        time.sleep(0.5)
        main = next((h for h, t, c in ws.windows_of(p.pid) if c == 'Notepad++ RT'), None)
        if main:
            break
    if not main:
        raise SystemExit('no Notepad++ RT window')
    time.sleep(2)
    u32.SetWindowPos(main, W.HWND(-1), 100, 60, 1100, 760, 0x0040)   # HWND_TOPMOST, SWP_SHOWWINDOW
    u32.SetForegroundWindow(main)
    time.sleep(1)
    if not u32.InitializeTouchInjection(1, 1):   # TOUCH_FEEDBACK_DEFAULT
        raise SystemExit('InitializeTouchInjection failed, error %d' % ctypes.get_last_error())
    sci = u32.FindWindowExW(main, None, 'Scintilla', None)
    tabs = u32.FindWindowExW(main, None, 'SysTabControl32', None)
    status = u32.FindWindowExW(main, None, 'msctls_statusbar32', None)
    rs, rt, rb = rect(sci), rect(tabs), rect(status)
    print('editor', (rs.left, rs.top, rs.right, rs.bottom), 'tabs', (rt.left, rt.top, rt.right, rt.bottom),
          'status', (rb.left, rb.top, rb.right, rb.bottom), flush=True)

    # Windows refuses injected input without an input desktop (a disconnected remote session): then post the
    # messages press-and-hold becomes for a window that does not handle pointer input itself (right button
    # down + up there), which checks Notepad++'s side of it
    injected = True
    try:
        touch(rs.left + 5, rs.top + 5, DOWN | INRANGE | INCONTACT)
        touch(rs.left + 5, rs.top + 5, UP)
    except OSError as x:
        injected = False
        print('no touch injection here (%s): right-click messages instead, no tap or swipe test' % x, flush=True)
    time.sleep(0.5)

    def press(h, x, y):
        if injected:
            hold(x, y)
            return
        pt = W.POINT(x, y)
        u32.ScreenToClient(h, ctypes.byref(pt))
        lp = (pt.y << 16) | (pt.x & 0xFFFF)
        u32.PostMessageW(h, 0x0204, 0x0002, lp)   # WM_RBUTTONDOWN, MK_RBUTTON
        u32.PostMessageW(h, 0x0205, 0, lp)        # WM_RBUTTONUP

    for name, h, (x, y) in (('editor', sci, ((rs.left + rs.right) // 2, (rs.top + rs.bottom) // 2)),
                            ('tab', tabs, (rt.left + 50, rt.top + 12)),
                            ('status bar', status, (rb.left + 40, (rb.top + rb.bottom) // 2))):
        before = menus(p.pid)
        press(h, x, y)
        time.sleep(1.0)
        new = [m for m in menus(p.pid) if m not in before]
        if new:
            ws.shot(new[0], os.path.join(out, 'hold-%s.png' % name.replace(' ', '-')))
        check('%s opens the %s context menu' % ('press and hold' if injected else 'right click', name), bool(new),
              '%d menu window(s)' % len(new))
        if injected:
            esc()
        u32.PostMessageW(main, 0x001F, 0, 0)   # WM_CANCELMODE closes a menu that is still open
        time.sleep(0.5)

    if injected:
        # tap: the caret goes to the tapped line
        SCI_GETCURRENTPOS, SCI_LINEFROMPOSITION, SCI_GETFIRSTVISIBLELINE, SCI_POSFROMPOINT = 2008, 2166, 2152, 2022
        x, y = rs.left + 150, rs.top + 120
        pt = W.POINT(x, y)
        u32.ScreenToClient(sci, ctypes.byref(pt))
        want = u32.SendMessageW(sci, SCI_LINEFROMPOSITION, u32.SendMessageW(sci, SCI_POSFROMPOINT, pt.x, pt.y), 0)
        tap(x, y)
        time.sleep(0.8)
        got = u32.SendMessageW(sci, SCI_LINEFROMPOSITION, u32.SendMessageW(sci, SCI_GETCURRENTPOS, 0, 0), 0)
        check('a tap puts the caret on the tapped line', got == want, 'line %d, tapped %d' % (got, want))

        # swipe up: the text scrolls down
        first = u32.SendMessageW(sci, SCI_GETFIRSTVISIBLELINE, 0, 0)
        swipe((rs.left + rs.right) // 2, rs.bottom - 60, rs.top + 60)
        time.sleep(1.5)
        after = u32.SendMessageW(sci, SCI_GETFIRSTVISIBLELINE, 0, 0)
        check('a swipe scrolls the editor', after > first, 'first visible line %d -> %d' % (first, after))
        ws.shot(main, os.path.join(out, 'after-swipe.png'))
finally:
    for h, t, c in ws.windows_of(p.pid):
        u32.PostMessageW(h, 0x0010, 0, 0)
    try:
        p.wait(10)
    except Exception:
        p.kill()   # our own process
        print('killed pid', p.pid)
print('%d of %d ok' % (sum(results), len(results)))
sys.exit(0 if results and all(results) else 1)
