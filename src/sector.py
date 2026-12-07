"""Azimuth sectors: the user's definition of 'water' for this station."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Sector:
    """Azimuth window (deg, clockwise from north); wraps through north if az_max < az_min."""

    name: str
    az_min: float
    az_max: float

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("sector name must not be empty")
        for value in (self.az_min, self.az_max):
            if not 0.0 <= value <= 360.0:
                raise ValueError(f"sector azimuth must be within 0..360 deg, got {value}")

    def contains(self, az: np.ndarray) -> np.ndarray:
        """Boolean mask: which azimuths (deg) lie inside this sector."""
        width = self.az_max - self.az_min
        if width < 0:
            width += 360.0
        return ((np.asarray(az, dtype=float) - self.az_min) % 360.0) <= width

    @classmethod
    def from_list(cls, items: list[dict]) -> list["Sector"]:
        """Build sectors from the JSON config list."""
        return [cls(str(d["name"]), float(d["az_min"]), float(d["az_max"])) for d in items]

    @staticmethod
    def find(sectors: list["Sector"], az: np.ndarray) -> str | None:
        """Name of the first sector containing every azimuth, or None."""
        for sector in sectors:
            if sector.contains(az).all():
                return sector.name
        return None
