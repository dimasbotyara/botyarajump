"""Save file: atomic writes, backups, corruption recovery, forward compatibility."""

import json
import os

import settings
from settings import SaveManager, deep_merge, get_default_save_data


def test_roundtrip_persists_values(tmp_path, monkeypatch):
    path = tmp_path / "save_data.json"
    monkeypatch.setattr(settings, "SAVE_FILE", str(path))

    first = SaveManager()
    first.data["coins"] = 1234
    first.data["mode_high_scores"]["classic"] = 99
    first.save()

    second = SaveManager()
    assert second.data["coins"] == 1234
    assert second.data["mode_high_scores"]["classic"] == 99


def test_save_is_valid_json_and_leaves_no_temp_files(tmp_path, monkeypatch):
    path = tmp_path / "save_data.json"
    monkeypatch.setattr(settings, "SAVE_FILE", str(path))

    manager = SaveManager()
    manager.data["coins"] = 5
    manager.save()

    with open(path, encoding="utf-8") as f:
        assert json.load(f)["coins"] == 5

    leftovers = [p for p in os.listdir(tmp_path) if p.endswith(".tmp")]
    assert leftovers == []


def test_corrupt_main_file_recovers_from_backup(tmp_path, monkeypatch):
    path = tmp_path / "save_data.json"
    monkeypatch.setattr(settings, "SAVE_FILE", str(path))

    manager = SaveManager()
    manager.data["coins"] = 777
    manager.save()
    manager.data["coins"] = 888
    manager.save()  # the previous version (777) is now in .bak

    # Simulate a crash in the middle of a write
    with open(path, "w", encoding="utf-8") as f:
        f.write('{"coins": 88')

    recovered = SaveManager()
    assert recovered.data["coins"] == 777
    # And the recovered data is written back as the main file
    with open(path, encoding="utf-8") as f:
        assert json.load(f)["coins"] == 777


def test_corrupt_without_backup_falls_back_to_defaults_and_keeps_evidence(
    tmp_path, monkeypatch
):
    path = tmp_path / "save_data.json"
    monkeypatch.setattr(settings, "SAVE_FILE", str(path))
    path.write_text("not json at all", encoding="utf-8")

    manager = SaveManager()
    assert manager.data["coins"] == get_default_save_data()["coins"]
    assert os.path.exists(str(path) + ".corrupt")


def test_old_save_gains_new_keys():
    old = {"coins": 42}
    merged = deep_merge(get_default_save_data(), old)
    assert merged["coins"] == 42
    assert "mode_high_scores" in merged
    assert "settings" in merged and "controls" in merged["settings"]


def test_broken_save_types_do_not_crash(tmp_path, monkeypatch):
    path = tmp_path / "save_data.json"
    monkeypatch.setattr(settings, "SAVE_FILE", str(path))
    path.write_text('[1, 2, 3]', encoding="utf-8")

    manager = SaveManager()
    assert isinstance(manager.data, dict)
    assert "coins" in manager.data
