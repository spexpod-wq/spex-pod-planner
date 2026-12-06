from __future__ import annotations

import argparse
import json
import sys

from pathlib import Path

from . import __version__
from .advisor import plan_room
from .catalog import load_catalog
from .export import layout_to_csv, layout_to_dict, layout_to_svg
from .layout import LayoutPlan, plan_layout
from .privacy import screen_privacy


def _cmd_list(_: argparse.Namespace) -> int:
    catalog = load_catalog()
    for model in catalog.models:
        w, d, h = model.external_mm
        print(
            f"{model.id:14}  seats={model.seats}  "
            f"ext={w}x{d}x{h} mm  footprint={model.footprint_m2:.2f} m²  "
            f"published_reduction={model.published_sound_reduction_db} dB"
        )
    print(f"\nSource: {catalog.source}")
    return 0


def _cmd_recommend(args: argparse.Namespace) -> int:
    catalog = load_catalog()
    matches = catalog.recommend(args.people)
    if not matches:
        print(f"No catalog model seats {args.people}+ people.", file=sys.stderr)
        return 1
    print(f"Recommendations for {args.people} people (smallest footprint first):")
    for model in matches:
        print(
            f"- {model.name} ({model.id}): {model.seats} seats, "
            f"{model.footprint_m2:.2f} m² footprint, {model.url}"
        )
    return 0


def _cmd_privacy(args: argparse.Namespace) -> int:
    catalog = load_catalog()
    model = catalog.get(args.model)
    result = screen_privacy(
        model,
        ambient_db=args.ambient,
        inside_speech_db=args.speech,
    )
    payload = {
        "model_id": result.model_id,
        "model_name": result.model_name,
        "published_reduction_db": result.published_reduction_db,
        "ambient_db": result.ambient_db,
        "estimated_outside_speech_db": result.estimated_outside_speech_db,
        "band": result.band,
        "guidance": result.guidance,
        "caveats": list(result.caveats),
    }
    print(json.dumps(payload, indent=2))
    return 0


def _cmd_layout(args: argparse.Namespace) -> int:
    catalog = load_catalog()
    plan = plan_layout(
        catalog,
        room_w_mm=args.room_w,
        room_d_mm=args.room_d,
        model_ids=args.models,
        aisle_mm=args.aisle,
        door_clearance_mm=args.door_clearance,
    )
    _write_exports(plan, args)
    print(json.dumps(layout_to_dict(plan), indent=2))
    return 0 if plan.all_placed else 2


def _write_exports(plan: LayoutPlan, args: argparse.Namespace) -> None:
    if getattr(args, "svg", None):
        Path(args.svg).write_text(layout_to_svg(plan), encoding="utf-8")
        print(f"wrote {args.svg}", file=sys.stderr)
    if getattr(args, "csv", None):
        Path(args.csv).write_text(layout_to_csv(plan), encoding="utf-8")
        print(f"wrote {args.csv}", file=sys.stderr)


