# Notepad++ RT: builds a Rust Notepad++ plugin for ARM32 (thumbv7a-pc-windows-msvc) or x64 with the rt2.4 rustc
# (F:\cr\rustc-rt24, static-CRT std; panic=abort on thumbv7a) and a matching cargo (no cargo ships with it; MDM RT
# found one in F:\rt22). The plugin's own Cargo.lock is used; the library is built as a cdylib, linked by rt2.4
# lld-link against the ARM32 SDK libraries, PE subsystem 6.02.
#   python -I npp-rt\plugins\rustbuild.py <plugin source> <folder-name> [--arch arm|x64] [--out DIR]
import argparse, glob, json, os, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'build'))
sys.path.insert(0, HERE)   # shim_build (python -I leaves the script folder off sys.path)
import build as B

RUSTC = os.environ.get('RT_RUSTC', r'F:\cr\rustc-rt24\bin\rustc.exe')
CARGO = os.environ.get('RT_CARGO', r'F:\rt22\rustc\build-rt24\x86_64-pc-windows-msvc\stage1-tools-bin\cargo.exe')
TARGET = {'arm': 'thumbv7a-pc-windows-msvc', 'x64': 'x86_64-pc-windows-msvc'}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src')
    ap.add_argument('name')
    ap.add_argument('--arch', default='arm', choices=('arm', 'x64'))
    ap.add_argument('--variant', default='plain')
    ap.add_argument('--out', default=r'F:\npp-rt\out')
    a = ap.parse_args()
    B.below_normal()
    root = os.path.join(a.out, 'plugins-%s-%s' % (a.arch, a.variant))
    work = os.path.join(root, '_rust', a.name)
    os.makedirs(work, exist_ok=True)
    tgt = TARGET[a.arch]
    libs = [os.path.join(B.VC, 'lib', a.arch), os.path.join(B.SDK, 'Lib', B.SDKLIB[a.arch], 'ucrt', a.arch),
            os.path.join(B.SDK, 'Lib', B.SDKLIB[a.arch], 'um', a.arch)]
    fwd = lambda p: p.replace('\\', '/')
    host_link = fwd(os.path.join(B.VC, 'bin', 'Hostx64', 'x64', 'link.exe'))
    cfg = os.path.join(work, 'cargo-config.toml')
    # no fls2tls shim here: Rust std defines its own FLS import slots (raw-dylib) -> duplicate symbols; one Rust
    # plugin's few FLS indexes are fine once the C/C++ plugins use TLS
    flags = ['-C', 'link-arg=/SUBSYSTEM:WINDOWS,' + B.SUBSYS[a.arch], '-C', 'target-feature=+crt-static'] + \
        sum([['-C', 'link-arg=/LIBPATH:' + fwd(x)] for x in libs], [])
    open(cfg, 'w').write(
        '# Notepad++ RT rustbuild.py\n[target.%s]\nlinker = "%s"\nrustflags = %s\n'
        '[target.x86_64-pc-windows-msvc]\nlinker = "%s"\n'
        '[profile.release]\nopt-level = 2\ncodegen-units = 4\nlto = "thin"\npanic = "abort"\n'
        % (tgt, fwd(os.path.join(B.RT, 'bin', 'lld-link.exe')), json.dumps(flags), host_link))
    env = dict(os.environ)
    env.update({
        'CARGO_HOME': r'F:\npp-rt\cargo-home', 'RUSTC': RUSTC, 'CARGO_TARGET_DIR': os.path.join(work, 'target'),
        'CARGO_BUILD_JOBS': '8', 'CARGO_INCREMENTAL': '0',
        # host build scripts link with MSVC's x64 link.exe and the x64 libraries
        'LIB': ';'.join([os.path.join(B.VC, 'lib', 'x64'), os.path.join(B.SDK, 'Lib', '10.0.26100.0', 'um', 'x64'),
                         os.path.join(B.SDK, 'Lib', '10.0.26100.0', 'ucrt', 'x64')]),
        'INCLUDE': ';'.join([os.path.join(B.VC, 'include')] + [os.path.join(B.SDK, 'Include', B.SDKINC, d)
                                                               for d in ('ucrt', 'um', 'shared')]),
    })
    sys.path.insert(0, HERE)
    import recipes_load
    r0 = recipes_load.load().get(a.name, {})
    if r0.get('cargo_patch'):
        # recipes.json "cargo_patch": {"crate": "path"} - patched copies of crates (e.g. winapi 0.2 with ARM)
        with open(cfg, 'a') as f:
            f.write('[patch.crates-io]\n')
            for crate, path in r0['cargo_patch'].items():
                f.write('%s = { path = "%s" }\n' % (crate, fwd(path)))
    log = open(os.path.join(work, 'build.log'), 'w', encoding='utf-8', errors='replace')
    # recipes.json "cargo_update": [["winapi@0.2.6", "0.2.8"], ...] - newer patch releases of old crates that no
    # longer compile with today's rustc
    r = r0
    for spec, ver in r.get('cargo_update', []):
        u = subprocess.run([CARGO, '--config', cfg, 'update', '-p', spec, '--precise', ver], cwd=a.src, env=env, capture_output=True,
                           text=True, errors='replace')
        log.write('cargo update -p %s --precise %s: rc %d\n%s%s\n' % (spec, ver, u.returncode, u.stdout, u.stderr))
    cmd = [CARGO, '--config', cfg, 'rustc', '--release', '--lib', '--target', tgt, '--crate-type', 'cdylib']
    # the plugin's Cargo.lock keeps its versions (an old lock file gets its format updated, so no --locked)
    t0 = time.time()
    p = subprocess.run(cmd, cwd=a.src, env=env, capture_output=True, text=True, errors='replace', timeout=3600)
    log.write(' '.join(cmd) + '\n' + p.stdout[-20000:] + p.stderr[-40000:])
    log.close()
    if p.returncode:
        print('FAIL-RUST %s (%s)' % (a.name, os.path.join(work, 'build.log')))
        return 1
    dlls = glob.glob(os.path.join(work, 'target', tgt, 'release', '*.dll'))
    if len(dlls) != 1:
        print('FAIL-NODLL %s (%s)' % (a.name, dlls))
        return 1
    dest = os.path.join(root, a.name)
    os.makedirs(dest, exist_ok=True)
    shutil.copyfile(dlls[0], os.path.join(dest, a.name + '.dll'))
    print('OK %s %d bytes (rust, %.0f s)' % (a.name, os.path.getsize(os.path.join(dest, a.name + '.dll')), time.time() - t0))
    return 0


if __name__ == '__main__':
    sys.exit(main())
