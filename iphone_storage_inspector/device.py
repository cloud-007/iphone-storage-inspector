"""Low-level libimobiledevice client.

Process execution, lockdown-domain queries, and AFC filesystem access. Everything
here shells out to the open-source libimobiledevice CLI tools and parses their
output defensively (formats vary across tool versions and iOS releases).
"""
from __future__ import annotations

import json
import plistlib
import shutil
import subprocess


def have_tools():
    """Return path to ideviceinfo, or None if libimobiledevice isn't installed."""
    return shutil.which("ideviceinfo")

def run_cmd(args, timeout=15):
    """Run a command. Returns (stdout_bytes|None, err_str|None). Kills on timeout."""
    try:
        p = subprocess.run(args, capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return None, "timed out"
    except Exception as e:
        return None, str(e)
    if p.returncode != 0:
        return None, (p.stderr.decode("utf-8", "replace").strip() or "non-zero exit")
    return p.stdout, None

def parse_text_kv(s):
    """Parse plain-text 'Key: Value' or 'Key=Value' output into a dict."""
    d = {}
    for line in s.splitlines():
        sep = ":" if (":" in line and (("=" not in line) or line.index(":") < line.index("="))) else ("=" if "=" in line else None)
        if sep:
            k, v = line.split(sep, 1)
            d[k.strip()] = v.strip()
    return d

def query_domain(udid, domain=None, timeout=15):
    """
    Read a lockdown domain robustly: try XML plist first, then fall back to
    plain-text output (some iOS/libimobiledevice combos hang on -x but answer
    plain text). Returns (dict|None, err_str|None).
    """
    base = ["ideviceinfo", "-u", udid]
    q = (["-q", domain] if domain else [])
    data, err = run_cmd(base + q + ["-x"], timeout)
    if data:
        try:
            return plistlib.loads(data), None
        except Exception:
            pass
    data, err2 = run_cmd(base + q, timeout)
    if data:
        return parse_text_kv(data.decode("utf-8", "replace")), None
    return None, (err or err2)

def list_devices():
    idid = shutil.which("idevice_id")
    if not idid:
        return []
    try:
        out = subprocess.run([idid, "-l"], capture_output=True, timeout=15)
        return [u for u in out.stdout.decode().split() if u.strip()]
    except Exception:
        return []

def tool(name):
    return shutil.which(name)

def current_udid():
    devs = list_devices()
    return devs[0] if devs else None

def afc_fsinfo(udid):
    """
    Get real filesystem total/free bytes via the AFC channel (the media-partition
    filesystem, which mirrors the data partition). Works on iOS versions that have
    dropped the com.apple.disk_usage lockdown report. Returns (total, free) or None.
    """
    exe = tool("afcclient")
    if not exe:
        return None
    for cmd in (["devinfo"], ["deviceinfo"], ["info", "/"]):
        data, err = run_cmd([exe, "-u", udid] + cmd, timeout=20)
        if not data:
            continue
        txt = data.decode("utf-8", "replace").strip()
        # afcclient devinfo prints JSON: {"FSTotalBytes": N, "FSFreeBytes": N, ...}
        try:
            o = json.loads(txt)
            total, free = int(o.get("FSTotalBytes", 0)), int(o.get("FSFreeBytes", 0))
            if total:
                return total, free
        except Exception:
            pass
        # fallback: key/value form
        kv = parse_text_kv(txt)
        total = free = 0
        for k, v in kv.items():
            if "FSTotalBytes" in k:
                total = _intify(v)
            elif "FSFreeBytes" in k:
                free = _intify(v)
        if total:
            return total, free
    return None

def _afc(udid, *args, timeout=25):
    exe = tool("afcclient")
    if not exe:
        return None, "no afcclient"
    return run_cmd([exe, "-u", udid, *args], timeout=timeout)

def _intify(v):
    digits = "".join(ch for ch in str(v) if ch.isdigit())
    return int(digits) if digits else 0

def _afc_names(raw):
    """afcclient ls is newline- or space-separated depending on version."""
    txt = raw.decode("utf-8", "replace")
    names = [n.strip() for n in txt.splitlines() if n.strip()]
    if len(names) <= 1:
        names = txt.split()
    return [n for n in names if n not in (".", "..")]

def afc_stat(udid, path):
    """Return {'size','is_dir'} for one AFC path. afcclient info prints JSON."""
    data, _ = _afc(udid, "info", path, timeout=15)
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
