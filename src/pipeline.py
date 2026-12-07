"""GnssIRProcessor: the orchestrator. It coordinates; the domain objects do the thinking.

obs file + Ephemeris -> SNR table -> ArcBuilder -> RHRetriever -> ArcAssessor -> ArcRecord rows.
It holds no physics and no QC thresholds, only the order of the steps and the SNR file cache.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .arc_builder import ArcBuilder
from .assessment import ArcAssessor
from .config import Config
from .ephemeris import Ephemeris
from .qc_rules import build_rules
from .records import ArcRecord
from .retriever import RHRetriever
from .rinex import read_obs_snr

SNR_COLUMNS = ["t_gps", "sat", "signal", "snr_db", "az", "el"]


class GnssIRProcessor:
    """Processes one day of observations with one orbit source."""

    def __init__(self, config: Config, ephemeris: Ephemeris):
        self.config = config
        self.ephemeris = ephemeris
        self._builder = ArcBuilder(config.sectors, config.processing.max_gap_s)
        self._retriever = RHRetriever(config.processing)
        self._assessor = ArcAssessor(build_rules(config.qc, config.processing.min_points))

    def snr_table(self, obs_path: Path) -> pd.DataFrame:
        """Read SNR and attach az/el (from this orbit source), keeping the elevation window."""
        station, proc = self.config.station, self.config.processing
        raw = read_obs_snr(obs_path, proc.signals, proc.decimate_s)
        frames = []
        for sat, group in raw.groupby("sat"):
            times = np.sort(group["t_gps"].unique())
            az, el = station.az_el(self.ephemeris.sat_ecef(sat, times, station.ecef))
            pos = pd.DataFrame({"t_gps": times, "az": az, "el": el})
            merged = group.merge(pos, on="t_gps")
            frames.append(merged[(merged["el"] >= proc.el_min) & (merged["el"] <= proc.el_max)])
        if not frames:
            return pd.DataFrame(columns=SNR_COLUMNS)
        table = pd.concat(frames, ignore_index=True)[SNR_COLUMNS]
        return table.sort_values(["sat", "signal", "t_gps"])

    def _cache_tag(self) -> str:
        """Short fingerprint of the settings that change the SNR table, so stale caches are never reused."""
        p, st = self.config.processing, self.config.station
        key = json.dumps([p.signals, p.decimate_s, p.el_min, p.el_max, st.lat, st.lon, st.height],
                         sort_keys=True)
        return hashlib.md5(key.encode()).hexdigest()[:8]

    def _snr_for_day(self, year: int, doy: int, obs_path: Path, force: bool) -> pd.DataFrame:
        """Explicit cache step: reuse input/snr/<...>.csv unless `force` is set."""
        snr_dir = self.config.input_dir / "snr"
        snr_dir.mkdir(parents=True, exist_ok=True)
        cache = snr_dir / (f"{self.config.station.station_id}_{year}_{doy:03d}_"
                           f"{self.ephemeris.source}_{self._cache_tag()}.csv")
        if cache.exists() and not force:
            return pd.read_csv(cache)
        table = self.snr_table(obs_path)
        table.to_csv(cache, index=False)
        return table

    def process_day(self, year: int, doy: int, obs_path: Path, force: bool = False) -> list[ArcRecord]:
        """Run the full chain for one day and return one record per arc."""
        snr = self._snr_for_day(year, doy, obs_path, force)
        station_id = self.config.station.station_id
        records = []
        for arc in self._builder.build(snr):
            result = self._retriever.retrieve(arc, self.config.station)
            assessment = self._assessor.assess(arc, result)
            records.append(ArcRecord.from_parts(
                station_id, year, doy, self.ephemeris.source, arc, result, assessment))
        return records
