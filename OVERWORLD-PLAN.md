# Approach: an overworld between dungeons

Not committed to, not scheduled. A phased approach for adding a real,
walkable space between dungeons, written down so the design doesn't have
to be re-derived later.

## What's already in place

- Progression today is strictly linear and instant: `Player.dungeon_level`
  (1-7) tracks the current floor; clearing a boss and reaching its vault
  room (`Room.auto_advance = True`) lets the player run `descend`, which
  calls `Game.advance()` (`game.py:116-131`) and teleports them straight
  into the next dungeon's `entrance` room. There is no space between
  dungeons: no walking, no world geography, no notion of a dungeon
  "entrance" existing anywhere except as room id `"entrance"` inside that
  dungeon's own room graph.
- `World` (`world_state.py`) is the shared, persistent, per-`world_id`
  state multiple players draw from: `levels: dict[int, dict[str, Room]]`,
  each level generated once lazily on first request via
  `World.level_rooms()` and cached forever, never regenerated. This is the
  pattern a shared overworld should mirror, not a new concurrency model.
- `generate_dungeon()` (`world.py:114-123`) grows a self-avoiding *tree* of
  rooms from a seed. Each room has 1+ single-direction exits, no cycles.
  An open, explorable overworld needs a different shape: a grid where a
  walkable tile can have up to 4 walkable neighbors, so it's a sibling
  generator, not a reused one.
- No existing model has any notion of world-map position. `Player`
  (`models/player.py`) has `current_room`/`visited`/`dungeon_level` and
  nothing else; `Room` (`models/room.py`, `exits`/`items`/`monster`/
  `auto_advance`) is dungeon-room-specific. `SAVE_VERSION = 11`
  (`persistence.py:16`) gates save-shape changes: new `Player`/`World`
  fields need a version bump, same as any other shape change.
- Movement/map-rendering infrastructure splits cleanly into reusable and
  dungeon-specific pieces:
  - Reusable as-is: `directions.py` (pure direction data), the
    `handle_command`/`_cmd_go` dispatch (`commands.py`), `app.js`'s
    `renderMap` grid-drawing/scroll math and the `#map-panel`/tap-to-expand
    mobile strip shell from `MOBILE-MAP-PLAN.md`.
  - Dungeon-specific, needing a parallel path rather than reuse:
    `Game.move()`'s `room.exits` lookup + live-monster blocking
    (`game.py:211-223`); `minimap.py`'s BFS-from-`"entrance"` coordinate
    assignment (open grids already know their coordinates at generation
    time, no BFS needed); `app.js`'s `auto_advance`→stairs-tile rule and
    monster/item name-keyed sprite maps.
- Tile assets (`web/static/tiles/`) are a subset of 0x72's CC0 "16x16
  DungeonTileset II": dungeon floor/wall tiles, class sprites, monster/
  item icons. Zero overworld terrain (grass/path/water/forest) exists
  today; new assets are needed. The itch.io-blocked-download workaround
  already used for this tileset (search GitHub for a repo that vendored
  the same CC0 pack, pull files via `raw.githubusercontent.com`, no auth
  needed) applies again. Worth checking at implementation time whether
  0x72 publishes a matching outdoor/overworld companion pack, for visual
  consistency with the existing sprites, before sourcing something else.
- `STORY-AND-WORLD-PLAN.md` already establishes the per-world flavor
  pattern this can lean on: 3 worlds (Verdant Depths / Sunken Crypt /
  Ashen Spire, `templates/worlds.py`), each with a distinct identity that
  an overworld biome can extend rather than invent from scratch.

## Recommendation

Stay inside the existing engine and session model: one `World` per
`world_id` already holds all shared, persistent dungeon state, and the
overworld is a new piece of that same object, generated once and cached
the same way `levels` is. This is a new content layer and a new movement
mode, not a rebuild of `Game`, `World`, or the persistence format beyond
the fields it needs.

Scope, per discussion: the overworld is a real, explorable space (its own
terrain, field encounters, a town tile) rather than a thin connector
between vault and next entrance; it's shared/multiplayer like dungeons
already are (players see each other on it); and once a dungeon entrance is
unlocked it stays walkable, so backtracking to an earlier dungeon is
allowed. Full free choice of *which* dungeon to tackle next is explicitly
out of scope for this pass (see Non-goals). Progression still unlocks
entrances in order 1 through 7, only revisiting is new.

## Non-goals

- No free choice of which dungeon to unlock next, and no branching unlock
  order. Only "already-unlocked entrances stay walkable afterward"
  (backtracking) is in scope; full non-linear progression is a later
  "eventually," not this pass.
- No real-time or ticking wandering-monster AI. V1 field encounters are
  static per-tile monsters: fixed to a tile until killed, the same shape
  as a dungeon room's monster, not creatures that move on their own
  between commands.
