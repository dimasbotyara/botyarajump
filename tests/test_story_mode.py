"""Story mode: level geometry, progression, stars and the unlock rule."""

import os

import pytest

import settings
import story_mode
from story_mode import (
    CLIMB_SPEED, LEVEL_VERSION, STORY_CHAPTERS, UNLOCK_PROGRESS,
    calculate_stars, get_story_level, load_story_level,
)


def _platforms(level):
    return level["platforms"]


def test_five_chapters_with_growing_length():
    assert len(STORY_CHAPTERS) == 5
    seconds = [c["seconds"] for c in STORY_CHAPTERS]
    assert seconds == sorted(seconds)
    assert seconds[0] <= 90
    assert seconds[-1] >= 150


@pytest.mark.parametrize("chapter", [1, 2, 3, 4, 5])
def test_level_has_start_platform_and_finish_flag(chapter):
    level = get_story_level(chapter)

    assert level["version"] == LEVEL_VERSION
    assert level["platforms"], "story levels must contain platforms"
    starts = [p for p in level["platforms"] if p.get("is_start")]
    assert len(starts) == 1

    start = starts[0]
    assert start["y"] > 0
    # The spawn platform sits at the bottom of the level
    assert start["y"] == max(p["y"] for p in level["platforms"])

    # The finish flag platform is the highest point of the level
    assert level["finish_y"] == min(p["y"] for p in level["platforms"])


@pytest.mark.parametrize("chapter", [1, 2, 3, 4, 5])
def test_consecutive_platforms_are_within_jump_reach(chapter):
    """No platform may require an impossible jump."""
    plats = _platforms(get_story_level(chapter))

    for lower, upper in zip(plats, plats[1:]):
        dy = lower["y"] - upper["y"]
        assert dy > 0, "platforms must climb upwards"
        assert dy <= 110, f"gap of {dy}px is higher than a jump"

        # Horizontal step, measured between platform centres
        cx_lower = lower["x"] + lower.get("width", 64) / 2
        cx_upper = upper["x"] + upper.get("width", 64) / 2
        assert abs(cx_upper - cx_lower) <= 190, "platform placed out of reach"


@pytest.mark.parametrize("chapter", [1, 2, 3, 4, 5])
def test_level_length_matches_target_duration(chapter):
    level = get_story_level(chapter)
    chapter_def = next(c for c in STORY_CHAPTERS if c["num"] == chapter)

    start_y = max(p["y"] for p in level["platforms"])
    height = start_y - level["finish_y"]
    seconds = height / CLIMB_SPEED
    target = chapter_def["seconds"]

    # Within 35% of the target (the average player is not exactly CLIMB_SPEED)
    assert target * 0.65 <= seconds <= target * 1.35


@pytest.mark.parametrize("chapter", [1, 2, 3, 4, 5])
def test_levels_are_complete_and_have_content(chapter):
    level = get_story_level(chapter)

    assert level["coins"], "every chapter should reward exploring"
    assert level["star_scores"] == sorted(level["star_scores"])

    if chapter == 1:
        # The first chapter is a calm warm-up
        assert len(level["enemies"]) == 0
    else:
        assert level["enemies"], "later chapters add enemies"


def test_levels_are_deterministic():
    first = get_story_level(3)
    story_mode._LEVEL_CACHE.pop(3, None)
    second = get_story_level(3)
    assert first == second


def test_stars_reward_speed_and_completion():
    # Finishing fast is worth three stars, slow completion at least one
    assert calculate_stars(1, 45, True, 1.0) == 3
    assert calculate_stars(1, 999, True, 1.0) >= 1
    # Falling never yields the full reward
    assert calculate_stars(1, 10, False, 1.0) <= 1


def test_failed_run_gives_a_star_only_after_half_way():
    assert calculate_stars(1, 10, False, UNLOCK_PROGRESS - 0.01) == 0
    assert calculate_stars(1, 10, False, UNLOCK_PROGRESS) >= 1


def test_load_story_level_regenerates_old_files(tmp_path, monkeypatch):
    monkeypatch.setattr(story_mode, "STORY_LEVELS_DIR", str(tmp_path))
    story_mode._LEVEL_CACHE.clear()
    path = tmp_path / "level_1.json"
    path.write_text('{"version": 1, "platforms": []}', encoding="utf-8")

    level = load_story_level(1)

    assert level["version"] == LEVEL_VERSION
    assert level["platforms"]


def test_load_story_level_uses_current_file(tmp_path, monkeypatch):
    monkeypatch.setattr(story_mode, "STORY_LEVELS_DIR", str(tmp_path))
    story_mode._LEVEL_CACHE.clear()
    story_mode.generate_default_levels()

    for num in range(1, 6):
        assert os.path.exists(tmp_path / f"level_{num}.json")

    level = load_story_level(2)
    assert level["version"] == LEVEL_VERSION


def test_completing_a_chapter_unlocks_the_next(isolated_save):
    assert isolated_save.story_progress["unlocked_level"] == 1

    isolated_save.complete_story_level(1, 3)

    assert isolated_save.story_progress["unlocked_level"] == 2
    assert isolated_save.story_progress["stars"]["1"] == 3


def test_unlock_is_capped_after_the_last_chapter(isolated_save):
    isolated_save.complete_story_level(5, 3)
    assert isolated_save.story_progress["unlocked_level"] == 6


def test_stars_are_kept_at_the_best_result(isolated_save):
    isolated_save.complete_story_level(1, 1)
    isolated_save.complete_story_level(1, 3)
    assert isolated_save.story_progress["stars"]["1"] == 3

    isolated_save.complete_story_level(1, 1)
    assert isolated_save.story_progress["stars"]["1"] == 3


def test_chapter_names_are_localized():
    from localization import get_text

    for chapter in STORY_CHAPTERS:
        assert get_text(chapter["title_key"])
        assert get_text(chapter["desc_key"])
        assert get_text(chapter["title_key"]) not in ("story_ch1_title",)
