from test.bases import WorldTestBase

from ..data import ALL_CHARACTERS, BASE_CHARACTERS, MISSIONS, WEAPONS
from ..data_challenges import CHALLENGES
from ..data_quests import QUESTS
from ..data_save import BASIC_WEAPONS
from ..locations import KOROKS



# The defaults before the 2026-11-02 default-run review (story order, no challenge goal, all 28 story missions, early
# first mission, vanilla mission order, no free hints, Terrako Guardian locked): tests of that behaviour pin them.
CLASSIC = {"mission_unlocks": "story_order", "goal_challenges": 0, "goal_story_missions": 28, "first_mission": "random_early",
           "mission_order": "vanilla", "hint_mission_unlocks": False, "hint_heroes": False,
           "locked_features": ["Terrako Guardian"]}

class AoCTestBase(WorldTestBase):
    game = "Hyrule Warriors Age of Calamity"

    def clears(self) -> int:
        """Story missions whose clear holds a check (not a goal Future of Hyrule: its clear is the win)."""
        return sum(self.world.clear_checked(m.name) for m in MISSIONS)

    def sweep(self) -> None:
        self.multiworld.state.sweep_for_advancements()

    def collect_champions(self) -> None:
        """Calamity Strikes needs Mipha, Daruk, Revali and Urbosa (those not among the starters); two missions need
        Remote Bombs (data.MISSION_RUNES)."""
        if "Remote Bombs" in self.world.item_runes:
            self.collect_by_name("Rune: Remote Bombs")
        names = [f"Character: {c}" for c in ("Mipha", "Daruk", "Revali", "Urbosa")
                 if c not in self.world.starting_characters]
        if names:
            self.collect_by_name(names)
        # A free-party story mission whose support heroes (AI allies) are all you have needs one other hero
        # (world.party_needs). Rare in the defaults: starters Daruk, Revali, Hestu and Mipha left Calamity Strikes with
        # no hero to pick (seed 14785807656972457119, 2026-12-05) - the logic was right, this helper wasn't.
        have = set(self.world.starting_characters) | {"Mipha", "Daruk", "Revali", "Urbosa"}
        for allowed in self.world.party_needs.values():
            if not have & set(allowed):
                self.collect_by_name(f"Character: {allowed[0]}")
                have.add(allowed[0])

    def location_names(self) -> set[str]:
        """Every check except the bonus checks on story clears (those depend on the item count)."""
        return {loc.name for loc in self.multiworld.get_locations(self.player)
                if loc.address is not None and "(Bonus " not in loc.name}


class TestDefaults(AoCTestBase):
    options = {**CLASSIC, "include_dlc": False}  # the base game's story (DLC defaults: TestDlcDefaults)

    def test_four_random_starters_precollected(self) -> None:
        names = {i.name for i in self.multiworld.precollected_items[self.player]}
        self.assertEqual(len(names), 4)
        self.assertEqual(names, {f"Character: {c}" for c in self.world.starting_characters})
        self.assertTrue(set(self.world.starting_characters) <= set(BASE_CHARACTERS))

    def test_story_needs_only_the_champions(self) -> None:
        # Any heroes can play the story missions; Calamity Strikes alone needs the four Champions, two others Remote Bombs.
        self.assertTrue(self.can_reach_location(f"Clear: {self.world.mission_order[0]}"))  # first_mission's pick
        self.assertFalse(self.can_reach_location(f"Event: Cleared {self.world.mission_order[-1]}"))
        self.collect_champions()
        self.sweep()
        self.assertTrue(self.can_reach_location("Event: Cleared The Future of Hyrule"))

    def test_default_locations(self) -> None:
        names = self.location_names()
        # weapon checks are off by default; items beyond the checks get bonus checks on story clears
        self.assertFalse(any(n.startswith("Obtain: ") for n in names))
        bonus = sum(getattr(self.world, "bonus_checks", {}).values())
        # (post-story challenges are mixed in by default, post_story_unlock 10; with 20 they'd hold no checks)
        self.assertFalse(self.world.post_goal_side)
        self.assertEqual(len(names), self.clears() + len([c for c in CHALLENGES if not c.is_ex])
                         + len(self.world.checked_quests) + bonus
                         + len(self.world.checked_koroks) + len(self.world.checked_chests))  # (0.9.90: on by default)
        self.assertIn("Quest: Hyrule Swordfighting Academy", names)

    def test_finishing_requires_every_mission(self) -> None:
        # The main story needs only the four Champions (Calamity Strikes) and Remote Bombs besides clearing every mission in order.
        self.collect_champions()
        self.assertBeatable(True)


