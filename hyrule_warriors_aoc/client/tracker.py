"""The client's Tracker tab, minus the window (user, 2026-12-04: "an important to do list item that is a component and
separate section of the client"; Discord: players can't find Korok seeds and chests).

- Logic: the same rules as the generator and Universal Tracker. TrackerLogic rebuilds this slot's world from its
  slot_data the way Universal Tracker does (generation_is_fake + re_gen_passthrough, stopped at generate_basic), then
  asks which checks the items received so far reach. test_tracker proves the rebuild matches the real seed.
- Places: every check belongs to a place (a story mission, a challenge, or a group such as Quests), and places sit in
  groups (the story chapters, the Expansion Pass, Challenges, ...). The tab lists places and draws a mission's Korok
  seeds and chests where they are (data_positions, from the game's own data).
Everything here works without Kivy (unit tests); tracker_tab.py is the window part."""

from __future__ import annotations

import logging
import re
from collections import Counter
from typing import Any, NamedTuple

from ..data import GAME_NAME, MISSIONS
from ..data_challenges import CHALLENGES, DLC_STORY_MISSIONS
from ..data_maps import OUTLINES, PLACE_STAGE, SPOT_LEVEL
from ..data_positions import BACKDROP, SPOTS
from ..data_save import MISSION_RECORD_IDS

logger = logging.getLogger("Client")

DONE, LOGIC, OUT, UNKNOWN = "done", "logic", "out", "unknown"  # a check's state (UNKNOWN: no logic to ask)
STATUS_TEXT = {DONE: "found", LOGIC: "in logic", OUT: "out of logic", UNKNOWN: "not found"}

_SUFFIX = re.compile(r" \((?:Bonus \d+|Normal|Hard|Very Hard)\)$")
_NUMBER = re.compile(r" #\d+$")
_STORY = {m.name: m.chapter for m in MISSIONS}
_CHALLENGE_ORDER = {c.name: i for i, c in enumerate(CHALLENGES)}
# Places that aren't a mission: (location name prefix, place); their group is the place itself.
_PREFIX_PLACES = (("Quest: ", "Quests"), ("Lab: ", "Royal Ancient Lab"), ("Obtain: ", "Weapons"),
                  ("Hero Level: ", "Hero levels"), ("Weapon Level: ", "Weapon levels"),
                  ("Gathered: ", "Materials gathered"), ("Defeated: ", "Enemies defeated"))
OTHER_GROUPS = tuple(p for _, p in _PREFIX_PLACES)
RECORD_PLACE = {r: name for name, ids in MISSION_RECORD_IDS.items() for r in ids}  # game record -> place


def place_of(location: str) -> str:
    """The mission, challenge or group a check belongs to."""
    for prefix, place in _PREFIX_PLACES:
        if location.startswith(prefix):
            return place
    if location in SPOTS:
        return SPOTS[location][0]
    for prefix in ("Clear: ", "Challenge: ", "Korok Seed: ", "Treasure Chest: "):
        if location.startswith(prefix):
            name = location[len(prefix):]
            while True:
                short = _NUMBER.sub("", _SUFFIX.sub("", name))
                if short == name:
                    return name
                name = short
    return "Other"


def group_of(place: str) -> str:
    if place in _STORY:
        return f"Chapter {_STORY[place]}"
    if place in DLC_STORY_MISSIONS:
        return "Expansion Pass story"
    if place in _CHALLENGE_ORDER:
        return "Challenges"
    return place if place in OTHER_GROUPS else "Other"


def group_order() -> list[str]:
    chapters = sorted({m.chapter for m in MISSIONS})
    return [f"Chapter {c}" for c in chapters] + ["Expansion Pass story", "Challenges", *OTHER_GROUPS, CHAIN_GROUP, "Other"]


