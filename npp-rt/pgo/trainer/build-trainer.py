# Notepad++ RT: builds the PGO trainer (npp-trainer.exe, a console program that drives an instrumented notepad++.exe).
#   python -I npp-rt\pgo\trainer\build-trainer.py [--arch arm|x64] [--out DIR]
# Output: <out>\trainer-<arch>\npp-trainer.exe. It takes the command and control ids straight from Notepad++'s own
# headers (menuCmdID.h, the dialogs' *_rc.h, Notepad_plus_msgs.h, Scintilla.h), so they always match.
import argparse, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'build'))
import build as B

SRC = os.path.join(B.PE, 'src')
INCLUDES = [SRC, os.path.join(SRC, 'MISC', 'PluginsManager'), os.path.join(SRC, 'ScintillaComponent'),
            os.path.join(SRC, 'WinControls', 'Preference'), os.path.join(SRC, 'WinControls', 'ColourPicker'),
            os.path.join(SRC, 'WinControls', 'Grid'), os.path.join(SRC, 'WinControls', 'PluginsAdmin'),
            os.path.join(SRC, 'WinControls', 'shortcut'), os.path.join(SRC, 'WinControls', 'WindowsDlg'),
            os.path.join(SRC, 'MISC', 'md5'), os.path.join(B.REPO, 'scintilla', 'include')]

ap = argparse.ArgumentParser()
ap.add_argument('--arch', default='arm', choices=('arm', 'x64'))
ap.add_argument('--out', default=r'F:\npp-rt\out')
a = ap.parse_args()
root = os.path.join(a.out, 'trainer-%s' % a.arch)
os.makedirs(root, exist_ok=True)
obj = os.path.join(root, 'npp-trainer.obj')
cflags = ['--target=' + B.TRIPLE[a.arch], '-vctoolsdir', B.VC, '-winsdkdir', B.SDK, '-winsdkversion', B.SDKINC,
          '/nologo', '-Brepro', '-Z7', '/MT', '/O2', '/Gy', '/Gw', '/EHsc', '/std:c++17', '/utf-8', '-W3',
          '-Wno-microsoft-cast', '-Wno-c++11-narrowing',
          '-DUNICODE', '-D_UNICODE', '-DWIN32', '-DNDEBUG', '-D_WIN32_WINNT=0x0602'] + ['/I' + i for i in INCLUDES]
if a.arch == 'arm':
    cflags += B.ARM_LOOP_IDIOM_C   # the rt2.4 catch handler trap (build.py)
subprocess.run([os.path.join(B.RT, 'bin', 'clang-cl.exe')] + cflags + ['/c', os.path.join(HERE, 'npp-trainer.cpp'),
                '/Fo' + obj], check=True)
exe = os.path.join(root, 'npp-trainer.exe')
lib = [os.path.join(B.VC, 'lib', a.arch), os.path.join(B.SDK, 'Lib', B.SDKLIB[a.arch], 'ucrt', a.arch),
       os.path.join(B.SDK, 'Lib', B.SDKLIB[a.arch], 'um', a.arch)]
subprocess.run([os.path.join(B.RT, 'bin', 'lld-link.exe'), '/nologo', '/MACHINE:' + B.MACHINE[a.arch],
                '/SUBSYSTEM:CONSOLE,' + B.SUBSYS[a.arch], '/OUT:' + exe, '/PDB:' + os.path.join(root, 'npp-trainer.pdb'),
                '/DEBUG:FULL', '/OPT:REF', '/OPT:ICF', '/Brepro', '/DYNAMICBASE', '/NXCOMPAT', '/MANIFEST:NO'] +
               ['/LIBPATH:' + x for x in lib] + [obj, 'user32.lib', 'winmm.lib', 'kernel32.lib'], check=True)
print('%s %d bytes' % (exe, os.path.getsize(exe)))
