# Changelog

All notable changes to **botyarajump** are listed here.
The version is kept in `credits.py` (`__version__`) and shown in the bottom-right
corner of the main menu.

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
