"""max_heroes (user, 2026-12-03; 4 or more, only Link is always in: 2026-12-28): random heroes up to the cap; everything tied to a left-out hero leaves the
seed (unlock items, upgrades, level checks, weapons and weapon checks, challenges that need them)."""
import json
import unittest

from Fill import distribute_items_restrictive
from test.general import gen_steps, setup_multiworld

from .test_basic import AoCTestBase
from .test_progress_checks import _reaches_all
from ..client.session import Session
from ..data import ALL_CHARACTERS, BASE_CHARACTERS, WEAPONS
from ..data_challenges import BEAST_BATTLES, CHALLENGE_BY_NAME, CHAMPIONS
from ..data_rewards import EX_ABILITY_QUESTS, ability_hero
from ..options import MaxHeroes
from ..world import AgeOfCalamityWorld


class TestAllHeroesByDefault(AoCTestBase):
    options = {"include_dlc": True}

    def test_every_hero(self) -> None:
        self.assertEqual(self.world.characters, list(ALL_CHARACTERS))
        self.assertEqual(self.world.excluded_heroes, [])


class TestFourHeroes(AoCTestBase):
    options = {"max_heroes": 4, "include_dlc": False, "hero_level_checks": True, "weapon_level_checks": True,
               "weapon_checks": True, "challenge_checks": True, "quest_checks": True, "story_party": "vanilla"}

    def test_cap_and_link(self) -> None:
        self.assertEqual(len(self.world.characters), 4)
        self.assertIn("Link", self.world.characters)
        self.assertEqual(set(self.world.characters) | set(self.world.excluded_heroes), set(BASE_CHARACTERS))
        self.assertEqual(self.world.options.story_party.value, 0)  # vanilla can't force left-out heroes: free

    def test_left_out_heroes_leave_the_seed(self) -> None:
        gone = set(self.world.excluded_heroes)
        pool = {i.name for i in self.multiworld.itempool} | {
            i.name for i in self.multiworld.precollected_items[self.player]}
        for hero in gone:
            self.assertFalse([n for n in pool if n == f"Character: {hero}" or n.endswith(f": {hero}")], hero)
        names = self.location_names()
        self.assertFalse([n for n in names if n.startswith(("Hero Level: ", "Weapon Level: "))
                          and n.split(": ", 1)[1].rsplit(" Lv", 1)[0] in gone])
        hero_weapons = {w.name for w in WEAPONS if w.character in gone}
        self.assertFalse([w for w in self.world.active_weapons if w in hero_weapons])
        for c in self.world.active_challenges:
            self.assertFalse(gone & set(CHALLENGE_BY_NAME[c].required_characters), c)
            self.assertFalse([h for h in gone if c in BEAST_BATTLES.get(h, ())], c)

    def test_still_beatable(self) -> None:
        self.assertEqual(_reaches_all(self), [])


class TestNothingForLeftOutHeroes(AoCTestBase):
    """(2026-12-28) A four-hero seed held nine weapons, upgrades and abilities of heroes that weren't in it."""
    options = {"max_heroes": 4, "include_dlc": True, "lab_checks": True, "quest_checks": True, "weapon_checks": True}

    def test_no_items_only_they_can_use(self) -> None:
        gone = set(self.world.excluded_heroes)
        pool = {i.name for i in self.multiworld.itempool} | {
            i.name for i in self.multiworld.precollected_items[self.player]}
        self.assertFalse(pool & {f"Weapon: {w.name}" for w in WEAPONS if w.character in gone})
        self.assertIn("Weapon: Guardian Flail", pool)  # (Link's, from the Royal Ancient Lab)
        self.assertEqual("Progressive Master Cycle Attack" in pool, "Zelda" not in gone)
        for quest in EX_ABILITY_QUESTS:
            self.assertEqual(f"EX Ability ({quest[3:]})" in pool, ability_hero(quest) not in gone, quest)

    def test_abilities_match_the_quest_texts(self) -> None:
        for quest, hero in (("EX Spear Master", "Link"), ("EX A Giant Leap", "Zelda"), ("EX Keeping a Promise", "Mipha"),
                            ("EX The Art of Flight", "Revali"), ("EX Law of the Gerudo", "Urbosa"),
                            ("EX Unstoppable Sidon", "Sidon"), ("EX Relic Lessons", "Terrako"),
                            ("EX Violent Obsessions", "Calamity Ganon"), ("EX Awkward Allies", None)):
            self.assertEqual(ability_hero(quest), hero, quest)

    def test_still_beatable(self) -> None:
        self.assertEqual(_reaches_all(self), [])


class TestCapWithEveryHeroGoal(AoCTestBase):
    options = {"max_heroes": 7, "goal_all_heroes": True, "include_dlc": True}

    def test_goal_needs_only_the_seeds_heroes(self) -> None:
        self.assertEqual(len(self.world.characters), 7)
        self.assertEqual(_reaches_all(self), [])
        self.assertTrue(self.multiworld.can_beat_game(self.multiworld.get_all_state(False)))


class TestCapIgnoredWithHope(AoCTestBase):
    # (user, 2026-12-03: the 100% map needs every challenge, so it keeps every hero)
    options = {"max_heroes": 6, "goal_hope_of_all_hyrule": True, "include_dlc": True, "challenge_checks": True,
               "quest_checks": True}

    def test_every_hero_kept(self) -> None:
        self.assertEqual(self.world.characters, list(ALL_CHARACTERS))
        self.assertEqual(self.world.excluded_heroes, [])


