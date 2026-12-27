"""max_story_missions / max_challenge_missions (user, 2026-12-26): a random set of missions, the checks spread evenly over
them, goals lowered to the caps, everything left out closed in the game."""
import asyncio
import json
from types import SimpleNamespace

from ..client.ap_client import AoCContext
from ..client.session import Session
from ..data import FINAL_MISSION, MISSION_NAMES
from ..data_challenges import CHALLENGE_BY_NAME, DLC_STORY_MISSIONS
from ..data_quests import QUEST_BY_NAME
from ..data_save import MISSION_RECORD_IDS, QUEST_STATE_IDS
from ..data_chests import chest_location
from ..items import uncertain_check, unlock_item
from ..locations import korok_name
from .test_basic import AoCTestBase
from .test_progress_checks import _reaches_all


class CapBase(AoCTestBase):
    story: int = 0  # expected missions (0: no cap)
    challenges: int = 0

    def session(self) -> Session:
        return Session(json.loads(json.dumps(self.world.fill_slot_data())))

    def play_through(self) -> Session:
        """The client's side: every item in, play whatever it opens until nothing new does."""
        s = self.session()
        s.apply_received_item_names([i.name for i in self.multiworld.itempool]
                                    + [i.name for i in self.multiworld.precollected_items[self.player]])
        record = {ids[0]: n for n, ids in MISSION_RECORD_IDS.items()}
        while True:
            done = s.cleared_missions | s.challenges_done
            new = set(s.available_missions()) - done
            new |= {record[r] for r, needs in s.challenge_unlocks().items()
                    if r not in needs and all(record.get(n) in done for n in needs)
                    and record[r] in s.completion_names} - done
            if not new:
                return s
            for name in new:
                (s.cleared_missions if name in s.mission_ids else s.challenges_done).add(name)
                s.cleared_any.add(name)
                s.game_done.add(name)


class CapChecks(CapBase):
    """The checks every capped seed below shares."""

    def check_seed(self) -> None:
        w = self.world
        self.assertEqual(len(w.mission_order) + len(w.dlc_story), self.story)
        self.assertEqual(len(w.goal_challenge_pool), self.challenges)
        names = self.location_names()
        pool = {i.name for i in self.multiworld.itempool} | {
            i.name for i in self.multiworld.precollected_items[self.player]}
        for gone in w.left_out:
            self.assertNotIn(unlock_item(gone), pool)
            self.assertFalse([n for n in names if n.partition(": ")[2].partition(" (")[0].partition(" #")[0] == gone], gone)
        s = self.session()
        self.assertLessEqual(s.goal_story_missions, self.story)
        self.assertLessEqual(s.goal_challenges, self.challenges)
        self.assertEqual(_reaches_all(self), [])

    def check_client(self) -> None:
        s = self.play_through()
        self.assertTrue(s.goal_complete, s.goal_progress())
        self.assertFalse(s.left_out & (s.cleared_missions | s.challenges_done))
        self.assertEqual(s.cleared_missions | s.challenges_done,
                         set(self.world.mission_order) | set(self.world.active_challenges))
        unlocks = s.challenge_unlocks()
        for name in s.left_out & set(CHALLENGE_BY_NAME):
            record = MISSION_RECORD_IDS[name][0]
            if record in unlocks:
                self.assertEqual(unlocks[record], (record,), name)  # closed for good

    def check_spread(self) -> None:
        """Every kind of check holds the same share, up to the most each can hold (finds in the goal mission only open
        with the win, so they skip later rounds)."""
        w = self.world
        if w.extra_bonus_checks:
            finds = [f"Quest: {q}" for q in w.checked_quests] + [korok_name(s, i) for s, _, i in w.checked_koroks]
            finds += [chest_location(m, i) for m, i in w.checked_chests]
            counts = [w.extra_bonus_checks.get(n, 0) for n in finds]
            clears = [*w.bonus_checks.values(), *w.challenge_bonus_checks.values()]
            self.assertLessEqual(max(clears) - min(clears), 1)
            top = max([*counts, *clears])
            for name, n in zip(finds, counts):
                if name.split(": ", 1)[1].startswith(FINAL_MISSION):
                    continue
                self.assertGreaterEqual(n, min(top - 2, 10 if name.startswith("Quest: ") else 5), name)
        counts = [w.bonus_checks.get(m, 0) for m in w.mission_order if w.clear_checked(m)]
        counts += [w.challenge_bonus_checks.get(c, 0) for c in w.checked_challenges]
        self.assertLessEqual(max(counts) - min(counts), 1, counts)


