#!/bin/sh
# Notepad++ RT: builds the fork branch in a clone of notepad-plus-plus: the v8.9.9.1 release commit, one commit per
# patch of the series (its message from series.txt), then one commit with the npp-rt/ project folder and the
# README (fork/README.md; upstream's readme stays beside it as README-NOTEPAD++.md, the same folder, so its relative
# links still work). The branch (BRANCH, default npp-rt) must not exist yet. Run it in Git Bash inside the clone:
#   cd /d/repo/npp-rt && sh /f/npp-rt/src/npp-rt/fork/make-fork.sh /f/npp-rt/series /f/npp-rt/src/npp-rt
# The commits get your own git name and e-mail. Nothing is pushed (kit/publish-release.ps1 does that).
set -e
SERIES=${1:?series folder (the .patch files and series.txt)}
PROJECT=${2:?the npp-rt project folder}
BASE=${BASE:-v8.9.9.1}
BRANCH=${BRANCH:-npp-rt}
TAB=$(printf '\t')

for f in "$SERIES/series.txt" "$PROJECT/RECIPE.md" "$PROJECT/fork/README.md" "$PROJECT/pgo/README.md"; do
  [ -f "$f" ] || { echo "missing $f"; exit 1; }
done
ls "$PROJECT"/pgo/profiles/*-profiles.zip >/dev/null 2>&1 || { echo "no profiles in $PROJECT/pgo/profiles"; exit 1; }
git rev-parse --verify -q "$BASE^{commit}" >/dev/null || { echo "no $BASE in this clone"; exit 1; }
if [ -n "$(git status --porcelain)" ]; then echo "the clone has changes; commit or stash them first"; exit 1; fi
if git rev-parse --verify -q "refs/heads/$BRANCH" >/dev/null; then echo "the branch $BRANCH exists already"; exit 1; fi
git checkout -q -b "$BRANCH" "$BASE"

while IFS="$TAB" read -r patch subject body; do
  [ -n "$patch" ] || continue
  git -c core.autocrlf=false apply --index --whitespace=nowarn "$SERIES/$patch"
  if [ -z "$body" ]; then
    git commit -q -m "$subject"
  else
    git commit -q -m "$subject" -m "$body"
  fi
  echo "$(git log -1 --format=%h) $subject"
done < "$SERIES/series.txt"

# the project folder (no Python caches), and the fork's README at the top; upstream's beside it
mkdir npp-rt
(cd "$PROJECT" && tar --exclude='__pycache__' --exclude='*.pyc' -cf - .) | (cd npp-rt && tar -xf -)
git mv README.md README-NOTEPAD++.md
cp npp-rt/fork/README.md README.md
# -f: upstream's .gitignore must not drop any of the folder's files (the profile zips, ...); autocrlf off: the files
# go in as they are (the .cmd files need their CRLF)
git -c core.autocrlf=false add -A -f npp-rt
git -c core.autocrlf=false add README.md README-NOTEPAD++.md
git commit -q -m "npp-rt: build scripts, plugin builds, themes, installer, shell extension, pgo, device kits" \
  -m "the npp-rt folder: build.py (upstream's source lists with llvm-rt clang-cl and lld-link, arm32 thumb-2 and x64, thinlto and pgo), the plugin builders, recipes and patches, gup.exe and the plugin list, the rt themes and icons, NppShellRT.dll, the installer, the pgo trainer and the release's profiles, the test kits. the readme says what notepad++ rt is; upstream's readme is README-NOTEPAD++.md."
echo "$(git log -1 --format=%h) npp-rt folder + README"
echo
echo "branch $BRANCH is ready. to publish it (you do this):"
echo "  git remote add fork https://github.com/hamed7ir/npp-rt.git   # once"
echo "  git push fork $BRANCH"
