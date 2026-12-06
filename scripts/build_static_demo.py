"""Assemble the static in-browser demo into a folder you can host anywhere.

    python scripts/build_static_demo.py site_out/
    python -m http.server -d site_out 8000      # then open http://127.0.0.1:8000

The folder contains ``index.html``, ``planner.js`` (a JavaScript port of the Python planner) and
the public SpeX catalog. No server-side compute and no WebAssembly download are required.
This is what the Hugging Face Space serves.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
FILES = ("index.html", "planner.js", "spex_catalog.json")


def main(out_dir: str) -> None:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        shutil.copy(WEB / name, out / name)
    print(f"wrote {out}/ ({len(FILES)} files)")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "site_out")
