"""Tests for the storage math — the real/purgeable distinction.

Uses the actual numbers observed on the target device (iPhone 16, iOS 27).
"""
from iphone_storage_inspector.storage import build_report

GB = 1024 ** 3


def _report():
    info = {"DeviceName": "iPhone", "ProductType": "iPhone17,3",
            "MarketingName": "iPhone 16", "ProductVersion": "27.0"}
    disk = {
        "TotalDiskCapacity": int(119.2 * GB),
        "TotalDataCapacity": int(110.3 * GB),
        "TotalDataAvailable": int(81.0 * GB),   # iOS "available" (incl. purgeable)
        "TotalSystemCapacity": int(8.9 * GB),
        "TotalSystemAvailable": int(0.5 * GB),
    }
    afc = (int(118.7 * GB), int(4.14 * GB))     # real filesystem free ~4 GB
    return build_report(info, disk, "UDID", afc=afc)


def test_real_free_uses_afc_not_ios_available():
    b = _report()["bytes"]
    # iOS claims 81 GB available, but only ~4 GB is actually free.
    assert abs(b["real_free"] - 4.14 * GB) < 0.2 * GB
    assert b["data_avail"] > 80 * GB  # the misleading number is still recorded


def test_purgeable_is_the_system_data_pile():
    b = _report()["bytes"]
    # ~77 GB of "available" is actually cache occupying the disk.
    assert 70 * GB < b["purgeable"] < 82 * GB


def test_partition_breakdown_sums_to_capacity():
    b = _report()["bytes"]
    total = b["user_data_used"] + b["purgeable"] + b["real_free"]
    assert abs(total - b["data_cap"]) < 0.1 * GB


def test_storage_ok_flag():
    assert _report()["storage_ok"] is True
    # empty read -> not ok, so we don't save a bogus snapshot
    empty = build_report({"ProductVersion": "27.0"}, {}, "U", afc=None)
    assert empty["storage_ok"] is False
