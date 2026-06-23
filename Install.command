#!/bin/bash
#
# iPhone Storage Inspector — setup & app builder
# Double-click in Finder. This:
#   1. Installs the small C device tools (libimobiledevice) via Homebrew
#   2. Creates a Python VIRTUALENV (.venv) so pymobiledevice3 + this package
#      install in isolation — nothing bloats your system Python
#   3. Builds "iPhone Storage Inspector.app" that runs from the virtualenv
#
# 100% local. Nothing is uploaded. Every line is readable.

set -e
cd "$(dirname "$0")"
HERE="$(pwd)"
VENV="$HERE/.venv"
APP="$HERE/iPhone Storage Inspector.app"

echo "============================================================"
echo "  iPhone Storage Inspector — setup"
echo "============================================================"

# ---- 1. C device tools (small) -------------------------------------------
echo
echo "[1/3] Device tools (libimobiledevice)…"
if command -v ideviceinfo >/dev/null 2>&1 && command -v afcclient >/dev/null 2>&1; then
  echo "      ✓ already present"
elif command -v brew >/dev/null 2>&1; then
  brew uninstall --ignore-dependencies libimobiledevice >/dev/null 2>&1 || true
  brew install --HEAD libimobiledevice || brew install libimobiledevice || \
    echo "      ⚠ libimobiledevice install failed — try: brew install --HEAD libimobiledevice"
  brew install ideviceinstaller 2>/dev/null || true
else
  echo "      ⚠ Homebrew not found. Install it once, then re-run me:"
  echo '        /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"'
fi

# ---- 2. Python virtualenv + pymobiledevice3 ------------------------------
echo
echo "[2/3] Python virtualenv (.venv) — keeps pip packages OFF your Mac's Python…"
python3 -m venv "$VENV"
"$VENV/bin/pip" install --quiet --upgrade pip
echo "      Installing the app + pymobiledevice3 (this can take a few minutes)…"
"$VENV/bin/pip" install --quiet -e ".[deep]" || {
  echo "      ⚠ pymobiledevice3 install failed; installing app without it (app sizes will use the fallback measurer)."
  "$VENV/bin/pip" install --quiet -e .
}

# Let the app locate the venv's pymobiledevice3 regardless of where it's launched.
mkdir -p "$HOME/.iphone-storage-inspector"
ln -sfn "$VENV" "$HOME/.iphone-storage-inspector/venv"
echo "      ✓ virtualenv ready"

# ---- 3. Build the .app bundle --------------------------------------------
echo
echo "[3/3] Building the app bundle…"
rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS"

cat > "$APP/Contents/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>CFBundleName</key><string>iPhone Storage Inspector</string>
  <key>CFBundleDisplayName</key><string>iPhone Storage Inspector</string>
  <key>CFBundleIdentifier</key><string>local.iphonestorageinspector</string>
  <key>CFBundleVersion</key><string>0.2.0</string>
  <key>CFBundleShortVersionString</key><string>0.2.0</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleExecutable</key><string>launcher</string>
  <key>LSMinimumSystemVersion</key><string>10.15</string>
  <key>LSUIElement</key><true/>
</dict></plist>
PLIST

# Launcher runs the package from the virtualenv, in a Terminal window so you
# can see the URL and press Ctrl+C to quit.
cat > "$APP/Contents/MacOS/launcher" <<LAUNCH
#!/bin/bash
osascript >/dev/null 2>&1 <<OSA
tell application "Terminal"
  activate
  do script "clear; echo 'Starting iPhone Storage Inspector…'; '$VENV/bin/python' -m iphone_storage_inspector"
end tell
OSA
LAUNCH
chmod +x "$APP/Contents/MacOS/launcher"
xattr -dr com.apple.quarantine "$APP" 2>/dev/null || true
echo "      ✓ built: iPhone Storage Inspector.app"

echo
echo "============================================================"
echo "  Done!"
echo
echo "  1. Plug in your iPhone, unlock it, tap Trust if asked."
echo "  2. Double-click 'iPhone Storage Inspector.app'."
echo "  3. Click 'Scan my connected iPhone', then open the Apps tab"
echo "     to see EXACT per-app sizes (app + data + cache)."
echo
echo "  Quit the app with Ctrl+C in its Terminal window."
echo "  Uninstall everything: delete this folder, the ~/.iphone-storage-inspector"
echo "  folder, and (optional) 'brew uninstall libimobiledevice'."
echo "============================================================"
echo
echo "Press Return to close."
read _
