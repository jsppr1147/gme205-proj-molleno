"""RHResult: the outcome of one retrieval. A plain record; it knows nothing about how it was made."""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class RHResult:
    """Retrieval output for one arc. All fields are NaN when the arc could not be processed."""

    rh: float            # reflector height (m)
    amplitude: float     # fringe amplitude (volts/volts)
    p2n: float           # peak-to-noise ratio of the periodogram
    refl_lat: float      # reflection point latitude (deg)
    refl_lon: float      # reflection point longitude (deg)
    refl_height: float   # ellipsoidal height of the reflecting surface (m)

    @classmethod
    def empty(cls) -> "RHResult":
        nan = float("nan")
        return cls(nan, nan, nan, nan, nan, nan)

    @property
    def is_valid(self) -> bool:
        return not math.isnan(self.rh)
