#!/usr/bin/env bash
set -e
git config user.name "reel-bot"; git config user.email "reel-bot@users.noreply.github.com"
git add state
git diff --cached --quiet && exit 0
git commit -qm "state: $1 $(date -u +%F_%H%M)"
for i in 1 2 3; do git pull --rebase -q && git push -q && exit 0; sleep 5; done
exit 1
