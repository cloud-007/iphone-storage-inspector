#!/usr/bin/env python3
"""Compatibility shim.

The implementation now lives in the ``iphone_storage_inspector`` package.
This file is kept so existing launchers that call ``python3 inspector.py``
keep working. Prefer ``python -m iphone_storage_inspector`` or the installed
``iphone-storage-inspector`` console script.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from iphone_storage_inspector.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
