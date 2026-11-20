"""Assessment: combines rule outcomes into one accept/reject decision with an audit trail.

Rules (qc_rules.py) say what is tested; this module records what was decided.
"""
from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass, field

from .arc import SatArc
from .qc_rules import ArcQC, RuleOutcome
from .result import RHResult


@dataclass
class ArcAssessment:
    """Accept/reject decision for one arc with every rule's outcome kept for audit."""

    arc_id: str
    accepted: bool
    failed_rules: list[str]
    outcomes: dict[str, RuleOutcome] = field(default_factory=dict)

    def rule_values_json(self) -> str:
        return json.dumps({k: {"passed": o.passed, "value": o.value} for k, o in self.outcomes.items()})


class ArcAssessor:
    """Applies a rule set to arcs. Every rule is evaluated (no short-circuit) so all failures are recorded."""

    def __init__(self, rules: Sequence[ArcQC]):
        if not rules:
            raise ValueError("ArcAssessor needs at least one rule")
        self.rules = list(rules)

    def assess(self, arc: SatArc, result: RHResult) -> ArcAssessment:
        outcomes = {rule.name: rule.evaluate(arc, result) for rule in self.rules}
        failed = [name for name, outcome in outcomes.items() if not outcome.passed]
        return ArcAssessment(arc.arc_id, not failed, failed, outcomes)
