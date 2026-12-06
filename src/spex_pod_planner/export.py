"""Export a :class:`LayoutPlan` to SVG, CSV or plain dicts (stdlib only)."""

from __future__ import annotations

import csv
import io
from xml.sax.saxutils import escape

from .layout import LayoutPlan

_FILL = {
    "one-max": "#cfe3ff",
    "one-plus": "#b9d4fb",
    "two-max": "#cdeede",
    "four-max": "#ffe6bd",
    "six-max": "#f3cfe3",
}


def _fill_for(model_id: str) -> str:
    key = model_id.removeprefix("spex-")
    return _FILL.get(key, "#e0e0e0")

CSV_FIELDS = (
    "index",
    "model_id",
    "model_name",
    "x_mm",
    "y_mm",
    "body_width_mm",
    "body_depth_mm",
    "cell_width_mm",
    "cell_depth_mm",
    "rotated",
)


def layout_to_dict(plan: LayoutPlan) -> dict:
    return {
        "room_mm": [plan.room_w_mm, plan.room_d_mm],
        "aisle_mm": plan.aisle_mm,
        "door_clearance_mm": plan.door_clearance_mm,
        "used_floor_m2": plan.used_floor_m2,
        "room_floor_m2": plan.room_floor_m2,
        "utilization": round(plan.utilization, 3),
        "requested": plan.requested,
        "placed": len(plan.placements),
        "placements": [
            {
                "model_id": p.model_id,
                "model_name": p.model_name,
                "x_mm": p.x_mm,
                "y_mm": p.y_mm,
                "width_mm": p.width_mm,
                "depth_mm": p.depth_mm,
                "body_width_mm": p.body_width_mm,
                "body_depth_mm": p.body_depth_mm,
                "rotated": p.rotated,
            }
            for p in plan.placements
        ],
        "notes": list(plan.notes),
    }


def layout_to_csv(plan: LayoutPlan) -> str:
    """One row per placed pod; coordinates are millimetres from the room's top-left corner."""
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(CSV_FIELDS)
    for i, p in enumerate(plan.placements, start=1):
        writer.writerow(
            [i, p.model_id, p.model_name, p.x_mm, p.y_mm, p.body_width_mm, p.body_depth_mm,
             p.width_mm, p.depth_mm, str(p.rotated).lower()]
        )
    return buf.getvalue()


def layout_to_svg(plan: LayoutPlan, *, max_width_px: int = 900, responsive: bool = False) -> str:
    """Render a top-down floor plan. Pod bodies are solid; the hatched band is door clearance.

    ``responsive=True`` drops the fixed pixel size so the SVG scales to its container (for web pages).
    """
    scale = max_width_px / plan.room_w_mm
    pad = 24
    title_h = 30
    width = round(plan.room_w_mm * scale)
    height = round(plan.room_d_mm * scale)
    total_w = width + 2 * pad
    total_h = height + 2 * pad + title_h

    def px(v: float) -> str:
        return f"{v * scale:.1f}"

    out: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total_w} {total_h}" '
        + ('style="width:100%;height:auto" ' if responsive else f'width="{total_w}" height="{total_h}" ')
        + 'font-family="ui-sans-serif, system-ui, sans-serif">',
        "<defs>",
        '<pattern id="clr" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
        '<line x1="0" y1="0" x2="0" y2="8" stroke="#b8b8b8" stroke-width="2"/></pattern>',
        "</defs>",
        f'<rect width="{total_w}" height="{total_h}" fill="#ffffff"/>',
        f'<text x="{pad}" y="20" font-size="14" fill="#222">'
        f"Room {plan.room_w_mm/1000:.2f} x {plan.room_d_mm/1000:.2f} m - "
        f"{len(plan.placements)}/{plan.requested} pods placed - "
        f"{plan.utilization*100:.0f}% of floor reserved</text>",
        f'<g transform="translate({pad},{pad + title_h})">',
        f'<rect x="0" y="0" width="{width}" height="{height}" fill="#fafafa" stroke="#333" stroke-width="2"/>',
    ]
    for p in plan.placements:
        bw, bd = p.body_width_mm or p.width_mm, p.body_depth_mm or p.depth_mm
        label_lines = [p.model_name, f"{bw}x{bd} mm"]
        fill = _fill_for(p.model_id)
        if p.depth_mm > bd:
            out.append(
                f'<rect x="{px(p.x_mm)}" y="{px(p.y_mm + bd)}" width="{px(p.width_mm)}" '
                f'height="{px(p.depth_mm - bd)}" fill="url(#clr)" stroke="#b8b8b8" stroke-dasharray="4 3"/>'
            )
        out.append(
            f'<rect x="{px(p.x_mm)}" y="{px(p.y_mm)}" width="{px(bw)}" height="{px(bd)}" '
            f'fill="{fill}" stroke="#1d4ed8" stroke-width="1.5"/>'
        )
        cx = p.x_mm + bw / 2
        cy = p.y_mm + bd / 2
        size = 12 if bw * scale > 90 else 9
        for i, line in enumerate(label_lines):
            out.append(
                f'<text x="{px(cx)}" y="{float(px(cy)) + (i - 0.3) * (size + 3):.1f}" '
                f'text-anchor="middle" font-size="{size}" fill="#111">{escape(line)}</text>'
            )
    out.append("</g>")
    out.append(
        f'<text x="{pad}" y="{total_h - 6}" font-size="10" fill="#666">'
        "Solid = pod body, hatched = door clearance. Planning aid only - verify on site drawings.</text>"
    )
    out.append("</svg>")
    return "\n".join(out) + "\n"
