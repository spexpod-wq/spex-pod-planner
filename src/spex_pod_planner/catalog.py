from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

def _default_data_path() -> Path:
    here = Path(__file__).resolve().parent
    candidates = [
        here / "data" / "spex_catalog.json",
        here.parents[1] / "data" / "spex_catalog.json",  # src layout editable
        here.parents[2] / "data" / "spex_catalog.json",  # repo root
    ]
    for path in candidates:
        if path.exists():
            return path
    return candidates[0]


DATA_PATH = _default_data_path()


@dataclass(frozen=True)
class PodModel:
    id: str
    name: str
    seats: int
    use_cases: tuple[str, ...]
    external_mm: tuple[int, int, int]  # W, D, H
    internal_mm: tuple[int, int, int]
    net_weight_kg: float
    airflow_m3_per_min: float
    published_sound_reduction_db: float  # STC figure stated on the public product page
    url: str

    @property
    def footprint_m2(self) -> float:
        w, d, _ = self.external_mm
        return (w / 1000.0) * (d / 1000.0)

    @property
    def clearance_footprint_m2(self) -> float:
        """Footprint including a default 600 mm door/service clearance band on the door side."""
        w, d, _ = self.external_mm
        return (w / 1000.0) * ((d + 600) / 1000.0)

    def fits_in_room(self, room_w_mm: int, room_d_mm: int, *, door_clearance_mm: int = 600) -> bool:
        w, d, _ = self.external_mm
        # Try both orientations.
        orientations = ((w, d + door_clearance_mm), (d, w + door_clearance_mm))
        return any(ow <= room_w_mm and od <= room_d_mm for ow, od in orientations)


@dataclass(frozen=True)
class Catalog:
    models: tuple[PodModel, ...]
    source: str

    def get(self, model_id: str) -> PodModel:
        for model in self.models:
            if model.id == model_id or model.name.lower() == model_id.lower():
                return model
        known = ", ".join(m.id for m in self.models)
        raise KeyError(f"Unknown model {model_id!r}. Known ids: {known}")

    def by_seats(self, seats: int) -> tuple[PodModel, ...]:
        return tuple(m for m in self.models if m.seats == seats)

    def recommend(self, people: int) -> tuple[PodModel, ...]:
        """Return models that can seat at least `people`, smallest footprint first."""
        candidates = [m for m in self.models if m.seats >= people]
        return tuple(sorted(candidates, key=lambda m: (m.footprint_m2, m.seats)))


def _parse_model(raw: dict) -> PodModel:
    ext = raw["external_mm"]
    inn = raw["internal_mm"]
    return PodModel(
        id=raw["id"],
        name=raw["name"],
        seats=int(raw["seats"]),
        use_cases=tuple(raw.get("use_cases", ())),
        external_mm=(int(ext["w"]), int(ext["d"]), int(ext["h"])),
        internal_mm=(int(inn["w"]), int(inn["d"]), int(inn["h"])),
        net_weight_kg=float(raw["net_weight_kg"]),
        airflow_m3_per_min=float(raw["airflow_m3_per_min"]),
        published_sound_reduction_db=float(raw["published_sound_reduction_db"]),
        url=raw["url"],
    )


def load_catalog(path: Path | None = None) -> Catalog:
    catalog_path = path or DATA_PATH
    payload = json.loads(catalog_path.read_text(encoding="utf-8"))
    models = tuple(_parse_model(item) for item in payload["models"])
    return Catalog(models=models, source=payload.get("source", str(catalog_path)))


def iter_models(catalog: Catalog | None = None) -> Iterable[PodModel]:
    return (catalog or load_catalog()).models
