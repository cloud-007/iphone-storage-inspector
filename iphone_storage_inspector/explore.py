"""AFC media-partition explorer (navigable directory tree)."""
from __future__ import annotations

import time

from .device import _afc, _afc_names, afc_stat, tool


def explore(udid, sub=""):
    """
    Browse the media partition Apple EXPOSES over USB (AFC), navigable like a real
    directory tree, with real byte sizes the way iOS stores them. Folders are
    clickable; files show their size. (Recursive folder totals: see dir_size.)
    """
    if not tool("afcclient"):
        return {"error": "need_afcclient",
                "note": "The explorer needs the afcclient tool (ships with recent "
                        "libimobiledevice — `brew install --HEAD libimobiledevice`)."}
    path = "/" + sub.strip("/")
    data, err = _afc(udid, "ls", path, timeout=30)
    if data is None:
        st = afc_stat(udid, path)              # maybe it's a file, not a dir
        if st and not st["is_dir"]:
            return {"path": path, "is_file": True, "bytes": st["size"]}
        return {"error": "afc_failed", "reason": err, "path": path}
    names = _afc_names(data)
    entries = []
    for name in names[:500]:
        st = afc_stat(udid, path.rstrip("/") + "/" + name) or {}
        entries.append({"name": name,
                        "bytes": st.get("size", 0),
                        "kind": "dir" if st.get("is_dir") else "file"})
    entries.sort(key=lambda e: (e["kind"] != "dir", -e["bytes"]))
    return {"path": path, "entries": entries, "truncated": len(names) > 500}

def dir_size(udid, sub=""):
    """
    On-demand recursive byte total for one folder (walks AFC). Time-boxed so a
    giant folder can't hang the UI; reports whether it finished.
    """
    if not tool("afcclient"):
        return {"error": "need_afcclient"}
    root = "/" + sub.strip("/")
    total = files = 0
    stack = [root]
    deadline = time.time() + 25
    while stack and time.time() < deadline:
        p = stack.pop()
        data, _ = _afc(udid, "ls", p, timeout=15)
        if data is None:
            continue
        for name in _afc_names(data):
            child = p.rstrip("/") + "/" + name
            st = afc_stat(udid, child)
            if not st:
                continue
            if st["is_dir"]:
                stack.append(child)
            else:
                total += st["size"]
                files += 1
    return {"path": root, "bytes": total, "files": files, "complete": not stack}