def _cmd_plan(args: argparse.Namespace) -> int:
    catalog = load_catalog()
    try:
        result = plan_room(
            catalog,
            room_w_mm=args.room_w,
            room_d_mm=args.room_d,
            team_size=args.people,
            call_pods=args.call_pods,
            aisle_mm=args.aisle,
            door_clearance_mm=args.door_clearance,
            ambient_db=args.ambient,
            inside_speech_db=args.speech,
        )
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    _write_exports(result.layout, args)
    if args.json:
        payload = layout_to_dict(result.layout)
        payload["team_size"] = result.team_size
        payload["privacy"] = [
            {"model_id": s.model_id, "estimated_outside_speech_db": s.estimated_outside_speech_db,
             "band": s.band, "guidance": s.guidance}
            for s in result.privacy
        ]
        payload["plan_notes"] = list(result.notes)
        payload["total_requested"] = result.total_requested
        print(json.dumps(payload, indent=2))
        return 0 if result.fits else 2

    lay = result.layout
    print(f"Team of {args.people} + {args.call_pods} call pod(s) in a "
          f"{lay.room_w_mm / 1000:.1f} x {lay.room_d_mm / 1000:.1f} m room")
    print(f"Placed {len(lay.placements)} of {result.total_requested} requested pods, "
          f"{lay.used_floor_m2:.1f} of {lay.room_floor_m2:.1f} m2 reserved ({lay.utilization:.0%})\n")
    for p in lay.placements:
        print(f"  {p.model_name:<14} at x={p.x_mm:>5} y={p.y_mm:>5} mm   "
              f"{p.body_width_mm}x{p.body_depth_mm} mm{'  (rotated)' if p.rotated else ''}")
    print()
    for s in result.privacy:
        print(f"Privacy ({s.model_name}): ~{s.estimated_outside_speech_db} dB speech outside "
              f"vs {s.ambient_db:.0f} dB ambient -> {s.band}")
        print(f"  {s.guidance}")
    layout_notes = lay.notes if result.fits or not lay.all_placed else lay.notes[1:]
    for note in (*result.notes, *layout_notes):
        print(f"* {note}")
    print("\nPlanning aid only - not an ISO 23351-1 test report.")
    return 0 if result.fits else 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="spex-pod-planner",
        description="Plan office acoustic-pod footprints and screen speech privacy.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_list = sub.add_parser("list", help="List catalog models")
    p_list.set_defaults(func=_cmd_list)

    p_rec = sub.add_parser("recommend", help="Recommend models by headcount")
    p_rec.add_argument("--people", type=int, required=True)
    p_rec.set_defaults(func=_cmd_recommend)

    p_priv = sub.add_parser("privacy", help="Screen speech privacy for a model")
    p_priv.add_argument("--model", required=True, help="Model id, e.g. spex-one-max")
    p_priv.add_argument("--ambient", type=float, default=45.0, help="Ambient level in dB")
    p_priv.add_argument("--speech", type=float, default=60.0, help="Inside speech level in dB")
    p_priv.set_defaults(func=_cmd_privacy)

    p_lay = sub.add_parser("layout", help="Pack models into a rectangular room")
    p_lay.add_argument("--room-w", type=int, required=True, help="Room width in mm")
    p_lay.add_argument("--room-d", type=int, required=True, help="Room depth in mm")
    p_lay.add_argument(
        "--models",
        nargs="+",
        required=True,
        help="One or more model ids to place",
    )
    p_lay.add_argument("--aisle", type=int, default=900)
    p_lay.add_argument("--door-clearance", type=int, default=600)
    p_lay.add_argument("--svg", metavar="FILE", help="Also write a top-down floor plan as SVG")
    p_lay.add_argument("--csv", metavar="FILE", help="Also write placements as CSV")
    p_lay.set_defaults(func=_cmd_layout)

    p_plan = sub.add_parser(
        "plan", help="Team size + room -> recommended pods, layout and privacy screen"
    )
    p_plan.add_argument("--people", type=int, required=True, help="People who meet together")
    p_plan.add_argument("--call-pods", type=int, default=0, help="Extra single-person call pods")
    p_plan.add_argument("--room-w", type=int, required=True, help="Room width in mm")
    p_plan.add_argument("--room-d", type=int, required=True, help="Room depth in mm")
    p_plan.add_argument("--aisle", type=int, default=900)
    p_plan.add_argument("--door-clearance", type=int, default=600)
    p_plan.add_argument("--ambient", type=float, default=45.0, help="Ambient level in dB")
    p_plan.add_argument("--speech", type=float, default=60.0, help="Inside speech level in dB")
    p_plan.add_argument("--json", action="store_true", help="Machine-readable output")
    p_plan.add_argument("--svg", metavar="FILE", help="Write a top-down floor plan as SVG")
    p_plan.add_argument("--csv", metavar="FILE", help="Write placements as CSV")
    p_plan.set_defaults(func=_cmd_plan)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
