"""Typed, validated configuration loaded from config.json.

Settings are explicit objects (not loose dicts) so a typo or an impossible value
fails at start-up instead of deep inside the processing.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, fields
from pathlib import Path

from .sector import Sector
from .signals import SIGNALS
from .station import Station

@dataclass(frozen=True)
class ProcessingParams:
    """Parameters of SNR extraction, arc building and RH retrieval."""

    signals: dict[str, list[str]]       # constellation letter -> SNR codes, e.g. {"G": ["S1"]}
    rh_min: float                       # search window for the periodogram (m)
    rh_max: float
    el_min: float = 5.0
    el_max: float = 25.0
    poly_order: int = 3
    rh_step: float = 0.005
    max_gap_s: float = 120.0
    min_points: int = 30
    decimate_s: float | None = None     # keep one epoch per this many seconds (None = all)

    def __post_init__(self) -> None:
        if not self.signals:
            raise ValueError("processing.signals must list at least one constellation")
        for system, codes in self.signals.items():
            for code in codes:
                if (system, code) not in SIGNALS:
                    raise ValueError(f"unsupported signal {system}/{code}; known: {sorted(SIGNALS)}")
        if not 0.0 <= self.el_min < self.el_max <= 90.0:
            raise ValueError("need 0 <= el_min < el_max <= 90")
        if not 0.0 < self.rh_min < self.rh_max:
            raise ValueError("need 0 < rh_min < rh_max")
        if self.rh_step <= 0.0 or self.poly_order < 1 or self.min_points <= self.poly_order + 1:
            raise ValueError("rh_step > 0, poly_order >= 1 and min_points > poly_order + 1 are required")

    @classmethod
    def from_dict(cls, d: dict) -> "ProcessingParams":
        known = {f.name for f in fields(cls)}
        unknown = {k for k in d if k not in known and not k.startswith("_")}
        if unknown:
            raise ValueError(f"unknown processing keys: {sorted(unknown)}")
        return cls(**{k: v for k, v in d.items() if k in known})


@dataclass(frozen=True)
class QCParams:
    """Thresholds for the accept/reject rules."""

    min_amplitude: float
    min_p2n: float
    rh_min: float
    rh_max: float

    @classmethod
    def from_dict(cls, d: dict) -> "QCParams":
        lo, hi = d["rh_range"]
        return cls(float(d["min_amplitude"]), float(d["min_p2n"]), float(lo), float(hi))


@dataclass(frozen=True)
class Config:
    """Everything a run needs: station, folders, processing, sectors, QC thresholds."""

    station: Station
    input_dir: Path
    output_dir: Path
    processing: ProcessingParams
    sectors: list[Sector]
    qc: QCParams

    @classmethod
    def from_json(cls, path: str | Path) -> "Config":
        """Load a config file; relative folders resolve against the file's own folder."""
        path = Path(path).resolve()
        d = json.loads(path.read_text())
        folders = d.get("paths", {})
        sectors = Sector.from_list(d["sectors"])
        if not sectors:
            raise ValueError("at least one sector is required")
        return cls(
            station=Station.from_dict(d["station"]),
            input_dir=path.parent / folders.get("input", "input"),
            output_dir=path.parent / folders.get("output", "output"),
            processing=ProcessingParams.from_dict(d["processing"]),
            sectors=sectors,
            qc=QCParams.from_dict(d["qc"]),
        )
