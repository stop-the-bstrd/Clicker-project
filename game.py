"""Game state, UI and main loop."""
import math
import sys

import pygame

import settings as cfg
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


class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((cfg.WIDTH, cfg.HEIGHT))
        pygame.display.set_caption(cfg.TITLE)
        self.clock = pygame.time.Clock()
        self.running = True

        self.fonts = {
            "balance_big": pygame.font.SysFont("arial", 44, bold=True),
            "balance_label": pygame.font.SysFont("arial", 20),
            "click_hint": pygame.font.SysFont("arial", 22, bold=True),
            "section": pygame.font.SysFont("arial", 22, bold=True),
            "button_title": pygame.font.SysFont("arial", 19, bold=True),
            "small": pygame.font.SysFont("arial", 15),
            "price": pygame.font.SysFont("arial", 18, bold=True),
            "popup": pygame.font.SysFont("arial", 22, bold=True),
        }

        # --- state (loaded or fresh) ---
        saved = savegame.load()
        self.balance = saved["balance"] if saved else 0
        self.click_level = saved["click_level"] if saved else 0
        self.passive_level = saved["passive_level"] if saved else 0

        # --- layout ---
        panel_x = cfg.WIDTH - cfg.SIDE_PANEL_WIDTH
        self.panel_rect = pygame.Rect(panel_x, cfg.BALANCE_BAR_HEIGHT,
                                      cfg.SIDE_PANEL_WIDTH,
                                      cfg.HEIGHT - cfg.BALANCE_BAR_HEIGHT)
        self.click_center = (panel_x // 2, (cfg.HEIGHT + cfg.BALANCE_BAR_HEIGHT) // 2)
        self.click_area_rect = pygame.Rect(0, 0, cfg.CLICK_AREA_RADIUS * 2,
                                           cfg.CLICK_AREA_RADIUS * 2)
        self.click_area_rect.center = self.click_center

        btn_w = cfg.SIDE_PANEL_WIDTH - 32
        row_h = 92
        top = cfg.BALANCE_BAR_HEIGHT + 60
        self.click_button = UpgradeButton(pygame.Rect(16, top, btn_w, row_h))
        self.passive_button = UpgradeButton(
            pygame.Rect(16, top + row_h + 16, btn_w, row_h))

        self.click_pressed = False
        self.floaters = []          # floating "+N" texts: [x, y, text, alpha, age]
        self.save_timer = 0.0
        self.passive_accumulator = 0.0

    # ---------------- economy ----------------

    @property
    def per_click(self) -> int:
        return self.click_level + 1

    @property
    def per_second(self) -> int:
        return cfg.PASSIVE_INCOME_TABLE[self.passive_level]

    def try_buy_click_upgrade(self) -> None:
        if self.click_level >= cfg.MAX_CLICK_LEVEL:
            return
        cost = cfg.click_upgrade_cost(self.click_level)
        if self.balance >= cost:
            self.balance -= cost
            self.click_level += 1
            savegame.save(self.balance, self.click_level, self.passive_level)

    def try_buy_passive_upgrade(self) -> None:
        if self.passive_level >= cfg.MAX_PASSIVE_LEVEL:
            return
        cost = cfg.passive_upgrade_cost(self.passive_level)
        if self.balance >= cost:
            self.balance -= cost
            self.passive_level += 1
            savegame.save(self.balance, self.click_level, self.passive_level)

    # ---------------- events ----------------

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.click_area_rect.collidepoint(event.pos):
                self.click_pressed = True
                self.balance += self.per_click
                self.spawn_floater(event.pos, f"+{self.per_click}")
            elif self.click_button.rect.collidepoint(event.pos):
                self.try_buy_click_upgrade()
            elif self.passive_button.rect.collidepoint(event.pos):
                self.try_buy_passive_upgrade()
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.click_pressed = False

    def spawn_floater(self, pos, text: str) -> None:
        self.floaters.append([pos[0], pos[1] - 20, text, 255, 0.0])

    # ---------------- update ----------------

    def update(self, dt: float) -> None:
        # Passive income, accumulated fractionally for smoothness.
        self.passive_accumulator += self.per_second * dt
        if self.passive_accumulator >= 1:
            whole = int(self.passive_accumulator)
            self.balance += whole
            self.passive_accumulator -= whole

        mouse_pos = pygame.mouse.get_pos()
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
            savegame.save(self.balance, self.click_level, self.passive_level)

    # ---------------- draw ----------------

    def draw_click_area(self, mouse_pos) -> None:
        hovered = self.click_area_rect.collidepoint(mouse_pos)
        if self.click_pressed:
            color = cfg.CLICK_AREA_PRESSED_COLOR
        elif hovered:
            color = cfg.CLICK_AREA_HOVER_COLOR
        else:
            color = cfg.CLICK_AREA_COLOR
        pygame.draw.circle(self.screen, color, self.click_center,
                           cfg.CLICK_AREA_RADIUS)
        pygame.draw.circle(self.screen, cfg.TEXT_COLOR, self.click_center,
                           cfg.CLICK_AREA_RADIUS, 3)
        label = self.fonts["click_hint"].render("CLICK ME!", True, cfg.TEXT_COLOR)
        self.screen.blit(label, label.get_rect(center=self.click_center))

    def draw_panel(self, mouse_pos) -> None:
        pygame.draw.rect(self.screen, cfg.PANEL_COLOR, self.panel_rect)

        self.screen.blit(self.fonts["section"].render("UPGRADES", True, cfg.ACCENT_COLOR),
                         (16, cfg.BALANCE_BAR_HEIGHT + 16))

        # Click upgrade button
        click_maxed = self.click_level >= cfg.MAX_CLICK_LEVEL
        name = cfg.CLICK_UPGRADE_NAMES[self.click_level]
        if click_maxed:
            detail = f"+{self.per_click} per click (MAX)"
            price_text = "MAX"
            affordable = False
        else:
            cost = cfg.click_upgrade_cost(self.click_level)
            next_name = cfg.CLICK_UPGRADE_NAMES[self.click_level + 1]
            detail = f"+{self.per_click} per click -> {next_name}: +{self.per_click + 1}"
            price_text = f"{cost} $"
            affordable = self.balance >= cost
        self.click_button.draw(self.screen, self.fonts, name, detail,
                               price_text, affordable, click_maxed)

        # Passive upgrade button
        passive_maxed = self.passive_level >= cfg.MAX_PASSIVE_LEVEL
        pname = cfg.PASSIVE_UPGRADE_NAMES[self.passive_level]
        if passive_maxed:
            pdetail = f"+{self.per_second}/sec (MAX)"
            pprice = "MAX"
            paffordable = False
        else:
            pcost = cfg.passive_upgrade_cost(self.passive_level)
            pnext = cfg.PASSIVE_INCOME_TABLE[self.passive_level + 1]
            pdetail = f"+{self.per_second}/sec -> +{pnext}/sec"
            pprice = f"{pcost} $"
            paffordable = self.balance >= pcost
        self.passive_button.draw(self.screen, self.fonts, pname, pdetail,
                                 pprice, paffordable, passive_maxed)

    def draw(self, mouse_pos) -> None:
        self.screen.fill(cfg.BG_COLOR)

        # Balance bar at the top
        bar = pygame.Rect(0, 0, cfg.WIDTH, cfg.BALANCE_BAR_HEIGHT)
        pygame.draw.rect(self.screen, cfg.BAR_COLOR, bar)
        pygame.draw.line(self.screen, cfg.ACCENT_COLOR, (0, cfg.BALANCE_BAR_HEIGHT),
                         (cfg.WIDTH, cfg.BALANCE_BAR_HEIGHT), 2)
        label = self.fonts["balance_label"].render("BALANCE", True, cfg.MUTED_TEXT_COLOR)
        value = self.fonts["balance_big"].render(f"{self.balance} $", True, cfg.TEXT_COLOR)
        center_x = (cfg.WIDTH - cfg.SIDE_PANEL_WIDTH) // 2
        self.screen.blit(label, label.get_rect(midtop=(center_x, 8)))
        self.screen.blit(value, value.get_rect(midtop=(center_x, 26)))

        # Per-click / per-second stats under the balance
        stats = self.fonts["small"].render(
            f"+{self.per_click}/click   +{self.per_second}/sec", True, cfg.MUTED_TEXT_COLOR)
        self.screen.blit(stats, stats.get_rect(midtop=(center_x, cfg.BALANCE_BAR_HEIGHT - 2)))

        self.draw_click_area(mouse_pos)
        self.draw_panel(mouse_pos)

        # Floating "+N" texts
        for x, y, text, alpha, _ in self.floaters:
            surf = self.fonts["popup"].render(text, True, cfg.TEXT_COLOR)
            surf.set_alpha(alpha)
            self.screen.blit(surf, (x - surf.get_width() // 2, y))

        pygame.display.flip()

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
            savegame.save(self.balance, self.click_level, self.passive_level)
            pygame.quit()
            sys.exit(0)