class TestFourBorrowed(AoCTestBase):
    options = {"max_heroes": 4, "include_dlc": True, "story_party": "borrowed", "challenge_checks": True}

    def test_four_and_beatable(self) -> None:
        self.assertEqual((MaxHeroes.range_start, MaxHeroes.from_any(5).value, MaxHeroes.from_text("4").value), (4, 5, 4))
        for wrong in (3, 22):
            self.assertRaises(Exception, MaxHeroes.from_any, wrong)
        self.assertEqual(len(self.world.characters), 4)
        self.assertIn("Link", self.world.characters)
        self.assertEqual(_reaches_all(self), [])


class TestShortRunWithoutChampions(unittest.TestCase):
    """(user, 2026-12-28) Few missions, four heroes: always fillable, and the Champions are often left out."""

    def test_fill(self) -> None:
        options = {"max_heroes": 4, "max_story_missions": 5, "max_challenge_missions": 15, "max_map_quests": 20,
                   "goal_story_missions": 5, "include_dlc": True}
        without = 0
        for seed in range(12):
            with self.subTest(seed=seed):
                multiworld = setup_multiworld(AgeOfCalamityWorld, gen_steps, seed, options)
                distribute_items_restrictive(multiworld)
                self.assertTrue(multiworld.can_beat_game())
                self.assertTrue(multiworld.fulfills_accessibility())
                heroes = multiworld.worlds[1].characters
                self.assertEqual((len(heroes), "Link" in heroes), (4, True))
                without += not set(CHAMPIONS) & set(heroes)
        self.assertTrue(without)


class TestEmptyStartingPool(AoCTestBase):
    """(user 2026-12-04) An empty starting_character_pool starts from any of the seed's heroes instead of an error."""
    options = {"starting_character_pool": [], "starting_character_count": 4}

    def test_falls_back_to_the_seeds_heroes(self) -> None:
        self.assertEqual(len(self.world.starting_characters), 4)
        self.assertTrue(set(self.world.starting_characters) <= set(self.world.characters))


class TestBalloonKoroks(AoCTestBase):
    """Still-balloon Korok seeds need Link's arrows or Stasis (user, 2026-12-05), and Link is in every seed."""
    options = {"max_heroes": 6, "korok_checks": True, "sheikah_runes": "shuffled", "include_dlc": True,
               "challenge_checks": True, "starting_character_pool": ["Zelda"], "starting_character_count": 1}

    def test_link_or_stasis(self) -> None:
        from BaseClasses import CollectionState
        from ..data_koroks import KOROK_BALLOONS, korok_location
        from ..rules import cleared_event, challenge_event
        self.assertIn("Link", self.world.characters)
        names = self.location_names()
        balloons = [korok_location(s, n) for s, n in KOROK_BALLOONS if korok_location(s, n) in names]
        self.assertTrue(balloons)
        start_link = any(i.name == "Character: Link" for i in self.multiworld.precollected_items[self.player])
        for name in balloons:
            loc = self.multiworld.get_location(name, self.player)
            source = loc.name[len("Korok Seed: "):].rsplit(" #", 1)[0]
            for extra, can in (((), start_link), (("Character: Link",), True), (("Rune: Stasis",), True)):
                state = CollectionState(self.multiworld)
                for event in (cleared_event(source), challenge_event(source)) + extra:
                    state.prog_items[self.player][event] = 1
                self.assertEqual(loc.access_rule(state), can, (name, extra))


class TestBlankSwordLeftOut(AoCTestBase):
    """The plain Ancient Short Sword has no icon or model (user, 2026-12-21): no item or check; the Prototype stays."""
    options = {"weapon_checks": True}

    def test_blank_sword(self) -> None:
        self.assertNotIn("Ancient Short Sword", self.world.active_weapons)
        self.assertIn("Prototype Ancient Short Sword", self.world.active_weapons)
        pool = {i.name for i in self.multiworld.itempool}
        self.assertNotIn("Weapon: Ancient Short Sword", pool)
        self.assertFalse([n for n in self.location_names() if n.endswith(": Ancient Short Sword")
                          or n.startswith("Weapon Level: Ancient Short Sword ")])


class TestGoalMissionInsideTheChain(AoCTestBase):
    """(2026-12-28, found by a simulated short run) The goal mission can sit in the middle of a short story and be cleared
    before the mission in front of it: the one behind it opens then, as the logic says."""
    options = {"max_heroes": 4, "max_story_missions": 6, "goal_story_missions": 2, "goal_challenges": 0, "goal_quests": 0,
               "final_mission_goal": True, "include_dlc": False, "mission_unlocks": "story_order"}

    def test_clearing_the_goal_opens_the_next(self) -> None:
        session = Session(json.loads(json.dumps(self.world.fill_slot_data())))
        chain = ["The Battle of Hyrule Field", "Road to the Ancient Lab", "The Future of Hyrule", "The Yiga Clan Attacks!"]
        session.story_chain, session.final_mission = chain, chain[2]
        session.mission_slots = {m: m for m in chain}
        session.slot_prerequisites = {m: chain[max(i - 1, 0):i] for i, m in enumerate(chain)}
        session.on_mission_cleared(chain[0])
        self.assertFalse(session._prerequisite_cleared(chain[2]))
        session.cleared_missions.add(chain[2])
        self.assertTrue(session._prerequisite_cleared(chain[2]))
