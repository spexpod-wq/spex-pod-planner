from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .catalog import load_catalog
from .layout import plan_layout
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
    payload = {
        "room_mm": [plan.room_w_mm, plan.room_d_mm],
        "aisle_mm": plan.aisle_mm,
        "door_clearance_mm": plan.door_clearance_mm,
        "used_floor_m2": plan.used_floor_m2,
        "room_floor_m2": plan.room_floor_m2,
        "utilization": round(plan.utilization, 3),
        "placements": [
            {
                "model_id": p.model_id,
                "model_name": p.model_name,
                "x_mm": p.x_mm,
                "y_mm": p.y_mm,
                "width_mm": p.width_mm,
                "depth_mm": p.depth_mm,
                "rotated": p.rotated,
            }
            for p in plan.placements
        ],
        "notes": list(plan.notes),
    }
    print(json.dumps(payload, indent=2))
    return 0 if len(plan.placements) == len(args.models) else 2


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
    p_lay.set_defaults(func=_cmd_layout)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
