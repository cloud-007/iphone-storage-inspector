"""Command-line entry point."""
from __future__ import annotations

import argparse
import json
import logging

from . import __version__
from .config import PORT
from .server import serve
from .storage import read_device


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="iphone-storage-inspector",
        description="Inspect and measure iPhone storage over USB (local-only).",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--scan", action="store_true",
                        help="print a one-shot JSON storage report and exit")
    parser.add_argument("--port", type=int, default=PORT, help="dashboard port")
    parser.add_argument("--no-browser", action="store_true",
                        help="don't auto-open the browser")
    parser.add_argument("-v", "--verbose", action="store_true", help="debug logging")
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s %(message)s",
    )

    if args.scan:
        print(json.dumps(read_device(), indent=2))
        return 0

    serve(port=args.port, open_browser=not args.no_browser)
    return 0
