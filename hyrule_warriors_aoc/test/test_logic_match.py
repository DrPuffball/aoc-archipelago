"""The client opens what the logic counts on, and its goal can be met (2026-12-27 review; tools/selftest/play_sim.py plays
whole random seeds the same way)."""
import json

from BaseClasses import CollectionState

from ..client.session import Session
from ..data_challenges import CALAMITY, CHAMPIONS
from ..data_save import MISSION_RECORD_IDS
from .test_basic import AoCTestBase


class _Base(AoCTestBase):
    def session(self) -> Session:
        return Session(json.loads(json.dumps(self.world.fill_slot_data())))


class TestLeftOutChampion(_Base):
    """Seeds from before 2026-12-27 could leave a Champion out (max_heroes): Calamity Strikes must still open in them, and
    what comes after it."""
    options = {"mission_unlocks": "items", "include_dlc": True, "challenge_checks": True}

    def session(self) -> Session:
        slot = json.loads(json.dumps(self.world.fill_slot_data()))
        slot["all_characters"].remove("Mipha")
        slot["opened_by_heroes"] = {CALAMITY: list(CHAMPIONS)}  # (as seeds before 0.9.104 say)
        return Session(slot)

    def test_calamity_strikes_opens_with_the_seeds_heroes(self) -> None:
        s = self.session()
        self.assertNotIn("Mipha", s.all_characters)
        s.mission_unlocks.add(CALAMITY)
        s.unlocked_characters = set(s.all_characters)
        self.assertTrue(s.mission_available(CALAMITY))
        for hero in set(CHAMPIONS) & set(s.all_characters):  # one of the seed's Champions still to come: closed
            s.unlocked_characters = set(s.all_characters) - {hero}
            self.assertFalse(s.mission_available(CALAMITY))

    def test_nothing_waits_for_a_hero_that_never_comes(self) -> None:
        s = self.session()
        s.unlocked_characters = set(s.all_characters)
        s.mission_unlocks = {*s.mission_ids, *s.dlc_story}
        s.cleared_missions |= set(s.mission_ids)
        s.game_done = set(s.mission_ids) | s.completion_names
        rows = s.challenge_unlocks()
        closed = [c for c in self.world.active_challenges if rows.get(MISSION_RECORD_IDS[c][0]) == (MISSION_RECORD_IDS[c][0],)]
        self.assertEqual(closed, [])


class TestQuestsWithoutChecks(_Base):
    """Trial of the Ancients and the Great Fairies open by quests, whether or not those hold checks."""
    options = {"quest_checks": False, "challenge_checks": True, "include_dlc": False, "locked_features": []}

    def test_challenges_open_after_their_quests(self) -> None:
        self.assertTrue(self.world.challenge_quests)
        s = self.session()
        for name, quests in self.world.challenge_quests.items():
            record = MISSION_RECORD_IDS[name][0]
            s.game_done = set()
            self.assertEqual(s.challenge_unlocks()[record], (record,))
            s.game_done = set(quests)
            self.assertNotEqual(s.challenge_unlocks()[record], (record,))


class TestLockedQuestItemsInLogic(_Base):
    """A quest the client keeps locked until its item arrives needs that item in logic, with or without a check."""
    options = {"side_check_density": 60, "challenge_checks": True, "quest_checks": True}

    def test_items_are_progression(self) -> None:
        locked = {i for q, i in self.world.unlock_quests.items() if q in self.world.active_quests}
        self.assertTrue(locked)
        self.assertLessEqual(locked, self.world.reward_progression)
        trial = "Progressive Maz Koshia Trial"
        self.assertIn(trial, locked)
        self.assertNotIn(trial, [i.name for i in self.multiworld.precollected_items[self.player]])
        state = CollectionState(self.multiworld)  # (the pool alone: collect_all_but hands out the events too)
        for item in self.multiworld.itempool:
            if item.name != trial:
                state.collect(item, True)
        state.sweep_for_advancements()
        self.assertFalse(state.has("Done challenge: Trial of the Ancients", self.player))
        for item in self.get_items_by_name(trial):
            state.collect(item, True)
        state.sweep_for_advancements()
        self.assertTrue(state.has("Done challenge: Trial of the Ancients", self.player))


class TestChallengesOnlyDifficultyGoal(_Base):
    """The Battle of Hyrule Field is cleared on Easy in the starter save: it must not hold back a harder goal."""
    options = {"game_mode": "challenges_only", "goal_challenges": 10, "goal_difficulty": "hard"}

    def test_challenges_alone_finish(self) -> None:
        s = self.session()
        s.cleared_missions.add(s.first_mission)
        s.difficulty_cleared = set(sorted(s.goal_challenge_pool)[:9])
        self.assertFalse(s.goal_complete)
        s.difficulty_cleared = set(sorted(s.goal_challenge_pool)[:10])
        self.assertTrue(s.goal_complete)


class TestStoryOnlyWithoutTheDlc(_Base):
    """The seed has the Expansion Pass, the game doesn't: the missions behind The Future of Hyrule must still open, since
    it waits for clears that no longer all come before it."""
    options = {"game_mode": "story_only", "mission_unlocks": "story_order", "include_dlc": True, "goal_story_missions": 20,
               "final_mission_goal": True, "sheikah_runes": "start_with_all"}

    def test_every_mission_can_be_reached(self) -> None:
        s = self.session()
        s.drop_dlc()
        s.unlocked_characters = set(s.all_characters)
        while (ready := [m for m in s.available_missions() if m not in s.cleared_missions]) and not s.goal_complete:
            s.on_mission_cleared(ready[0])
        self.assertTrue(s.goal_complete, s.goal_progress())


class TestVersions(_Base):
    def test_seed_version_follows_the_manifest(self) -> None:
        """The client compares versions on connect; until 0.9.103 the seed always said 0.9.92."""
        import pkgutil
        manifest = json.loads(pkgutil.get_data("worlds.hyrule_warriors_aoc", "archipelago.json"))
        self.assertEqual(self.world.fill_slot_data()["world_version"], manifest["world_version"])
