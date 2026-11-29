# Notepad++ RT: an import library for a renamed copy of a DLL (pycalc's own python314.dll, "pycalc314.dll").
# pycalc and PythonScript both link python314.dll. Windows loads a DLL name once per process, so the plugin that
# loads second would run inside the first one's interpreter: pycalc keeps the GIL while it waits for input and
# replaces sys.stdout and builtins.input, so PythonScript hangs. With its own runtime name pycalc gets a separate
# CPython, as on upstream's x64 (there the two ship different Python versions).
# The new name must be as long as the old one: every name in the library is replaced in place, so all offsets
# stay right (member names, the DLL name of each import, __IMPORT_DESCRIPTOR_<name>, <name>_NULL_THUNK_DATA).
# The output keeps the file name python314.lib (in its own folder): CMake's FindPython3 accepts a Python library
# only by that name, and lld then skips pyconfig.h's "#pragma comment(lib, python314.lib)" as already linked.
#   python -I pylib-rename.py <deps>\libs\python314.lib <deps>\libs-pycalc314\python314.lib python314 pycalc314
import sys

src, dst, old, new = sys.argv[1], sys.argv[2], sys.argv[3].encode(), sys.argv[4].encode()
if len(old) != len(new):
    sys.exit('the new name must have as many characters as the old one')
data = open(src, 'rb').read()
n = data.count(old)
if n == 0 or new in data or new.upper() in data or old.upper() in data:
    sys.exit('unexpected names in %s (%d x %s)' % (src, n, old.decode()))
open(dst, 'wb').write(data.replace(old, new))
print('%s: %d names %s -> %s' % (dst, n, old.decode(), new.decode()))
