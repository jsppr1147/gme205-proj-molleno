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
    def from_parts(cls, station_id: str, year: int, doy: int, orbit_source: str,
                   arc: SatArc, result: RHResult, assessment: ArcAssessment) -> "ArcRecord":
        """Assemble a record from an arc, its retrieval result and its QC decision."""
        return cls(
            station=station_id, year=year, doy=doy, mjd=arc.mjd, prn=arc.prn,
            constellation=arc.constellation, signal=arc.signal, arc_id=arc.arc_id,
            direction=arc.direction, sector=arc.sector, az=arc.az_mean,
            el_min=arc.el_min, el_max=arc.el_max, n_points=arc.n_points,
            rh=result.rh, amplitude=result.amplitude, p2n=result.p2n,
            refl_lat=result.refl_lat, refl_lon=result.refl_lon, refl_height=result.refl_height,
            orbit_source=orbit_source, accepted=assessment.accepted,
            failed_rules=",".join(assessment.failed_rules), rule_values=assessment.rule_values_json(),
        )


RECORD_COLUMNS: list[str] = [f.name for f in fields(ArcRecord)]

# --- Output column sets (subsets of ArcRecord fields) ---------------------
# Accepted-only CSV: one row per accepted arc.
ACCEPTED_COLUMNS: list[str] = [
    "year", "doy", "mjd", "prn", "constellation", "signal",
    "az", "el_min", "el_max", "rh", "amplitude", "p2n",
    "refl_lat", "refl_lon", "refl_height",
]

# All-arcs CSV: fixed part. Per-rule P/F columns are appended at write time
# (from rule_values), so adding a rule in qc_rules.py needs no change here.
ALL_ARCS_COLUMNS: list[str] = [
    "year", "doy", "mjd", "prn", "constellation", "signal",
    "az", "el_min", "el_max", "rh", "amplitude", "p2n", "accepted",
]

_missing = set(ACCEPTED_COLUMNS + ALL_ARCS_COLUMNS) - set(RECORD_COLUMNS)
if _missing:
    raise ValueError(f"output columns not in ArcRecord: {sorted(_missing)}")