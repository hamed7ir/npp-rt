# Notepad++ RT: builds WinGUp (gup.exe, Notepad++'s updater; Plugins Admin installs and removes plugins through it)
# for ARM32 (or x64 for tests) without CMake/MSBuild: libcurl (Schannel, static, like upstream's CMake options in
# wingup's CI), ZipLib with zlib/lzma/bzip2, and GUP itself, one clang-cl per file, linked with lld-link.
#   python -I npp-rt\build\gupbuild.py <wingup source> [--arch arm|x64] [--out DIR] [--jobs N] [--variant plain|thinlto]
# Output: <out>\gup-<arch>-<variant>\bin\gup.exe (+ gup.xml, LICENSE, README.md, updater.ico for the package).
import argparse, glob, hashlib, os, shutil, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build as B

ap = argparse.ArgumentParser()
ap.add_argument('src')
ap.add_argument('--arch', default='arm', choices=('arm', 'x64'))
ap.add_argument('--variant', default='plain', choices=('plain', 'thinlto'))
ap.add_argument('--out', default=r'F:\npp-rt\out')
ap.add_argument('--jobs', type=int, default=8)
a = ap.parse_args()
B.below_normal()
S = os.path.abspath(a.src)
root = os.path.join(a.out, 'gup-%s-%s' % (a.arch, a.variant))
os.makedirs(os.path.join(root, 'bin'), exist_ok=True)

base = ['--target=' + B.TRIPLE[a.arch], '-vctoolsdir', B.VC, '-winsdkdir', B.SDK, '-winsdkversion', B.SDKINC,
        '/nologo', '-Brepro', '-Z7', '/MT', '/O2', '/Gy', '/Gw', '/utf-8', '-Wno-everything',
        '-DWIN32', '-D_WINDOWS', '-DNDEBUG', '-D_CRT_SECURE_NO_WARNINGS', '-D_CRT_NONSTDC_NO_DEPRECATE']
if a.arch == 'arm':
    base += B.ARM_LOOP_IDIOM_C   # the rt2.4 catch handler trap (build.py)
if a.variant == 'thinlto':
    base += ['-flto=thin']
C = os.path.join(S, 'curl')
curl_defs = ['BUILDING_LIBCURL', 'CURL_STATICLIB', 'USE_SCHANNEL', 'USE_WINDOWS_SSPI', 'USE_IPV6', 'UNICODE', '_UNICODE',
             'CURL_DISABLE_LDAP', 'CURL_DISABLE_LDAPS', 'CURL_DISABLE_DICT', 'CURL_DISABLE_GOPHER', 'CURL_DISABLE_IMAP',
             'CURL_DISABLE_POP3', 'CURL_DISABLE_RTSP', 'CURL_DISABLE_SMTP', 'CURL_DISABLE_TELNET', 'CURL_DISABLE_TFTP',
             'CURL_DISABLE_MQTT', 'CURL_DISABLE_SMB', 'CURL_DISABLE_WEBSOCKETS']
groups = []
curl_src = []
for d in ('lib', 'lib/vauth', 'lib/vtls', 'lib/vquic', 'lib/vssh', 'lib/curlx'):
    curl_src += sorted(glob.glob(os.path.join(C, d, '*.c')))
groups.append(('curl', curl_src, ['/TC'] + ['-D' + d for d in curl_defs] +
               ['-I' + os.path.join(C, 'include'), '-I' + os.path.join(C, 'lib')]))
Z = os.path.join(S, 'src', 'ZipLib')
zl = os.path.join(Z, 'extlibs')
groups.append(('zlib', sorted(glob.glob(os.path.join(zl, 'zlib', '*.c'))), ['/TC', '-D_CRT_SECURE_NO_DEPRECATE']))
groups.append(('bzip2', [f for f in sorted(glob.glob(os.path.join(zl, 'bzip2', '*.c')))
                         if os.path.basename(f) not in ('bzip2.c', 'bzip2recover.c', 'dlltest.c', 'mk251.c', 'spewG.c',
                                                        'unzcrash.c')], ['/TC']))
lz = [f for f in sorted(glob.glob(os.path.join(zl, 'lzma', '**', '*.c'), recursive=True))
      if os.sep + 'unix' + os.sep not in f]
