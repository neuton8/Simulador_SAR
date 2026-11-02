"""Equation model: every equation of the simulator as one declared, validated graph.

``build_model`` returns the graph served by ``GET /catalog`` and written to ``docs/MODEL.md``.
"""

from sar_sim.model.graph import build_model
from sar_sim.model.types import ModelGraph

__all__ = ["ModelGraph", "build_model"]