def _place_key(place: str) -> tuple:
    story = [m.name for m in MISSIONS]
    if place in story:
        return 0, story.index(place)
    if place in DLC_STORY_MISSIONS:
        return 1, DLC_STORY_MISSIONS.index(place)
    return 2, _CHALLENGE_ORDER.get(place, 9999), place


class Check(NamedTuple):
    name: str
    status: str
    spot: tuple[str, int, int, str, str, tuple[str, ...]] | None  # data_positions.SPOTS entry, if it has a place


class Place(NamedTuple):
    name: str
    group: str
    checks: list[Check]

    def count(self, status: str) -> int:
        return sum(c.status == status for c in self.checks)

    @property
    def status(self) -> str:
        """done when everything is found; logic when something left is in logic; else out (or unknown)."""
        left = [c.status for c in self.checks if c.status != DONE]
        if not left:
            return DONE
        return LOGIC if LOGIC in left else (UNKNOWN if UNKNOWN in left else OUT)

    def summary(self) -> str:
        left = len(self.checks) - self.count(DONE)
        if not left:
            return f"all {len(self.checks)} found"
        logic = self.count(LOGIC)
        return f"{logic} in logic, {left} left" if self.count(UNKNOWN) == 0 else f"{left} left"


class TrackerLogic:
    """This slot's world, rebuilt from slot_data as Universal Tracker does, to ask what the items received reach."""

    def __init__(self, slot_data: dict[str, Any]) -> None:
        from argparse import Namespace

        from BaseClasses import CollectionState, MultiWorld
        from worlds.AutoWorld import AutoWorldRegister, call_all

        world_type = AutoWorldRegister.world_types[GAME_NAME]
        mw = MultiWorld(1)
        mw.game = {1: GAME_NAME}
        mw.player_name = {1: "Tracker"}
        mw.set_seed(0)
        args = Namespace()
        for key, option in world_type.options_dataclass.type_hints.items():
            setattr(args, key, {1: option.from_any(option.default)})
        mw.set_options(args)
        mw.state = CollectionState(mw)
        mw.generation_is_fake = True
        mw.re_gen_passthrough = {GAME_NAME: world_type.interpret_slot_data(slot_data)}
        quiet = logging.root.manager.disable
        logging.disable(logging.WARNING)  # (the world's generation notes are for the generator's log, not the client's)
        try:
            for step in ("generate_early", "create_regions", "create_items", "set_rules", "connect_entrances",
                         "generate_basic"):
                call_all(mw, step)
        finally:
            logging.disable(quiet)
        self.multiworld, self.world = mw, mw.worlds[1]
        self.start = Counter(i.name for i in mw.precollected_items[1])  # (the server sends these too: count once)
        self.seed_items = self.start + Counter(i.name for i in mw.itempool if i.player == 1)  # (the Items view)
        self.locations = [loc for loc in mw.get_locations(1) if loc.address is not None]
        self.events = [loc for loc in mw.get_locations(1) if loc.address is None]
        self._cache: tuple[tuple[str, ...], set[str]] | None = None

    def reachable(self, received: list[str]) -> set[str]:
        """The checks in logic with these items (the server's list: starting items included)."""
        key = tuple(sorted(received))
        if self._cache and self._cache[0] == key:
            return self._cache[1]
        from BaseClasses import CollectionState
        state = CollectionState(self.multiworld)  # (the world's own starting items are already in)
        for name, n in (Counter(received) - self.start).items():
            try:
                item = self.world.create_item(name)
            except Exception:  # (an item this world version doesn't know)
                continue
            for _ in range(n):
                state.collect(item, True)
        state.sweep_for_advancements(self.events)
        reach = {loc.name for loc in self.locations if loc.can_reach(state)}
        self._cache = (key, reach)
        return reach


