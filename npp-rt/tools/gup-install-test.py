# Notepad++ RT test: installs one plugin with gup.exe exactly the way Plugins Admin calls it, then closes the
# Notepad++ RT that gup starts again afterwards (by PID: only the copy in this test folder).
#   python -I gup-install-test.py <install folder> <plugin list json> <folder-name>
import ctypes, json, os, subprocess, sys, time

inst, lst, name = sys.argv[1], sys.argv[2], sys.argv[3]
e = [p for p in json.load(open(lst, encoding='utf-8'))['npp-plugins'] if p['folder-name'].lower() == name.lower()][0]
exe = os.path.join(inst, 'notepad++.exe')
args = [os.path.join(inst, 'updater', 'gup.exe'), '-unzipTo', exe, os.path.join(inst, 'plugins'),
        '%s %s %s' % (e['folder-name'], e['repository'], e['id'])]
print(' '.join('"%s"' % a for a in args))
t = time.time()
rc = subprocess.call(args, cwd=os.path.join(inst, 'updater'))   # Notepad++ starts it in the updater folder
print('gup rc', rc, '%.1f s' % (time.time() - t))
dll = os.path.join(inst, 'plugins', e['folder-name'], e['folder-name'] + '.dll')
print('installed:', os.path.exists(dll), dll)
time.sleep(4)
out = subprocess.run(['powershell', '-NoProfile', '-Command',
                      "Get-CimInstance Win32_Process -Filter \"Name='notepad++.exe'\" | ForEach-Object { \"$($_.ProcessId)|$($_.ExecutablePath)\" }"],
                     capture_output=True, text=True).stdout
for line in out.split():
    pid, path = line.split('|', 1)
    if os.path.normcase(path) == os.path.normcase(exe):
        print('relaunched by gup: pid', pid)
        sys.path.insert(0, r'F:\7zip-rt\src\7zip-rt\tools')
        import winshot as ws
        for h, ttl, c in ws.windows_of(int(pid)):
            ws.u32.PostMessageW(h, 0x0010, 0, 0)
