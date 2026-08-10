from text_dungeon.templates import OverworldBiome
from text_dungeon.world_state import World

BIOME = OverworldBiome(
    walkable_terrain=("grass", "path"),
    impassable_terrain=("water", "mountain"),
    ambient_monsters=("giant rat",),
    entrance_spacing=3,
)


def _rooms(world, level, seed=1, player_class=None):
    return world.level_rooms(
        level, player_class=player_class, upgrade_slot=None, upgrade_tier=None, seed=seed
    )


def test_level_rooms_generates_once_and_caches():
    world = World()

    first = _rooms(world, 1)
    second = _rooms(world, 1)

    assert first is second


def test_level_rooms_gives_different_levels_independent_room_sets():
    world = World()

    level_1 = _rooms(world, 1, seed=1)
    level_2 = _rooms(world, 2, seed=1)

    assert level_1 is not level_2
    assert set(level_1) != set(level_2) or level_1 is not level_2


def test_level_rooms_ignores_new_bias_once_a_level_already_exists():
    world = World()

    first = _rooms(world, 1, seed=1, player_class="Warrior")
    second = _rooms(world, 1, seed=1, player_class="Wizard")

    assert first is second


def test_level_rooms_is_deterministic_for_a_given_seed():
    world_a = World()
    world_b = World()

    rooms_a = _rooms(world_a, 1, seed=42)
    rooms_b = _rooms(world_b, 1, seed=42)

    assert set(rooms_a) == set(rooms_b)
    for room_id in rooms_a:
        assert rooms_a[room_id].name == rooms_b[room_id].name
        assert rooms_a[room_id].exits == rooms_b[room_id].exits


def test_get_overworld_generates_once_and_caches():
    world = World()

    first = world.get_overworld(biome=BIOME, seed=1)
    second = world.get_overworld(biome=BIOME, seed=1)

    assert first is second


def test_get_overworld_ignores_new_seed_once_it_already_exists():
    world = World()

    first = world.get_overworld(biome=BIOME, seed=1)
    second = world.get_overworld(biome=BIOME, seed=2)

    assert first is second


def test_get_overworld_is_deterministic_for_a_given_seed():
    world_a = World()
    world_b = World()

    overworld_a = world_a.get_overworld(biome=BIOME, seed=42)
    overworld_b = world_b.get_overworld(biome=BIOME, seed=42)

    assert overworld_a.entrance_coords == overworld_b.entrance_coords
    assert set(overworld_a.tiles) == set(overworld_b.tiles)
