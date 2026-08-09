from collections import deque

from text_dungeon.balance import (
    BOSS_ATTACK_GROWTH_PER_LEVEL,
    BOSS_ATTACK_RANGE,
    BOSS_GOLD_GROWTH_PER_LEVEL,
    BOSS_HP_GROWTH_PER_LEVEL,
    BOSS_HP_RANGE,
    BOSS_XP_GROWTH_PER_LEVEL,
    MAX_DUNGEON_LEVEL,
    MONSTER_ATTACK_GROWTH_PER_LEVEL,
    MONSTER_GOLD_GROWTH_PER_LEVEL,
    MONSTER_HP_GROWTH_PER_LEVEL,
    MONSTER_XP_GROWTH_PER_LEVEL,
    SUPER_BOSS_ATTACK_RANGE,
    SUPER_BOSS_HP_RANGE,
)
from text_dungeon.directions import DIRECTION_DELTAS, OPPOSITE_DIRECTION
from text_dungeon.minimap import compute_coords
from text_dungeon.templates import BOSS, ITEM_TEMPLATES, MONSTER_TEMPLATES, SUPER_BOSS
from text_dungeon.world import generate_dungeon, is_final_dungeon, room_count_range


def _crown_rooms(rooms):
    return [
        room for room in rooms.values() if any(item.name == "golden crown" for item in room.items)
    ]


def _auto_advance_rooms(rooms):
    return [room for room in rooms.values() if room.auto_advance]


_BOSS_MONSTER_NAMES = {BOSS.monster_name, SUPER_BOSS.monster_name}


def _boss_monster_room(rooms):
    return next(
        room
        for room in rooms.values()
        if room.monster is not None and room.monster.name in _BOSS_MONSTER_NAMES
    )


def test_generate_dungeon_all_rooms_reachable_from_entrance():
    rooms = generate_dungeon(seed=42)
    reachable = {"entrance"}
    queue = deque(["entrance"])
    while queue:
        room_id = queue.popleft()
        for dest in rooms[room_id].exits.values():
            if dest not in reachable:
                reachable.add(dest)
                queue.append(dest)
    assert reachable == set(rooms)


def test_generate_dungeon_exits_are_reciprocal():
    rooms = generate_dungeon(seed=3)
    for room_id, room in rooms.items():
        for direction, dest in room.exits.items():
            assert rooms[dest].exits.get(OPPOSITE_DIRECTION[direction]) == room_id


def test_generate_dungeon_has_exactly_one_win_condition():
    # Only the final dungeon's boss guards an actual crown to take.
    rooms = generate_dungeon(seed=42, final_boss=True)
    crown_rooms = _crown_rooms(rooms)
    assert len(crown_rooms) == 1
    boss_room = _boss_monster_room(rooms)
    assert boss_room.monster.name == SUPER_BOSS.monster_name


def test_generate_dungeon_crown_room_is_guarded_by_the_boss():
    # The crown must sit behind the boss, not alongside it, so a player can't
    # grab it and skip the fight: it lives alone in a vault whose only exit
    # leads back to the room holding the boss monster.
    for seed in range(20):
        rooms = generate_dungeon(seed=seed, final_boss=True)
        crown_room = _crown_rooms(rooms)[0]
        assert crown_room.monster is None
        assert len(crown_room.items) == 1
        assert len(crown_room.exits) == 1
        boss_id = next(iter(crown_room.exits.values()))
        assert rooms[boss_id].monster is not None


def test_generate_dungeon_regular_boss_vault_auto_advances_with_no_items():
    # A regular (non-final) boss has nothing to collect: its vault carries
    # the win condition as an auto_advance flag instead of an item, so
    # nothing piles up in inventory as the player clears dungeon after
    # dungeon.
    for seed in range(20):
        rooms = generate_dungeon(seed=seed)
        vault_rooms = _auto_advance_rooms(rooms)
        assert len(vault_rooms) == 1
        vault_room = vault_rooms[0]
        assert vault_room.items == []
        assert vault_room.monster is None
        assert len(vault_room.exits) == 1
        boss_id = next(iter(vault_room.exits.values()))
        assert rooms[boss_id].monster is not None


