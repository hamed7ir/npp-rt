# Notepad++ RT build driver: compiles Notepad++ (PowerEditor + Scintilla + Lexilla + Boost regex) for Windows ARM32
# (Thumb-2, ARMNT) with llvm-rt 2.4 (clang-cl + lld-link), static CRT, PE subsystem 6.02 (Windows RT 8.1 and
# Windows 10 ARM32). x64 builds the same sources for tests on the build machine.
#
#   python npp-rt\build\build.py <plain|thinlto|instr|pgo> [--arch arm|x64] [--jobs N] [--fresh] [--profile X]
#
# The source lists come from upstream's own project files (notepadPlus.vcxproj + notepadPlus.uchardet.targets for
# Notepad++, the folders that Scintilla.vcxproj / Lexilla.vcxproj compile). Nothing is written into the source tree:
# objects, .res, generated headers and binaries go to <out>\<arch>-<variant>\. Incremental: an object is rebuilt when
# its source, a header it includes (clang -MD) or its flags change.
import argparse, glob, hashlib, json, os, re, shutil, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..', '..'))          # the Notepad++ tree (npp-rt\ is inside it)
PE = os.path.join(REPO, 'PowerEditor')

RT = os.environ.get('RT_TOOLCHAIN', r'F:\cr\rt24-cr')
CLANG_SHA = 'f24b35ac6539a117afca2cf67a87e7d80b0e3c9d5ed981dbe7884664040f1d27'   # rt2.4 clang-cl.exe
VC = os.environ.get('RT_VCTOOLS', r'D:\Program Files\vs22buildtools\VC\Tools\MSVC\14.44.35207')
SDK = os.environ.get('RT_WINSDK', r'D:\Windows Kits\10')
SDKINC = '10.0.26100.0'
SDKLIB = {'arm': '10.0.19041.0', 'x64': '10.0.26100.0'}     # 19041 = last SDK with ARM32 import libraries
CLANGRT = os.path.join(RT, 'lib', 'clang', '23', 'lib', 'windows')
RCEXE = os.path.join(SDK, 'bin', SDKINC, 'x64', 'rc.exe')
TRIPLE = {'arm': 'thumbv7a-pc-windows-msvc', 'x64': 'x86_64-pc-windows-msvc'}
# rt2.4 ARM32: a strlen/wcslen loop that LoopIdiomRecognize turns into a call inside a C++ catch handler loses its
# funclet bundle, and the handler becomes a trap (0x80000003; the Qt RT session's PGO build hit it). Off at compile
# time, and at the ThinLTO link, where the pass runs again. Until rt2.5 carries the fix (llvm PR 246787).
ARM_LOOP_IDIOM_C = ['-mllvm', '-disable-loop-idiom-strlen', '-mllvm', '-disable-loop-idiom-wcslen']
ARM_LOOP_IDIOM_L = ['/mllvm:-disable-loop-idiom-strlen', '/mllvm:-disable-loop-idiom-wcslen']
# rt2.4 ARM32: -fprofile-generate traps in ARM instruction selection on the counters PGO adds for select instructions
# (Finder::getResultFilePaths in FindReplaceDlg.cpp; npp-rt work\isel-crash). Off for instr AND pgo: both phases
# must count the same way, or the profile's counters and CFG hashes do not match.
ARM_PGO_C = ['-mllvm', '-pgo-instr-select=false']
MACHINE = {'arm': 'ARM', 'x64': 'X64'}
SUBSYS = {'arm': '6.02', 'x64': '6.01'}
VARIANTS = ('plain', 'thinlto', 'instr', 'pgo')

NPP_DEFS = ['WIN32', '_WIN32_WINNT=_WIN32_WINNT_WIN7', 'NTDDI_VERSION=NTDDI_WIN7', '_WINDOWS', 'OEMRESOURCE', 'NOMINMAX',
            '_USE_64BIT_TIME_T', '_CRT_NONSTDC_NO_DEPRECATE', '_CRT_SECURE_NO_WARNINGS',
            '_CRT_SECURE_CPP_OVERLOAD_STANDARD_NAMES', '_CRT_SECURE_CPP_OVERLOAD_STANDARD_NAMES_COUNT',
            'NDEBUG', 'UNICODE', '_UNICODE']
