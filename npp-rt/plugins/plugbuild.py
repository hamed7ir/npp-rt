# Notepad++ RT plugin builder: builds a Notepad++ plugin's Visual Studio project (.vcxproj) for Windows ARM32
# (Thumb-2) with llvm-rt 2.4 (clang-cl + lld-link), static CRT, PE subsystem 6.02, without MSBuild.
#
#   python npp-rt\plugins\plugbuild.py <plugin source folder> <plugin folder-name> [--variant plain|thinlto]
#          [--arch arm|x64] [--out DIR] [--jobs N] [--project X.vcxproj] [--fresh]
#
# It reads the project like MSBuild would for one configuration (Release, platform ARM64 > Win32 > x64: the ARM64
# configuration never has x86 assembly), follows ProjectReference to static-library projects and compiles their
# sources into the plugin, honours ExcludedFromBuild, the .def file, the resource scripts and the extra libraries.
# Per-plugin fixes live in recipes.json next to this file (extra defines/includes/sources/libs, excluded sources).
# Output: <out>\plugins-<arch>-<variant>\<folder-name>\<folder-name>.dll (Notepad++ wants that exact layout).
import argparse, glob, hashlib, json, os, re, shutil, subprocess, sys, threading, time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'build'))
import build as B   # toolchain paths, WARN flags

NS = '{http://schemas.microsoft.com/developer/msbuild/2003}'
DEFAULT_LIBS = ['kernel32.lib', 'user32.lib', 'gdi32.lib', 'comdlg32.lib', 'comctl32.lib', 'shell32.lib', 'shlwapi.lib',
                'advapi32.lib', 'ole32.lib', 'oleaut32.lib', 'uuid.lib', 'version.lib', 'imm32.lib', 'winspool.lib',
                'uxtheme.lib', 'msimg32.lib']
DROP_DEFS = re.compile(r'^(_?WIN64|_M_X64|_AMD64_|_ARM64_|_M_ARM64|_X86_|_DEBUG|DEBUG)$')
SKIP_DIRS = re.compile(r'(^|[\\/])(tests?|unittests?|gtest|gmock|googletest|googlemock|benchmarks?|samples?|examples?)([\\/]|$)', re.I)


def norm(p):
    return os.path.normpath(p) if p else p


