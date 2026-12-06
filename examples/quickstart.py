"""Minimal API tour: python examples/quickstart.py"""

from pathlib import Path

from spex_pod_planner import layout_to_svg, load_catalog, plan_room

catalog = load_catalog()
result = plan_room(catalog, room_w_mm=8000, room_d_mm=6000, team_size=4, call_pods=2)

print("fits:", result.fits)
for p in result.layout.placements:
    print(f"{p.model_name:<14} x={p.x_mm:>5} y={p.y_mm:>5}  {p.body_width_mm}x{p.body_depth_mm} mm")
for s in result.privacy:
    print(f"{s.model_name}: ~{s.estimated_outside_speech_db} dB outside -> {s.band}")

Path("floorplan.svg").write_text(layout_to_svg(result.layout), encoding="utf-8")
print("wrote floorplan.svg")
