# Notepad++ RT: builds a CMake-based Notepad++ plugin for ARM32 (or x64) with llvm-rt 2.4 clang-cl + lld-link, with
# the CMake and Ninja that come with the VS 2022 Build Tools. Writes a toolchain file, configures (Ninja, Release,
# static CRT), builds, then copies the plugin DLL to <out>\plugins-<arch>-<variant>\<name>\<name>.dll.
#   python -I npp-rt\plugins\cmakebuild.py <plugin source> <folder-name> [--arch arm|x64] [--out DIR] [--jobs N]
#          [--target T] [--cmake-arg -DX=Y ...]
import argparse, glob, json, os, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'build'))
import build as B

CMAKE_DIR = r'D:\Program Files\vs22buildtools\Common7\IDE\CommonExtensions\Microsoft\CMake'
CMAKE = os.path.join(CMAKE_DIR, 'CMake', 'bin', 'cmake.exe')
NINJA = os.path.join(CMAKE_DIR, 'Ninja', 'ninja.exe')


def fwd(p):
    return p.replace('\\', '/')


def toolchain(path, arch, variant='plain', profile=None, jobs=8):
    libs = [os.path.join(B.VC, 'lib', arch), os.path.join(B.VC, 'atlmfc', 'lib', arch),
            os.path.join(B.SDK, 'Lib', B.SDKLIB[arch], 'ucrt', arch), os.path.join(B.SDK, 'Lib', B.SDKLIB[arch], 'um', arch)]
    lp = ' '.join('/LIBPATH:\\"%s\\"' % fwd(x) for x in libs)
    flags = '-vctoolsdir \\"%s\\" -winsdkdir \\"%s\\" -winsdkversion %s -Wno-everything -Brepro' % (fwd(B.VC), fwd(B.SDK), B.SDKINC)
    # the variant's compile flags are not here: main() puts them into _CL_ (some CMakeLists replace CMAKE_CXX_FLAGS)
    import shim_build
    txt = '''# Notepad++ RT: clang-cl (llvm-rt 2.4) for Windows %(arch)s - made by npp-rt\\plugins\\cmakebuild.py
set(CMAKE_SYSTEM_NAME Windows)
set(CMAKE_SYSTEM_VERSION 10.0)
set(CMAKE_SYSTEM_PROCESSOR %(proc)s)
set(CMAKE_C_COMPILER "%(rt)s/bin/clang-cl.exe")
set(CMAKE_CXX_COMPILER "%(rt)s/bin/clang-cl.exe")
set(CMAKE_LINKER "%(rt)s/bin/lld-link.exe")
set(CMAKE_AR "%(rt)s/bin/llvm-lib.exe")
set(CMAKE_MT "%(rt)s/bin/llvm-mt.exe")
set(CMAKE_RC_COMPILER "%(rt)s/bin/llvm-rc.exe")   # CMake drives it llvm-rc style (rc.exe hangs there)
set(CMAKE_C_COMPILER_TARGET %(triple)s)
set(CMAKE_CXX_COMPILER_TARGET %(triple)s)
set(CMAKE_C_FLAGS_INIT "%(flags)s")
set(CMAKE_CXX_FLAGS_INIT "%(flags)s /EHsc")
set(CMAKE_MSVC_RUNTIME_LIBRARY "MultiThreaded")
set(CMAKE_POLICY_DEFAULT_CMP0091 NEW)
set(CMAKE_EXE_LINKER_FLAGS_INIT "%(lp)s /SUBSYSTEM:WINDOWS,%(sub)s")
set(CMAKE_SHARED_LINKER_FLAGS_INIT "%(lp)s /SUBSYSTEM:WINDOWS,%(sub)s /MANIFEST:NO")
set(CMAKE_MODULE_LINKER_FLAGS_INIT "%(lp)s /SUBSYSTEM:WINDOWS,%(sub)s")
set(CMAKE_TRY_COMPILE_TARGET_TYPE STATIC_LIBRARY)
# MSVC CMake builds link these by default; clang-cl toolchains get none
set(CMAKE_C_STANDARD_LIBRARIES_INIT "kernel32.lib user32.lib gdi32.lib winspool.lib shell32.lib ole32.lib oleaut32.lib uuid.lib comdlg32.lib advapi32.lib comctl32.lib shlwapi.lib version.lib imm32.lib uxtheme.lib msimg32.lib")
set(CMAKE_CXX_STANDARD_LIBRARIES_INIT "kernel32.lib user32.lib gdi32.lib winspool.lib shell32.lib ole32.lib oleaut32.lib uuid.lib comdlg32.lib advapi32.lib comctl32.lib shlwapi.lib version.lib imm32.lib uxtheme.lib msimg32.lib")
''' % dict(arch=arch, proc='ARM' if arch == 'arm' else 'AMD64', rt=fwd(B.RT), rc=fwd(B.RCEXE), triple=B.TRIPLE[arch],
           flags=flags, lp=lp, sub=B.SUBSYS[arch])
    open(path, 'w').write(txt)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src')
    ap.add_argument('name')
    ap.add_argument('--arch', default='arm', choices=('arm', 'x64'))
    ap.add_argument('--variant', default='plain')
    ap.add_argument('--out', default=r'F:\npp-rt\out')
    ap.add_argument('--jobs', type=int, default=4)
    ap.add_argument('--target')
    ap.add_argument('--cmake-arg', action='append', default=[])
    ap.add_argument('--profiles', default=r'F:\npp-rt\pgo\plugins',
                    help='pgo: the folder of <folder-name>.profdata (a plugin without one builds as ThinLTO alone)')
    a = ap.parse_args()
    B.below_normal()
    sys.path.insert(0, HERE)
    import recipes_load
    recipes = recipes_load.load()
    r = recipes.get(a.name, {})
    root = os.path.join(a.out, 'plugins-%s-%s' % (a.arch, a.variant))
    work = os.path.join(root, '_cmake', a.name)
    os.makedirs(work, exist_ok=True)
    tc = os.path.join(work, 'toolchain-%s.cmake' % a.arch)   # per plugin: the pgo variant names its profile
    prof = os.path.join(a.profiles, a.name + '.profdata') if a.variant == 'pgo' else None
    if prof and not os.path.isfile(prof):
        prof = None
    toolchain(tc, a.arch, a.variant, prof, a.jobs)
    env = dict(os.environ)
    # the variant's compile flags (loop-idiom workaround on ARM, ThinLTO, instrumentation, profile use) through
    # clang-cl's CL (put in front of every compile command; _CL_ goes at the end, after CMake's "-- <source>"):
    # a plugin's CMakeLists cannot drop them (NppFTP and HTMLTag replace CMAKE_CXX_FLAGS); only here, LLVM
    # refuses some -mllvm options given twice
    import shim_build as _sb
    cl_flags = ' '.join(_sb.variant_flags(a.arch, a.variant, prof, a.jobs)[0])   # for the build step only (below)
    env['INCLUDE'] = ';'.join([os.path.join(HERE, 'shim'), os.path.join(B.VC, 'include'), os.path.join(B.VC, 'atlmfc', 'include')] +
                              [os.path.join(B.SDK, 'Include', B.SDKINC, d) for d in ('ucrt', 'um', 'shared', 'winrt')])
    # recipe "env_path": host tools a plugin's build runs (e.g. OpenCC's x64 dictionary tools)
    env['PATH'] = os.pathsep.join(r.get('env_path', []) + [os.path.dirname(NINJA), os.path.join(B.RT, 'bin'), env.get('PATH', '')])
    # the recipe's source fixes, in the source root like plugbuild (patch paths are relative to the root)
    bad = recipes_load.apply_patches(a.name, a.src, r)
    if bad:
        print(bad)
        return 1
    src = os.path.join(a.src, r.get('subdir', '')) if r.get('subdir') else a.src
    log = open(os.path.join(work, 'build.log'), 'w', encoding='utf-8', errors='replace')
    # MSVC's default Windows libraries as cache values: CMake's Windows-MSVC module overwrites the *_INIT ones
    std_libs = ('kernel32.lib user32.lib gdi32.lib winspool.lib shell32.lib ole32.lib oleaut32.lib uuid.lib '
                'comdlg32.lib advapi32.lib comctl32.lib shlwapi.lib version.lib imm32.lib uxtheme.lib msimg32.lib')
    # the shims: link flags come before the libraries on CMake's link line, so their import slots win over the
    # import libraries. fls2tls for every plugin (its runtime takes TLS, not FLS: 128 FLS indexes on RT 8.1 /
    # 15035), win10dpi (Windows 10 DPI functions with an RT 8.1 fallback) when the recipe asks
    import shim_build
    shim_objs = [shim_build.fls_obj(a.arch, root)] + ([shim_build.shim_obj(a.arch, root)] if r.get('win10_shim') else []) + \
        ([shim_build.profile_obj(a.arch, root)] if a.variant == 'instr' else [])
    # MODULE libraries (NppFTP ...) take the module flags, SHARED ones the shared flags
    _, vl = shim_build.variant_flags(a.arch, a.variant, prof, a.jobs)   # with the shims: set again at every configure
    shim = ['-DCMAKE_%s_LINKER_FLAGS_RELEASE=%s' % (k, ' '.join(fwd(x) for x in shim_objs + vl)) for k in ('SHARED', 'MODULE')] + \
        ['-DCMAKE_EXE_LINKER_FLAGS_RELEASE=%s' % ' '.join(fwd(x) for x in vl)]   # test and tool programs of the project
    cfg = [CMAKE, '-S', src, '-B', os.path.join(work, 'b'), '-G', 'Ninja', '-DCMAKE_MAKE_PROGRAM=' + NINJA,
           '-DCMAKE_TOOLCHAIN_FILE=' + tc, '-DCMAKE_BUILD_TYPE=Release', '-DBUILD_TESTING=OFF',
           '-DCMAKE_C_STANDARD_LIBRARIES=' + std_libs, '-DCMAKE_CXX_STANDARD_LIBRARIES=' + std_libs] + shim + \
        r.get('cmake_args', []) + a.cmake_arg
    t0 = time.time()
    try:
        p = subprocess.run(cfg, env=env, capture_output=True, text=True, errors='replace', timeout=900)
    except subprocess.TimeoutExpired:
        print('FAIL-TIMEOUT %s (cmake configure)' % a.name)
        return 1
    log.write(' '.join(cfg) + '\n' + p.stdout + p.stderr)
    if p.returncode:
        print('FAIL-CMAKE %s (%s)' % (a.name, os.path.join(work, 'build.log')))
        return 1
    bld = [CMAKE, '--build', os.path.join(work, 'b'), '-j', str(a.jobs)]
    tgt = a.target or r.get('target')
    if tgt:
        bld += ['--target', tgt]
    try:
        # CL not at configure: it reached the compiler identification too (bitcode with -flto=thin: CMake then
        # took clang-cl for a GNU-like compiler and ran "llvm-lib qc")
        p = subprocess.run(bld, env=dict(env, CL=cl_flags), capture_output=True, text=True, errors='replace', timeout=2400)
    except subprocess.TimeoutExpired:
        print('FAIL-TIMEOUT %s (cmake build)' % a.name)
        return 1
    log.write(' '.join(bld) + '\n' + p.stdout[-20000:] + p.stderr[-20000:])
    if p.returncode:
        log.close()
        print('FAIL-BUILD %s (%s)' % (a.name, os.path.join(work, 'build.log')))
        return 1
    dlls = [d for d in glob.glob(os.path.join(work, 'b', '**', '*.dll'), recursive=True) if 'CMakeFiles' not in d]
    pick = [d for d in dlls if os.path.splitext(os.path.basename(d))[0].lower() == (r.get('dll') or a.name).lower()]
    if not pick and len(dlls) == 1:
        pick = dlls
    if not pick:
        log.write('DLLs found: %s\n' % dlls)
        log.close()
        print('FAIL-NODLL %s (%d DLLs: %s)' % (a.name, len(dlls), ', '.join(os.path.basename(d) for d in dlls[:5])))
        return 1
    dest = os.path.join(root, a.name)
    os.makedirs(dest, exist_ok=True)
    shutil.copyfile(pick[0], os.path.join(dest, a.name + '.dll'))
    for x in r.get('copy', []):
        s = os.path.join(a.src, x[0].replace('{arch}', a.arch))
        t = os.path.join(dest, x[1])
        os.makedirs(os.path.dirname(t), exist_ok=True)
        (shutil.copytree(s, t, dirs_exist_ok=True) if os.path.isdir(s) else shutil.copyfile(s, t))
    log.close()
    print('OK %s %d bytes (cmake, %.0f s)' % (a.name, os.path.getsize(os.path.join(dest, a.name + '.dll')), time.time() - t0))
    return 0


if __name__ == '__main__':
    sys.exit(main())