class TestSmallSeed(CapChecks):
    options = {"max_story_missions": 6, "max_challenge_missions": 10, "goal_story_missions": 20, "goal_challenges": 50,
               "quest_checks": False, "korok_checks": False, "chest_checks": False, "lab_checks": False}
    story, challenges = 6, 10

    def test_seed(self) -> None:
        self.check_seed()
        self.assertEqual((self.session().goal_story_missions, self.session().goal_challenges), (6, 10))
        self.assertEqual(self.world.mission_order[-1], FINAL_MISSION)

    def test_client(self) -> None:
        self.check_client()

    def test_even_spread(self) -> None:
        self.check_spread()
        self.assertGreater(max(self.world.challenge_bonus_checks.values()), 5)  # (challenges hold their full share)


class TestDefaultChecksCapped(CapChecks):
    options = {"max_story_missions": 10, "max_challenge_missions": 20, "weapon_checks": True, "region_hope_checks": True,
               "material_checks": True, "hero_level_checks": True, "weapon_level_checks": True}
    story, challenges = 10, 20

    def test_seed(self) -> None:
        self.check_seed()
        self.assertFalse([n for n in self.location_names() if n.startswith("Quest: The Hope of")])

    def test_client(self) -> None:
        self.check_client()

    def test_uncertain_checks_hold_no_progression(self) -> None:
        item = next(i for i in self.multiworld.itempool if i.advancement)
        for loc in self.multiworld.get_locations(self.player):
            if loc.address is not None and uncertain_check(loc.name):
                self.assertFalse(loc.item_rule(item), loc.name)


class TestStoryOrderCapped(CapChecks):
    options = {"max_story_missions": 7, "max_challenge_missions": 5, "mission_unlocks": "story_order",
               "mission_order": "vanilla", "first_mission": "vanilla", "sheikah_runes": "vanilla",
               "challenge_unlock_order": "vanilla", "quest_unlock_order": "vanilla", "side_missions_per_unlock": 2}
    story, challenges = 7, 5

    def test_seed(self) -> None:
        self.check_seed()
        self.assertTrue({"The Battle of Hyrule Field", "Road to the Ancient Lab"} <= set(self.world.mission_order))
        base = [m for m in self.world.story_chain if m in MISSION_NAMES]
        self.assertEqual(base, sorted(base, key=list(MISSION_NAMES).index))

    def test_client(self) -> None:
        self.check_client()


class TestNoFinalMission(CapChecks):
    options = {"max_story_missions": 5, "max_challenge_missions": 0, "final_mission_goal": False, "include_dlc": False,
               "quest_checks": True}
    story, challenges = 5, 0

    def test_seed(self) -> None:
        self.check_seed()

    def test_client(self) -> None:
        self.check_client()


class TestQuestLimit(CapChecks):
    """max_map_quests, and extra checks behind quests, Korok seeds and chests when the items don't fit."""
    options = {"max_story_missions": 5, "max_challenge_missions": 5, "max_map_quests": 12, "goal_quests": 40,
               "lab_checks": False}
    story, challenges = 5, 5

    def quests(self) -> set[str]:
        return {q for q in self.world.active_quests if q not in self.world.open_quests}

    def test_seed(self) -> None:
        self.check_seed()
        self.assertEqual(len(self.quests()), 12)
        self.assertEqual(self.session().goal_quests, 12)
        self.assertFalse([n for n in self.location_names() if n.startswith("Quest: ")
                          and n[7:].partition(" (Bonus")[0] not in self.quests()])

    def test_every_kind_holds_a_share(self) -> None:
        self.check_spread()
        kinds = {n.partition(": ")[0] for n in self.world.extra_bonus_checks}
        self.assertEqual(kinds, {"Quest", "Korok Seed", "Treasure Chest"})

    def test_extra_checks_need_what_the_plain_one_needs(self) -> None:
        for name, n in self.world.extra_bonus_checks.items():
            plain = self.world.get_location(name)
            for k in range(1, n + 1):
                self.assertIs(self.world.get_location(f"{name} (Bonus {k})").access_rule, plain.access_rule)

    def test_client_closes_left_out_quests(self) -> None:
        s = self.session()
        states, rows = s.quest_states(), s.quest_rows()
        services = set(self.world.item_quests) | set(self.world.unlock_quests)
        gone = s.left_out_quests - services
        self.assertGreater(len(gone), 200)
        for q in gone:
            self.assertEqual(states[q], -1, q)
            self.assertEqual(rows[q][1], (QUEST_STATE_IDS[q],), q)

    def test_client_sends_the_extra_checks(self) -> None:
        async def send(kind: str, key: str, source: str, collected: bool) -> set[int]:
            s, sent = self.session(), set()
            plain = self.world.location_name_to_id[source if key != "quest" else f"Quest: {source}"]
            extra = s.bonus_ids(source)
            self.assertTrue(extra)

            async def check(ids):
                sent.update(ids)

            async def nothing():
                pass

            if collected:
                s.done[key].add(source)
            ctx = SimpleNamespace(session=s, missing_locations=extra | (set() if collected else {plain}),
                                  locations_checked=set(), check_locations=check, _push_state=nothing,
                                  _no_check_noted=set(), _audit=lambda _: None)
            await AoCContext._on_game_message(ctx, {"type": kind, key: source})
            self.assertEqual(sent, extra | (set() if collected else {plain}))
            return sent

        first = {}
        for n in self.world.extra_bonus_checks:
            first.setdefault(n.partition(": ")[0], n)
        for collected in (False, True):
            asyncio.run(send("quest_completed", "quest", first["Quest"][7:], collected))
            asyncio.run(send("korok_found", "korok", first["Korok Seed"], collected))
            asyncio.run(send("chest_opened", "chest", first["Treasure Chest"], collected))


