import itertools
import random

import pytest

from spex_pod_planner import load_catalog, meeting_pods_for, plan_layout, plan_room


def test_meeting_pod_choice():
    cat = load_catalog()
    assert [m.id for m in meeting_pods_for(cat, 1)] == ["spex-one-max"]
    assert [m.id for m in meeting_pods_for(cat, 2)] == ["spex-two-max"]
    assert [m.id for m in meeting_pods_for(cat, 6)] == ["spex-six-max"]


def test_large_group_is_split():
    ids = [m.id for m in meeting_pods_for(load_catalog(), 8)]
    assert ids == ["spex-six-max", "spex-two-max"]


def test_plan_room_happy_path():
    result = plan_room(load_catalog(), room_w_mm=8000, room_d_mm=6000, team_size=4, call_pods=2)
    assert result.fits
    assert len(result.layout.placements) == 3
    assert {s.model_id for s in result.privacy} == {"spex-four-max", "spex-one-max"}


def test_plan_room_reduces_call_pods_and_says_so():
    result = plan_room(load_catalog(), room_w_mm=5000, room_d_mm=3000, team_size=4, call_pods=6)
    assert not result.fits
    assert result.layout.all_placed
    assert any("call pods fit" in n for n in result.notes)


def test_plan_room_meeting_pod_too_big():
    result = plan_room(load_catalog(), room_w_mm=2000, room_d_mm=2000, team_size=6)
    assert not result.fits
    assert result.layout.placements == ()
    assert any("do not fit" in n for n in result.notes)


def test_plan_room_validation():
    cat = load_catalog()
    with pytest.raises(ValueError):
        plan_room(cat, room_w_mm=5000, room_d_mm=5000, team_size=0)
    with pytest.raises(ValueError):
        plan_room(cat, room_w_mm=5000, room_d_mm=5000, team_size=2, call_pods=-1)


def test_layout_never_overlaps_or_leaves_room():
    """Property check over random requests: cells stay inside the room and never intersect."""
    cat = load_catalog()
    ids = [m.id for m in cat.models]
    rng = random.Random(7)
    for _ in range(200):
        room_w, room_d = rng.randint(2000, 12000), rng.randint(2000, 12000)
        request = [rng.choice(ids) for _ in range(rng.randint(1, 8))]
        plan = plan_layout(cat, room_w_mm=room_w, room_d_mm=room_d, model_ids=request)
        for p in plan.placements:
            assert p.x_mm >= 0 and p.y_mm >= 0
            assert p.x_mm + p.width_mm <= room_w and p.y_mm + p.depth_mm <= room_d
        for a, b in itertools.combinations(plan.placements, 2):
            separate = (
                a.x_mm + a.width_mm <= b.x_mm or b.x_mm + b.width_mm <= a.x_mm
                or a.y_mm + a.depth_mm <= b.y_mm or b.y_mm + b.depth_mm <= a.y_mm
            )
            assert separate, (a, b)
