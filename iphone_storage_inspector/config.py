"""Configuration constants and paths."""
from __future__ import annotations

import os

# Where snapshots and app state live (per-user, outside the repo).
APP_DIR = os.path.expanduser("~/.iphone-storage-inspector")
SNAP_DIR = os.path.join(APP_DIR, "snapshots")

# Local dashboard server.
HOST = "127.0.0.1"
PORT = int(os.environ.get("ISI_PORT", "8765"))

GB = 1024 ** 3

# Raw libimobiledevice disk_usage keys -> friendly category names. Modern iOS
# stopped reporting most of these; we show whatever the device still provides.
CATEGORY_KEYS = {
    "PhotoUsage": "Photos",
    "CameraUsage": "Camera",
    "MobileApplicationUsage": "Apps",
    "MediaCacheUsage": "Media cache",
    "VoicemailUsage": "Voicemail",
    "CalendarUsage": "Calendar",
    "NotesUsage": "Notes",
    "MessageUsage": "Messages",
    "MailUsage": "Mail",
    "WebAppCacheUsage": "Web/Safari cache",
    "BackupUsage": "Backups",
}