def build_places(found: set[str], missing: set[str], reachable: set[str] | None) -> list[Place]:
    """The places of this seed in tab order; found/missing: location names (the server's lists)."""
    by_place: dict[str, list[Check]] = {}
    for name in sorted(found | missing, key=_check_key):
        if name in found:
            status = DONE
        elif reachable is None:
            status = UNKNOWN
        else:
            status = LOGIC if name in reachable else OUT
        by_place.setdefault(place_of(name), []).append(Check(name, status, SPOTS.get(name)))
    order = {g: i for i, g in enumerate(group_order())}
    places = [Place(p, group_of(p), checks) for p, checks in by_place.items()]
    places.sort(key=lambda p: (order.get(p.group, 99), _place_key(p.name)))
    every = [c for p in places for c in p.checks]
    for chain in CHAINS:  # (the same checks again, in chain order; not counted twice in totals)
        steps = chain_steps(chain, every)
        if any(checks for _, _, checks in steps):
            places.append(Place(chain, CHAIN_GROUP, [c for _, _, checks in steps for c in checks]))
    return places


# --- Chains that end in a hero (user, 2026-12-05: "there are just 4 challenge missions that the player has to beat for
# fairy fountains and then a quest item opens up ... for the monk quest chains, there are like 3 or 4 quests you have to
# complete, then a challenge opens up, you beat it and then get the monk; for the randomizer ... beating the challenge
# or doing the quest give you checks"). Steps in game order: (kind, name); kind "challenge" or "quest". The quests are
# data_rewards' Progressive Maz Koshia Trial group; the Trial of the Ancients needs them (CHALLENGE_QUEST_PREREQS).
CHAIN_GROUP = "Hero chains"
CHAINS: dict[str, tuple[tuple[str, str], ...]] = {
    "Great Fairy chain": (("challenge", "Fairy Fountain: Grassy Plains"), ("challenge", "Fairy Fountain: Deep Snows"),
                          ("challenge", "Fairy Fountain: Desert Sands"), ("challenge", "Fairy Fountain: Battlefield"),
                          ("quest", "Blessing of the Great Fairies")),
    "Maz Koshia chain": (("quest", "Offering Help on the Road"), ("quest", "The Trial of Monsters"),
                         ("quest", "The Trial of Stones"), ("quest", "The Trial of the Mighty Foe"),
                         ("challenge", "Trial of the Ancients")),
}
CHAIN_HERO = {"Great Fairy chain": "Great Fairies", "Maz Koshia chain": "Monk Maz Koshia"}


def chain_steps(chain: str, checks: list[Check]) -> list[tuple[str, str, list[Check]]]:
    """(kind, name, its checks) for each step of a chain: a challenge's clear checks (not its Korok seeds), a quest's
    check."""
    out = []
    for kind, name in CHAINS[chain]:
        if kind == "quest":
            mine = [c for c in checks if c.name == f"Quest: {name}"]
        else:
            mine = [c for c in checks if c.name.startswith(f"Challenge: {name}") and place_of(c.name) == name]
        out.append((kind, name, mine))
    return out


def _check_key(name: str) -> tuple:
    """Checks in a place: the clear first, then Korok seeds and chests by number, then the rest."""
    kind = next((i for i, p in enumerate(("Clear: ", "Challenge: ", "Korok Seed: ", "Treasure Chest: "))
                 if name.startswith(p)), 9)
    m = re.search(r"(\d+)\)?$", name)
    return kind, re.sub(r"\d+", "", name), int(m.group(1)) if m else 0


def cursor_place(selection: tuple[int, int] | None) -> str | None:
    """The place under the world map's cursor (LiveGame.map_selection: kind 2 story, 3 challenge, 4 quest)."""
    if not selection:
        return None
    record, kind = selection
    if kind in (2, 3):
        return RECORD_PLACE.get(record)
    return "Quests" if kind == 4 else None


