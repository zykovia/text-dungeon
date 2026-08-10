from dataclasses import dataclass, field

from .item import Item


@dataclass
class Player:
    name: str
    player_class: str
    hp: int = 20
    max_hp: int = 20
    attack: int = 3
    inventory: list[Item] = field(default_factory=list)
    main_hand: Item | None = None
    off_hand: Item | None = None
    mana: int = 0
    max_mana: int = 0
    skills: list[str] = field(default_factory=list)
    pending_attack_buff: int = 0
    pending_block: bool = False
    pending_monster_debuff: int = 0
    used_skills_this_round: set[str] = field(default_factory=set)
    current_room: str = "entrance"
    visited: set[str] = field(default_factory=set)
    level: int = 1
    xp: int = 0
    gold: int = 0
    dungeon_level: int = 1
    history: list[str] = field(default_factory=list)
    dungeon_history_start: int = 0
    next_upgrade_slot: str = "main_hand"
    purchased_upgrade_slots_this_level: set[str] = field(default_factory=set)
    # Where the player currently is: inside a dungeon room, or out on the
    # overworld between them. Defaults to "dungeon" so existing saves/tests
    # keep behaving exactly as before until something actually moves a
    # player onto the overworld.
    location: str = "dungeon"
    overworld_x: int = 0
    overworld_y: int = 0
    unlocked_dungeon_levels: set[int] = field(default_factory=lambda: {1})

    @property
    def alive(self) -> bool:
        return self.hp > 0
