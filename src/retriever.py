"""Retrievers: algorithms that turn a SatArc into a geophysical result.

`RHRetriever` estimates reflector height. A future retriever (e.g. SNR phase for soil
moisture) subclasses `Retriever` without touching arcs, QC or storage.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

import numpy as np
from scipy.signal import lombscargle

from .arc import SatArc
from .config import ProcessingParams
from .result import RHResult
from .station import Station


class Retriever(ABC):
    """Common interface for arc -> result algorithms."""

    @abstractmethod
    def retrieve(self, arc: SatArc, station: Station) -> object:
        ...


class RHRetriever(Retriever):
    """Reflector height by Lomb-Scargle periodogram in the sin(elevation) domain.

    SNR (dB-Hz) -> volts/volts, polynomial detrend in sin(e), periodogram over x = sin(e)
    on an RH grid (f = 2 RH / lambda), peak = RH. Peak-to-noise is the peak power over the
    mean power of the whole RH grid. The grid is built once per retriever, not per arc.
    """

    def __init__(self, params: ProcessingParams):
        self.params = params
        self._grid = np.arange(params.rh_min, params.rh_max + params.rh_step / 2.0, params.rh_step)

    @staticmethod
    def _detrend(x: np.ndarray, volts: np.ndarray, order: int) -> np.ndarray:
        """Remove the direct-signal trend and the mean, leaving the interference fringe."""
        residual = volts - np.polyval(np.polyfit(x, volts, order), x)
        return residual - residual.mean()

    def retrieve(self, arc: SatArc, station: Station) -> RHResult:
        p = self.params
        if arc.n_points < p.min_points:
            return RHResult.empty()

        x = np.sin(np.radians(arc.el))
        fringe = self._detrend(x, 10.0 ** (arc.snr_db / 20.0), p.poly_order)

        # Map candidate reflector heights (RH) to angular frequencies `omega` (rad per unit sin(el)).
        # Since spatial frequency f = 2 * RH / lambda, angular frequency omega = 2 * pi * f.
        omega = 2.0 * np.pi * (2.0 * self._grid / arc.wavelength)   # angular frequency in x
        power = lombscargle(np.ascontiguousarray(x), np.ascontiguousarray(fringe), omega)
        k = int(np.argmax(power))
        rh = float(self._grid[k])
        p2n = float(power[k] / power.mean())

        # Fit a sinusoid (A*sin(omega_k*x) + B*cos(omega_k*x)) at the winning frequency `omega[k]`
        # via linear least squares to recover the true physical fringe amplitude sqrt(A^2 + B^2) in V/V.
        design = np.column_stack((np.sin(omega[k] * x), np.cos(omega[k] * x)))
        ab, *_ = np.linalg.lstsq(design, fringe, rcond=None)
        amplitude = float(np.hypot(ab[0], ab[1]))

        lat, lon, height = station.reflection_point(arc.az_mean, arc.el_mean, rh)
        return RHResult(rh, amplitude, p2n, lat, lon, height)
