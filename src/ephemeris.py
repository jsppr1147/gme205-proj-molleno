"""Satellite orbit sources. `Broadcast` parses RINEX nav files (GPS, Galileo).

Add a precise-orbit source (SP3) by subclassing `Ephemeris`; the rest of the
pipeline only calls `sat_ecef` and records `source` with every result.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .constants import C_LIGHT, OMEGA_E, SECONDS_PER_WEEK

MU = {"G": 3.986005e14, "E": 3.986004418e14}   # GM per constellation (m^3/s^2)
MAX_AGE_S = 4 * 3600.0                         # reject records further than this from toe

@dataclass(frozen=True)
class BroadcastRecord:
    """One Keplerian broadcast ephemeris record."""

    sat: str
    toe_gps: float      # time of ephemeris, seconds since GPS epoch
    toe_sow: float      # time of ephemeris, seconds of GPS week
    sqrt_a: float
    ecc: float
    i0: float
    omega0: float
    omega: float
    m0: float
    delta_n: float
    idot: float
    omega_dot: float
    cuc: float
    cus: float
    crc: float
    crs: float
    cic: float
    cis: float

class Ephemeris:
    """Abstract orbit source."""

    source: str = "unknown"

    @abstractmethod
    def satellites(self) -> list[str]:
        """Satellite ids available, e.g. ['G05', 'E11']."""

    @abstractmethod
    def sat_ecef(self, sat: str, t_gps: np.ndarray, rx_ecef: np.ndarray) -> np.ndarray:
        """ECEF position (n, 3) at receive times `t_gps` (s since GPS epoch); NaN if unavailable."""

def _num(field: str) -> float:
    s = field.strip().replace("D", "E").replace("d", "e")
    return float(s) if s else 0.0

def parse_nav(path: str | Path) -> list[BroadcastRecord]:
    """Parse a RINEX 2.x / 3.x navigation file; keeps healthy GPS and Galileo records."""
    path = Path(path)
    lines = path.read_text(errors="replace").splitlines()
    version = float(lines[0][:9])
    start = next(i for i, ln in enumerate(lines) if "END OF HEADER" in ln) + 1
    suffix = path.suffix.lower()
    default_sys = "E" if (suffix.endswith("l") or suffix == ".lnav") else "G"

    records: list[BroadcastRecord] = []
    i = start
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if version >= 3.0:
            sys_ = line[0]
            sat = f"{sys_}{int(line[1:3]):02d}"
            nlines, offset = (4 if sys_ in "RS" else 8), 4
        else:
            sys_ = default_sys
            sat = f"{sys_}{int(line[0:2]):02d}"
            nlines, offset = 8, 3
        block = [ln.ljust(80) for ln in lines[i:i + nlines]]
        i += nlines
        if sys_ not in MU or len(block) < nlines:
            continue
        v = [[_num(b[offset + 19 * k: offset + 19 * (k + 1)]) for k in range(4)] for b in block[1:]]
        health, sqrt_a = v[5][1], v[1][3]
        if health != 0 or sqrt_a == 0.0:
            continue
        toe_sow, week = v[2][0], v[4][2]
        records.append(BroadcastRecord(
            sat=sat, toe_gps=week * SECONDS_PER_WEEK + toe_sow, toe_sow=toe_sow,
            sqrt_a=sqrt_a, ecc=v[1][1], i0=v[3][0], omega0=v[2][2], omega=v[3][2], m0=v[0][3],
            delta_n=v[0][2], idot=v[4][0], omega_dot=v[3][3],
            cuc=v[1][0], cus=v[1][2], crc=v[3][1], crs=v[0][1], cic=v[2][1], cis=v[2][3],
        ))
    return records

def header_system(path: str | Path) -> str:
    """Satellite-system letter in a RINEX 3 nav header ('M' = mixed, 'G', 'E', ...)."""
    first = Path(path).read_text(errors="replace").splitlines()[0]
    return first[40:41].strip()

class Broadcast(Ephemeris):
    """Satellite positions from broadcast Keplerian elements (ICD-GPS-200 algorithm)."""

    source = "broadcast"

    def __init__(self, records: list[BroadcastRecord]):
        self._recs: dict[str, list[BroadcastRecord]] = {}
        for r in sorted(records, key=lambda r: r.toe_gps):
            self._recs.setdefault(r.sat, []).append(r)
        self._toe = {s: np.array([r.toe_gps for r in rs]) for s, rs in self._recs.items()}

    @classmethod
    def from_files(cls, paths: list[str | Path]) -> "Broadcast":
        records: list[BroadcastRecord] = []
        for p in paths:
            records.extend(parse_nav(p))
        if not records:
            raise ValueError("No usable broadcast ephemeris records found.")
        return cls(records)

    def satellites(self) -> list[str]:
        return sorted(self._recs)

    @staticmethod
    def _kepler(r: BroadcastRecord, t: np.ndarray) -> np.ndarray:
        """ECEF position at GPS time t (s since epoch) in the frame of time t."""
        mu = MU[r.sat[0]]
        tk = t - r.toe_gps
        a = r.sqrt_a ** 2
        n = np.sqrt(mu / a ** 3) + r.delta_n
        m = r.m0 + n * tk
        ea = m.copy()
        for _ in range(12):
            ea = m + r.ecc * np.sin(ea)
        nu = np.arctan2(np.sqrt(1.0 - r.ecc ** 2) * np.sin(ea), np.cos(ea) - r.ecc)
        phi = nu + r.omega
        s2, c2 = np.sin(2 * phi), np.cos(2 * phi)
        u = phi + r.cus * s2 + r.cuc * c2
        rad = a * (1.0 - r.ecc * np.cos(ea)) + r.crs * s2 + r.crc * c2
        inc = r.i0 + r.cis * s2 + r.cic * c2 + r.idot * tk
        xp, yp = rad * np.cos(u), rad * np.sin(u)
        om = r.omega0 + (r.omega_dot - OMEGA_E) * tk - OMEGA_E * r.toe_sow
        return np.column_stack((
            xp * np.cos(om) - yp * np.cos(inc) * np.sin(om),
            xp * np.sin(om) + yp * np.cos(inc) * np.cos(om),
            yp * np.sin(inc),
        ))

    def sat_ecef(self, sat: str, t_gps: np.ndarray, rx_ecef: np.ndarray) -> np.ndarray:
        t = np.atleast_1d(np.asarray(t_gps, dtype=float))
        if sat not in self._recs:
            return np.full((t.size, 3), np.nan)
        recs, toe = self._recs[sat], self._toe[sat]
        idx = np.abs(t[:, None] - toe[None, :]).argmin(axis=1)
        age = np.abs(t - toe[idx])
        tau = np.full(t.size, 0.075)          # signal travel time, refined below
        rot = np.full((t.size, 3), np.nan)
        for _ in range(3):
            pos = np.empty((t.size, 3))
            for k in np.unique(idx):
                m = idx == k
                pos[m] = self._kepler(recs[k], t[m] - tau[m])
            th = OMEGA_E * tau               # Earth rotation during signal flight (Sagnac)
            rot = np.column_stack((
                pos[:, 0] * np.cos(th) + pos[:, 1] * np.sin(th),
                -pos[:, 0] * np.sin(th) + pos[:, 1] * np.cos(th),
                pos[:, 2],
            ))
            tau = np.linalg.norm(rot - rx_ecef, axis=1) / C_LIGHT
        rot[age > MAX_AGE_S] = np.nan
        return rot
