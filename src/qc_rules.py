"""QC rules: policy. Each rule answers one question about an arc and its RH result.

Thresholds live here (and in config), never inside SatArc or the retriever, so changing a
rule never touches the physics code. Combining rules into a decision is `assessment.py`.
"""
from __future__ import annotations

import math
from abc import ABC, abstractmethod
from dataclasses import dataclass

from .arc import SatArc
from .config import QCParams
from .result import RHResult


def _clean(v: float | str | None) -> float | str | None:
    """Make a value JSON-safe (NaN -> None, floats rounded)."""
    if isinstance(v, float):
        return None if math.isnan(v) else round(v, 4)
    return v


@dataclass(frozen=True)
class RuleOutcome:
    """What a rule decided and the value it looked at (kept for audit)."""

    passed: bool
    value: float | str | None


class ArcQC(ABC):
    """One accept/reject test applied to an arc and its RH result."""

    name: str = "ArcQC"

    @abstractmethod
    def evaluate(self, arc: SatArc, result: RHResult) -> RuleOutcome:
        ...


class MinPointsRule(ArcQC):
    name = "MinPointsRule"

    def __init__(self, min_points: int):
        self.min_points = min_points

    def evaluate(self, arc: SatArc, result: RHResult) -> RuleOutcome:
        return RuleOutcome(arc.n_points >= self.min_points, arc.n_points)


class MinAmplitudeRule(ArcQC):
    name = "MinAmplitudeRule"

    def __init__(self, min_amplitude: float):
        self.min_amplitude = min_amplitude

    def evaluate(self, arc: SatArc, result: RHResult) -> RuleOutcome:
        return RuleOutcome(bool(result.amplitude >= self.min_amplitude), _clean(result.amplitude))


class MinP2NRule(ArcQC):
    name = "MinP2NRule"

    def __init__(self, min_p2n: float):
        self.min_p2n = min_p2n

    def evaluate(self, arc: SatArc, result: RHResult) -> RuleOutcome:
        return RuleOutcome(bool(result.p2n >= self.min_p2n), _clean(result.p2n))


class RHRangeRule(ArcQC):
    name = "RHRangeRule"

    def __init__(self, rh_min: float, rh_max: float):
        self.rh_min, self.rh_max = rh_min, rh_max

    def evaluate(self, arc: SatArc, result: RHResult) -> RuleOutcome:
        return RuleOutcome(bool(self.rh_min <= result.rh <= self.rh_max), _clean(result.rh))


class InSectorRule(ArcQC):
    name = "InSectorRule"

    def evaluate(self, arc: SatArc, result: RHResult) -> RuleOutcome:
        return RuleOutcome(arc.sector is not None, arc.sector)


def build_rules(qc: QCParams, min_points: int) -> list[ArcQC]:
    """Create the standard rule set from validated QC parameters."""
    return [
        MinPointsRule(min_points),
        MinAmplitudeRule(qc.min_amplitude),
        MinP2NRule(qc.min_p2n),
        RHRangeRule(qc.rh_min, qc.rh_max),
        InSectorRule(),
    ]
