# Notepad++ RT: the trimmed Python 3.14 standard library for PythonScript (plugins\PythonScript\lib) and pycalc
# (plugins\pycalc\Lib): Kodi RT's stage without pip, idle, tkinter, tests, venv, pydoc data.
#   python -I npp-rt\plugins\python\stage-lib.py
import os, shutil
SRC = r'F:\kodi-rt\build\pyrel\stage\Lib'
EXTRA = r'F:\npp-rt\plugins\bruderstein__PythonScript-3\PythonLib\full'   # PythonScript's own SendKeys modules
DST = r'F:\npp-rt\deps\pythonscript-lib'
SKIP = {'__pycache__', 'site-packages', 'idlelib', 'tkinter', 'turtledemo', 'turtle.py', 'ensurepip', 'test', 'tests',
        'lib2to3', 'pydoc_data', 'venv', 'antigravity.py', 'this.py'}
if os.path.exists(DST):
    raise SystemExit('exists: ' + DST)
def ign(d, names):
    return [n for n in names if n in SKIP or n.endswith('.pyc') or (n in ('test', 'tests') )]
shutil.copytree(SRC, DST, ignore=ign)
for f in ('SendKeys.py', '_sendkeys.py'):
    shutil.copyfile(os.path.join(EXTRA, f), os.path.join(DST, f))
tot = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(DST) for f in fs)
print(DST, tot, 'bytes')