class Proj:
    """One .vcxproj evaluated for one configuration."""

    def __init__(s, path, config, platform, sln_dir):
        s.path = os.path.abspath(path)
        s.dir = os.path.dirname(s.path) + '\\'
        s.props = {'Configuration': config, 'Platform': platform, 'ProjectDir': s.dir,
                   'MSBuildProjectDirectory': s.dir.rstrip('\\'), 'MSBuildThisFileDirectory': s.dir,
                   'SolutionDir': sln_dir.rstrip('\\') + '\\', 'ProjectName': os.path.splitext(os.path.basename(path))[0],
                   'MSBuildProjectName': os.path.splitext(os.path.basename(path))[0],
                   'PlatformTarget': platform, 'PlatformShortName': platform, 'PlatformToolset': 'v143',
                   'VisualStudioVersion': '17.0', 'DefaultPlatformToolset': 'v143', 'CharacterSet': ''}
        s.cl = {}     # ClCompile item-definition metadata
        s.link = {}
        s.lib = {}
        s.rc = {}
        s.items = []  # (kind, file, metadata)
        s.refs = []
        s.load(s.path, s.dir)

    # ── MSBuild-ish expansion and conditions ──
    def expand(s, v, here=None):
        if v is None:
            return ''
        def rep(m):
            k = m.group(1)
            if k == 'MSBuildThisFileDirectory' and here:
                return here
            return s.props.get(k, '')
        for _ in range(5):
            n = re.sub(r'\$\(([A-Za-z_][A-Za-z0-9_]*)\)', rep, v)
            if n == v:
                break
            v = n
        return v

    def cond(s, c, here):
        if not c:
            return True
        e = s.expand(c, here)
        e = re.sub(r"(?i)exists\(\s*'([^']*)'\s*\)",
                   lambda m: 'True' if os.path.exists(os.path.join(here, m.group(1))) else 'False', e)
        e = re.sub(r"'([^']*)'\s*==\s*'([^']*)'", lambda m: str(m.group(1).lower() == m.group(2).lower()), e)
        e = re.sub(r"'([^']*)'\s*!=\s*'([^']*)'", lambda m: str(m.group(1).lower() != m.group(2).lower()), e)
        e = re.sub(r'(?i)\band\b', ' and ', re.sub(r'(?i)\bor\b', ' or ', e))
        e = e.replace('!', ' not ')
        try:
            return bool(eval(e, {'__builtins__': {}}, {'True': True, 'False': False}))
        except Exception:
            return False

    def meta(s, el, here, into):
        for m in el:
            tag = m.tag.replace(NS, '')
            if not s.cond(m.get('Condition'), here):
                continue
            v = s.expand(m.text or '', here)
            old = into.get(tag, '')
            # %(X) = the inherited value
            v = re.sub(r'%\(' + tag + r'\)', lambda _: old, v)
            into[tag] = v

    def load(s, path, here):
        try:
            root = ET.parse(path).getroot()
        except Exception as e:
            print('  cannot read', path, e)
            return
        for el in root:
            tag = el.tag.replace(NS, '')
            if not s.cond(el.get('Condition'), here):
                continue
            if tag == 'PropertyGroup':
                for p in el:
                    if s.cond(p.get('Condition'), here):
                        s.props[p.tag.replace(NS, '')] = s.expand(p.text or '', here)
            elif tag == 'Import' or tag == 'ImportGroup':
                imps = [el] if tag == 'Import' else [x for x in el if x.tag.replace(NS, '') == 'Import']
                for imp in imps:
                    if not s.cond(imp.get('Condition'), here):
                        continue
                    pr = s.expand(imp.get('Project'), here)
                    if '$(' in imp.get('Project', '') and not os.path.isabs(pr):
                        continue
                    full = norm(os.path.join(here, pr))
                    if os.path.isfile(full) and 'Microsoft.Cpp' not in full and 'VCTargets' not in full:
                        s.load(full, os.path.dirname(full) + '\\')
            elif tag == 'ItemDefinitionGroup':
                for d in el:
                    k = d.tag.replace(NS, '')
                    if not s.cond(d.get('Condition'), here):
                        continue
                    tgt = {'ClCompile': s.cl, 'Link': s.link, 'Lib': s.lib, 'ResourceCompile': s.rc}.get(k)
                    if tgt is not None:
                        s.meta(d, here, tgt)
            elif tag == 'ItemGroup':
                for it in el:
                    k = it.tag.replace(NS, '')
                    if not s.cond(it.get('Condition'), here):
                        continue
                    inc = s.expand(it.get('Include'), here)
                    md = {}
                    s.meta(it, here, md)
                    if k == 'ProjectReference':
                        s.refs.append(norm(os.path.join(here, inc)))
                    elif k in ('ClCompile', 'ResourceCompile'):
                        for f in inc.split(';'):
                            f = f.strip()
                            if not f:
                                continue
                            full = norm(os.path.join(here, f))
                            files = sorted(glob.glob(full)) if '*' in full else [full]
                            for x in files:
                                s.items.append((k, x, md))

    @property
    def kind(s):
        return s.props.get('ConfigurationType', '')

    def target_name(s):
        return s.props.get('TargetName') or s.props['ProjectName']


# MFC for ARM32 (VS 2022 17.14 / 14.44 packages, unpacked by work\get-mfc-arm.py; the Build Tools here have only
# ATL for ARM). Recipe "mfc": true puts its headers first and its libraries on the link path.
MFC_DIR = os.environ.get('RT_MFC', r'F:\npp-rt\deps\atlmfc-14.44-arm\atlmfc')
MFC_INC = os.path.join(MFC_DIR, 'include')
SRC_EXT = ('.c', '.cpp', '.cc', '.cxx')
HDR_EXT = ('.h', '.hpp', '.hxx', '.hh', '.inl')
AUTO_SKIP = re.compile(r'(^|[\\/])(tests?|unittests?|gtest|gmock|googletest|benchmarks?|samples?|examples?|docs?|'
                       r'\.git|build|out|bin|obj|x64|x86|arm64|release|debug|packages|scripts|tools)([\\/]|$)', re.I)


