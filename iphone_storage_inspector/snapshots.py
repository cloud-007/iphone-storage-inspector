"""Timestamped storage snapshots for before/after measurement."""
from __future__ import annotations

import json
import os

from .config import SNAP_DIR


def save_snapshot(report):
    os.makedirs(SNAP_DIR, exist_ok=True)
    ts = report["timestamp"].replace(":", "-")
    path = os.path.join(SNAP_DIR, f"snap-{ts}.json")
    with open(path, "w") as f:
        json.dump(report, f, indent=2)
    return path

def load_snapshots():
    if not os.path.isdir(SNAP_DIR):
        return []
    snaps = []
    for fn in sorted(os.listdir(SNAP_DIR)):
        if fn.endswith(".json"):
            try:
                with open(os.path.join(SNAP_DIR, fn)) as f:
                    snaps.append(json.load(f))
            except Exception:
                pass
    return snaps