class TestRestrictedChallenge(AoCTestBase):
    options = {"starting_character_pool": ["Link"], "starting_character_count": 1, "story_pacing": 0,
               "story_party": "vanilla", "first_mission": "vanilla"}
    # (free parties: the client puts your heroes in, no hero needed; vanilla first mission: a random first mission
    # with a fixed party may hand you Daruk at the start, which made this test flaky)

    def test_restricted_challenge_needs_its_character(self) -> None:
        # everything but Daruk (a sweep could pick Daruk up wherever the fill put him: flaky)
        state = self.multiworld.get_all_state(False)
        daruk = state.prog_items[self.player]["Character: Daruk"]
        state.prog_items[self.player]["Character: Daruk"] = 0
        rule = self.world.get_location("Challenge: Daruk's Training").access_rule
        self.assertFalse(rule(state))
        state.prog_items[self.player]["Character: Daruk"] = max(daruk, 1)
        self.assertTrue(rule(state))


class TestEverything(AoCTestBase):
    options = {
        "side_content": ["Weapons", "Challenges", "Quests"],
        "include_dlc": True,
        "starting_character_count": 6,
    }

    def test_all_locations_exist(self) -> None:
        from ..data_rewards import OPEN_SERVICE_QUESTS
        # no check: quests open from the start (Training Camp; the Smithy only without Weapon Fusion); no Koroks
        no_check = len(set(OPEN_SERVICE_QUESTS) - set(self.world.item_quests))
        from ..data_quests import UNUSED_QUESTS
        from ..data import NOT_IN_GAME_WEAPONS
        expected = (self.clears() + len(self.world.checked_lab)
                    + len(self.world.checked_koroks) + len(self.world.checked_chests)
                    + len([w for w in WEAPONS if w.name not in BASIC_WEAPONS and w.name not in NOT_IN_GAME_WEAPONS
                           and f"Weapon: {w.name}" not in self.world.forced_items
                           ]) - len(self.world.post_goal_weapons)
                    + len(self.world.checked_challenges)  # (post-story ones: after the goal, no checks)
                    + len(self.world.checked_quests))
        self.assertEqual(len(self.location_names()), expected)
        self.assertEqual(len(self.world.starting_characters), 6)

    def test_quest_prereqs_enforced(self) -> None:
        self.collect_all_but([])
        self.assertTrue(self.can_reach_location("Quest: Keeping the Village Peace"))


class TestStoryOnly(AoCTestBase):
    options = {"side_content": [], "lab_checks": False}

    def test_only_missions(self) -> None:
        self.assertEqual(len(self.location_names()), self.clears())


class TestStoryOnlyToggles(AoCTestBase):
    options = {"challenge_checks": False, "quest_checks": False, "lab_checks": False, "korok_checks": False,
               "chest_checks": False}

    def test_only_missions(self) -> None:
        self.assertEqual(len(self.location_names()), self.clears())
        self.assertEqual(self.world.options.side_content.value, set())


class TestWeaponToggle(AoCTestBase):
    options = {"weapon_checks": True, "challenge_checks": False}

    def test_side_content_from_toggles(self) -> None:
        self.assertEqual(self.world.options.side_content.value, {"Weapons", "Quests", "Korok Seeds", "Chests"})


class TestShuffledOrder(AoCTestBase):
    options = {"mission_order": "shuffle_all", "first_mission": "random_early", "mission_unlocks": "story_order"}

    def test_slots_cover_all_missions(self) -> None:
        self.assertEqual(sorted(self.world.slot_to_mission.values()), sorted(m.name for m in MISSIONS))

    def test_first_mission_is_early(self) -> None:  # first_mission random_early: slot 1 (Hyrule Field shuffled)
        self.assertLessEqual(next(m.chapter for m in MISSIONS if m.name == self.world.mission_order[0]), 2)


