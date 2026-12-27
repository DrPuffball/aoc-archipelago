"""The client's Tracker tab (client/tracker.py): every check has a place, the map data covers every Korok seed and
chest, and the tab's logic (the world rebuilt from slot_data) reaches exactly what the real seed reaches."""

import json
from collections import Counter
import random
import unittest
from types import SimpleNamespace

from BaseClasses import CollectionState
from test.general import setup_multiworld
from worlds.AutoWorld import AutoWorldRegister

from ..client import tracker as T
from ..data_positions import SPOTS
from ..items import rune_item
from ..data import RUNES
from ..locations import CHESTS, KOROKS, LOCATION_NAME_TO_ID
from ..data_chests import chest_location
from ..data_koroks import korok_location

GAME = "Hyrule Warriors Age of Calamity"


def real_reach(mw, names: list[str]) -> set[str]:
    world = mw.worlds[1]
    state = CollectionState(mw)
    for name in names:
        state.collect(world.create_item(name), True)
    state.sweep_for_advancements([loc for loc in mw.get_locations(1) if loc.address is None])
    return {loc.name for loc in mw.get_locations(1) if loc.address is not None and loc.can_reach(state)}


class PlaceTests(unittest.TestCase):
    def test_level_places_split_per_hero(self) -> None:
        """User, 2026-12-05: a tab per hero with its level checks; materials with what each tier needs."""
        names = ["Hero Level: Zelda Lv 20", "Hero Level: Link Lv 10", "Hero Level: Zelda Lv 3", "Hero Level: Link Lv 2"]
        place = T.Place("Hero levels", "Hero levels", [T.Check(n, T.LOGIC, None) for n in names])
        heroes = T.by_hero(place)
        self.assertEqual([h.name for h in heroes], ["Link", "Zelda"])
        self.assertEqual([c.name for c in heroes[1].checks], ["Hero Level: Zelda Lv 3", "Hero Level: Zelda Lv 20"])
        mats = T.Place("Materials gathered", "Materials gathered",
                       [T.Check(n, T.OUT, None) for n in ("Gathered: Ruby (2)", "Gathered: Ruby (1)", "Gathered: Flint (1)")])
        self.assertEqual([(m, [c.name[-2] for c in cs]) for m, cs in T.by_material(mats)],
                         [("Ruby", ["1", "2"]), ("Flint", ["1"])])

    def test_hero_chains_list_their_steps(self) -> None:
        names = {"Challenge: Fairy Fountain: Grassy Plains", "Challenge: Fairy Fountain: Deep Snows",
                 "Challenge: Fairy Fountain: Desert Sands", "Challenge: Fairy Fountain: Battlefield",
                 "Quest: Blessing of the Great Fairies", "Quest: The Trial of Monsters", "Challenge: Trial of the Ancients",
                 "Korok Seed: Fairy Fountain: Battlefield #1"}
        places = T.build_places({"Quest: The Trial of Monsters"}, names - {"Quest: The Trial of Monsters"}, None)
        chains = {p.name: p for p in places if p.group == T.CHAIN_GROUP}
        self.assertEqual(set(chains), {"Great Fairy chain", "Maz Koshia chain"})
        self.assertEqual(len(chains["Great Fairy chain"].checks), 5)  # (not the Korok seed)
        every = [c for p in places if p.group != T.CHAIN_GROUP for c in p.checks]
        steps = T.chain_steps("Maz Koshia chain", every)
        self.assertEqual([len(cs) for _, _, cs in steps], [0, 1, 0, 0, 1])
        self.assertEqual(steps[1][2][0].status, T.DONE)

    def test_lab_tree_has_every_node_once(self) -> None:
        from ..data_lab import LAB_NODES
        from ..locations import lab_location
        self.assertEqual(set(T.LAB_GRID), {n.name for n in LAB_NODES})
        self.assertEqual(len(set(T.LAB_GRID.values())), len(T.LAB_GRID))
        spots = set(T.LAB_GRID.values())
        self.assertTrue(all(a in spots and b in spots for a, b in T.LAB_LINKS))
        self.assertLessEqual(T.LAB_UNSURE, set(T.LAB_GRID))
        self.assertEqual(T.lab_node(lab_location("Ride On")), "Ride On")
        self.assertEqual(T.place_of(lab_location("Ride On")), T.LAB_PLACE)

    def test_mission_features_count_as_mission_unlocks(self) -> None:
        """User, 2026-12-05: Fairy Fountains and Terrako Guardian are mission unlocks, not upgrades."""
        have = Counter({"Feature: Fairy Fountains": 1, "Feature: Terrako Guardian": 1, "Feature: Cooking": 1})
        tiles = {t.label: t for t in T.item_tiles(None, have, 50)}
        self.assertNotIn("Fairy Fountains", tiles)
        self.assertNotIn("Terrako Guardian", tiles)
        self.assertEqual(tiles["Mission unlocks"].have, 2)

    def test_every_check_has_a_group(self) -> None:
        for name in LOCATION_NAME_TO_ID:
            self.assertNotEqual(T.group_of(T.place_of(name)), "Other", name)

    def test_every_korok_and_chest_is_on_its_map(self) -> None:
        names = {korok_location(s, i) for s, _, i in KOROKS} | {chest_location(m, i) for m, i in CHESTS}
        self.assertEqual(names, set(SPOTS))
        for name, (place, _x, _z, kind, _what, _needs) in SPOTS.items():
            self.assertEqual(T.place_of(name), place)
            self.assertIsNotNone(T.stage_bounds(place))
            self.assertEqual(kind, "korok" if name.startswith("Korok") else "chest")

    def test_bonus_and_difficulty_checks_sit_with_their_mission(self) -> None:
        self.assertEqual(T.place_of("Clear: Road to the Ancient Lab (Bonus 3)"), "Road to the Ancient Lab")
        self.assertEqual(T.place_of("Clear: Road to the Ancient Lab (Very Hard)"), "Road to the Ancient Lab")
        self.assertEqual(T.group_of("Road to the Ancient Lab"), "Chapter 1")

    def test_world_map_cursor(self) -> None:
        self.assertEqual(T.cursor_place((2, 2)), "Road to the Ancient Lab")
        self.assertEqual(T.cursor_place((5, 4)), "Quests")
        self.assertIsNone(T.cursor_place(None))


