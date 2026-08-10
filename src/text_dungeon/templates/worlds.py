from dataclasses import dataclass


@dataclass(frozen=True)
class OverworldBiome:
    """The overworld's per-world look and ambient content.

    walkable_terrain/impassable_terrain are tile-flavor names (not mechanics
    themselves): generate_overworld() (overworld.py) picks a walkable path
    tile's terrain from the former and borders it with tiles drawn from the
    latter. ambient_monsters are monster template names (templates/monsters.py)
    eligible for field encounters on this world's overworld. entrance_spacing
    is how many tiles apart consecutive dungeon entrances sit along the main
    path.
    """

    walkable_terrain: tuple[str, ...]
    impassable_terrain: tuple[str, ...]
    ambient_monsters: tuple[str, ...]
    entrance_spacing: int


@dataclass(frozen=True)
class WorldTemplate:
    # id must be a bare slug (no "/", no "..") since it's used directly as a
    # save-directory name.
    id: str
    name: str
    description: str
    biome: OverworldBiome


WORLD_TEMPLATES = [
    WorldTemplate(
        "verdant-depths",
        "Verdant Depths",
        "Ruins swallowed by an ancient forest, roots grown through every wall.",
        biome=OverworldBiome(
            walkable_terrain=("grass", "path", "forest_floor"),
            impassable_terrain=("dense_forest", "roots"),
            ambient_monsters=("giant rat", "cave spider", "orc brute"),
            entrance_spacing=5,
        ),
    ),
    WorldTemplate(
        "sunken-crypt",
        "Sunken Crypt",
        "Flooded catacombs beneath a drowned cathedral.",
        biome=OverworldBiome(
            walkable_terrain=("stone_path", "shallow_water", "mud"),
            impassable_terrain=("deep_water", "marsh"),
            ambient_monsters=("skeleton", "shade", "wraith"),
            entrance_spacing=6,
        ),
    ),
    WorldTemplate(
        "ashen-spire",
        "Ashen Spire",
        "A tower gutted by fire long ago, still smoldering in its lowest halls.",
        biome=OverworldBiome(
            walkable_terrain=("ash", "scorched_path", "cracked_stone"),
            impassable_terrain=("lava", "ash_dune"),
            ambient_monsters=("stone golem", "abyssal fiend"),
            entrance_spacing=4,
        ),
    ),
]


def world_template_for(world_id: str) -> WorldTemplate | None:
    """The template for a known world by id, if any."""
    return next((world for world in WORLD_TEMPLATES if world.id == world_id), None)
