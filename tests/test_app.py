import importlib.util
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parents[1] / "app.py"


@pytest.mark.skipif(not APP.exists(), reason="app.py not present in this checkout")
def test_demo_run_function():
    spec = importlib.util.spec_from_file_location("spex_app", APP)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    summary, svg, rows, privacy, csv_text = mod.run(4, 2, 8, 6, 900, 600, 45, 60)
    assert "Everything fits" in summary
    assert svg.startswith("<svg") and len(rows) == 3
    assert "high" in privacy and csv_text.startswith("index,")
    summary, *_ = mod.run(6, 0, 2, 2, 900, 600, 45, 60)
    assert "Not everything fits" in summary
    assert "Input problem" in mod.run(0, 0, 8, 6, 900, 600, 45, 60)[0]


@pytest.mark.skipif(not APP.exists(), reason="app.py not present in this checkout")
def test_compute_returns_plain_json_data():
    import json

    spec = importlib.util.spec_from_file_location("spex_app2", APP)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    data = mod.compute(4, 2, 8, 6, 900, 600, 45, 60)
    json.dumps(data)  # must be serialisable for the Pyodide front end
    assert data["fits"] and data["placed"] == 3 and data["meeting_pods"] == ["SpeX Four Max"]
    assert mod.compute(0, 0, 8, 6, 900, 600, 45, 60)["error"]
