"""The static demo's JavaScript port must match the Python planner on the same cases."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from app import compute as py_compute

ROOT = Path(__file__).resolve().parents[1]
PLANNER = ROOT / "web" / "planner.js"
CATALOG = ROOT / "web" / "spex_catalog.json"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node is required to run the JS port")


def _js_compute(cases: list) -> list:
    helper = ROOT / "scripts" / "compare_js_planner.js"
    raw = subprocess.check_output(
        ["node", str(helper), str(ROOT), json.dumps(cases)],
        text=True,
    )
    return json.loads(raw)


CASES = [
    [4, 2, 8, 6, 900, 600, 45, 60],
    [4, 6, 5, 3, 900, 600, 45, 60],
    [6, 0, 2, 2, 900, 600, 45, 60],
    [1, 0, 4, 4, 900, 600, 45, 60],
    [8, 1, 12, 8, 900, 600, 45, 60],
    [3, 3, 7, 5, 800, 500, 40, 65],
    [12, 0, 10, 10, 900, 600, 45, 60],
    [2, 4, 6, 4, 900, 600, 50, 70],
    [0, 0, 8, 6, 900, 600, 45, 60],
]


def test_js_port_matches_python_planner():
    assert PLANNER.is_file() and CATALOG.is_file()
    js_out = _js_compute(CASES)
    keys = (
        "error",
        "fits",
        "placed",
        "requested",
        "used_m2",
        "room_m2",
        "team_size",
        "meeting_pods",
        "notes",
        "rows",
        "privacy",
        "csv",
    )
    for case, js in zip(CASES, js_out, strict=True):
        py = py_compute(*case)
        for key in keys:
            assert js.get(key) == py.get(key), (case, key, py.get(key), js.get(key))
        if not py.get("error"):
            assert js["svg"].startswith("<svg")
            assert "SpeX" in js["svg"] or py["placed"] == 0
            assert abs((js.get("utilization") or 0) - (py.get("utilization") or 0)) < 1e-12


def test_catalog_copy_matches_package():
    package = json.loads((ROOT / "src/spex_pod_planner/data/spex_catalog.json").read_text(encoding="utf-8"))
    web = json.loads(CATALOG.read_text(encoding="utf-8"))
    assert web == package