class TestVanillaFirstMission(AoCTestBase):
    options = {"mission_order": "shuffle_all", "first_mission": "vanilla"}

    def test_hyrule_field_stays_first(self) -> None:
        self.assertEqual(self.world.mission_order[0], "The Battle of Hyrule Field")


class TestHyruleFieldShuffled(AoCTestBase):
    """Hyrule Field shuffled (0.9.90, always but Challenges Only): a normal mission with real checks and (unless first) an unlock item."""
    options = {"mission_unlocks": "items", "first_mission": "random_any", "korok_checks": True, "chest_checks": True}

    def test_real_checks_and_unlock_item(self) -> None:
        from ..items import unlock_item
        hf = "The Battle of Hyrule Field"
        self.assertTrue(self.world.hf_shuffled)
        loc = self.world.get_location(f"Clear: {hf}")
        self.assertFalse(loc.locked)
        self.assertTrue(self.world.fill_slot_data()["hf_shuffled"])
        if hf != self.world.mission_order[0] and hf not in self.world.starting_unlocks:
            self.assertIn(unlock_item(hf), [i.name for i in self.multiworld.itempool])
            from BaseClasses import CollectionState
            state = CollectionState(self.multiworld)  # (events left out: they follow from the items)
            self.collect_all_but([unlock_item(hf)] + [i.name for i in self.multiworld.get_items() if i.code is None], state)
            state.sweep_for_advancements()
            self.assertFalse(self.multiworld.get_location(f"Clear: {hf}", self.player).can_reach(state))
            self.assertFalse(self.multiworld.get_location(f"Korok Seed: {hf} #1", self.player).can_reach(state))

    def test_hf_can_be_the_first_mission(self) -> None:
        firsts = set()
        for seed in range(40):
            self.world_setup(seed)
            firsts.add(self.world.mission_order[0])
        self.assertIn("The Battle of Hyrule Field", firsts)
        self.assertGreater(len(firsts), 3)


class TestSideGates(AoCTestBase):
    options = {**CLASSIC,
        "include_dlc": False,
        "side_content": ["Challenges", "Quests"],
        "challenge_logic": "by_level",
        "side_missions_per_unlock": 3,
        "mission_order": "shuffle_within_chapter",
    }

    def test_gates_present_and_achievable(self) -> None:
        required = self.world.slot_side_required
        self.assertEqual(required["The Battle of Hyrule Field"], 0)
        self.assertGreater(max(required.values()), 0)
        self.assertTrue(self.world.side_counted)
        self.assertLessEqual(next(m.chapter for m in MISSIONS if m.name == self.world.mission_order[0]), 2)
        # The main story needs only the four Champions besides clearing every mission in order.
        self.collect_champions()
        self.assertBeatable(True)


class TestVanillaParty(AoCTestBase):
    options = {**CLASSIC, "story_party": "vanilla", "starting_character_pool": ["Link"], "starting_character_count": 1,
               "first_mission": "vanilla"}

    def test_champion_mission_needs_champion(self) -> None:
        self.sweep()
        self.assertTrue(self.can_reach_location("Clear: Road to the Ancient Lab"))
        self.assertFalse(self.can_reach_location("Clear: Daruk, the Goron Hero"))
        self.collect_by_name(["Character: Daruk"])
        self.assertTrue(self.can_reach_location("Clear: Daruk, the Goron Hero"))


class TestShuffledVanillaParty(AoCTestBase):
    options = {"story_party": "vanilla", "mission_order": "shuffle_all", "starting_character_count": 1}

    def test_first_slot_playable(self) -> None:
        first = self.world.mission_order[0]
        self.assertTrue(self.can_reach_location(f"Clear: {first}"))


