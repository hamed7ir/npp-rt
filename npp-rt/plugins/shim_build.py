# Notepad++ RT: compiles the shims of npp-rt\plugins\shim once per architecture.
#  - win10dpi.c: Windows 10 DPI functions with an RT 8.1 fallback, for plugins whose recipe says "win10_shim": true
#  - fls2tls.c: the plugin's C runtime uses TLS instead of FLS (RT 8.1 / 15035 have 128 FLS indexes per process,
#    too few for ~150 plugins with a static runtime each); linked into every plugin by plugbuild, cmakebuild and
#    rustbuild
import hashlib, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'build'))
import build as B


def _obj(name, arch, root, src=None):
    src = src or os.path.join(HERE, 'shim', name + '.c')
    # the source's hash in the object's name: a changed shim is a new path in the CMake plugins' link flags, so ninja
    # links them again (it does not watch a file named only in the flags)
    tag = hashlib.sha256(open(src, 'rb').read()).hexdigest()[:8]
    obj = os.path.join(root, '_shim', '%s-%s.obj' % (name, tag))
    if os.path.exists(obj) and os.path.getmtime(obj) > os.path.getmtime(src):
        return obj
    os.makedirs(os.path.dirname(obj), exist_ok=True)
    subprocess.run([os.path.join(B.RT, 'bin', 'clang-cl.exe'), '--target=' + B.TRIPLE[arch], '-vctoolsdir', B.VC,
                    '-winsdkdir', B.SDK, '-winsdkversion', B.SDKINC, '/nologo', '-Brepro', '/MT', '/O2', '/Gy',
                    '-DUNICODE', '-D_UNICODE', '-D_WIN32_WINNT=0x0603'] +
                   (['/EHsc', '/std:c++17'] if src.endswith('.cpp') else []) + ['/c', src, '/Fo' + obj], check=True)
    return obj


def shim_obj(arch, root):
    return _obj('win10dpi', arch, root)


def fls_obj(arch, root):
    return _obj('fls2tls', arch, root)


def profile_obj(arch, root):
    """instrumented plugins: names the plugin's profile file, exports the early write (npp-rt\\pgo\\plugin-profile.cpp)"""
    return _obj('plugin-profile', arch, root, os.path.join(HERE, '..', 'pgo', 'plugin-profile.cpp'))


def variant_flags(arch, variant, profile=None, jobs=8):
    """(compile flags, link flags) of a variant: plain | thinlto | instr | pgo (pgo without a profile = thinlto)"""
    c = list(B.ARM_LOOP_IDIOM_C) if arch == 'arm' else []
    if arch == 'arm' and variant in ('instr', 'pgo'):
        c += B.ARM_PGO_C   # the rt2.4 select-counter ISel trap (build.py); both phases
    l = []
    if variant in ('thinlto', 'pgo'):
        c += ['-flto=thin']
        l += ['/opt:lldltojobs=%d' % min(jobs, 8)] + (list(B.ARM_LOOP_IDIOM_L) if arch == 'arm' else [])
    if variant == 'instr':
        # rt2.4's profile runtime by its full path (MSVC 14.44's lib\x64 has an older one that would win)
        c += ['-fprofile-generate']
        prt = 'clang_rt.profile-%s.lib' % ('arm' if arch == 'arm' else 'x86_64')
        l += ['/NODEFAULTLIB:clang_rt.profile.lib', '/NODEFAULTLIB:' + prt, os.path.join(B.CLANGRT, prt)]
    if variant == 'pgo' and profile:
        # -pgso=false: plugin code the training did not reach keeps -O2 (it would be size-optimized as cold); the
        # plugins' training is shallower than notepad++.exe's
        c += ['-fprofile-use=' + profile, '-Wno-profile-instr-missing', '-Wno-profile-instr-unprofiled',
              '-Wno-profile-instr-out-of-date', '-Wno-backend-plugin', '-mllvm', '-pgso=false']
        l += ['/mllvm:-pgso=false']
    return c, l
