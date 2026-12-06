from __future__ import annotations

from dataclasses import dataclass

from .catalog import Catalog, PodModel


@dataclass(frozen=True)
class Placement:
    """One pod placed in the room.

    ``width_mm`` / ``depth_mm`` describe the reserved *cell* (pod body plus the
    door-clearance band on the depth axis). ``body_width_mm`` / ``body_depth_mm``
    are the pod's external footprint in the placed orientation. The clearance
    band is drawn on the +y side of the body.
    """

    model_id: str
    model_name: str
    x_mm: int
    y_mm: int
    width_mm: int
    depth_mm: int
    rotated: bool
    body_width_mm: int = 0
    body_depth_mm: int = 0


@dataclass(frozen=True)
class LayoutPlan:
    room_w_mm: int
    room_d_mm: int
    aisle_mm: int
    door_clearance_mm: int
    placements: tuple[Placement, ...]
    used_floor_m2: float
    room_floor_m2: float
    notes: tuple[str, ...]
    requested: int = 0

    @property
    def utilization(self) -> float:
        if self.room_floor_m2 <= 0:
            return 0.0
        return self.used_floor_m2 / self.room_floor_m2

    @property
    def all_placed(self) -> bool:
        return len(self.placements) == self.requested


def plan_layout(
    catalog: Catalog,
    *,
    room_w_mm: int,
    room_d_mm: int,
    model_ids: list[str],
    aisle_mm: int = 900,
    door_clearance_mm: int = 600,
) -> LayoutPlan:
    """Shelf-pack pods left-to-right, top-to-bottom with aisle and door clearance.

    The algorithm is deterministic and intentionally simple so facility teams
    can audit the result. Pods are placed in the order given; each pod tries
    both orientations on the current row first, then opens a new row (separated
    by ``aisle_mm``). It does not optimise globally.
    """
    if room_w_mm <= 0 or room_d_mm <= 0:
        raise ValueError("Room dimensions must be positive.")
    if aisle_mm < 0 or door_clearance_mm < 0:
        raise ValueError("Clearances cannot be negative.")

    placements: list[Placement] = []
    notes: list[str] = []
    cursor_x = 0
    row_y = 0
    row_h = 0  # tallest cell on the current row

    for model_id in model_ids:
        model: PodModel = catalog.get(model_id)
        w, d, _ = model.external_mm
        # (body_w, body_d, cell_w, cell_d, rotated)
        orientations = [
            (w, d, w, d + door_clearance_mm, False),
            (d, w, d, w + door_clearance_mm, True),
        ]

        spot = None
        # 1) current row, 2) a new row below it.
        row_is_empty = not placements or cursor_x == 0
        attempts = [(cursor_x, row_y)]
        if not row_is_empty:
            attempts.append((0, row_y + row_h + aisle_mm))
        for x, y in attempts:
            for bw, bd, cw, cd, rotated in orientations:
                if x + cw <= room_w_mm and y + cd <= room_d_mm:
                    spot = (x, y, bw, bd, cw, cd, rotated)
                    break
            if spot:
                break

        if spot is None:
            notes.append(
                f"Could not place {model.name} ({model.id}) in {room_w_mm}x{room_d_mm} mm "
                f"with aisle={aisle_mm} mm and door_clearance={door_clearance_mm} mm."
            )
            continue

        x, y, bw, bd, cw, cd, rotated = spot
        if y != row_y:  # opened a new row
            row_y = y
            row_h = 0
        row_h = max(row_h, cd)
        placements.append(
            Placement(
                model_id=model.id,
                model_name=model.name,
                x_mm=x,
                y_mm=y,
                width_mm=cw,
                depth_mm=cd,
                rotated=rotated,
                body_width_mm=bw,
                body_depth_mm=bd,
            )
        )
        cursor_x = x + cw + aisle_mm

    used = sum((p.width_mm / 1000.0) * (p.depth_mm / 1000.0) for p in placements)
    room = (room_w_mm / 1000.0) * (room_d_mm / 1000.0)
    if not notes:
        notes.append("All requested pods fit with the configured aisle and door clearance.")
    notes.append(
        "Door clearance is reserved on the depth axis of each placement; verify actual door swing on drawings."
    )

    return LayoutPlan(
        room_w_mm=room_w_mm,
        room_d_mm=room_d_mm,
        aisle_mm=aisle_mm,
        door_clearance_mm=door_clearance_mm,
        placements=tuple(placements),
        used_floor_m2=round(used, 3),
        room_floor_m2=round(room, 3),
        notes=tuple(notes),
        requested=len(model_ids),
    )
