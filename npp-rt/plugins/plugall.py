# Builds every fetched plugin with plugbuild.py and writes a results table.
#   python npp-rt\plugins\plugall.py [--only name,name] [--arch arm] [--variant plain] [--par 2]
# Reads F:\npp-rt\plugins\fetch-log.json (repo -> plugin folder-names); results -> <out>\plugins-<arch>-<variant>\results.json
import argparse, json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument('--src', default=r'F:\npp-rt\plugins')
ap.add_argument('--out', default=r'F:\npp-rt\out')
ap.add_argument('--arch', default='arm')
ap.add_argument('--variant', default='plain', choices=('plain', 'thinlto', 'instr', 'pgo'))
ap.add_argument('--profiles', default=r'F:\npp-rt\pgo\plugins', help='pgo: the folder of <folder-name>.profdata')
ap.add_argument('--only', default='')
ap.add_argument('--par', type=int, default=2)
ap.add_argument('--jobs', type=int, default=4)
ap.add_argument('--extra', default=r'F:\npp-rt\plugins-sf',
                help='a folder of plugin sources named by their folder-name (the SourceForge / off-GitHub ones)')
a = ap.parse_args()
fl = json.load(open(os.path.join(a.src, 'fetch-log.json')))
sys.path.insert(0, HERE)
import recipes_load
recipes = recipes_load.load()
work = []
pairs = [(name, os.path.join(a.src, f['repo'].replace('/', '__'))) for f in fl for name in f['plugins']]
if a.extra and os.path.isdir(a.extra):
    pairs += [(d, os.path.join(a.extra, d)) for d in sorted(os.listdir(a.extra))
              if os.path.isdir(os.path.join(a.extra, d)) and d not in ('_dl', '_tools')]
for name, repo in pairs:
    r = recipes.get(name, {})
    if r.get('skip'):
        continue
    if a.only and name not in a.only.split(','):
        continue
    if r.get('src'):   # recipe "src": another source folder than the fetched one (PythonScript 3 instead of 2.1)
        repo = os.path.join(a.src, r['src'])
    work.append((name, repo, r))
resf = os.path.join(a.out, 'plugins-%s-%s' % (a.arch, a.variant), 'results.json')
os.makedirs(os.path.dirname(resf), exist_ok=True)
results = json.load(open(resf)) if os.path.exists(resf) else {}


def one(w):
    name, repo, r = w
    sub = repo   # a recipe's "subdir" is applied by the builder (cmakebuild.py)
    # the builder: a recipe with CMake settings ("builder": "cmake", "cmake_args", "subdir") builds with CMake,
    # "rust" with cargo, everything else first as a Visual Studio project
    cmake = r.get('builder') == 'cmake' or 'cmake_args' in r or 'subdir' in r
    builder = 'rustbuild.py' if r.get('rust') else ('cmakebuild.py' if cmake else 'plugbuild.py')
    cmd = [sys.executable, '-I', os.path.join(HERE, builder), sub, name,
           '--arch', a.arch, '--variant', a.variant, '--out', a.out] + ([] if r.get('rust') else ['--jobs', str(a.jobs)]) + \
        (['--profiles', a.profiles] if a.variant == 'pgo' and not r.get('rust') else [])
    t = time.time()
    p = subprocess.run(cmd, capture_output=True, text=True, errors='replace')
    line = (p.stdout.strip().splitlines() or ['?'])[-1]
    if line.startswith('NOPROJ') and os.path.exists(os.path.join(sub, 'CMakeLists.txt')):
        # no Visual Studio project: the plugin's CMake build (cmakebuild.py)
        cmd = [sys.executable, '-I', os.path.join(HERE, 'cmakebuild.py'), sub, name, '--arch', a.arch, '--variant',
               a.variant, '--out', a.out, '--jobs', str(a.jobs)] + (['--profiles', a.profiles] if a.variant == 'pgo' else [])
        p = subprocess.run(cmd, capture_output=True, text=True, errors='replace')
        line = (p.stdout.strip().splitlines() or ['?'])[-1]
    if line.startswith('NOPROJ'):
        # neither a Visual Studio project nor CMake (build.bat, build.ps1, an old .vcproj): every source
        p = subprocess.run(cmd_auto(name, sub), capture_output=True, text=True, errors='replace')
        line = (p.stdout.strip().splitlines() or ['?'])[-1]
    # helper programs the plugin runs (recipe "helpers"), into its folder
    for h in (r.get('helpers', []) if p.returncode == 0 else []):
        hp = subprocess.run([sys.executable, '-I', os.path.join(HERE, 'plugbuild.py'), sub, name, '--arch', a.arch,
                             '--variant', a.variant, '--out', a.out, '--jobs', str(a.jobs), '--helper', h['exe']],
                            capture_output=True, text=True, errors='replace')
        hl = (hp.stdout.strip().splitlines() or ['?'])[-1]
        if hp.returncode:
            return name, hp.returncode, 'FAIL-HELPER %s: %s' % (h['exe'], hl), time.time() - t
        line += ' + ' + h['exe']
    return name, p.returncode, line, time.time() - t


def cmd_auto(name, sub):
    return [sys.executable, '-I', os.path.join(HERE, 'plugbuild.py'), sub, name, '--arch', a.arch, '--variant',
            a.variant, '--out', a.out, '--jobs', str(a.jobs), '--auto'] + (['--profiles', a.profiles] if a.variant == 'pgo' else [])


with ThreadPoolExecutor(a.par) as ex:
    for name, rc, line, dt in ex.map(one, work):
        results[name] = {'rc': rc, 'line': line, 'time': round(dt)}
        print('%-28s %s' % (name, line), flush=True)
        json.dump(results, open(resf, 'w'), indent=1, sort_keys=True)
ok = sum(1 for n, _, _ in work if results.get(n, {}).get('rc') == 0)
print('done: %d of %d built' % (ok, len(work)))
