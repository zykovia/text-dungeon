from dataclasses import dataclass, field

from .overworld_tile import OverworldTile


@dataclass
class OverworldMap:
    """One world's overworld: an open grid plus where each dungeon entrance sits on it."""

    tiles: dict[tuple[int, int], OverworldTile] = field(default_factory=dict)
    entrance_coords: dict[int, tuple[int, int]] = field(default_factory=dict)
    spawn: tuple[int, int] = (0, 0)
