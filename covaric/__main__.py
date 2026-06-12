"""Enable ``python -m covaric``."""

from .cli.main import main

if __name__ == "__main__":
    raise SystemExit(main())