def test_generate_dungeon_seed_is_reproducible():
    rooms_a = generate_dungeon(seed=7)
    rooms_b = generate_dungeon(seed=7)
    assert {room_id: room.exits for room_id, room in rooms_a.items()} == {
        room_id: room.exits for room_id, room in rooms_b.items()
    }


def test_generate_dungeon_handles_rooms_beyond_the_template_pool():
    # 15 rooms needs 14 room templates, more than the 10 available; must not crash.
    # +1 possible for the crown's vault room, attached beyond the boss chamber.
    rooms = generate_dungeon(seed=1, min_rooms=15, max_rooms=15)
    assert len(rooms) in (15, 16)


def test_room_count_range_grows_with_dungeon_level():
    assert room_count_range(1) == (18, 30)
    assert room_count_range(2) == (24, 36)
    assert room_count_range(3) == (30, 42)


def test_is_final_dungeon_at_and_beyond_max_level():
    assert is_final_dungeon(MAX_DUNGEON_LEVEL - 1) is False
    assert is_final_dungeon(MAX_DUNGEON_LEVEL) is True
    assert is_final_dungeon(MAX_DUNGEON_LEVEL + 1) is True


def test_generate_dungeon_places_regular_boss_by_default():
    rooms = generate_dungeon(seed=42)
    assert _boss_monster_room(rooms).monster.name == BOSS.monster_name


def test_generate_dungeon_places_super_boss_when_final():
    rooms = generate_dungeon(seed=42, final_boss=True)
    assert _boss_monster_room(rooms).monster.name == SUPER_BOSS.monster_name


def test_generate_dungeon_spawned_items_match_their_template():
    # A spawned item must carry over every field from its ItemTemplate (not
    # just player_class): dropping any one of them here silently strips that
    # property from randomly-spawned items, as happened once before when
    # player_class alone was forgotten in this construction site.
    templates_by_name = {t.name: t for t in ITEM_TEMPLATES}
    checked_any = False
    for seed in range(50):
        rooms = generate_dungeon(seed=seed, min_rooms=18, max_rooms=22)
        for room in rooms.values():
            for item in room.items:
                if item.name not in templates_by_name:
                    continue  # the golden crown is spawned separately, not from ITEM_TEMPLATES
                template = templates_by_name[item.name]
                checked_any = True
                assert item.description == template.description
                assert item.heal == template.heal
                assert item.mana == template.mana
                assert item.damage_bonus == template.damage_bonus
                assert item.player_class == template.player_class
                assert item.slot == template.slot
                assert item.defense_bonus == template.defense_bonus
    assert checked_any


def test_generate_dungeon_never_places_unconnected_rooms_adjacent():
    # Two rooms sharing a grid edge must be linked by an exit; otherwise the
    # minimap would draw them touching even though there's no way to walk
    # between them.
    for seed in range(50):
        rooms = generate_dungeon(seed=seed, min_rooms=18, max_rooms=22)
        coords = compute_coords(rooms)
        room_at_coord = {coord: room_id for room_id, coord in coords.items()}
        for room_id, room in rooms.items():
            x, y = coords[room_id]
            for direction, (dx, dy) in DIRECTION_DELTAS.items():
                neighbor_id = room_at_coord.get((x + dx, y + dy))
                if neighbor_id is not None:
                    assert room.exits.get(direction) == neighbor_id


def _non_boss_monsters(rooms):
    boss_names = {BOSS.monster_name, SUPER_BOSS.monster_name}
    return [
        room.monster
        for room in rooms.values()
        if room.monster is not None and room.monster.name not in boss_names
    ]


