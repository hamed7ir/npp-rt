# The update check (series 0019) against a fake GitHub release on 127.0.0.1: an x64 copy installed with Setup (so
# "Update now" is possible), NPPRT_UPDATE_URL pointing at the fake releases/latest. For each case: start notepad++,
# read the buttons of the "Notepad++ RT update" task dialog, press "Later", close notepad++. "Update now" = the check
# found this CPU's Setup; "Open the release page" = it did not. Nothing is downloaded or run.
#   python -X utf8 npp-rt\tools\update-check-test.py <Npp-RT-Setup-<ver>-x64.exe> <test install folder>
# (uses 7-Zip RT's tools\winshot.py, like npp-shots.py)
import ctypes, http.server, json, os, subprocess, sys, threading, time
from ctypes import wintypes as W
sys.path.insert(0, r'F:\7zip-rt\src\7zip-rt\tools')
import winshot as ws

u32 = ws.u32
EnumChild = ctypes.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
u32.EnumChildWindows.argtypes = [W.HWND, EnumChild, W.LPARAM]
u32.GetClassNameW.argtypes = [W.HWND, W.LPWSTR, ctypes.c_int]
setup, inst = sys.argv[1], sys.argv[2]
PORT = 8765
BASE = 'http://127.0.0.1:%d/' % PORT
SHA = 'ab' * 32


def asset(name):
    return {'name': name, 'browser_download_url': BASE + 'dl/' + name, 'size': 1234, 'digest': 'sha256:' + SHA}


CASES = [
    ('new name', ['Npp-RT-Setup-8.9.9.2-arm32.exe', 'Npp-RT-Setup-8.9.9.2-x64.exe', 'Npp-RT-8.9.9.2-x64-portable.zip'], 'Update now'),
    ('renamed ++', ['Notepad..-RT-Setup-8.9.9.2-arm32.exe', 'Notepad..-RT-Setup-8.9.9.2-x64.exe'], 'Update now'),
    ('arm32 only', ['Npp-RT-Setup-8.9.9.2-arm32.exe', 'Npp-RT-8.9.9.2-x64-portable.zip'], 'Open the release page'),
    ('path in name', ['..\\..\\evil-RT-Setup-8.9.9.2-x64.exe', 'x/y-RT-Setup-8.9.9.2-x64.exe'], 'Open the release page'),
]
current = {}


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/latest':
            b = json.dumps(current['json']).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(b)))
            self.end_headers()
            self.wfile.write(b)
            current['hits'] = current.get('hits', 0) + 1
        else:
            current.setdefault('other', []).append(self.path)   # a download would land here: must not happen
            self.send_response(404)
            self.end_headers()

    def log_message(self, *a):
        pass


srv = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()


def child_texts(h):
    out = []

    def cb(ch, lp):
        cls = ctypes.create_unicode_buffer(64)
        u32.GetClassNameW(ch, cls, 64)
        b = ctypes.create_unicode_buffer(512)
        u32.GetWindowTextW(ch, b, 512)
        if cls.value == 'Button' and b.value:
            out.append(b.value)
        return True
    u32.EnumChildWindows(h, EnumChild(cb), 0)
    return out


# install (silent, like setup-test.ps1)
p = subprocess.run([setup, '--silent', inst, '--colour', 'purple'])
print('install exit', p.returncode)
exe = os.path.join(inst, 'notepad++.exe')
settings = os.path.join(os.path.dirname(inst), 'upd-settings')
os.makedirs(settings, exist_ok=True)
fails = 0
for name, names, want in CASES:
    current.clear()
    current['json'] = {'tag_name': '8.9.9.2', 'html_url': BASE + 'page', 'body': 'test notes for ' + name,
                       'assets': [asset(n) for n in names]}
    env = dict(os.environ, NPPRT_UPDATE_URL=BASE + 'latest')
    np = subprocess.Popen([exe, '-multiInst', '-nosession', '-settingsDir=' + settings], env=env)
    buttons, t0 = None, time.time()
    while time.time() - t0 < 30 and buttons is None:
        time.sleep(0.5)
        for h, t, c in ws.windows_of(np.pid):
            if c == '#32770' and t == 'Notepad++ RT update' and u32.IsWindowVisible(h):
                time.sleep(0.5)
                buttons = child_texts(h)
                u32.PostMessageW(h, 0x0400 + 102, 2, 0)   # TDM_CLICK_BUTTON IDCANCEL = "Later"
                break
    ok = buttons is not None and want in buttons and not current.get('other')
    fails += not ok
    print('%-4s %-13s buttons %s (want "%s"), api hits %s, other requests %s'
          % ('ok' if ok else 'FAIL', name, buttons, want, current.get('hits', 0), current.get('other', [])))
    time.sleep(1)
    for h, t, c in ws.windows_of(np.pid):
        if c == 'Notepad++ RT':
            u32.PostMessageW(h, 0x0010, 0, 0)   # WM_CLOSE
    try:
        np.wait(15)
    except subprocess.TimeoutExpired:
        print('     notepad++ did not close: stopping PID', np.pid)
        np.kill()
        np.wait(5)
srv.shutdown()
# uninstall (silent, like setup-test.ps1)
p = subprocess.run([os.path.join(inst, 'uninstall.exe'), '--uninstall', inst, '--silent'])
print('uninstall exit', p.returncode)
time.sleep(4)
print('install folder left:', os.path.exists(inst))
print('ALL OK' if not fails else '%d FAILED' % fails)
