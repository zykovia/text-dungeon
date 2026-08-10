import random

from .balance import MAX_DUNGEON_LEVEL
from .directions import DIRECTION_DELTAS, OPPOSITE_DIRECTION
from .models import DungeonEntranceFeature, OverworldMap, OverworldTile
from .templates import OverworldBiome


def _step(
    rng: random.Random,
    tiles: dict[tuple[int, int], OverworldTile],
    position: tuple[int, int],
    avoid: str | None,
) -> tuple[tuple[int, int], str]:
    """One walk step from `position`, preferring an unplaced tile and never reversing `avoid`."""
    candidates = [direction for direction in DIRECTION_DELTAS if direction != avoid]
    rng.shuffle(candidates)
    candidates.sort(
        key=lambda direction: (
            position[0] + DIRECTION_DELTAS[direction][0],
            position[1] + DIRECTION_DELTAS[direction][1],
        )
        in tiles
    )
    direction = candidates[0]
    dx, dy = DIRECTION_DELTAS[direction]
    return (position[0] + dx, position[1] + dy), direction


def generate_overworld(
    seed: int | None,
    biome: OverworldBiome,
    max_dungeon_level: int = MAX_DUNGEON_LEVEL,
) -> OverworldMap:
    """Procedurally build one world's overworld as an open, self-avoiding walk on a grid.

    Unlike generate_dungeon()'s tree of single-exit rooms, every walkable tile
    here can have up to 4 walkable neighbors: this is meant to read as open
    ground, not a maze of corridors. A main path wanders from the spawn tile,
    dropping a dungeon-entrance feature every `biome.entrance_spacing` tiles
    until all `max_dungeon_level` entrances are placed; a handful of side
    branches peel off the main path for extra ground to explore. Every
    generated walkable tile is then bordered with impassable terrain drawn
    from the biome, so the walkable area reads as carved ground rather than
    floating in a void. Deterministic for a given seed.
    """
    rng = random.Random(seed)
    tiles: dict[tuple[int, int], OverworldTile] = {}

    def place_walkable(coord: tuple[int, int]) -> None:
        if coord in tiles:
            return
        x, y = coord
        tiles[coord] = OverworldTile(x=x, y=y, terrain=rng.choice(biome.walkable_terrain))

    spawn = (0, 0)
    place_walkable(spawn)
    path_coords = [spawn]
    entrance_coords: dict[int, tuple[int, int]] = {}

    position = spawn
    last_direction: str | None = None
    for level in range(1, max_dungeon_level + 1):
        for _ in range(biome.entrance_spacing):
            position, last_direction = _step(
                rng, tiles, position, OPPOSITE_DIRECTION.get(last_direction)
            )
            place_walkable(position)
            path_coords.append(position)
        entrance_coords[level] = position
        tiles[position].feature = DungeonEntranceFeature(dungeon_level=level)

    num_branches = max(1, max_dungeon_level // 2)
    for _ in range(num_branches):
        branch_position = rng.choice(path_coords)
        branch_direction: str | None = None
        for _ in range(rng.randint(2, 4)):
            branch_position, branch_direction = _step(
                rng, tiles, branch_position, OPPOSITE_DIRECTION.get(branch_direction)
            )
            place_walkable(branch_position)

    for x, y in list(tiles):
        for dx, dy in DIRECTION_DELTAS.values():
            neighbor = (x + dx, y + dy)
            if neighbor in tiles:
                continue
            nx, ny = neighbor
            tiles[neighbor] = OverworldTile(
                x=nx, y=ny, terrain=rng.choice(biome.impassable_terrain), walkable=False
            )

    return OverworldMap(tiles=tiles, entrance_coords=entrance_coords, spawn=spawn)
