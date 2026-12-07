"""Game state, UI and main loop. Layout scales to any window resolution."""
import math
import sys

import pygame

import settings as cfg
import display_settings
import savegame

import os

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

	# --- skin shop state ---
	self.owned_skins = ["skin_1"]
	self.selected_skins = "skin_1"
	self.skin_buttons = []

        self.click_pressed = False
        self.floaters = []          # floating "+N" texts: [x, y, text, alpha, age]
        self.save_timer = 0.0
        self.passive_accumulator = 0.0

        # --- settings screen ---
        self.settings_open = False
        self.settings_buttons = []
        self._build_settings_buttons()

	# --- skins ---
	self.skin_images = self._load_skin_images()

    def _load_skin_images(self) -> list[pygame.Surface]:
	images = []
	for skin in cfg.SKINS:
	    path = os.path.join(cfg.SKIN_IMAGE_DIR, skin["image"])
	    try:
		image = pygame.image.load(path).convert_alpha()
	    except (pygame.error, FileNotFoundError):
		image = pygame.Surface((128, 128), pygae.SRCALPHA)
		pygame.draw.circle(image, (120,120, 140), (64, 64), 56)
		pygame.draw.circle(image, (30, 30, 40), (64, 64), 56, 4)
	    images.append(image)
	return images

    def _fit_image(
	self,
	image: pygame.Surface,
	max_size: int,
    ) -> pygame.Surface:
	width, height = image.get_size()
	if width <= 0 or height <= 0:
	    return pygame.Surface((max_size, max_size). pygame.SRCALPHA)
	scale = min(max_size / width, max_size / height)
	new_size = (
	    max(1, round(width * scale)),
	    max(1, round(height * scale)),
	}
	return pygame.transform.smoothscale(image, new_size)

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
        self.side_panel_width = max(170, round(cfg.SIDE_PANEL_WIDTH * s))
        self.balance_bar_height = round(cfg.BALANCE_BAR_HEIGHT * s)
        available_height = max(180, height - self.balance_bar_height)
        self.click_radius = min(round(cfg.CLICK_AREA_RADIUS * s),
                                max(55, available_height // 3))

        panel_x = 0
        self.panel_rect = pygame.Rect(panel_x, self.balance_bar_height,
                                      self.side_panel_width,
                                      height - self.balance_bar_height)
        center_x = width // 2
        center_y = self.balance_bar_height + available_height // 2
        min_center_x = self.side_panel_width + self.click_radius + round(24 * s)
        if center_x < min_center_x:
            center_x = min_center_x
        if center_x + self.click_radius > width:
            center_x = max(self.click_radius, width - self.click_radius)
        self.click_center = (center_x, center_y)
        self.click_area_rect = pygame.Rect(0, 0, self.click_radius * 2,
                                           self.click_radius * 2)
        self.click_area_rect.center = self.click_center

        btn_w = self.side_panel_width - round(20 * s)
        row_h = max(58, round(68 * s))
        top = self.balance_bar_height + round(20 * s)
        self.click_button = UpgradeButton(pygame.Rect(round(10 * s), top, btn_w, row_h))
        self.passive_button = UpgradeButton(
            pygame.Rect(round(16 * s), top + row_h + round(16 * s), btn_w, row_h))
	self.skin_buttons = []
	sin_size = round(72 * s)
	skin_gap = round(12 * s)
	skin_top = self.passive_button.rect.bottom + round(28 * s)
	for index in range(len(cfg.SKINS)):
	    col - index % 2
	    row = index // 2
	    x = self.panel_rect.x + round(16 * s) + col * (skin_size + skin_gap)
	    y = skin_top + row * (skin_sixe + skin_gap)
	    self.skin_buttons.append({
		"index": index,
		"rect": pygame.Rect(x, y, skin_size, skin_size),
		"hovered": False,
	    })
	self.ski_buttons
	skin_size = round(64 * s)
	self.skin_image_surfaces = []
	for image in self.skin_images:
	    self.skin_image_surfaces.append(
		self._fit_image(image, skin_size - round(10 * s))
	    )

        # Settings gear button in the top bar (top-right corner)
        gear = round(36 * s)
        self.settings_button = SimpleButton(
            pygame.Rect(width - gear - round(16 * s),
                        (self.balance_bar_height - gear) // 2, gear, gear),
            "≡")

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
            savegame.save(self.balance, self.click_level, self.passive_level)

    def try_buy_passive_upgrade(self) -> None:
        cost = cfg.passive_upgrade_cost(self.passive_level)
        if self.balance >= cost:
            self.balance -= cost
            self.passive_level += 1
            savegame.save(self.balance, self.click_level, self.passive_level)

    def try_buy_or_select_skin(self, index: int) -> None:
	skin = cfg.SKINS[index]
	if skin["id"] in self.owned_skins:
	    self.selected_skin = skin["id"]
	    self.save_all()
	    return
	if self.balance >= skin["price"]:
	    self.balance -= skin["price"]
	    self.owned_skins.append(skin["id"])
	    self.selected_skin = skin["id"]
	    self.save_all()

    # ---------------- settings screen ----------------

    def apply_resolution(self, width: int, height: int) -> None:
        """Switch the window to a new resolution and persist the choice."""
        self.screen = pygame.display.set_mode((width, height), pygame.RESIZABLE)
        self._build_fonts_and_layout(width, height)
        self._build_settings_buttons()
        display_settings.save_resolution(width, height)

    def open_settings(self) -> None:
        self.settings_open = True

    def close_settings(self) -> None:
        self.settings_open = False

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
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.settings_open:
                self._handle_settings_click(event.pos)
            else:
                self._handle_game_click(event.pos)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.click_pressed = False
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            if self.settings_open:
                self.close_settings()

    def _handle_settings_click(self, pos) -> None:
        for btn, preset in zip(self.settings_buttons, cfg.RESOLUTION_PRESETS):
            if btn.rect.collidepoint(pos):
                self.apply_resolution(*preset)
                return
        if self.done_button.rect.collidepoint(pos):
            self.close_settings()

    def _handle_game_click(self, pos) -> None:
        if self.settings_button.rect.collidepoint(pos):
            self.open_settings()
	for skin_button in self.skin_buttons:
	    if ski_utton["rect"].collidepoint(pos):
		self.try_buy_or_select_skin(skin_button["index"])
        elif self.click_area_rect.collidepoint(pos):
            self.click_pressed = True
            self.balance += self.per_click
            self.spawn_floater(pos, f"+{self.per_click}")
        elif self.click_button.rect.collidepoint(pos):
            self.try_buy_click_upgrade()
        elif self.passive_button.rect.collidepoint(pos):
            self.try_buy_passive_upgrade()
 	    return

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
        if self.settings_open:
            for btn in self.settings_buttons:
                btn.update_hover(mouse_pos)
            self.done_button.update_hover(mouse_pos)
            return

        self.settings_button.update_hover(mouse_pos)
        self.click_button.update_hover(mouse_pos)
        self.passive_button.update_hover(mouse_pos)

	for skin_button in self.skin_buttons:
	    skin_buttons["hovered"] = skin_button["rect"].collidepoint(mouse_pos)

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
        skin_index = next(
	    (
		index
		for index, skin in enumerate(cfg.SKINS)
		if skin["id"] == self.selected_skin
	    ),
	    0,
	)
	image = self.skin_images[skin_index]
	scaled = self._fit_image(
	    image,
	    round(self.click_radius * 2 * 0.92),
	)
	if self.click_pressed:
	    pygame.draw.circle(
		self.screen,
		cfg.CLICK_AREA_HOVER_COLOR,
		self.click_center,
		self.click_radius,
		4,
	    )
	elif hovered:
	    pygame.draw.circle(
		self.screen,
		cfg.CLICK_AREA_HOVER_COLOR,
		self.click_center,
		self.click_radius,
		4,
	    )

        if self.click_pressed:
            color = cfg.CLICK_AREA_PRESSED_COLOR
        elif hovered:
            color = cfg.CLICK_AREA_HOVER_COLOR
        else:
            color = cfg.CLICK_AREA_COLOR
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
	self.draw_skin_shop(mouse_pos)

    s = self.scale
    title_x = self.panel_rect.x + round(16 * s)
    title_y = self.passive_utton.rect.bottom + round(10 * s)
    title = self.fonts["section"].render("SKINS", True, cfg.ACCENT_COLOR)
    self.screen.blit(title, (title_x, title_y))
    for button in self.skin_buttons:
	index = button["index"]
	skin = cfg.SKINS[index]
	rect = button["rect"]
	owned = skin["id"] in self.owned_skins
	selected = self.selected_skin == skin["id"]
	border = cfg.ACCENT_COLOR if selected else cfg.MUTED_TEXT_COLOR
	pygame.draw.rect(self.screen, cfg.RANEL_COLOR, rect, border_radius=10)
	pygame.draw.rect(self.screen, border, rect, 2, border_radius=10)

	preview_color = (90, 170, 155) if index == 0 else (140, 140, 170)
	pygame.draw.circle(
	    self.screen,
	    preview_color,
	    rect_center,
	    round(rect.width * 0.28),
	)
	if not owned:
	    price = self.fonts["small"].render(
		f"{skin['price']} $",
		True,
		cfg.TEXT_COLOR,
	    )
	    self.screen.blit(
		price,
		price.get_rect(midbottom=(rect.centerx, rect.bottom - 4)),
	    )
	if button["hovered"]:
	    overlay = pygame.Surface(rect.size, pygame.SRCALPHA)
	    overlay.fill((255, 255, 255, 35))
	    self.screen.blit(overlay, rect.topleft)

    def draw_skin_shop(self, mouse_pos) -> None:
	s = self.scale
	x = self.panel_rect.x + round(16 * s)
	y = self.passive_button.rect.bottom + round(24 * s)
	title = self.fonts["section"].render("SKINS", True. cfg.ACCENT_COLOR)
	self.screen.blit(title,, (x, y))
	for button in sekf.skin_buttons:
	    index = button["index"]
	    skin = cfg.SKINS[index]
	    rect = button["rect"]
	    owned = skin["id"] in self.owned_skins
	    selected = self.selected_skin == ski["id"]
	    border = cfg.ACCENT_COLOR if selected else cfg.MUTED_TEXT_COLOR
	    pygame.draw.rect(self.screen, cfg.PANEL_COLOR, rect, border_radius=10)
	    pygame.draw.rect(self.screen, border, rect, 2, border_radius=10)
	    image = self.sin_image_surfaces[index]
	    image_rect = image.get_rect(center=rect.center)
	    self.screen.blit(image, image_rect)
	    if not owned:
		price = self.fonts["small"].render(
		    f"{skin['price']} $", True, cfg.TEXT_COLOR
		    )
		    self.screen.blit(
			price,
			price.get_rect(midbottom=(rect.centerx, rect.bottom - 3)),
		    )
		    if button["hovered"]:
			overlay = pygame.Surface(rect.size, pygame.SRCALPHA)
			overlay.fill((255, 255, 255, 35))
			self.screen.blit(overlay, rect.topleft)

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

        self.draw_click_area(mouse_pos)
        self.draw_panel(mouse_pos)

        # Settings gear button
        self.settings_button.draw(self.screen, self.fonts["settings_button"],
                                  cfg.BUY_BUTTON_COLOR, cfg.BUY_BUTTON_AFFORDABLE_COLOR)

        # Floating "+N" texts
        for x, y, text, alpha, _ in self.floaters:
            surf = self.fonts["popup"].render(text, True, cfg.TEXT_COLOR)
            surf.set_alpha(alpha)
            self.screen.blit(surf, (x - surf.get_width() // 2, y))

        if self.settings_open:
            self.draw_settings()

        pygame.display.flip()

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
            savegame.save(self.balance, self.click_level, self.passive_level)
            pygame.quit()
            sys.exit(0)
