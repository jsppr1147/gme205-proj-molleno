"""ArcRecord: one persisted result row (one arc, one orbit source).

The record is the contract between processing and storage/reporting: field names are the
output table columns, defined once here.
"""
from __future__ import annotations

from dataclasses import dataclass, fields

from .arc import SatArc
from .assessment import ArcAssessment
from .result import RHResult


@dataclass(frozen=True)
class ArcRecord:
    station: str
    year: int
    doy: int
    mjd: float
    prn: int
    constellation: str
    signal: str
    arc_id: str
    direction: str
    sector: str | None
    az: float
    el_min: float
    el_max: float
    n_points: int
    rh: float
    amplitude: float
    p2n: float
    refl_lat: float
    refl_lon: float
    refl_height: float
    orbit_source: str
    accepted: bool
    failed_rules: str
    rule_values: str


    @classmethod
    def from_parts (cls):
        pass  # TODO: implement this method to create an ArcRecord from SatArc, RHResult, and ArcAssessment