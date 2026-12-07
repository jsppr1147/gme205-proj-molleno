"""GnssIRProcessor: the orchestrator. It coordinates; the domain objects do the thinking.

obs file + Ephemeris -> SNR table -> ArcBuilder -> RHRetriever -> ArcAssessor -> ArcRecord rows.
It holds no physics and no QC thresholds, only the order of the steps and the SNR file cache.
"""
from __future__ import annotations

class GNSSIRProcessor:
    """Processes one day of observations with one orbit source."""
    pass