def spot_text(check: Check) -> str:
    """One line for a check in the list: what it is and what it needs."""
    if not check.spot:
        return check.name
    _place, _x, _z, kind, what, needs = check.spot
    parts = [what] if what else []
    level = SPOT_LEVEL.get(check.name)
    if level is not None:
        parts.insert(0, f"level {level + 1}")
    if needs:
        parts.append("needs " + " + ".join(needs))
    if what == "still balloon":  # (rules: Link's arrows or Stasis)
        parts.append("needs Link (arrows) or Stasis")
    return f"{check.name}  ({', '.join(parts)})" if parts else check.name


def stage_outline(place: str):
    """The traced stage drawing for a place (data_maps: (floor, levels): floor = every level in one shape, levels =
    each level's own floor, empty for one-level stages; polygons in game x/z), or None."""
    return OUTLINES.get(PLACE_STAGE.get(place, -1))


def place_stage(place: str | None) -> int | None:
    """The stage a place's map shows (None: no drawing)."""
    stage = PLACE_STAGE.get(place) if place else None
    return stage if stage in OUTLINES else None


def stage_levels(place: str) -> int:
    """How many map levels the place's stage has (1 for one-level stages and for places without a drawing)."""
    outline = stage_outline(place)
    return max(1, len(outline[1])) if outline else 1


def spot_level(name: str) -> int | None:
    """The map level (0-based, the game's order) a Korok seed / chest is on, on stages with more than one."""
    return SPOT_LEVEL.get(name)


def stage_bounds(place: str) -> tuple[float, float, float, float] | None:
    """(min x, min z, max x, max z) around a place's spots, backdrop and stage drawing, with a margin; None with
    neither spots nor a drawing. Every mission and challenge on a traced stage gets its map, checks there or not
    (user, 2026-12-04: "it looks weird to not have a map")."""
    pts = [(s[1], s[2]) for s in SPOTS.values() if s[0] == place]
    outline = stage_outline(place)
    if not pts and not outline:
        return None
    if outline:  # the whole stage, so every mission on it is drawn the same way
        pts += [(ring[i], ring[i + 1]) for poly in outline[0] for ring in poly[:1] for i in range(0, len(ring), 2)]
    else:
        pts += list(BACKDROP.get(place, ()))
    xs, zs = [p[0] for p in pts], [p[1] for p in pts]
    pad = max(max(xs) - min(xs), max(zs) - min(zs), 2000) * (0.03 if outline else 0.08)
    return min(xs) - pad, min(zs) - pad, max(xs) + pad, max(zs) + pad


# --- The Royal Ancient Lab drawn like the game's research tree (user, 2026-12-05: "the royal ancient lab should be
# arranged like a map like how it is in game"). Grid (column, row) read off the zoomed-out tree on Eden; the root
# (Roll Out the Research) sits left of column 0. Names were read from each node's panel with every node opened in
# memory, or (LAB_UNSURE) placed by icon and chain because the panel capture missed them [unverified].
LAB_PLACE = "Royal Ancient Lab"
LAB_GRID = {
    "Roll Out the Research": (-1, 3),
    "Sensor of the Heart": (0, 2), "Hungry Hunches": (1, 2), "An Abundance of Apples": (1, 1),
    "Frugal Fruit": (2, 0), "Supporting the Local Economy": (5, 0), "An Apple a Day": (2, 1), "Turn Up the Heat": (4, 1),
    "The Technology of Disassembly": (0, 3), "A Helping Claw": (2, 3), "The Blazing-Blue Blades": (3, 2),
    "Applied Research: Clawsome Power": (6, 2), "The Ultimate Relic": (9, 2), "The Battle-Tested Guardian": (11, 3),
    "Magnificent Mass": (4, 3), "Applied Research: Royal Guardians": (7, 3), "Power Play: Magnetic Mayhem": (5, 4),
    "Applied Research: Magnetic Inspiration": (6, 4), "The Relic of Legend": (9, 4),
    "Power Play: Bombs Away": (3, 6), "Power Play: Nice and Icy": (4, 6), "Top-Secret Request": (7, 6),
    "Present for the Princess": (9, 6), "Safety First": (10, 6), "Ride On": (11, 6),
    "The Menace of Vicious Monsters": (1, 7), "Analyzing Vicious Behavior": (3, 7), "Power Play: Go with the Flow": (5, 7),
    "Riding Free": (8, 7), "Better Safe Than Sorry": (10, 7),
    "The Source of Strength": (2, 8), "The Many Sources of Strength": (4, 8), "The Deal with Seals": (6, 8),
    "Working with the Blacksmith Guild": (3, 9), "Gimme, Gimme, Gimme": (5, 9),
}
LAB_UNSURE = frozenset({"Hungry Hunches", "Applied Research: Clawsome Power", "Magnificent Mass",
                        "Applied Research: Royal Guardians", "Applied Research: Magnetic Inspiration", "Safety First",
                        "Riding Free", "Better Safe Than Sorry", "The Source of Strength",
                        "The Many Sources of Strength", "The Deal with Seals", "Gimme, Gimme, Gimme"})
