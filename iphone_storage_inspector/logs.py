"""Crash & diagnostic log preview and removal."""
from __future__ import annotations

import os
import shutil
import tempfile

from .device import run_cmd, tool


def logs_list(udid):
    """
    Preview crash/diagnostic logs WITHOUT deleting. idevicecrashreport --keep
    copies them off but leaves the originals on the device. We list names+sizes
    then discard our copy.
    """
    exe = tool("idevicecrashreport")
    if not exe:
        return {"error": "need_tool"}
    import tempfile
    d = tempfile.mkdtemp(prefix="isi_logpreview_")
    run_cmd([exe, "-u", udid, "--keep", d], timeout=180)
    files = []
    for root, _, fs in os.walk(d):
        for f in fs:
            p = os.path.join(root, f)
            try:
                sz = os.path.getsize(p)
            except OSError:
                sz = 0
            files.append({"name": os.path.relpath(p, d), "bytes": sz})
    shutil.rmtree(d, ignore_errors=True)
    files.sort(key=lambda x: -x["bytes"])
    return {"files": files, "count": len(files),
            "bytes": sum(f["bytes"] for f in files)}

def logs_clear(udid):
    """
    Copy crash/diagnostic logs off the device (which also REMOVES them from the
    phone, freeing that slice of System Data) then discard our copy.
    Without --keep, idevicecrashreport deletes the originals from the device.
    """
    exe = tool("idevicecrashreport")
    if not exe:
        return {"ok": False, "err": "idevicecrashreport not installed"}
    import tempfile
    d = tempfile.mkdtemp(prefix="isi_logs_")
    data, err = run_cmd([exe, "-u", udid, d], timeout=180)
    count = 0
    total = 0
    for root, _, files in os.walk(d):
        for f in files:
            count += 1
            try:
                total += os.path.getsize(os.path.join(root, f))
            except OSError:
                pass
    shutil.rmtree(d, ignore_errors=True)
    return {"ok": err is None, "count": count, "bytes": total, "err": err}
