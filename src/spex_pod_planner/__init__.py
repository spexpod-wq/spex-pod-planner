"""SpeX Pod Planner: footprint and speech-privacy helpers for office acoustic pods."""

__version__ = "0.2.0"

from .advisor import RoomPlan, meeting_pods_for, plan_room
from .catalog import Catalog, PodModel, load_catalog
from .export import layout_to_csv, layout_to_dict, layout_to_svg
from .layout import LayoutPlan, Placement, plan_layout
from .privacy import PrivacyScreen, screen_privacy

__all__ = [
    "Catalog",
    "PodModel",
    "PrivacyScreen",
    "LayoutPlan",
    "Placement",
    "RoomPlan",
    "load_catalog",
    "plan_layout",
    "plan_room",
    "meeting_pods_for",
    "screen_privacy",
    "layout_to_svg",
    "layout_to_csv",
    "layout_to_dict",
    "__version__",
]