class TestChampionStartersFreeParty(AoCTestBase):
    options = {"starting_character_pool": ["Mipha", "Daruk", "Revali", "Urbosa"], "starting_character_count": 4,
               "side_content": []}

    def test_calamity_strikes_needs_a_hero_it_lets_you_pick(self) -> None:
        if "Calamity Strikes" in self.world.starting_unlocks:  # open from the start: a starter was added instead
            self.skipTest("Calamity Strikes is a starting unlock in this seed")
        if any(c not in ("Mipha", "Daruk", "Revali", "Urbosa") for c in self.world.starting_characters):
            self.skipTest("another opening mission added a starter Calamity Strikes lets you pick")
        self.assertIn("Calamity Strikes", self.world.party_needs)
        self.assertNotIn("Mipha", self.world.party_needs["Calamity Strikes"])
        self.assertTrue(self.world.characters_matter)
        from BaseClasses import CollectionState
        allowed = {f"Character: {c}" for c in self.world.party_needs["Calamity Strikes"]}
        state = CollectionState(self.multiworld)  # the four Champion starters only
        items = self.multiworld.itempool + [loc.item for loc in self.multiworld.get_locations() if loc.item]
        for item in items:
            if item.player == self.player and item.name not in allowed:
                state.collect(item, True)
        start = self.world.get_entrance("Start Calamity Strikes")
        self.assertFalse(start.access_rule(state))
        state.collect(self.world.create_item("Character: Link"), True)
        self.assertTrue(start.access_rule(state))


class TestGoals(AoCTestBase):
    options = {**CLASSIC, "goal": "story_and_side_missions", "goal_side_missions": 5, "side_content": ["Quests"], "include_dlc": False}

    def test_goal_needs_side_missions(self) -> None:
        self.assertEqual(self.world.goal_side_required, 5)
        self.assertTrue(self.world.side_counted)
        self.collect_champions()
        self.assertBeatable(True)


class TestAllCharactersGoal(AoCTestBase):
    options = {"goal": "story_and_all_characters", "side_content": []}

    def test_needs_every_character(self) -> None:
        self.assertBeatable(False)
        self.collect_all_but([])
        self.assertBeatable(True)


class TestFeaturesAndLocalFiller(AoCTestBase):
    options = {"locked_features": ["Shops", "Cooking"], "local_filler": True, "open_shops": False}

    def test_feature_items_in_pool(self) -> None:
        names = {i.name for i in self.multiworld.itempool if i.player == self.player}
        # pre_fill may already have placed it (front-loaded progression)
        names |= {loc.item.name for loc in self.multiworld.get_locations(self.player) if loc.item}
        self.assertIn("Feature: Shops", names)
        self.assertIn("Rupee Pouch", self.multiworld.worlds[self.player].options.local_items.value)

    def test_smithy_always_open(self) -> None:
        from ..data import LOCKABLE_FEATURES, SMITHY_QUEST
        self.assertNotIn("Smithy", LOCKABLE_FEATURES)
        self.assertNotIn(SMITHY_QUEST, self.world.checked_quests)


class TestPace(AoCTestBase):
    options = {"minimum_character_level": 10, "catch_up_levels": True}

    def test_level_settings_reach_the_client(self) -> None:
        pace = self.world.pace()
        self.assertEqual(pace, {"min_level": 10, "catch_up": True})
        self.assertEqual(self.world.fill_slot_data()["pace"], pace)


class TestFeaturedChallenge(AoCTestBase):
    options = {"featured_challenge": True}

    def test_priority_location_set(self) -> None:
        name = self.world.featured_challenge
        self.assertIsNotNone(name)
        self.assertIn(f"Challenge: {name}", self.world.options.priority_locations.value)


class TestSteadyRewards(AoCTestBase):
    options = {"side_content": ["Weapons", "Challenges", "Quests"]}

    def test_no_filler_on_story_clears_and_no_traps(self) -> None:
        from Fill import distribute_items_restrictive

        for seed in range(15):
            self.world_setup(seed)
            distribute_items_restrictive(self.multiworld)
            for name in self.world.mission_order[1:]:  # Hyrule Field: pre-cleared, holds a locked filler of yours
                if not self.world.clear_checked(name):
                    continue
                item = self.multiworld.get_location(f"Clear: {name}", self.player).item
                self.assertFalse(item.player == self.player and item.advancement is False and item.useful is False,
                                 f"seed {seed}: {name} holds filler {item.name}")
            for item in self.multiworld.itempool:
                self.assertFalse(item.trap)


