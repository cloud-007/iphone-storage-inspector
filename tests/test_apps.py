"""Tests for app-list parsing (ideviceinstaller CSV fallback)."""
import iphone_storage_inspector.apps as apps
import iphone_storage_inspector.pmd3 as pmd3

CSV = (
    b"CFBundleIdentifier, CFBundleShortVersionString, CFBundleDisplayName\n"
    b'com.netflix.Netflix, "18.36.0", "Netflix"\n'
    b'net.whatsapp.WhatsApp, "26.24.72", "WhatsApp"\n'
)


def test_list_apps_csv_fallback(monkeypatch):
    monkeypatch.setattr(pmd3, "available", lambda: False)
    monkeypatch.setattr(apps, "tool", lambda name: "/usr/bin/ideviceinstaller")
    monkeypatch.setattr(apps, "run_cmd", lambda *a, **k: (CSV, None))

    result = apps.list_apps("UDID")
    ids = [a["id"] for a in result["apps"]]

    assert result["sized"] is False
    assert result["backend"] == "ideviceinstaller"
    assert "com.netflix.Netflix" in ids
    assert "net.whatsapp.WhatsApp" in ids


def test_list_apps_prefers_pmd3_when_available(monkeypatch):
    monkeypatch.setattr(pmd3, "available", lambda: True)
    monkeypatch.setattr(pmd3, "list_apps_full", lambda udid, calculate_sizes=True: [
        {"id": "com.netflix.Netflix", "name": "Netflix", "version": "1",
         "static": 100, "dynamic": 900, "bytes": 1000},
    ])
    result = apps.list_apps("UDID")
    assert result["sized"] is True
    assert result["backend"] == "pymobiledevice3"
    assert result["apps"][0]["bytes"] == 1000
