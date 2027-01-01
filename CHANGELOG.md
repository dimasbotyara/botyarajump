# Changelog

All notable changes to **botyarajump** are listed here.
The version is kept in `credits.py` (`__version__`) and shown in the bottom-right
corner of the main menu.

## [Unreleased]

### Spawning (coins and monsters felt far too rare)
- Spawn chances were rolled once per ~platform (coins every 80 px, enemies every
  100 px) with probabilities of 0.07–0.15 / 0.03–0.10 — about one coin per 1000 px
  and one enemy per 1700+ px on Normal, most of them at random spots the player
  could never reach anyway. Chances are now 0.24–0.40 (coins) and 0.08–0.24
  (enemies), Boss Mayhem 0.34: roughly 7 coins and 1.3 enemies per 1000 px.
- Placement is platform-aware now: coins float just above a platform (on the
  bounce arc that collects them) and slug/snake enemies stand **on** a platform
  instead of patrolling in mid-air at a random x. Flying enemies hover above
  the path. The spawners wait for the platform frontier instead of spending a
  spawn step where no platform exists yet.
- Authored levels (story / custom / editor test) no longer leak procedural
  spawns: the endless spawners used to add random monsters, coins and powerups
  on top of the placed content — chapter 1 (designed enemy-free) gained random
  enemies from y=800 down, and a custom level with no placed content filled up
  anyway. Finite levels now contain exactly what was placed.

### Bug fixes
- Height score in deep custom/editor levels stayed 0 for the whole level: it
  was measured from a fixed y=800 instead of the level's start (~6300). The
  camera now tracks its origin (`get_height_climbed()`), and the
  `max_height_reached` statistic uses the same value.
- Kill bonuses were silently eaten: the score was `max(score, height)`, so the
  height part absorbed combo points as soon as it overtook them. Height and
  bonus points are tracked separately now.
- Pause → Restart in a custom/editor level silently started an endless game
  (`start_new_game("custom")`) instead of restarting the level.
- Stomping: the check used a plain overlap test, so at terminal velocity or on
  a lag-spike frame the feet could step over the thin stomp band (and a
  surviving multi-HP enemy then damaged the player for the bounce it just
  gave). The stomp test is swept now, and enemies stomped this frame are
  excluded from the damage check.
- Moving platforms double-counted every landing in the statistics.
- Story generator (level files regenerated, `LEVEL_VERSION` 4): ground enemies
  were placed 80 px above their platform (floating slugs/snakes, also on
  moving platforms they cannot follow) and moving
  platforms had `range` 3–4 *pixels* (they barely moved; now 96–128 px).
- Frame-rate-dependent wobbles (ghost/red-ball drift, UFO bob) are dt-scaled.
- Localization: duplicate `settings_sound` / `settings_resolution` keys (the
  first "Window size" entry was dead).
- Controls: pressing ESC while rebinding a key *bound* ESC instead of
  cancelling; "Reset to defaults" in Settings now applies the restored
  window resolution immediately, not only after a restart.
- Shop: buying an item claimed "Equipped" without equipping it (new
  "Purchased! Click again to equip" message), and a free booster would have
  been equipped as the player's *skin*.
- Level editor: importing a pixel-format level (e.g. a story chapter,
  `grid_size: 1`) placed objects at pixel coordinates as grid cells and
  exploded them further on export; such levels are now converted to grid
  coordinates (editor-format levels pass through unchanged).
- Story chapters inherited the previous endless mode: after a Lava run the
  lava kept rising inside chapter 1 (and killed the player there), Time
  Attack kept draining its clock, Gravity Chaos kept re-rolling gravity and
  kills granted time bonuses. Chapters now run as their own `"story"` mode,
  finite levels reset the mode timers on load, and a story/custom death no
  longer records its score under a stale endless-mode id.
- Story ground enemies patrolled off their platforms (level files
  regenerated, `LEVEL_VERSION` 5): slugs used the default ±60 px patrol on
  64 px platforms and snakes the 70 px default patrol, so almost every
  ground enemy walked into mid-air; ground enemies also avoid
  breakable/disappearing/sand platforms now, which vanish under them.
- Finishing a story/custom level lost the run's combo record: the
  `highest_combo`/`max_height_reached` stats are now flushed on completion,
  exactly like on death.
- Malformed custom-level JSON (non-dict entries, string coordinates,
  negative widths, a list instead of an object) crashed the game instead of
  being refused; `start_custom_level` validates the structure now. Authored
  conveyor `direction` values are honoured by the loader instead of every
  belt silently turning rightward.
- UI: menu/pause handlers crashed when a click arrived before the screen's
  first draw; the Statistics screen scrolled down forever into a blank page
  (no upper clamp); the custom-levels list had no scrolling, so levels past
  the bottom of the screen were unreachable.
- Daily quests: a mangled `daily_quests_data` entry crashed the game at
  import (missing quest keys are repaired from the pool now), and a session
  running past midnight kept yesterday's quests under today's date — the
  rollover is checked on every quest update now.
