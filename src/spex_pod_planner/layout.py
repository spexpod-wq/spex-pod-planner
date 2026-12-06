from __future__ import annotations

from dataclasses import dataclass

from .catalog import Catalog, PodModel


@dataclass(frozen=True)
class Placement:
    model_id: str
    model_name: str
    x_mm: int
    y_mm: int
    width_mm: int
    depth_mm: int
    rotated: bool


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

    @property
    def utilization(self) -> float:
        if self.room_floor_m2 <= 0:
            return 0.0
        return self.used_floor_m2 / self.room_floor_m2


def plan_layout(
    catalog: Catalog,
    *,
    room_w_mm: int,
    room_d_mm: int,
    model_ids: list[str],
    aisle_mm: int = 900,
    door_clearance_mm: int = 600,
) -> LayoutPlan:
    """Pack pods left-to-right, top-to-bottom with aisle and door clearance.

    Algorithm is deterministic and intentionally simple so facility teams can
    audit the result. It does not optimize globally.
    """
    if room_w_mm <= 0 or room_d_mm <= 0:
        raise ValueError("Room dimensions must be positive.")
    if aisle_mm < 0 or door_clearance_mm < 0:
        raise ValueError("Clearances cannot be negative.")

    placements: list[Placement] = []
    cursor_x = 0
    cursor_y = 0
    row_height = 0
    notes: list[str] = []

    for model_id in model_ids:
        model: PodModel = catalog.get(model_id)
        w, d, _ = model.external_mm
        candidates = [
            (w, d + door_clearance_mm, False),
            (d, w + door_clearance_mm, True),
        ]

        placed = False
        for width, depth, rotated in candidates:
            # New row if needed.
            x, y = cursor_x, cursor_y
            if x > 0 and x + width > room_w_mm:
                x = 0
                y = cursor_y + row_height + aisle_mm
                next_row_height = depth
            else:
                next_row_height = max(row_height, depth) if x > 0 or y == cursor_y else depth

            if x + width <= room_w_mm and y + depth <= room_d_mm:
                placements.append(
                    Placement(
                        model_id=model.id,
                        model_name=model.name,
                        x_mm=x,
                        y_mm=y,
                        width_mm=width,
                        depth_mm=depth,
                        rotated=rotated,
                    )
                )
                if x == 0 and y != cursor_y:
                    cursor_y = y
                    row_height = depth
                else:
                    row_height = next_row_height if x == 0 else max(row_height, depth)
                cursor_x = x + width + aisle_mm
                cursor_y = y
                placed = True
                break

        if not placed:
            notes.append(
                f"Could not place {model.name} ({model.id}) in {room_w_mm}x{room_d_mm} mm "
                f"with aisle={aisle_mm} mm and door_clearance={door_clearance_mm} mm."
            )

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
    )
