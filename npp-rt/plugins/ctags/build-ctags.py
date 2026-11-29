# Notepad++ RT: Universal Ctags (ctags.exe) for NppTags and TagsView, built like ctags' own mk_mvc.mak but with
# llvm-rt (clang-cl + lld-link) and cross-compiled: packcc (the PEG parser generator) is built for the x64 build
# machine first and generates the peg parsers, then everything else is built for the target. The source tree is
# not written to: config.h, repoinfo.h and the generated parsers go to the build folder.
#   python -I build-ctags.py <ctags source (v6.2.1 tag)> [--arch arm|x64] [--out F:\npp-rt\out] [--jobs 8]
import argparse, concurrent.futures, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'build'))
import build as B

ap = argparse.ArgumentParser()
ap.add_argument('src')
ap.add_argument('--arch', default='arm', choices=('arm', 'x64'))
ap.add_argument('--out', default=r'F:\npp-rt\out')
ap.add_argument('--jobs', type=int, default=8)
ap.add_argument('--version', default='v6.2.1')
a = ap.parse_args()
B.below_normal()
src = os.path.abspath(a.src)
out = os.path.join(a.out, 'ctags-' + a.arch)
bld = os.path.join(out, 'build')
os.makedirs(os.path.join(bld, 'peg'), exist_ok=True)
log = open(os.path.join(out, 'build.log'), 'w', encoding='utf-8', errors='replace')


# --- the source lists of source.mak (make variables, $(V) and $(V:.a=.b)) -------------------------------------
def make_vars(path):
    text = open(path, encoding='utf-8').read().replace('\\\n', ' ')
    v = {}
    for line in text.splitlines():
        m = re.match(r'^([A-Za-z_0-9]+)\s*(\+?=)\s*(.*)$', line)
        if m:
            v[m.group(1)] = (v.get(m.group(1), '') + ' ' if m.group(2) == '+=' else '') + m.group(3)
    return v


V = make_vars(os.path.join(src, 'source.mak'))
V['OBJEXT'] = 'obj'


def expand(s, depth=0):
    def sub(m):
        name, rep = m.group(1), m.group(2)
        val = expand(V.get(name, ''), depth + 1)
        if rep:
            a_, b_ = rep.split('=', 1)
            val = ' '.join(w[:-len(a_)] + b_ if w.endswith(a_) else w for w in val.split())
        return val
    return re.sub(r'\$\(([A-Za-z_0-9]+)(?::([^)=]+=[^)]*))?\)', sub, s)


def files(name):
    return expand('$(%s)' % name).split()


ALL = files('ALL_SRCS') + files('MVC_GNULIB_SRCS') + files('WIN32_SRCS')
PEGS = files('PEG_INPUT')
# --- generated headers in the build folder (mk_mvc.mak copies them into the source) --------------------------
shutil.copyfile(os.path.join(src, 'win32', 'config_mvc.h'), os.path.join(bld, 'config.h'))
for h in ('langinfo.h', 'fnmatch.h'):
    shutil.copyfile(os.path.join(src, 'win32', 'gnulib_h', h), os.path.join(bld, h))
os.makedirs(os.path.join(bld, 'main'), exist_ok=True)   # repoinfo.c includes "main/repoinfo.h"
open(os.path.join(bld, 'main', 'repoinfo.h'), 'w').write('#define CTAGS_REPOINFO "%s"\n' % a.version)


def cl(arch):
    return [os.path.join(B.RT, 'bin', 'clang-cl.exe'), '--target=' + B.TRIPLE[arch], '-vctoolsdir', B.VC,
            '-winsdkdir', B.SDK, '-winsdkversion', B.SDKINC, '/nologo', '-Brepro', '/MT', '/O2', '/Gy', '-Wno-everything']


def link(arch, objs, exe, extra=()):
    libdirs = [os.path.join(B.VC, 'lib', arch), os.path.join(B.SDK, 'Lib', B.SDKLIB[arch], 'ucrt', arch),
               os.path.join(B.SDK, 'Lib', B.SDKLIB[arch], 'um', arch)]
    cmd = [os.path.join(B.RT, 'bin', 'lld-link.exe'), '/nologo', '/MACHINE:' + B.MACHINE[arch],
           '/SUBSYSTEM:CONSOLE,' + B.SUBSYS[arch], '/OUT:' + exe, '/OPT:REF', '/OPT:ICF', '/Brepro', '/DYNAMICBASE',
           '/NXCOMPAT', '/FORCE:MULTIPLE'] + ['/LIBPATH:' + d for d in libdirs] + list(objs) + list(extra) + \
          ['kernel32.lib', 'advapi32.lib', 'user32.lib', 'shell32.lib']
    r = subprocess.run(cmd, capture_output=True, text=True, errors='replace')
    log.write('== link %s\n%s%s\n' % (exe, r.stdout, r.stderr))
    return r.returncode == 0