class TestSmallSeedWithPacing(CapBase):
    """(random seed 24007: story pacing left no room for the heroes)"""
    options = {"max_story_missions": 14, "max_challenge_missions": 30, "mission_unlocks": "story_order", "include_dlc": False,
               "final_mission_goal": False, "side_content": ["Weapons", "Quests"], "story_pacing": 50, "max_heroes": 6,
               "starting_character_count": 1, "side_check_density": 50, "sheikah_runes": "start_with_all"}

    def test_room_stays_for_progression(self) -> None:
        from .. import pacing
        for step in (pacing.ensure_room, pacing.front_load):
            step(self.world)
        need = sum(i.advancement for i in self.multiworld.itempool)
        firm = [loc for loc in self.multiworld.get_unfilled_locations(self.player)
                if loc.address is not None and not uncertain_check(loc.name)]
        self.assertGreaterEqual(len(firm), need)


class TestQuestLimitAlone(CapBase):
    """Only the quests limited, in the game's own orders: a picked quest brings the ones it needs."""
    options = {"max_map_quests": 30, "challenge_unlock_order": "vanilla", "quest_unlock_order": "vanilla"}

    def test_seed(self) -> None:
        w = self.world
        self.assertTrue(w.quests_capped and not w.capped)
        kept = {q for q in w.active_quests if q not in w.open_quests and not q.startswith("The Hope of ")}
        self.assertLessEqual(len(kept), 30)
        self.assertGreater(len(kept), 20)
        for q in kept:
            self.assertFalse(set(QUEST_BY_NAME[q].quest_prereqs) & set(w.left_out_quests), q)
        self.assertEqual(_reaches_all(self), [])


class TestQuestLimitOldSideUnlocks(CapBase):
    options = {"max_map_quests": 15, "side_unlocks": "game_rules"}

    def test_seed(self) -> None:
        self.assertEqual(self.world.challenge_quests, {})
        self.assertEqual(_reaches_all(self), [])


class TestChallengesOnlyDefault(CapBase):
    """(the default 194 is no limit, although Challenges Only has 202 missions)"""
    options = {"game_mode": "challenges_only"}

    def test_no_limit(self) -> None:
        self.assertFalse(self.world.any_cap)


class TestStoryOrderNoSideContent(CapChecks):
    """(random seed 20001: the chain held Expansion Pass missions such a seed doesn't have)"""
    options = {"max_story_missions": 12, "max_challenge_missions": 0, "mission_unlocks": "story_order",
               "challenge_checks": False, "quest_checks": False, "korok_checks": False, "chest_checks": False}
    story, challenges = 12, 0

    def test_seed(self) -> None:
        self.check_seed()
        self.assertEqual(self.world.dlc_story, [])

    def test_client(self) -> None:
        self.check_client()


class TestStoryOnlyCapped(CapChecks):
    options = {"game_mode": "story_only", "max_story_missions": 8, "goal_story_missions": 28}
    story, challenges = 8, 0

    def test_seed(self) -> None:
        self.check_seed()
        self.assertFalse(self.world.challenges_capped)

    def test_client(self) -> None:
        self.check_client()


class TestChallengesOnlyCapped(CapBase):
    options = {"game_mode": "challenges_only", "max_challenge_missions": 15, "challenge_unlock_order": "items",
               "max_story_missions": 4}

    def test_seed_and_client(self) -> None:
        self.assertEqual(len(self.world.active_challenges), 15)
        self.assertFalse(self.world.story_capped)
        self.assertEqual(_reaches_all(self), [])
        s = self.play_through()
        self.assertEqual(s.goal_challenges, 15)
        self.assertTrue(s.goal_complete)


class TestHopeIgnoresCaps(CapBase):
    options = {"goal_hope_of_all_hyrule": True, "max_story_missions": 5, "max_challenge_missions": 5,
               "max_map_quests": 5}

    def test_no_caps(self) -> None:
        self.assertFalse(self.world.any_cap)
        self.assertEqual(self.world.left_out + self.world.left_out_quests, [])


class TestNoCapsByDefault(CapBase):
    def test_everything_stays(self) -> None:
        w = self.world
        self.assertFalse(w.any_cap)
        self.assertEqual(w.extra_bonus_checks, {})
        self.assertEqual(len(w.mission_order) + len(w.dlc_story), len(MISSION_NAMES) + len(DLC_STORY_MISSIONS))
        self.assertEqual(self.session().left_out, set())
