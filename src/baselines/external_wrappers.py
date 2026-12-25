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


class BehaviorGuard(_Stub):
    name = "BehaviorGuard"
    requires = ("the BehaviorGuard detector code and trained PPO agents on Safety-Gymnasium; "
                "no public release was verified for this artifact")


class CUSUMTD(_Stub):
    name = "CUSUM-TD"
    requires = "a trained TD value network for the target agent (RQ6 pipeline)"


class SpatialSL(_Stub):
    name = "S-L"
    requires = ("the spatial (multi-account) variant of Giacobbe et al. (2026), which needs "
                "a state-space partition and per-region loss bounds")


EXTERNAL = {"BehaviorGuard": BehaviorGuard, "CUSUM-TD": CUSUMTD, "S-L": SpatialSL}
