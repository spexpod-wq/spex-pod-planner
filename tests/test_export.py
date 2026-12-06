import csv
import io
import xml.etree.ElementTree as ET

from spex_pod_planner import layout_to_csv, layout_to_dict, layout_to_svg, load_catalog, plan_layout


def _plan():
    return plan_layout(
        load_catalog(),
        room_w_mm=8000,
        room_d_mm=6000,
        model_ids=["spex-four-max", "spex-one-max", "spex-one-plus"],
    )


def test_svg_is_well_formed_and_labels_pods():
    svg = layout_to_svg(_plan())
    root = ET.fromstring(svg)
    assert root.tag.endswith("svg")
    assert "SpeX Four Max" in svg and "3/3 pods placed" in svg


def test_svg_escapes_text():
    plan = _plan()
    svg = layout_to_svg(plan)
    assert "<script" not in svg
    ET.fromstring(svg)  # raises on bad escaping


def test_csv_roundtrip():
    plan = _plan()
    rows = list(csv.DictReader(io.StringIO(layout_to_csv(plan))))
    assert len(rows) == 3
    assert rows[0]["model_id"] == "spex-four-max"
    assert int(rows[0]["body_width_mm"]) == 2360
    assert int(rows[0]["cell_depth_mm"]) == 1310 + 600


def test_dict_counts():
    data = layout_to_dict(_plan())
    assert data["requested"] == data["placed"] == 3
    assert data["placements"][0]["body_depth_mm"] == 1310


def test_svg_responsive_has_no_fixed_size():
    plan = _plan()
    assert 'width="' in layout_to_svg(plan).split(">")[0]
    assert "width:100%" in layout_to_svg(plan, responsive=True).split(">")[0]
