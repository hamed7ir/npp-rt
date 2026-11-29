# Notepad++ RT: the plugin recipes = recipes.json + every recipes.d\*.json (later files add to / replace entries),
# so several people (or helpers) can add recipes without editing the same file.
import glob, json, os

HERE = os.path.dirname(os.path.abspath(__file__))


def load():
    r = {}
    files = [os.path.join(HERE, 'recipes.json')] + sorted(glob.glob(os.path.join(HERE, 'recipes.d', '*.json')))
    for f in files:
        if os.path.exists(f):
            for name, recipe in json.load(open(f, encoding='utf-8')).items():
                # per plugin, key by key: a later file adds keys or replaces a key, never the whole recipe
                r.setdefault(name, {}).update(recipe)
    return r


def apply_patches(name, repo, recipe):
    # Notepad++ RT source fixes of a recipe (npp-rt\plugins\patches\<file>), applied once with git apply in the
    # plugin's source root. Returns None, or the FAIL line to print.
    import subprocess
    for pf in recipe.get('patches', []):
        pp = os.path.join(HERE, 'patches', pf)
        # same whitespace rule for the "already applied" check as for the apply
        done = subprocess.run(['git', 'apply', '--reverse', '--check', '--ignore-whitespace', pp], cwd=repo,
                              capture_output=True).returncode == 0
        if not done:
            ap = subprocess.run(['git', 'apply', '--ignore-whitespace', pp], cwd=repo, capture_output=True, text=True)
            if ap.returncode:
                return 'FAIL-PATCH %s %s: %s' % (name, pf, ap.stderr.strip()[-300:])
    return None
