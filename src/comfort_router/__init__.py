# -*- coding: utf-8 -*-
"""Bangkok Comfort Router - core routing engine.

ใช้ stdlib เท่านั้น ไม่ต้อง pip install ไม่ต้องต่อเน็ต
"""

from .data import DemoPack, load_demo_pack
from .cost import comfort_multiplier, edge_cost
from .graph import Graph
from .router import route, RouteResult
from .scoring import comfort_score, route_scores
from .vision import VisionResult, validate_vision, load_fixture, apply_vision

__all__ = [
    "DemoPack", "load_demo_pack",
    "comfort_multiplier", "edge_cost",
    "Graph",
    "route", "RouteResult",
    "comfort_score", "route_scores",
    "VisionResult", "validate_vision", "load_fixture", "apply_vision",
]

__version__ = "0.1.0"
