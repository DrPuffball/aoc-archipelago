"""The client's "Tracker" tab (user, 2026-12-04): what is left in the seed, visually. The logic and the lists come
from tracker.py (no Kivy there); this file is only the window.

Modelled on the usual Archipelago trackers (user, 2026-12-04: "a UI friendly visual way to track things too"):
- PopTracker packs and the archipelago.gg game trackers show an item grid: every key item a tile, greyed until you
  have it, with a count on the progressive ones -> the Items view.
- They show each area as a box with found/total and an accessibility colour (PopTracker: map squares; ALttP web
  tracker: a region list with checked/total), opening a list of its checks -> the Overview cards.
- PopTracker map squares open their checks -> the Map & checks view: a mission's Korok seeds and chests drawn where
  they are on its stage, and its checks listed.
Colours everywhere: gold = in logic now, red = out of logic, green = found. With "Follow game" on, the tab picks the
mission under the world map's cursor in the game."""

from __future__ import annotations

import logging
import math
from collections import Counter
from typing import Any

from .tracker import DONE, ITEM_SECTIONS, LOGIC, OUT, STATUS_TEXT, UNKNOWN, Place, cursor_place, item_tiles, \
    CHAIN_GROUP, CHAIN_HERO, chain_steps, HIDE_MISSIONS_WITHOUT_SPOTS, LAB_GRID, LAB_LINKS, LAB_PLACE, LEVEL_PLACES, TIER_PLACES, by_hero, by_material, kind_counts, level_of, listed_in_tab, locked_by_item, place_stage, spot_level, spot_text, stage_bounds, stage_levels, stage_outline, tracker_places
from ..data_positions import BACKDROP
from .progress import material_index

logger = logging.getLogger("Client")

COLOURS = {DONE: (0.42, 0.68, 0.45, 1), LOGIC: (1.0, 0.84, 0.3, 1), OUT: (0.86, 0.38, 0.38, 1),
           UNKNOWN: (0.75, 0.78, 0.82, 1)}
HEX = {k: "".join(f"{int(c * 255):02x}" for c in v[:3]) for k, v in COLOURS.items()}
SECTION_COLOURS = {"Heroes": (0.2, 0.55, 0.55, 1), "Sheikah Slate, Rods and Apples": (0.22, 0.45, 0.8, 1),
                   "Upgrades": (0.5, 0.36, 0.72, 1), "Unlocks and rewards": (0.78, 0.48, 0.2, 1)}
CARD_BG, CARD_W, TILE_W = (0.13, 0.15, 0.19, 1), 250, 170
MAX_ROWS = 400  # checks listed for one place (Hero levels has thousands): the rest as a count
VIEWS = ("Overview", "Items", "Map & checks")
HELP = {"Overview": "Every mission and challenge: the bar shows what you found (green) and what is in logic now (gold). "
                    "Click a card for its map and checks.",
        "Items": "What you have: lit tiles are received, grey ones are still out there; numbers are have / in the seed.",
        "Map & checks": "Point at a pin on the map to see what it needs. Stages with more than one level: pick one "
                        "above the map."}
FLOOR, FLOOR_EDGE = (0.33, 0.35, 0.4, 1), (0.62, 0.65, 0.72, 1)
# "All levels" draws every level of a stage in one solid colour (user, 2026-12-04: no faded second layer); picking a
# level (user: "click through the different layers like in the game") lights that level and dims the rest, as the
# game's map does, and fades the pins on other levels.
LEVEL_ON, LEVEL_EDGE, LEVEL_OFF, LEVEL_OFF_EDGE = (0.42, 0.45, 0.52, 1), (0.85, 0.88, 0.95, 1), (0.2, 0.21, 0.25, 1), \
    (0.3, 0.32, 0.37, 1)
OTHER_LEVEL_ALPHA = 0.28
# The player marker (user, 2026-12-04: "a player position marker that looks similar to the one ingame"): our own
# drawing like the game's pause map arrow: a solid bright yellow triangle with a thin dark rim, pointing the way the hero
# faces; a dot until the heading is known. Points on a unit square, forward = +u.
ARROW = [(1.0, 0.0), (-0.62, 0.78), (-0.62, -0.78)]
MARKER, MARKER_RIM = (1.0, 0.98, 0.05, 1), (0.08, 0.07, 0.0, 1)
# The game's arrow colour for each party slot (minimap, pause map and party screens) [sampled from the party screen,
# 2026-12-05]: yellow, light blue, green, lilac.
# How far the map's pins and arrows (and its key) grow and shrink with the map: (smallest, largest) times their size at
# a 320 dp map. The key never shrinks below its normal size, so its text stays readable.
MAP_SCALE, KEY_SCALE = (0.7, 2.2), (1.0, 1.6)
SLOT_ARROW = ((1.0, 1.0, 0.03, 1), (0.0, 1.0, 1.0, 1), (0.0, 1.0, 0.02, 1), (0.85, 0.65, 1.0, 1))


def slot_colour(slot: int | None):
    return SLOT_ARROW[slot] if slot is not None and 0 <= slot < len(SLOT_ARROW) else MARKER
# A Korok leaf (pointing up, stem at the bottom) as (x, y) on a unit square centred on the spot: our own drawing.
LEAF = [(0.0, -0.5), (0.22, -0.3), (0.36, -0.02), (0.33, 0.24), (0.18, 0.42), (0.0, 0.5), (-0.18, 0.42),
        (-0.33, 0.24), (-0.36, -0.02), (-0.22, -0.3)]


