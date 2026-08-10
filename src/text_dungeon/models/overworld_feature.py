from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


class OverworldFeature(ABC):
    """Something standing on an overworld tile beyond bare terrain.

    New feature types (shrines, bridges, quest givers, ...) are added by
    writing a new subclass here, not by adding another optional field to
    OverworldTile or branching on a tile "kind" string.
    """

    @abstractmethod
    def describe(self) -> str:
        """Player-facing flavor line for this feature."""


@dataclass(frozen=True)
class DungeonEntranceFeature(OverworldFeature):
    dungeon_level: int

    def describe(self) -> str:
        return f"The entrance to dungeon {self.dungeon_level}."


@dataclass(frozen=True)
class TownFeature(OverworldFeature):
    name: str

    def describe(self) -> str:
        return f"{self.name}, a quiet waypoint."
