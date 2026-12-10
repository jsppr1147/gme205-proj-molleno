"""Outputs: acceptance summary, RH / water-height plot, reflection-point GeoJSON."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from .station import Station  # noqa: E402


def summary(df: pd.DataFrame) -> str:
    """Plain-text acceptance/rejection report."""
    if df.empty:
        return "No arcs processed."
    out = []
    for orbit, g in df.groupby("orbit_source"):
        n, acc = len(g), int(g["accepted"].sum())
        out.append(f"Orbit source: {orbit}")
        out.append(f"  arcs: {n}   accepted: {acc} ({100 * acc / n:.1f}%)   rejected: {n - acc}")
        rules = g.loc[~g["accepted"], "failed_rules"].str.split(",").explode()
        counts = rules[rules != ""].value_counts()
        if not counts.empty:
            out.append("  failed rules (an arc can fail several):")
            out += [f"    {name}: {cnt}" for name, cnt in counts.items()]
        out.append("  per day (accepted / total):")
        per_day = g.groupby(["year", "doy"])["accepted"].agg(["sum", "count"])
        out += [f"    {y}-{d:03d}: {int(r['sum'])} / {int(r['count'])}" for (y, d), r in per_day.iterrows()]
        acc_g = g[g["accepted"]]
        if not acc_g.empty:
            out.append(f"  accepted RH: mean {acc_g['rh'].mean():.3f} m, std {acc_g['rh'].std():.3f} m")
    return "\n".join(out)


def plot_rh(df: pd.DataFrame, station: Station, path: Path, accepted_only: bool = True) -> None:
    """RH vs time (axis inverted so higher water plots up); right axis = ellipsoidal water height."""
    fig, ax = plt.subplots(figsize=(11, 4.5))
    t = pd.to_datetime(df["mjd"], unit="D", origin="1858-11-17")
    ok = df["accepted"]
    if not accepted_only:
        ax.scatter(t[~ok], df.loc[~ok, "rh"], s=8, c="lightgrey", label="rejected")
    ax.scatter(t[ok], df.loc[ok, "rh"], s=10, c="tab:blue", label="accepted")
    ax.invert_yaxis()
    ax.set_ylabel("Reflector height RH (m)")
    ax.set_xlabel("Time (GPS)")
    ax.secondary_yaxis("right", functions=(lambda r: station.height - r, lambda w: station.height - w)
                       ).set_ylabel("Water height = antenna height - RH (m, ellipsoidal)")
    ax.legend(loc="upper right")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def export_geojson(df: pd.DataFrame, path: Path) -> None:
    """Reflection points as GeoJSON for overlay on imagery in QGIS / geojson.io."""
    feats = []
    for r in df.dropna(subset=["refl_lat", "refl_lon"]).itertuples():
        feats.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [r.refl_lon, r.refl_lat]},
            "properties": {"arc_id": r.arc_id, "doy": r.doy, "sector": r.sector, "rh": round(r.rh, 3),
                           "accepted": bool(r.accepted), "failed_rules": r.failed_rules},
        })
    path.write_text(json.dumps({"type": "FeatureCollection", "features": feats}))
