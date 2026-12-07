"""ArcBuilder: turns an SNR table into SatArc objects (segmentation + sector assignment)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .arc import SatArc
from .sector import Sector

class ArcBuilder:
    """Groups SNR samples (t_gps, sat, signal, az, el, snr_db) into rising/setting arcs.

    An arc breaks on a time gap larger than `max_gap_s` and at an interior elevation
    peak (a low pass that rises then sets inside the elevation window).
    """

    def __init__(self, sectors: list[Sector], max_gap_s: float = 120.0):
        self.sectors = list(sectors)
        self.max_gap_s = max_gap_s

    @staticmethod
    def _split_at_peak(el: np.ndarray, idx: np.ndarray) -> list[np.ndarray]:
        if idx.size < 3:
            return [idx]
        seg = el[idx]
        k = int(seg.argmax())
        if 0 < k < idx.size - 1 and seg[k] - max(seg[0], seg[-1]) > 1.0:
            return [idx[:k + 1], idx[k + 1:]]
        return [idx]

    def build(self, snr: pd.DataFrame) -> list[SatArc]:
        arcs: list[SatArc] = []
        for (sat, signal), group in snr.groupby(["sat", "signal"]):
            group = group.sort_values("t_gps")
            t, az, el, s = (group[c].to_numpy(float) for c in ("t_gps", "az", "el", "snr_db"))
            breaks = np.flatnonzero(np.diff(t) > self.max_gap_s) + 1
            n = 0
            for segment in np.split(np.arange(t.size), breaks):
                for part in self._split_at_peak(el, segment):
                    if part.size == 0:
                        continue
                    arcs.append(SatArc(
                        arc_id=f"{sat}_{signal}_{n:02d}", sat=sat, signal=signal,
                        t_gps=t[part], az=az[part], el=el[part], snr_db=s[part],
                        sector=Sector.find(self.sectors, az[part]),
                    ))
                    n += 1
        return arcs
