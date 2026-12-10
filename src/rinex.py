"""RINEX 3.x observation reader that streams SNR (S-type observables) only."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pandas as pd

from .constants import GPS_EPOCH
from .signals import SIGNALS, TRACKING_PRIORITY


def _select_columns(obs_types: dict[str, list[str]],
                    wanted: dict[str, list[str]]) -> dict[str, list[tuple[int, str]]]:
    """Per system, pick ONE observation column per wanted band: {sys: [(column, signal label)]}."""
    picks: dict[str, list[tuple[int, str]]] = {}
    for sys_, bands in wanted.items():
        types = obs_types.get(sys_, [])
        chosen: list[tuple[int, str]] = []
        for band in bands:
            order = TRACKING_PRIORITY.get((sys_, band), "")
            candidates = []
            for k, code in enumerate(types):
                if len(code) == 3 and code[:2] == band:
                    rank = order.index(code[2]) if code[2] in order else len(order)
                    candidates.append((rank, k))
            if candidates:
                _, k = min(candidates)
                chosen.append((k, SIGNALS[(sys_, band)][0]))
        picks[sys_] = chosen
    return picks


def read_obs_snr(path: str | Path, wanted: dict[str, list[str]],
                 decimate_s: float | None = None) -> pd.DataFrame:
    """Stream SNR observations from a RINEX 3.x obs file (memory-safe for 1 Hz files).

    Args:
        path: RINEX 3 observation file (mixed or single system).
        wanted: constellation letter -> SNR band codes, e.g. {"G": ["S1", "S2"], "E": ["S1", "S7"]}.
            For each band the best available tracking code (S1C, S2L, ...) is used.
        decimate_s: keep only epochs within 0.5 s of a multiple of this interval (None = keep all).

    Returns:
        DataFrame with columns t_gps (s since GPS epoch), sat ('G05'), signal ('L1'), snr_db (dB-Hz).
        Epoch times are taken as GPS time (GPS or GAL time system in the header).
    """
    rows: list[tuple[float, str, str, float]] = []
    obs_types: dict[str, list[str]] = {}
    current: str | None = None
    time_system = ""
    with open(path, errors="replace") as fh:
        for line in fh:
            label = line[60:].strip()
            if label == "RINEX VERSION / TYPE" and not line[:9].strip().startswith("3"):
                raise ValueError("Only RINEX 3.x observation files are supported.")
            if label == "SYS / # / OBS TYPES":
                if line[0] != " ":                 # first line of a system; others continue it
                    current = line[0]
                    obs_types[current] = []
                if current is not None:
                    obs_types[current] += line[7:60].split()
            if label == "TIME OF FIRST OBS":
                time_system = line[48:51].strip()
            if label == "END OF HEADER":
                break
        if time_system not in ("", "GPS", "GAL"):
            raise ValueError(f"Unsupported time system '{time_system}' (expected GPS).")
        picks = _select_columns(obs_types, wanted)

        for line in fh:
            if not line.startswith(">"):
                continue
            try:
                flag, nsat = int(line[31]), int(line[32:35])
            except ValueError:
                continue
            if 2 <= flag <= 5:                    # event record: skip its header lines
                for _ in range(nsat):
                    next(fh, None)
                continue
            t0 = datetime(int(line[2:6]), int(line[7:9]), int(line[10:12]),
                          int(line[13:15]), int(line[16:18]))
            t_gps = (t0 - GPS_EPOCH).total_seconds() + float(line[18:29])

            if decimate_s:
                off = abs(t_gps / decimate_s - round(t_gps / decimate_s)) * decimate_s
                if off > 0.5:                     # epoch not on the decimation grid
                    for _ in range(nsat):
                        next(fh, None)
                    continue

            for _ in range(nsat):                 # one data line per satellite
                data = next(fh, "")
                sys_ = data[:1]
                columns = picks.get(sys_)
                if not columns:
                    continue
                sat = f"{sys_}{int(data[1:3]):02d}"
                for k, signal in columns:
                    field = data[3 + 16 * k: 3 + 16 * k + 14].strip()
                    if field and float(field) > 0.0:
                        rows.append((t_gps, sat, signal, float(field)))
    return pd.DataFrame(rows, columns=["t_gps", "sat", "signal", "snr_db"])