SCI_DEFS = ['_CRT_SECURE_NO_DEPRECATE', 'BOOST_REGEX_STANDALONE', 'SCI_OWNREGEX', 'SCI_NAMESPACE', '_USRDLL', 'NDEBUG',
            'UNICODE', '_UNICODE', 'WIN32', '_WINDOWS']
LEX_DEFS = ['LEXILLA_NO_EXPORT', 'WIN32', '_CRT_SECURE_NO_DEPRECATE', '_WINDOWS', '_USRDLL', 'NDEBUG', 'UNICODE', '_UNICODE']
NPP_LIBS = ['comctl32.lib', 'shlwapi.lib', 'shell32.lib', 'Dbghelp.lib', 'Version.lib', 'Crypt32.lib', 'wintrust.lib',
            'Sensapi.lib', 'wininet.lib', 'imm32.lib', 'msimg32.lib', 'uxtheme.lib', 'dwmapi.lib',
            'kernel32.lib', 'user32.lib', 'gdi32.lib', 'comdlg32.lib', 'advapi32.lib', 'ole32.lib', 'oleaut32.lib',
            'uuid.lib', 'winhttp.lib']
# quiet the usual clang-on-MSVC-code noise; real errors still stop the build
WARN = ['-W3', '-Wno-unused-command-line-argument', '-Wno-microsoft-cast', '-Wno-pragma-pack', '-Wno-unknown-pragmas',
        '-Wno-deprecated-declarations', '-Wno-ignored-attributes', '-Wno-nonportable-include-path',
        '-Wno-missing-field-initializers', '-Wno-c++11-narrowing', '-Wno-unused-parameter', '-Wno-sign-compare']


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def below_normal():
    if os.name == 'nt':
        import ctypes
        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)


def vcxproj_items(path, kind):
    """ClCompile / ResourceCompile items of an upstream project file, as absolute paths (wildcards expanded)."""
    base = os.path.dirname(path)
    txt = open(path, encoding='utf-8-sig').read()
    out = []
    for m in re.finditer(r'<%s Include="([^"]+)"' % kind, txt):
        p = os.path.normpath(os.path.join(base, m.group(1).replace('$(ProjectDir)', '')))
        out += sorted(glob.glob(p)) if '*' in p else [p]
    return out


def npp_sources():
    vc = os.path.join(PE, 'visual.net')
    src = vcxproj_items(os.path.join(vc, 'notepadPlus.vcxproj'), 'ClCompile')
    src += vcxproj_items(os.path.join(vc, 'notepadPlus.uchardet.targets'), '_ClCompileUchardet')
    # the project has "Misc\PluginsManager" next to "MISC\..." (case-insensitive on Windows): keep one spelling
    seen, res = set(), []
    for s in src:
        k = s.lower()
        if k not in seen:
            seen.add(k)
            res.append(s)
    return res


def sci_sources():
    return vcxproj_items(os.path.join(REPO, 'scintilla', 'win32', 'Scintilla.vcxproj'), 'ClCompile')


def lex_sources():
    return vcxproj_items(os.path.join(REPO, 'lexilla', 'src', 'Lexilla.vcxproj'), 'ClCompile')


def npp_includes():
    props = open(os.path.join(PE, 'visual.net', 'notepadPlus.Cpp.props'), encoding='utf-8-sig').read()
    m = re.search(r'<AdditionalIncludeDirectories>([^<]+)</AdditionalIncludeDirectories>', props)
    inc = [os.path.normpath(os.path.join(PE, 'visual.net', p)) for p in m.group(1).split(';') if p and '%' not in p]
    m = re.search(r'<ExternalIncludePath>([^<]+)</ExternalIncludePath>', props)
    inc += [os.path.normpath(os.path.join(PE, 'visual.net', p)) for p in m.group(1).split(';') if p and '$' not in p]
    return inc


def gen_hashes(gen, trust):
    """NppRtHashes.h: the SHA-256 of the gup.exe / nppPluginList.dll builds Notepad++ RT accepts (Plugins Admin).
    trust = file paths; gup*.exe go to the gup list, everything else to the plugin-list list. None = Plugins Admin
    stays off (nothing matches)."""
    gup, lst = [], []
    for f in trust or []:
        (gup if os.path.basename(f).lower().startswith('gup') else lst).append((sha256(f), f))
    def arr(name, items):
        body = ''.join('\t\tL"%s",   // %s\n' % (h, os.path.basename(os.path.dirname(os.path.dirname(f))) + '\\' +
                                                 os.path.basename(f)) for h, f in items)
        return '\tinline const wchar_t* const %s[] = {\n%s\t\tnullptr };\n' % (name, body)
    txt = ('// NppRtHashes.h - made by npp-rt\\build\\build.py --trust (do not edit)\n#pragma once\n'
           'namespace NppRtHashes\n{\n' + arr('gup', gup) + arr('pluginList', lst) + '}\n')
    p = os.path.join(gen, 'NppRtHashes.h')
    if not os.path.exists(p) or open(p).read() != txt:
        open(p, 'w', newline='\r\n').write(txt)


