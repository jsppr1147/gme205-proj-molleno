"""Typed, validated configuration loaded from config.json.

Settings are explicit objects (not loose dicts) so a typo or an impossible value
fails at start-up instead of deep inside the processing.
"""
from __future__ import annotations

class ProcessingParams:
    pass

    def from_dict(cls, d: dict) -> ProcessingParams:
        pass  # TODO: implement validation and conversion from dict to ProcessingParams

class QCParams:
    pass

    def from_dict(cls, d: dict) -> QCParams:
        pass  # TODO: implement validation and conversion from dict to QCParams

class Config:
    """Everything a run needs: station, folders, processing, sectors, QC thresholds."""
    pass

    def from_json(cls, json_path: str) -> Config:
        pass  # TODO: implement loading from JSON file and validation