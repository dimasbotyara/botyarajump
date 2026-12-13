# Changelog

All notable changes to **botyarajump** are listed here.
The version is kept in `credits.py` (`__version__`) and shown in the bottom-right
corner of the main menu.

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
