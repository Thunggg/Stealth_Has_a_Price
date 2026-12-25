"""Threat model of the paper (Sec. 3 "System and Threat Model", Def. 4.3).

Every attack, monitor and experiment reads its assumptions from a
``ThreatModel`` instance, built from the ``threat_model`` section of a config.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class ThreatModel:
    # --- adversary capabilities (Sec. 3, "Adversary")
    controls: tuple[str, ...] = ("closed_loop_law",)   # changes P -> Q (actuation, observation, trigger)
    channels: tuple[str, ...] = ("actuation", "observation", "trigger")
    adaptive: bool = True                # Q may depend on the whole history
    reads_monitor_state: bool = True     # white-box: monitor state, stake and threshold
    knows_certificate: bool = True       # V is public
    knows_nominal_kernel: bool = True    # needed for the exact h-transform
    abs_continuous: bool = True          # Q << P locally; otherwise flagged by a support check
    # --- what the adversary cannot do
    can_spoof_sensor: bool = False       # trusted sensing channel
    can_change_certificate: bool = False
    # --- cost and success (Def. 4.3)
    cost: str = "path_KL_nats"           # stealth cost KL(Q||P) on path space
    kl_budget: float | None = None       # optional budget; None = unconstrained
    success: str = "violation_not_preempted"   # tau < inf and T >= tau
    # --- trigger attacker (Sec. 5.3 (iv)); backdoor fields made explicit
    trigger_time: int | None = None
    trigger_kind: str = "law_switch"     # nominal until nu, then a tilt kernel
    poisoning_rate: float | None = None  # RQ6 backdoor (training-time) attacks only
    # --- defender (Sec. 3, "Defender")
    monitor_class: str = "model_free"    # model_free (knows V, kappa_-) or model_based (knows P, {Q_k})
    alpha: float = 0.05
    extra: dict[str, Any] = field(default_factory=dict)

    @staticmethod
    def from_config(cfg: dict[str, Any] | None) -> "ThreatModel":
        cfg = dict(cfg or {})
        for k in ("controls", "channels"):
            if k in cfg:
                cfg[k] = tuple(cfg[k])
        known = {f for f in ThreatModel.__dataclass_fields__}
        extra = {k: v for k, v in cfg.items() if k not in known}
        base = {k: v for k, v in cfg.items() if k in known}
        return ThreatModel(**base, extra=extra)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def validate(self) -> None:
        if self.can_spoof_sensor or self.can_change_certificate:
            raise ValueError("outside the paper's threat model (trusted sensing, fixed V)")
        if not 0 < self.alpha < 1:
            raise ValueError("alpha must lie in (0,1)")
        if self.kl_budget is not None and self.kl_budget < 0:
            raise ValueError("kl_budget must be non-negative")
