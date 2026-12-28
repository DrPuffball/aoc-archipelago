"""Option mixes that random generation (tools/selftest/fuzz_gen.py) found to stop a whole multiworld."""
import unittest

from test.general import gen_steps, setup_multiworld

from ..world import AgeOfCalamityWorld


class TestFewStoryMissions(unittest.TestCase):
    """(random seed 36202) Fixed parties ask for a second starting unlock, which a small story limit may not have."""

    def test_vanilla_party_with_one_starting_unlock(self) -> None:
        options = {"include_dlc": False, "max_story_missions": 5, "mission_unlocks": "items", "starting_mission_unlocks": 1,
                   "first_mission": "vanilla", "story_party": "vanilla", "final_mission_goal": True}
        for seed in range(40):
            with self.subTest(seed=seed):
                world = setup_multiworld(AgeOfCalamityWorld, ("generate_early",), seed, options).worlds[1]
                self.assertEqual(len(world.starting_unlocks), len(set(world.starting_unlocks)))
                self.assertGreaterEqual(len(world.starting_unlocks), 1)
                self.assertFalse(set(world.starting_unlocks) & set(world.left_out))


class TestRunesBeforeTheGoalMission(unittest.TestCase):
    """(random seed 120270) Vanilla runes and a low story goal: the final mission came before the one with Remote Bombs."""

    def test_everything_reachable(self) -> None:
        options = {"max_story_missions": 14, "max_challenge_missions": 30, "final_mission_goal": True, "goal_story_missions": 2,
                   "goal_challenges": 30, "goal_quests": 10, "mission_unlocks": "story_order", "sheikah_runes": "vanilla",
                   "mission_order": "shuffle_all", "include_dlc": True}
        for seed in range(12):
            with self.subTest(seed=seed):
                multiworld = setup_multiworld(AgeOfCalamityWorld, gen_steps, seed, options)
                chain = multiworld.worlds[1].story_chain
                for source in ("The Battle of Hyrule Field", "Road to the Ancient Lab"):
                    self.assertLess(chain.index(source), chain.index("The Future of Hyrule"))
                self.assertTrue(multiworld.can_beat_game(multiworld.get_all_state()))


class TestLocalFillerLeftOver(unittest.TestCase):
    """(random seed 36819) With filler left over, the pool kept items that were already placed and lost others."""

    def test_pool_holds_only_unplaced_items(self) -> None:
        options = {"local_filler": True, "include_dlc": False, "max_challenge_missions": 30, "mission_unlocks": "story_order",
                   "story_pacing": 100, "side_unlocks": "game_rules"}
        for seed in range(4):
            with self.subTest(seed=seed):
                multiworld = setup_multiworld([AgeOfCalamityWorld] * 2, gen_steps, seed, [options, options])
                self.assertFalse([i for i in multiworld.itempool if i.location is not None])
                self.assertEqual(len(multiworld.itempool), len(multiworld.get_unfilled_locations()))


class TestShortStoryInOrder(unittest.TestCase):
    """A short story in order opens few checks at first (7% failed while Calamity Strikes needed the four Champions)."""

    def test_fill(self) -> None:
        from Fill import distribute_items_restrictive
        options = {"max_story_missions": 14, "max_challenge_missions": 30, "mission_unlocks": "story_order", "include_dlc": False,
                   "final_mission_goal": False, "side_content": ["Weapons", "Quests"], "story_pacing": 50, "max_heroes": 6,
                   "starting_character_count": 1, "side_check_density": 50, "sheikah_runes": "start_with_all"}
        for seed in (37, 108, 123, 134, 155, 258, 268, 269):
            with self.subTest(seed=seed):
                multiworld = setup_multiworld(AgeOfCalamityWorld, gen_steps, seed, options)
                distribute_items_restrictive(multiworld)
                self.assertTrue(multiworld.can_beat_game())


class TestPacingLeavesItemsForSteadyClears(unittest.TestCase):
    """(random seed 15014) story_pacing 100 placed every useful item, and the clears kept free refuse filler."""

    def test_fill(self) -> None:
        from Fill import distribute_items_restrictive
        options = {"max_challenge_missions": 90, "max_map_quests": 20, "mission_unlocks": "story_order", "steady_rewards": True,
                   "story_pacing": 100, "goal_story_missions": 17, "max_heroes": 7, "weapon_items": 20}
        for seed in range(12):
            with self.subTest(seed=seed):
                multiworld = setup_multiworld(AgeOfCalamityWorld, gen_steps, seed, options)
                distribute_items_restrictive(multiworld)
                self.assertTrue(multiworld.can_beat_game())
                clears = multiworld.worlds[1].steady_clears
                self.assertTrue(clears)
                self.assertFalse([loc for loc in clears if loc.item.filler])


class TestFullPacingLeavesRoom(unittest.TestCase):
    """story_pacing 100 without limits: the early checks keep room, and local_filler finds its checks."""

    def check(self, options: list[dict], seeds: range) -> None:
        from Fill import distribute_items_restrictive
        for seed in seeds:
            with self.subTest(seed=seed):
                multiworld = setup_multiworld([AgeOfCalamityWorld] * len(options), gen_steps, seed, options)
                distribute_items_restrictive(multiworld)
                self.assertTrue(multiworld.can_beat_game())

    def test_whole_map_goal(self) -> None:
        self.check([{"include_dlc": False, "goal_hope_of_all_hyrule": True, "mission_unlocks": "story_order", "story_pacing": 100,
                     "goal_story_missions": 19, "goal_quests": 50, "side_check_density": 50, "side_unlocks": "game_rules",
                     "sheikah_runes": "vanilla", "challenge_unlock_order": "vanilla", "quest_unlock_order": "vanilla",
                     "side_missions_per_unlock": 1, "steady_rewards": False, "starting_character_count": 10,
                     "starting_character_pool": ["Link"]}], range(8))

    def test_local_filler_in_a_group(self) -> None:
        self.check([{"local_filler": True, "game_mode": "challenges_only", "goal_challenges": 5, "story_pacing": 50},
                    {"local_filler": True, "game_mode": "challenges_only", "goal_challenges": 5, "side_check_density": 20,
                     "story_pacing": 0}], range(4))
