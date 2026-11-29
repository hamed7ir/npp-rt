# Notepad++ RT: builds NppShellRT.dll (the "Edit with Notepad++ RT" context menu).
#   python -I npp-rt\shell\build-shell.py [--arch arm|x64] [--out DIR] [--variant plain|thinlto]
# Output: <out>\shell-<arch>-<variant>\NppShellRT.dll
import argparse, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'build'))
import build as B

ap = argparse.ArgumentParser()
ap.add_argument('--arch', default='arm', choices=('arm', 'x64'))
ap.add_argument('--variant', default='plain', choices=('plain', 'thinlto'))
ap.add_argument('--out', default=r'F:\npp-rt\out')
a = ap.parse_args()
root = os.path.join(a.out, 'shell-%s-%s' % (a.arch, a.variant))
os.makedirs(root, exist_ok=True)
obj = os.path.join(root, 'NppShellRT.obj')
cflags = ['--target=' + B.TRIPLE[a.arch], '-vctoolsdir', B.VC, '-winsdkdir', B.SDK, '-winsdkversion', B.SDKINC,
          '/nologo', '-Brepro', '-Z7', '/MT', '/O2', '/Gy', '/Gw', '/EHsc', '/std:c++17', '/utf-8', '-W3',
          '-DUNICODE', '-D_UNICODE', '-DWIN32', '-DNDEBUG', '-D_WIN32_WINNT=0x0602']
if a.arch == 'arm':
    cflags += B.ARM_LOOP_IDIOM_C   # the rt2.4 catch handler trap (build.py)
if a.variant == 'thinlto':
    cflags += ['-flto=thin']
subprocess.run([os.path.join(B.RT, 'bin', 'clang-cl.exe')] + cflags + ['/c', os.path.join(HERE, 'NppShellRT.cpp'),
                '/Fo' + obj], check=True)
dll = os.path.join(root, 'NppShellRT.dll')
lib = [os.path.join(B.VC, 'lib', a.arch), os.path.join(B.SDK, 'Lib', B.SDKLIB[a.arch], 'ucrt', a.arch),
       os.path.join(B.SDK, 'Lib', B.SDKLIB[a.arch], 'um', a.arch)]
subprocess.run([os.path.join(B.RT, 'bin', 'lld-link.exe'), '/nologo', '/DLL', '/MACHINE:' + B.MACHINE[a.arch],
                '/SUBSYSTEM:WINDOWS,' + B.SUBSYS[a.arch], '/OUT:' + dll, '/PDB:' + os.path.join(root, 'NppShellRT.pdb'),
                '/DEBUG:FULL', '/OPT:REF', '/OPT:ICF', '/Brepro', '/DYNAMICBASE', '/NXCOMPAT', '/MANIFEST:NO',
                '/DEF:' + os.path.join(HERE, 'NppShellRT.def'), '/IMPLIB:' + os.path.join(root, 'NppShellRT.lib')] +
               (B.ARM_LOOP_IDIOM_L if a.arch == 'arm' and a.variant == 'thinlto' else []) +
               ['/LIBPATH:' + x for x in lib] + [obj, 'shell32.lib', 'shlwapi.lib', 'user32.lib', 'gdi32.lib',
                                                 'advapi32.lib', 'ole32.lib', 'kernel32.lib'], check=True)
print('%s %d bytes' % (dll, os.path.getsize(dll)))
