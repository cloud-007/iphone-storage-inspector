#!/bin/bash
#
# Commit this project and publish it as a PUBLIC GitHub repo.
# Run on your Mac:   bash publish.sh
#
# Needs: git. Optional but recommended: GitHub CLI (`brew install gh` then `gh auth login`)
# which creates the repo and pushes for you. Without gh, it commits locally and prints
# the two commands to finish on github.com.

set -e
cd "$(dirname "$0")"

REPO_NAME="iphone-storage-inspector"
DESC="Local-only macOS tool to inspect and reclaim iPhone storage over USB — reveals what iOS 'System Data' really is, with exact per-app sizes. No accounts, no uploads."

echo "==> Initializing git repo…"
rm -rf .git                      # reset any half-initialized repo
git init -q
git branch -M main
git config user.name  "Mazhar"
git config user.email "mazharul.liilab@gmail.com"

echo "==> Staging and committing…"
git add -A
git commit -q -m "feat: initial release of iPhone Storage Inspector

Local-only macOS tool to inspect, explain, and act on iPhone storage over USB.

- Real storage read (libimobiledevice + AFC), iOS 27 compatible
- Distinguishes true free space from iOS's purgeable System Data cache
- Exact per-app sizes via pymobiledevice3 (app + data + cache)
- Device + NAND hardware info, media-partition file explorer
- Crash/diagnostic log preview & clearing, app uninstall (confirmed)
- Before/after snapshots to measure each cleanup step
- 3uTools-style UI; virtualenv installer; unit tests
- Hardened local server (loopback-only, DNS-rebind + CSRF protection)"

echo "==> Commit created:"
git --no-pager log -1 --format='    %h  %s  (%an <%ae>)'

if command -v gh >/dev/null 2>&1 && gh auth status >/dev/null 2>&1; then
  USER=$(gh api user -q .login)
  if gh repo view "$USER/$REPO_NAME" >/dev/null 2>&1; then
    echo "==> Repo already exists — pushing to it…"
    git remote add origin "https://github.com/$USER/$REPO_NAME.git" 2>/dev/null \
      || git remote set-url origin "https://github.com/$USER/$REPO_NAME.git"
    git push -u origin main
  else
    echo "==> Creating PUBLIC GitHub repo and pushing via gh…"
    gh repo create "$REPO_NAME" --public --source=. --remote=origin --push --description "$DESC"
  fi
  echo
  echo "✅ Done. Live at: https://github.com/$USER/$REPO_NAME"
else
  echo
  echo "ℹ️  GitHub CLI not installed/authenticated. Two ways to finish:"
  echo
  echo "  A) Install gh and re-run this script:"
  echo "       brew install gh && gh auth login"
  echo
  echo "  B) Create the repo manually:"
  echo "       1. Go to https://github.com/new"
  echo "          - Name: $REPO_NAME"
  echo "          - Public, do NOT add README/license (we already have them)"
  echo "       2. Then run:"
  echo "          git remote add origin https://github.com/<your-username>/$REPO_NAME.git"
  echo "          git push -u origin main"
fi
