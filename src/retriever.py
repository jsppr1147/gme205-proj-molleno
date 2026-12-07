"""Retrievers: algorithms that turn a SatArc into a geophysical result.

`RHRetriever` estimates reflector height. A future retriever (e.g. SNR phase for soil
moisture) subclasses `Retriever` without touching arcs, QC or storage.
"""

from __future__ import annotations