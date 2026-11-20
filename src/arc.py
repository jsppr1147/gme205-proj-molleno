"""SatArc: one satellite pass on one signal. Holds facts only; no QC or retrieval logic."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .constants import GPS_MJD0, SECONDS_PER_DAY
from .signals import CONSTELLATION_NAMES, wavelength


@dataclass(frozen=True, eq=False)
class SatArc:
    """A rising or setting pass inside the elevation window, with per-epoch az/el/SNR.

    Raises ValueError at construction if the arrays are empty or of different lengths.
    """

    arc_id: str
    sat: str                       # e.g. 'G05', 'E11'
    signal: str                    # e.g. 'L1', 'E5b'
    t_gps: np.ndarray              # seconds since GPS epoch
    az: np.ndarray                 # degrees
    el: np.ndarray                 # degrees
    snr_db: np.ndarray             # dB-Hz
    sector: str | None = None      # sector containing every epoch of the arc, else None

    def __post_init__(self) -> None:
        sizes = {self.t_gps.size, self.az.size, self.el.size, self.snr_db.size}
        if len(sizes) != 1 or 0 in sizes:
            raise ValueError(f"arc {self.arc_id}: arrays must be non-empty and equal in length")

    @property
    def constellation(self) -> str:
        return CONSTELLATION_NAMES.get(self.sat[0], self.sat[0])

    @property
    def prn(self) -> int:
        return int(self.sat[1:])

    @property
    def wavelength(self) -> float:
        return wavelength(self.signal)

    @property
    def n_points(self) -> int:
        return int(self.t_gps.size)

    @property
    def az_mean(self) -> float:
        a = np.radians(self.az)
        return float(np.degrees(np.arctan2(np.sin(a).mean(), np.cos(a).mean())) % 360.0)

    @property
    def el_mean(self) -> float:
        return float(self.el.mean())

    @property
    def el_min(self) -> float:
        return float(self.el.min())

    @property
    def el_max(self) -> float:
        return float(self.el.max())

    @property
    def direction(self) -> str:
        return "rising" if self.el[-1] >= self.el[0] else "setting"

    @property
    def mjd(self) -> float:
        return GPS_MJD0 + float(self.t_gps.mean()) / SECONDS_PER_DAY