def build_tracker_tab(manager) -> Any:
    from kivy.clock import Clock
    from kivy.core.text import Label as CoreLabel
    from kivy.core.window import Window
    from kivy.graphics import Color, Ellipse, InstructionGroup, Line, Mesh, Rectangle, RoundedRectangle
    from kivy.graphics.tesselator import TYPE_POLYGONS, WINDING_ODD, Tesselator
    from kivy.metrics import dp, sp
    from kivy.uix.behaviors import ButtonBehavior
    from kivy.uix.boxlayout import BoxLayout
    from kivy.uix.gridlayout import GridLayout
    from kivy.uix.label import Label
    from kivy.uix.scrollview import ScrollView
    from kivy.uix.stacklayout import StackLayout
    from kivy.uix.widget import Widget
    from kivymd.uix.button import MDButtonText
    from kivymd.uix.label import MDLabel
    from kvui import ToggleButton

    ctx = manager.ctx
    view: dict[str, Any] = {"places": [], "selected": None, "hero": None, "sig": None, "cursor": None, "spot": None, "level": None,
                            "shown": False, "playing": None,
                            "view": "Overview", "have": Counter(), "seed": None}

    def text(t: str, size: float = 14, colour=(0.92, 0.93, 0.95, 1), h: float | None = None, **kw) -> Label:
        label = Label(text=t, markup=True, font_size=sp(size), color=colour, halign=kw.pop("halign", "left"),
                      valign=kw.pop("valign", "middle"), shorten=True, shorten_from="right", **kw)
        if h is not None:
            label.size_hint_y, label.height = None, dp(h)
        label.bind(size=lambda w, s: setattr(w, "text_size", s))
        return label

    class Row(ButtonBehavior, Label):
        """A clickable line with a background (plain Kivy: KivyMD's hover highlight misplaces inside a scroll view)."""

        def __init__(self, bg=(0, 0, 0, 0), mark=None, **kw) -> None:
            kw.setdefault("markup", True)
            kw.setdefault("halign", "left")
            kw.setdefault("valign", "middle")
            kw.setdefault("size_hint_y", None)
            kw.setdefault("height", dp(26))
            kw.setdefault("font_size", sp(14))
            kw.setdefault("padding", (dp(24) if mark else dp(8), 0))
            super().__init__(**kw)
            # The requested height is a minimum: in a narrow window the text wraps and the row grows to fit it
            # (a fixed height let wrapped lines spill over the neighbouring rows).
            self._min_h = self.height
            self.bind(texture_size=self._fit)
            with self.canvas.before:
                self._bg_colour = Color(*bg)
                self._bg = Rectangle(pos=self.pos, size=self.size)
                self._mark = None
                if mark:  # (a drawn square: the client's font has no bullet glyph)
                    Color(*mark)
                    self._mark = Rectangle(size=(dp(9), dp(9)))
            self.bind(pos=self._sync, size=self._sync)

        def _sync(self, *_a) -> None:
            self._bg.pos, self._bg.size = self.pos, self.size
            if self._mark is not None:
                self._mark.pos = (self.x + dp(8), self.center_y - dp(4.5))
            self.text_size = (self.width, None)

        def _fit(self, *_a) -> None:
            self.height = max(self._min_h, self.texture_size[1] + dp(6))

        def set_bg(self, rgba) -> None:
            self._bg_colour.rgba = rgba

    class ViewButton(ButtonBehavior, Label):
        """One of the view switches (drawn here: KivyMD toggles half-restyle when switched from code)."""

        def __init__(self, label: str, **kw) -> None:
            super().__init__(text=label, font_size=sp(14), size_hint=(None, None), height=dp(34), width=dp(140), **kw)
            with self.canvas.before:
                self._fill = Color(0.16, 0.18, 0.23, 1)
                self._bg = RoundedRectangle(radius=[dp(17)])
            self.bind(pos=self._sync, size=self._sync)

        def _sync(self, *_a) -> None:
            self._bg.pos, self._bg.size = self.pos, self.size

        def active(self, on: bool) -> None:
            self._fill.rgba = (0.33, 0.6, 0.95, 1) if on else (0.16, 0.18, 0.23, 1)
            self.color = (0.05, 0.08, 0.15, 1) if on else (0.8, 0.85, 0.92, 1)
            self.bold = on

    class Bar(Widget):
        """A progress bar: found (green), then in logic (gold), out of the total."""

        def __init__(self, **kw) -> None:
            super().__init__(**kw)
            self.parts = (0, 0, 0)
            self.bind(pos=self.redraw, size=self.redraw)

        def set(self, found: int, logic: int, total: int) -> None:
            self.parts = (found, logic, total)
            self.redraw()

        def redraw(self, *_a) -> None:
            found, logic, total = self.parts
            r = [self.height / 2]
            self.canvas.clear()
            with self.canvas:
                Color(0.22, 0.24, 0.28, 1)
                RoundedRectangle(pos=self.pos, size=self.size, radius=r)
                if total:
                    w_found, w_logic = self.width * found / total, self.width * logic / total
                    if w_logic:
                        Color(*COLOURS[LOGIC])
                        RoundedRectangle(pos=self.pos, size=(max(w_found + w_logic, self.height), self.height),
                                         radius=r)
                    if w_found:
                        Color(*COLOURS[DONE])
                        RoundedRectangle(pos=self.pos, size=(max(w_found, self.height), self.height), radius=r)

    class HeroTab(ButtonBehavior, BoxLayout):
        """One hero's tab in Hero levels / Weapon levels: name, level now (when the game is read), found / total and
        a bar of its checks."""

        def __init__(self, hero: Place, now: int | None, **kw) -> None:
            super().__init__(orientation="vertical", size_hint_y=None, height=dp(50),
                             padding=(dp(10), dp(4), dp(10), dp(6)), spacing=dp(2), **kw)
            self.hero = hero.name
            with self.canvas.before:
                self._fill = Color(*CARD_BG)
                self._bg = RoundedRectangle(radius=[dp(6)])
                Color(*COLOURS[hero.status])
                self._stripe = RoundedRectangle(radius=[dp(3)])
            self.bind(pos=self._sync, size=self._sync)
            found, total = hero.count(DONE), len(hero.checks)
            lv = f"  [size={int(sp(11))}][color=9aa3ad]Lv {now}[/color][/size]" if now else ""
            self.add_widget(text(f"[b]{hero.name}[/b]{lv}", 13, h=18))
            self.add_widget(text(f"{found}/{total} found" + (f"   [color={HEX[LOGIC]}]{hero.count(LOGIC)} in logic"
                                                              f"[/color]" if hero.count(LOGIC) else ""),
                                 11, colour=(0.68, 0.71, 0.76, 1), h=14))
            bar = Bar(size_hint_y=None, height=dp(6))
            bar.set(found, hero.count(LOGIC), total)
            self.add_widget(bar)

        def _sync(self, *_a) -> None:
            self._bg.pos, self._bg.size = self.pos, self.size
            self._stripe.pos, self._stripe.size = (self.x, self.y), (dp(4), self.height)

        def selected(self, on: bool) -> None:
            self._fill.rgba = (0.22, 0.3, 0.42, 1) if on else CARD_BG

    class Card(ButtonBehavior, BoxLayout):
        """A place in the Overview: status stripe, name, what is left, and its bar."""

        def __init__(self, place: Place, locked: bool, **kw) -> None:
            super().__init__(orientation="vertical", size_hint_y=None, height=dp(70),
                             padding=(dp(14), dp(6), dp(10), dp(8)), spacing=dp(2), **kw)
            self.place = place
            with self.canvas.before:
                Color(*CARD_BG)
                self._bg = RoundedRectangle(radius=[dp(6)])
                Color(*COLOURS[place.status])
                self._stripe = RoundedRectangle(radius=[dp(3)])
                self._sel_colour = Color(1, 1, 1, 0)
                self._sel = Line(width=1.4)
            self.bind(pos=self._sync, size=self._sync)
            bits = [f"{k} {f}/{t}" for k, (f, t) in kind_counts(place).items() if k != "Other"]
            left = len(place.checks) - place.count(DONE)
            logic = place.count(LOGIC)
            if left == 0:
                bits.append(f"[color={HEX[DONE]}]all found[/color]")
            elif logic:
                bits.append(f"[color={HEX[LOGIC]}]{logic} in logic[/color]")
            elif locked:
                bits.append(f"[color={HEX[OUT]}]needs unlock[/color]")
            else:
                bits.append(f"{left} left")
            self.add_widget(text(f"[b]{place.name}[/b]", 14, h=20))
            self.add_widget(text("   ".join(bits), 12, colour=(0.68, 0.71, 0.76, 1), h=18))
            bar = Bar(size_hint_y=None, height=dp(7))
            bar.set(place.count(DONE), logic, len(place.checks))
            self.add_widget(bar)

        def _sync(self, *_a) -> None:
            self._bg.pos, self._bg.size = self.pos, self.size
            self._stripe.pos, self._stripe.size = (self.x, self.y), (dp(5), self.height)
            self._sel.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(6))

        def selected(self, on: bool) -> None:
            self._sel_colour.rgba = (1, 1, 1, 0.85) if on else (1, 1, 1, 0)

    class ItemTile(BoxLayout):
        """An item in the Items view: lit when you have it, grey otherwise; have/total for counted items."""

        def __init__(self, tile, **kw) -> None:
            super().__init__(orientation="vertical", size_hint_y=None, height=dp(62),
                             padding=(dp(10), dp(6)), spacing=dp(1), **kw)
            got = tile.have > 0
            full = tile.total > 1 and tile.have >= tile.total
            base = SECTION_COLOURS.get(tile.section, (0.5, 0.5, 0.5, 1))
            with self.canvas.before:
                Color(*(base if got else (0.17, 0.18, 0.21, 1)))
                self._bg = RoundedRectangle(radius=[dp(8)])
                Color(*((1, 1, 1, 0.9) if full else (1, 1, 1, 0)))
                self._edge = Line(width=1.3)
            self.bind(pos=self._sync, size=self._sync)
            dim = (0.55, 0.57, 0.6, 1)
            self.add_widget(text(f"[b]{tile.label}[/b]", 14, colour=(1, 1, 1, 1) if got else dim, h=20))
            if tile.total > 1 or (tile.have > 1 and not tile.total):
                count = f"{tile.have} / {tile.total}" if tile.total else str(tile.have)
            else:
                count = "received" if got else "not yet"
            line = f"{count}   {tile.detail}" if tile.detail else count
            self.add_widget(text(line, 12, colour=(0.95, 0.95, 0.95, 1) if got else dim, h=18))

        def _sync(self, *_a) -> None:
            self._bg.pos, self._bg.size = self.pos, self.size
            self._edge.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(8))

    def draw_pin(korok: bool, sx: float, sy: float, size: float, colour, fade: float = 1.0) -> None:
        """A map pin, drawn on the current canvas: a Korok seed's leaf or a treasure chest, in its check's colour (also
        the map key's icons)."""
        shade = (colour[0] * 0.55, colour[1] * 0.55, colour[2] * 0.55, fade)
        if korok:  # a leaf with its midrib
            pts = [(sx + u * size * 1.25, sy + v * size * 1.25) for u, v in LEAF]
            Color(*colour)
            Mesh(vertices=[c for x, y in [(sx, sy)] + pts + pts[:1] for c in (x, y, 0, 0)],
                 indices=list(range(len(pts) + 2)), mode="triangle_fan")
            Color(0, 0, 0, 0.75 * fade)  # an outline, so close pins stay apart
            Line(points=[c for p in pts for c in p], close=True, width=1.3)
            Color(*shade)
            Line(points=[sx, sy - size * 0.62, sx, sy + size * 0.45], width=1.2)
        else:  # a chest: body, darker lid, latch
            bw, bh = size * 1.1, size * 0.82
            bx, by = sx - bw / 2, sy - bh / 2
            Color(0, 0, 0, 0.75 * fade)
            Rectangle(pos=(bx - 1.5, by - 1.5), size=(bw + 3, bh + 3))
            Color(*colour)
            Rectangle(pos=(bx, by), size=(bw, bh))
            Color(*shade)
            Rectangle(pos=(bx, by + bh * 0.56), size=(bw, bh * 0.44))
            Rectangle(pos=(bx, by + bh * 0.5), size=(bw, max(1.0, bh * 0.08)))
            Color(0.1, 0.1, 0.1, fade)
            Rectangle(pos=(sx - size * 0.1, by + bh * 0.36), size=(size * 0.2, size * 0.26))

    def arrow_shape(sx: float, sy: float, heading: float | None, colour, size: float) -> list:
        """A hero's arrow like the game's map arrow, pointing along heading (game x right, z down the map); a dot
        while the heading is unknown. Returns the canvas instructions (the live marker group and the map key)."""
        if heading is None:
            return [Color(*MARKER_RIM), Ellipse(pos=(sx - size * 0.62, sy - size * 0.62), size=(size * 1.24, size * 1.24)),
                    Color(*colour), Ellipse(pos=(sx - size * 0.5, sy - size * 0.5), size=(size, size))]
        dx, dy = math.cos(heading), -math.sin(heading)  # (screen y is up, game z is down the map)
        pts = [(sx + size * (u * dx - v * dy), sy + size * (u * dy + v * dx)) for u, v in ARROW]
        return [Color(*colour), Mesh(vertices=[c for px, py in [(sx, sy)] + pts + pts[:1] for c in (px, py, 0, 0)],
                                     indices=list(range(len(pts) + 2)), mode="triangle_fan"),
                Color(*MARKER_RIM), Line(points=[c for p in pts for c in p], close=True, width=1.1, joint="miter")]

    class MapKey(StackLayout):
        """The map's key, under the map (user, 2026-12-05: "the key for the map should be visual too ... below the
        map"): each entry a small drawing of what is on the map and a word or two."""

        def __init__(self, **kw) -> None:
            super().__init__(orientation="lr-tb", size_hint_y=None, spacing=(dp(10), dp(2)), padding=(dp(4), dp(2)), **kw)
            self.bind(minimum_height=self.setter("height"))
            self.scale = 1.0
            for draw, words in (
                    (lambda x, y, s: draw_pin(True, x, y, s, COLOURS[UNKNOWN]), "Korok seed"),
                    (lambda x, y, s: draw_pin(False, x, y, s, COLOURS[UNKNOWN]), "Chest"),
                    (lambda x, y, s: swatch(x, y, s * 0.8, COLOURS[LOGIC]), "In logic"),
                    (lambda x, y, s: swatch(x, y, s * 0.8, COLOURS[OUT]), "Out of logic"),
                    (lambda x, y, s: swatch(x, y, s * 0.8, COLOURS[DONE]), "Found"),
                    (party_icons, "Heroes")):
                self.add_widget(KeyEntry(draw, words))

        def rescale(self, scale: float) -> None:
            """The key grows and shrinks with the map (user, 2026-12-05: "icons need to scale with the map/overall
            window size"); its text never below a readable size."""
            scale = max(KEY_SCALE[0], min(KEY_SCALE[1], scale))
            if abs(scale - self.scale) < 0.02:
                return
            self.scale = scale
            self.spacing = (dp(10) * scale, dp(2) * scale)
            for entry in self.children:
                entry.rescale(scale)

    def swatch(x: float, y: float, s: float, colour) -> None:
        Color(0, 0, 0, 0.75)
        RoundedRectangle(pos=(x - s * 0.5 - 1, y - s * 0.5 - 1), size=(s + 2, s + 2), radius=[dp(3)])
        Color(*colour)
        RoundedRectangle(pos=(x - s * 0.5, y - s * 0.5), size=(s, s), radius=[dp(3)])

    def party_icons(x: float, y: float, s: float) -> None:
        """The four party slot colours. (Drawn inside a `with canvas:` block, which takes the
        instructions arrow_shape makes.)"""
        for i, colour in enumerate(SLOT_ARROW):
            arrow_shape(x - s * 1.38 + i * s * 0.92, y, -math.pi / 2, colour, s * 0.55)

    class KeyEntry(BoxLayout):
        def __init__(self, draw, words: str) -> None:
            super().__init__(orientation="horizontal", size_hint=(None, None), spacing=dp(4))
            self.wide = draw is party_icons
            self.icon = Widget(size_hint_x=None)
            self.draw = draw
            self.scale = 1.0
            self.label = text(words, 12, colour=(0.82, 0.85, 0.9, 1))
            self.label.shorten = False
            self.label.size_hint_x = None
            self.add_widget(self.icon)
            self.add_widget(self.label)
            self.icon.bind(pos=self.redraw, size=self.redraw)
            self.rescale(1.0)

        def rescale(self, scale: float) -> None:
            self.scale = scale
            self.height = dp(22) * scale
            self.icon.width = dp(58 if self.wide else 20) * scale
            self.label.font_size = sp(12) * scale
            self.label.text_size = (None, None)  # (measure it on one line, not at its old width)
            self.label.texture_update()
            self.label.width = self.label.texture_size[0] + dp(2)
            self.width = self.icon.width + self.label.width + dp(4)
            self.redraw()

        def redraw(self, *_a) -> None:
            icon = self.icon
            icon.canvas.clear()
            with icon.canvas:
                self.draw(icon.center_x, icon.center_y, dp(15) * self.scale)

    class StageMap(Widget):
        """A place's Korok seeds (leaves) and chests (boxes) on the stage's ground plane, x right, z down, over our
        tracing of the stage's in-game map (data_maps) when there is one."""

        def __init__(self, **kw) -> None:
            super().__init__(**kw)
            self.place: Place | None = None
            self.meshes: tuple[Any, list] = (None, [])  # (key, [(layer, vertices, indices)]): tesselated once per size
            self.points: list[tuple[float, float, Any]] = []  # (screen x, y, check)
            self.frame: tuple[float, float, float, float, float] | None = None  # (ox, oy, x0, z0, scale) of the map
            self.marker = InstructionGroup()
            self.canvas.after.add(self.marker)
            self.bind(pos=self.redraw, size=self.redraw)

        def scale(self) -> float:
            """Pins, their labels and the hero arrows grow and shrink with the map (user, 2026-12-05: "icons need to
            scale with the map/overall window size"): 1 at a 320 dp map."""
            return max(MAP_SCALE[0], min(MAP_SCALE[1], min(self.width, self.height) / dp(320)))

        def show(self, place: Place | None) -> None:
            self.place = place
            self.redraw()
            fit_map()

        def nearest(self, x: float, y: float):
            if not self.points:
                return None
            near = min(self.points, key=lambda p: (p[0] - x) ** 2 + (p[1] - y) ** 2)
            return near[2] if (near[0] - x) ** 2 + (near[1] - y) ** 2 <= (dp(14) * self.scale()) ** 2 else None

        def redraw(self, *_a) -> None:
            self.canvas.clear()
            self.points = []
            self.frame = None
            place = self.place
            bounds = stage_bounds(place.name) if place else None
            with self.canvas:
                Color(0.08, 0.09, 0.11, 1)
                RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(6)])
                if place and place.name == LAB_PLACE:
                    self.draw_lab(place)
                    return
                if not bounds:
                    self.draw_marker()
                    return
                x0, z0, x1, z1 = bounds
                scale = min(self.width / (x1 - x0), self.height / (z1 - z0))
                w, h = (x1 - x0) * scale, (z1 - z0) * scale
                ox = self.x + (self.width - w) / 2
                oy = self.top - (self.height - h) / 2

                def at(x: float, z: float) -> tuple[float, float]:
                    return ox + (x - x0) * scale, oy - (z - z0) * scale

                self.frame = (ox, oy, x0, z0, scale)

                outline = stage_outline(place.name)
                Color(0.14, 0.16, 0.2, 1)  # the stage area
                RoundedRectangle(pos=(ox, oy - h), size=(w, h), radius=[dp(4)])
                if outline:
                    key = (place.name, tuple(self.pos), tuple(self.size))
                    if self.meshes[0] != key:
                        parts = []
                        for layer, polys in [(-1, outline[0])] + list(enumerate(outline[1])):
                            for poly in polys:
                                tess = Tesselator()
                                for ring in poly:
                                    flat = []
                                    for i in range(0, len(ring), 2):
                                        flat += at(ring[i], ring[i + 1])
                                    tess.add_contour(flat)
                                if tess.tesselate(WINDING_ODD, TYPE_POLYGONS):
                                    parts += [(layer, v, ix) for v, ix in tess.meshes]
                        self.meshes = (key, parts)
                    level = view["level"] if outline[1] and view["level"] is not None else None
                    draws = [(-1, FLOOR)] if level is None else [(-1, LEVEL_OFF), (level, LEVEL_ON)]
                    for layer, colour in draws:
                        Color(*colour)
                        for lay, vertices, indices in self.meshes[1]:
                            if lay == layer:
                                Mesh(vertices=vertices, indices=indices, mode="triangle_fan")
                    edges = [(outline[0], FLOOR_EDGE)] if level is None else \
                        [(outline[0], LEVEL_OFF_EDGE), (outline[1][level], LEVEL_EDGE)]
                    for polys, colour in edges:
                        Color(*colour)
                        for poly in polys:
                            for ring in poly:
                                pts = []
                                for i in range(0, len(ring), 2):
                                    pts += at(ring[i], ring[i + 1])
                                Line(points=pts, close=True, width=1)
                else:  # no drawing for this stage: a faint grid and its mission objects
                    Color(0.2, 0.22, 0.27, 1)
                    for i in range(1, 6):
                        Line(points=[ox + w * i / 6, oy, ox + w * i / 6, oy - h], width=1)
                        Line(points=[ox, oy - h * i / 6, ox + w, oy - h * i / 6], width=1)
                    Color(0.38, 0.41, 0.48, 1)
                    for x, z in BACKDROP.get(place.name, ()):
                        sx, sy = at(x, z)
                        Ellipse(pos=(sx - dp(1.5), sy - dp(1.5)), size=(dp(3), dp(3)))
                size = dp(15) * self.scale()
                level = view["level"] if outline and outline[1] else None

                def elsewhere(c) -> bool:  # on another level than the one picked: drawn faint, under the rest
                    return level is not None and spot_level(c.name) not in (None, level)

                pins = sorted((c for c in place.checks if c.spot and check_shown(c)), key=lambda c: (not elsewhere(c), c.status != DONE))
                # boxes a label must not cover: every pin, then each label drawn so far
                taken = [(at(c.spot[1], c.spot[2])[0] - size / 2, at(c.spot[1], c.spot[2])[1] - size / 2, size, size)
                         for c in pins]
                for check in pins:
                    sx, sy = at(check.spot[1], check.spot[2])
                    self.points.append((sx, sy, check))
                    korok = check.spot[3] == "korok"
                    fade = OTHER_LEVEL_ALPHA if elsewhere(check) else 1.0
                    colour = COLOURS[check.status][:3] + (fade,)
                    draw_pin(korok, sx, sy, size, colour, fade)
                    if view["spot"] == check.name:
                        Color(1, 1, 1, 1)
                        Line(circle=(sx, sy, size * 0.95), width=1.8)
                    tag = CoreLabel(text=("K" if korok else "C") + check.name.rsplit("#", 1)[-1], font_size=sp(11) * max(0.85, self.scale()),
                                    bold=True)
                    tag.refresh()
                    tw, th = tag.texture.size
                    spots = ((sx + size * 0.65, sy - th / 2), (sx - size * 0.65 - tw, sy - th / 2),
                             (sx - tw / 2, sy + size * 0.6), (sx - tw / 2, sy - size * 0.6 - th))
                    lx, ly = next((p for p in spots if not any(
                        p[0] < bx + bw and bx < p[0] + tw and p[1] < by + bh and by < p[1] + th
                        for bx, by, bw, bh in taken)), spots[0])
                    taken.append((lx, ly, tw, th))
                    Color(0.92, 0.93, 0.96, fade)
                    Rectangle(texture=tag.texture, pos=(lx, ly), size=(tw, th))

            self.draw_marker()

        def draw_lab(self, place: Place) -> None:
            """The Royal Ancient Lab as the game lays it out: research nodes on a grid, joined like the in-game tree,
            each coloured by its check (grey: no check in this seed)."""
            cols, rows = (-1, 11), (0, 9)
            step = min(self.width / (cols[1] - cols[0] + 1.4), self.height / (rows[1] - rows[0] + 1.4))
            ox = self.center_x - (cols[0] + cols[1]) / 2 * step
            oy = self.center_y + (rows[0] + rows[1]) / 2 * step

            def at(c: int, r: int) -> tuple[float, float]:
                return ox + c * step, oy - r * step

            by_node = {c.name[5:]: c for c in place.checks if c.name.startswith("Lab: ")}
            Color(0.36, 0.33, 0.25, 1)
            for a, b in LAB_LINKS:
                Line(points=[*at(*a), *at(*b)], width=1.2)
            for name, (c, r) in LAB_GRID.items():
                sx, sy = at(c, r)
                check = by_node.get(name)
                shown = check is not None and check_shown(check)
                big = step * (0.27 if name == "Roll Out the Research" else 0.2)
                Color(0.06, 0.07, 0.09, 1)
                Ellipse(pos=(sx - big * 1.25, sy - big * 1.25), size=(big * 2.5, big * 2.5))
                Color(*(COLOURS[check.status] if shown else (0.3, 0.32, 0.36, 1)))
                Line(circle=(sx, sy, big * 1.1), width=dp(1.6))
                Ellipse(pos=(sx - big * 0.6, sy - big * 0.6), size=(big * 1.2, big * 1.2))
                if check is not None:
                    if shown:
                        self.points.append((sx, sy, check))
                    if view["spot"] == check.name:
                        Color(1, 1, 1, 1)
                        Line(circle=(sx, sy, big * 1.55), width=1.8)

        def draw_marker(self, *_a) -> None:
            """The heroes of your party, where the game has them (ctx.aoc_player / ctx.aoc_party, from the client's
            live hook), when this map is of the stage you are playing, each in its party slot's colour like the game's minimap
            (the one you control drawn bigger and on top)."""
            m = self.marker
            m.clear()
            player = getattr(ctx, "aoc_player", None)
            if not player or not self.frame or not self.place:
                return
            where, x, z, heading = player
            stage = place_stage(self.place.name)
            if stage is None or place_stage(where) != stage:
                return
            for ax, az, ah, slot in getattr(ctx, "aoc_party", None) or []:
                self.arrow(ax, az, ah, slot_colour(slot), dp(10) * self.scale())
            self.arrow(x, z, heading, slot_colour(getattr(ctx, "aoc_hero", None)), dp(13) * self.scale())

        def arrow(self, x: float, z: float, heading: float | None, colour, size: float) -> None:
            m = self.marker
            ox, oy, x0, z0, scale = self.frame
            sx, sy = ox + (x - x0) * scale, oy - (z - z0) * scale
            if not self.collide_point(sx, sy):
                return  # (off this drawing: the other stage of a two-part mission)
            for instruction in arrow_shape(sx, sy, heading, colour, size):
                m.add(instruction)

        def on_touch_down(self, touch) -> bool:
            if self.collide_point(*touch.pos):
                check = self.nearest(*touch.pos)
                if check is not None:
                    pick(check)
                    return True
            return super().on_touch_down(touch)

    # --- header: counts, the seed's bar and the goal; then the views and filters
    tab = BoxLayout(orientation="vertical", padding=dp(8), spacing=dp(6))
    head = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(30), spacing=dp(12))
    status = text("", 15, h=30, size_hint_x=0.42)
    total_bar = Bar(size_hint_y=None, height=dp(12))
    bar_box = BoxLayout(size_hint_x=0.25, padding=(0, dp(9)))
    bar_box.add_widget(total_bar)
    goal = text("", 14, colour=(0.55, 0.8, 1, 1), h=30, size_hint_x=0.33, halign="right")
    for w in (status, bar_box, goal):
        head.add_widget(w)
    tab.add_widget(head)

    # (a StackLayout: in a narrow window the buttons wrap onto a second line instead of being cut off)
    controls = StackLayout(orientation="lr-tb", size_hint_y=None, spacing=dp(6))
    controls.bind(minimum_height=controls.setter("height"))
    view_buttons: dict[str, ViewButton] = {}
    for name in VIEWS:
        b = ViewButton(name)
        b.bind(on_release=lambda _b, n=name: show_view(n))
        view_buttons[name] = b
        controls.add_widget(b)
    controls.add_widget(Widget(size_hint=(None, None), size=(dp(10), dp(34))))

    def toggle(label: str, down: bool) -> ToggleButton:
        t = ToggleButton(MDButtonText(text=label), size_hint=(None, None), height=dp(34), width=dp(150))
        t.state = "down" if down else "normal"
        t.bind(state=lambda *_a: refresh(force=True))
        controls.add_widget(t)
        return t

    hide_found = toggle("Hide found", False)
    hide_out = toggle("Hide out of logic", False)
    follow = toggle("Follow game", True)
    # User, 2026-12-05: the Map & checks list hides missions without Korok seeds or chests, with the option to list them.
    every = toggle("All missions", not HIDE_MISSIONS_WITHOUT_SPOTS)
    tab.add_widget(controls)
    help_line = MDLabel(text="", size_hint_y=None, height=dp(22), theme_text_color="Secondary",
                        font_style="Body", role="small")
    # (wraps in a narrow window: its height follows the text so it never runs into the map below)
    help_line.bind(width=lambda w, v: setattr(w, "text_size", (v, None)),
                   texture_size=lambda w, v: setattr(w, "height", max(dp(22), v[1] + dp(4))))
    tab.add_widget(help_line)
    content = BoxLayout()
    tab.add_widget(content)

    def columns(width: float, item: float) -> int:
        return max(1, int(width // dp(item)))

    def header(label: str, extra: str = "") -> Label:
        return text(f"[b]{label.upper()}[/b]  [size={int(sp(12))}][color=9aa3ad]{extra}[/color][/size]", 13,
                    colour=(0.55, 0.8, 1, 1), h=28, valign="bottom")

    def scroller() -> tuple[ScrollView, BoxLayout]:
        sv = ScrollView(bar_width=dp(8), scroll_type=["bars", "content"])
        box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6), padding=(0, 0, dp(12), dp(8)))
        box.bind(minimum_height=box.setter("height"))
        sv.add_widget(box)
        return sv, box

    def fit(g: GridLayout, width: float, item_w: float) -> None:
        """Same columns in every group, however few cards it has (Kivy's grid shrinks to its children)."""
        width -= dp(12)  # (the scroll box's right padding)
        g.cols = columns(width, item_w)
        g.col_default_width = (width - g.spacing[0] * (g.cols - 1)) / g.cols

    def tile_grid(sv: ScrollView, item_w: float, grids: list) -> GridLayout:
        g = GridLayout(size_hint_y=None, spacing=dp(8), col_force_default=True)
        fit(g, sv.width, item_w)
        g.bind(minimum_height=g.setter("height"))
        grids.append(g)
        return g

    # --- Overview: a card per place, grouped
    over_scroll, over = scroller()
    cards: dict[str, Card] = {}
    over_grids: list[GridLayout] = []
    over_scroll.bind(width=lambda *_a: [fit(g, over_scroll.width, CARD_W) for g in over_grids])

    def fill_overview() -> None:
        over.clear_widgets()
        cards.clear()
        over_grids.clear()
        current_group, g = None, None
        for place in view["places"]:
            if not shown(place):
                continue
            if place.group != current_group:
                current_group = place.group
                group_places = [p for p in view["places"] if p.group == current_group]
                found = sum(p.count(DONE) for p in group_places)
                total = sum(len(p.checks) for p in group_places)
                logic = sum(p.count(LOGIC) for p in group_places)
                over.add_widget(header(current_group, f"{found}/{total} found, {logic} in logic"))
                g = tile_grid(over_scroll, CARD_W, over_grids)
                over.add_widget(g)
            card = Card(place, locked_by_item(place.name, view["seed"], view["have"]))
            card.bind(on_release=lambda c: open_place(c.place.name))
            card.selected(place.name == view["selected"])
            cards[place.name] = card
            g.add_widget(card)
        if not view["places"]:
            over.add_widget(text(status.text or "Connect to your slot to see the tracker.", 14, h=30))

    # --- Items: tiles by section
    items_scroll, items_box = scroller()
    item_grids: list[GridLayout] = []
    items_scroll.bind(width=lambda *_a: [fit(g, items_scroll.width, TILE_W) for g in item_grids])

    def fill_items() -> None:
        items_box.clear_widgets()
        item_grids.clear()
        xp = int(getattr(getattr(ctx, "session", None), "xp_boost_percent", 50) or 50)
        tiles = item_tiles(view["seed"], view["have"], xp)
        for section in ITEM_SECTIONS:
            mine = [t for t in tiles if t.section == section]
            if not mine:
                continue
            got = sum(t.have > 0 for t in mine)
            items_box.add_widget(header(section, f"{got}/{len(mine)} received"))
            g = tile_grid(items_scroll, TILE_W, item_grids)
            for t in mine:
                g.add_widget(ItemTile(t))
            items_box.add_widget(g)
        if not tiles:
            items_box.add_widget(text("Connect to your slot to see your items.", 14, h=30))

    # --- Map & checks: places on the left, the chosen place on the right
    detail = BoxLayout(orientation="horizontal", spacing=dp(8))
    left_scroll = ScrollView(size_hint_x=0.34, bar_width=dp(8), scroll_type=["bars", "content"])
    left = GridLayout(cols=1, size_hint_y=None, spacing=dp(1))
    left.bind(minimum_height=left.setter("height"))
    left_scroll.add_widget(left)
    detail.add_widget(left_scroll)
    right = BoxLayout(orientation="vertical", spacing=dp(4))
    title = text("", 18, h=30)
    place_bar = Bar(size_hint_y=None, height=dp(8))
    levels_bar = BoxLayout(orientation="horizontal", size_hint_y=None, height=0, spacing=dp(6), opacity=0)
    body = BoxLayout(orientation="horizontal", spacing=dp(8))  # the stage drawing beside its checks
    stage = StageMap(size_hint_x=0.6)
    side = BoxLayout(orientation="vertical", spacing=dp(4))
    info = text("", 13, h=40)  # (two lines: the column is narrow)
    check_scroll = ScrollView(bar_width=dp(8), scroll_type=["bars", "content"])
    checks = GridLayout(cols=1, size_hint_y=None, spacing=dp(1))
    checks.bind(minimum_height=checks.setter("height"))
    check_scroll.add_widget(checks)
    side.add_widget(info)
    side.add_widget(check_scroll)
    map_col = BoxLayout(orientation="vertical", size_hint_x=None, width=dp(320), spacing=dp(4))
    stage.size_hint = (1, None)
    map_col.add_widget(stage)
    map_key = MapKey()
    map_col.add_widget(map_key)
    map_col.add_widget(Widget())  # (below the key: what a tall window leaves over)
    # (by the map's width only: its height gives way to the key, which would feed back)
    stage.bind(width=lambda _w, v: map_key.rescale(v / dp(320)))
    body.add_widget(map_col)
    body.add_widget(side)

    def fit_map(*_a) -> None:
        """The map column is as wide as the map's own shape needs at the height there is, and the check list takes
        the rest (user, 2026-12-05: a fixed share left "an awkward gap of unutilized space ... in the middle between
        the map and text", worse the wider the window). At most 65% of the width."""
        if not view.get("has_map", True):
            map_col.width = 0
            return
        place = stage.place
        bounds = stage_bounds(place.name) if place and place.name != LAB_PLACE else None
        aspect = (bounds[2] - bounds[0]) / max(1.0, bounds[3] - bounds[1]) if bounds else 1.2
        height = body.height - map_key.height - 2 * map_col.spacing
        map_col.width = min(body.width * 0.65, max(dp(240), body.width * 0.2, height * aspect))
        stage.height = max(dp(80), min(height, map_col.width / aspect))  # (the key sits right under the drawing)

    body.bind(size=fit_map)
    map_key.bind(height=fit_map)
    # Hero levels / Weapon levels: a tab per hero above the list (user, 2026-12-05)
    hero_box = GridLayout(size_hint_y=None, height=0, spacing=dp(6), col_force_default=True, opacity=0)
    for w in (title, place_bar, levels_bar, hero_box, body):
        right.add_widget(w)
    detail.add_widget(right)
    rows: dict[str, Row] = {}

    def check_shown(check) -> bool:
        """Hide found / Hide out of logic apply to each check too: its row and its pin on the map."""
        if hide_found.state == "down" and check.status == DONE:
            return False
        return not (hide_out.state == "down" and check.status == OUT)

    def shown(place: Place) -> bool:
        if hide_found.state == "down" and place.status == DONE:
            return False
        if hide_out.state == "down" and place.status == OUT:
            return False
        return True

    def fill_left() -> None:
        left.clear_widgets()
        rows.clear()
        group = None
        for place in view["places"]:
            if not shown(place) or not (on_map_list(place) or place.name == view["selected"]):
                continue
            if place.group != group:
                group = place.group
                left.add_widget(header(group))
            row = Row(text=f"{place.name}   [size={int(sp(12))}][color=9aa3ad]{place.summary()}[/color][/size]",
                      mark=COLOURS[place.status])
            row.bind(on_release=lambda _r, n=place.name: select(n))
            rows[place.name] = row
            left.add_widget(row)
        mark_selected()

    def mark_selected() -> None:
        for name, row in rows.items():
            row.set_bg((0.22, 0.3, 0.42, 1) if name == view["selected"] else (0, 0, 0, 0))
        for name, card in cards.items():
            card.selected(name == view["selected"])

    def current() -> Place | None:
        return next((p for p in view["places"] if p.name == view["selected"]), None)

    def fill_right() -> None:
        place = current()
        checks.clear_widgets()
        if place is None:
            title.text = "Pick a mission on the left."
            place_bar.set(0, 0, 0)
            stage.show(None)
            info.text = ""
            return
        title.text = f"[b]{place.name}[/b]   [size={int(sp(13))}][color=9aa3ad]{place.summary()}[/color][/size]"
        place_bar.set(place.count(DONE), place.count(LOGIC), len(place.checks))
        has_map = stage_bounds(place.name) is not None or place.name == LAB_PLACE  # (a traced stage, Korok seeds /
        # chests to place, or the lab's research tree)
        # (places without spots: no map column, the list takes the whole width; otherwise fit_map sizes it)
        map_col.opacity, map_col.disabled = (1, False) if has_map else (0, True)
        view["has_map"] = has_map
        fill_levels(place if has_map and place.name != LAB_PLACE else None)
        stage.show(place if has_map else None)
        if not has_map:
            info.text = ""
        fill_heroes(place if place.name in LEVEL_PLACES else None)
        if place.name in TIER_PLACES:
            fill_tiers(place)
            return
        if place.group == CHAIN_GROUP:
            fill_chain(place)
            return
        listed = [c for c in place.checks if check_shown(c)]
        if place.name in LEVEL_PLACES:
            listed = [c for c in listed if (level_of(c.name) or ("",))[0] == view["hero"]]
        for check in listed[:MAX_ROWS]:
            row = Row(text=f"[color={HEX[check.status]}]{spot_text(check)}[/color]", height=dp(22),
                      font_size=sp(13), mark=COLOURS[check.status])
            row.bind(on_release=lambda _r, c=check: pick(c))
            checks.add_widget(row)
        if len(listed) > MAX_ROWS:
            checks.add_widget(text(f"... and {len(listed) - MAX_ROWS} more", 13, h=22))

    def live_levels(place: Place) -> dict:
        kind = "hero_level" if place.name == "Hero levels" else "weapon_level"
        return (getattr(ctx, "aoc_levels", None) or {}).get(kind, {}) or {}

    def fill_heroes(place: Place | None) -> None:
        """The hero tabs of a level place: each hero with its bar; the list below shows the picked hero's checks."""
        hero_box.clear_widgets()
        heroes = by_hero(place) if place else []
        if not heroes:
            hero_box.height, hero_box.opacity = 0, 0
            return
        names = [h.name for h in heroes]
        if view["hero"] not in names:  # (first: a hero with something in logic, else the first with checks left)
            view["hero"] = next((h.name for h in heroes if h.count(LOGIC)),
                                next((h.name for h in heroes if h.status != DONE), names[0]))
        hero_box.opacity = 1
        now = live_levels(place)
        for h in heroes:
            tab = HeroTab(h, now.get(h.name))
            tab.selected(h.name == view["hero"])
            tab.bind(on_release=lambda t: pick_hero(t.hero))
            hero_box.add_widget(tab)
        fit_heroes()
        lv = now.get(view["hero"])
        info.text = f"[b]{view['hero']}[/b]" + (f": level {lv} now" if lv else "") +             "   [color=9aa3ad](its level checks below)[/color]"

    def fit_heroes(*_a) -> None:
        """As many hero tabs per row as fit the panel (again whenever its width changes)."""
        n = len(hero_box.children)
        if not n:
            return
        width = max(dp(200), hero_box.width)
        hero_box.cols = max(1, int(width // dp(165)))
        hero_box.col_default_width = (width - hero_box.spacing[0] * (hero_box.cols - 1)) / hero_box.cols
        rows_n = -(-n // hero_box.cols)
        hero_box.height = rows_n * dp(50) + (rows_n - 1) * dp(6)

    hero_box.bind(width=fit_heroes)

    def pick_hero(name: str) -> None:
        view["hero"] = name
        fill_right()

    def fill_tiers(place: Place) -> None:
        """Materials gathered / Enemies defeated: a row per material with what each of its checks needs, in that
        check's colour, and the total so far when the game is read."""
        counts = (getattr(ctx, "aoc_slot_data", None) or {}).get("gather_counts", {})
        tally = getattr(ctx, "aoc_tally", None)
        verb = "defeat" if place.name == "Enemies defeated" else "collect"
        info.text = (f"How many to {verb} in all for each check (totals since the seed started; spending doesn't "
                     f"lower them): [color={HEX[DONE]}]found[/color], [color={HEX[LOGIC]}]in logic[/color], "
                     f"[color={HEX[OUT]}]out of logic[/color].")
        shown_n = 0
        for label, tiers in by_material(place):
            tiers = [c for c in tiers if check_shown(c)]
            if not tiers:
                continue
            parts = [f"[color={HEX[c.status]}]{counts.get(c.name, '?')}[/color]" for c in tiers]
            have = ""
            if tally is not None:
                index = material_index(tiers[0].name)
                if index is not None:
                    have = f"   [color=9aa3ad]you have {tally.total(index)}[/color]"
            status = DONE if all(c.status == DONE for c in tiers) else                 LOGIC if any(c.status == LOGIC for c in tiers) else tiers[-1].status
            row = Row(text=f"{label}   [color=9aa3ad]needs[/color]  " + "  /  ".join(parts) + have, height=dp(22),
                      font_size=sp(13), mark=COLOURS[status])
            row.bind(on_release=lambda _r, ts=tiers: setattr(info, "text", "   ".join(
                f"[color={HEX[c.status]}]{c.name}: {counts.get(c.name, '?')}[/color]" for c in ts)))
            checks.add_widget(row)
            shown_n += 1
        if not shown_n:
            checks.add_widget(text("Nothing to show (check the Hide toggles).", 13, h=22))

    def fill_chain(place: Place) -> None:
        """A hero chain (Great Fairies, Maz Koshia): each step in game order with its checks; the hero comes last."""
        every = [c for p in view["places"] if p.group != CHAIN_GROUP for c in p.checks]
        steps = chain_steps(place.name, every)
        done_steps = sum(1 for _, _, cs in steps if cs and all(c.status == DONE for c in cs))
        info.text = (f"Steps in the game's order: {done_steps} of {len(steps)} done. Each step's checks: "
                     f"[color={HEX[DONE]}]found[/color], [color={HEX[LOGIC]}]in logic[/color], "
                     f"[color={HEX[OUT]}]out of logic[/color].")
        for n, (kind, name, mine) in enumerate(steps, 1):
            checks.add_widget(text(f"[b]Step {n}[/b]  {name}  [color=9aa3ad]({kind})[/color]", 14, h=26))
            shown = [c for c in mine if check_shown(c)]
            if not mine:
                checks.add_widget(text("      [color=9aa3ad]no check in this seed[/color]", 12, h=20))
            for check in shown:
                row = Row(text=f"      [color={HEX[check.status]}]{check.name}[/color]", height=dp(22),
                          font_size=sp(13), mark=COLOURS[check.status])
                row.bind(on_release=lambda _r, c=check: setattr(info, "text", describe(c)))
                checks.add_widget(row)
        hero = CHAIN_HERO.get(place.name)
        if hero:
            have = view["have"][f"Character: {hero}"] if view.get("have") else 0
            checks.add_widget(text(f"[b]Then[/b]  {hero} joins in the game; in the seed the hero is the item "
                                   f"Character: {hero}" + ("  [color=6bad73](you have it)[/color]" if have else ""),
                                   13, h=26))

    def fill_levels(place: Place | None) -> None:
        """The level switch above a stage with more than one level: All levels, then each level with how many of
        the place's Korok seeds and chests are on it."""
        levels_bar.clear_widgets()
        n = stage_levels(place.name) if place else 1
        levels_bar.height, levels_bar.opacity = (dp(30), 1) if n > 1 else (0, 0)
        if n == 1:
            return
        on = Counter(spot_level(c.name) for c in place.checks if c.spot)
        for lv in [None] + list(range(n)):
            b = ViewButton("All levels" if lv is None else f"Level {lv + 1}" + (f"  ({on[lv]})" if on[lv] else ""))
            b.height, b.width, b.font_size = dp(28), dp(112), sp(13)
            b.active(view["level"] == lv)
            b.bind(on_release=lambda _b, v=lv: pick_level(v))
            levels_bar.add_widget(b)
        levels_bar.add_widget(Widget())

    def pick_level(lv) -> None:
        view["level"] = lv
        fill_levels(current())
        stage.redraw()

    def describe(check) -> str:
        return f"[color={HEX[check.status]}]{spot_text(check)}[/color] - {STATUS_TEXT[check.status]}"

    def pick(check) -> None:
        view["spot"] = check.name
        info.text = describe(check)
        lv = spot_level(check.name)
        if view["level"] is not None and lv is not None and lv != view["level"]:
            view["level"] = lv  # (a check on another level: show that level)
            fill_levels(current())
        stage.redraw()

    def on_mouse(_window, pos) -> None:  # (pointing at a pin says what it is)
        try:
            if view["view"] != "Map & checks" or stage.get_root_window() is None or not stage.points:
                return
            check = stage.nearest(*stage.to_widget(*pos))
            if check is not None:
                info.text = describe(check)
        except Exception:  # (never in the way of the client)
            pass

    Window.bind(mouse_pos=on_mouse)

    def select(name: str, scroll: bool = False) -> None:
        if view["selected"] != name:
            view["spot"] = None
            view["level"] = None
            info.text = ""
        view["selected"] = name
        mark_selected()
        fill_right()
        if scroll:
            if view["view"] == "Map & checks" and name in rows:
                left_scroll.scroll_to(rows[name], padding=dp(40), animate=False)
            elif view["view"] == "Overview" and name in cards:
                over_scroll.scroll_to(cards[name], padding=dp(40), animate=False)

    def open_place(name: str) -> None:
        show_view("Map & checks")
        select(name)
        if name not in rows:  # (a mission the list hides, opened from its card: list it while it is open)
            fill_left()
        Clock.schedule_once(lambda _dt: select(name, scroll=True), 0)

    def show_view(name: str) -> None:
        view["view"] = name
        for n, b in view_buttons.items():
            b.active(n == name)
        content.clear_widgets()
        content.add_widget({"Overview": over_scroll, "Items": items_scroll, "Map & checks": detail}[name])
        help_line.text = HELP[name]

    def refresh(_dt=None, force: bool = False) -> None:
        try:
            if tab.get_root_window() is None and not force and view["sig"] is not None:
                return  # (another tab is showing: catch up when this one is back)
            cursor = cursor_place(getattr(ctx, "aoc_map_cursor", None))
            sig = (len(ctx.items_received), len(ctx.checked_locations), len(ctx.missing_locations),
                   id(getattr(ctx, "aoc_slot_data", None)), hide_found.state, hide_out.state)
            if force or sig != view["sig"]:
                view["sig"] = sig
                places, line = tracker_places(ctx)
                view["places"] = places
                view["have"] = getattr(ctx, "aoc_tracker_have", None) or Counter()
                logic = getattr(ctx, "aoc_tracker", None)
                view["seed"] = logic.seed_items if logic is not None else None
                status.text = line
                counted = [p for p in places if p.group != CHAIN_GROUP]  # (chains repeat other places' checks)
                total_bar.set(sum(p.count(DONE) for p in counted), sum(p.count(LOGIC) for p in counted),
                              sum(len(p.checks) for p in counted))
                session = getattr(ctx, "session", None)
                goal.text = session.goal_banner_text() if session else ""
                shown_places = [p for p in places if on_map_list(p)]
                if view["selected"] is None and shown_places:
                    view["selected"] = playing() or next((p.name for p in shown_places if p.status == LOGIC),
                                                         shown_places[0].name)
                fill_overview()
                fill_items()
                fill_left()
                fill_right()
            if follow.state == "down" and in_seed(cursor, listed=True) and cursor != view["cursor"]:
                select(cursor, scroll=True)
            view["cursor"] = cursor
        except Exception as e:  # (never in the way of the client)
            logger.debug("Tracker tab: %s", e, exc_info=True)

    def on_map_list(place: Place) -> bool:
        """Listed in Map & checks: missions with Korok seeds or chests, or all of them with All missions on."""
        return every.state == "down" or listed_in_tab(place)

    def in_seed(name: str | None, listed: bool = False) -> bool:
        """Only missions of this seed are listed (the server's locations: Story Only, Challenges Only, no DLC ...);
        the game's cursor or the mission being played may be another one. listed: also on the Map & checks list."""
        return bool(name) and any(p.name == name and (not listed or on_map_list(p)) for p in view["places"])

    def playing() -> str | None:
        """The mission you are in right now (ctx.aoc_player, from the live hook), if it is one of this seed's."""
        player = getattr(ctx, "aoc_player", None)
        return player[0] if player and in_seed(player[0], listed=True) else None

    def quick(_dt) -> None:
        """4 times a second: the player marker, and (user, 2026-12-04) opening the tab during a mission shows that
        mission first; so does starting a mission while the tab is open with Follow game on."""
        try:
            shown = tab.get_root_window() is not None
            if shown and not view["shown"]:
                refresh()  # (the lists may be stale: they don't update while another tab shows)
            now = playing()
            if shown and now and (not view["shown"] or (follow.state == "down" and now != view["playing"])):
                if view["view"] != "Map & checks" or view["selected"] != now:
                    open_place(now)
            view["shown"], view["playing"] = shown, now
            if shown:
                stage.draw_marker()
        except Exception as e:  # (never in the way of the client)
            logger.debug("Tracker tab: %s", e, exc_info=True)

    show_view("Overview")
    refresh(force=True)
    Clock.schedule_interval(refresh, 1.0)
    Clock.schedule_interval(quick, 0.25)
    tab.aoc_refresh, tab.aoc_view, tab.aoc_select, tab.aoc_stage, tab.aoc_show = refresh, view, select, stage, show_view
    tab.aoc_level, tab.aoc_quick, tab.aoc_rows, tab.aoc_every = pick_level, quick, rows, every
    tab.aoc_toggles = {"found": hide_found, "out": hide_out}
    return tab
