# GNSS-IR: From Noise to Water Level

GmE 205 Final Mini-Project, MSc Geomatics Engineering. Jasper B. Molleno.

## 1. Overview and research question

GNSS interferometric reflectometry (GNSS-IR) retrieves the height of a reflecting surface from the signal-to-noise ratio (SNR) a receiver records. Over water, the reflected signal interferes with the direct one, and the frequency of the SNR oscillation gives the **reflector height (RH)**: the vertical distance from the antenna to the water.

**Research question:** can daily reflector heights be produced from the receiver's local *broadcast* navigation file, with transparent rule-based acceptance of each retrieval?

The program turns RINEX 3 observation and mixed navigation files into one RH per satellite arc, applies five explicit quality-control rules, and writes why every arc was accepted or rejected. It is a **classroom prototype**, not an operational service.

Study data: station `lmay` (Bataan), days of year 197-203 of 2024.

## 2. Requirements

- Python 3.10 or later
- Packages: numpy, pandas, scipy, matplotlib (`requirements.txt`)
- Optional: QGIS (or geojson.io) to view `reflection_points.geojson` over imagery
- Input data: RINEX 3.x observation file and mixed (GPS + Galileo) RINEX 3.x navigation file for each day. These are **not included** in the repository. 

## 3. Folder structure and module responsibilities

```
gme205-proj-molleno/
├── run.py                  # command-line runner: find files, process, store, report
├── src/
│   ├── config.py           # typed, validated settings from config.json
│   ├── constants.py        # physical and time constants
│   ├── signals.py          # SNR codes -> signal label and carrier frequency
│   ├── rinex.py            # RINEX 3 observation reader (SNR only)
│   ├── ephemeris.py        # Ephemeris (abstract), Broadcast orbits, nav parser
│   ├── station.py          # station geometry: ECEF, az/el, reflection point
│   ├── arc.py              # SatArc: one satellite pass
│   ├── sector.py           # azimuth sectors ("water")
│   ├── arc_builder.py      # split tracks into arcs, tag sectors
│   ├── retriever.py        # RHRetriever: Lomb-Scargle reflector height
│   ├── result.py           # RHResult
│   ├── qc_rules.py         # five acceptance rules
│   ├── assessment.py       # combine rules into accept/reject with audit trail
│   ├── records.py          # ArcRecord: the output row and column sets
│   ├── store.py            # daily CSV files, accepted/all-arcs tables
│   ├── pipeline.py         # GnssIRProcessor: orchestrates one day
│   └── report.py           # summary, daily table, plots, GeoJSON
├── input/{obs,nav,snr}/    # data (git-ignored); snr/ is a rebuildable cache
├── output/                 # results (displayed: updated)
├── evidence/               # labelled screenshots of key checks
├── config.example.json     # configuration template
└── requirements.txt
```

## 4. Installation and environment setup

```
git clone https://github.com/jsppr1147/gme205-proj-molleno.git
cd gme205-proj-molleno
python -m venv .venv
.venv\Scripts\activate          # Windows;  source .venv/bin/activate on Linux/macOS
python -m pip install -r requirements.txt
```

## 5. Configuration

Copy the template and edit it. `config.json` is git-ignored.

```
copy config.example.json config.json
```

| Section | Key settings |
|---|---|
| `station` | `station_id` (4 characters), `lat`, `lon` (degrees), `height` (antenna ellipsoidal height, m) |
| `paths` | `input` and `output` folders, relative to `config.json` |
| `processing` | `signals` per constellation (e.g. `"G": ["S1","S2"]`), `decimate_s`, `el_min`/`el_max`, `poly_order`, `rh_min`/`rh_max`/`rh_step` (periodogram search grid), `max_gap_s`, `min_points` |
| `sectors` | named azimuth windows, e.g. `{"name": "water", "az_min": 0, "az_max": 160}` |
| `qc` | `min_amplitude`, `min_p2n`, `rh_range` (accepted RH window, m) |

`processing.rh_min/rh_max` is the **search window** of the periodogram; `qc.rh_range` is the **acceptance window** applied afterwards. They are deliberately different. The QC thresholds are project values, not published standards.

## 6. How to run and reproduce

Place the files in `input/obs/` and `input/nav/`, named `<station><doy>0.<yy>o` and `<station><doy>0.<yy>n` (for example `lmay2030.24o` and `lmay2030.24n`). Then, from the project root:

```
python run.py --year 2024 --doy 197 --ndays 7
```

- `--force` rebuilds the cached SNR tables in `input/snr/` (needed the first time, or after changing the navigation files).
- A day without data is skipped with a message.
- Re-running a day overwrites only that day's file; rows are never duplicated.

Optional figure for one arc (best accepted arc by default):

```
python arc_figure.py --year 2024 --doy 203 [--arc G05_L1_00]
```

## 7. Expected outputs, checks and interpretation

