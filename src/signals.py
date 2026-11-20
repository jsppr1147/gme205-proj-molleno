"""GNSS signal definitions: which RINEX SNR code means which signal and carrier frequency."""
from __future__ import annotations


from .constants import C_LIGHT

# (constellation letter, RINEX 2 SNR code) -> (signal label, carrier frequency in Hz)
SIGNALS: dict[tuple[str, str], tuple[str, float]] = {
    ("G", "S1"): ("L1", 1575.42e6),
    ("G", "S2"): ("L2", 1227.60e6),
    ("G", "S5"): ("L5", 1176.45e6),
    ("E", "S1"): ("E1", 1575.42e6),
    ("E", "S5"): ("E5a", 1176.45e6),
    ("E", "S7"): ("E5b", 1207.14e6),
}
SIGNAL_FREQ: dict[str, float] = {label: freq for label, freq in SIGNALS.values()}
CONSTELLATION_NAMES: dict[str, str] = {"G": "GPS", "E": "Galileo"}


def wavelength(signal: str) -> float:
    """Carrier wavelength (m) of a signal label such as 'L1' or 'E5a'."""
    return C_LIGHT / SIGNAL_FREQ[signal]