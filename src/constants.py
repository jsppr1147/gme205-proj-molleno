"""Physical and time constants shared across the package (single source of truth)."""
from datetime import datetime

C_LIGHT = 299792458.0              # speed of light (m/s)
OMEGA_E = 7.2921151467e-5          # Earth rotation rate (rad/s)
GPS_EPOCH = datetime(1980, 1, 6)   # GPS time zero
GPS_MJD0 = 44244.0                 # MJD of the GPS epoch
SECONDS_PER_DAY = 86400.0
SECONDS_PER_WEEK = 604800.0