class TestPacing(AoCTestBase):
    options = {**CLASSIC, "side_unlocks": "game_rules", "side_content": ["Weapons", "Challenges", "Quests"], "story_pacing": 100, "combo_upgrades": 1,
               "quest_reward_items": {}, "weapon_fusion": False, "seal_slot_upgrades": 0, "locked_features": []}
    # (fewer power items than early checks, so the spread is measurable)

    def test_power_items_spread_over_every_story_stage(self) -> None:
        from .. import pacing

        stages = pacing.candidate_locations(self.world)
        per_stage: dict[int, int] = {}
        for loc in self.multiworld.get_locations(self.player):
            if loc.address is not None and loc.item and loc.name in stages and stages[loc.name] <= 20:
                per_stage[stages[loc.name]] = per_stage.get(stages[loc.name], 0) + 1
        # (stage 20 may stay empty: with Calamity Strikes behind the four Champions, the fill keeps power items off it)
        self.assertGreaterEqual(len(per_stage), 19)
        # the last stage only has the final clear before the goal (what it opens comes after winning)
        early = [per_stage[st] for st in range(1, 20)]
        self.assertLessEqual(max(early) - min(early), 10)  # (the Champions must come before Calamity Strikes)


class TestUpgradesComplete(AoCTestBase):
    options = {"combo_upgrades": 5, "side_content": ["Challenges", "Quests"], "include_dlc": True}

    def test_every_hero_gets_every_combo_level(self) -> None:
        from collections import Counter
        placed = [loc.item for loc in self.multiworld.get_locations(self.player) if loc.item]  # incl. story pacing
        pool = Counter(i.name for i in self.multiworld.itempool + placed if i.player == self.player)
        pool.update(i.name for i in self.multiworld.precollected_items[self.player])
        for hero in self.world.characters:
            self.assertEqual(pool[f"Combo Upgrade: {hero}"], 5, hero)
        self.assertEqual(self.world.fill_slot_data()["combo_upgrades"], 5)


class TestUpgradesScaledWhenShort(AoCTestBase):
    options = {"combo_upgrades": 5, "side_content": [], "locked_features": ["Shops"], "starting_character_count": 4,
               "open_shops": False}

    def test_tight_pool_keeps_features_and_even_upgrades(self) -> None:
        from collections import Counter
        placed = [loc.item for loc in self.multiworld.get_locations(self.player) if loc.item]  # incl. story pacing
        pool = Counter(i.name for i in self.multiworld.itempool + placed if i.player == self.player)
        pool.update(i.name for i in self.multiworld.precollected_items[self.player])
        self.assertEqual(pool["Feature: Shops"], 1)
        combos = {pool[f"Combo Upgrade: {hero}"] for hero in self.world.characters}
        self.assertEqual(len(combos), 1)  # every hero the same
        self.assertEqual(self.world.fill_slot_data()["combo_upgrades"], combos.pop())


class TestBasicWeaponsUnchecked(AoCTestBase):
    options = {"side_content": ["Weapons"], "include_dlc": True, "weapon_check_logic": "after_character"}

    def test_no_basic_weapon_checks(self) -> None:
        from ..data_save import BASIC_WEAPONS
        from ..locations import weapon_location

        names = set(self.location_names())
        self.assertFalse({weapon_location(w) for w in BASIC_WEAPONS} & names)
        self.assertIn(weapon_location("Master Sword"), names)


class TestPostGoalExcluded(AoCTestBase):
    options = {"side_content": ["Weapons", "Challenges", "Quests"]}

    def test_post_goal_checks_hold_filler(self) -> None:
        from BaseClasses import LocationProgressType
        from worlds.AutoWorld import call_all
        call_all(self.multiworld, "pre_fill")
        state = self.multiworld.get_all_state(False)
        for name in self.world.post_goal_excluded:
            loc = self.multiworld.get_location(name, self.player)
            self.assertEqual(loc.progress_type, LocationProgressType.EXCLUDED)
            self.assertTrue(loc.can_reach(state))


class TestGoalExtrasExcludeNothing(AoCTestBase):
    options = {"side_content": ["Weapons", "Challenges"], "goal_challenges": 1, "final_mission_goal": False}

    def test_nothing_excluded(self) -> None:
        from worlds.AutoWorld import call_all
        call_all(self.multiworld, "pre_fill")
        # (a lab node whose condition mission comes after the goal is left out of progression, correctly)
        self.assertEqual([n for n in self.world.post_goal_excluded if not n.startswith("Lab: ")], [])


