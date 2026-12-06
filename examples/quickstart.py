"""Quickstart: recommend a pod, screen privacy, and draft a layout."""

from spex_pod_planner import load_catalog, plan_layout, screen_privacy


def main() -> None:
    catalog = load_catalog()
    picks = catalog.recommend(4)
    print("Best footprint for 4 people:", picks[0].name, picks[0].footprint_m2, "m²")

    privacy = screen_privacy(picks[0], ambient_db=48, inside_speech_db=62)
    print("Privacy band:", privacy.band, "outside≈", privacy.estimated_outside_speech_db, "dB")

    plan = plan_layout(
        catalog,
        room_w_mm=8000,
        room_d_mm=6000,
        model_ids=["spex-one-max", "spex-one-plus", "spex-four-max"],
    )
    print("Placed", len(plan.placements), "pods; utilization", round(plan.utilization, 2))
    for note in plan.notes:
        print("-", note)


if __name__ == "__main__":
    main()
