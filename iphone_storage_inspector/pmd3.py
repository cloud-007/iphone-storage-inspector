"""pymobiledevice3 integration (the deep, pure-python backend).

pymobiledevice3 talks to the iPhone through macOS's built-in usbmuxd, so it needs
no Homebrew C tools. Its installation_proxy can ask the device to compute exact
per-app disk usage (StaticDiskUsage + DynamicDiskUsage) — the real footprint
including data and cache, the same numbers Settings shows.

We shell out to the ``pymobiledevice3`` console script (preferring one installed
in our virtualenv) so this module has no hard import dependency on the library.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

from .config import APP_DIR

VENV_BIN = Path(APP_DIR) / "venv" / "bin" / "pymobiledevice3"


def pmd3_bin() -> str | None:
    """Locate the pymobiledevice3 executable (venv first, then PATH)."""
    if VENV_BIN.exists():
        return str(VENV_BIN)
    return shutil.which("pymobiledevice3")


def available() -> bool:
    return pmd3_bin() is not None


def _run(args, timeout=120):
    exe = pmd3_bin()
    if not exe:
        return None, "pymobiledevice3 not installed"
    try:
        p = subprocess.run([exe, *args], capture_output=True, timeout=timeout,
                           env={**os.environ, "NO_COLOR": "1"})
    except subprocess.TimeoutExpired:
        return None, "timed out"
    except Exception as e:  # noqa: BLE001
        return None, str(e)
    if p.returncode != 0:
        return None, (p.stderr.decode("utf-8", "replace").strip() or "non-zero exit")
    return p.stdout, None


def list_apps_full(udid: str | None = None, user_only: bool = True,
                   calculate_sizes: bool = True):
    """
    Full app list: [{"id","name","version","static","dynamic","bytes"}].

    With ``calculate_sizes`` the device computes EXACT per-app disk usage (slow,
    tens of seconds for a full phone); without it you get names instantly.

    `static`  = app bundle + resources (StaticDiskUsage)
    `dynamic` = app data + caches      (DynamicDiskUsage)
    `bytes`   = static + dynamic       (what Settings shows as the app's size)

    Returns None if pymobiledevice3 isn't available or the call fails.
    """
    args = ["apps", "list"]
    if calculate_sizes:
        args += ["--calculate-sizes"]
    if user_only:
        args += ["--type", "User"]
    if udid:
        args += ["--udid", udid]
    out, err = _run(args, timeout=300 if calculate_sizes else 60)
    if out is None:
        return None
    try:
        data = json.loads(out)
    except Exception:
        return None
    apps = []
    for bundle, info in (data or {}).items():
        if not isinstance(info, dict):
            continue
        static = int(info.get("StaticDiskUsage") or 0)
        dynamic = int(info.get("DynamicDiskUsage") or 0)
        apps.append({
            "id": bundle,
            "name": info.get("CFBundleDisplayName") or info.get("CFBundleName") or bundle,
            "version": info.get("CFBundleShortVersionString", ""),
            "static": static,
            "dynamic": dynamic,
            "bytes": static + dynamic,
        })
    apps.sort(key=lambda a: -a["bytes"])
    return apps or None