groups.append(('lzma', lz, ['/TC', '-D_7ZIP_ST'] + ['-I' + os.path.join(zl, 'lzma')]))
zip_src = [f for f in sorted(glob.glob(os.path.join(Z, '**', '*.cpp'), recursive=True)) if 'extlibs' not in f]
groups.append(('ziplib', zip_src, ['/std:c++17', '/EHsc', '-D_HAS_OLD_IOSTREAMS_MEMBERS=1', '-I' + Z]))
G = os.path.join(S, 'src')
# verifySignedfile.cpp uses MSVC's #import <msxml6.dll>; clang has no #import, so MSVC's cl.exe (host tool) makes
# the msxml6.tlh/.tli wrapper headers once and the source includes them under clang (npp-rt\wingup\wingup-rt.patch)
gen = os.path.join(root, 'gen')
os.makedirs(gen, exist_ok=True)
if not os.path.exists(os.path.join(gen, 'msxml6.tlh')):
    stub = os.path.join(gen, 'msxml6-import.cpp')
    open(stub, 'w').write('#include <windows.h>\n#include <msxml6.h>\n#import <msxml6.dll> exclude("ISequentialStream", '
                          '"_FILETIME", "IStream", "IErrorInfo") rename_namespace("MSXML6")\n')
    e = dict(os.environ)
    e['INCLUDE'] = ';'.join([os.path.join(B.VC, 'include')] + [os.path.join(B.SDK, 'Include', B.SDKINC, d)
                                                               for d in ('ucrt', 'um', 'shared')])
    p = subprocess.run([os.path.join(B.VC, 'bin', 'Hostx64', 'x64', 'cl.exe'), '/nologo', '/c', '/EHsc', stub,
                        '/Fo' + os.path.join(gen, 'msxml6-import.obj')], cwd=gen, env=e, capture_output=True, text=True,
                       errors='replace')
    if not os.path.exists(os.path.join(gen, 'msxml6.tlh')):
        sys.exit('msxml6.tlh not made:\n' + p.stdout + p.stderr)
gup_src = sorted(glob.glob(os.path.join(G, '*.cpp'))) + sorted(glob.glob(os.path.join(G, 'TinyXml', '*.cpp'))) + \
    sorted(glob.glob(os.path.join(G, 'sha2', '*.cpp')))
groups.append(('gup', gup_src, ['/std:c++17', '/EHsc', '-DTIXML_USE_STL', '-DUNICODE', '-D_UNICODE',
                                '-I' + gen, '-I' + G, '-I' + os.path.join(G, 'sha2'), '-I' + os.path.join(G, 'TinyXml'), '-I' + Z, '-I' + os.path.join(C, 'include'),
                                '-DCURL_STATICLIB']))
units = []
for name, files, fl in groups:
    for f in files:
        rel = os.path.relpath(f, S)
        obj = os.path.join(root, 'obj', name, hashlib.sha1(rel.lower().encode()).hexdigest()[:8] + '-' +
                           os.path.splitext(os.path.basename(f))[0] + '.obj')
        units.append((f, obj, base + fl))
log = open(os.path.join(root, 'build.log'), 'w', encoding='utf-8')
lock = threading.Lock()
failed = []


def cc(u):
    src, obj, fl = u
    os.makedirs(os.path.dirname(obj), exist_ok=True)
    if os.path.exists(obj) and os.path.getmtime(obj) > os.path.getmtime(src):
        return
    p = subprocess.run([os.path.join(B.RT, 'bin', 'clang-cl.exe')] + fl + ['/c', src, '/Fo' + obj],
                       capture_output=True, text=True, errors='replace')
    out = '\n'.join(l for l in (p.stdout + p.stderr).splitlines() if l.strip() and l.strip() != os.path.basename(src))
    with lock:
        if out or p.returncode:
            log.write('== %s (rc %d)\n%s\n' % (src, p.returncode, out[-4000:]))
        if p.returncode:
            failed.append(src)


t0 = time.time()
with ThreadPoolExecutor(min(a.jobs, 8)) as ex:
    list(ex.map(cc, units))
if failed:
    log.close()
    sys.exit('compile failed: %d of %d (%s)' % (len(failed), len(units), os.path.join(root, 'build.log')))