class TestPostStoryWeaponsNoChecks(AoCTestBase):
    options = {**CLASSIC, "side_content": ["Weapons"]}

    def test_no_check_behind_the_goal(self) -> None:
        from ..data import WEAPONS
        from ..locations import weapon_location
        names = set(self.location_names())
        unverified = {w.name for w in WEAPONS if not w.verified}
        self.assertTrue(self.world.post_goal_weapons)
        self.assertFalse({weapon_location(w) for w in unverified} & names)


class TestPostStoryWeaponsWithChallengeGoal(AoCTestBase):
    options = {"side_content": ["Weapons", "Challenges"], "goal_challenges": 1}

    def test_drops_stay_checks(self) -> None:
        self.assertEqual(self.world.post_goal_weapons, [])


class TestBonusChecks(AoCTestBase):
    options = {**CLASSIC, "side_content": []}

    def test_items_get_bonus_checks_on_story_clears(self) -> None:
        import json
        from ..client.session import Session
        from ..locations import bonus_location
        bonus = self.world.bonus_checks
        self.assertTrue(bonus)
        self.assertLessEqual(max(bonus.values()) - min(bonus.values()), 1)  # spread evenly
        self.assertFalse(self.world.get_location("Clear: The Battle of Hyrule Field").locked)  # (shuffled: a real check)
        # nothing beyond the starting heroes is handed out: every item has a check
        self.assertEqual(len(self.multiworld.precollected_items[self.player]), len(self.world.starting_characters))
        self.assertIn(self.world.mission_order[0], bonus)  # (Hyrule Field shuffled: slot 1 is a real mission too)
        mission = self.world.mission_order[1]
        self.collect_all_but([])
        self.assertTrue(self.can_reach_location(bonus_location(mission, 1)))
        session = Session(json.loads(json.dumps(self.world.fill_slot_data())))
        self.assertEqual(len(session.bonus_ids(mission)), bonus[mission])


class TestNoBonusWhenChecksSuffice(AoCTestBase):
    options = {"side_content": ["Weapons", "Challenges", "Quests"], "weapon_check_logic": "after_character"}

    def test_no_bonus(self) -> None:
        self.assertEqual(self.world.bonus_checks, {})


class TestShortGoalExcludesLaterSlots(AoCTestBase):
    options = {**CLASSIC, "side_content": ["Challenges"], "goal_story_missions": 10, "final_mission_goal": False}

    def test_slots_after_the_goal_hold_filler(self) -> None:
        from BaseClasses import LocationProgressType
        from ..locations import mission_location
        for mission in self.world.mission_order[10:]:  # slots past the goal's ten
            loc = self.multiworld.get_location(mission_location(mission), self.player)
            self.assertEqual(loc.progress_type, LocationProgressType.EXCLUDED, mission)
        first = self.multiworld.get_location(mission_location(self.world.mission_order[0]), self.player)
        self.assertNotEqual(first.progress_type, LocationProgressType.EXCLUDED)


class TestChallengeGoalKeepsPostStoryOpen(AoCTestBase):
    options = {"side_content": ["Challenges"], "goal_challenges": 5, "post_story_unlock": 20, "final_mission_goal": False}

    def test_story_can_finish_first(self) -> None:
        from BaseClasses import LocationProgressType
        from ..locations import mission_location
        last = self.world.mission_order[-1]
        loc = self.multiworld.get_location(mission_location(last), self.player)
        self.assertNotEqual(loc.progress_type, LocationProgressType.EXCLUDED)
        # any challenge can be one of the goal's five, so no challenge or story check is post-goal
        self.assertFalse([n for n in self.world.post_goal_excluded if n.startswith(("Clear: ", "Challenge: "))])


