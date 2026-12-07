"""Station object plus WGS84 / local-horizon (ENU) geometry.

The Station owns everything that depends only on where the antenna is: converting
satellite positions to az/el and placing a reflection point on the ground.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

WGS84_A = 6378137.0
WGS84_F = 1.0 / 298.257223563
WGS84_E2 = WGS84_F * (2.0 - WGS84_F)


def geodetic_to_ecef(lat_deg: float, lon_deg: float, height: float) -> np.ndarray:
    """Convert geodetic lat/lon (deg) and ellipsoidal height (m) to ECEF XYZ (m)."""
    lat, lon = np.radians(lat_deg), np.radians(lon_deg)
    n = WGS84_A / np.sqrt(1.0 - WGS84_E2 * np.sin(lat) ** 2)
    return np.array([
        (n + height) * np.cos(lat) * np.cos(lon),
        (n + height) * np.cos(lat) * np.sin(lon),
        (n * (1.0 - WGS84_E2) + height) * np.sin(lat),
    ])


def ecef_to_geodetic(xyz: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Convert ECEF (..., 3) to (lat_deg, lon_deg, height_m) by fixed-point iteration."""
    xyz = np.asarray(xyz, dtype=float)
    x, y, z = xyz[..., 0], xyz[..., 1], xyz[..., 2]
    lon = np.arctan2(y, x)
    p = np.hypot(x, y)
    lat = np.arctan2(z, p * (1.0 - WGS84_E2))
    for _ in range(8):
        n = WGS84_A / np.sqrt(1.0 - WGS84_E2 * np.sin(lat) ** 2)
        h = p / np.cos(lat) - n
        lat = np.arctan2(z, p * (1.0 - WGS84_E2 * n / (n + h)))
    n = WGS84_A / np.sqrt(1.0 - WGS84_E2 * np.sin(lat) ** 2)
    h = p / np.cos(lat) - n
    return np.degrees(lat), np.degrees(lon), h


@dataclass(frozen=True)
class Station:
    """GNSS-IR station: id and geodetic position of the antenna phase centre.

    Raises ValueError at construction if the position is not a valid geodetic position.
    """

    station_id: str
    lat: float      # degrees
    lon: float      # degrees
    height: float   # ellipsoidal height of the antenna (m)

    def __post_init__(self) -> None:
        if not self.station_id:
            raise ValueError("station_id must not be empty")
        if not -90.0 <= self.lat <= 90.0:
            raise ValueError(f"latitude out of range: {self.lat}")
        if not -180.0 <= self.lon <= 180.0:
            raise ValueError(f"longitude out of range: {self.lon}")
        if not math.isfinite(self.height):
            raise ValueError("height must be finite")

    @classmethod
    def from_dict(cls, d: dict) -> "Station":
        return cls(str(d["station_id"]), float(d["lat"]), float(d["lon"]), float(d["height"]))

    @property
    def ecef(self) -> np.ndarray:
        return geodetic_to_ecef(self.lat, self.lon, self.height)

    def enu_matrix(self) -> np.ndarray:
        """Rotation matrix taking ECEF differences to local east/north/up."""
        lat, lon = np.radians(self.lat), np.radians(self.lon)
        sl, cl, so, co = np.sin(lat), np.cos(lat), np.sin(lon), np.cos(lon)
        return np.array([
            [-so, co, 0.0],
            [-sl * co, -sl * so, cl],
            [cl * co, cl * so, sl],
        ])

    def az_el(self, sat_ecef: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Azimuth (deg, from north, clockwise) and elevation (deg) of satellites (n, 3)."""
        d = np.asarray(sat_ecef, dtype=float) - self.ecef
        enu = d @ self.enu_matrix().T
        rng = np.linalg.norm(enu, axis=-1)
        az = np.degrees(np.arctan2(enu[..., 0], enu[..., 1])) % 360.0
        el = np.degrees(np.arcsin(enu[..., 2] / rng))
        return az, el

    def enu_to_geodetic(self, e: float, n: float, u: float) -> tuple[float, float, float]:
        """Geodetic position of a point at local (e, n, u) metres from the antenna."""
        ecef = self.ecef + np.array([e, n, u]) @ self.enu_matrix()
        lat, lon, h = ecef_to_geodetic(ecef)
        return float(lat), float(lon), float(h)

    def reflection_point(self, az_deg: float, el_deg: float, rh: float) -> tuple[float, float, float]:
        """Reflection point on a horizontal surface `rh` metres below the antenna.

        The ray reflects at horizontal distance rh / tan(el) from the antenna, along azimuth `az_deg`.
        Returns (lat_deg, lon_deg, ellipsoidal_height_m) of the reflecting surface.
        """
        if not 0.0 < el_deg < 90.0:
            raise ValueError(f"elevation must be in (0, 90) deg, got {el_deg}")
        if rh <= 0.0:
            raise ValueError(f"reflector height must be positive, got {rh}")
        dist = rh / math.tan(math.radians(el_deg))
        az = math.radians(az_deg)
        return self.enu_to_geodetic(dist * math.sin(az), dist * math.cos(az), -rh)