def gen_headers(gen):
    """NppLibsVersion.h (upstream makes it with NppLibsVersionH-generator.bat inside the source tree)."""
    os.makedirs(gen, exist_ok=True)
    def find(path, pat):
        m = re.search(pat, open(path, encoding='utf-8', errors='replace').read())
        return m.group(1) if m else '"N/A"'
    sci = find(os.path.join(REPO, 'scintilla', 'win32', 'ScintRes.rc'), r'#define VERSION_SCINTILLA (".*?")')
    lex = find(os.path.join(REPO, 'lexilla', 'src', 'LexillaVersion.rc'), r'#define VERSION_LEXILLA (".*?")')
    bst = find(os.path.join(REPO, 'boostregex', 'boost', 'version.hpp'), r'#define BOOST_LIB_VERSION (".*?")')
    txt = ('// NppLibsVersion.h\n// - made by npp-rt\\build\\build.py\n#define NPP_SCINTILLA_VERSION %s\n'
           '#define NPP_LEXILLA_VERSION %s\n#define NPP_BOOST_REGEX_VERSION %s\n' % (sci, lex, bst))
    p = os.path.join(gen, 'NppLibsVersion.h')
    if not os.path.exists(p) or open(p).read() != txt:
        open(p, 'w', newline='\r\n').write(txt)
    man = os.path.join(PE, 'src', 'notepad++.exe.manifest').replace('\\', '\\\\')
    rc = '#include <winuser.h>\nCREATEPROCESS_MANIFEST_RESOURCE_ID RT_MANIFEST "%s"\n' % man
    p = os.path.join(gen, 'manifest.rc')
    if not os.path.exists(p) or open(p).read() != rc:
        open(p, 'w', newline='\r\n').write(rc)
    return p