LAB_LINKS = (((-1, 3), (0, 2)), ((-1, 3), (0, 3)), ((-1, 3), (1, 7)),
             ((0, 2), (1, 2)), ((0, 2), (1, 1)), ((1, 1), (2, 1)), ((1, 1), (2, 0)), ((2, 0), (5, 0)), ((2, 1), (4, 1)),
             ((1, 2), (2, 1)),
             ((0, 3), (2, 3)), ((2, 3), (3, 2)), ((3, 2), (6, 2)), ((6, 2), (9, 2)), ((6, 2), (7, 3)), ((9, 2), (11, 3)),
             ((2, 3), (4, 3)), ((4, 3), (7, 3)), ((4, 3), (5, 4)), ((5, 4), (6, 4)), ((11, 3), (9, 4)), ((5, 4), (7, 6)),
             ((9, 4), (7, 6)),
             ((3, 6), (4, 6)), ((4, 6), (7, 6)), ((7, 6), (9, 6)), ((9, 6), (10, 6)), ((10, 6), (11, 6)),
             ((1, 7), (3, 6)), ((1, 7), (3, 7)), ((7, 6), (5, 7)), ((7, 6), (8, 7)), ((8, 7), (10, 7)), ((10, 7), (11, 6)),
             ((1, 7), (2, 8)), ((2, 8), (4, 8)), ((4, 8), (6, 8)), ((2, 8), (3, 9)), ((3, 9), (5, 9)), ((4, 8), (5, 7)))


def lab_node(check_name: str) -> str | None:
    """The lab node a check is for ("Lab: <node>"), if it is on the drawn tree."""
    name = check_name[5:] if check_name.startswith("Lab: ") else None
    return name if name in LAB_GRID else None


# --- Progress groups (user, 2026-12-05: "the levels section needs to be more intuitive, maybe a tab for each hero with
# a progress bar and then list what checks are behind the levels"; "the materials section needs to say how many of each
# material is required for each level")
LEVEL_PLACES = ("Hero levels", "Weapon levels")
TIER_PLACES = ("Materials gathered", "Enemies defeated")
_LEVEL_CHECK = re.compile(r"^(?:Hero|Weapon) Level: (.+) Lv (\d+)$")
_TIER_CHECK = re.compile(r"^(?:Gathered|Defeated): (.+) \((\d+)\)$")


def level_of(name: str) -> tuple[str, int] | None:
    """("Link", 10) for "Hero Level: Link Lv 10" / "Weapon Level: Link Lv 10"."""
    m = _LEVEL_CHECK.match(name)
    return (m.group(1), int(m.group(2))) if m else None


def by_hero(place: Place) -> list[Place]:
    """A level place split per hero (the game's hero order), each hero's checks by level."""
    from ..data import ALL_CHARACTERS
    groups: dict[str, list[Check]] = {}
    for c in place.checks:
        hit = level_of(c.name)
        if hit:
            groups.setdefault(hit[0], []).append(c)
    order = {h: i for i, h in enumerate(ALL_CHARACTERS)}
    return [Place(h, place.group, sorted(cs, key=lambda c: level_of(c.name)[1]))
            for h, cs in sorted(groups.items(), key=lambda kv: (order.get(kv[0], 99), kv[0]))]