env = dict(os.environ)
env['INCLUDE'] = ';'.join([os.path.join(HERE, '..', 'plugins', 'shim'), os.path.join(B.VC, 'include'),
                           os.path.join(B.SDK, 'Include', B.SDKINC, 'ucrt'), os.path.join(B.SDK, 'Include', B.SDKINC, 'um'),
                           os.path.join(B.SDK, 'Include', B.SDKINC, 'shared'), G])
res = os.path.join(root, 'gup.res')
p = subprocess.run([B.RCEXE, '/nologo', '/DNDEBUG', '/DUNICODE', '/D_UNICODE', '/fo', res, os.path.join(G, 'gup.rc')],
                   cwd=G, env=env, capture_output=True, text=True, errors='replace')
if p.returncode:
    sys.exit('rc failed:\n' + p.stdout + p.stderr)
exe = os.path.join(root, 'bin', 'gup.exe')
lib = [os.path.join(B.VC, 'lib', a.arch), os.path.join(B.SDK, 'Lib', B.SDKLIB[a.arch], 'ucrt', a.arch),
       os.path.join(B.SDK, 'Lib', B.SDKLIB[a.arch], 'um', a.arch)]
l = ['/nologo', '/MACHINE:' + B.MACHINE[a.arch], '/SUBSYSTEM:WINDOWS,' + B.SUBSYS[a.arch], '/OUT:' + exe,
     '/PDB:' + os.path.join(root, 'gup.pdb'), '/DEBUG:FULL', '/OPT:REF', '/OPT:ICF', '/Brepro', '/DYNAMICBASE',
     '/NXCOMPAT', '/MANIFEST:NO'] + ['/LIBPATH:' + x for x in lib]
if a.variant == 'thinlto':
    l += ['/opt:lldltojobs=8'] + (B.ARM_LOOP_IDIOM_L if a.arch == 'arm' else [])
libs = ['iphlpapi.lib', 'Ws2_32.lib', 'Wldap32.lib', 'Crypt32.lib', 'Normaliz.lib', 'Secur32.lib', 'comctl32.lib',
        'shlwapi.lib', 'Shell32.lib', 'wintrust.lib', 'Sensapi.lib', 'kernel32.lib', 'user32.lib', 'gdi32.lib',
        'advapi32.lib', 'ole32.lib', 'oleaut32.lib', 'uuid.lib', 'bcrypt.lib', 'comdlg32.lib']
# the manifest (gup.exe.manifest) goes in through a generated rc
man_rc = os.path.join(root, 'manifest.rc')
open(man_rc, 'w').write('#include <winuser.h>\nCREATEPROCESS_MANIFEST_RESOURCE_ID RT_MANIFEST "%s"\n'
                        % os.path.join(G, 'gup.exe.manifest').replace('\\', '\\\\'))
man_res = os.path.join(root, 'manifest.res')
p = subprocess.run([B.RCEXE, '/nologo', '/fo', man_res, man_rc], env=env, capture_output=True, text=True, errors='replace')
if p.returncode:
    sys.exit('manifest rc failed:\n' + p.stdout + p.stderr)
rsp = os.path.join(root, 'link.rsp')
open(rsp, 'w').write('\n'.join('"%s"' % x for x in l + [u[1] for u in units] + [res, man_res] + libs) + '\n')
p = subprocess.run([os.path.join(B.RT, 'bin', 'lld-link.exe'), '@' + rsp], capture_output=True, text=True, errors='replace')
log.write('== link\n' + p.stdout + p.stderr)
log.close()
if p.returncode:
    sys.exit('link failed:\n' + (p.stdout + p.stderr)[-3000:])
for f in ('LICENSE', 'README.md'):
    if os.path.exists(os.path.join(S, f)):
        shutil.copyfile(os.path.join(S, f), os.path.join(root, 'bin', f))
# gup needs gup.xml next to it (it reads it from its working folder, the updater folder) - Notepad++ RT's own
shutil.copyfile(os.path.join(HERE, '..', 'wingup', 'gup.xml'), os.path.join(root, 'bin', 'gup.xml'))
shutil.copyfile(os.path.join(S, 'resources', 'updater.ico'), os.path.join(root, 'bin', 'updater.ico'))
print('gup.exe %d bytes, %d sources, %.0f s -> %s' % (os.path.getsize(exe), len(units), time.time() - t0, exe))
