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
    pass

class Broadcast(Ephemeris):
    pass