def by_material(place: Place) -> list[tuple[str, list[Check]]]:
    """A gathering place split per material / enemy, each one's checks by tier (place order kept)."""
    groups: dict[str, list[Check]] = {}
    for c in place.checks:
        m = _TIER_CHECK.match(c.name)
        if m:
            groups.setdefault(m.group(1), []).append(c)
    return [(k, sorted(v, key=lambda c: int(_TIER_CHECK.match(c.name).group(2)))) for k, v in groups.items()]


# User, 2026-12-05: "If a mission has no chests or koroks then it can be hidden in the tracker, but don't delete your
# work", then "For the map part, but have the option given to the player to display them in the list"). The Map &
# checks list leaves out missions and challenges without a Korok seed or chest in the game; its "All missions" toggle
# lists them (this is that toggle's starting state). The Overview still shows every mission; maps and data stay.
HIDE_MISSIONS_WITHOUT_SPOTS = True
_SPOT_PLACES = {s[0] for s in SPOTS.values()}


def listed_in_tab(place: Place) -> bool:
    """Whether the Map & checks list shows this place with "All missions" off: groups such as Quests always;
    missions and challenges only with Korok seeds or chests in the game (whatever this seed shuffles)."""
    if not HIDE_MISSIONS_WITHOUT_SPOTS or place.group in OTHER_GROUPS or place.group == "Other":
        return True
    return place.name in _SPOT_PLACES


def tracker_places(ctx) -> tuple[list[Place], str]:
    """The places for the client `ctx` now, and a status line. Logic is rebuilt once per connection (ctx.aoc_tracker)
    and asked again whenever items arrive; without slot data (not connected) there is nothing to show."""
    slot_data = getattr(ctx, "aoc_slot_data", None)
    if not slot_data or not getattr(ctx, "slot", None):
        return [], "Connect to your slot to see the tracker."
    lookup = ctx.location_names.lookup_in_game
    found = {lookup(i) for i in ctx.checked_locations}
    missing = {lookup(i) for i in ctx.missing_locations} - found
    logic = getattr(ctx, "aoc_tracker", None)
    if logic is None and not getattr(ctx, "aoc_tracker_failed", False):
        try:
            logic = ctx.aoc_tracker = TrackerLogic(slot_data)
        except Exception:  # (the list still works, without logic)
            logger.warning("Tracker: the seed's logic could not be rebuilt; checks show without logic.", exc_info=True)
            ctx.aoc_tracker_failed = True
    reach = None
    if logic is not None:
        try:
            reach = logic.reachable([ctx.item_names.lookup_in_game(i.item) for i in ctx.items_received])
        except Exception:
            logger.debug("Tracker logic", exc_info=True)
    places = build_places(found, missing, reach)
    ctx.aoc_tracker_have = Counter(ctx.item_names.lookup_in_game(i.item) for i in ctx.items_received)
    total = len(found) + len(missing)
    line = f"Found {len(found)} of {total} checks"
    if reach is not None:
        line += f"   |   in logic now: {len(reach - found)}"
    return places, line


# --- The Items view: one tile per thing worth tracking, have / how many this seed has (like the item grids of
# PopTracker and the archipelago.gg trackers: greyed until you have it, a count for the progressive ones).
ITEM_SECTIONS = ("Heroes", "Sheikah Slate, Rods and Apples", "Upgrades", "Unlocks and rewards")


class Tile(NamedTuple):
    section: str
    label: str
    have: int
    total: int  # 0 = not in this seed's pool (shown only when you have it anyway)
    detail: str = ""


