"""Run the GNSS-IR workflow for one or more days.

Usage:
    python run.py --year 2024 --doy 203 --ndays 1 [--config config.json] [--force]

The runner only wires things together: find files, call the processor, store, report.
"""
from __future__ import annotations

import argparse
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from src.config import Config
from src.ephemeris import Broadcast
from src.pipeline import GnssIRProcessor
from src.report import export_geojson, plot_rh, summary
from src.store import ResultStore, write_tables

ROOT = Path(__file__).resolve().parent


def find_obs(obs_dir: Path, doy: int, yy: int) -> Path | None:
    """RINEX 2 obs file for a day: <name><doy>0.<yy>o"""
    hits = sorted(obs_dir.glob(f"*{doy:03d}0.{yy:02d}[oO]"))
    return hits[0] if hits else None


def find_nav(nav_dir: Path, day: date) -> list[Path]:
    """Nav files of the day plus its neighbours, so epochs near midnight have fresh ephemerides."""
    files: list[Path] = []
    for delta in (-1, 0, 1):
        d = day + timedelta(days=delta)
        files += sorted(nav_dir.glob(f"*{d.timetuple().tm_yday:03d}0.{d.year % 100:02d}[nN]"))
    return files


def write_outputs(results: pd.DataFrame, config: Config, orbit: str) -> None:
    out = config.output_dir
    write_tables(results, out, config.station.station_id)
    text = summary(results)
    (out / "report.txt").write_text(text + "\n")
    plot_rh(results, config.station, out / "rh_timeseries.png")
    plot_rh(results, config.station, out / "rh_timeseries.png", accepted_only=False)
    export_geojson(results, out / "reflection_points.geojson")
    print("\n" + text)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=str(ROOT / "config.json"))
    ap.add_argument("--year", type=int, required=True)
    ap.add_argument("--doy", type=int, required=True, help="first day of year")
    ap.add_argument("--ndays", type=int, default=1)
    ap.add_argument("--orbit", choices=["broadcast"], default="broadcast")
    ap.add_argument("--force", action="store_true", help="rebuild cached SNR tables")
    args = ap.parse_args(argv)

    config = Config.from_json(args.config)
    config.output_dir.mkdir(parents=True, exist_ok=True)
    store = ResultStore(config.output_dir / "daily")

    first = date(args.year, 1, 1) + timedelta(days=args.doy - 1)
    for k in range(args.ndays):
        day = first + timedelta(days=k)
        year, doy = day.year, day.timetuple().tm_yday
        obs = find_obs(config.input_dir / "obs", doy, year % 100)
        nav = find_nav(config.input_dir / "nav", day)
        if obs is None or not nav:
            print(f"{year}-{doy:03d}: missing obs or nav file, skipped")
            continue
        ephemeris = Broadcast.from_files(nav)
        sats = ephemeris.satellites()
        by_sys = {s: sum(x[0] == s for x in sats) for s in sorted({x[0] for x in sats})}
        print(f"{year}-{doy:03d}: nav satellites {by_sys}")
        records = GnssIRProcessor(config, ephemeris).process_day(year, doy, obs, force=args.force)
        store.save_day(config.station.station_id, year, doy, ephemeris.source, records)
        n_ok = sum(r.accepted for r in records)
        print(f"{year}-{doy:03d}: {len(records)} arcs, {n_ok} accepted ({ephemeris.source})")

    results = store.load(config.station.station_id, args.orbit)
    if results.empty:
        print("No results to report.")
        return
    write_outputs(results, config, args.orbit)


if __name__ == "__main__":
    main()
