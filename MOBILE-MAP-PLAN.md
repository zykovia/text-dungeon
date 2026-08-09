# Mobile Map Plan

## Problem

On mobile (`max-width: 900px`, `style.css:405-464`), the map is buried:

- `#map-panel` (`index.html:35-41`) is the 2nd of 5 stacked panels inside `#sidebar`.
- `#sidebar` is an off-canvas drawer, `transform: translateX(-100%)` by default, only
  reachable by tapping the hamburger (`#sidebar-toggle`).
- Once open, the drawer is `min(85vw, 320px)` wide and the map canvas is capped at
  `max-height: 220px` (`style.css:99-103`) — the same cramped size used on desktop,
  inside an even narrower column.
- Getting from "playing" to "looking at the map" is: tap hamburger → drawer slides in
  over the terminal → scroll past the stats panel → squint at a small canvas.

Goal: make the map the thing you see with the least effort, not a panel you excavate.

## Recommended approach: persistent mini-map + one-tap fullscreen expand

Rationale: this is a text-driven game — typing commands while reading output is the
core loop. A layout that permanently steals a large vertical slice for the map (e.g.
docked top-of-screen) fights that loop. A tab switcher (Terminal / Map as separate
full-screen views) solves visibility but *hides the input* while you're looking at the
map, which is exactly wrong for a game where you move by typing while consulting the
map. A small always-visible mini-map that expands to fullscreen on tap gets you spatial
awareness for free and a big map on demand, without permanently costing screen space.

1. **Compact strip, always visible.** A slim (~72-96px tall) map strip docked directly
   under `#titlebar`, full width, no tap required to see it. It's the same canvas
   `renderMap()` already draws and auto-centers on the player (`app.js:200-209`), so at
   rest it already shows "where am I" — that logic needs no changes.
2. **Tap to expand.** Tapping the strip toggles a `.expanded` state that blows the same
   map panel up to a fullscreen overlay (`position: fixed; inset: 0`), reusing the
   modal idiom the codebase already has for `#class-select` / `#world-select` /
   `#name-select` (`style.css:163-172`, `:222-237`) rather than inventing a new pattern.
   Backdrop + tap-outside/close-button/Escape all mirror the existing
   `openSidebar`/`closeSidebar` pair (`app.js:431-448`).
3. **Everything else stays in the existing hamburger drawer.** Stats, equipment,
   skills, inventory are secondary, check-in-occasionally info — leave them in
   `#sidebar` as-is. Only the map panel moves out.

## Why not the alternatives

- **Tab bar (Terminal / Map / Status as full-screen views):** cheapest to build
  (reuses existing markup, just swap `display`), but you lose the command input while
  viewing the map — bad when the map's whole purpose is deciding your next typed move.
- **Permanent split-screen (map pinned at e.g. 30% of viewport height, always
  on-screen):** most literally "front and center," but permanently taxes the output
  area that's the actual game content, on screens that are already short.

## Implementation

### 1. DOM: pull the map out of the sidebar

`#map-panel` currently only exists as a child of `#sidebar`. To show it in two very
different layouts (compact strip vs. fullscreen) without duplicating the `<canvas>`
(duplicating would mean a second, unsynced rendering context), reparent the *same*
node via JS based on a breakpoint match — moving a DOM node with `appendChild`
preserves the canvas's drawn bitmap, no re-render needed.

- Add a new container in `index.html`, a sibling of `#output` inside `#terminal`,
  e.g. `<div id="map-strip"></div>` placed right after `#titlebar`.
- In `app.js`, add a `matchMedia('(max-width: 900px)')` listener (mirrors the
  existing breakpoint used in CSS) that moves `#map-panel` into `#map-strip` on
  mobile and back into `#sidebar` (before `#equipment-panel`) on desktop, run once at
  load and on every breakpoint change.

### 2. CSS (`style.css`, inside the existing `@media (max-width: 900px)` block, ~405-464)

- `#map-strip`: fixed compact height, full width, `overflow: hidden`, tap cursor.
- `#map-panel` default (inside `#map-strip`): no border/box-shadow chrome needed at
  this size; canvas wrap height driven by the strip's height instead of the desktop
  `220px` cap.
- `#map-panel.expanded`: `position: fixed; inset: 0; z-index: 25;` (above the sidebar
  drawer's `z-index: 20`), full padding, and let `#map-canvas-wrap`'s `max-height`
  grow to something like `calc(var(--app-height, 100dvh) - 120px)` so it actually
  uses the phone screen instead of staying capped at 220px.
- New `#map-backdrop`, same pattern as `#sidebar-backdrop` (`style.css:155-157`,
  `:449-463`).

### 3. `app.js`

- Breakpoint-driven reparenting (above).
- Click handler on `#map-strip` → add `.expanded` to `#map-panel`, show backdrop.
- Backdrop click / close button / Escape → remove `.expanded`, hide backdrop —
  same shape as `openSidebar`/`closeSidebar` (`app.js:431-448`).
- After toggling `.expanded`, re-run the centering scroll (`app.js:207-209`) since
  `mapCanvasWrap.clientWidth/clientHeight` change between compact and expanded —
  `renderMap()` doesn't need to fully re-run, just the recenter step.
- Reuse `--app-height` (already computed for iOS viewport quirks, `app.js:420-429`)
  for the expanded map's height, consistent with how `#name-select` already does it
  (`style.css:227-228`).

### 4. Verification

No frontend test coverage exists (`tests/` is pytest-only; `test_minimap.py` covers
map *logic*, not rendering) — this needs manual verification in a mobile viewport
(DevTools device toolbar, ~375px-900px range):

- Map strip visible on load with no interaction, correctly centered on player.
- Tap → fullscreen expand, tap backdrop/close/Escape → collapses back to strip.
- Hamburger drawer still opens/closes correctly for stats/equipment/skills/inventory,
  no empty gap where the map used to be.
- Resize across the 900px boundary (or rotate a tablet-width device) to confirm the
  reparenting doesn't drop the canvas or duplicate it.
- Desktop (>900px) layout is pixel-unchanged from before.

## Open questions before implementing

- Compact strip height: 72px vs 96px vs "tall enough to show N tiles" — a UX call,
  worth eyeballing on a real phone before locking in.
- Should the strip show a small "expand" affordance (icon) so it's discoverable as
  tappable, or is the whole strip being obviously map-shaped enough?