class TestCalamityRescues(AoCTestBase):
    """Since 0.9.72 Calamity Strikes and the rescues are shuffled with unlock items like any mission; Calamity
    Strikes still needs all four Champions (a Champion you don't have would be trapped after it)."""
    options = {"mission_unlocks": "items", "side_content": ["Challenges"], "side_unlocks": "game_rules"}

    def test_calamity_strikes_needs_the_champions(self) -> None:
        names = {i.name for i in self.multiworld.itempool} | {i.name for i in self.multiworld.precollected_items[self.player]}
        for name in ("Calamity Strikes", "Water and Fire", "Air and Lightning"):
            self.assertIn(f"Unlock: {name}", names)
        missing = [f"Character: {c}" for c in ("Mipha", "Daruk", "Revali", "Urbosa") if c not in self.world.starting_characters]
        if missing:
            self.collect_all_but(missing)
            self.assertFalse(self.can_reach_location("Clear: Calamity Strikes"))
        self.collect_all_but([])
        self.assertTrue(self.can_reach_location("Clear: Calamity Strikes"))

    def test_client_opens_calamity_strikes_with_its_unlock_and_the_champions(self) -> None:
        import json
        from ..client.session import Session
        session = Session(json.loads(json.dumps(self.world.fill_slot_data())))
        others = [c for c in session.all_characters if c not in ("Mipha", "Daruk", "Revali", "Urbosa")]
        session.unlocked_characters = set(others)
        session.mission_unlocks.add("Calamity Strikes")
        self.assertNotIn("Calamity Strikes", session.available_missions())
        session.unlocked_characters |= {"Mipha", "Daruk", "Revali", "Urbosa"}
        self.assertIn("Calamity Strikes", session.available_missions())
        session.cleared_missions.add("Calamity Strikes")
        self.assertNotIn("Water and Fire", session.available_missions())  # needs its own unlock now

    def test_trapped_champion_challenges_close_after_calamity_strikes(self) -> None:
        import json
        from ..client.session import Session
        from ..data_save import MISSION_RECORD_IDS
        session = Session(json.loads(json.dumps(self.world.fill_slot_data())))
        session.unlocked_characters = set(session.all_characters) - {"Mipha"}
        record = MISSION_RECORD_IDS["Escorting the Injured"][0]
        self.assertNotEqual(session.challenge_unlocks()[record], (record,))
        session.cleared_missions.add("Calamity Strikes")
        self.assertEqual(session.challenge_unlocks()[record], (record,))  # Mipha (its AI ally) isn't yours



class TestVanillaPostStory(AoCTestBase):
    """post_story_unlock 20 (vanilla): post-story content opens after a story-only goal, so it holds no checks."""
    options = {**CLASSIC, "post_story_unlock": 20, "side_content": ["Challenges", "Quests"]}

    def test_no_checks_after_the_goal(self) -> None:
        from ..world import _post_story_challenge
        self.assertTrue(self.world.post_goal_side)
        self.assertFalse(any(_post_story_challenge(c) for c in self.world.checked_challenges))
        self.assertFalse(any(_post_story_challenge(c) for c in self.world.challenge_open_at))


class TestStartOpenDefaults(AoCTestBase):
    """Sensor, stables, shops and the dye shop open from the start by default: their quests hold no checks."""

    def test_open_quests_hold_no_checks(self) -> None:
        open_quests = self.world.open_quests
        for quest in ("Needed: Researchers!", "Dyeing to Make Contact", "Wedding Worry", "Hot Meals in a Pot"):
            self.assertIn(quest, open_quests)
            self.assertNotIn(f"Quest: {quest}", self.location_names())
        self.assertNotIn("Quest: The Hope of All Hyrule", self.location_names())
        self.assertNotIn("Quest: The Hope of Hebra", self.location_names())
        data = self.world.fill_slot_data()
        self.assertIn("Needed: Researchers!", data["open_quests"])


class TestStartOpenOff(AoCTestBase):
    options = {"start_with_sheikah_sensor": False, "open_stables": False, "open_shops": False, "open_dye_shop": False,
               "region_hope_checks": True, "start_with_trackers": True, "hint_heroes": True, "hero_level_cap": True}

    def test_options_off(self) -> None:
        open_quests = self.world.open_quests
        self.assertNotIn("Needed: Researchers!", open_quests)
        self.assertNotIn("Dyeing to Make Contact", open_quests)
        self.assertIn("A Most Peculiar Korok", open_quests)
        self.assertTrue(self.world.pre_granted)
        self.assertNotIn("Quest: The Hope of All Hyrule", self.location_names())
        heroes = {f"Character: {c}" for c in self.world.characters if c not in self.world.starting_characters}
        self.assertTrue(heroes <= self.world.options.start_hints.value)
        self.assertEqual(self.world.fill_slot_data()["hero_level_cap"], 1)


