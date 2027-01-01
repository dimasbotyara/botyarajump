"""
botyarajump - Story Mode
Handles story mode level generation, progression and narrative.

Levels are generated deterministically from a seed: they are real, long climbs
(~1 minute for chapter 1 up to ~3 minutes for the finale) with platforms,
coins, enemies and a finish flag. Progress is tracked in percent, and a chapter
is unlocked when the previous one is completed or at least half-finished.
"""

import os

from settings import save_manager, STORY_LEVELS_DIR, DEFAULT_WIDTH, DEFAULT_HEIGHT

# Bump when the generated level layout changes so old files are replaced
LEVEL_VERSION = 5

# Average climbing speed in pixels per second. Used to size levels so that the
# target duration is realistic (measured with an average player's bounce rate).
CLIMB_SPEED = 115

# A chapter unlocks the next one once the player got this far (0..1)
UNLOCK_PROGRESS = 0.5

STORY_TEXTS = {
    1: {
        "en": {
            "intro": "The adventure begins! Climb your way to the top!",
            "complete": "Great job! You've conquered the first peak!"
        },
        "ru": {
            "intro": "Приключение начинается! Поднимись на самый верх!",
            "complete": "Отлично! Ты покорил первую вершину!"
        }
    },
    2: {
        "en": {
            "intro": "The enemies are getting tougher. Watch your step!",
            "complete": "You've made it through the danger zone!"
        },
        "ru": {
            "intro": "Враги становятся сильнее. Будь осторожен!",
            "complete": "Ты прорвался через опасную зону!"
        }
    },
    3: {
        "en": {
            "intro": "The platforms are disappearing! Hurry up!",
            "complete": "Incredible! You defied gravity itself!"
        },
        "ru": {
            "intro": "Платформы исчезают! Поторопись!",
            "complete": "Невероятно! Ты бросил вызов гравитации!"
        }
    },
    4: {
        "en": {
            "intro": "A dark force awaits. Only the brave will survive!",
            "complete": "The darkness retreats before you!"
        },
        "ru": {
            "intro": "Тёмная сила ждёт. Только смелые выживут!",
            "complete": "Тьма отступает перед тобой!"
        }
    },
    5: {
        "en": {
            "intro": "The final ascent! Everything is at stake!",
            "complete": "You are the champion! The sky is yours!"
        },
        "ru": {
            "intro": "Финальный подъём! Всё на кону!",
            "complete": "Ты чемпион! Небо принадлежит тебе!"
        }
    }
}

# Chapter definitions: target duration, theme, hazards and spawn rules.
STORY_CHAPTERS = [
    {
        "num": 1,
        "title_key": "story_ch1_title",
        "desc_key": "story_ch1_desc",
        "theme": "day",
        "seconds": 60,
        "seed": 1101,
        "types": {"normal": 0.72, "spring": 0.08, "moving": 0.12, "breakable": 0.08},
        "enemies": False,
        "enemy_types": [],
        "enemy_every": 0,
        "powerups": ["shield"],
        "powerup_every": 24,
        "star_scores": [500, 900, 1400],
    },
    {
        "num": 2,
        "title_key": "story_ch2_title",
        "desc_key": "story_ch2_desc",
        "theme": "sunset",
        "seconds": 75,
        "seed": 2202,
        "types": {"normal": 0.58, "spring": 0.07, "moving": 0.15,
                  "breakable": 0.1, "disappearing": 0.1},
        "enemies": True,
        "enemy_types": ["slug", "bat", "red_ball"],
        "enemy_every": 9,
        "powerups": ["shield", "magnet"],
        "powerup_every": 18,
        "star_scores": [700, 1200, 1900],
    },
    {
        "num": 3,
        "title_key": "story_ch3_title",
        "desc_key": "story_ch3_desc",
        "theme": "night",
        "seconds": 90,
        "seed": 3303,
        "types": {"normal": 0.48, "spring": 0.06, "moving": 0.14,
                  "breakable": 0.14, "disappearing": 0.18},
        "enemies": True,
        "enemy_types": ["slug", "bat", "red_ball", "ghost"],
        "enemy_every": 8,
        "powerups": ["shield", "blaster", "magnet"],
        "powerup_every": 16,
        "star_scores": [900, 1600, 2500],
    },
    {
        "num": 4,
        "title_key": "story_ch4_title",
        "desc_key": "story_ch4_desc",
        "theme": "space",
        "seconds": 120,
        "seed": 4404,
        "types": {"normal": 0.42, "spring": 0.06, "moving": 0.12,
                  "breakable": 0.12, "disappearing": 0.12,
                  "ice": 0.08, "sand": 0.08},
        "enemies": True,
        "enemy_types": ["slug", "bat", "red_ball", "ghost", "snake"],
        "enemy_every": 7,
        "powerups": ["shield", "blaster", "magnet", "jetpack"],
        "powerup_every": 14,
        "star_scores": [1200, 2100, 3200],
    },
    {
        "num": 5,
        "title_key": "story_ch5_title",
        "desc_key": "story_ch5_desc",
        "theme": "lava",
        "seconds": 180,
        "seed": 5505,
        "types": {"normal": 0.36, "spring": 0.06, "moving": 0.12,
                  "breakable": 0.12, "disappearing": 0.12,
                  "ice": 0.07, "sand": 0.07, "conveyor": 0.05, "portal": 0.03},
        "enemies": True,
        "enemy_types": ["slug", "bat", "red_ball", "ghost", "snake",
                        "evil_cloud", "ufo"],
        "enemy_every": 6,
        "powerups": ["shield", "blaster", "magnet", "jetpack"],
        "powerup_every": 12,
        "star_scores": [1600, 2800, 4200],
    },
]

