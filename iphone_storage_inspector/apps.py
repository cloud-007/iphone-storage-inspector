"""App manager.

List installed apps, uninstall them, browse inside their sandbox over house_arrest,
and measure real per-app footprint (including Library/Caches where iOS vends the
full container).
"""
from __future__ import annotations

import csv
import json
import time

from .device import _afc_names, _intify, parse_text_kv, run_cmd, tool


def list_apps(udid, with_sizes=True):
    """
    List installed user apps. Prefers pymobiledevice3; with ``with_sizes`` it asks
    the device to compute exact per-app usage (slow). Falls back to ideviceinstaller
    (names only) when pymobiledevice3 isn't installed.
    """
    from . import pmd3
    if pmd3.available():
        full = pmd3.list_apps_full(udid, calculate_sizes=with_sizes)
        if full:
            return {"apps": full, "sized": with_sizes, "backend": "pymobiledevice3"}

    exe = tool("ideviceinstaller")
    if not exe:
        return {"error": "need_ideviceinstaller"}
    data, err = run_cmd([exe, "-u", udid, "list"], timeout=60)
    if not data:
        return {"error": "list_failed", "reason": err}
    apps = []
    for line in data.decode("utf-8", "replace").splitlines():
        if not line.strip() or line.startswith("CFBundleIdentifier"):
            continue
        try:
            parts = next(csv.reader([line]))
        except Exception:
            continue
        parts = [p.strip().strip('"').strip() for p in parts]
        if not parts or "." not in parts[0]:
            continue
        apps.append({
            "id": parts[0],
            "version": parts[1] if len(parts) > 1 else "",
            "name": parts[2] if len(parts) > 2 and parts[2] else parts[0],
            "bytes": 0,
        })
    apps.sort(key=lambda a: a["name"].lower())
    return {"apps": apps, "sized": False, "backend": "ideviceinstaller"}

def uninstall_app(udid, bundle):
    exe = tool("ideviceinstaller")
    if not exe:
        return {"ok": False, "err": "ideviceinstaller not installed"}
    if not bundle:
        return {"ok": False, "err": "no bundle id"}
    data, err = run_cmd([exe, "-u", udid, "uninstall", bundle], timeout=90)
    return {"ok": err is None, "err": err}

def _afc_app(udid, bundle, container, *args, timeout=25):
    exe = tool("afcclient")
    if not exe:
        return None, "no afcclient"
    mode = "--container" if container else "--documents"
    return run_cmd([exe, "-u", udid, mode, bundle, *args], timeout=timeout)

def app_stat(udid, bundle, container, path):
    data, _ = _afc_app(udid, bundle, container, "info", path, timeout=15)
    if not data:
        return None
    txt = data.decode("utf-8", "replace")
    size, ifmt = 0, ""
    try:
        o = json.loads(txt)
        size = int(o.get("st_size", 0) or 0)
        ifmt = str(o.get("st_ifmt", ""))
    except Exception:
        kv = parse_text_kv(txt)
        size = _intify(kv.get("st_size", 0))
        ifmt = kv.get("st_ifmt", "")
    return {"size": size, "is_dir": "IFDIR" in (ifmt or txt).upper()}

def app_browse(udid, bundle, sub=""):
    """
    Browse INSIDE an app's sandbox over USB via house_arrest. Tries the full
    container first (Library/Caches, etc. — works for apps that allow it), then
    falls back to the Documents directory. Lets you see what's there before you
    uninstall.
    """
    if not tool("afcclient"):
        return {"error": "need_afcclient"}
    path = "/" + sub.strip("/")
    for container in (True, False):
        data, err = _afc_app(udid, bundle, container, "ls", path, timeout=30)
        if data is not None:
            names = _afc_names(data)
            entries = []
            for name in names[:500]:
                st = app_stat(udid, bundle, container, path.rstrip("/") + "/" + name) or {}
                entries.append({"name": name, "bytes": st.get("size", 0),
                                "kind": "dir" if st.get("is_dir") else "file"})
            entries.sort(key=lambda e: (e["kind"] != "dir", -e["bytes"]))
            return {"path": path, "entries": entries, "bundle": bundle,
                    "mode": "full container" if container else "documents only",
                    "truncated": len(names) > 500}
    return {"error": "app_no_access",
            "note": "This app's sandbox isn't reachable over USB — it doesn't opt "
                    "into file sharing, so iOS won't vend its container to any tool. "
                    "Uninstall still works; the uninstall→re-scan delta gives its real size."}

def app_dir_size(udid, bundle, sub=""):
    """
    Recursively sum an app's sandbox over house_arrest — the real footprint
    INCLUDING Library/Caches when iOS vends the full container. Reports which
    access mode it got so the UI can be honest about completeness.
    """
    if not tool("afcclient"):
        return {"error": "need_afcclient"}
    root = "/" + sub.strip("/")
    # Pick the most complete accessible mode: full container > documents.
    probe_c, _ = _afc_app(udid, bundle, True, "ls", root, timeout=15)
    if probe_c is not None:
        container, mode = True, "full container (incl. cache)"
    else:
        probe_d, _ = _afc_app(udid, bundle, False, "ls", root, timeout=15)
        if probe_d is None:
            return {"bytes": 0, "files": 0, "complete": True,
                    "mode": "no access", "path": root}
        container, mode = False, "documents only (partial)"
    total = files = 0
    stack = [root]
    deadline = time.time() + 40
    while stack and time.time() < deadline:
        p = stack.pop()
        data, _ = _afc_app(udid, bundle, container, "ls", p, timeout=15)
        if data is None:
            continue
        for name in _afc_names(data):
            child = p.rstrip("/") + "/" + name
            st = app_stat(udid, bundle, container, child)
            if not st:
                continue
            if st["is_dir"]:
                stack.append(child)
            else:
                total += st["size"]
                files += 1
    return {"path": root, "bytes": total, "files": files,
            "complete": not stack, "mode": mode}