- Clipboard helpers raised pyperclip's own exception on machines without a
  clipboard tool (the editor's Export button crashed); they now fall back /
  return False. `draw_slider` divided by zero on a degenerate range and
  `format_time` went negative; both are guarded.
- Player: `reset()` leaked the spent double jump, ice timer and
  squash-and-stretch into the next run, and `take_damage()` re-counted the
  death stat for every call on an already-dead player.
- Saves: equipping a booster IndexErrored on saves whose booster list had
  fewer than 4 slots, and a corrupt `language` value could crash every
  `get_text()` call; both are normalised now.
- Level editor: the placement ghost always showed a 2-cell platform instead
  of the actual brush width.

## [1.2.0] — 2026-12-13

### Performance (the real cause of the 40-50 FPS cap)
- **Daily quests were writing the save file on every frame.** `on_score()` runs from the
  game loop ~60×/second, and it called `_save()` → `json.dump` + `os.fsync` + a `.bak`
  copy each time. That is disk-bound work, which is why a Core 2 Duo laptop and an
  i7-7700/GTX 1060 both capped out around 40-50 FPS. Progress is now written only when
  a quest value actually changes, and score updates are throttled to once per 2 s.
- **Coin pickups no longer hit the disk.** `coins.py` called `earn_coins(..., persist=True)`
  per coin; it now uses `persist=False` and the running total is flushed with the regular
  save on death / chapter complete / quit.
- `draw_platform_normal()` created a brand-new `random.Random()` **per grass blade, per
  platform, per frame** (~25 000 seeds/second) and recomputed colours inside the loop.
  Both are hoisted out; the tuft pattern is now derived once per platform position.
- Background decorations (clouds, bubbles, candy, lava) rebuilt their alpha surfaces every
  frame. The sprites are cached now and only their offsets are animated — same look,
  a fraction of the cost.
- Window scaling reuses a single `_scaled_buffer` instead of allocating one per frame,
  skips the resize entirely at 1:1 and uses the much cheaper `transform.scale` for
  integer upscales (`transform.smoothscale` only for odd factors).
- Measured headless (`profile_game.py`): 600 simulated frames went from **1.88 s → 0.67 s**
  (≈320 → ≈890 fps equivalent), update cost 1.39 ms → 0.07 ms per frame. The test suite
  dropped from 12.7 s to 6.0 s for the same 248 tests.

### Custom levels are finite now (they used to be endless)
- `PlatformManager` kept generating platforms above the last one forever, so a custom
  level silently turned into an infinite climb after its own platforms ran out. Levels
  that declare a finish line now set a generation ceiling; endless modes are unaffected.
- Custom levels get the same progress bar and finish flag as story chapters, with the
  level name in the HUD (no "Chapter 1" fallback, no story half-way unlock marker).
- Reaching the flag opens a proper completion screen with the level name and time.
  It deliberately does **not** go through `calculate_stars()`/`get_chapter()`, which
  assume a story level 1..5 and would have crashed or reported a bogus chapter.
- Completed custom levels are recorded in `custom_levels_beaten`
  (`{path: {name, best_time, times_beaten}}`).
- Leaving a custom level for an endless mode clears the ceiling again — previously the
  leftover ceiling would have frozen endless generation completely.

### Sound
- Breakable board platforms crack with `spaceTrash5`/`spaceTrash3` + a short low
  `lowDown` instead of the muddy `lowRandom` rumble.
- Normal jumps now play a quiet `jump` blip (gain 0.22, 120 ms cooldown) — audible
  enough to feel responsive, quiet enough not to nag.
- Spring pads and purple portal platforms share the exact same `spring` cue. The cue is
  played from `player.super_jump()`/`apply_portal()`, so the spring *powerup* gets it too
  and a pad landing never plays it twice.

## [1.1.0] — 2026-12-11

### Sound
- New `audio.py`: 14 event groups over ~60 CC0 samples from **Kenney Digital Audio** —
  coins, powerups, stomps, springs, breaking platforms, boosters, shots, UI clicks,
  chapter completion and new records.
- Every event picks a random variant and has a short cooldown, so effects stay
  unobtrusive instead of turning into a metronome.
- Master volume defaults to **32%** and is adjustable in *Settings → Sound volume*
  (the slider plays a preview when released).

### Controls
- Control bindings are drawn with the **Kenney Input Prompts** key-cap font: arrows,
  Space, Shift, F-keys and letters look like real keys (the tofu squares are gone).
- Digits use hand-made caps, because Kenney's `4` reads like a Cyrillic "Ч" at UI sizes.
- Rebinding shows a single clean "Клавиша…" hint and stores canonical key constants.
- Boosters on the HUD show their key cap too.

### Settings & UI
- Sliders can be grabbed anywhere on the track and dragged; the value is saved on release.
- All mouse handling goes through a window → virtual-screen transform, so hover and
  dragging stay correct at any window scale.
- The eye and volume icons are drawn slightly larger so the settings icon column is even.

### Level editor
- Test runs no longer drop the player through the map: the exported level marks (and
  centres) the platform under the START marker, the spawn resolves onto solid ground and
  the camera jumps straight to the spawn point (`Camera.jump_to`).
- Editor tests play as a normal run, "back to menu" returns to the editor, and the test
  can be retried.
- Levels saved by older editor versions spawn correctly as well.

### Game flow
- Losing and pressing *Retry* always restarts the very same mode, story chapter, custom
  level or editor test.

### Credits & release
- The attribution strip under the main menu is replaced by a **Credits** screen
  (`credits.py`, `ui.draw_credits`) that lists the engine, libraries, icon set, key
  prompts, sounds and fonts with licences and clickable links.
- Main menu shows the version in the bottom-right corner.
- **Ctrl+C** now closes the game cleanly: progress is saved, the mixer is stopped and
  pygame shuts down without a `KeyboardInterrupt` traceback.
- Tests: 231 passing (`tests/test_audio.py`, `test_keyprompts.py`, `test_retry.py`,
  `test_credits.py`, `test_shutdown.py` and the original suite).

## [1.0.0]

First public build: 9 endless modes, skins with passives, daily quests, achievements,
shop, story campaign, custom levels and the level editor.
