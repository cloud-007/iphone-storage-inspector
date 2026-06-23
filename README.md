# iPhone Storage Inspector

A transparent, **local-only** tool that reads real storage data from a connected
iPhone over USB, explains where the space actually went — including the hidden
**purgeable "System Data" cache** — and measures the effect of every cleanup step.
Nothing is uploaded. Every line is yours to read.

> It diagnoses, measures, and acts on every lever that works over USB (uninstall,
> log clearing, sandbox browsing, exact per-app sizing). The one thing no USB tool
> can do without a jailbreak is reach inside the OS's encrypted cache *contents* —
> so for that, the tool **measures** what each fix frees instead of pretending.

---

## About this project

**What.** A self-built alternative to commercial iPhone "cleaners" (3uTools, Dr.Fone,
CleanMyPhone) that is fully transparent and runs locally — no accounts, no uploads,
no upsell.

**Why.** It started from one concrete problem: an iPhone 16 (128 GB) reporting ~60 GB
of opaque **"System Data"**. Apple hides what's inside that bucket, and the commercial
tools either guess or overstate what they can do. The goal was to find out — honestly —
where the space actually went, using only the open protocols Apple exposes over USB.

**How far it got.** It correctly identifies the storage breakdown (and cross-checks
clean against 3uTools' own numbers — apps, system, free all match), reveals that the
"System Data" is a **purgeable cache pile** (the gap between iOS's inflated "available"
and the true filesystem free), reads **exact per-app sizes** via `pymobiledevice3`,
shows full **device + NAND hardware info**, browses the media partition and app
containers, previews/clears crash logs, uninstalls apps, and **measures the GB freed by
each cleanup step** via before/after snapshots. The one hard limit — shared by every
non-jailbreak tool — is reading the *contents* of the OS's encrypted caches; the tool is
honest about that wall and measures around it.

---

## What it shows

- **Real free space**, not iOS's inflated "available" number. iOS counts purgeable
  caches as available; this reads the true filesystem free bytes and shows the gap
  as what it is — your **System Data** pile.
- **Exact per-app sizes** (app + data + cache) via `pymobiledevice3`, the same totals
  Settings shows — sorted biggest-first.
- **Browse inside any app** sandbox (house_arrest) before you uninstall.
- **A navigable file explorer** for the media partition, with recursive folder sizes.
- **Crash/diagnostic log** preview and one-click clearing (real System Data).
- **Before/after snapshots** so every cleanup step's gain is measured, not guessed.

---

## Install

```bash
# 1. Clone, then run the installer (double-click Install.command in Finder, or):
./Install.command
```

The installer:
1. installs the small C device tools (`libimobiledevice`) via Homebrew,
2. creates a **virtualenv** (`.venv`) and installs this package + `pymobiledevice3`
   into it — so nothing bloats your system Python,
3. builds `iPhone Storage Inspector.app`.

Then plug in your iPhone, unlock, tap **Trust**, open the app, and **Scan**.

### Manual / developer install

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[deep,dev]"     # deep = pymobiledevice3, dev = pytest
iphone-storage-inspector         # serves the dashboard
iphone-storage-inspector --scan  # one-shot JSON report
python -m iphone_storage_inspector --no-browser --port 9000
```

---

## Architecture

```
iphone_storage_inspector/
├── config.py      constants & paths
├── device.py      libimobiledevice client (exec, lockdown domains, AFC)
├── pmd3.py        pymobiledevice3 backend (exact per-app sizes)
├── storage.py     storage report + real-free/purgeable math
├── apps.py        list / uninstall / browse / measure apps
├── logs.py        crash-log preview & clear
├── explore.py     AFC media-partition explorer
├── snapshots.py   before/after snapshots
├── server.py      local HTTP server + JSON API (127.0.0.1 only)
├── cli.py         argparse entry point
└── web/           dashboard (index.html, styles.css, app.js)
tests/             pytest unit tests (parsers, storage math, app listing)
```

Design notes:
- **Two backends.** `pymobiledevice3` (pure-python, in the venv) is preferred for
  app data because its `installation_proxy` can ask the device to compute exact
  per-app disk usage. `libimobiledevice` handles the storage/explore/log reads.
- **Defensive parsing.** Tool output formats vary across versions and iOS releases,
  so parsers accept JSON, `key: value`, and `key=value`, and degrade gracefully.
- **No surprises.** Destructive actions (uninstall, log clear) require an explicit
  `confirm=1`; the server binds to `127.0.0.1` and serves only the packaged `web/`.

---

## Tests

```bash
pip install -e ".[dev]"
pytest
```

The pure-logic layers (parsers, the real-free/purgeable math, app-list parsing) are
covered without needing a device attached.

---

## How "System Data" is computed

iOS reports a data partition as, say, *29 GB used / 81 GB available*. But the real
filesystem free (read via AFC) might be only *4 GB*. The difference is **purgeable
cache** — caches and logs iOS labels "available" because it *could* delete them, but
which are occupying your disk right now. That gap is what Settings calls **System
Data**, and it's what the cleanup plan targets.

## Limits (honest)

- App **cache contents** for apps that don't opt into file sharing can't be browsed
  byte-by-byte over USB — that's iOS's encrypted sandbox, enforced in hardware. Exact
  *sizes* still come through `pymobiledevice3`; only the file-level browse is limited.
- This tool never deletes System Data directly (no USB tool can). It clears logs,
  uninstalls apps, and **measures** what an erase-and-restore frees.

## License

MIT — see [LICENSE](LICENSE).