MISSION_FEATURES = ("Fairy Fountains", "Terrako Guardian")
# The Upgrades section (user, 2026-12-05: "should include all progressive items, like stuff for the smithy, discounts,
# xp, damage resistance, etc."): every item that makes you stronger or things cheaper, by theme; an item belongs to the
# first tile with a prefix it starts with. What isn't here (shops, stables, dyes, research, EX abilities, trials)
# stays in Quest rewards / Lab rewards.
UPGRADE_TILES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("Heart Containers", ("Heart Container: ",)),  # (every hero's together; each hero's tile has its own)
    ("Combo Upgrades", ("Combo Upgrade: ",)),
    ("Special Gauge", ("Special Gauge Upgrade: ",)),
    ("Enhanced Abilities", ("Enhanced Ability: ",)),
    ("Weapon Capacity", ("Progressive Weapon Capacity", "Weapon Capacity +")),
    ("Seal Slot", ("Progressive Seal Slot",)),
    ("XP Boost", ("XP Boost",)),
    ("Enemy XP", ("Progressive Enemy XP Up",)),
    ("Weapon Fusion", ("Weapon Fusion", "Better Fusion Success")),
    ("Max Weapon Level", ("Max Weapon Level", "Higher Max Weapon Level")),
    ("Blacksmith", ("Progressive Blacksmith Upgrade", "Blacksmith Guild Discount", "Forging Discount",
                    "Progressive Rust Removal", "Rust Removal Up", "Progressive Seal Removal", "Remove Hidden Seals",
                    "Seal Boost")),
    ("Discounts", ("West Hyrule Shop Discount", "Training Camp Discount", "Progressive Regional Discount",
                   "Regional Discount", "Apple Discount")),
    ("Damage Taken Down", ("Progressive Damage Taken Down",)),
    ("Heart Recovery", ("Progressive Heart Recovery Up", "More Heart Recovery from Baked Apples")),
    ("Hearts for All", ("Progressive Heart for All",)),
    ("Battle Gauges", ("Weak-Point Gauge Depletion Up", "Special Gauge Recovery Up", "Stagger Resistance Up")),
    ("Rune Power", ("Progressive Remote Bombs Cooldown", "Progressive Magnesis Cooldown", "Progressive Stasis Cooldown",
                    "Progressive Cryonis Cooldown", "More Remote Bomb Damage", "More Magnesis Damage",
                    "More Stasis Damage", "More Cryonis Damage")),
    ("Rod Power", ("Progressive Rod Uses Up", "Longer Rod Effects")),
    ("Apple Upgrades", ("Apple Capacity Up", "Buy Apples")),
    ("Sheikah Sensor", ("Progressive Sheikah Sensor", "Sheikah Sensor Capacity Up", "Progressive Treasure Detector",
                        "More Sensor-Registered Material Drops")),
    ("Better Drops", ("Better Weapon Drops", "Better Ancient Item Drops")),
    ("Lab Weapon Attack", ("Progressive Flail Attack", "Progressive Master Cycle Attack")),
    ("Divine Beasts", ("Progressive Divine Beast Upgrade", "Divine Beast Vah")),
    ("Training Camp", ("Progressive Training Camp Lesson",)),
    ("Cooking", ("Progressive Cooking Lesson", "Progressive Recipe", "Recipe (", "Fewer Cooking Ingredients",
                 "Master Chef")),
)


def upgrade_tile(item: str) -> str | None:
    return next((label for label, prefixes in UPGRADE_TILES if item.startswith(prefixes)), None)