_LEVEL_CACHE = {}


def get_chapter(level_num):
    """Return the chapter definition for a level number (1..5)."""
    for chapter in STORY_CHAPTERS:
        if chapter["num"] == level_num:
            return chapter
    return STORY_CHAPTERS[0]


def get_story_text(level_num, text_type="intro"):
    """Get story text for a level. text_type: 'intro' or 'complete'."""
    lang = save_manager.get_language()
    level_texts = STORY_TEXTS.get(level_num, {})
    lang_texts = level_texts.get(lang, level_texts.get("en", {}))
    return lang_texts.get(text_type, "")


def get_level_height(level_num):
    """World height of a chapter in pixels."""
    chapter = get_chapter(level_num)
    return int(chapter["seconds"] * CLIMB_SPEED)


def calculate_stars(level_num, elapsed_seconds, completed, progress):
    """Stars for a run: on failure 1 star if at least half of the level is done."""
    if not completed:
        return 1 if progress >= UNLOCK_PROGRESS else 0

    chapter = get_chapter(level_num)
    target = chapter["seconds"]
    if elapsed_seconds <= target:
        return 3
    if elapsed_seconds <= target * 1.4:
        return 2
    return 1


def _pick_platform_type(rng, chapter, index):
    """Weighted platform type choice, with a guaranteed easy landing every 6th."""
    if index % 6 == 0:
        return "normal"

    types = chapter["types"]
    total = sum(types.values())
    roll = rng.random() * total
    cumulative = 0.0
    for platform_type, weight in types.items():
        cumulative += weight
        if roll <= cumulative:
            return platform_type
    return "normal"