| File (in `output/`) | Content |
|---|---|
| `daily/<station>_<year>_<doy>_broadcast.csv` | every column of every arc for one day |
| `accepted.csv` | accepted arcs: year, doy, mjd, prn, constellation, signal, az, el_min, el_max, rh, amplitude, p2n, refl_lat, refl_lon, refl_height |
| `all_arcs.csv` | every arc: the main columns, `accepted` (P/F) and one P/F column per rule |
| `daily_summary.csv` | per day: arcs, accepted, hours_covered, rh_min, rh_median, rh_max |
| `rh_accepted.png`, `rh_timeseries.png` | RH time series (accepted only; accepted and rejected) |
| `reflection_points.geojson` | reflection points, EPSG:4326 |
| `report.txt` | accepted/rejected counts, failed-rule counts, per-day totals |

How to read them:

- RH is the distance from the antenna to the water, so **higher water means smaller RH**; the plots invert the axis. Water height (ellipsoidal) = antenna height - RH.
- A low accepted share is expected: most arcs point outside the water sector (see `InSectorRule` in `report.txt`).
- `accepted.csv` and `all_arcs.csv` are written from the same table that is plotted, so every plotted point can be found in the CSV.

Checks you can repeat:

- **Missing day:** `python run.py --year 2024 --doy 210` prints `missing obs or nav file, skipped`.
- **Repeat run:** hash `output/accepted.csv` (`Get-FileHash` on Windows, `sha256sum` on Linux), run again, and hash again; the values should match.
- **Footprints:** open `reflection_points.geojson` in QGIS over imagery; accepted points should lie over water.

## 8. Known limitations, troubleshooting and attribution

**Limitations**

- One station and one week; no comparison with a tide gauge, so accuracy is not established.
- Only broadcast orbits are implemented (precise orbits would be a new `Ephemeris` subclass).
- No refraction correction and no correction for water that moves during an arc (RH-rate).
- The water sector, thresholds, polynomial order and elevation window are project choices that have not been tuned.
- The daily median RH is not a daily mean water level, because RH varies with the tide within a day.

**Troubleshooting**

| Symptom | Cause and fix |
|---|---|
| `ModuleNotFoundError: No module named 'src'` | Run commands from the project root, not from inside `src/` |
| `missing obs or nav file, skipped` | Check the file names and the day of year |
| A constellation is missing from the results | Stale SNR cache: re-run with `--force`; check that the navigation file contains that constellation |
| Configuration error at start-up | The message names the invalid value in `config.json` |

**Attribution**

Method follows Roesler and Larson (2018) and Larson et al. (2013): reflector height from a Lomb-Scargle periodogram of detrended SNR in sin(elevation). Orbit computation follows the broadcast-ephemeris algorithm of the GPS and Galileo interface specifications. Data were converted from u-blox UBX with RTKLIB (demo5, `RTKCONV`). Full references are in the technical report. Also, AI-coding assistance was used to complete this skeletal project.

- Roesler, C., & Larson, K. M. (2018). Software tools for GNSS interferometric reflectometry (GNSS-IR). *GPS Solutions*, 22, 80.
- Larson, K. M., Ray, R. D., Nievinski, F. G., & Freymueller, J. T. (2013). The accidental tide gauge: a GPS reflection case study from Kachemak Bay, Alaska. *IEEE Geoscience and Remote Sensing Letters*, 10(5), 1200-1204.

## Development log 
1. Created a constants.py for storing the constants needed for calculations like GPS time, speed of light, earth rotation speed.
2. Created signals.py for storing the GNSS signal definition (it uses the constant of lightspeed for computation of wavelengths).
3. Created arc.py for storing the satellite arc properties. (there are no qc and methods inside) imports #1 and #2 for these script.
4. Created qc_rules for setting a policy like a blue print which each reflector height retrieval should pass before getting marked as accepted. Implements 5 rules. Thresholds live here (and in config).
5. Created assessment.py for combining the rule outcomes with a trail for checking what rules i passed or failed.
6. Created result.py for simply showing the outcome. simple plain record. 
7. Updated ephemeris.py
8. Added sector.py for sector identification, like which sector is which (if land, water or not the AOI)
9. Updated arc_builder.py, added methods for creating satellite arc for processing.
10. Updated config.py for loading the settings before processing.
11. Pipeline.py simply process the one day of arc. 
12. Updated, records.py which contains the contract between the processing and storage for reporting. 
13. added report.py for the plot and summary
14. Added rinex.py for parsing rinex files
15. added station.py for station id and position of the site and converting of this to az/el for the gnssir computation
16. added store.py and run.py for tables and complete running for multiple days.
17. Updated records.py to create subset for columns accepted and rejected.
18. Updated run.py for the navigation parsing
19. Added header check for navigation files in ephemeris.py
20. Updated ephemeris on navigation file tracking and some changes on output file name.
21. MajorUpdate on rinex.py and signals.py for processing only rinex 3 files.(old version is for rinex2s)
22. MinorUpdate on plotting.
23. README update for submission
24. Created evidence folder results