def item_tiles(seed_items: Counter | None, have: Counter, xp_boost_percent: int = 50) -> list[Tile]:
    """The Items view's tiles. seed_items: every item this seed has (TrackerLogic.seed_items; None = unknown, then
    only what you have shows)."""
    from ..data import ALL_CHARACTERS, APPLES, LOCKABLE_FEATURES, RODS, RUNES
    from ..items import CHARACTER_UPGRADES, UNLOCK_PREFIX, WEAPON_PREFIX, character_item, rune_item, upgrade_item
    pool = seed_items if seed_items is not None else have
    tiles: list[Tile] = []

    def add(section: str, label: str, names: list[str], detail: str = "", cap: int | None = None) -> None:
        total = sum(pool[n] for n in names)
        got = sum(have[n] for n in names)
        if total or got:
            tiles.append(Tile(section, label, min(got, cap) if cap else got, min(total, cap) if cap else total, detail))

    for hero in ALL_CHARACTERS:
        ups = [upgrade_item(f, hero) for f in CHARACTER_UPGRADES]
        up_total, up_have = sum(pool[n] for n in ups), sum(have[n] for n in ups)
        add("Heroes", hero, [character_item(hero)], f"upgrades {up_have}/{up_total}" if up_total else "", cap=1)
    for rune in RUNES:
        add("Sheikah Slate, Rods and Apples", rune, [rune_item(rune)], cap=1)
    for rod in RODS:
        add("Sheikah Slate, Rods and Apples", rod, [rod], cap=1)
    add("Sheikah Slate, Rods and Apples", APPLES, [APPLES])
    names = set(pool) | set(have)
    upgrades: dict[str, list[str]] = {}
    for n in sorted(names):
        label = upgrade_tile(n)
        if label:
            upgrades.setdefault(label, []).append(n)
    for label, _prefixes in UPGRADE_TILES:
        if label in upgrades:
            detail = f"x{(100 + have['XP Boost'] * xp_boost_percent) / 100:g} XP" if label == "XP Boost" else ""
            add("Upgrades", label, upgrades[label], detail)
    # Fairy Fountains / Terrako Guardian open missions (the Fairy Fountain challenges, Terrako's Return): they count
    # with the mission unlocks, not as upgrades (user, 2026-12-05: "they are just another quest map unlock")
    opens_missions = {f"Feature: {f}" for f in MISSION_FEATURES}
    for feature in LOCKABLE_FEATURES:
        if feature not in MISSION_FEATURES:
            add("Upgrades", feature, [f"Feature: {feature}"], cap=1)
    names = set(pool) | set(have)
    for label, test in (("Mission unlocks", lambda n: n.startswith(UNLOCK_PREFIX) or n in opens_missions),
                        ("Weapons", lambda n: n.startswith(WEAPON_PREFIX))):
        add("Unlocks and rewards", label, sorted(n for n in names if test(n)))
    from ..data_lab import LAB_ITEMS
    from ..data_rewards import DIRECT_GROUPS, INDIVIDUAL_GROUPS, REWARD_GROUPS
    rewards = {g.item for g in (*REWARD_GROUPS, *INDIVIDUAL_GROUPS, *DIRECT_GROUPS)}
    add("Unlocks and rewards", "Quest rewards", sorted(n for n in rewards & names if not upgrade_tile(n)))
    add("Unlocks and rewards", "Lab rewards", sorted(n for n in set(LAB_ITEMS) & names if not upgrade_tile(n)))
    return tiles


def locked_by_item(place: str, seed_items: Counter | None, have: Counter) -> bool:
    """The place opens with an Unlock item this seed has and you don't have yet."""
    from ..items import unlock_item
    return bool(seed_items) and seed_items[unlock_item(place)] > 0 and have[unlock_item(place)] == 0


def kind_counts(place: Place) -> dict[str, tuple[int, int]]:
    """Korok seeds / chests / other checks of a place: (found, total) each, only kinds it has."""
    out: dict[str, list[int]] = {}
    for c in place.checks:
        kind = "Korok seeds" if c.name.startswith("Korok Seed: ") else (
            "Chests" if c.name.startswith("Treasure Chest: ") else "Other")
        n = out.setdefault(kind, [0, 0])
        n[0] += c.status == DONE
        n[1] += 1
    return {k: (v[0], v[1]) for k, v in out.items()}
