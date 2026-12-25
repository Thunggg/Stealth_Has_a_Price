"""Adapters for baselines that need external code, data or trained agents.

They raise NotImplementedError with the exact missing dependency. They are
used only by RQ6 (Safety-Gymnasium), which is not run locally.
"""
from __future__ import annotations

from typing import Any


class ExternalBaselineUnavailable(NotImplementedError):
    pass


class _Stub:
    name = "stub"
    requires = ""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        raise ExternalBaselineUnavailable(
            f"{self.name}: adapter stub waiting for external dependency: {self.requires}. "
            "See docs/baseline_adapters.md.")


from .behavior_guard import BehaviorGuard
from .cusum_td import CUSUMTD


class SpatialSL(_Stub):
    name = "S-L"
    requires = ("the spatial (multi-account) variant of Giacobbe et al. (2026), which needs "
                "a state-space partition and per-region loss bounds")


EXTERNAL = {"S-L": SpatialSL}
