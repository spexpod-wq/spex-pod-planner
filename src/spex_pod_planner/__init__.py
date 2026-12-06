"""SpeX Pod Planner: footprint and speech-privacy helpers for office acoustic pods."""

from .catalog import Catalog, PodModel, load_catalog
from .layout import LayoutPlan, Placement, plan_layout
from .privacy import PrivacyScreen, screen_privacy

__all__ = [
    "Catalog",
    "PodModel",
    "PrivacyScreen",
    "LayoutPlan",
    "Placement",
    "load_catalog",
    "plan_layout",
    "screen_privacy",
    "__version__",
]

__version__ = "0.1.0"
