"""
botyarajump - UI System
Main menu, HUD, settings, pause screen, game over, statistics, custom levels.
"""

import pygame
import math
import os
import json

from settings import save_manager, DEFAULT_WIDTH, DEFAULT_HEIGHT, CUSTOM_LEVELS_DIR, STORY_LEVELS_DIR
from localization import get_text, get_key_display_name
from keyprompts import keyprompts
from renderer import font_manager, sprite_renderer
from icons import icons
from credits import CREDIT_SECTIONS, VERSION_TAG
from utils import (
    draw_rounded_rect, draw_text_with_alpha, draw_button,
    draw_slider, draw_toggle, point_in_rect, create_surface_with_alpha,
    format_time, open_folder, open_url, key_name_to_key, darken_color,
    lighten_color, get_mouse_pos
)


# Lucide glyphs sit in a 24px box, but some of them (an eye, a volume bar) are
# optically smaller than icons like the wrench. They are drawn a bit larger in
# the settings rows so the icon column looks even.
_SETTINGS_ICON_SIZES = {
    "eye": 21,
    "volume-2": 21,
}


class UIState:
    """Enum for UI screens."""
    LANGUAGE_SELECT = "language_select"
    MAIN_MENU = "main_menu"
    PLAYING = "playing"
    PAUSED = "paused"
    GAME_OVER = "game_over"
    SETTINGS = "settings"
    CONTROLS = "controls"
    SHOP = "shop"
    ACHIEVEMENTS = "achievements"
    STATISTICS = "statistics"
    STORY_SELECT = "story_select"
    STORY_PLAYING = "story_playing"
    STORY_COMPLETE = "story_complete"
    LEVEL_EDITOR = "level_editor"
    CUSTOM_LEVELS = "custom_levels"
    DAILY_QUESTS = "daily_quests"
    MODE_SELECT = "mode_select"
    CREDITS = "credits"


class Button:
    """Simple button helper."""

    def __init__(self, x, y, w, h, text, color=(80, 100, 140), text_color=(255, 255, 255),
                 font_size=18):
        self.rect = pygame.Rect(x, y, w, h)
        self.text = text
        self.color = color
        self.text_color = text_color
        self.font_size = font_size
        self.hovered = False

    def update_hover(self, mouse_pos):
        self.hovered = self.rect.collidepoint(mouse_pos)

    def draw(self, surface, alpha=255):
        draw_button(surface, self.text, font_manager.get_font(self.font_size),
                     (self.rect.x, self.rect.y, self.rect.w, self.rect.h),
                     self.color, self.text_color, self.hovered, alpha)

    def is_clicked(self, mouse_pos):
        return self.rect.collidepoint(mouse_pos)


