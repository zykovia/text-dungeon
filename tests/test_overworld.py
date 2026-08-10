from collections import deque

from text_dungeon.directions import DIRECTION_DELTAS
from text_dungeon.models import DungeonEntranceFeature, TownFeature
from text_dungeon.overworld import generate_overworld
from text_dungeon.templates import OverworldBiome

BIOME = OverworldBiome(
    walkable_terrain=("grass", "path"),
    impassable_terrain=("water", "mountain"),
    ambient_monsters=("giant rat",),
    entrance_spacing=3,
)


def _walkable_coords(overworld):
    return {coord for coord, tile in overworld.tiles.items() if tile.walkable}


def test_generate_overworld_all_walkable_tiles_reachable_from_spawn():
    overworld = generate_overworld(seed=42, biome=BIOME, max_dungeon_level=7)
    walkable = _walkable_coords(overworld)
    reached = {overworld.spawn}
    queue = deque([overworld.spawn])
    while queue:
        coord = queue.popleft()
        for dx, dy in DIRECTION_DELTAS.values():
            neighbor = (coord[0] + dx, coord[1] + dy)
            if neighbor in walkable and neighbor not in reached:
                reached.add(neighbor)
                queue.append(neighbor)
    assert reached == walkable


def test_generate_overworld_places_every_dungeon_entrance_exactly_once():
    overworld = generate_overworld(seed=7, biome=BIOME, max_dungeon_level=7)
    assert set(overworld.entrance_coords) == set(range(1, 8))
    for level, coord in overworld.entrance_coords.items():
        tile = overworld.tiles[coord]
        assert tile.walkable
        assert tile.feature is not None
        assert tile.feature.dungeon_level == level


def test_generate_overworld_spawn_tile_is_walkable():
    overworld = generate_overworld(seed=1, biome=BIOME, max_dungeon_level=7)
    assert overworld.tiles[overworld.spawn].walkable


def test_generate_overworld_walkable_tiles_use_biome_terrain():
    overworld = generate_overworld(seed=3, biome=BIOME, max_dungeon_level=7)
    for tile in overworld.tiles.values():
        if tile.walkable:
            assert tile.terrain in BIOME.walkable_terrain
        else:
            assert tile.terrain in BIOME.impassable_terrain


def test_generate_overworld_every_walkable_tile_is_bordered_by_a_placed_tile():
    # No walkable tile should have an unrepresented (unknown) neighbor cell:
    # every neighbor is either another walkable tile or explicit impassable
    # terrain, so the walkable area never appears to float in a void.
    overworld = generate_overworld(seed=9, biome=BIOME, max_dungeon_level=7)
    for coord, tile in overworld.tiles.items():
        if not tile.walkable:
            continue
        for dx, dy in DIRECTION_DELTAS.values():
            neighbor = (coord[0] + dx, coord[1] + dy)
            assert neighbor in overworld.tiles


def test_generate_overworld_is_deterministic_for_a_given_seed():
    overworld_a = generate_overworld(seed=99, biome=BIOME, max_dungeon_level=7)
    overworld_b = generate_overworld(seed=99, biome=BIOME, max_dungeon_level=7)
    assert overworld_a.entrance_coords == overworld_b.entrance_coords
    assert overworld_a.spawn == overworld_b.spawn
    assert set(overworld_a.tiles) == set(overworld_b.tiles)
    for coord, tile in overworld_a.tiles.items():
        assert overworld_b.tiles[coord].terrain == tile.terrain
        assert overworld_b.tiles[coord].walkable == tile.walkable


def test_generate_overworld_respects_entrance_spacing_along_the_main_path():
    # A tight spacing still has to fit every entrance without collapsing
    # them onto the same tile.
    tight_biome = OverworldBiome(
        walkable_terrain=BIOME.walkable_terrain,
        impassable_terrain=BIOME.impassable_terrain,
        ambient_monsters=BIOME.ambient_monsters,
        entrance_spacing=1,
    )
    overworld = generate_overworld(seed=5, biome=tight_biome, max_dungeon_level=7)
    assert len(set(overworld.entrance_coords.values())) == 7


def test_dungeon_entrance_feature_describes_itself():
    assert "3" in DungeonEntranceFeature(dungeon_level=3).describe()


def test_town_feature_describes_itself():
    assert "Riverside" in TownFeature(name="Riverside").describe()