class Builder:
    def __init__(s, a):
        s.a = a
        s.root = os.path.join(a.out, '%s-%s%s' % (a.arch, a.variant, a.tag))
        s.logs = os.path.join(s.root, 'logs')
        s.gen = os.path.join(s.root, 'gen')
        os.makedirs(s.logs, exist_ok=True)
        s.lock = threading.Lock()
        s.failed = []
        s.done = s.skipped = 0

    def common(s):
        a = s.a
        c = ['--target=' + TRIPLE[a.arch], '-vctoolsdir', VC, '-winsdkdir', SDK, '-winsdkversion', SDKINC, '/nologo',
             '-Brepro', '-Z7', '/MT', '/O2', '/Gw', '/Gy', '/EHsc', '/utf-8', '/Zc:__cplusplus', '/permissive-'] + WARN
        if a.arch == 'arm':
            c += ARM_LOOP_IDIOM_C
            if a.variant in ('instr', 'pgo'):
                c += ARM_PGO_C
        if a.variant in ('thinlto', 'pgo'):
            c += ['-flto=thin']
        if a.variant == 'instr':
            c += ['-fprofile-generate', '-DNPPRT_PGO_INSTR']   # winmain: the profiles go into <exe dir>\pgo
        if a.variant == 'pgo':
            c += ['-fprofile-use=' + a.profile, '-Wno-profile-instr-missing', '-Wno-profile-instr-unprofiled',
                  '-Wno-profile-instr-out-of-date', '-Wno-backend-plugin']
        return c

    def compile_one(s, src, obj, flags):
        d = obj[:-4] + '.d'
        cmdf = obj[:-4] + '.cmd'
        cmd = [os.path.join(RT, 'bin', 'clang-cl.exe')] + flags + ['/c', src, '/Fo' + obj,
                                                                   '/clang:-MD', '/clang:-MF' + d]
        key = hashlib.sha256('\0'.join(cmd).encode()).hexdigest()
        if not s.a.fresh and os.path.exists(obj) and os.path.exists(d) and os.path.exists(cmdf) \
                and open(cmdf).read() == key:
            t = os.path.getmtime(obj)
            deps = open(d, encoding='utf-8', errors='replace').read().replace('\\\n', ' ').split(':', 2)[-1]
            files = [x.replace('\\ ', ' ') for x in re.findall(r'(?:\\ |[^\s])+', deps)]
            if all(os.path.exists(f) and os.path.getmtime(f) <= t for f in files):
                with s.lock:
                    s.skipped += 1
                return True
        os.makedirs(os.path.dirname(obj), exist_ok=True)
        p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
        out = (p.stdout + p.stderr).strip()
        # clang-cl echoes the file name; keep only real messages
        out = '\n'.join(l for l in out.splitlines() if l.strip() and l.strip() != os.path.basename(src))
        with s.lock:
            if out:
                s.log.write('== %s\n%s\n' % (src, out))
                s.log.flush()
            if p.returncode != 0:
                s.failed.append(src)
                print('  FAIL', os.path.relpath(src, REPO), flush=True)
            else:
                open(cmdf, 'w').write(key)
                s.done += 1
        return p.returncode == 0

    def objs(s, comp, sources, base):
        return [(src, os.path.join(s.root, 'obj', comp, os.path.splitext(os.path.relpath(src, base))[0] + '.obj'))
                for src in sources]

    def run(s):
        a = s.a
        manifest_rc = gen_headers(s.gen)
        gen_hashes(s.gen, a.trust)
        c = s.common()
        sci_inc = [os.path.join(REPO, 'scintilla', p) for p in ('include', 'src')] + [os.path.join(REPO, 'boostregex')]
        lex_inc = [os.path.join(REPO, 'lexilla', 'include'), os.path.join(REPO, 'scintilla', 'include'),
                   os.path.join(REPO, 'lexilla', 'lexlib')]
        npp_inc = [s.gen] + npp_includes()
        units = []
        f_sci = c + ['/std:c++17'] + ['-D' + d for d in SCI_DEFS] + ['-I' + i for i in sci_inc]
        f_lex = c + ['/std:c++17'] + ['-D' + d for d in LEX_DEFS] + ['-I' + i for i in lex_inc]
        f_npp = c + ['/std:c++20'] + ['-D' + d for d in NPP_DEFS] + ['-I' + i for i in npp_inc]
        units += [(x, y, f_sci) for x, y in s.objs('scintilla', sci_sources(), REPO)]
        units += [(x, y, f_lex) for x, y in s.objs('lexilla', lex_sources(), REPO)]
        units += [(x, y, f_npp) for x, y in s.objs('npp', npp_sources(), REPO)]
        missing = [u[0] for u in units if not os.path.exists(u[0])]
        if missing:
            sys.exit('missing sources: ' + ' '.join(missing))
        print('Notepad++ RT build: %s %s -> %s (%d sources, %d jobs)' % (a.arch, a.variant, s.root, len(units), a.jobs),
              flush=True)
        t0 = time.time()
        with open(os.path.join(s.logs, 'compile.log'), 'w', encoding='utf-8') as s.log:
            with ThreadPoolExecutor(a.jobs) as ex:
                list(ex.map(lambda u: s.compile_one(*u), units))
        print('compile: %d built, %d up to date, %d failed, %.0f s' % (s.done, s.skipped, len(s.failed),
                                                                      time.time() - t0), flush=True)
        if s.failed:
            return 1
        # resources
        res_dir = os.path.join(s.root, 'res')
        os.makedirs(res_dir, exist_ok=True)
        rcs = vcxproj_items(os.path.join(PE, 'visual.net', 'notepadPlus.vcxproj'), 'ResourceCompile') + [manifest_rc]
        env = dict(os.environ)
        env['INCLUDE'] = ';'.join([os.path.join(VC, 'include'), os.path.join(SDK, 'Include', SDKINC, 'ucrt'),
                                   os.path.join(SDK, 'Include', SDKINC, 'um'),
                                   os.path.join(SDK, 'Include', SDKINC, 'shared')] + npp_inc)
        res = []
        with open(os.path.join(s.logs, 'rc.log'), 'w', encoding='utf-8') as lf:
            for rc in rcs:
                r = os.path.join(res_dir, os.path.splitext(os.path.basename(rc))[0] + '.res')
                cmd = [RCEXE, '/nologo', '/DUNICODE', '/D_UNICODE', '/DNDEBUG', '/fo', r, rc]
                p = subprocess.run(cmd, cwd=os.path.dirname(rc), env=env, capture_output=True, text=True,
                                   encoding='utf-8', errors='replace')
                lf.write(' '.join(cmd) + '\n' + p.stdout + p.stderr)
                if p.returncode != 0:
                    print('  RC FAIL', rc, flush=True)
                    return 1
                res.append(r)
        # link
        bindir = os.path.join(s.root, 'bin')
        os.makedirs(bindir, exist_ok=True)
        exe = os.path.join(bindir, 'notepad++.exe')
        lib = [os.path.join(VC, 'lib', a.arch), os.path.join(SDK, 'Lib', SDKLIB[a.arch], 'ucrt', a.arch),
               os.path.join(SDK, 'Lib', SDKLIB[a.arch], 'um', a.arch), CLANGRT]
        l = ['/nologo', '/MACHINE:' + MACHINE[a.arch], '/SUBSYSTEM:WINDOWS,' + SUBSYS[a.arch], '/OUT:' + exe,
             '/PDB:' + os.path.join(bindir, 'notepad++.pdb'), '/DEBUG:FULL', '/OPT:REF', '/OPT:ICF', '/Brepro',
             '/DYNAMICBASE', '/NXCOMPAT', '/DEPENDENTLOADFLAG:0x800', '/MANIFEST:NO'] + ['/LIBPATH:' + x for x in lib]
        if a.arch == 'arm':
            l += ['/LARGEADDRESSAWARE']
        if a.variant in ('thinlto', 'pgo'):
            l += ['/opt:lldltojobs=%d' % min(a.jobs, 8)]
            if a.arch == 'arm':
                l += ARM_LOOP_IDIOM_L
        if a.variant == 'instr':
            # rt2.4's profile runtime by its full path: MSVC 14.44's lib\x64 has an older clang_rt.profile-x86_64.lib
            # (raw version 10, another profile data layout) that wins when it comes first on the library path
            prt = 'clang_rt.profile-%s.lib' % ('arm' if a.arch == 'arm' else 'x86_64')
            l += ['/NODEFAULTLIB:clang_rt.profile.lib', '/NODEFAULTLIB:' + prt, os.path.join(CLANGRT, prt)]
        rsp = os.path.join(s.root, 'link.rsp')
        with open(rsp, 'w', encoding='utf-8') as f:
            for x in l + [u[1] for u in units] + res + NPP_LIBS:
                f.write('"%s"\n' % x)
        t1 = time.time()
        p = subprocess.run([os.path.join(RT, 'bin', 'lld-link.exe'), '@' + rsp], capture_output=True, text=True,
                           encoding='utf-8', errors='replace')
        open(os.path.join(s.logs, 'link.log'), 'w', encoding='utf-8').write(p.stdout + p.stderr)
        if p.returncode != 0:
            print('LINK FAIL (see %s)\n%s' % (os.path.join(s.logs, 'link.log'), (p.stdout + p.stderr)[-3000:]))
            return 1
        print('link: %.0f s -> %s (%d bytes)' % (time.time() - t1, exe, os.path.getsize(exe)), flush=True)
        return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('variant', choices=VARIANTS)
    ap.add_argument('--arch', default='arm', choices=('arm', 'x64'))
    ap.add_argument('--out', default=os.environ.get('RT_OUT', r'F:\npp-rt\out'))
    ap.add_argument('--jobs', type=int, default=8)
    ap.add_argument('--profile')
    ap.add_argument('--fresh', action='store_true', help='recompile everything (objects are overwritten)')
    ap.add_argument('--tag', default='')
    ap.add_argument('--trust', action='append', default=[],
                    help='gup.exe / nppPluginList.dll whose SHA-256 Plugins Admin accepts (repeat for each)')
    a = ap.parse_args()
    if a.jobs > 8:
        sys.exit('at most 8 jobs on this shared server')
    if a.variant == 'pgo':
        if not a.profile or not os.path.isfile(a.profile):
            sys.exit('pgo needs --profile <merged .profdata>')
        a.profile = os.path.abspath(a.profile)
    below_normal()
    if sha256(os.path.join(RT, 'bin', 'clang-cl.exe')) != CLANG_SHA:
        print('WARNING: clang-cl.exe is not the rt2.4 release build')
    sys.exit(Builder(a).run())


if __name__ == '__main__':
    main()
