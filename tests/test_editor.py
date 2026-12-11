"""Level editor usability helpers: undo, brush width, import/export, help."""

import pygame
import pytest

import settings
from level_editor import EditorTool, LevelEditor, PlacedObject


@pytest.fixture
def editor():
    return LevelEditor(480, 800)


def _key(key, mods=0):
    return pygame.event.Event(pygame.KEYDOWN, {"key": key, "mod": mods,
                                               "unicode": "", "scancode": 0})


def test_reset_places_a_start_platform(editor):
    editor.reset()
    assert len(editor.objects) == 1
    assert editor.objects[0].obj_type == EditorTool.PLATFORM_NORMAL


def test_placing_objects_can_be_undone(editor):
    editor.reset()
    before = len(editor.objects)

    editor._place_at_grid(3, 10)
    assert len(editor.objects) == before + 1

    editor.undo()
    assert len(editor.objects) == before


def test_undo_restores_erased_objects(editor):
    editor.reset()
    editor._place_at_grid(3, 10)
    count = len(editor.objects)
    target = editor.objects[-1]

    editor._erase_at(target.grid_x, target.grid_y)
    assert len(editor.objects) == count - 1

    editor.undo()
    assert len(editor.objects) == count


def test_undo_with_empty_history_is_safe(editor):
    editor.reset()
    editor.undo_stack.clear()
    editor.undo()  # must not raise
    assert editor.objects


def test_brush_width_is_used_for_new_platforms(editor):
    editor.reset()
    editor.brush_width = 5
    editor._place_at_grid(2, 20)
    assert editor.objects[-1].properties["width"] == 5


def test_width_can_be_changed_with_brackets(editor):
    editor.reset()
    editor.selected_object = editor.objects[0]
    start = editor.selected_object.properties["width"]

    editor._change_width(1)
    assert editor.selected_object.properties["width"] == start + 1

    editor.handle_event(_key(pygame.K_LEFTBRACKET))
    assert editor.selected_object.properties["width"] == start


def test_width_is_clamped(editor):
    editor.reset()
    editor.selected_object = editor.objects[0]
    for _ in range(30):
        editor._change_width(1)
    assert editor.selected_object.properties["width"] <= 12

    for _ in range(30):
        editor._change_width(-1)
    assert editor.selected_object.properties["width"] >= 1


def test_f1_toggles_the_help_overlay(editor):
    editor.reset()
    assert not editor.show_help

    editor.handle_event(_key(pygame.K_F1))
    assert editor.show_help

    editor.handle_event(_key(pygame.K_ESCAPE))
    assert not editor.show_help


def test_escape_leaves_the_editor(editor):
    editor.reset()
    assert editor.handle_event(_key(pygame.K_ESCAPE)) == "back"


def test_ctrl_z_undoes(editor):
    editor.reset()
    editor._place_at_grid(6, 12)
    count = len(editor.objects)

    editor.handle_event(_key(pygame.K_z, mods=pygame.KMOD_LCTRL))
    assert len(editor.objects) == count - 1


def test_export_roundtrip_keeps_objects(editor):
    editor.reset()
    editor._place_at_grid(4, 15)
    editor._place_object(EditorTool.ENEMY_SLUG, 5, 14)
    editor.start_pos = (4, 18)
    editor.finish_pos = (6, 2)

    data = editor.export_level_data()
    restored = LevelEditor(480, 800)
    restored._import_level_data(data)

    assert len(restored.objects) == len(editor.objects)
    assert restored.start_pos == editor.start_pos
    assert restored.finish_pos == editor.finish_pos


def test_exported_level_can_be_loaded_by_the_game(game):
    editor = LevelEditor(480, 800)
    editor.reset()
    editor._place_at_grid(4, 15)
    editor.start_pos = (4, 17)

    data = editor.export_level_data()
    assert game.start_custom_level({"filepath": _write_level(data)})


def _write_level(data, tmp_path=None):
    import json
    import tempfile

    path = (tmp_path or tempfile.mkdtemp()) / "level.json" \
        if tmp_path else __import__("os").path.join(
            tempfile.mkdtemp(), "level.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)
    return path


def test_editor_draws_without_errors(editor):
    editor.reset()
    surface = pygame.Surface((480, 800))
    editor.draw(surface)

    editor.show_help = True
    editor.draw(surface)

    editor.selected_object = editor.objects[0]
    editor.show_help = False
    editor.draw(surface)


def test_help_overlay_blocks_editing(editor):
    editor.reset()
    count = len(editor.objects)
    editor.show_help = True

    editor.handle_event(pygame.event.Event(
        pygame.MOUSEBUTTONDOWN, {"pos": (300, 400), "button": 1}))

    assert len(editor.objects) == count
    assert not editor.show_help