def _build_level(level_num):
    """Deterministically build a story level as editor/custom-level JSON."""
    import random

    chapter = get_chapter(level_num)
    rng = random.Random(chapter["seed"])

    width = DEFAULT_WIDTH
    start_y = DEFAULT_HEIGHT - 50
    top_y = start_y - get_level_height(level_num)

    platforms = []
    coins = []
    enemies = []
    powerups = []

    start_x = width // 2 - 48
    platforms.append({
        "type": "normal", "x": start_x, "y": start_y,
        "width": 96, "is_start": True,
    })

    prev_x = start_x
    y = start_y
    index = 0

    while y > top_y + 140:
        # Keep gaps and horizontal steps comfortably within the player's jump
        # envelope (144 px high, ~200 px wide per bounce)
        gap = rng.uniform(56, 88)
        y -= gap

        x = prev_x + rng.uniform(-120, 120)
        x = max(16, min(width - 16 - 64, x))

        platform_type = _pick_platform_type(rng, chapter, index)
        platform_width = 64
        if platform_type in ("normal", "spring") and rng.random() < 0.22:
            platform_width = 96

        platform = {
            "type": platform_type,
            "x": int(round(x)),
            "y": int(round(y)),
            "width": platform_width,
        }
        if platform_type == "moving":
            # Story levels use grid_size=1 (pixel coordinates) and the loader
            # multiplies "range" by grid_size, so this must be pixels — the
            # old 3-4 meant moving platforms in chapters barely moved at all.
            platform["range"] = rng.choice([96, 128])
            platform["speed"] = round(rng.uniform(1.6, 2.6), 1)
        platforms.append(platform)

        prev_x = x

        # Coins float above some platforms
        if rng.random() < 0.4:
            coins.append({
                "x": int(round(x + platform_width / 2 - 9)),
                "y": int(round(y - 46)),
            })

        # Enemies: ground types stand ON their platform (the old code put
        # every enemy 80 px above it, so slugs/snakes patrolled in mid-air);
        # flying types hover above the path.
        if chapter["enemies"] and index > 4 and index % chapter["enemy_every"] == 0:
            enemy_type = rng.choice(chapter["enemy_types"])
            # Ground enemies stand on their platform, so only stable
            # platforms can host them: moving ones slide away, breakable /
            # disappearing / sand ones vanish under the enemy — either way
            # the slug or snake would patrol in mid-air for the rest of
            # the run. Use the next flying type instead (no rng call:
            # keeps the rest of the layout unchanged).
            if enemy_type in ("slug", "snake") and platform_type in (
                    "moving", "breakable", "disappearing", "sand"):
                types = chapter["enemy_types"]
                idx = types.index(enemy_type)
                for step in range(1, len(types) + 1):
                    candidate = types[(idx + step) % len(types)]
                    if candidate not in ("slug", "snake"):
                        enemy_type = candidate
                        break
            enemy_data = {"type": enemy_type}
            if enemy_type == "slug":
                ex, ey = x + platform_width / 2 - 15, y - 20
                # The slug patrols symmetrically around its start_x; the
                # default +-60px range walked it straight off 64px-wide
                # platforms. Shrink the patrol to the platform it stands on
                # (same rule the endless spawner already uses).
                enemy_data["patrol_range"] = max(
                    0, (platform_width - 30) // 2)
            elif enemy_type == "snake":
                # Snake patrols from start_x across the platform width.
                ex, ey = x, y - 15
                # Without this the snake used the 70px default and walked
                # off the end of 64px platforms.
                enemy_data["platform_width"] = platform_width
            else:
                ex, ey = x + platform_width / 2 - 20, y - 80
            enemy_data["x"] = int(round(ex))
            enemy_data["y"] = int(round(ey))
            enemies.append(enemy_data)

        # Powerups
        if index > 0 and index % chapter["powerup_every"] == 0 and chapter["powerups"]:
            powerups.append({
                "type": rng.choice(chapter["powerups"]),
                "x": int(round(x + platform_width / 2 - 12)),
                "y": int(round(y - 44)),
            })

        index += 1

    # Finish flag: reachable straight from the last platform
    finish_platform_x = max(24, min(width - 24 - 96, prev_x))
    finish_y = y - 110
    platforms.append({
        "type": "normal",
        "x": int(round(finish_platform_x)),
        "y": int(round(finish_y)),
        "width": 96,
        "is_finish": True,
    })

    # A couple of coins leading up to the flag
    for step in range(3):
        coins.append({
            "x": int(round(finish_platform_x + 32)),
            "y": int(round(finish_y - 40 - step * 34)),
        })

    data = {
        "name": f"Chapter {level_num}",
        "author": "botyarajump",
        "version": LEVEL_VERSION,
        "grid_size": 1,  # story levels use exact pixel coordinates
        "background_theme": chapter["theme"],
        "height": get_level_height(level_num),
        "platforms": platforms,
        "enemies": enemies,
        "coins": coins,
        "powerups": powerups,
        "finish_y": int(round(finish_y)),
        "star_scores": chapter["star_scores"],
        "meta": {
            "chapter": level_num,
            "seconds": chapter["seconds"],
            "title_key": chapter["title_key"],
            "desc_key": chapter["desc_key"],
        },
    }
    return data


def get_story_level(level_num):
    """Get level data for a chapter (cached). Always returns valid data."""
    if level_num not in _LEVEL_CACHE:
        _LEVEL_CACHE[level_num] = _build_level(level_num)
    return _LEVEL_CACHE[level_num]


def _file_is_current(path):
    """True if the bundled level file exists and matches the current version."""
    import json

    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return isinstance(data, dict) and data.get("version", 0) >= LEVEL_VERSION
    except (OSError, ValueError):
        return False


def generate_default_levels():
    """Write the generated story levels to disk (keeping files up to date)."""
    import json

    try:
        os.makedirs(STORY_LEVELS_DIR, exist_ok=True)
    except OSError:
        return

    for chapter in STORY_CHAPTERS:
        num = chapter["num"]
        filepath = os.path.join(STORY_LEVELS_DIR, f"level_{num}.json")
        if _file_is_current(filepath):
            continue
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(get_story_level(num), f, indent=1, ensure_ascii=False)
        except OSError:
            pass


def load_story_level(level_num):
    """Load a story level from disk when possible, else generate it."""
    import json

    filepath = os.path.join(STORY_LEVELS_DIR, f"level_{level_num}.json")
    if _file_is_current(filepath):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            if data.get("platforms"):
                return data
        except (OSError, ValueError):
            pass
    return get_story_level(level_num)
