from spex_pod_planner.catalog import load_catalog
from spex_pod_planner.layout import plan_layout


def test_layout_places_two_one_max():
    catalog = load_catalog()
    plan = plan_layout(
        catalog,
        room_w_mm=4000,
        room_d_mm=4000,
        model_ids=["spex-one-max", "spex-one-max"],
    )
    assert len(plan.placements) == 2
    assert plan.placements[0].x_mm == 0
    assert plan.utilization > 0


def test_layout_reports_overflow():
    catalog = load_catalog()
    plan = plan_layout(
        catalog,
        room_w_mm=1200,
        room_d_mm=1200,
        model_ids=["spex-six-max"],
    )
    assert plan.placements == ()
    assert any("Could not place" in note for note in plan.notes)
