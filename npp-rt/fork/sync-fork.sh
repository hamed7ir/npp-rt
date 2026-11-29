#!/bin/sh
# Notepad++ RT: one commit on the fork branch with the npp-rt/ folder and the README (fork/README.md) as they are in
# the project folder now (after make-fork.sh made the branch, when the project folder changed later). Nothing to
# commit = nothing done. Run it in Git Bash inside the clone, on the branch, for example:
#   cd /d/repo/npp-rt && sh /f/npp-rt/src/npp-rt/fork/sync-fork.sh /f/npp-rt/src/npp-rt "subject" "body"
# The commit gets your own git name and e-mail. Nothing is pushed (kit/publish-release.ps1 does that).
set -e
PROJECT=${1:?the npp-rt project folder}
SUBJECT=${2:?the commit subject}
BODY=${3:-}
BRANCH=${BRANCH:-npp-rt}
[ -f "$PROJECT/fork/README.md" ] || { echo "missing $PROJECT/fork/README.md"; exit 1; }
if [ -n "$(git status --porcelain)" ]; then echo "the clone has changes; commit or stash them first"; exit 1; fi
[ "$(git rev-parse --abbrev-ref HEAD)" = "$BRANCH" ] || git checkout -q "$BRANCH"
# the folder again from the project folder (git rm: files the project folder dropped go too; they stay in history)
git rm -r -q npp-rt
mkdir npp-rt
(cd "$PROJECT" && tar --exclude='__pycache__' --exclude='*.pyc' -cf - .) | (cd npp-rt && tar -xf -)
cp npp-rt/fork/README.md README.md
# as in make-fork.sh: -f past upstream's .gitignore, autocrlf off (the files go in as they are)
git -c core.autocrlf=false add -A -f npp-rt
git -c core.autocrlf=false add README.md
if git diff --cached --quiet; then
  echo "the branch has the project folder already: nothing to commit"
  exit 0
fi
if [ -z "$BODY" ]; then
  git commit -q -m "$SUBJECT"
else
  git commit -q -m "$SUBJECT" -m "$BODY"
fi
echo "$(git log -1 --format=%h) $SUBJECT"
