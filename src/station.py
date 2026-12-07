"""Station object plus WGS84 / local-horizon (ENU) geometry.

The Station owns everything that depends only on where the antenna is: converting
satellite positions to az/el and placing a reflection point on the ground.
"""
from __future__ import annotations