def fix_encodings(repo, codepage=None):
    """clang reads UTF-8 only: UTF-16 sources/headers (MSVC reads them) and, with a recipe "codepage" (cp936 ...),
    sources in a legacy code page become UTF-8 (with a BOM when they are not plain ASCII). Resource scripts stay."""
    for root, dirs, files in os.walk(repo):
        dirs[:] = [d for d in dirs if d != '.git']
        for f in files:
            if not f.lower().endswith(SRC_EXT + HDR_EXT):
                continue
            p = os.path.join(root, f)
            b = open(p, 'rb').read()
            text = None
            if b[:2] in (b'\xff\xfe', b'\xfe\xff'):
                text = b.decode('utf-16')
            elif codepage:
                try:
                    b.decode('utf-8')
                except UnicodeDecodeError:
                    text = b.decode(codepage, errors='replace')
            if text is None:
                continue
            text = text.lstrip('﻿')
            data = text.encode('utf-8')
            if any(ch > 127 for ch in data):
                data = b'\xef\xbb\xbf' + data
            open(p, 'wb').write(data)


class AutoProj:
    """A plugin without a Visual Studio project: its sources (tests, samples, docs and build folders left out),
    every folder with headers as include folder, its .def and its resource scripts. Recipes can narrow it down:
    "auto_dirs" (folders to take sources from), "exclude" (sources to leave out), "rc" (the resource scripts)."""

    def __init__(s, repo, name, r):
        s.dir = repo + '\\'
        s.props = {'CharacterSet': r.get('charset', 'Unicode'), 'ConfigurationType': 'DynamicLibrary'}
        s.cl = {'LanguageStandard': r.get('std_auto', 'stdcpp20')}
        s.link = {}
        s.rc = {}
        s.refs = []
        s.items = []
        roots = [os.path.join(repo, d) for d in r.get('auto_dirs', [''])]
        incs, defs = set(), []
        for top in roots:
            for root, dirs, files in os.walk(top):
                rel = os.path.relpath(root, repo)
                if rel != '.' and AUTO_SKIP.search(rel):
                    dirs[:] = []
                    continue
                for f in files:
                    p = os.path.join(root, f)
                    fl = f.lower()
                    if fl.endswith(SRC_EXT):
                        s.items.append(('ClCompile', p, {}))
                    elif fl.endswith(HDR_EXT):
                        incs.add(root)
                    elif fl.endswith('.rc') and 'rc' not in r:
                        s.items.append(('ResourceCompile', p, {}))
                    elif fl.endswith('.def'):
                        defs.append(p)
        for x in r.get('rc', []):
            s.items.append(('ResourceCompile', os.path.join(repo, x), {}))
        s.cl['AdditionalIncludeDirectories'] = ';'.join(sorted(incs) + [repo])
        if defs:
            defs.sort(key=lambda p: (name.lower() not in os.path.basename(p).lower(), len(p)))
            s.link['ModuleDefinitionFile'] = defs[0]
        s.path = os.path.join(repo, '(auto)')

    @property
    def kind(s):
        return 'DynamicLibrary'


def find_sln_dir(path, top):
    d = os.path.dirname(os.path.abspath(path))
    while True:
        if glob.glob(os.path.join(d, '*.sln')) or glob.glob(os.path.join(d, '*.slnx')):
            return d
        if os.path.normcase(d) == os.path.normcase(top) or os.path.dirname(d) == d:
            return os.path.dirname(os.path.abspath(path))
        d = os.path.dirname(d)


def platforms_of(path):
    txt = open(path, encoding='utf-8-sig', errors='replace').read()
    return set(re.findall(r'<ProjectConfiguration Include="[^|"]+\|([^"]+)"', txt))


def pick_platform(path):
    have = platforms_of(path)
    for p in ('ARM64', 'Win32', 'x64', 'x86', 'ARM'):
        if p in have:
            return p
    return 'Win32'


def pick_config(path, plat):
    """'Release', or the Unicode release configuration when the project has one ("Unicode Release" next to an ANSI
    "Release": Notepad++ only loads Unicode plugins)."""
    txt = open(path, encoding='utf-8-sig', errors='replace').read()
    have = set(re.findall(r'<ProjectConfiguration Include="([^|"]+)\|' + re.escape(plat) + '"', txt))
    for c in ('Unicode Release', 'Release Unicode', 'ReleaseUnicode', 'Release_Unicode', 'Release'):
        if c in have:
            return c
    return 'Release'


