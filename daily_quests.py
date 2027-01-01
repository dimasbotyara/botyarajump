"""
botyarajump - Daily Quests & Challenges Manager
Generates daily quests, tracks progress, and grants coin rewards.
"""

import datetime
import random
import time
from settings import save_manager


QUEST_POOL = [
    {
        "id": "score_1000",
        "title_ru": "Набери 1000 очков",
        "title_en": "Score 1,000 points",
        "target": 1000,
        "reward": 100,
        "type": "score"
    },
    {
        "id": "score_2500",
        "title_ru": "Набери 2500 очков",
        "title_en": "Score 2,500 points",
        "target": 2500,
        "reward": 200,
        "type": "score"
    },
    {
        "id": "coins_30",
        "title_ru": "Собери 30 монет",
        "title_en": "Collect 30 coins",
        "target": 30,
        "reward": 80,
        "type": "coins"
    },
    {
        "id": "coins_60",
        "title_ru": "Собери 60 монет",
        "title_en": "Collect 60 coins",
        "target": 60,
        "reward": 150,
        "type": "coins"
    },
    {
        "id": "kill_5_enemies",
        "title_ru": "Победи 5 врагов",
        "title_en": "Defeat 5 enemies",
        "target": 5,
        "reward": 120,
        "type": "kills"
    },
    {
        "id": "land_50_platforms",
        "title_ru": "Прыгни на 50 платформ",
        "title_en": "Land on 50 platforms",
        "target": 50,
        "reward": 90,
        "type": "platforms"
    },
    {
        "id": "land_10_special",
        "title_ru": "Прыгни на 10 пружин или порталов",
        "title_en": "Land on 10 springs or portals",
        "target": 10,
        "reward": 110,
        "type": "special_platforms"
    }
]


class DailyQuestManager:
    """Manages daily quests."""

    def __init__(self):
        self.quests = []
        self._last_score_save = 0.0
        self._date = None
        self.check_and_load_quests()

    @staticmethod
    def _sanitize_quests(saved_quests):
        """Return a usable quest list, or None if the saved data is junk.

        The saved quests come from a JSON file the player (or a crash
        mid-write) may have mangled: entries missing ``type`` used to
        crash every ``on_*`` callback with KeyError, and a non-dict
        ``daily_quests_data`` crashed the manager at import time.
        """
        if not isinstance(saved_quests, list):
            return None

        by_id = {q["id"]: q for q in QUEST_POOL}
        clean = []
        for entry in saved_quests:
            if not isinstance(entry, dict) or "id" not in entry:
                continue
            template = by_id.get(entry["id"], {})
            quest = {
                "id": entry["id"],
                "title_ru": entry.get("title_ru", template.get("title_ru", "")),
                "title_en": entry.get("title_en", template.get("title_en", "")),
                "target": template.get("target", 0),
                "current": 0,
                "reward": template.get("reward", 0),
                "type": template.get("type", ""),
                "completed": False,
                "claimed": False,
            }
            for key in ("target", "current", "reward"):
                try:
                    quest[key] = int(entry.get(key, quest[key]))
                except (TypeError, ValueError):
                    pass
            quest["completed"] = bool(entry.get("completed", False))
            quest["claimed"] = bool(entry.get("claimed", False))
            if quest["type"]:
                clean.append(quest)
        return clean or None

    def _ensure_today(self):
        """Regenerate the quests if the calendar rolled over mid-session.

        The date was only checked once at startup: a game left running
        past midnight kept tracking (and saving) yesterday's quests
        under today's date, so the fresh day's progress was lost on
        the next load.
        """
        today_str = datetime.date.today().isoformat()
        if getattr(self, "_date", None) != today_str:
            self.check_and_load_quests()

    def check_and_load_quests(self):
        """Check current date and load or generate 3 daily quests."""
        today_str = datetime.date.today().isoformat()
        self._date = today_str
        saved = save_manager.save_data.get("daily_quests_data", {})
        if not isinstance(saved, dict):
            saved = {}

        sanitized = None
        if saved.get("date") == today_str and "quests" in saved:
            sanitized = self._sanitize_quests(saved["quests"])

        if sanitized is not None:
            self.quests = sanitized
        else:
            selected = random.sample(QUEST_POOL, 3)
            self.quests = []
            for q in selected:
                self.quests.append({
                    "id": q["id"],
                    "title_ru": q["title_ru"],
                    "title_en": q["title_en"],
                    "target": q["target"],
                    "current": 0,
                    "reward": q["reward"],
                    "type": q["type"],
                    "completed": False,
                    "claimed": False
                })
            self._save()

    def _save(self):
        """Save quest state to save_data.json."""
        today_str = datetime.date.today().isoformat()
        save_manager.save_data["daily_quests_data"] = {
            "date": today_str,
            "quests": self.quests
        }
        save_manager.save()

    # NOTE: every on_* callback used to call _save() unconditionally, and
    # on_score() runs from the game loop at ~60 calls/second. That meant a full
    # json.dump + fsync + backup copy *every frame* — the real cause of the
    # 40-50 FPS cap reported on both machines. Now a save only happens when a
    # quest value actually changes, and the score is throttled.
    SCORE_SAVE_INTERVAL = 2.0  # seconds between score-driven writes

    def _tick_score_save(self):
        """Rate-limit persisting score progress."""
        now = time.time()
        if now - getattr(self, "_last_score_save", 0.0) >= self.SCORE_SAVE_INTERVAL:
            self._last_score_save = now
            self._save()

    def on_score(self, score):
        """Update score quests."""
        self._ensure_today()
        changed = False
        for q in self.quests:
            if q["type"] == "score" and not q["completed"]:
                if score > q["current"]:
                    q["current"] = score
                    changed = True
                if q["current"] >= q["target"]:
                    q["completed"] = True
                    changed = True
        if changed:
            self._tick_score_save()

    def on_coin(self, amount=1):
        """Update coin quests."""
        self._ensure_today()
        changed = False
        for q in self.quests:
            if q["type"] == "coins" and not q["completed"]:
                q["current"] += amount
                changed = True
                if q["current"] >= q["target"]:
                    q["completed"] = True
        if changed:
            self._save()

    def on_kill(self, amount=1):
        """Update enemy kill quests."""
        self._ensure_today()
        changed = False
        for q in self.quests:
            if q["type"] == "kills" and not q["completed"]:
                q["current"] += amount
                changed = True
                if q["current"] >= q["target"]:
                    q["completed"] = True
        if changed:
            self._save()

    def on_platform(self, ptype):
        """Update platform landing quests."""
        self._ensure_today()
        changed = False
        for q in self.quests:
            if q["type"] == "platforms" and not q["completed"]:
                q["current"] += 1
                changed = True
                if q["current"] >= q["target"]:
                    q["completed"] = True
            elif q["type"] == "special_platforms" and not q["completed"]:
                if ptype in ("spring", "portal"):
                    q["current"] += 1
                    changed = True
                    if q["current"] >= q["target"]:
                        q["completed"] = True
        if changed:
            self._save()

    def claim_reward(self, quest_index):
        """Claim coins for a completed quest."""
        self._ensure_today()
        if 0 <= quest_index < len(self.quests):
            q = self.quests[quest_index]
            if q["completed"] and not q["claimed"]:
                q["claimed"] = True
                save_manager.add_coins(q["reward"])
                self._save()
                return q["reward"]
        return 0


quest_manager = DailyQuestManager()