class LogicTests(unittest.TestCase):
    """The tab asks the world rebuilt from slot_data, with the server's item list (starting items included)."""

    def check(self, options: dict, seed: int) -> None:
        world_type = AutoWorldRegister.world_types[GAME]
        real = setup_multiworld(world_type, seed=seed, options=options)
        slot_data = json.loads(json.dumps(real.worlds[1].fill_slot_data()))  # over the wire
        logic = T.TrackerLogic(slot_data)
        start = [i.name for i in real.precollected_items[1]]
        pool = [i.name for i in real.itempool if i.player == 1]
        rng = random.Random(seed)
        parts = [[], pool, [n for n in pool if n not in {rune_item(r) for r in RUNES}]]
        parts += [rng.sample(pool, len(pool) * k // 6) for k in range(1, 6)]
        for part in parts:
            self.assertEqual(logic.reachable(start + part), real_reach(real, part))

    def test_default_options(self) -> None:
        self.check({}, 3)

    def test_mission_and_quest_limits(self) -> None:
        """max_story_missions / max_challenge_missions / max_map_quests: the rebuilt seed has the same missions and quests."""
        small = {"max_story_missions": 6, "max_challenge_missions": 8, "max_map_quests": 15}
        self.check(small, 5)
        self.check({**small, "mission_unlocks": "story_order", "mission_order": "shuffle_all"}, 6)
        self.check({"max_map_quests": 20, "quest_unlock_order": "vanilla"}, 7)
        self.check({"game_mode": "challenges_only", "max_challenge_missions": 12}, 8)

    def test_seed_from_an_older_version(self) -> None:
        """User, 2026-12-05: the friends' seed showed no logic (Hide out of logic did nothing, Items showed no totals):
        its slot data held goal_side_missions 0, below this version's minimum, and the rebuild failed."""
        world_type = AutoWorldRegister.world_types[GAME]
        real = setup_multiworld(world_type, seed=3, options={})
        slot_data = json.loads(json.dumps(real.worlds[1].fill_slot_data()))
        slot_data["ut_options"]["goal_side_missions"] = 0
        slot_data["ut_options"]["goal_quests"] = "not a number"
        logic = T.TrackerLogic(slot_data)
        start = [i.name for i in real.precollected_items[1]]
        self.assertEqual(logic.reachable(start), real_reach(real, []))

    def test_everything_shuffled(self) -> None:
        self.check({"sheikah_runes": "shuffled", "include_dlc": True, "rod_items": True, "korok_checks": True,
                    "chest_checks": True, "lab_checks": True, "first_mission": "random_any"}, 4)


class ClientTests(unittest.TestCase):
    def ctx(self, found: set[str], missing: set[str], items: list[str], slot_data=None):
        ids = {n: i for i, n in enumerate(sorted(found | missing))}
        names = {i: n for n, i in ids.items()}
        item_ids = {n: i for i, n in enumerate(sorted(set(items)))}
        item_names = {i: n for n, i in item_ids.items()}
        return SimpleNamespace(
            slot=1, aoc_slot_data=slot_data, aoc_tracker=None, aoc_tracker_failed=False,
            checked_locations={ids[n] for n in found}, missing_locations={ids[n] for n in missing},
            location_names=SimpleNamespace(lookup_in_game=names.__getitem__),
            item_names=SimpleNamespace(lookup_in_game=item_names.__getitem__),
            items_received=[SimpleNamespace(item=item_ids[n]) for n in items])

    def test_only_the_seeds_missions_are_listed(self) -> None:
        """User, 2026-12-04: Story Only, Challenges Only or any mission not in the seed stays out of the tracker. The
        places come from the server's location list, so a mission without checks in this seed has no row or card."""
        from ..data_challenges import CHALLENGE_BY_NAME, DLC_STORY_MISSIONS
        world_type = AutoWorldRegister.world_types[GAME]
        for options, allowed in (
                ({"game_mode": "story_only"}, lambda p: p.group.startswith(("Chapter", "Expansion Pass"))),
                ({"game_mode": "challenges_only"},
                 lambda p: p.group in ("Challenges", "Expansion Pass story", T.CHAIN_GROUP)
                 or p.name == "The Battle of Hyrule Field"),
                ({"include_dlc": False}, lambda p: p.name not in DLC_STORY_MISSIONS
                 and not getattr(CHALLENGE_BY_NAME.get(p.name), "is_ex", False))):
            real = setup_multiworld(world_type, seed=5, options=options)
            slot_data = json.loads(json.dumps(real.worlds[1].fill_slot_data()))
            everything = {loc.name for loc in real.get_locations(1) if loc.address is not None}
            places, _line = T.tracker_places(self.ctx(set(), everything, [], slot_data))
            self.assertTrue(places, options)
            for place in places:
                self.assertTrue(allowed(place), (options, place.name, place.group))
                self.assertTrue(all(c.name in everything for c in place.checks), place.name)

    def test_missions_without_koroks_or_chests_are_not_listed(self) -> None:
        """User, 2026-12-05: missions without chests or Korok seeds are hidden in the tracker (their data stays)."""
        from ..data_positions import SPOTS
        with_spots = {s[0] for s in SPOTS.values()}
        world_type = AutoWorldRegister.world_types[GAME]
        real = setup_multiworld(world_type, seed=5, options={})
        slot_data = json.loads(json.dumps(real.worlds[1].fill_slot_data()))
        everything = {loc.name for loc in real.get_locations(1) if loc.address is not None}
        places, _line = T.tracker_places(self.ctx(set(), everything, [], slot_data))
        listed = [p for p in places if T.listed_in_tab(p)]
        hidden = [p.name for p in places if not T.listed_in_tab(p)]
        self.assertTrue(hidden)
        self.assertTrue(all(n not in with_spots for n in hidden))
        for place in listed:
            if place.group not in T.OTHER_GROUPS + ("Other",):
                self.assertIn(place.name, with_spots)
        self.assertIn("Quests", [p.name for p in listed])
        self.assertIn("Elemental Uproar", [p.name for p in listed] + hidden)  # (a challenge with 2 Korok seeds)
        try:
            T.HIDE_MISSIONS_WITHOUT_SPOTS = False
            self.assertTrue(all(T.listed_in_tab(p) for p in places))
        finally:
            T.HIDE_MISSIONS_WITHOUT_SPOTS = True

    def test_not_connected(self) -> None:
        places, line = T.tracker_places(SimpleNamespace(slot=None, aoc_slot_data=None))
        self.assertEqual(places, [])
        self.assertIn("Connect", line)

    def test_states_follow_the_server(self) -> None:
        world_type = AutoWorldRegister.world_types[GAME]
        real = setup_multiworld(world_type, seed=8, options={"korok_checks": True, "chest_checks": True})
        slot_data = json.loads(json.dumps(real.worlds[1].fill_slot_data()))
        everything = {loc.name for loc in real.get_locations(1) if loc.address is not None}
        start = [i.name for i in real.precollected_items[1]]
        found = set(sorted(real_reach(real, []))[:5])
        ctx = self.ctx(found, everything - found, start, slot_data)
        places, line = T.tracker_places(ctx)
        self.assertIn(f"Found {len(found)} of {len(everything)}", line)
        status = {c.name: c.status for p in places for c in p.checks}
        reach = real_reach(real, [])
        for name in everything:
            want = T.DONE if name in found else (T.LOGIC if name in reach else T.OUT)
            self.assertEqual(status[name], want, name)
        self.assertIsNotNone(ctx.aoc_tracker)  # built once, kept for the next call

    def test_without_logic_the_list_still_shows(self) -> None:
        ctx = self.ctx({"Clear: Road to the Ancient Lab"}, {"Korok Seed: Road to the Ancient Lab #1"}, [],
                       {"broken": True})
        ctx.aoc_tracker_failed = True
        places, _line = T.tracker_places(ctx)
        self.assertEqual([c.status for p in places for c in p.checks], [T.DONE, T.UNKNOWN])

    def test_items_view(self) -> None:
        from collections import Counter
        world_type = AutoWorldRegister.world_types[GAME]
        real = setup_multiworld(world_type, seed=9, options={"xp_boosts": 4, "xp_boost_percent": 50,
                                                             "sheikah_runes": "shuffled", "rod_items": True})
        logic = T.TrackerLogic(json.loads(json.dumps(real.worlds[1].fill_slot_data())))
        have = Counter([i.name for i in real.precollected_items[1]] + ["XP Boost", "XP Boost", "Rune: Stasis"])
        tiles = {t.label: t for t in T.item_tiles(logic.seed_items, have, 50)}
        self.assertEqual((tiles["XP Boost"].have, tiles["XP Boost"].total, tiles["XP Boost"].detail), (2, 4, "x2 XP"))
        self.assertEqual((tiles["Stasis"].have, tiles["Stasis"].total), (1, 1))
        self.assertEqual(tiles["Fire Rod"].have, 0)
        self.assertEqual(tiles["Link"].total, 1)  # Link is always in the seed
        for hero in real.worlds[1].starting_characters:
            self.assertEqual(tiles[hero].have, 1, hero)
        self.assertTrue({t.section for t in tiles.values()} <= set(T.ITEM_SECTIONS))
        unlocks = tiles.get("Mission unlocks")
        if unlocks:
            self.assertEqual(unlocks.total, sum(n for name, n in logic.seed_items.items() if name.startswith("Unlock: ")
                                                 or name in ("Feature: Fairy Fountains", "Feature: Terrako Guardian")))

    def test_without_logic_only_what_you_have_shows(self) -> None:
        from collections import Counter
        tiles = T.item_tiles(None, Counter({"Character: Link": 1, "XP Boost": 1}), 100)
        self.assertEqual({t.label for t in tiles}, {"Link", "XP Boost"})
        self.assertEqual([t.detail for t in tiles if t.label == "XP Boost"], ["x2 XP"])

    def test_cards(self) -> None:
        from collections import Counter
        place = T.Place("Road to the Ancient Lab", "Chapter 1", [
            T.Check("Clear: Road to the Ancient Lab", T.LOGIC, None),
            T.Check("Korok Seed: Road to the Ancient Lab #1", T.DONE, SPOTS["Korok Seed: Road to the Ancient Lab #1"]),
            T.Check("Korok Seed: Road to the Ancient Lab #2", T.OUT, SPOTS["Korok Seed: Road to the Ancient Lab #2"]),
            T.Check("Treasure Chest: Road to the Ancient Lab #1", T.LOGIC,
                    SPOTS["Treasure Chest: Road to the Ancient Lab #1"])])
        self.assertEqual(T.kind_counts(place), {"Other": (0, 1), "Korok seeds": (1, 2), "Chests": (0, 1)})
        seed = Counter({"Unlock: Road to the Ancient Lab": 1})
        self.assertTrue(T.locked_by_item("Road to the Ancient Lab", seed, Counter()))
        self.assertFalse(T.locked_by_item("Road to the Ancient Lab", seed, seed))
        self.assertFalse(T.locked_by_item("Road to the Ancient Lab", None, Counter()))

    def test_tab_module_imports_without_a_window(self) -> None:
        from ..client import tracker_tab
        self.assertTrue(callable(tracker_tab.build_tracker_tab))


def _inside(ring, x: float, z: float) -> bool:
    n, hit = len(ring) // 2, False
    for i in range(n):
        x1, z1, x2, z2 = ring[2 * i], ring[2 * i + 1], ring[2 * ((i + 1) % n)], ring[2 * ((i + 1) % n) + 1]
        if (z1 > z) != (z2 > z) and x < x1 + (z - z1) * (x2 - x1) / (z2 - z1):
            hit = not hit
    return hit


def _edge(ring, x: float, z: float) -> float:
    n, best = len(ring) // 2, float("inf")
    for i in range(n):
        x1, z1, x2, z2 = ring[2 * i], ring[2 * i + 1], ring[2 * ((i + 1) % n)], ring[2 * ((i + 1) % n) + 1]
        dx, dz = x2 - x1, z2 - z1
        t = max(0.0, min(1.0, ((x - x1) * dx + (z - z1) * dz) / ((dx * dx + dz * dz) or 1)))
        best = min(best, ((x - x1 - t * dx) ** 2 + (z - z1 - t * dz) ** 2) ** 0.5)
    return best


class StageDrawingTests(unittest.TestCase):
    """The stage maps (data_maps: our tracing of the game's own minimap textures, 1 texture px = 100 units) line up
    with the game: every Korok seed and chest lies on its floor, or within 600 units of an edge (a few texture px:
    ledges and the traced simplification)."""

    def _on(self, polys, x: float, z: float) -> bool:
        rings = [ring for poly in polys for ring in poly]
        on = any(sum(_inside(r, x, z) for r in poly) % 2 for poly in polys)
        return on or min(_edge(r, x, z) for r in rings) < 600

    def test_spots_sit_on_the_drawing(self) -> None:
        from ..data_maps import OUTLINES, PLACE_STAGE
        checked = 0
        for name, (place, x, z, _kind, _what, _needs) in SPOTS.items():
            outline = OUTLINES.get(PLACE_STAGE.get(place, -1))
            if not outline:
                continue
            self.assertTrue(self._on(outline[0], x, z), name)
            checked += 1
        self.assertGreater(checked, 20)

    def test_spots_sit_on_their_level(self) -> None:
        """On a stage with levels, every Korok seed and chest has a level, and lies on that level's floor."""
        from ..data_maps import OUTLINES, PLACE_STAGE, SPOT_LEVEL
        for name, (place, x, z, _kind, _what, _needs) in SPOTS.items():
            outline = OUTLINES.get(PLACE_STAGE.get(place, -1))
            if not outline or not outline[1]:
                self.assertNotIn(name, SPOT_LEVEL)
                continue
            self.assertIn(name, SPOT_LEVEL)
            self.assertTrue(self._on(outline[1][SPOT_LEVEL[name]], x, z), name)

    def test_every_stage_with_checks_has_a_map(self) -> None:
        from ..data_maps import OUTLINES, PLACE_STAGE
        missing = {PLACE_STAGE.get(place) for place, *_ in SPOTS.values()} - set(OUTLINES)
        self.assertEqual(missing, set())

    def test_missions_without_spots_on_a_traced_stage_get_a_map(self) -> None:
        """User, 2026-12-04: the DLC missions on traced stages showed no map ("it looks weird to not have a map")."""
        from ..client.tracker import stage_bounds, stage_levels
        for place in ("EX Searching Hyrule Forest", "EX The Yiga Clan's Retreat", "EX Liberate the Ancient Lab",
                      "EX Guardian of Remembrance"):
            self.assertIsNotNone(stage_bounds(place), place)
        self.assertEqual(stage_levels("EX Liberate the Ancient Lab"), 2)
        self.assertEqual(stage_levels("The Battle of Hyrule Field"), 1)

    def test_drawings_are_polygons(self) -> None:
        from ..data_maps import OUTLINES
        for stage, (floor, levels) in OUTLINES.items():
            self.assertTrue(floor, stage)
            self.assertNotEqual(len(levels), 1, stage)  # (one level: drawn as the floor)
            for poly in floor + tuple(p for lv in levels for p in lv):
                for ring in poly:
                    self.assertGreaterEqual(len(ring), 6, stage)
                    self.assertEqual(len(ring) % 2, 0, stage)


if __name__ == "__main__":
    unittest.main()


class SpotLevelTests(unittest.TestCase):
    def test_korok_seeds_under_another_level_get_their_own_level(self) -> None:
        # user, 2026-12-05: "on road to ancient tech lab, korok k2 (light) is on level 2 not on level 1". Where two
        # levels stack, tools/minimap/tex2poly.py now goes by the seed's korok level number.
        self.assertEqual(T.spot_level("Korok Seed: Road to the Ancient Lab #2"), 1)
        self.assertEqual(T.spot_level("Korok Seed: Road to the Ancient Lab #6"), 1)
        self.assertEqual(T.spot_level("Korok Seed: Road to the Ancient Lab #1"), 0)
