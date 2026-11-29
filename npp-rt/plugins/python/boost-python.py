# Notepad++ RT: Boost.Python 1.90 as a static ARM32 (Thumb-2) library against Kodi RT's Python 3.14 headers, for
# PythonScript 3 (it names boost_python314 1.90). Needs boost\ and libs\python\ of boost_1_90_0.tar.bz2 in BOOST.
#   python -I npp-rt\plugins\python\boost-python.py
import os, subprocess, sys, glob
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'build'))
import build as B
BOOST = r'F:\npp-rt\deps\boost-1.90.0'
PY = r'F:\npp-rt\deps\python314-arm32\include'
OUT = r'F:\npp-rt\out\boost-python-arm'
LIB = os.path.join(BOOST, 'lib', 'boost_python314-arm32-mt-s.lib')
os.makedirs(OUT, exist_ok=True); os.makedirs(os.path.dirname(LIB), exist_ok=True)
src = [f for f in glob.glob(os.path.join(BOOST,'libs','python','src','**','*.cpp'), recursive=True) if 'numpy' not in f]
flags = ['--target=' + B.TRIPLE['arm'], '-vctoolsdir', B.VC, '-winsdkdir', B.SDK, '-winsdkversion', B.SDKINC,
         '/nologo', '-Brepro', '/MT', '/O2', '/Gy', '/utf-8', '/EHsc', '/std:c++17', '-Wno-everything',
         '-DBOOST_PYTHON_SOURCE', '-DBOOST_PYTHON_STATIC_LIB', '-DBOOST_ALL_NO_LIB', '-DNOMINMAX', '-DNDEBUG', '-DWIN32',
         '-I' + BOOST, '-I' + PY]
def cc(s):
    o = os.path.join(OUT, os.path.relpath(s, BOOST).replace(os.sep, '_') + '.obj')
    r = subprocess.run([os.path.join(B.RT, 'bin', 'clang-cl.exe')] + flags + ['/c', s, '/Fo' + o], capture_output=True, text=True)
    if r.returncode: print('FAIL', s, r.stdout[-2000:], r.stderr[-2000:])
    return o if r.returncode == 0 else None
with ThreadPoolExecutor(8) as ex: objs = list(ex.map(cc, src))
if None in objs: sys.exit(1)
if os.path.exists(LIB): os.remove(LIB)
r = subprocess.run([os.path.join(B.RT, 'bin', 'llvm-lib.exe'), '/OUT:' + LIB] + objs)
print('lib', LIB, os.path.getsize(LIB), len(objs), 'objs')
