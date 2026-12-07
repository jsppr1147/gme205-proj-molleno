"""RINEX observation reader that streams SNR (S-type observables) only."""
from __future__ import annotations


from datetime import datetime
from math import ceil
from pathlib import Path

import pandas as pd

from .constants import GPS_EPOCH
from .signals import SIGNALS


def read_obs_snr(path: str | Path, wanted: dict[str, list[str]],
                 decimate_s: float | None = None) -> pd.DataFrame:
    """Stream SNR observations from a RINEX 2.x obs file (memory-safe for 1 Hz files).

    Args:
        path: RINEX observation file.
        wanted: constellation letter -> SNR codes to keep, e.g. {"G": ["S1", "S2"], "E": ["S1", "S7"]}.
        decimate_s: keep only epochs within 0.5 s of a multiple of this interval (None = keep all).

    Returns:
        DataFrame with columns t_gps (s since GPS epoch), sat ('G05'), signal ('L1'), snr_db (dB-Hz).
        Receiver time is assumed to be GPS time.
    """
    rows: list[tuple[float, str, str, float]] = []
    obs_types: list[str] = []
    with open(path, errors="replace") as fh:
        for line in fh:
            label = line[60:].strip()
            if label == "RINEX VERSION / TYPE" and not line[:9].strip().startswith("2"):
                raise ValueError("Only RINEX 2.x observation files are supported.")
            if label == "# / TYPES OF OBSERV":
                obs_types += line[6:60].split()
            if label == "END OF HEADER":
                break
        n_lines = ceil(len(obs_types) / 5)

        for line in fh:
            try:
                flag, nsat = int(line[26:29]), int(line[29:32])
            except ValueError:
                continue
            if flag > 1:                      # event record: skip its header lines
                for _ in range(nsat):
                    next(fh, None)
                continue
            yy = int(line[0:3])
            t0 = datetime(yy + (2000 if yy < 80 else 1900), int(line[3:6]), int(line[6:9]),
                          int(line[9:12]), int(line[12:15]))
            t_gps = (t0 - GPS_EPOCH).total_seconds() + float(line[15:26])

            raw = line[32:68].ljust(36)
            while len(raw) < 3 * nsat:        # satellite list continuation lines
                raw += next(fh).rstrip("\n")[32:68].ljust(36)
            sats = [raw[k:k + 3] for k in range(0, 3 * nsat, 3)]

            if decimate_s:
                off = abs(t_gps / decimate_s - round(t_gps / decimate_s)) * decimate_s
                if off > 0.5:                 # epoch not on the decimation grid: skip its data lines
                    for _ in range(nsat * n_lines):
                        next(fh, None)
                    continue

            for s in sats:
                block = [next(fh, "").rstrip("\n").ljust(80) for _ in range(n_lines)]
                sys_ = s[0] if s[0] != " " else "G"
                keep = wanted.get(sys_)
                if not keep:
                    continue
                sat = f"{sys_}{int(s[1:3]):02d}"
                for k, code in enumerate(obs_types):
                    if code not in keep or (sys_, code) not in SIGNALS:
                        continue
                    field = block[k // 5][(k % 5) * 16:(k % 5) * 16 + 14].strip()
                    if field and float(field) > 0.0:
                        rows.append((t_gps, sat, SIGNALS[(sys_, code)][0], float(field)))
    return pd.DataFrame(rows, columns=["t_gps", "sat", "signal", "snr_db"])
