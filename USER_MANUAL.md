# User manual

A step-by-step guide to running **iPhone Storage Inspector** and using each feature.

---

## 1. Requirements

- A **Mac** (macOS 10.15+).
- **Homebrew** — if you don't have it: <https://brew.sh>
- **Python 3.9+** (preinstalled on macOS, or `brew install python`).
- Your **iPhone** and a **USB cable** (a real data cable, plugged in directly).

The installer pulls in everything else automatically:
- `libimobiledevice` (small C tools, via Homebrew) for the storage read, file explorer, and logs.
- `pymobiledevice3` (pure-Python, installed into a local **virtualenv** — nothing touches your system Python) for exact per-app sizes.

---

## 2. Install (one time)

1. In Finder, open the project folder and **double-click `Install.command`**.
   - If macOS blocks it: right-click → **Open** → **Open** (only needed once).
   - If it won't run at all: open Terminal and run
     `chmod +x Install.command && ./Install.command`
2. Wait for it to finish. It installs the device tools, builds the `.venv`, and
   creates **`iPhone Storage Inspector.app`** next to it. The pymobiledevice3
   step compiles from source and can take a few minutes; if macOS prompts for
   **Xcode Command Line Tools**, accept.

---

## 3. Run

**Option A — the app:** double-click **`iPhone Storage Inspector.app`**.
A Terminal window opens and your browser shows the dashboard.

**Option B — Terminal:**
```bash
~/PersonalProjects/iPhone-Storage-Manager/iPhoneStorageInspector/.venv/bin/python -m iphone_storage_inspector
# or, if you activated the venv:
iphone-storage-inspector            # serve the dashboard
iphone-storage-inspector --scan     # one-shot JSON report, no browser
iphone-storage-inspector --port 9000 --no-browser
```

Then:
1. Plug in your iPhone, **unlock** it.
2. If it asks **"Trust This Computer?"**, tap **Trust** and enter your passcode. *(Required — without trust, macOS can't read the device.)*
3. Click **Scan my connected iPhone**.

**To quit:** press **Ctrl+C** in the Terminal window.

---

## 4. The four tabs

### Overview
- **Device hero + Device information** — model, iOS, serial, IMEI, MAC addresses, battery, and the NAND storage hardware (vendor, flash type, model).
- **Storage map** — real used vs. **actually free** space (not iOS's inflated "available"), and the **System Data** purgeable cache pile broken out.
- **Since your last scan** — after any cleanup step, re-scan to see exactly how many GB it freed. This is the core measurement loop.
- **Cleanup plan** — built from *your* installed apps, in priority order.

### Apps
- Lists every app with its **exact size** (app + data + cache) from the device's own accounting; sorted biggest-first.
- **🔍** browses inside an app's container (where iOS allows it).
- **Uninstall** removes an app (with confirmation) — the biggest real lever on System Data. Reinstall from the App Store later; your cloud data returns.
- **⟳** refreshes the list.

### Logs
- **👁 Preview** lists crash/diagnostic logs without touching them.
- **🗑 Clear** copies them off and removes them from the device (genuine System Data you can clear over USB). Nothing is kept or uploaded.

### Explore
- A Finder-like browser of the **media partition** (your Photos live under `PhotoData`/`DCIM`). Click folders to navigate, breadcrumbs to go back, **Σ** for a folder's real recursive size.

---

## 5. Recommended cleanup flow

1. **Clear logs** (Logs tab) → re-scan.
2. **Uninstall** the heaviest media apps you don't need (Apps tab) → re-scan.
3. **Turn off Apple Intelligence** if unused (Settings › Apple Intelligence & Siri) → re-scan.
4. If System Data is still huge, do an **encrypted backup → erase → restore** from Finder — it rebuilds the filesystem and collapses the cache. The app measures the before/after.

---

## 6. Troubleshooting

| Symptom | Fix |
|---|---|
| "No iPhone detected" | Unlock the phone, tap **Trust**, use a data cable directly (not a hub), then Scan again. |
| Scan hangs / times out | You may be on an older `libimobiledevice`. Run `brew reinstall --HEAD libimobiledevice`. |
| Apps tab shows no sizes | `pymobiledevice3` isn't installed — re-run `Install.command`. |
| App won't open (Gatekeeper) | Right-click the `.app` → **Open** → **Open**. |

---

## 7. Uninstall everything

```bash
brew uninstall ideviceinstaller libimobiledevice usbmuxd && brew autoremove
rm -rf ~/.iphone-storage-inspector
rm -rf ~/PersonalProjects/iPhone-Storage-Manager/iPhoneStorageInspector/.venv
rm -rf "$HOME/PersonalProjects/iPhone-Storage-Manager/iPhoneStorageInspector/iPhone Storage Inspector.app"
```
