"""Game state, UI and main loop. Layout scales to any window resolution."""
import math
import random
import sys

import pygame

import settings as cfg
import display_settings
import savegame


class UpgradeButton:
    """A purchasable upgrade button on the right panel."""

    def __init__(self, rect: pygame.Rect):
        self.rect = rect
        self.hovered = False
        self.affordable = False

    def update_hover(self, mouse_pos) -> None:
        self.hovered = self.rect.collidepoint(mouse_pos)

    def draw(self, surface: pygame.Surface, fonts, title: str, detail: str,
             price_text: str, affordable: bool, maxed: bool) -> None:
        if maxed:
            color = cfg.PANEL_COLOR
            border = cfg.MUTED_TEXT_COLOR
        elif affordable:
            color = (cfg.BUY_BUTTON_AFFORDABLE_HOVER_COLOR if self.hovered
                     else cfg.BUY_BUTTON_AFFORDABLE_COLOR)
            border = cfg.ACCENT_COLOR
        else:
            color = cfg.BUY_BUTTON_COLOR
            border = cfg.MUTED_TEXT_COLOR

        pygame.draw.rect(surface, color, self.rect, border_radius=8)
        pygame.draw.rect(surface, border, self.rect, 2, border_radius=8)

        title_surf = fonts["button_title"].render(title, True, cfg.TEXT_COLOR)
        detail_surf = fonts["small"].render(detail, True, cfg.MUTED_TEXT_COLOR)
        price_surf = fonts["price"].render(price_text, True, cfg.TEXT_COLOR)

        surface.blit(title_surf, (self.rect.x + 12, self.rect.y + 8))
        surface.blit(detail_surf, (self.rect.x + 12, self.rect.y + 34))
        price_rect = price_surf.get_rect(midright=(self.rect.right - 12, self.rect.centery))
        surface.blit(price_surf, price_rect)


class SimpleButton:
    """A plain labeled button (used in the settings screen)."""

    def __init__(self, rect: pygame.Rect, label: str):
        self.rect = rect
        self.label = label
        self.hovered = False

    def update_hover(self, mouse_pos) -> None:
        self.hovered = self.rect.collidepoint(mouse_pos)

    def draw(self, surface: pygame.Surface, font, color, hover_color) -> None:
        fill = hover_color if self.hovered else color
        pygame.draw.rect(surface, fill, self.rect, border_radius=8)
        pygame.draw.rect(surface, cfg.ACCENT_COLOR, self.rect, 2, border_radius=8)
        text = font.render(self.label, True, cfg.TEXT_COLOR)
        surface.blit(text, text.get_rect(center=self.rect.center))