- No new shop/economy surface on the overworld. A town tile is flavor/
  narration only in v1; a future NPC-dialogue module
  (`STORY-AND-WORLD-PLAN.md` Phase 1) is the natural place to grow it
  later. The existing per-dungeon vault shop economy is untouched.
- No fast travel between unlocked entrances in v1: every return trip is
  walked. A convenience warp is a plausible later add once backtracking is
  common in practice.
- No changes to `combat.py`, `skills.py`, `leveling.py`, or the vault shop
  economy itself.

## Phases

**Phase 0: Content, no code.** For each of the 3 `WorldTemplate` entries
(`templates/worlds.py`), define a biome: a terrain palette (walkable and
impassable tile types, themed to the world, e.g. Verdant Depths gets
forest/root terrain, Sunken Crypt gets water/marsh, Ashen Spire gets ash/
lava), an ambient field-encounter monster pool, and entrance spacing along
the main path. Extend `WorldTemplate` with these fields. Pure data,
reviewable before any code exists, same shape as
`STORY-AND-WORLD-PLAN.md`'s Phase 0.

**Phase 1: Overworld data model and generation.**
New `models/overworld_tile.py` (`OverworldTile`: grid `x`/`y`, terrain
type, an optional `feature`, an optional `monster`, the same shape as
`Room.monster`) and `models/overworld_feature.py`: a small
`OverworldFeature` base class with `DungeonEntranceFeature(dungeon_level)`
and `TownFeature` subclasses. This is deliberately polymorphic rather than
a tile with a pile of optional booleans: dungeon entrance / town / plain
terrain / field encounter is exactly the kind of small-but-growing content
set (shrines, bridges, quest givers are plausible later additions) that
should be a new subclass, not a new if/else branch.

New `overworld.py` (`generate_overworld(seed, biome) -> OverworldMap`), a
sibling to `world.py`: grow a connected open grid from a seed (every
walkable tile can have up to 4 walkable neighbors, unlike a dungeon's
tree), lay a main path visiting entrances 1..7 at increasing spacing
(mirrors `room_count_range`'s per-level growth), branch a few side paths
for exploration/encounters, fill everything else with the biome's
impassable terrain from Phase 0.

`World.overworld: OverworldMap | None` (`world_state.py`), generated once
lazily and cached, same pattern as `levels`; persisted in `world.json`
alongside `levels`. New `Player` fields: `location: "overworld" |
"dungeon"`, `overworld_x`/`overworld_y`, `unlocked_dungeon_levels:
set[int]` (starts as `{1}`). `SAVE_VERSION` bump in `persistence.py`.

**Phase 2: Movement and dungeon-entry integration.**
`Game.move()` grows a branch on `player.location`: the overworld case
reads `world.overworld` tiles instead of `Room.exits`, blocking on
impassable terrain and on a live field-encounter monster (same shape as
today's boss-room block). `Game.advance()` splits into
`Game.enter_dungeon(level)` (today's body, generalized to take an explicit
already-unlocked level instead of always `dungeon_level + 1`) and
`Game.exit_to_overworld()` (places the player back on the overworld tile
at that dungeon's entrance, instead of teleporting straight into the next
dungeon). `descend` is repurposed to call `exit_to_overworld()`: same
`auto_advance`-room gate as today, new destination.

Unlocking the next entrance happens at the same point `descend`'s gate
already relies on for "boss is beaten": the first time the player's
`look()` lands them in that level's `auto_advance` vault room, add
`dungeon_level + 1` to `unlocked_dungeon_levels`. Fresh-player onboarding
(`Game.__init__`/`intro()`) spawns the player on the overworld next to
dungeon 1's (already-unlocked) entrance instead of straight into the
dungeon, so the first thing a new player does is walk to it.

**Phase 3: Field encounters.**
Wire `OverworldTile.monster` using the existing
`templates/monsters.py`/`combat.py` machinery as-is (no new combat
mechanics, just placement), drawing from the biome's ambient monster pool
from Phase 0.

**Phase 4: Rendering.**
`status()` (`game.py`) gains a `location` field, plus overworld tile/
position data when the player is on it. `minimap.py` gains an overworld
equivalent of `room_snapshots` (grid coordinates are already known from
generation, no BFS needed), reusing the same visited-plus-neighbor "known"
rule dungeons use for fog-of-war parity. `app.js`'s `renderMap` grows a
`kind: "dungeon" | "overworld"` branch: terrain tiles instead of floor/
wall, a locked/unlocked entrance marker instead of the stairs tile, other
players' sprites and monster sprites reused as-is. Reuses the existing
`#map-panel`/tap-to-expand mobile shell from `MOBILE-MAP-PLAN.md` rather
than building new map chrome. New terrain tile assets sourced via the
GitHub-mirror workaround already used for the current tileset.

**Phase 5 (stretch, not scoped in detail):** town/NPC content once
`STORY-AND-WORLD-PLAN.md` Phase 1's NPC module lands; fast travel between
unlocked entrances; free dungeon-order choice.
