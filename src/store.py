"""ResultStore: plain-CSV persistence for ArcRecord rows, one file per day and orbit source.

output/daily/<station>_<year>_<doy>_<orbit>.csv  (one row per arc). Re-running a day rewrites
its file, so rows are never duplicated, and the broadcast and precise runs sit side by side.
"""
from __future__ import annotations