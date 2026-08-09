from dataclasses import dataclass

from ..balance import MONSTER_GOLD, MONSTER_XP


@dataclass(frozen=True)
class MonsterTemplate:
    name: str
    min_hp: int
    max_hp: int
    attack: int
    description: str
    xp: int = MONSTER_XP
    gold: int = MONSTER_GOLD
    min_dungeon_level: int = 1


MONSTER_TEMPLATES = [
    MonsterTemplate("skeleton", 8, 12, 2, "A rattling pile of animated bones."),
    MonsterTemplate("giant rat", 5, 8, 1, "Its eyes gleam red in the dark."),
    MonsterTemplate("cave spider", 6, 9, 2, "Venom drips from its mandibles."),
    MonsterTemplate("shade", 9, 13, 3, "A flicker of darkness given cruel shape."),
    MonsterTemplate(
        "orc brute", 13, 17, 4, "A hulking greenskin swinging a jagged axe.", min_dungeon_level=3
    ),
    MonsterTemplate(
        "wraith", 15, 19, 5, "A tormented spirit trailing freezing mist.", min_dungeon_level=4
    ),
    MonsterTemplate(
        "stone golem",
        24,
        30,
        3,
        "Animated rock grinds with every ponderous step.",
        min_dungeon_level=5,
    ),
    MonsterTemplate(
        "abyssal fiend", 18, 22, 7, "A horned terror wreathed in black flame.", min_dungeon_level=6
    ),
]


def monster_templates_for_level(dungeon_level: int) -> list[MonsterTemplate]:
    """Every monster template unlocked by `dungeon_level` (deeper floors add tougher types)."""
    return [t for t in MONSTER_TEMPLATES if t.min_dungeon_level <= dungeon_level]
