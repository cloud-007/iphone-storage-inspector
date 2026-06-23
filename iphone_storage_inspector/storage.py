"""Storage report.

Turns raw device numbers into an honest breakdown: iOS partition, real user data,
the purgeable cache pile reported as "System Data", and the *actual* free space
(which differs from iOS\'s inflated "available" figure).
"""
from __future__ import annotations

from datetime import datetime

from .config import CATEGORY_KEYS
from .device import afc_fsinfo, have_tools, list_devices, query_domain


def read_device():
    """
    Returns a dict describing the connected device + storage, or an 'error' dict
    with a 'reason' the dashboard can explain in plain language.
    """
    if not have_tools():
        return {"error": "no_tools"}

    devices = list_devices()
    if not devices:
        return {"error": "no_device"}

    udid = devices[0]

    info, err = query_domain(udid, None)
    if info is None:
        # Most common cause: phone not yet trusted ("Trust This Computer?")
        return {"error": "read_failed", "reason": err}

    disk, derr = query_domain(udid, "com.apple.disk_usage", timeout=8)
    disk = disk or {}

    # ALWAYS get the actual filesystem free bytes from AFC. This differs from the
    # disk_usage "TotalDataAvailable": iOS reports available = real-free + purgeable
    # caches, so AFC free is the true free, and the gap is the purgeable System Data.
    fs = afc_fsinfo(udid)

    # If disk_usage gave nothing, seed capacity/free from AFC.
    if not disk.get("TotalDataCapacity") and fs:
        total, free = fs
        disk.setdefault("TotalDiskCapacity", total)
        disk["TotalDataCapacity"] = total
        disk["TotalDataAvailable"] = free

    # Battery level for the device header (optional, best-effort).
    batt, _ = query_domain(udid, "com.apple.mobile.battery", timeout=6)
    if batt:
        try:
            info["_BatteryCurrentCapacity"] = int(batt.get("BatteryCurrentCapacity"))
        except (TypeError, ValueError):
            pass

    return build_report(info, disk, udid, disk_error=derr, afc=fs)

def build_report(info, disk, udid, disk_error=None, afc=None):
    def g(d, k, default=0):
        v = d.get(k, default)
        try:
            return int(v)
        except (TypeError, ValueError):
            return default

    device = {
        "name": info.get("DeviceName", "iPhone"),
        "model": info.get("ProductType", "?"),
        "marketing": info.get("MarketingName", info.get("ProductType", "")),
        "ios": info.get("ProductVersion", "?"),
        "build": info.get("BuildVersion"),
        "serial": info.get("SerialNumber"),
        "battery": info.get("_BatteryCurrentCapacity"),
        # 3uTools-style device facts (all from lockdown; shown if present)
        "model_number": info.get("ModelNumber"),
        "region": info.get("RegionInfo"),
        "regulatory": info.get("RegulatoryModelNumber"),
        "imei": info.get("InternationalMobileEquipmentIdentity"),
        "imei2": info.get("InternationalMobileEquipmentIdentity2"),
        "activation": info.get("ActivationState"),
        "wifi_mac": info.get("WiFiAddress"),
        "bt_mac": info.get("BluetoothAddress"),
        "phone": info.get("PhoneNumber"),
        "hardware": info.get("HardwareModel"),
        "udid": udid,
    }

    total = g(disk, "TotalDiskCapacity") or g(info, "TotalDiskCapacity")

    # Data partition (what the user fills).
    data_cap = g(disk, "TotalDataCapacity")
    data_avail = g(disk, "TotalDataAvailable") or g(disk, "AmountDataAvailable")
    reserved = g(disk, "AmountDataReserved")
    # System (OS) partition — this is the "iOS" bar in Settings.
    sys_cap = g(disk, "TotalSystemCapacity")
    sys_avail = g(disk, "TotalSystemAvailable")
    used_system = max(sys_cap - sys_avail, 0) if sys_cap else 0

    # --- The key distinction -------------------------------------------------
    # iOS "available" (data_avail) = REAL free + purgeable caches.
    # AFC free (real_free) = actual free filesystem blocks right now.
    # purgeable = data_avail - real_free  ->  this IS your "System Data" cache.
    afc_total, afc_free = (afc if afc else (0, 0))
    real_free = afc_free or 0
    if not real_free and data_avail:
        real_free = data_avail  # last resort if AFC unavailable

    # What iOS counts as "used" (non-purgeable user data) on the data partition.
    user_data_used = max(data_cap - data_avail, 0) if data_cap else 0
    # What's physically occupying the disk right now.
    occupied = max(data_cap - real_free, 0) if data_cap else 0
    # The purgeable cache pile = System Data.
    purgeable = max(occupied - user_data_used, 0)

    # Legacy per-category (only if the device reports them; modern iOS doesn't).
    categories = []
    known_sum = 0
    for raw, friendly in CATEGORY_KEYS.items():
        if raw in disk:
            val = g(disk, raw)
            if val > 0:
                categories.append({"name": friendly, "bytes": val, "raw": raw})
                known_sum += val
    categories.sort(key=lambda c: -c["bytes"])

    # NAND / storage hardware (the same data 3uTools shows under "Storage Details").
    nand = _jsonable(disk.get("NANDInfo")) if isinstance(disk.get("NANDInfo"), dict) else None

    report = {
        "ok": True,
        "storage_ok": bool(data_cap or occupied or categories),
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "device": device,
        "bytes": {
            "total": total,
            "data_cap": data_cap,
            "data_avail": data_avail,        # iOS-reported available (incl. purgeable)
            "real_free": real_free,          # ACTUAL free (AFC) — the honest number
            "user_data_used": user_data_used,  # non-purgeable user data
            "occupied": occupied,            # physically on disk
            "purgeable": purgeable,          # System Data / cache pile
            "reserved": reserved,
            "sys_cap": sys_cap,
            "sys_avail": sys_avail,
            "used_system": used_system,      # the "iOS" partition usage
            "afc_total": afc_total,
        },
        "categories": categories,
        "known_sum": known_sum,
        "system_data_residual": purgeable,   # System Data ≈ purgeable cache
        "nand": nand,
        "disk_keys_seen": sorted(disk.keys()),
        "disk_error": disk_error,
    }
    return report


def _jsonable(v):
    """Make plist values (which may contain bytes) safe for JSON output."""
    if v is None or isinstance(v, (str, int, float, bool)):
        return v
    if isinstance(v, bytes):
        return v.hex()
    if isinstance(v, dict):
        return {str(k): _jsonable(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_jsonable(x) for x in v]
    return str(v)
