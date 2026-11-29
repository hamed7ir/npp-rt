# Notepad++ RT: NppRT-icons.dll, the program and file type icons in every RT colour (resource only, no code, so one
# build serves every variant).
#   python -I npp-rt\branding\build-icons.py [--arch arm|x64] [--out DIR]
# Makes the icons (make-icon-sets.py) into <out>\icons-gen, then links <out>\icons-<arch>\NppRT-icons.dll.
import argparse, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'build'))
import build as B

ap = argparse.ArgumentParser()
ap.add_argument('--arch', default='arm', choices=('arm', 'x64'))
ap.add_argument('--out', default=r'F:\npp-rt\out')
ap.add_argument('--tree', default=os.path.normpath(os.path.join(HERE, '..', '..')), help='the Notepad++ RT tree')
a = ap.parse_args()
gen = os.path.join(a.out, 'icons-gen')
subprocess.run([sys.executable, '-I', os.path.join(HERE, 'make-icon-sets.py'), a.tree, gen], check=True)
root = os.path.join(a.out, 'icons-' + a.arch)
os.makedirs(root, exist_ok=True)
res = os.path.join(root, 'icons.res')
subprocess.run([B.RCEXE, '/nologo', '/fo', res, os.path.join(gen, 'icons.rc')], check=True)
dll = os.path.join(root, 'NppRT-icons.dll')
subprocess.run([os.path.join(B.RT, 'bin', 'lld-link.exe'), '/nologo', '/DLL', '/NOENTRY', '/NODEFAULTLIB', '/Brepro',
                '/MACHINE:' + B.MACHINE[a.arch], '/SUBSYSTEM:WINDOWS,' + B.SUBSYS[a.arch], '/OUT:' + dll, res], check=True)
print('%s %d bytes' % (dll, os.path.getsize(dll)))
