# Changelog

All notable, user-facing changes to **The Islander** are recorded here. Entries
are written from a product perspective — what was **Added**, **Changed**, or
**Designed** — rather than in engineering detail. Newest release first.

Format loosely follows [Keep a Changelog](https://keepachangelog.com/).
Versioning is a simple running number; adjust the scheme when the product
adopts a formal release process.

---

## [Unreleased]

### Designed
- **A brand-new Nordic theme.** The previous Nordic artwork didn't sit well next
  to the rest of the island, so it has been replaced with a complete, coherent
  set: all 41 buildings, water features and props now have bespoke Nordic art in
  the same cobalt-on-cream voxel style and at the same scale as Aegean. Nordic
  character comes from the shapes: steep gabled roofs, board siding,
  a white church with a tall spire, Bryggen-style row houses, a smock windmill,
  an A-frame cabin, rune stone, cairn, lychgate, sea chest, stoneware jug and
  snow-capped granite.
- **Nordic names.** Nordic pieces carry their own names in the palette (Manor,
  Church, Bell Tower, Rune Stone, Row Houses, A-Frame Cabin, Cairn, …).

### Changed
- **Wide pieces snap to the grid.** Buildings and water features that aren't
  square (the 3×2 Row Houses / Terrace House, the 2×1 Bridge) were drawn
  off-centre and spilled out of the cells they occupy. They now sit exactly
  on their footprint in both themes. The Nordic Lychgate stands on its own
  flagstone slab and fills its cell instead of overhanging its neighbours.
- **Much faster first visit.** The island is ready in about half the time on a
  first visit (≈7 s → ≈3.8 s on a typical 4G connection) and the full palette
  finishes in about a third of the time (≈19 s → ≈6 s). Artwork now downloads
  in parallel, the game code arrives in one round instead of several, and every
  image ships at exactly the resolution the game can show (≈40% less to
  download), with no visible change at any zoom level.

### Added
- **Snow terrain.** A new snowy ground tile joins the shared Terrain palette,
  available under every theme.
- **More Nordic artwork.** Five more props and structures now have bespoke
  Nordic art: the archway, bench, corner wall, pebbles, and bridge.
- **Theme-switch loading popup.** Switching to a theme whose art hasn't loaded
  yet now shows a compact progress popup — same look as the home-screen loader —
  with a bar that fills as the assets stream in, instead of a quiet toast.
- **Screenshot button.** A camera button in the top-left title card (next to
  the music player) captures a clean image of your island — no grid, no HUD, no
  menus — and opens a preview popup where you can copy it to the clipboard or
  download it.
- **More Nordic artwork.** Five more buildings and props now have bespoke
  Nordic art: the well, main chapel, pergola house, main villa, and hanging
  lantern.
- **Background music.** A looping ambient theme now plays once the island
  loads, with a music toggle in the top-left title card to pause or resume it.

### Changed
- **Default theme renamed to "Aegean."** The original Mediterranean theme —
  previously labelled "Mykonos" — now appears as **Aegean** in the theme
  switcher, pairing more naturally with **Nordic** as a regional style. Existing
  islands are unaffected: the rename is display-only, so saved builds keep their
  exact look.
- **Controls moved to a bottom menu.** The clock, display toggles, and island
  size/shape controls now sit in a compact horizontal bar centered along the
  bottom of the screen instead of the bottom-right corner, freeing the full
  right column for the asset palette.
- **Terrain & Nature are now theme-neutral.** Ground tiles and plants are a
  single shared set that no longer changes with the theme. The palette is split
  into two sections: a themed section on top (theme switcher + Buildings, Water,
  Props) and a neutral section beneath it (Terrain, Nature). Switching themes
  leaves your terrain and greenery — and the palette's bottom section —
  untouched. Existing islands are migrated automatically.
- **Much faster loading.** Several changes cut the opening wait dramatically:
  the asset pack is now ~80% smaller on the wire (art recompressed with no
  visible quality loss), repeat visits reuse the cached pack instead of
  re-downloading it every time, the app appears as soon as the opening scene is
  ready while the rest of the palette streams in behind it, and the background
  music no longer competes for bandwidth during startup.
- **Faster startup.** The opening load now only prepares the theme your island
  actually uses instead of every theme up front; other themes load the moment
  you switch to one. Shared artwork is also reused rather than re-processed, so
  the loading screen clears noticeably sooner.
- **New app icon.** The beach-house artwork now appears as the browser tab
  favicon, on the loading screen, and in the top-left title card.

### Fixed
- **All five palette categories are now reachable.** The category tabs
  (Terrain, Nature, Props, Water, Buildings) previously overflowed the narrow
  palette behind a hidden scrollbar, leaving **Water** and **Buildings**
  effectively invisible. The tabs now wrap onto two rows so every category —
  including Buildings — is always in view.

### Designed
- **More bespoke Nordic art.** The Nordic theme now ships with its own
  hand-made pieces — **House, Cube House, Terrace House, Two-Story, Altar,
  Tower Chapel, Blue Railing,** and **Gate Fence** — instead of borrowing the
  Aegean look. These eight were redrawn with cleaner cutouts for crisper,
  tighter-cropped placement. The rest of the Nordic set continues to reuse
  Aegean art until it's drawn.

---

## [0.2.0] — 2026-07-14 · Themes & Island Customization

The builder becomes personalizable: players can now restyle the whole asset
set and reshape the island itself.

### Added
- **Theme switcher.** A theme control in the palette lets players switch the
  entire asset set between visual themes on the fly. Ships with **Mykonos**
  (the original Mediterranean look, default) and **Nordic**. The chosen theme
  is remembered with each saved island.
- **Selectable island size.** Four presets — **Small (10×10)**, **Medium
  (14×14, default)**, **Large (20×20)**, and **Extra-Large (26×26)** — let
  players pick how much room they have to build.
- **Selectable island shapes (11).** Beyond the default full island, players
  can shape their world as **Square, Rectangle, L-Shape, Ring, C-Shape,
  Diamond, Cross, Round, Archipelago,** or **Teardrop**. Size and shape combine
  freely — any shape works at any size.

### Changed
- **Renamed the application to "The Islander"** (previously "Mykonos Island
  Voxels"). Mykonos is now positioned as the default *theme* rather than the
  product name.
- **Smart resizing.** Shrinking the island or switching to a smaller shape
  automatically removes anything left off the new coastline, with an on-screen
  message confirming how many items were cleared. Existing builds that still
  fit are preserved.
- **Saves now record the active theme and island shape**, so reopening a
  project restores the exact look and layout. Older saves open safely and
  default to the full Mykonos island.

### Designed
- **New "Island size / shape" controls** added to the on-screen HUD, styled to
  match the existing panel language (cream surfaces, cobalt highlights).
- **Theme switcher** placed at the top of the asset palette, above the category
  tabs, for a consistent, discoverable location.
- **Island-in-water rendering.** Land renders as the cream slab and every
  unoccupied cell is filled with sea, so shapes read as real islands — a Ring's
  hollow center becomes a lagoon, an Archipelago's channels become open water.
  A Full island is unchanged (no unoccupied cells means no water).

### Known limitations
- The **Nordic** theme currently reuses the Mykonos artwork as a placeholder,
  so the two themes look alike today. The switching experience is complete;
  bespoke Nordic art is a follow-up.
- Size and shape controls live in the desktop HUD, which is hidden on small
  mobile screens (consistent with the existing HUD behavior).

---

## [0.1.0] — Initial release

- First playable build of the isometric island builder: place and erase
  Mediterranean voxel assets on a 14×14 grid, pan/zoom the camera, toggle grid
  and shadows, and save to the browser. Deployed via Netlify and GitHub Pages.
