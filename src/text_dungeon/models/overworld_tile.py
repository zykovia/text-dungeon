from dataclasses import dataclass

from .monster import Monster
from .overworld_feature import OverworldFeature


@dataclass
class OverworldTile:
    x: int
    y: int
    terrain: str
    walkable: bool = True
    feature: OverworldFeature | None = None
    monster: Monster | None = None