def candidates(repo):
    out = []
    for p in glob.glob(os.path.join(repo, '**', '*.vcxproj'), recursive=True):
        rel = os.path.relpath(p, repo)
        if SKIP_DIRS.search(os.path.dirname(rel)):
            continue
        txt = open(p, encoding='utf-8-sig', errors='replace').read()
        if 'DynamicLibrary' in txt:
            out.append(p)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('repo')
    ap.add_argument('name', help="the plugin's folder-name (= its DLL name)")
    ap.add_argument('--variant', default='plain', choices=('plain', 'thinlto', 'instr', 'pgo'))
    ap.add_argument('--profiles', default=r'F:\npp-rt\pgo\plugins',
                    help='pgo: the folder of <folder-name>.profdata (a plugin without one builds as ThinLTO alone)')
    ap.add_argument('--arch', default='arm', choices=('arm', 'x64'))
    ap.add_argument('--out', default=r'F:\npp-rt\out')
    ap.add_argument('--jobs', type=int, default=4)
    ap.add_argument('--project')
    ap.add_argument('--fresh', action='store_true')
    ap.add_argument('--auto', action='store_true', help='no Visual Studio project: build every source')
    ap.add_argument('--helper', help='build a helper program of the plugin (recipe "helpers"), by its exe name')
    a = ap.parse_args()
    B.below_normal()
    sys.path.insert(0, HERE)
    import recipes_load
    recipes = recipes_load.load()
    r = recipes.get(a.name, {})
    repo = os.path.abspath(a.repo)
    # Notepad++ RT source fixes for this plugin (npp-rt\plugins\patches\<file>), applied once (git apply)
    bad = recipes_load.apply_patches(a.name, repo, r)
    if bad:
        print(bad)
        return 1
    # a helper program the plugin runs (NppSaveAsAdmin's NppAdminAccess.exe ...): its own recipe in "helpers"
    helper = None
    if a.helper:
        helper = next((h for h in r.get('helpers', []) if h['exe'].lower() == a.helper.lower()), None)
        if helper is None:
            print('FAIL-HELPER no helper %s in the recipe of %s' % (a.helper, a.name))
            return 1
        r = dict(helper)
    proj = a.project or r.get('project')
    if proj:
        proj = os.path.join(repo, proj)
    else:
        c = candidates(repo)
        # prefer the newest Visual Studio project when a repo keeps one per VS version (NppExec_VC2022 ...)
        c.sort(key=lambda p: (not re.search(re.escape(a.name.lower()), os.path.basename(p).lower()),
                              -max([int(x) for x in re.findall(r'20\d\d', p)] or [0]), len(p)))
        if not c and not (a.auto or r.get('auto')):
            print('NOPROJ no DynamicLibrary .vcxproj in', repo)
            return 2
        proj = c[0] if c else None
    fix_encodings(repo, r.get('codepage'))
    if proj is None or r.get('auto'):
        # no Visual Studio project (a build.bat calling cl.exe, an old .vcproj ...): every source of the repo
        top = AutoProj(repo, a.name, r)
        proj, plat = '(auto: every source)', 'auto'
    else:
        plat = r.get('platform') or pick_platform(proj)
        top = Proj(proj, r.get('config') or pick_config(proj, plat), plat, find_sln_dir(proj, repo))
    projs = [top]
    seen = {os.path.normcase(top.path)}
    i = 0
    while i < len(projs):
        for ref in projs[i].refs:
            if os.path.normcase(ref) in seen or not os.path.isfile(ref):
                continue
            seen.add(os.path.normcase(ref))
            rp = pick_platform(ref)
            p = Proj(ref, pick_config(ref, rp), rp, find_sln_dir(ref, repo))
            if p.kind == 'StaticLibrary':
                projs.append(p)
        i += 1
    root = os.path.join(a.out, 'plugins-%s-%s' % (a.arch, a.variant))
    # the variant's flags (shim_build.variant_flags); helper programs build as ThinLTO in instr/pgo
    import shim_build
    v = 'thinlto' if helper and a.variant in ('instr', 'pgo') else a.variant
    prof = os.path.join(a.profiles, a.name + '.profdata') if v == 'pgo' else None
    if prof and not os.path.isfile(prof):
        prof = None
    vcflags, vlflags = shim_build.variant_flags(a.arch, v, prof, a.jobs)
    work = os.path.join(root, '_work', a.name)
    dest = os.path.join(root, a.name)
    if helper:
        work = os.path.join(work, '_' + os.path.splitext(helper['exe'])[0])
    os.makedirs(work, exist_ok=True)
    os.makedirs(dest, exist_ok=True)
    units, rcs = [], []
    excl = [x.lower().replace('/', '\\') for x in r.get('exclude', [])]
    for p in projs:
        cl = p.cl
        defs = [d.strip() for d in cl.get('PreprocessorDefinitions', '').split(';') if d.strip()]
        defs = [d for d in defs if not DROP_DEFS.match(d.split('=')[0])]
        cs = p.props.get('CharacterSet', '')
        if cs == 'Unicode':
            defs += ['UNICODE', '_UNICODE']
        elif cs == 'MultiByte':
            defs += ['_MBCS']
        defs += ['WIN32', '_WINDOWS', 'NDEBUG', '_CRT_SECURE_NO_WARNINGS'] + ([] if helper else ['_USRDLL']) + \
            r.get('defines', [])
        incs = [norm(os.path.join(p.dir, x.strip())) for x in
                (cl.get('AdditionalIncludeDirectories', '') + ';' + p.props.get('IncludePath', '').replace('$(IncludePath)', '')
                 + ';' + p.props.get('ExternalIncludePath', '')).split(';')
                if x.strip() and '$(' not in x and '%(' not in x]
        incs = [x for x in incs if os.path.isdir(x)]
        incs += [norm(os.path.join(repo, x)) for x in r.get('includes', [])]
        if r.get('mfc'):
            incs = [MFC_INC] + incs   # before the Build Tools' atlmfc\include (ATL only, no MFC for ARM there)
        std = {'stdcpp14': '/std:c++14', 'stdcpp17': '/std:c++17', 'stdcpp20': '/std:c++20',
               'stdcpplatest': '/std:c++latest'}.get(cl.get('LanguageStandard', ''), r.get('std', '/std:c++17'))
        eh = '/EHa' if cl.get('ExceptionHandling') == 'Async' else ('' if cl.get('ExceptionHandling') == 'false' else '/EHsc')
        f = ['--target=' + B.TRIPLE[a.arch], '-vctoolsdir', B.VC, '-winsdkdir', B.SDK, '-winsdkversion', B.SDKINC,
             '/nologo', '-Brepro', '-Z7', '/MT', '/O2', '/Gy', '/Gw', '/utf-8', '/Zc:wchar_t'] + B.WARN + \
            ['-Wno-everything'] + ([eh] if eh and eh != '/EHa' else (['/EHsc'] if eh == '/EHa' else []))
        if cl.get('RuntimeTypeInfo') == 'false':
            f += ['/GR-']
        f += vcflags
        f += ['-D' + d for d in defs] + ['-I' + x for x in incs] + r.get('cflags', [])
        for fi in [x for x in cl.get('ForcedIncludeFiles', '').split(';') if x.strip()]:
            f += ['/FI' + fi.strip()]
        for kind, src, md in p.items:
            if md.get('ExcludedFromBuild', '').lower() == 'true':
                continue
            rel = os.path.relpath(src, repo).lower()
            if any(rel == e or rel.startswith(e.rstrip('*')) and e.endswith('*') for e in excl):
                continue
            if kind == 'ResourceCompile':
                rcs.append((src, p))
                continue
            ext = os.path.splitext(src)[1].lower()
            ff = list(f)
            if ext == '.c' or md.get('CompileAs') == 'CompileAsC' or cl.get('CompileAs') == 'CompileAsC' and ext != '.cpp':
                ff = [x for x in ff if not x.startswith('/std:c++')] + ['/TC']
            else:
                ff += [std]
            if md.get('PreprocessorDefinitions'):
                ff += ['-D' + d.strip() for d in md['PreprocessorDefinitions'].split(';')
                       if d.strip() and not d.startswith('%(')]
            obj = os.path.join(work, 'obj', hashlib.sha1(os.path.relpath(src, repo).lower().encode()).hexdigest()[:10]
                               + '-' + os.path.splitext(os.path.basename(src))[0] + '.obj')
            units.append((src, obj, ff))
    for x in r.get('sources', []):
        src = norm(os.path.join(repo, x))
        p = projs[0]
        units.append((src, os.path.join(work, 'obj', 'extra-' + os.path.splitext(os.path.basename(src))[0] + '.obj'),
                      units[0][2] if units else []))
    log = open(os.path.join(work, 'build.log'), 'w', encoding='utf-8')
    log.write('project %s (%s) + %d static libs, %d sources, %d rc\n' %
              (proj, plat, len(projs) - 1, len(units), len(rcs)))
    if not units:
        # e.g. a Rust plugin with a stray .vcxproj: linking only the shim objects would make a DLL without the plugin
        log.close()
        print('FAIL-SRC %s: no C or C++ sources in %s' % (a.name, proj))
        return 1
    failed = []
    lock = threading.Lock()

    def cc(u):
        src, obj, ff = u
        os.makedirs(os.path.dirname(obj), exist_ok=True)
        if not a.fresh and os.path.exists(obj) and os.path.getmtime(obj) > os.path.getmtime(src):
            return True
        cmd = [os.path.join(B.RT, 'bin', 'clang-cl.exe')] + ff + ['/c', src, '/Fo' + obj]
        p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
        out = '\n'.join(l for l in (p.stdout + p.stderr).splitlines() if l.strip() and l.strip() != os.path.basename(src))
        with lock:
            if out or p.returncode:
                log.write('== %s (rc %d)\n%s\n' % (src, p.returncode, out[-6000:]))
            if p.returncode:
                failed.append(src)
        return p.returncode == 0

    t0 = time.time()
    with ThreadPoolExecutor(a.jobs) as ex:
        list(ex.map(cc, units))
    if failed:
        log.close()
        print('FAIL-CC %s: %d of %d sources failed (%s)' % (a.name, len(failed), len(units),
                                                            os.path.join(work, 'build.log')))
        return 1
    res = []
    env = dict(os.environ)
    # recipe "mfc": the real MFC headers (afxres.h with MFC's resource ids) instead of the afxres.h shim
    env['INCLUDE'] = ';'.join(([MFC_INC] if r.get('mfc') else [os.path.join(HERE, 'shim')]) +
                              [os.path.join(B.VC, 'include'), os.path.join(B.VC, 'atlmfc', 'include'),
                               os.path.join(B.SDK, 'Include', B.SDKINC, 'ucrt'), os.path.join(B.SDK, 'Include', B.SDKINC, 'um'),
                               os.path.join(B.SDK, 'Include', B.SDKINC, 'shared')])
    for src, p in rcs:
        out = os.path.join(work, 'res', hashlib.sha1(src.lower().encode()).hexdigest()[:8] + '.res')
        os.makedirs(os.path.dirname(out), exist_ok=True)
        incs = [norm(os.path.join(p.dir, x.strip())) for x in
                (p.rc.get('AdditionalIncludeDirectories', '') + ';' + p.cl.get('AdditionalIncludeDirectories', '')).split(';')
                if x.strip() and '$(' not in x and '%(' not in x]
        defs = [d.strip() for d in p.rc.get('PreprocessorDefinitions', '').split(';') if d.strip() and '%(' not in d]
        cmd = [B.RCEXE, '/nologo', '/DNDEBUG', '/D_UNICODE', '/DUNICODE'] + ['/d' + d for d in defs] + \
              ['/i' + x for x in incs if os.path.isdir(x)] + ['/fo', out, src]
        pr = subprocess.run(cmd, cwd=os.path.dirname(src), env=env, capture_output=True, text=True, errors='replace')
        if pr.returncode:
            log.write('== RC %s\n%s%s\n' % (src, pr.stdout, pr.stderr))
            log.close()
            print('FAIL-RC %s (%s)' % (a.name, os.path.join(work, 'build.log')))
            return 1
        res.append(out)
    lk = top.link
    deff = r.get('def') and norm(os.path.join(repo, r['def'])) or \
        (lk.get('ModuleDefinitionFile') and norm(os.path.join(top.dir, lk['ModuleDefinitionFile'])))
    libs = [x.strip() for x in lk.get('AdditionalDependencies', '').split(';') if x.strip() and '%(' not in x]
    libs = [x for x in libs if os.path.basename(x).lower() not in [y.lower() for y in r.get('drop_libs', [])]]
    libs += r.get('libs', [])
    libdirs = [norm(os.path.join(top.dir, x.strip())) for x in lk.get('AdditionalLibraryDirectories', '').split(';')
               if x.strip() and '$(' not in x and '%(' not in x]
    lib = ([os.path.join(MFC_DIR, 'lib', a.arch)] if r.get('mfc') else []) + \
          [os.path.join(B.VC, 'lib', a.arch), os.path.join(B.VC, 'atlmfc', 'lib', a.arch),
           os.path.join(B.SDK, 'Lib', B.SDKLIB[a.arch], 'ucrt', a.arch),
           os.path.join(B.SDK, 'Lib', B.SDKLIB[a.arch], 'um', a.arch)] + [x for x in libdirs if os.path.isdir(x)]
    dll = os.path.join(dest, a.name + '.dll')
    l = ['/nologo', '/DLL', '/MACHINE:' + B.MACHINE[a.arch], '/SUBSYSTEM:WINDOWS,' + B.SUBSYS[a.arch], '/OUT:' + dll,
         '/PDB:' + os.path.join(work, a.name + '.pdb'), '/DEBUG:FULL', '/OPT:REF', '/OPT:ICF', '/Brepro',
         '/DYNAMICBASE', '/NXCOMPAT', '/MANIFEST:NO', '/IMPLIB:' + os.path.join(work, a.name + '.lib')] + \
        ['/LIBPATH:' + x for x in lib] + r.get('lflags', [])
    if helper:
        # an exe: no /DLL, /DEF or import library; console or windows as its project says
        dll = os.path.join(dest, helper.get('to', helper['exe']))
        os.makedirs(os.path.dirname(dll), exist_ok=True)
        sub = 'CONSOLE' if lk.get('SubSystem', '').lower() == 'console' else 'WINDOWS'
        l = [x for x in l if x != '/DLL' and not x.startswith(('/IMPLIB:', '/OUT:', '/SUBSYSTEM:'))] + \
            ['/OUT:' + dll, '/SUBSYSTEM:%s,%s' % (sub, B.SUBSYS[a.arch])]
        deff = None
    if deff and os.path.isfile(deff):
        l += ['/DEF:' + deff]
    l += vlflags
    rsp = os.path.join(work, 'link.rsp')
    with open(rsp, 'w', encoding='utf-8') as fh:
        extra_objs = []
        if not helper:   # every plugin: its runtime takes TLS, not FLS (128 FLS indexes on RT 8.1 / 15035)
            extra_objs.append(shim_build.fls_obj(a.arch, root))
        if v == 'instr':   # the plugin's profile file and its early write
            extra_objs.append(shim_build.profile_obj(a.arch, root))
        if r.get('win10_shim'):
            extra_objs.append(shim_build.shim_obj(a.arch, root))
        for x in l + [u[1] for u in units] + extra_objs + res + libs + DEFAULT_LIBS:
            fh.write('"%s"\n' % x)
    pr = subprocess.run([os.path.join(B.RT, 'bin', 'lld-link.exe'), '@' + rsp], capture_output=True, text=True,
                        errors='replace')
    log.write('== link\n%s%s\n' % (pr.stdout, pr.stderr))
    log.close()
    if pr.returncode:
        print('FAIL-LINK %s (%s)' % (a.name, os.path.join(work, 'build.log')))
        return 1
    for x in r.get('copy', []):     # data files the plugin needs next to its DLL
        s = norm(os.path.join(repo, x[0].replace('{arch}', a.arch)))   # {arch}: per-architecture helper builds
        t = os.path.join(dest, x[1])
        os.makedirs(os.path.dirname(t), exist_ok=True)
        (shutil.copytree(s, t, dirs_exist_ok=True) if os.path.isdir(s) else shutil.copyfile(s, t))
    print('OK %s %d bytes, %d sources, %.0f s%s' % (a.name, os.path.getsize(dll), len(units), time.time() - t0,
                                                    ', profile' if prof else (', no profile' if v == 'pgo' else '')))
    return 0


if __name__ == '__main__':
    sys.exit(main())
