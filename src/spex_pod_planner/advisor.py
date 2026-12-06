"""Team-size + room-size -> recommended pods, floor plan and privacy screen."""

from __future__ import annotations

from dataclasses import dataclass

from .catalog import Catalog, PodModel
from .layout import LayoutPlan, plan_layout
from .privacy import PrivacyScreen, screen_privacy


@dataclass(frozen=True)
class RoomPlan:
    team_size: int
    call_pods_requested: int
    requested_ids: tuple[str, ...]
    layout: LayoutPlan
    privacy: tuple[PrivacyScreen, ...]  # one entry per distinct model placed
    notes: tuple[str, ...]
    total_requested: int = 0  # meeting pods + call pods originally asked for

    @property
    def fits(self) -> bool:
        """True only if everything originally requested was placed."""
        return self.layout.all_placed and len(self.layout.placements) == self.total_requested


def meeting_pods_for(catalog: Catalog, team_size: int) -> list[PodModel]:
    """Smallest-footprint pod(s) that seat ``team_size`` people together.

    Groups larger than the biggest model are split: as many of the biggest pod as
    needed, plus the smallest pod that seats the remainder.
    """
    if team_size < 1:
        raise ValueError("team_size must be at least 1.")
    if not catalog.models:
        raise ValueError("Catalog is empty.")
    biggest = max(catalog.models, key=lambda m: (m.seats, -m.footprint_m2))
    pods: list[PodModel] = []
    remaining = team_size
    while remaining > biggest.seats:
        pods.append(biggest)
        remaining -= biggest.seats
    pods.append(catalog.recommend(remaining)[0])
    return pods


def plan_room(
    catalog: Catalog,
    *,
    room_w_mm: int,
    room_d_mm: int,
    team_size: int,
    call_pods: int = 0,
    aisle_mm: int = 900,
    door_clearance_mm: int = 600,
    ambient_db: float = 45.0,
    inside_speech_db: float = 60.0,
) -> RoomPlan:
    """Recommend pods for a team that meets together, plus N single-person call pods.

    If everything does not fit, the number of call pods is reduced until the
    layout fits and the notes say so.
    """
    if call_pods < 0:
        raise ValueError("call_pods cannot be negative.")
    meeting = meeting_pods_for(catalog, team_size)
    call_model = min(
        (m for m in catalog.models if m.seats == 1),
        key=lambda m: m.footprint_m2,
        default=None,
    )
    if call_pods and call_model is None:
        raise ValueError("Catalog has no single-seat model for call pods.")

    def build(n_call: int) -> tuple[list[str], LayoutPlan]:
        ids = [m.id for m in meeting] + [call_model.id] * n_call if call_model else [m.id for m in meeting]
        plan = plan_layout(
            catalog,
            room_w_mm=room_w_mm,
            room_d_mm=room_d_mm,
            model_ids=ids,
            aisle_mm=aisle_mm,
            door_clearance_mm=door_clearance_mm,
        )
        return ids, plan

    notes: list[str] = []
    total_requested = len(meeting) + (call_pods if call_model else 0)
    ids, plan = build(call_pods)
    if not plan.all_placed and call_pods > 0:
        for n in range(call_pods - 1, -1, -1):
            ids2, plan2 = build(n)
            if plan2.all_placed:
                notes.append(
                    f"Only {n} of {call_pods} requested call pods fit together with the meeting pod(s) "
                    f"in this room; showing the largest set that fits."
                )
                ids, plan = ids2, plan2
                break
    if not plan.all_placed:
        notes.append(
            "The recommended meeting pod(s) do not fit in this room with the chosen clearances. "
            "Try a larger room, smaller aisle/door clearance, or a smaller group."
        )

    seen: dict[str, PrivacyScreen] = {}
    for p in plan.placements:
        if p.model_id not in seen:
            seen[p.model_id] = screen_privacy(
                catalog.get(p.model_id), ambient_db=ambient_db, inside_speech_db=inside_speech_db
            )
    return RoomPlan(
        team_size=team_size,
        call_pods_requested=call_pods,
        requested_ids=tuple(ids),
        layout=plan,
        privacy=tuple(seen.values()),
        notes=tuple(notes),
        total_requested=total_requested,
    )