def test_generate_dungeon_monster_stats_grow_with_dungeon_level():
    templates_by_name = {t.name: t for t in MONSTER_TEMPLATES}
    for dungeon_level in (1, 3, 7):
        growth = dungeon_level - 1
        for seed in range(10):
            rooms = generate_dungeon(
                seed=seed, min_rooms=18, max_rooms=22, dungeon_level=dungeon_level
            )
            for monster in _non_boss_monsters(rooms):
                template = templates_by_name[monster.name]
                assert monster.attack == template.attack + MONSTER_ATTACK_GROWTH_PER_LEVEL * growth
                assert monster.xp == template.xp + MONSTER_XP_GROWTH_PER_LEVEL * growth
                assert monster.gold == template.gold + MONSTER_GOLD_GROWTH_PER_LEVEL * growth
                min_hp = template.min_hp + MONSTER_HP_GROWTH_PER_LEVEL * growth
                max_hp = template.max_hp + MONSTER_HP_GROWTH_PER_LEVEL * growth
                assert min_hp <= monster.hp <= max_hp


def test_generate_dungeon_regular_boss_stats_grow_with_dungeon_level():
    for dungeon_level in (1, 3, 6):
        growth = dungeon_level - 1
        min_hp = BOSS_HP_RANGE[0] + BOSS_HP_GROWTH_PER_LEVEL * growth
        max_hp = BOSS_HP_RANGE[1] + BOSS_HP_GROWTH_PER_LEVEL * growth
        min_attack = BOSS_ATTACK_RANGE[0] + BOSS_ATTACK_GROWTH_PER_LEVEL * growth
        max_attack = BOSS_ATTACK_RANGE[1] + BOSS_ATTACK_GROWTH_PER_LEVEL * growth
        for seed in range(10):
            rooms = generate_dungeon(seed=seed, dungeon_level=dungeon_level)
            boss = _boss_monster_room(rooms).monster
            assert min_hp <= boss.hp <= max_hp
            assert min_attack <= boss.attack <= max_attack
            assert boss.xp == BOSS.xp + BOSS_XP_GROWTH_PER_LEVEL * growth
            assert boss.gold == BOSS.gold + BOSS_GOLD_GROWTH_PER_LEVEL * growth


def test_generate_dungeon_super_boss_stats_grow_with_dungeon_level():
    growth = MAX_DUNGEON_LEVEL - 1
    min_hp = SUPER_BOSS_HP_RANGE[0] + BOSS_HP_GROWTH_PER_LEVEL * growth
    max_hp = SUPER_BOSS_HP_RANGE[1] + BOSS_HP_GROWTH_PER_LEVEL * growth
    min_attack = SUPER_BOSS_ATTACK_RANGE[0] + BOSS_ATTACK_GROWTH_PER_LEVEL * growth
    max_attack = SUPER_BOSS_ATTACK_RANGE[1] + BOSS_ATTACK_GROWTH_PER_LEVEL * growth
    for seed in range(10):
        rooms = generate_dungeon(seed=seed, final_boss=True, dungeon_level=MAX_DUNGEON_LEVEL)
        boss = _boss_monster_room(rooms).monster
        assert min_hp <= boss.hp <= max_hp
        assert min_attack <= boss.attack <= max_attack
        assert boss.xp == SUPER_BOSS.xp + BOSS_XP_GROWTH_PER_LEVEL * growth
        assert boss.gold == SUPER_BOSS.gold + BOSS_GOLD_GROWTH_PER_LEVEL * growth


def test_generate_dungeon_gates_tougher_monsters_by_dungeon_level():
    late_templates = [t for t in MONSTER_TEMPLATES if t.min_dungeon_level > 1]
    assert late_templates  # sanity: new floor-gated templates exist

    for template in late_templates:
        below_gate = template.min_dungeon_level - 1
        for seed in range(30):
            rooms = generate_dungeon(
                seed=seed, min_rooms=18, max_rooms=22, dungeon_level=below_gate
            )
            names = {room.monster.name for room in rooms.values() if room.monster is not None}
            assert template.name not in names

    all_names = set()
    for seed in range(60):
        rooms = generate_dungeon(
            seed=seed, min_rooms=18, max_rooms=22, dungeon_level=MAX_DUNGEON_LEVEL
        )
        all_names.update(monster.name for monster in _non_boss_monsters(rooms))
    assert all_names == {t.name for t in MONSTER_TEMPLATES}