# --- packcc for the build machine, then the peg parsers --------------------------------------------------------
host = 'x64'
packcc_obj = os.path.join(bld, 'packcc.obj')
packcc = os.path.join(bld, 'packcc.exe')
r = subprocess.run(cl(host) + ['/c', os.path.join(src, 'misc', 'packcc', 'src', 'packcc.c'), '/Fo' + packcc_obj],
                   capture_output=True, text=True, errors='replace')
log.write('== packcc\n%s%s\n' % (r.stdout, r.stderr))
if r.returncode or not link(host, [packcc_obj], packcc, [os.path.join(B.VC, 'lib', host, 'setargv.obj')]):
    sys.exit('FAIL packcc (%s)' % log.name)
for peg in PEGS:
    base = os.path.join(bld, os.path.splitext(peg)[0].replace('/', os.sep))
    r = subprocess.run([packcc, '-o', base, os.path.join(src, peg.replace('/', os.sep))], capture_output=True, text=True)
    if r.returncode:
        log.write('== packcc %s\n%s%s\n' % (peg, r.stdout, r.stderr))
        sys.exit('FAIL packcc %s (%s)' % (peg, log.name))
units = [os.path.join(src, f.replace('/', os.sep)) for f in ALL] + \
        [os.path.join(bld, os.path.splitext(p)[0].replace('/', os.sep) + '.c') for p in PEGS]

# --- everything for the target ---------------------------------------------------------------------------------
incs = [bld, src, os.path.join(src, 'gnulib'), os.path.join(src, 'main'), os.path.join(src, 'parsers'),
        os.path.join(src, 'libreadtags'), os.path.join(src, 'dsl'), os.path.join(src, 'peg'), os.path.join(bld, 'peg')]
defs = ['HAVE_REPOINFO_H', 'HAVE_PACKCC']
objdir = os.path.join(bld, 'obj')
os.makedirs(objdir, exist_ok=True)


def cc(u):
    rel = os.path.relpath(u, src if u.startswith(src) else bld)
    obj = os.path.join(objdir, rel.replace(os.sep, '_').replace('..', '_') + '.obj')
    d = defs + (['HAVE_CTAGS_INLINE_H'] if os.sep + 'libreadtags' + os.sep in u else [])
    r = subprocess.run(cl(a.arch) + ['/D' + x for x in d] + ['/I' + x for x in incs] + ['/c', u, '/Fo' + obj],
                       capture_output=True, text=True, errors='replace')
    return u, obj, r.returncode, r.stdout + r.stderr


with concurrent.futures.ThreadPoolExecutor(a.jobs) as ex:
    res = list(ex.map(cc, units))
bad = [x for x in res if x[2]]
for u, obj, rc, msg in bad:
    log.write('== FAIL %s\n%s\n' % (u, msg))
if bad:
    sys.exit('FAIL %d of %d sources (%s)' % (len(bad), len(units), log.name))
rc_out = os.path.join(bld, 'ctags.res')
rc_env = dict(os.environ)
rc_env['INCLUDE'] = ';'.join([os.path.join(B.VC, 'include')] +
                             [os.path.join(B.SDK, 'Include', B.SDKINC, d) for d in ('um', 'shared', 'ucrt')])
r = subprocess.run([B.RCEXE, '/nologo', '/l', '0x409', '/fo', rc_out, 'ctags.rc'], cwd=os.path.join(src, 'win32'),
                   env=rc_env, capture_output=True, text=True, errors='replace')
log.write('== rc\n%s%s\n' % (r.stdout, r.stderr))
if r.returncode:
    sys.exit('FAIL rc (%s)' % log.name)
exe = os.path.join(out, 'ctags.exe')
if not link(a.arch, [x[1] for x in res] + [rc_out], exe, [os.path.join(B.VC, 'lib', a.arch, 'setargv.obj')]):
    sys.exit('FAIL link (%s)' % log.name)
shutil.copyfile(os.path.join(src, 'COPYING'), os.path.join(out, 'COPYING'))
print('OK %s %d bytes, %d sources' % (exe, os.path.getsize(exe), len(units)))
