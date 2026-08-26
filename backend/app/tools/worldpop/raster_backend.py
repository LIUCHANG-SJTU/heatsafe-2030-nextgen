from __future__ import annotations

from pathlib import Path

from app.grid.pilot import PilotGrid

from .models import WorldPopArtifact


class WorldPopRasterBackend:
    """Production raster boundary reserved for a later milestone.

    M1 does not download or open the 49.4 GB national age/sex archive.
    """

    def acquire(self, grid: PilotGrid, raw_cache: Path) -> WorldPopArtifact:
        raise NotImplementedError(
            "WorldPop raster acquisition is intentionally not implemented in M1"
        )