class TestFinalMissionGoal(AoCTestBase):
    options = {"mission_unlocks": "items", "goal_story_missions": 6, "challenge_checks": False, "quest_checks": False}

    def test_future_of_hyrule_is_the_goal(self) -> None:
        names = {i.name for i in self.multiworld.itempool} | {i.name for i in self.multiworld.precollected_items[self.player]}
        self.assertNotIn("Unlock: The Future of Hyrule", names)
        self.assertEqual(self.world.mission_order[-1], "The Future of Hyrule")
        import json
        from ..client.session import Session
        session = Session(json.loads(json.dumps(self.world.fill_slot_data())))
        session.unlocked_characters = set(session.all_characters)
        others = [m for m in session.mission_ids if m != "The Future of Hyrule"]
        session.cleared_missions |= set(others[:4])
        self.assertFalse(session.mission_available("The Future of Hyrule"))
        session.cleared_missions.add(others[4])
        self.assertTrue(session.mission_available("The Future of Hyrule"))
        self.assertFalse(session.goal_complete)
        session.cleared_missions.add("The Future of Hyrule")
        self.assertTrue(session.goal_complete)


class TestDlcDefaults(AoCTestBase):
    """include_dlc is on by default (user, 2026-11-02): Guardian of Remembrance's 8 missions are story missions."""

    def test_dlc_story_counts_for_the_goal(self) -> None:
        from ..data_challenges import DLC_STORY_MISSIONS
        self.assertEqual(self.world.dlc_story, list(DLC_STORY_MISSIONS))
        self.assertFalse(set(DLC_STORY_MISSIONS) & set(self.world.goal_challenge_pool))
        self.assertFalse(set(DLC_STORY_MISSIONS) & set(self.world.challenge_open_at))  # never by side counts
        self.assertTrue(set(DLC_STORY_MISSIONS) <= self.world.checked_challenges)
        self.assertEqual(self.world.options.goal_story_missions.value, 20)  # any 20 of the 28 (default run review)
        self.collect_by_name([f"Character: {c}" for c in self.world.characters if c not in self.world.starting_characters]
                             + sorted({i.name for i in self.multiworld.get_items()
                                       if i.player == self.player and i.name.startswith("Unlock: ")}))
        self.assertBeatable(True)


class TestDlcStoryItems(AoCTestBase):
    options = {"mission_unlocks": "items"}

    def test_each_dlc_story_mission_has_an_unlock_item(self) -> None:
        from ..data_challenges import DLC_STORY_MISSIONS
        names = {i.name for i in self.multiworld.get_items() if i.player == self.player}
        self.assertTrue({f"Unlock: {m}" for m in DLC_STORY_MISSIONS} <= names)
        state = self.multiworld.get_all_state(False)
        state.prog_items[self.player]["Unlock: EX To Zelda's Side"] = 0
        self.assertFalse(self.world.get_location("Event: Challenge EX To Zelda's Side").can_reach(state))


class TestWeaponOwners(AoCTestBase):
    """Weapon kinds come in blocks of 10 per hero, starting at the hero's starter kind (game data): the claymores,
    Traveler's / Zora Spear and Traveler's / Soldier's Bow were filed under Link until 0.9.79 (user, 2026-11-03:
    the three claymores are King Rhoam's alone)."""

    def test_starter_blocks(self) -> None:
        from ..data import WEAPONS
        from ..data_save import HERO_STARTER_KIND, WEAPON_KINDS
        owner = {w.name: w.character for w in WEAPONS}
        for name in ("Soldier's Claymore", "Knight's Claymore", "Royal Claymore"):
            self.assertEqual(owner[name], "King Rhoam")
        # every weapon: its kinds sit in its hero's block (as in a 100% save, RESEARCH: Link 1-170 and the DLC flails
        # 351-353, Zelda 171-190 and the DLC Master Cycles 361-363, every other hero 10 from their starter kind)
        def hero_of(kind: int) -> str:
            if kind <= 170 or 351 <= kind <= 360:
                return "Link"
            if kind <= 190 or 361 <= kind <= 370:
                return "Zelda"
            return next(h for h, k in HERO_STARTER_KIND.items() if k <= kind < k + 10 and h not in ("Link", "Zelda"))
        for name, kinds in WEAPON_KINDS.items():
            if name in owner:
                self.assertEqual({hero_of(k) for k in kinds}, {owner[name]}, name)
        self.assertEqual(set(owner), set(WEAPON_KINDS) & set(owner))