class UI:
    """Main UI manager."""

    def __init__(self, screen_width, screen_height):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.state = UIState.LANGUAGE_SELECT

        # Settings rebind state
        self._rebinding = False
        self._rebind_action = None
        self._rebind_slot = None

        # Settings scroll
        self.settings_scroll = 0
        self.settings_max_scroll = 0

        # Achievements scroll
        self.ach_scroll = 0
        self.ach_max_scroll = 0

        # Buttons rebuilt on every draw; handlers must survive a click
        # that arrives before the first draw of their screen (the event
        # loop processes input before drawing). handle_main_menu /
        # handle_pause used to raise AttributeError in that case.
        self._menu_buttons = []
        self._pause_buttons = []

        # Stats scroll
        self.stats_scroll = 0
        self.stats_max_scroll = 0
        # Custom-levels list scroll (the list used to draw every level
        # from y=60 downwards with no scrolling, so levels past the
        # bottom of the screen could never be reached)
        self.custom_scroll = 0
        self.custom_max_scroll = 0
        self.credits_scroll = 0
        self.credits_max_scroll = 0
        self._credit_rects = []
        self._credits_hover_url = None
        self.mode_scroll = 0

        # Custom levels list
        self.custom_level_files = []

        # Slider dragging
        self._dragging_slider = None
        self._settings_slider_tracks = {}

        # Stored game results for game over screen
        self.game_over_data = {}

        # Animation timers
        self._anim_time = 0
        self._menu_bg_offset = 0

    def update(self, dt):
        """Update UI animations."""
        self._anim_time += dt
        self._menu_bg_offset += dt * 20

    def resize(self, width, height):
        """Handle screen resize."""
        self.screen_width = width
        self.screen_height = height

    # ==================================================
    # LANGUAGE SELECT
    # ==================================================

    def draw_language_select(self, surface):
        """Draw language selection screen."""
        surface.fill((30, 30, 50))

        # Title
        title = "Select Language / Выберите язык"
        title_font = font_manager.get_font(24)
        title_surf = title_font.render(title, True, (255, 255, 255))
        surface.blit(title_surf,
                     (self.screen_width // 2 - title_surf.get_width() // 2, 100))

        # Game logo text
        logo_font = font_manager.get_font(40)
        logo_surf = logo_font.render("botyarajump", True, (100, 220, 100))
        surface.blit(logo_surf,
                     (self.screen_width // 2 - logo_surf.get_width() // 2, 30))

        # English button
        btn_w = 200
        btn_h = 50
        btn_x = self.screen_width // 2 - btn_w // 2

        mx, my = get_mouse_pos()
        en_rect = pygame.Rect(btn_x, 200, btn_w, btn_h)
        ru_rect = pygame.Rect(btn_x, 270, btn_w, btn_h)

        draw_button(surface, "English", font_manager.get_font(20),
                     (btn_x, 200, btn_w, btn_h), (60, 100, 160),
                     hover=en_rect.collidepoint(mx, my))

        draw_button(surface, "Русский", font_manager.get_font(20),
                     (btn_x, 270, btn_w, btn_h), (60, 100, 160),
                     hover=ru_rect.collidepoint(mx, my))

    def handle_language_select(self, event):
        """Handle language selection. Returns True if language selected."""
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button != 1:
                return False
            mx, my = event.pos
            btn_w = 200
            btn_x = self.screen_width // 2 - btn_w // 2

            if pygame.Rect(btn_x, 200, btn_w, 50).collidepoint(mx, my):
                save_manager.set_language("en")
                return True
            elif pygame.Rect(btn_x, 270, btn_w, 50).collidepoint(mx, my):
                save_manager.set_language("ru")
                return True
        return False

    # ==================================================
    # MAIN MENU
    # ==================================================

    def draw_main_menu(self, surface):
        """Draw main menu."""
        # Animated background
        theme = save_manager.equipped.get("theme", "day")
        sprite_renderer.draw_background(surface, theme, self._menu_bg_offset,
                                         self.screen_width, self.screen_height)

        # Darken overlay
        overlay = create_surface_with_alpha(self.screen_width, self.screen_height)
        overlay.fill((0, 0, 0, 80))
        surface.blit(overlay, (0, 0))

        # Title with bounce
        bounce = math.sin(self._anim_time * 2) * 5
        logo_font = font_manager.get_title_font(40)
        logo_surf = logo_font.render("botyarajump", True, (100, 220, 100))
        surface.blit(logo_surf,
                     (self.screen_width // 2 - logo_surf.get_width() // 2,
                      30 + int(bounce)))

        # High score
        hs_font = font_manager.get_mono_font(15)
        hs_text = f"{get_text('hud_high_score')}: {save_manager.high_score}"
        hs_surf = hs_font.render(hs_text, True, (255, 215, 0))
        surface.blit(hs_surf,
                     (self.screen_width // 2 - hs_surf.get_width() // 2, 78))

        # Coins (icon + amount)
        coins_text = f"{save_manager.coins}"
        coins_surf = hs_font.render(coins_text, True, (255, 215, 0))
        coins_w = coins_surf.get_width() + 22
        coins_x = self.screen_width // 2 - coins_w // 2
        icons.draw(surface, "coins", (coins_x, 99), 15, (255, 215, 0))
        surface.blit(coins_surf, (coins_x + 22, 98))

        # Menu buttons
        btn_w = 220
        btn_h = 38
        btn_x = self.screen_width // 2 - btn_w // 2
        start_y = 135
        gap = 44

        mx, my = get_mouse_pos()

        buttons = [
            (get_text("menu_play"), (60, 140, 60), "play"),
            (get_text("menu_story"), (60, 100, 140), "story"),
            (get_text("menu_shop"), (140, 100, 40), "shop"),
            (get_text("menu_quests"), (140, 80, 100), "quests"),
            (get_text("menu_achievements"), (120, 80, 140), "achievements"),
            (get_text("menu_statistics"), (80, 100, 120), "statistics"),
            (get_text("menu_editor"), (100, 80, 60), "editor"),
            (get_text("menu_custom_levels"), (80, 80, 100), "custom_levels"),
            (get_text("menu_settings"), (80, 80, 100), "settings"),
            (get_text("menu_credits"), (70, 90, 120), "credits"),
            (get_text("menu_quit"), (120, 50, 50), "quit"),
        ]

        self._menu_buttons = []
        for i, (text, color, icon) in enumerate(buttons):
            y = start_y + i * gap
            rect = pygame.Rect(btn_x, y, btn_w, btn_h)
            hover = rect.collidepoint(mx, my)
            draw_button(surface, text, font_manager.get_bold_font(15),
                        (btn_x, y, btn_w, btn_h), color, hover=hover, icon=icon)
            self._menu_buttons.append(rect)

        # Version tag (licences live on the Credits screen now)
        version_surf = font_manager.get_font(9).render(VERSION_TAG, True,
                                                       (205, 212, 232))
        version_surf.set_alpha(150)
        surface.blit(version_surf,
                     (self.screen_width - version_surf.get_width() - 8,
                      self.screen_height - version_surf.get_height() - 4))

    def handle_main_menu(self, event):
        """Handle main menu clicks. Returns action string or None."""
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button != 1:
                return None
            mx, my = event.pos
            actions = [
                "play", "story", "shop", "quests", "achievements", "statistics",
                "editor", "custom_levels", "settings", "credits", "quit"
            ]
            for i, rect in enumerate(self._menu_buttons):
                if rect.collidepoint(mx, my):
                    return actions[i]
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_RETURN:
                return "play"
            if event.key == pygame.K_ESCAPE:
                return "quit"
        return None

    # ==================================================
    # HUD (in-game)
    # ==================================================

    def draw_hud(self, surface, score, coins_session, high_score, height):
        """Draw in-game HUD."""
        opacity = save_manager.get_hud_opacity()
        if opacity <= 0:
            return

        font = font_manager.get_mono_font(17)
        small_font = font_manager.get_mono_font(12)

        # --- Score + high score (top left, on a dark pill) ---
        score_text = f"{get_text('hud_score')}: {score}"
        hs_text = f"{get_text('hud_high_score')}: {high_score}"

        # Keep the pill narrow enough not to collide with the story progress
        # panel that sits in the top centre.
        max_pill_text = 112
        score_surf = font.render(score_text, True, (255, 255, 255))
        for size in (14, 13, 12):
            if score_surf.get_width() <= max_pill_text:
                break
            score_surf = font_manager.get_mono_font(size).render(
                score_text, True, (255, 255, 255))

        hs_surf = small_font.render(hs_text, True, (215, 220, 235))
        for size in (11, 10):
            if hs_surf.get_width() <= max_pill_text:
                break
            hs_surf = font_manager.get_mono_font(size).render(
                hs_text, True, (215, 220, 235))

        pill_w = max(score_surf.get_width(), hs_surf.get_width()) + 18
        pill_h = 40
        pill = create_surface_with_alpha(pill_w, pill_h)
        pygame.draw.rect(pill, (14, 16, 26, min(150, opacity)),
                         (0, 0, pill_w, pill_h), border_radius=9)
        surface.blit(pill, (6, 6))

        score_surf.set_alpha(opacity)
        hs_surf.set_alpha(min(opacity, 200))
        surface.blit(score_surf, (15, 8))
        surface.blit(hs_surf, (15, 28))

        # --- Coins (top right, on a dark pill) ---
        coins_text = f"{coins_session}"
        coin_font = font_manager.get_mono_font(16)
        coin_surf = coin_font.render(coins_text, True, (255, 215, 0))
        coin_surf.set_alpha(opacity)

        pill_w = coin_surf.get_width() + 40
        pill = create_surface_with_alpha(pill_w, 32)
        pygame.draw.rect(pill, (14, 16, 26, min(150, opacity)),
                         (0, 0, pill_w, 32), border_radius=9)
        pill_x = self.screen_width - pill_w - 6
        surface.blit(pill, (pill_x, 6))

        icons.draw(surface, "coins", (pill_x + 8, 11), 18, (255, 215, 0),
                   alpha=opacity)
        surface.blit(coin_surf, (pill_x + 30, 8))

    # ==================================================
    # PAUSE
    # ==================================================

    def draw_pause(self, surface):
        """Draw pause overlay."""
        # Darken background
        overlay = create_surface_with_alpha(self.screen_width, self.screen_height)
        overlay.fill((0, 0, 0, 150))
        surface.blit(overlay, (0, 0))

        # Title
        title = get_text("pause_title")
        title_font = font_manager.get_title_font(32)
        title_surf = title_font.render(title, True, (255, 255, 255))
        surface.blit(title_surf,
                     (self.screen_width // 2 - title_surf.get_width() // 2, 150))

        # Buttons
        btn_w = 200
        btn_h = 45
        btn_x = self.screen_width // 2 - btn_w // 2
        mx, my = get_mouse_pos()

        buttons = [
            (get_text("pause_resume"), 260, (60, 140, 60), "play"),
            (get_text("pause_restart"), 320, (140, 120, 40), "rotate-ccw"),
            (get_text("pause_menu"), 380, (120, 50, 50), "house"),
        ]

        self._pause_buttons = []
        for text, y, color, icon in buttons:
            rect = pygame.Rect(btn_x, y, btn_w, btn_h)
            hover = rect.collidepoint(mx, my)
            draw_button(surface, text, font_manager.get_bold_font(17),
                        (btn_x, y, btn_w, btn_h), color, hover=hover, icon=icon)
            self._pause_buttons.append(rect)

    def handle_pause(self, event):
        """Handle pause screen. Returns 'resume', 'restart', 'menu', or None."""
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button != 1:
                return None
            mx, my = event.pos
            actions = ["resume", "restart", "menu"]
            for i, rect in enumerate(self._pause_buttons):
                if rect.collidepoint(mx, my):
                    return actions[i]

        if event.type == pygame.KEYDOWN:
            controls = save_manager.get_controls()
            pause_keys = controls.get("pause", ["K_ESCAPE", "K_p"])
            for key_name in pause_keys:
                k = key_name_to_key(key_name)
                if k and event.key == k:
                    return "resume"

        return None

    # ==================================================
    # GAME OVER
    # ==================================================

    def draw_game_over(self, surface):
        """Draw the game over / story results screen."""
        overlay = create_surface_with_alpha(self.screen_width, self.screen_height)
        overlay.fill((0, 0, 0, 185))
        surface.blit(overlay, (0, 0))

        data = self.game_over_data
        score = data.get("score", 0)
        high_score = data.get("high_score", 0)
        coins_earned = data.get("coins_earned", 0)
        is_new_record = data.get("is_new_record", False)
        is_story = data.get("story", False)

        mx, my = get_mouse_pos()

        if is_story:
            y_pos = self._draw_story_result(surface, data, coins_earned, mx, my)
        else:
            y_pos = 100
            title = get_text("gameover_title")
            title_surf = font_manager.get_title_font(34).render(title, True, (255, 80, 80))
            surface.blit(title_surf,
                         (self.screen_width // 2 - title_surf.get_width() // 2, y_pos))
            y_pos += 58

            score_text = f"{get_text('gameover_score')}: {score}"
            score_surf = font_manager.get_mono_font(26).render(score_text, True,
                                                               (255, 255, 255))
            surface.blit(score_surf,
                         (self.screen_width // 2 - score_surf.get_width() // 2, y_pos))
            y_pos += 40

            if is_new_record:
                pulse = int(200 + 55 * math.sin(self._anim_time * 5))
                record_surf = font_manager.get_bold_font(20).render(
                    get_text("gameover_new_record"), True, (255, pulse, 50))
                surface.blit(record_surf,
                             (self.screen_width // 2 - record_surf.get_width() // 2, y_pos))
                y_pos += 34
            else:
                best_surf = font_manager.get_mono_font(16).render(
                    f"{get_text('gameover_best')}: {high_score}", True, (200, 200, 200))
                surface.blit(best_surf,
                             (self.screen_width // 2 - best_surf.get_width() // 2, y_pos))
                y_pos += 30

            coins_surf = font_manager.get_mono_font(18).render(
                f"{get_text('gameover_coins_earned')}: {coins_earned}", True,
                (255, 215, 0))
            surface.blit(coins_surf,
                         (self.screen_width // 2 - coins_surf.get_width() // 2, y_pos))
            y_pos += 48

        # Buttons
        btn_w = 190
        btn_h = 46
        btn_x = self.screen_width // 2 - btn_w // 2
        retry_rect = pygame.Rect(btn_x, y_pos, btn_w, btn_h)
        menu_rect = pygame.Rect(btn_x, y_pos + 60, btn_w, btn_h)

        draw_button(surface, get_text("gameover_retry"), font_manager.get_bold_font(17),
                     (btn_x, y_pos, btn_w, btn_h), (60, 140, 60),
                     hover=retry_rect.collidepoint(mx, my), icon="rotate-ccw")
        draw_button(surface, get_text("gameover_menu"), font_manager.get_bold_font(17),
                     (btn_x, y_pos + 60, btn_w, btn_h), (80, 80, 100),
                     hover=menu_rect.collidepoint(mx, my), icon="house")

        self._gameover_retry_rect = retry_rect
        self._gameover_menu_rect = menu_rect

    def _draw_story_result(self, surface, data, coins_earned, mx, my):
        """Story result block; returns the Y where the buttons start."""
        from story_mode import get_chapter

        completed = data.get("completed", False)
        is_custom = data.get("custom", False)
        level_num = data.get("story_level", 1)
        chapter = None if is_custom else get_chapter(level_num)
        progress = data.get("story_progress", 0.0)
        stars = data.get("story_stars", 0)
        unlocked = data.get("story_unlocked")
        elapsed = data.get("story_time", 0.0)

        # Results panel keeps the text readable over the game world
        panel = pygame.Rect(18, 34, self.screen_width - 36, 420)
        panel_surf = create_surface_with_alpha(panel.w, panel.h)
        pygame.draw.rect(panel_surf, (26, 28, 42, 230),
                         (0, 0, panel.w, panel.h), border_radius=14)
        pygame.draw.rect(panel_surf, (90, 100, 150, 255),
                         (0, 0, panel.w, panel.h), width=2, border_radius=14)
        surface.blit(panel_surf, (panel.x, panel.y))

        y_pos = 56

        title_key = "story_complete" if completed else "story_failed"
        color = (120, 225, 140) if completed else (255, 110, 110)
        title_surf = font_manager.get_title_font(28).render(
            get_text(title_key), True, color)
        surface.blit(title_surf,
                     (self.screen_width // 2 - title_surf.get_width() // 2, y_pos))
        y_pos += 44

        if is_custom:
            # Custom levels have no chapter and no star rating: show the level
            # name (or a generic label for an unsaved editor test run) instead.
            label = data.get("custom_name") or get_text("menu_custom_levels")
            chapter_surf = font_manager.get_bold_font(15).render(
                label, True, (235, 238, 248))
            surface.blit(chapter_surf,
                         (self.screen_width // 2 - chapter_surf.get_width() // 2,
                          y_pos))
            y_pos += 34
        else:
            chapter_surf = font_manager.get_bold_font(15).render(
                get_text(chapter["title_key"]), True, (235, 238, 248))
            surface.blit(chapter_surf,
                         (self.screen_width // 2 - chapter_surf.get_width() // 2,
                          y_pos))
            y_pos += 34

        # Stars
        if completed:
            if not is_custom:
                total_stars_w = 3 * 40
                for i in range(3):
                    sprite_renderer.draw_star_rating(
                        surface,
                        self.screen_width // 2 - total_stars_w // 2 + 12 + i * 40,
                        y_pos, 26, i < stars)
                y_pos += 42
            time_text = f"{get_text('story_time')}: {format_time(elapsed)}"
            time_surf = font_manager.get_mono_font(14).render(time_text, True,
                                                              (215, 220, 235))
            surface.blit(time_surf,
                         (self.screen_width // 2 - time_surf.get_width() // 2, y_pos))
            y_pos += 30
        else:
            bar_w = self.screen_width - 120
            bar_x = 60
            pygame.draw.rect(surface, (55, 58, 76), (bar_x, y_pos, bar_w, 14),
                             border_radius=7)
            fill = int(bar_w * progress)
            if fill > 0:
                bar_color = (255, 205, 70) if progress >= 0.5 else (90, 200, 120)
                pygame.draw.rect(surface, bar_color, (bar_x, y_pos, fill, 14),
                                 border_radius=7)
            marker_x = bar_x + bar_w // 2
            pygame.draw.line(surface, (245, 245, 255), (marker_x, y_pos - 2),
                             (marker_x, y_pos + 16), 2)

            pct_surf = font_manager.get_mono_font(14).render(
                f"{get_text('story_progress')}: {int(progress * 100)}%", True,
                (230, 232, 242))
            surface.blit(pct_surf,
                         (self.screen_width // 2 - pct_surf.get_width() // 2,
                          y_pos + 20))
            y_pos += 42

            if not unlocked:
                hint_surf = font_manager.get_font(11).render(
                    get_text("story_attempt_unlock"), True, (180, 185, 205))
                surface.blit(hint_surf,
                             (self.screen_width // 2 - hint_surf.get_width() // 2,
                              y_pos))
                y_pos += 18

        # Unlocked chapter banner
        if unlocked:
            banner = pygame.Rect(30, y_pos, self.screen_width - 60, 40)
            draw_rounded_rect(surface, (48, 92, 60), banner, 10)
            pygame.draw.rect(surface, (255, 200, 80), banner, width=1, border_radius=10)
            icons.draw(surface, "unlock", (banner.x + 12, banner.centery), 18,
                       (255, 210, 90), center=False)
            text = (f"{get_text('story_new_chapter')} · "
                    f"{get_text('story_level')} {unlocked}")
            text_surf = font_manager.get_bold_font(13).render(text, True, (235, 245, 235))
            surface.blit(text_surf,
                         (banner.x + 38, banner.centery - text_surf.get_height() // 2))
            y_pos += 52

        # Coins earned
        icons.draw(surface, "coins", (self.screen_width // 2 - 46, y_pos + 2), 15,
                   (255, 215, 0))
        coins_surf = font_manager.get_mono_font(15).render(
            f"+{coins_earned}", True, (255, 215, 0))
        surface.blit(coins_surf, (self.screen_width // 2 - 24, y_pos + 1))
        y_pos += 34

        return y_pos

    def handle_game_over(self, event):
        """Handle game over screen. Returns 'retry', 'menu', or None."""
        if event.type == pygame.MOUSEBUTTONDOWN:
            mx, my = event.pos
            if hasattr(self, '_gameover_retry_rect'):
                if self._gameover_retry_rect.collidepoint(mx, my):
                    return "retry"
            if hasattr(self, '_gameover_menu_rect'):
                if self._gameover_menu_rect.collidepoint(mx, my):
                    return "menu"

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_RETURN or event.key == pygame.K_SPACE:
                return "retry"
            if event.key == pygame.K_ESCAPE:
                return "menu"

        return None

    # ==================================================
    # SETTINGS
    # ==================================================

    def draw_settings(self, surface):
        """Draw settings screen."""
        surface.fill((30, 30, 50))

        # Title
        title = get_text("settings_title")
        title_font = font_manager.get_title_font(24)
        title_surf = title_font.render(title, True, (255, 255, 255))
        surface.blit(title_surf,
                     (self.screen_width // 2 - title_surf.get_width() // 2, 15))

        # Back button
        mx, my = get_mouse_pos()
        back_rect = pygame.Rect(10, 10, 80, 35)
        draw_button(surface, get_text("menu_back"), font_manager.get_font(14),
                     (10, 10, 80, 35), (80, 80, 100),
                     hover=back_rect.collidepoint(mx, my))

        # Settings items
        y = 70 - int(self.settings_scroll)
        item_h = 50
        pad = 5
        content_x = 20
        content_w = self.screen_width - 40
        label_font = font_manager.get_font(15)
        value_font = font_manager.get_font(14)

        self._settings_rects = {}

        # Clip to content area
        content_top = 60
        clip_rect = pygame.Rect(0, content_top, self.screen_width,
                                 self.screen_height - content_top)
        surface.set_clip(clip_rect)

        # --- Language ---
        lang = save_manager.get_language()
        lang_text = "English" if lang == "en" else "Русский"
        self._draw_setting_row(surface, content_x, y, content_w, item_h,
                                get_text("settings_language"), lang_text,
                                "language", label_font, value_font, mx, my,
                                icon="languages")
        y += item_h + pad

        # --- Difficulty ---
        diff = save_manager.get_difficulty()
        diff_text = get_text(f"diff_{diff}")
        self._draw_setting_row(surface, content_x, y, content_w, item_h,
                                get_text("settings_difficulty"), diff_text,
                                "difficulty", label_font, value_font, mx, my,
                                icon="gauge")
        y += item_h + pad

        # --- HUD Opacity ---
        opacity = save_manager.get_hud_opacity()
        self._draw_setting_slider(surface, content_x, y, content_w, item_h,
                                   get_text("settings_hud_opacity"),
                                   opacity, 0, 255, "hud_opacity",
                                   label_font, mx, my, icon="eye")
        y += item_h + pad

        # --- Sound volume ---
        volume = save_manager.get_sound_volume()
        self._draw_setting_slider(surface, content_x, y, content_w, item_h,
                                   get_text("settings_sound"),
                                   volume, 0, 100, "sound_volume",
                                   label_font, mx, my, icon="volume-2")
        y += item_h + pad

        # --- Window resolution ---
        win_w, win_h = save_manager.get_resolution()
        self._draw_setting_row(surface, content_x, y, content_w, item_h,
                                get_text("settings_resolution"),
                                f"{win_w} x {win_h}", "resolution",
                                label_font, value_font, mx, my, icon="monitor")
        y += item_h + pad

        # --- Fullscreen ---
        fs = save_manager.is_fullscreen()
        self._draw_setting_toggle(surface, content_x, y, content_w, item_h,
                                   get_text("settings_fullscreen"),
                                   fs, "fullscreen", label_font, mx, my,
                                   icon="expand")
        y += item_h + pad

        # --- Show FPS ---
        fps = save_manager.settings.get("show_fps", False)
        self._draw_setting_toggle(surface, content_x, y, content_w, item_h,
                                   get_text("settings_show_fps"),
                                   fps, "show_fps", label_font, mx, my,
                                   icon="activity")
        y += item_h + pad

        # --- Controls button ---
        controls_rect = pygame.Rect(content_x, y, content_w, item_h)
        controls_hover = controls_rect.collidepoint(mx, my)
        draw_button(surface, get_text("settings_controls"), font_manager.get_bold_font(15),
                     (content_x, y, content_w, item_h), (70, 80, 120),
                     hover=controls_hover, icon="gamepad-2")
        self._settings_rects["controls_btn"] = controls_rect
        y += item_h + pad

        # --- Reset ---
        reset_rect = pygame.Rect(content_x, y, content_w, item_h)
        reset_hover = reset_rect.collidepoint(mx, my)
        draw_button(surface, get_text("settings_reset"), font_manager.get_bold_font(15),
                     (content_x, y, content_w, item_h), (140, 50, 50),
                     hover=reset_hover, icon="rotate-ccw")
        self._settings_rects["reset_btn"] = reset_rect
        y += item_h + pad

        self.settings_max_scroll = max(0, y + int(self.settings_scroll) - self.screen_height + 20)

        surface.set_clip(None)

    def _draw_setting_row(self, surface, x, y, w, h, label, value,
                           key, label_font, value_font, mx, my, icon=None):
        """Draw a settings row with clickable value."""
        rect = pygame.Rect(x, y, w, h)
        hover = rect.collidepoint(mx, my)
        bg = (55, 55, 75) if hover else (45, 45, 65)
        draw_rounded_rect(surface, bg, rect, 8)

        label_x = x + 10
        if icon:
            size = _SETTINGS_ICON_SIZES.get(icon, 18)
            icons.draw(surface, icon, (x + 10, y + h // 2 - size // 2), size,
                       (190, 195, 220))
            label_x = x + 36

        label_surf = label_font.render(label, True, (200, 200, 220))
        surface.blit(label_surf, (label_x, y + h // 2 - label_surf.get_height() // 2))

        value_surf = value_font.render(value, True, (150, 200, 255))
        surface.blit(value_surf, (x + w - value_surf.get_width() - 10,
                                   y + h // 2 - value_surf.get_height() // 2))

        self._settings_rects[key] = rect

    def _draw_setting_slider(self, surface, x, y, w, h, label,
                              value, min_val, max_val, key, label_font, mx, my,
                              icon=None):
        """Draw a settings slider. The whole row is a drag target."""
        row_rect = pygame.Rect(x, y, w, h)
        bg = (52, 54, 76) if row_rect.collidepoint(mx, my) else (45, 45, 65)
        draw_rounded_rect(surface, bg, row_rect, 8)

        label_x = x + 10
        if icon:
            size = _SETTINGS_ICON_SIZES.get(icon, 18)
            icons.draw(surface, icon, (x + 10, y + h // 2 - size // 2), size,
                       (190, 195, 220))
            label_x = x + 36

        label_surf = label_font.render(label, True, (200, 200, 220))
        surface.blit(label_surf, (label_x, y + 5))

        percent = int(round((value - min_val) / max(1, (max_val - min_val)) * 100))
        value_surf = font_manager.get_mono_font(12).render(f"{percent}%", True,
                                                            (150, 200, 255))
        surface.blit(value_surf, (x + w - value_surf.get_width() - 10, y + 6))

        slider_x = x + 14
        slider_w = w - 28
        slider_y = y + 30
        track = pygame.Rect(slider_x, slider_y + 4, slider_w, 8)
        pygame.draw.rect(surface, (30, 32, 48), track, border_radius=4)

        fill_w = int((value - min_val) / max(1, (max_val - min_val)) * slider_w)
        if fill_w > 0:
            pygame.draw.rect(surface, (100, 170, 255),
                             (track.x, track.y, fill_w, track.h), border_radius=4)

        knob_x = slider_x + fill_w
        knob_y = track.centery
        pygame.draw.circle(surface, (245, 248, 255), (knob_x, knob_y), 9)
        pygame.draw.circle(surface, (120, 140, 200), (knob_x, knob_y), 9, 2)

        # Interaction: the bar plus generous padding around it
        self._settings_rects[key] = pygame.Rect(slider_x - 10, slider_y - 2,
                                                slider_w + 20, 20)
        self._settings_rects[key + "_row"] = row_rect
        self._settings_slider_tracks[key] = (slider_x, slider_w, min_val, max_val)

    def _draw_setting_toggle(self, surface, x, y, w, h, label,
                              value, key, label_font, mx, my, icon=None):
        """Draw a settings toggle."""
        rect = pygame.Rect(x, y, w, h)
        hover = rect.collidepoint(mx, my)
        bg = (55, 55, 75) if hover else (45, 45, 65)
        draw_rounded_rect(surface, bg, rect, 8)

        label_x = x + 10
        if icon:
            size = _SETTINGS_ICON_SIZES.get(icon, 18)
            icons.draw(surface, icon, (x + 10, y + h // 2 - size // 2), size,
                       (190, 195, 220))
            label_x = x + 36

        label_surf = label_font.render(label, True, (200, 200, 220))
        surface.blit(label_surf, (label_x, y + h // 2 - label_surf.get_height() // 2))

        toggle_x = x + w - 55
        toggle_y = y + h // 2 - 12
        draw_toggle(surface, toggle_x, toggle_y, 45, 24, value)

        self._settings_rects[key] = rect

    def _set_slider_from_mouse(self, key, mouse_x):
        """Move the given settings slider to the mouse position."""
        tracks = getattr(self, "_settings_slider_tracks", {})
        if key not in tracks:
            return
        track_x, track_w, min_val, max_val = tracks[key]
        rel = (mouse_x - track_x) / max(1, track_w)
        rel = max(0.0, min(1.0, rel))
        value = int(round(min_val + rel * (max_val - min_val)))
        if key == "hud_opacity":
            save_manager.set_hud_opacity(value, persist=False)
        elif key == "sound_volume":
            save_manager.set_sound_volume(value, persist=False)

    def handle_settings(self, event):
        """Handle settings interactions. Returns 'back' or None."""
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return "back"

        if event.type == pygame.MOUSEBUTTONDOWN:
            mx, my = event.pos

            # Back button
            if pygame.Rect(10, 10, 80, 35).collidepoint(mx, my):
                return "back"

            rects = getattr(self, '_settings_rects', {})

            # Language
            if "language" in rects and rects["language"].collidepoint(mx, my):
                lang = save_manager.get_language()
                new_lang = "ru" if lang == "en" else "en"
                save_manager.set_language(new_lang)
                from achievements import AchievementManager
                return None

            # Difficulty
            if "difficulty" in rects and rects["difficulty"].collidepoint(mx, my):
                diff = save_manager.get_difficulty()
                cycle = ["easy", "normal", "hard"]
                idx = cycle.index(diff) if diff in cycle else 1
                new_diff = cycle[(idx + 1) % len(cycle)]
                save_manager.settings["difficulty"] = new_diff
                save_manager.save()

            # Window resolution
            if "resolution" in rects and rects["resolution"].collidepoint(mx, my):
                save_manager.cycle_resolution()
                return "apply_resolution"

            # Fullscreen
            if "fullscreen" in rects and rects["fullscreen"].collidepoint(mx, my):
                fs = save_manager.is_fullscreen()
                save_manager.set_fullscreen(not fs)
                return "toggle_fullscreen"

            # Show FPS
            if "show_fps" in rects and rects["show_fps"].collidepoint(mx, my):
                fps = save_manager.settings.get("show_fps", False)
                save_manager.settings["show_fps"] = not fps
                save_manager.save()

            # Controls
            if "controls_btn" in rects and rects["controls_btn"].collidepoint(mx, my):
                return "controls"

            # Reset
            if "reset_btn" in rects and rects["reset_btn"].collidepoint(mx, my):
                from settings import get_default_save_data
                defaults = get_default_save_data()
                save_manager.data["settings"] = defaults["settings"]
                save_manager.save()
                # Defaults also reset resolution/fullscreen/language: apply
                # the window settings now, not only after a restart (the
                # saved values and the actual window used to disagree).
                return "apply_resolution"

            # Sliders: press anywhere on the row and drag
            for slider_key in ("hud_opacity", "sound_volume"):
                if slider_key in rects:
                    hit_rect = rects.get(slider_key + "_row", rects[slider_key])
                    if hit_rect.collidepoint(mx, my):
                        self._dragging_slider = slider_key
                        self._set_slider_from_mouse(slider_key, mx)
                        break

        elif event.type == pygame.MOUSEBUTTONUP:
            if self._dragging_slider == "sound_volume":
                # Little preview so the new volume can be judged immediately
                from audio import sound_manager
                sound_manager.play("powerup")
            if self._dragging_slider:
                save_manager.save()
            self._dragging_slider = None

        elif event.type == pygame.MOUSEMOTION:
            if self._dragging_slider:
                self._set_slider_from_mouse(self._dragging_slider, event.pos[0])

        elif event.type == pygame.MOUSEWHEEL:
            self.settings_scroll -= event.y * 20
            self.settings_scroll = max(0, min(self.settings_scroll, self.settings_max_scroll))

        return None

    # ==================================================
    # CONTROLS
    # ==================================================

    def draw_controls(self, surface):
        """Draw the controls rebinding screen with real key caps."""
        surface.fill((26, 28, 44))

        title = get_text("settings_controls")
        title_surf = font_manager.get_title_font(22).render(title, True, (255, 255, 255))
        surface.blit(title_surf,
                     (self.screen_width // 2 - title_surf.get_width() // 2, 14))

        mx, my = get_mouse_pos()
        back_rect = pygame.Rect(10, 10, 80, 35)
        draw_button(surface, get_text("menu_back"), font_manager.get_font(13),
                     (10, 10, 80, 35), (80, 80, 100),
                     hover=back_rect.collidepoint(mx, my), icon="back", icon_size=14)

        controls = save_manager.get_controls()
        actions = ["left", "right", "shoot", "pause",
                   "booster_1", "booster_2", "booster_3", "booster_4"]

        y = 52
        row_h = 50
        label_font = font_manager.get_bold_font(13)
        fallback_font = font_manager.get_mono_font(11)

        self._control_rects = {}

        for action in actions:
            label = get_text(f"control_{action}")
            bindings = list(controls.get(action, ["", ""]))
            while len(bindings) < 2:
                bindings.append("")

            row_rect = pygame.Rect(10, y, self.screen_width - 20, row_h)
            draw_rounded_rect(surface, (44, 47, 68), row_rect, 8)

            label_surf = label_font.render(label, True, (205, 210, 230))
            surface.blit(label_surf,
                         (20, y + row_h // 2 - label_surf.get_height() // 2))

            slot_w = 84
            slot_h = row_h - 12
            for slot in range(2):
                slot_x = self.screen_width - 16 - (2 - slot) * (slot_w + 8)
                slot_rect = pygame.Rect(slot_x, y + 6, slot_w, slot_h)

                is_rebinding = (self._rebinding and self._rebind_action == action
                                and self._rebind_slot == slot)
                hover = slot_rect.collidepoint(mx, my)

                if is_rebinding:
                    bg_color = (150, 100, 45)
                elif hover:
                    bg_color = (72, 76, 108)
                else:
                    bg_color = (56, 60, 86)
                draw_rounded_rect(surface, bg_color, slot_rect, 7)
                if is_rebinding:
                    pygame.draw.rect(surface, (255, 210, 120), slot_rect,
                                     width=2, border_radius=7)

                key_name = bindings[slot]

                if is_rebinding:
                    # Only the hint, otherwise the old cap and the text collide
                    text_surf = font_manager.get_bold_font(10).render(
                        get_text("press_key_slot"), True, (255, 240, 210))
                    if text_surf.get_width() > slot_rect.width - 10:
                        text_surf = font_manager.get_font(9).render(
                            get_text("press_key_slot"), True, (255, 240, 210))
                    surface.blit(text_surf,
                                 (slot_rect.centerx - text_surf.get_width() // 2,
                                  slot_rect.centery - text_surf.get_height() // 2))
                    self._control_rects[(action, slot)] = slot_rect
                    continue

                prompt_rect = keyprompts.draw_key(
                    surface, key_name, slot_rect.center, slot_h - 10, center=True)

                if prompt_rect is None:
                    # No prompt available: fall back to the key's text name
                    text = get_key_display_name(key_name)
                    text_surf = fallback_font.render(text, True, (225, 228, 240))
                    surface.blit(text_surf,
                                 (slot_rect.centerx - text_surf.get_width() // 2,
                                  slot_rect.centery - text_surf.get_height() // 2))

                self._control_rects[(action, slot)] = slot_rect

            y += row_h + 4

        hint = font_manager.get_font(10).render(get_text("controls_hint"), True,
                                                (130, 136, 165))
        surface.blit(hint, (self.screen_width // 2 - hint.get_width() // 2,
                            self.screen_height - 28))

    def handle_controls(self, event):
        """Handle controls screen. Returns 'back' or None."""
        if self._rebinding:
            if event.type == pygame.KEYDOWN:
                # ESC cancels the rebind. Without this it *bound* ESC to the
                # action being rebound (and the cancel branch below could
                # never run), leaving the old binding silently overwritten.
                if event.key == pygame.K_ESCAPE:
                    self._rebinding = False
                    self._rebind_action = None
                    self._rebind_slot = None
                    return None

                from utils import key_constant_from_code

                final_name = key_constant_from_code(event.key)
                if not final_name:
                    final_name = f"K_{pygame.key.name(event.key)}"

                save_manager.set_control(self._rebind_action, self._rebind_slot, final_name)
                self._rebinding = False
                self._rebind_action = None
                self._rebind_slot = None
                return None

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if self._rebinding:
                    self._rebinding = False
                else:
                    return "back"

        if event.type == pygame.MOUSEBUTTONDOWN:
            mx, my = event.pos

            # Back button
            if pygame.Rect(10, 10, 80, 35).collidepoint(mx, my):
                return "back"

            # Slot buttons
            for (action, slot), rect in getattr(self, '_control_rects', {}).items():
                if rect.collidepoint(mx, my):
                    self._rebinding = True
                    self._rebind_action = action
                    self._rebind_slot = slot
                    return None

        return None

    # ==================================================
    # CREDITS
    # ==================================================

    _CREDIT_ROW_H = 46

    def draw_credits(self, surface):
        """Draw the credits screen: technology, assets and fonts."""
        surface.fill((26, 28, 44))

        title_surf = font_manager.get_title_font(22).render(
            get_text("credits_title"), True, (255, 255, 255))
        surface.blit(title_surf,
                     (self.screen_width // 2 - title_surf.get_width() // 2, 14))

        mx, my = get_mouse_pos()
        back_rect = pygame.Rect(10, 10, 80, 35)
        draw_button(surface, get_text("menu_back"), font_manager.get_font(13),
                    back_rect, (80, 80, 100),
                    hover=back_rect.collidepoint(mx, my), icon="back", icon_size=14)

        name_font = font_manager.get_bold_font(13)
        meta_font = font_manager.get_font(10)
        url_font = font_manager.get_font(9)
        section_font = font_manager.get_bold_font(11)

        top = 56
        bottom = self.screen_height - 34
        surface.set_clip(pygame.Rect(0, top, self.screen_width,
                                     bottom - top))

        y = top + 4 - int(self.credits_scroll)
        row_w = self.screen_width - 20
        self._credit_rects = []
        self._credits_hover_url = None

        for section in CREDIT_SECTIONS:
            header = section_font.render(get_text(section["title"]).upper(),
                                         True, (140, 190, 255))
            if y + 20 >= top and y <= bottom:
                surface.blit(header, (16, y))
                pygame.draw.line(surface, (52, 56, 78),
                                 (16 + header.get_width() + 10, y + 8),
                                 (row_w, y + 8))
            y += 22

            for item in section["items"]:
                row = pygame.Rect(10, y, row_w, self._CREDIT_ROW_H - 4)
                if row.bottom >= top and row.top <= bottom:
                    hover = row.collidepoint(mx, my)
                    draw_rounded_rect(surface,
                                      (56, 60, 88) if hover else (44, 47, 68),
                                      row, 8)

                    icons.draw(surface, item["icon"], (22, row.y + 11), 18,
                               (200, 210, 240))

                    name_surf = name_font.render(item["name"], True,
                                                 (232, 236, 248))
                    surface.blit(name_surf, (48, row.y + 4))

                    role = f'{get_text(item["role"])} · {item["licence"]}'
                    meta_surf = meta_font.render(role, True, (150, 158, 190))
                    surface.blit(meta_surf, (48, row.y + 24))

                    link_surf = url_font.render(item["url"], True,
                                                (120, 195, 255))
                    link_x = row.right - link_surf.get_width() - 26
                    if link_x > 48 + name_surf.get_width():
                        surface.blit(link_surf, (link_x, row.y + 16))
                        icons.draw(surface, "arrow-up-right",
                                   (row.right - 18, row.y + 15), 11,
                                   (120, 195, 255))
                    if hover:
                        self._credits_hover_url = item["url"]

                    self._credit_rects.append((row, item["url"]))
                y += self._CREDIT_ROW_H

            y += 6

        y += 8
        thanks = meta_font.render(get_text("credits_thanks"), True,
                                  (160, 168, 196))
        if y + 20 >= top and y <= bottom:
            surface.blit(thanks, (self.screen_width // 2 - thanks.get_width() // 2, y))
        content_bottom = y + 24
        self.credits_max_scroll = max(0, content_bottom - bottom)

        surface.set_clip(None)

        hint = font_manager.get_font(9).render(get_text("credits_hint"), True,
                                               (125, 132, 160))
        surface.blit(hint, (self.screen_width // 2 - hint.get_width() // 2,
                            self.screen_height - 20))

        version_surf = font_manager.get_font(9).render(VERSION_TAG, True,
                                                       (150, 158, 186))
        surface.blit(version_surf, (10, self.screen_height - 20))

    def handle_credits(self, event):
        """Handle the credits screen. Returns 'back' or None."""
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return "back"
        if event.type == pygame.MOUSEWHEEL:
            self.credits_scroll -= event.y * 24
            self.credits_scroll = max(0, min(self.credits_scroll,
                                             self.credits_max_scroll))
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if pygame.Rect(10, 10, 80, 35).collidepoint(event.pos):
                return "back"
            for rect, url in self._credit_rects:
                if rect.collidepoint(event.pos):
                    open_url(url)
                    return None
        return None

    # ==================================================
    # ACHIEVEMENTS SCREEN
    # ==================================================

    def draw_achievements(self, surface, achievement_manager):
        """Draw achievements screen."""
        surface.fill((30, 30, 50))

        # Title
        total = achievement_manager.get_total_count()
        unlocked = achievement_manager.get_unlocked_count()
        pct = achievement_manager.get_progress_percent()

        title = f"{get_text('achievements_title')} ({unlocked}/{total} - {pct}%)"
        title_font = font_manager.get_title_font(17)
        title_surf = title_font.render(title, True, (255, 255, 255))
        surface.blit(title_surf,
                     (self.screen_width // 2 - title_surf.get_width() // 2, 15))

        # Back button
        mx, my = get_mouse_pos()
        back_rect = pygame.Rect(10, 10, 80, 35)
        draw_button(surface, get_text("menu_back"), font_manager.get_font(14),
                     (10, 10, 80, 35), (80, 80, 100),
                     hover=back_rect.collidepoint(mx, my))

        # Progress bar
        bar_x = 20
        bar_y = 45
        bar_w = self.screen_width - 40
        bar_h = 8
        pygame.draw.rect(surface, (60, 60, 80), (bar_x, bar_y, bar_w, bar_h), border_radius=4)
        fill_w = int(bar_w * pct / 100)
        if fill_w > 0:
            pygame.draw.rect(surface, (255, 200, 50), (bar_x, bar_y, fill_w, bar_h),
                              border_radius=4)

        # Achievement list
        by_category = achievement_manager.get_achievements_by_category()
        y = 65 - int(self.ach_scroll)
        item_h = 55
        pad = 4
        name_font = font_manager.get_font(14)
        desc_font = font_manager.get_font(11)

        clip_rect = pygame.Rect(0, 60, self.screen_width, self.screen_height - 60)
        surface.set_clip(clip_rect)

        for cat_id, cat_data in by_category.items():
            achievements = cat_data["achievements"]
            if not achievements:
                continue

            # Category header
            from achievements import CATEGORY_ICONS
            cat_icon = CATEGORY_ICONS.get(cat_id, "trophy")
            icons.draw(surface, cat_icon, (15, y - 1), 15, (150, 150, 180))
            cat_font = font_manager.get_bold_font(12)
            cat_surf = cat_font.render(cat_data["name"], True, (150, 150, 180))
            surface.blit(cat_surf, (36, y))
            y += 20

            for ach_def in achievements:
                ach_id = ach_def["id"]
                is_unlocked = save_manager.is_achievement_unlocked(ach_id)

                if y + item_h < 60 or y > self.screen_height:
                    y += item_h + pad
                    continue

                # Background
                bg_color = (50, 60, 45) if is_unlocked else (40, 40, 55)
                draw_rounded_rect(surface, bg_color,
                                   (10, y, self.screen_width - 20, item_h), 6)

                # Icon badge (unique Lucide icon per achievement)
                from achievements import get_achievement_icon
                ach_icon = get_achievement_icon(ach_def)
                icon_box = pygame.Rect(16, y + 9, 34, 34)
                badge_bg = (255, 200, 50) if is_unlocked else (58, 58, 74)
                draw_rounded_rect(surface, badge_bg, icon_box, 8)
                icons.draw(surface, ach_icon, icon_box.center, 21,
                           (45, 40, 20) if is_unlocked else (125, 125, 140),
                           center=True)

                # Name
                name = get_text(ach_id)
                name_color = (255, 255, 255) if is_unlocked else (130, 130, 140)
                name_surf = name_font.render(name, True, name_color)
                surface.blit(name_surf, (60, y + 8))

                # Description (clipped to the card, the badge may sit on the right)
                desc = get_text(f"{ach_id}_desc")
                desc_color = (180, 180, 180) if is_unlocked else (100, 100, 110)
                max_w = self.screen_width - 60 - (46 if is_unlocked else 14)
                desc_surf = desc_font.render(desc, True, desc_color)
                if desc_surf.get_width() > max_w:
                    while desc and desc_font.render(desc + "...", True,
                                                    desc_color).get_width() > max_w:
                        desc = desc[:-1]
                    desc_surf = desc_font.render(desc + "...", True, desc_color)
                surface.blit(desc_surf, (60, y + 30))

                # Status
                if is_unlocked:
                    icons.draw(surface, "circle-check",
                               (self.screen_width - 40, y + 22), 18, (110, 235, 130))

                y += item_h + pad

            y += 10  # Gap between categories

        self.ach_max_scroll = max(0, y + int(self.ach_scroll) - self.screen_height + 20)

        surface.set_clip(None)

    def handle_achievements(self, event):
        """Handle achievements screen. Returns 'back' or None."""
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return "back"
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button != 1:
                return None
            if pygame.Rect(10, 10, 80, 35).collidepoint(event.pos):
                return "back"
        if event.type == pygame.MOUSEWHEEL:
            self.ach_scroll -= event.y * 25
            self.ach_scroll = max(0, min(self.ach_scroll, self.ach_max_scroll))
        return None

    # ==================================================
    # STATISTICS SCREEN
    # ==================================================

    def draw_statistics(self, surface):
        """Draw statistics screen."""
        surface.fill((30, 30, 50))

        title = get_text("stats_title")
        title_font = font_manager.get_font(24)
        title_surf = title_font.render(title, True, (255, 255, 255))
        surface.blit(title_surf,
                     (self.screen_width // 2 - title_surf.get_width() // 2, 15))

        mx, my = get_mouse_pos()
        back_rect = pygame.Rect(10, 10, 80, 35)
        draw_button(surface, get_text("menu_back"), font_manager.get_font(14),
                     (10, 10, 80, 35), (80, 80, 100),
                     hover=back_rect.collidepoint(mx, my))

        stats = save_manager.statistics
        y = 60 - int(self.stats_scroll)
        row_h = 30
        label_font = font_manager.get_font(14)
        value_font = font_manager.get_font(14)

        clip_rect = pygame.Rect(0, 55, self.screen_width, self.screen_height - 55)
        surface.set_clip(clip_rect)

        stat_rows = [
            (get_text("stats_total_jumps"), str(stats.get("total_jumps", 0))),
            (get_text("stats_total_games"), str(stats.get("total_games", 0))),
            (get_text("stats_total_kills"), str(stats.get("total_kills", 0))),
            (get_text("stats_total_coins"), str(stats.get("total_coins_collected", 0))),
            (get_text("stats_coins_spent"), str(stats.get("total_coins_spent", 0))),
            (get_text("stats_platforms"), str(stats.get("total_platforms_landed", 0))),
            (get_text("stats_breakable"), str(stats.get("total_breakable_broken", 0))),
            (get_text("stats_playtime"),
             format_time(stats.get("total_playtime_seconds", 0))),
            (get_text("stats_best_combo"), str(stats.get("highest_combo", 0))),
            (get_text("stats_max_height"), str(stats.get("max_height_reached", 0))),
            (get_text("stats_deaths"), str(stats.get("deaths", 0))),
            (get_text("stats_boosters_used"), str(stats.get("boosters_used", 0))),
            (f"{get_text('hud_high_score')}", str(save_manager.high_score)),
        ]

        for label, value in stat_rows:
            if y + row_h >= 55 and y < self.screen_height:
                # Alternating row bg
                idx = stat_rows.index((label, value))
                bg_color = (45, 45, 65) if idx % 2 == 0 else (40, 40, 58)
                pygame.draw.rect(surface, bg_color,
                                  (10, y, self.screen_width - 20, row_h),
                                  border_radius=4)

                label_surf = label_font.render(label, True, (180, 180, 200))
                surface.blit(label_surf, (20, y + 5))

                value_surf = value_font.render(value, True, (150, 220, 255))
                surface.blit(value_surf,
                              (self.screen_width - 30 - value_surf.get_width(), y + 5))

            y += row_h + 2

        # Bound the scroll (the wheel handler used to clamp only at 0,
        # so scrolling down ran away forever and left a blank screen)
        self.stats_max_scroll = max(
            0, y + int(self.stats_scroll) - self.screen_height + 20)

        surface.set_clip(None)

    def handle_statistics(self, event):
        """Handle statistics screen. Returns 'back' or None."""
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return "back"
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button != 1:
                return None
            if pygame.Rect(10, 10, 80, 35).collidepoint(event.pos):
                return "back"
        if event.type == pygame.MOUSEWHEEL:
            self.stats_scroll -= event.y * 20
            self.stats_scroll = max(0, min(self.stats_scroll,
                                            self.stats_max_scroll))
        return None

    # ==================================================
    # STORY MODE SELECT
    # ==================================================

    def draw_story_select(self, surface):
        """Draw the story chapter selection screen."""
        from story_mode import STORY_CHAPTERS, get_chapter

        surface.fill((26, 28, 42))

        title = get_text("story_title")
        title_surf = font_manager.get_title_font(22).render(title, True, (255, 255, 255))
        surface.blit(title_surf,
                     (self.screen_width // 2 - title_surf.get_width() // 2, 12))

        mx, my = get_mouse_pos()
        back_rect = pygame.Rect(10, 10, 80, 35)
        draw_button(surface, get_text("menu_back"), font_manager.get_font(13),
                     (10, 10, 80, 35), (80, 80, 100),
                     hover=back_rect.collidepoint(mx, my), icon="back", icon_size=14)

        progress = save_manager.story_progress
        unlocked_level = progress.get("unlocked_level", 1)
        stars = progress.get("stars", {})

        self._story_buttons = []

        card_h = 104
        gap = 12
        start_y = 52

        for i, chapter in enumerate(STORY_CHAPTERS):
            num = chapter["num"]
            y = start_y + (num - 1) * (card_h + gap)
            is_unlocked = num <= min(unlocked_level, 5)
            level_stars = stars.get(str(num), 0)
            rect = pygame.Rect(14, y, self.screen_width - 28, card_h)
            hover = is_unlocked and rect.collidepoint(mx, my)

            theme_colors = {
                "day": (44, 96, 62),
                "sunset": (120, 74, 44),
                "night": (46, 50, 92),
                "space": (58, 40, 96),
                "lava": (118, 46, 40),
            }
            base = theme_colors.get(chapter["theme"], (52, 58, 78))
            if not is_unlocked:
                base = (38, 39, 50)
            bg = lighten_color(base, 1.15) if hover else base

            draw_rounded_rect(surface, bg, rect, 10)
            pygame.draw.rect(surface, (110, 125, 190) if is_unlocked else (62, 62, 74),
                             rect, width=1, border_radius=10)

            # Chapter badge
            badge = pygame.Rect(rect.x + 10, rect.y + card_h // 2 - 22, 44, 44)
            badge_bg = (255, 205, 70) if level_stars > 0 else (
                (235, 235, 245) if is_unlocked else (70, 70, 84))
            draw_rounded_rect(surface, badge_bg, badge, 10)
            num_color = (35, 35, 45) if is_unlocked else (120, 120, 132)
            num_surf = font_manager.get_title_font(24).render(str(num), True, num_color)
            surface.blit(num_surf, (badge.centerx - num_surf.get_width() // 2,
                                    badge.centery - num_surf.get_height() // 2))

            # Title + description
            name_color = (255, 255, 255) if is_unlocked else (130, 130, 142)
            name_surf = font_manager.get_bold_font(14).render(
                get_text(chapter["title_key"]), True, name_color)
            surface.blit(name_surf, (badge.right + 10, rect.y + 14))

            desc_color = (205, 212, 230) if is_unlocked else (100, 100, 112)
            desc_surf = font_manager.get_font(11).render(
                get_text(chapter["desc_key"]), True, desc_color)
            surface.blit(desc_surf, (badge.right + 10, rect.y + 35))

            # Bottom row: duration + stars, or the lock hint
            row_y = rect.y + card_h - 24
            if is_unlocked:
                minutes = max(1, round(chapter["seconds"] / 60))
                icons.draw(surface, "clock", (badge.right + 10, row_y), 11, desc_color)
                dur_surf = font_manager.get_mono_font(10).render(
                    f"~{minutes} {get_text('story_min')}", True, desc_color)
                surface.blit(dur_surf, (badge.right + 25, row_y + 1))

                for star_index in range(3):
                    sprite_renderer.draw_star_rating(
                        surface, badge.right + 100 + star_index * 20, row_y - 3,
                        16, star_index < level_stars)
            else:
                icons.draw(surface, "lock", (badge.right + 10, row_y), 12, (150, 150, 165))
                lock_surf = font_manager.get_font(10).render(
                    get_text("story_locked_hint"), True, (150, 150, 165))
                surface.blit(lock_surf, (badge.right + 27, row_y + 1))

            if is_unlocked:
                play_rect = pygame.Rect(rect.right - 62, rect.y + card_h // 2 - 17,
                                        50, 34)
                draw_button(surface, "", font_manager.get_font(10),
                            (play_rect.x, play_rect.y, play_rect.w, play_rect.h),
                            (52, 150, 76), hover=play_rect.collidepoint(mx, my),
                            border_radius=8, icon="play", icon_size=16)
                self._story_buttons.append((rect, num))
            else:
                self._story_buttons.append((rect, None))

    def handle_story_select(self, event):
        """Handle story level selection. Returns level number or 'back' or None."""
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return "back"
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button != 1:
                return None
            mx, my = event.pos
            if pygame.Rect(10, 10, 80, 35).collidepoint(mx, my):
                return "back"
            for rect, level_num in getattr(self, '_story_buttons', []):
                if level_num and rect.collidepoint(mx, my):
                    return level_num
        return None

    # ==================================================
    # CUSTOM LEVELS
    # ==================================================

    def refresh_custom_levels(self):
        """Scan custom levels directory."""
        self.custom_level_files = []
        if os.path.exists(CUSTOM_LEVELS_DIR):
            for fname in sorted(os.listdir(CUSTOM_LEVELS_DIR)):
                if fname.endswith(".json"):
                    filepath = os.path.join(CUSTOM_LEVELS_DIR, fname)
                    try:
                        with open(filepath, 'r', encoding='utf-8') as f:
                            data = json.load(f)
                        if not isinstance(data, dict):
                            raise ValueError("level root is not an object")
                        # Hand-edited JSON may hold non-string names/authors;
                        # font.render() would crash on those when drawing.
                        name = str(data.get("name") or fname.replace(".json", ""))
                        self.custom_level_files.append({
                            "filename": fname,
                            "filepath": filepath,
                            "name": name,
                            "author": str(data.get("author") or "Unknown"),
                        })
                    except Exception:
                        self.custom_level_files.append({
                            "filename": fname,
                            "filepath": filepath,
                            "name": fname,
                            "author": "?",
                        })

    def draw_custom_levels(self, surface):
        """Draw custom levels browser."""
        surface.fill((30, 30, 50))

        title = get_text("custom_title")
        title_font = font_manager.get_font(24)
        title_surf = title_font.render(title, True, (255, 255, 255))
        surface.blit(title_surf,
                     (self.screen_width // 2 - title_surf.get_width() // 2, 15))

        mx, my = get_mouse_pos()
        back_rect = pygame.Rect(10, 10, 80, 35)
        draw_button(surface, get_text("menu_back"), font_manager.get_font(14),
                     (10, 10, 80, 35), (80, 80, 100),
                     hover=back_rect.collidepoint(mx, my))

        # Open folder button
        folder_rect = pygame.Rect(self.screen_width - 140, 10, 130, 35)
        draw_button(surface, get_text("custom_open_folder"), font_manager.get_font(12),
                     (folder_rect.x, folder_rect.y, folder_rect.w, folder_rect.h),
                     (80, 100, 80), hover=folder_rect.collidepoint(mx, my))

        self._custom_buttons = []
        self._custom_folder_btn = folder_rect

        if not self.custom_level_files:
            self.custom_max_scroll = 0
            self.custom_scroll = 0
            no_levels = get_text("custom_no_levels")
            nl_font = font_manager.get_font(16)
            nl_surf = nl_font.render(no_levels, True, (120, 120, 140))
            surface.blit(nl_surf,
                         (self.screen_width // 2 - nl_surf.get_width() // 2, 200))
            return

        # Scrollable list: levels past the bottom of the screen used to
        # be drawn off-screen (and their Play buttons unreachable).
        content_top = 55
        surface.set_clip(pygame.Rect(0, content_top, self.screen_width,
                                     self.screen_height - content_top))

        y = 60 - int(self.custom_scroll)
        for i, level_info in enumerate(self.custom_level_files):
            row_h = 60
            rect = pygame.Rect(10, y, self.screen_width - 20, row_h)
            hover = rect.collidepoint(mx, my)
            bg_color = (55, 55, 75) if hover else (45, 45, 65)
            draw_rounded_rect(surface, bg_color, rect, 8)

            # Name
            name_font = font_manager.get_font(16)
            name_surf = name_font.render(level_info["name"], True, (255, 255, 255))
            surface.blit(name_surf, (20, y + 8))

            # Author
            author_font = font_manager.get_font(12)
            author_surf = author_font.render(f"by {level_info['author']}", True, (150, 150, 170))
            surface.blit(author_surf, (20, y + 32))

            # Play button
            play_btn = pygame.Rect(self.screen_width - 90, y + 12, 70, 36)
            draw_button(surface, get_text("custom_play"), font_manager.get_font(13),
                         (play_btn.x, play_btn.y, play_btn.w, play_btn.h),
                         (60, 120, 60), hover=play_btn.collidepoint(mx, my),
                         border_radius=6)

            self._custom_buttons.append((play_btn, level_info))

            y += row_h + 5

        self.custom_max_scroll = max(
            0, y + int(self.custom_scroll) - self.screen_height + 20)
        surface.set_clip(None)

    def handle_custom_levels(self, event):
        """Handle custom levels screen. Returns level_info dict, 'back', or None."""
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return "back"
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button != 1:
                return None
            mx, my = event.pos
            if pygame.Rect(10, 10, 80, 35).collidepoint(mx, my):
                return "back"
            if hasattr(self, '_custom_folder_btn') and self._custom_folder_btn.collidepoint(mx, my):
                open_folder(CUSTOM_LEVELS_DIR)
                return None
            for play_btn, level_info in getattr(self, '_custom_buttons', []):
                if play_btn.collidepoint(mx, my):
                    return level_info
        if event.type == pygame.MOUSEWHEEL:
            self.custom_scroll -= event.y * 25
            self.custom_scroll = max(0, min(self.custom_scroll,
                                             self.custom_max_scroll))
        return None

    # ==================================================
    # DAILY QUESTS
    # ==================================================

    def draw_daily_quests(self, surface):
        """Draw daily quests screen."""
        surface.fill((25, 25, 40))

        title = get_text("quests_title")
        title_font = font_manager.get_title_font(24)
        title_surf = title_font.render(title, True, (255, 255, 255))
        surface.blit(title_surf, (self.screen_width // 2 - title_surf.get_width() // 2, 20))

        mx, my = get_mouse_pos()
        back_rect = pygame.Rect(10, 10, 80, 35)
        draw_button(surface, get_text("menu_back"), font_manager.get_font(14),
                     (10, 10, 80, 35), (80, 80, 100), hover=back_rect.collidepoint(mx, my))

        from daily_quests import quest_manager
        lang = save_manager.get_language()

        self._quest_claim_buttons = []

        start_y = 80
        card_h = 100
        for i, q in enumerate(quest_manager.quests):
            y = start_y + i * (card_h + 15)
            rect = pygame.Rect(20, y, self.screen_width - 40, card_h)
            draw_rounded_rect(surface, (45, 45, 65), rect, radius=10)
            pygame.draw.rect(surface, (80, 100, 150), rect, width=1, border_radius=10)

            q_title = q["title_ru"] if lang == "ru" else q["title_en"]
            q_font = font_manager.get_bold_font(15)
            q_surf = q_font.render(q_title, True, (255, 255, 255))
            surface.blit(q_surf, (35, y + 15))

            progress = min(1.0, q["current"] / max(1, q["target"]))
            bar_rect = pygame.Rect(35, y + 45, self.screen_width - 170, 16)
            pygame.draw.rect(surface, (30, 30, 45), bar_rect, border_radius=8)
            if progress > 0:
                fill_w = max(10, int(bar_rect.w * progress))
                pygame.draw.rect(surface, (80, 200, 120), (bar_rect.x, bar_rect.y, fill_w, bar_rect.h), border_radius=8)

            p_text = f"{q['current']}/{q['target']}"
            p_font = font_manager.get_mono_font(11)
            p_surf = p_font.render(p_text, True, (225, 228, 235))
            surface.blit(p_surf, (bar_rect.x + 10, bar_rect.y + 2))

            icons.draw(surface, "coins", (28, y + 65), 15, (255, 215, 0))
            reward_text = f"+{q['reward']}"
            r_surf = font_manager.get_mono_font(12).render(reward_text, True,
                                                           (255, 215, 0))
            surface.blit(r_surf, (48, y + 66))

            btn_w = 90
            btn_h = 36
            btn_x = self.screen_width - 125
            btn_y = y + card_h // 2 - btn_h // 2
            btn_rect = pygame.Rect(btn_x, btn_y, btn_w, btn_h)

            if q["claimed"]:
                draw_button(surface, get_text("claimed"), font_manager.get_bold_font(12),
                            (btn_x, btn_y, btn_w, btn_h), (50, 80, 50), disabled=True,
                            icon="circle-check", icon_size=13)
            elif q["completed"]:
                hover = btn_rect.collidepoint(mx, my)
                draw_button(surface, get_text("claim_reward"), font_manager.get_bold_font(12),
                            (btn_x, btn_y, btn_w, btn_h), (60, 140, 60), hover=hover,
                            icon="gift", icon_size=13)
                self._quest_claim_buttons.append((btn_rect, i))
            else:
                draw_button(surface, f"{int(progress*100)}%", font_manager.get_mono_font(12),
                            (btn_x, btn_y, btn_w, btn_h), (60, 60, 80), disabled=True,
                            icon="target", icon_size=13)

    def handle_daily_quests(self, event):
        """Handle daily quests screen interactions."""
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return "back"
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button != 1:
                return None
            mx, my = event.pos
            if pygame.Rect(10, 10, 80, 35).collidepoint(mx, my):
                return "back"
            from daily_quests import quest_manager
            for rect, quest_idx in getattr(self, '_quest_claim_buttons', []):
                if rect.collidepoint(mx, my):
                    quest_manager.claim_reward(quest_idx)
        return None

    # ==================================================
    # MODE SELECTION
    # ==================================================

    def draw_mode_select(self, surface):
        """Draw mode selection screen with 9 game mode cards."""
        surface.fill((20, 25, 38))

        title = get_text("mode_select_title")
        title_font = font_manager.get_title_font(22)
        title_surf = title_font.render(title, True, (255, 255, 255))
        surface.blit(title_surf, (self.screen_width // 2 - title_surf.get_width() // 2, 18))

        mx, my = get_mouse_pos()
        back_rect = pygame.Rect(10, 10, 80, 35)
        draw_button(surface, get_text("menu_back"), font_manager.get_font(14),
                     (10, 10, 80, 35), (80, 80, 100), hover=back_rect.collidepoint(mx, my))

        modes = [
            ("classic", "star", (50, 120, 70)),
            ("lava", "flame", (160, 60, 40)),
            ("dark", "moon", (60, 60, 100)),
            ("gravity", "orbit", (100, 50, 150)),
            ("time_attack", "timer", (160, 120, 30)),
            ("hardcore", "skull", (130, 40, 40)),
            ("mirror", "flip-horizontal", (40, 110, 140)),
            ("boss", "ghost", (140, 40, 110)),
            ("ice", "snowflake", (30, 130, 170)),
        ]

        self._mode_play_buttons = []
        start_y = 65
        card_h = 74
        gap = 10

        content_rect = pygame.Rect(0, start_y, self.screen_width, self.screen_height - start_y)
        surface.set_clip(content_rect)

        for i, (mode_id, icon, card_color) in enumerate(modes):
            card_y = start_y + i * (card_h + gap) - int(getattr(self, 'mode_scroll', 0))
            if card_y + card_h < start_y or card_y > self.screen_height:
                continue

            rect = pygame.Rect(12, card_y, self.screen_width - 24, card_h)
            is_hover = rect.collidepoint(mx, my)

            bg_color = lighten_color(card_color, 1.2) if is_hover else card_color
            draw_rounded_rect(surface, bg_color, rect, radius=8)
            pygame.draw.rect(surface, (255, 255, 255), rect, width=1, border_radius=8)

            icons.draw(surface, icon, (20, card_y + 26), 22, (255, 255, 255))

            title_text = get_text(f"mode_{mode_id}_title")
            m_title_font = font_manager.get_bold_font(15)
            t_surf = m_title_font.render(title_text, True, (255, 255, 255))
            surface.blit(t_surf, (52, card_y + 8))

            desc_text = get_text(f"mode_{mode_id}_desc")
            d_font = font_manager.get_font(11)
            d_surf = d_font.render(desc_text, True, (210, 220, 240))
            surface.blit(d_surf, (52, card_y + 28))

            hs = save_manager.get_mode_high_score(mode_id)
            hs_text = f"Record: {hs}"
            hs_surf = font_manager.get_mono_font(11).render(hs_text, True, (255, 215, 0))
            surface.blit(hs_surf, (52, card_y + 48))

            btn_w = 75
            btn_h = 32
            btn_x = self.screen_width - 95
            btn_y = card_y + card_h // 2 - btn_h // 2
            btn_rect = pygame.Rect(btn_x, btn_y, btn_w, btn_h)

            p_hover = btn_rect.collidepoint(mx, my)
            draw_button(surface, get_text("menu_play"), font_manager.get_bold_font(13),
                         (btn_x, btn_y, btn_w, btn_h), (40, 160, 60), hover=p_hover,
                         border_radius=6, icon="play", icon_size=13)
            self._mode_play_buttons.append((rect, btn_rect, mode_id))

        surface.set_clip(None)

    def handle_mode_select(self, event):
        """Handle mode selection interactions."""
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return "back"
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button != 1:
                return None
            mx, my = event.pos
            if pygame.Rect(10, 10, 80, 35).collidepoint(mx, my):
                return "back"
            for card_rect, btn_rect, mode_id in getattr(self, '_mode_play_buttons', []):
                if btn_rect.collidepoint(mx, my) or card_rect.collidepoint(mx, my):
                    return mode_id

        if event.type == pygame.MOUSEWHEEL:
            self.mode_scroll = getattr(self, 'mode_scroll', 0) - event.y * 25
            self.mode_scroll = max(0, min(300, self.mode_scroll))
        return None