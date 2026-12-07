"""ResultStore: plain-CSV persistence for ArcRecord rows, one file per day and orbit source.

output/daily/<station>_<year>_<doy>_<orbit>.csv  (one row per arc). Re-running a day rewrites
its file, so rows are never duplicated, and the broadcast and precise runs sit side by side.
"""
from __future__ import annotations

from dataclasses import asdict
from pathlib import Path

import pandas as pd

from .records import RECORD_COLUMNS, ArcRecord


class ResultStore:
    """Reads and writes daily result files in one folder."""

    def __init__(self, directory: str | Path):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)

    def _file_for(self, station: str, year: int, doy: int, orbit_source: str) -> Path:
        return self.directory / f"{station}_{year}_{doy:03d}_{orbit_source}.csv"

    def save_day(self, station: str, year: int, doy: int, orbit_source: str,
                 records: list[ArcRecord]) -> Path:
        """Write (or overwrite) one day's file. An empty list writes a header-only file."""
        for r in records:
            if (r.station, r.year, r.doy, r.orbit_source) != (station, year, doy, orbit_source):
                raise ValueError(f"record {r.arc_id} does not belong to {station} {year}-{doy:03d} {orbit_source}")
        path = self._file_for(station, year, doy, orbit_source)
        pd.DataFrame([asdict(r) for r in records], columns=RECORD_COLUMNS).to_csv(path, index=False)
        return path

    def load(self, station: str | None = None, orbit_source: str | None = None) -> pd.DataFrame:
        """All stored rows (optionally for one station and/or orbit source), ordered by time."""
        frames = [pd.read_csv(p) for p in sorted(self.directory.glob("*.csv"))]
        frames = [f for f in frames if not f.empty]
        if not frames:
            return pd.DataFrame(columns=RECORD_COLUMNS)
        df = pd.concat(frames, ignore_index=True)
        if station:
            df = df[df["station"] == station]
        if orbit_source:
            df = df[df["orbit_source"] == orbit_source]
        df = df.copy()
        df["failed_rules"] = df["failed_rules"].fillna("")
        df["sector"] = df["sector"].astype(object).where(df["sector"].notna(), None)
        df["accepted"] = df["accepted"].astype(bool)
        return df.sort_values(["year", "doy", "mjd"]).reset_index(drop=True)


def compare_orbits(df: pd.DataFrame) -> pd.DataFrame:
    """Side-by-side broadcast vs precise RH for arcs present in both runs."""
    b = df[df["orbit_source"] == "broadcast"]
    p = df[df["orbit_source"] == "precise"]
    m = b.merge(p, on=["station", "year", "doy", "arc_id"], suffixes=("_brdc", "_precise"))
    m["rh_diff"] = m["rh_brdc"] - m["rh_precise"]
    return m