class Game:
    def __init__(self):
        pygame.init()
        width, height = display_settings.load_resolution()
        self.screen = pygame.display.set_mode((width, height), pygame.RESIZABLE)
        pygame.display.set_caption(cfg.TITLE)
        self.clock = pygame.time.Clock()
        self.running = True

        self._build_fonts_and_layout(width, height)

        # --- state (loaded or fresh) ---
        saved = savegame.load()
        self.balance = max(0, saved["balance"]) if saved else 0
        self.click_level = max(0, saved["click_level"]) if saved else 0
        self.passive_level = max(0, saved["passive_level"]) if saved else 0
        saved_skins = saved.get("owned_skins", ["skin_1"]) if saved else ["skin_1"]
        valid_ids = {skin["id"] for skin in cfg.SKINS}
        self.owned_skins = [skin_id for skin_id in saved_skins if skin_id in valid_ids]
        if "skin_1" not in self.owned_skins:
            self.owned_skins.insert(0, "skin_1")
        self.selected_skin = (saved.get("selected_skin", "skin_1") if saved else "skin_1")
        if self.selected_skin not in self.owned_skins:
            self.selected_skin = "skin_1"

        self.click_pressed = False
        self.floaters = []          # floating "+N" texts: [x, y, text, alpha, age]
        self.save_timer = 0.0
        self.passive_accumulator = 0.0
        self.effect_particles = []
        self.effect_timer = 0.0

        # --- settings screen ---
        self.settings_open = False
        self.settings_buttons = []
        self.shop_open = False
        self._build_settings_buttons()

    # ---------------- layout / scaling ----------------

    def _build_fonts_and_layout(self, width: int, height: int) -> None:
        """(Re)create fonts and all rects for the given window size.

        Everything is designed at the reference resolution and scaled by
        a uniform factor so the UI keeps its proportions at any resolution.
        """
        self.window_size = (width, height)
        self.scale = min(width / cfg.DEFAULT_WIDTH, height / cfg.DEFAULT_HEIGHT)
        s = self.scale

        def font_size(base: int) -> int:
            return max(10, round(base * s))

        self.fonts = {
            "balance_big": pygame.font.SysFont("arial", font_size(44), bold=True),
            "balance_label": pygame.font.SysFont("arial", font_size(20)),
            "click_hint": pygame.font.SysFont("arial", font_size(22), bold=True),
            "section": pygame.font.SysFont("arial", font_size(22), bold=True),
            "button_title": pygame.font.SysFont("arial", font_size(19), bold=True),
            "small": pygame.font.SysFont("arial", font_size(15)),
            "price": pygame.font.SysFont("arial", font_size(18), bold=True),
            "popup": pygame.font.SysFont("arial", font_size(22), bold=True),
            "settings_title": pygame.font.SysFont("arial", font_size(28), bold=True),
            "settings_button": pygame.font.SysFont("arial", font_size(20), bold=True),
        }

        # --- layout ---
        self.side_panel_width = min(max(140, round(cfg.SIDE_PANEL_WIDTH * s)),
                                    max(140, width // 3))
        self.balance_bar_height = round(cfg.BALANCE_BAR_HEIGHT * s)
        available_height = max(180, height - self.balance_bar_height)
        panel_gap = max(18, round(24 * s))
        height_radius = max(35, available_height // 3)
        width_radius = max(35, (width - self.side_panel_width - panel_gap) // 2)
        self.click_radius = min(round(cfg.CLICK_AREA_RADIUS * s),
                                height_radius, width_radius)

        panel_x = 0
        self.panel_rect = pygame.Rect(panel_x, self.balance_bar_height,
                                      self.side_panel_width,
                                      height - self.balance_bar_height)
        center_y = self.balance_bar_height + available_height // 2
        centered_x = width // 2
        min_center_x = self.side_panel_width + panel_gap + self.click_radius
        max_center_x = width - self.click_radius
        center_x = min(max(centered_x, min_center_x), max_center_x)
        self.click_center = (center_x, center_y)
        self.click_area_rect = pygame.Rect(0, 0, self.click_radius * 2,
                                           self.click_radius * 2)
        self.click_area_rect.center = self.click_center

        btn_w = max(120, self.side_panel_width - round(20 * s))
        row_h = max(54, round(64 * s))
        top = self.balance_bar_height + round(18 * s)
        self.click_button = UpgradeButton(pygame.Rect(round(10 * s), top, btn_w, row_h))
        self.passive_button = UpgradeButton(
            pygame.Rect(round(10 * s), top + row_h + round(10 * s), btn_w, row_h))

        # Settings gear button in the top bar (top-right corner)
        gear = round(36 * s)
        self.settings_button = SimpleButton(
            pygame.Rect(width - gear - round(16 * s),
                        (self.balance_bar_height - gear) // 2, gear, gear),
            "≡")
        shop_w = max(62, round(86 * s))
        self.shop_button = SimpleButton(
            pygame.Rect(self.settings_button.rect.left - shop_w - round(10 * s),
                        (self.balance_bar_height - round(30 * s)) // 2,
                        shop_w, round(30 * s)), "SHOP")
        self._build_shop_cards()

    def _build_shop_cards(self) -> None:
        """Build the modal shop grid for all configured skins."""
        width, height = self.window_size
        s = self.scale
        columns = 5
        gap = max(6, round(8 * s))
        card_w = max(48, min(round(150 * s),
                             (width - round(48 * s) - gap * (columns - 1)) // columns))
        card_h = max(58, min(round(105 * s), (height - round(170 * s)) // 2))
        grid_w = card_w * columns + gap * (columns - 1)
        left = (width - grid_w) // 2
        top = round(92 * s)
        self.shop_cards = []
        for index, skin in enumerate(cfg.SKINS):
            row, col = divmod(index, columns)
            rect = pygame.Rect(left + col * (card_w + gap),
                               top + row * (card_h + gap), card_w, card_h)
            self.shop_cards.append((skin["id"], rect))
        close_w = max(90, round(120 * s))
        self.shop_close_button = SimpleButton(
            pygame.Rect((width - close_w) // 2,
                        top + 2 * (card_h + gap) + round(8 * s),
                        close_w, max(30, round(38 * s))),
            "CLOSE")

    def _build_settings_buttons(self) -> None:
        """Preset resolution buttons + Done button for the settings screen."""
        s = self.scale
        btn_w = round(280 * s)
        btn_h = round(48 * s)
        spacing = round(12 * s)
        total_h = len(cfg.RESOLUTION_PRESETS) * btn_h \
            + (len(cfg.RESOLUTION_PRESETS) - 1) * spacing \
            + btn_h + spacing * 3
        top = (self.window_size[1] - total_h) // 2

        self.settings_buttons = []
        y = top
        for preset in cfg.RESOLUTION_PRESETS:
            label = f"{preset[0]} x {preset[1]}"
            self.settings_buttons.append(
                SimpleButton(pygame.Rect(0, y, btn_w, btn_h), label))
            y += btn_h + spacing
        y += spacing * 2
        self.done_button = SimpleButton(pygame.Rect(0, y, btn_w, btn_h), "Done")

    # ---------------- economy ----------------

    @property
    def per_click(self) -> int:
        return cfg.click_power(self.click_level)

    @property
    def per_second(self) -> int:
        return cfg.passive_income(self.passive_level)

    @staticmethod
    def format_number(value: int) -> str:
        value = int(value)
        if abs(value) < 10000:
            return str(value)
        suffixes = ("K", "M", "B", "T", "Qa", "Qi")
        amount = float(value)
        for suffix in suffixes:
            amount /= 1000
            if abs(amount) < 1000:
                return f"{amount:.1f}{suffix}"
        return f"{amount:.1e}"

    @staticmethod
    def progression_label(level: int, main_limit: int) -> str:
        return "MAIN" if level <= main_limit else "INFINITE"

    def try_buy_click_upgrade(self) -> None:
        cost = cfg.click_upgrade_cost(self.click_level)
        if self.balance >= cost:
            self.balance -= cost
            self.click_level += 1
            self.save_progress()

    def try_buy_passive_upgrade(self) -> None:
        cost = cfg.passive_upgrade_cost(self.passive_level)
        if self.balance >= cost:
            self.balance -= cost
            self.passive_level += 1
            self.save_progress()

    # ---------------- settings screen ----------------

    def apply_resolution(self, width: int, height: int) -> None:
        """Switch the window to a new resolution and persist the choice."""
        self.screen = pygame.display.set_mode((width, height), pygame.RESIZABLE)
        self._build_fonts_and_layout(width, height)
        self._build_settings_buttons()
        display_settings.save_resolution(width, height)

    def open_settings(self) -> None:
        self.settings_open = True

    def open_shop(self) -> None:
        self.shop_open = True
        self._build_shop_cards()

    def close_shop(self) -> None:
        self.shop_open = False

    def save_progress(self) -> None:
        savegame.save(self.balance, self.click_level, self.passive_level,
                      self.owned_skins, self.selected_skin)

    def selected_skin_data(self) -> dict:
        return next(skin for skin in cfg.SKINS if skin["id"] == self.selected_skin)

    def _effect_limit(self) -> int:
        price = self.selected_skin_data()["price"]
        if price <= 0:
            return 0
        return min(90, 8 + int(math.log10(price + 1) * 10))

    def _spawn_effect_particle(self) -> None:
        effect = self.selected_skin_data()["effect"]
        if effect == "none" or len(self.effect_particles) >= self._effect_limit():
            return
        width, height = self.window_size
        particle = {
            "x": random.uniform(self.panel_rect.right + 16, width - 12),
            "y": random.uniform(self.balance_bar_height + 8, height),
            "vx": random.uniform(-12, 12),
            "vy": random.uniform(18, 55),
            "size": random.randint(3, max(4, round(4 + self.scale * 5))),
            "phase": random.uniform(0, math.tau),
            "effect": effect,
        }
        self.effect_particles.append(particle)

    def _update_effect_particles(self, dt: float) -> None:
        self.effect_timer += dt
        interval = max(0.035, 0.16 - self._effect_limit() / 900)
        while self.effect_timer >= interval:
            self.effect_timer -= interval
            self._spawn_effect_particle()
        width, height = self.window_size
        for particle in self.effect_particles:
            particle["phase"] += dt * 2.5
            particle["x"] += (particle["vx"] + math.sin(particle["phase"]) * 8) * dt
            particle["y"] += particle["vy"] * dt
        self.effect_particles = [
            particle for particle in self.effect_particles
            if particle["y"] < height + 20
            and particle["x"] > self.panel_rect.right - 20
            and particle["x"] < width + 20
        ]

    def _draw_effect_particles(self) -> None:
        colors = {
            "snow": (210, 232, 240),
            "star": (224, 180, 75),
            "heart": (218, 112, 125),
            "leaf": (125, 170, 115),
            "spark": (214, 154, 112),
            "glow": (175, 145, 195),
        }
        for particle in self.effect_particles:
            x, y = round(particle["x"]), round(particle["y"])
            size = particle["size"]
            color = colors.get(particle["effect"], cfg.ACCENT_COLOR)
            if particle["effect"] in ("star", "spark"):
                pygame.draw.line(self.screen, color, (x - size, y), (x + size, y), 1)
                pygame.draw.line(self.screen, color, (x, y - size), (x, y + size), 1)
            elif particle["effect"] == "snow":
                pygame.draw.line(self.screen, color, (x - size, y), (x + size, y), 1)
                pygame.draw.line(self.screen, color, (x, y - size), (x, y + size), 1)
                pygame.draw.line(self.screen, color, (x - size // 2, y - size // 2),
                                 (x + size // 2, y + size // 2), 1)
            elif particle["effect"] == "heart":
                pygame.draw.circle(self.screen, color, (x - size // 2, y), size // 2 + 1)
                pygame.draw.circle(self.screen, color, (x + size // 2, y), size // 2 + 1)
                pygame.draw.polygon(self.screen, color,
                                    [(x - size - 1, y), (x + size + 1, y), (x, y + size + 2)])
            elif particle["effect"] == "leaf":
                pygame.draw.ellipse(self.screen, color,
                                    pygame.Rect(x - size, y - size // 2, size * 2, size))
            else:
                pygame.draw.circle(self.screen, color, (x, y), max(2, size // 2))

    def try_buy_or_select_skin(self, skin_id: str) -> None:
        skin = next(skin for skin in cfg.SKINS if skin["id"] == skin_id)
        if skin_id in self.owned_skins:
            self.selected_skin = skin_id
            self.save_progress()
        elif self.balance >= skin["price"]:
            self.balance -= skin["price"]
            self.owned_skins.append(skin_id)
            self.selected_skin = skin_id
            self.save_progress()

    def _settings_rects(self) -> list[pygame.Rect]:
        return [b.rect for b in self.settings_buttons]

    # ---------------- events ----------------

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.VIDEORESIZE:
            self._build_fonts_and_layout(event.w, event.h)
            if self.settings_open:
                self._build_settings_buttons()
            if self.shop_open:
                self._build_shop_cards()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.settings_open:
                self._handle_settings_click(event.pos)
            elif self.shop_open:
                self._handle_shop_click(event.pos)
            else:
                self._handle_game_click(event.pos)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.click_pressed = False
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            if self.settings_open:
                self.close_settings()
            elif self.shop_open:
                self.close_shop()

    def _handle_settings_click(self, pos) -> None:
        for btn, preset in zip(self.settings_buttons, cfg.RESOLUTION_PRESETS):
            if btn.rect.collidepoint(pos):
                self.apply_resolution(*preset)
                return
        if self.done_button.rect.collidepoint(pos):
            self.close_settings()

    def _handle_game_click(self, pos) -> None:
        if self.shop_button.rect.collidepoint(pos):
            self.open_shop()
        elif self.settings_button.rect.collidepoint(pos):
            self.open_settings()
        elif self.click_area_rect.collidepoint(pos):
            self.click_pressed = True
            self.balance += self.per_click
            self.spawn_floater(pos, f"+{self.per_click}")
        elif self.click_button.rect.collidepoint(pos):
            self.try_buy_click_upgrade()
        elif self.passive_button.rect.collidepoint(pos):
            self.try_buy_passive_upgrade()

    def _handle_shop_click(self, pos) -> None:
        if self.shop_close_button.rect.collidepoint(pos):
            self.close_shop()
            return
        for skin_id, rect in self.shop_cards:
            if rect.collidepoint(pos):
                self.try_buy_or_select_skin(skin_id)
                return

    def spawn_floater(self, pos, text: str) -> None:
        self.floaters.append([pos[0], pos[1] - 20, text, 255, 0.0])

    # ---------------- update ----------------

    def update(self, dt: float) -> None:
        # Passive income, accumulated fractionally for smoothness.
        self.passive_accumulator += self.per_second * dt
        self._update_effect_particles(dt)
        if self.passive_accumulator >= 1:
            whole = int(self.passive_accumulator)
            self.balance += whole
            self.passive_accumulator -= whole

        mouse_pos = pygame.mouse.get_pos()
        if self.settings_open:
            for btn in self.settings_buttons:
                btn.update_hover(mouse_pos)
            self.done_button.update_hover(mouse_pos)
            return
        if self.shop_open:
            self.shop_close_button.update_hover(mouse_pos)
            return

        self.settings_button.update_hover(mouse_pos)
        self.shop_button.update_hover(mouse_pos)
        self.click_button.update_hover(mouse_pos)
        self.passive_button.update_hover(mouse_pos)

        for f in self.floaters:
            f[4] += dt
            f[1] -= 40 * dt
            f[3] = max(0, 255 - int(f[4] * 220))
        self.floaters = [f for f in self.floaters if f[3] > 0]

        self.save_timer += dt
        if self.save_timer >= cfg.SAVE_INTERVAL:
            self.save_timer = 0.0
            self.save_progress()

    # ---------------- draw ----------------

    def draw_click_area(self, mouse_pos) -> None:
        hovered = self.click_area_rect.collidepoint(mouse_pos)
        skin_color = self.selected_skin_data()["color"]
        if self.click_pressed:
            color = tuple(max(0, channel - 35) for channel in skin_color)
        elif hovered:
            color = tuple(min(255, channel + 25) for channel in skin_color)
        else:
            color = skin_color
        pygame.draw.circle(self.screen, color, self.click_center,
                           self.click_radius)
        pygame.draw.circle(self.screen, cfg.TEXT_COLOR, self.click_center,
                           self.click_radius, 3)
        label = self.fonts["click_hint"].render("CLICK ME!", True, cfg.TEXT_COLOR)
        self.screen.blit(label, label.get_rect(center=self.click_center))

    def draw_panel(self, mouse_pos) -> None:
        pygame.draw.rect(self.screen, cfg.PANEL_COLOR, self.panel_rect)

        self.screen.blit(self.fonts["section"].render("UPGRADES", True, cfg.ACCENT_COLOR),
                         (round(16 * self.scale), self.balance_bar_height + round(16 * self.scale)))

        # Click upgrade button
        click_cost = cfg.click_upgrade_cost(self.click_level)
        click_name = cfg.click_upgrade_name(self.click_level)
        click_next = cfg.click_power(self.click_level + 1)
        click_detail = (f"Lv {self.click_level} {self.progression_label(self.click_level, cfg.MAX_MAIN_CLICK_LEVEL)} "
                        f"+{self.per_click} -> +{click_next}")
        self.click_button.draw(
            self.screen, self.fonts, click_name, click_detail,
            f"{self.format_number(click_cost)} $", self.balance >= click_cost, False)

        # Passive upgrade button
        passive_cost = cfg.passive_upgrade_cost(self.passive_level)
        passive_name = cfg.passive_upgrade_name(self.passive_level)
        passive_next = cfg.passive_income(self.passive_level + 1)
        passive_detail = (f"Lv {self.passive_level} {self.progression_label(self.passive_level, cfg.MAX_MAIN_PASSIVE_LEVEL)} "
                          f"+{self.format_number(self.per_second)}/s -> "
                          f"+{self.format_number(passive_next)}/s")
        self.passive_button.draw(
            self.screen, self.fonts, passive_name, passive_detail,
            f"{self.format_number(passive_cost)} $", self.balance >= passive_cost, False)

    def draw(self, mouse_pos) -> None:
        width, height = self.window_size
        self.screen.fill(cfg.BG_COLOR)

        # Balance bar at the top
        bar = pygame.Rect(0, 0, width, self.balance_bar_height)
        pygame.draw.rect(self.screen, cfg.BAR_COLOR, bar)
        pygame.draw.line(self.screen, cfg.ACCENT_COLOR, (0, self.balance_bar_height),
                         (width, self.balance_bar_height), 2)
        center_x = (width - self.side_panel_width) // 2
        label = self.fonts["balance_label"].render("BALANCE", True, cfg.MUTED_TEXT_COLOR)
        value = self.fonts["balance_big"].render(f"{self.balance} $", True, cfg.TEXT_COLOR)
        self.screen.blit(label, label.get_rect(midtop=(center_x, round(8 * self.scale))))
        self.screen.blit(value, value.get_rect(midtop=(center_x, round(26 * self.scale))))

        # Per-click / per-second stats under the balance
        stats = self.fonts["small"].render(
            f"+{self.per_click}/click   +{self.per_second}/sec", True, cfg.MUTED_TEXT_COLOR)
        self.screen.blit(stats, stats.get_rect(
            midtop=(center_x, self.balance_bar_height - round(2 * self.scale))))

        self._draw_effect_particles()
        self.draw_click_area(mouse_pos)
        self.draw_panel(mouse_pos)

        # Shop and settings buttons
        self.shop_button.draw(self.screen, self.fonts["small"],
                              cfg.BUY_BUTTON_COLOR, cfg.BUY_BUTTON_AFFORDABLE_COLOR)
        self.settings_button.draw(self.screen, self.fonts["settings_button"],
                                  cfg.BUY_BUTTON_COLOR, cfg.BUY_BUTTON_AFFORDABLE_COLOR)

        # Floating "+N" texts
        for x, y, text, alpha, _ in self.floaters:
            surf = self.fonts["popup"].render(text, True, cfg.TEXT_COLOR)
            surf.set_alpha(alpha)
            self.screen.blit(surf, (x - surf.get_width() // 2, y))

        if self.settings_open:
            self.draw_settings()
        elif self.shop_open:
            self.draw_shop()

        pygame.display.flip()

    def draw_shop(self) -> None:
        overlay = pygame.Surface(self.window_size, pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 185))
        self.screen.blit(overlay, (0, 0))
        title = self.fonts["settings_title"].render("SKIN SHOP", True, cfg.ACCENT_COLOR)
        self.screen.blit(title, title.get_rect(midtop=(self.window_size[0] // 2, 22)))
        for skin_id, rect in self.shop_cards:
            skin = next(item for item in cfg.SKINS if item["id"] == skin_id)
            owned = skin_id in self.owned_skins
            selected = skin_id == self.selected_skin
            affordable = self.balance >= skin["price"]
            fill = cfg.BUY_BUTTON_AFFORDABLE_COLOR if affordable or owned else cfg.BUY_BUTTON_COLOR
            pygame.draw.rect(self.screen, fill, rect, border_radius=8)
            border = skin["color"] if selected else cfg.MUTED_TEXT_COLOR
            pygame.draw.rect(self.screen, border, rect, 3 if selected else 2, border_radius=8)
            preview = pygame.Rect(rect.x + rect.width // 2 - rect.height // 5,
                                  rect.y + 10, rect.height * 2 // 5, rect.height * 2 // 5)
            pygame.draw.circle(self.screen, skin["color"], preview.center, preview.width // 2)
            name = self.fonts["small"].render(skin["name"], True, cfg.TEXT_COLOR)
            self.screen.blit(name, name.get_rect(centerx=rect.centerx,
                                                  top=rect.y + rect.height // 2 + 2))
            if selected:
                status = "SELECTED"
            elif owned:
                status = "OWNED"
            else:
                status = f"{self.format_number(skin['price'])} $"
            status_surf = self.fonts["small"].render(status, True, cfg.TEXT_COLOR)
            self.screen.blit(status_surf, status_surf.get_rect(centerx=rect.centerx, bottom=rect.bottom - 8))
        self.shop_close_button.update_hover(pygame.mouse.get_pos())
        self.shop_close_button.draw(self.screen, self.fonts["small"],
                                    cfg.BUY_BUTTON_COLOR, cfg.BUY_BUTTON_AFFORDABLE_COLOR)

    def draw_settings(self) -> None:
        """Dimmed overlay with preset resolution buttons."""
        overlay = pygame.Surface(self.window_size, pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        self.screen.blit(overlay, (0, 0))

        title = self.fonts["settings_title"].render("SETTINGS", True, cfg.ACCENT_COLOR)
        self.screen.blit(title, title.get_rect(
            midtop=(self.window_size[0] // 2,
                    self.done_button.rect.top // 2 - title.get_height() // 2)))

        for btn, preset in zip(self.settings_buttons, cfg.RESOLUTION_PRESETS):
            current = preset == self.window_size
            color = cfg.BUY_BUTTON_AFFORDABLE_COLOR if current else cfg.BUY_BUTTON_COLOR
            hover = cfg.BUY_BUTTON_AFFORDABLE_HOVER_COLOR if current else cfg.BUY_BUTTON_AFFORDABLE_COLOR
            btn.draw(self.screen, self.fonts["settings_button"], color, hover)
        self.done_button.draw(self.screen, self.fonts["settings_button"],
                              cfg.BUY_BUTTON_COLOR, cfg.BUY_BUTTON_AFFORDABLE_COLOR)

    # ---------------- loop ----------------

    def run(self) -> None:
        try:
            while self.running:
                dt = self.clock.tick(cfg.FPS) / 1000.0
                for event in pygame.event.get():
                    self.handle_event(event)
                self.update(dt)
                self.draw(pygame.mouse.get_pos())
        finally:
            self.save_progress()
            pygame.quit()
            sys.exit(0)
