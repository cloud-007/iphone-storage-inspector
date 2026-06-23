"""Allow ``python -m iphone_storage_inspector``."""
import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
