from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

from BaseClasses import Tutorial
from Options import OptionError
from worlds.AutoWorld import WebWorld, World

from . import items, locations, pacing, regions, rules
from .data import (
    NOT_IN_GAME_WEAPONS,
    FINAL_MISSION,
    ALL_CHARACTERS,
    BASE_CHARACTERS,
    DLC_CHARACTERS,
    BOSS_CHALLENGES,
    FILLER_ITEMS,
    FEATURES,
    GLOBAL_UPGRADES,
    GAME_NAME,
    MISSION_PARTY,
    MISSION_SUPPORT,
    MISSION_NAMES,
    MISSIONS,
    ITEM_RUNES,
    MISSION_RUNES,
    MOD_ITEM_RUNES,
    APPLES,
    RODS,
    RUNES,
    WEAPONS,
)
from .data_challenges import (BEAST_BATTLES, CALAMITY, CHALLENGE_BY_NAME, CHALLENGE_QUEST_PREREQS, CHALLENGES,
                              DLC_STORY_MISSIONS)
from .data_quests import QUEST_BY_NAME, QUESTS, UNUSED_QUESTS
from .data_quest_unlocks import GAME_QUEST_PREREQS
from .data_lab import (FUTURE_OF_HYRULE, LAB_ATTACK, LAB_ITEM_COPIES, LAB_MISSION_CONDITION, LAB_NODES, LAB_WEAPON_CONDITION,
                       LAB_WEAPON_ITEMS)
from .data_rewards import (EX_ABILITY_QUESTS, ability_hero, MASTER_CHEF_ITEM, MASTER_CHEF_QUEST, ROYAL_GIFTS, RESEARCH_REWARDS, ALL_GROUPS, SPLIT_INTO, DYE_SHOP_QUEST, FEATURE_CHALLENGES, OPEN_SERVICE_QUESTS, REWARD_GROUPS, canonical,
                           reward_quest_count)
from .data_chests import DLC_CHESTS, chest_location
from . import data_progress as progress
from .data_save import BASIC_WEAPONS
from .options import (
    AgeOfCalamityOptions, ChallengeUnlockOrder, EnemyRandomizer, FirstMission, GameMode, QuestUnlockOrder, Goal, MissionOrder, MissionRewards, MissionUnlocks, SheikahRunes, SideContent, SideUnlocks, StoryParty, option_groups,
    WeaponCheckLogic, presets,
)

CHAINED_MISSIONS = ("Calamity Strikes", "Water and Fire", "Air and Lightning")  # never the first mission
WORLD_VERSION = "0.9.105"  # (in slot data; keep equal to archipelago.json: test_logic_match checks it)

# side_unlocks random: side content open from the start (at least this many challenges and quests each, when there
# are that many) and how many more open after each completion.
RANDOM_SIDE_START = 10
RANDOM_SIDE_MIN_EACH = 3
RANDOM_SIDE_STEP = (2, 4)
CHALLENGES_ONLY_STEP = (3, 8)  # Challenges Only: each clear opens 3-8 more (user, 2026-11-02)
CHALLENGES_ONLY_LEAST = 10  # Challenges Only with max_challenge_missions: never fewer
CAPPED_CHALLENGE_START = 3  # max_*_missions: challenges open from the start; each completion opens 1-3 more
CHALLENGES_ONLY_GOAL = 50  # Challenges Only with goal_challenges 0
CHALLENGES_ONLY_ITEM_START = 12  # Challenges Only with challenge unlock items: challenges unlocked from the start
COMPLETIONS = rules.COMPLETIONS  # state counter of completion events (kept by collect/remove)


def _post_story_challenge(name: str, _seen: frozenset = frozenset()) -> bool:
    """The game opens it only after the final story mission: its vanilla unlock row needs that mission, or a challenge
    that does (at any depth)."""
    import struct
    from .data_save import MISSION_RECORD_IDS, VANILLA_CHALLENGE_UNLOCK
    row = VANILLA_CHALLENGE_UNLOCK.get(MISSION_RECORD_IDS[name][0])
    if not row:
        return False
    final = MISSION_RECORD_IDS[MISSIONS[-1].name]
    needs = [r for r in struct.unpack_from("<5H", bytes.fromhex(row)) if r]
    if any(r in final for r in needs):
        return True
    names = {r: n for n, ids in MISSION_RECORD_IDS.items() for r in ids}
    return any(names.get(r) in CHALLENGE_BY_NAME and names[r] not in _seen
               and _post_story_challenge(names[r], _seen | {name}) for r in needs)



# EX Alerts that need a sighting (a monster the game picks when the alert appears): never checks (see generate_early).
SIGHTING_ALERTS = frozenset(c.name for c in CHALLENGES if c.name.startswith("EX Alert:")) - {"EX Alert: Forgotten Temple"}

class AgeOfCalamityWebWorld(WebWorld):
    game = GAME_NAME
    theme = "grassFlowers"
    option_groups = option_groups
    options_presets = presets
    setup_en = Tutorial(
        "Multiworld Setup Guide",
        "A guide to setting up Hyrule Warriors Age of Calamity for Archipelago.",
        "English",
        "setup_en.md",
        "setup/en",
        ["Archipelago community"],
    )
    tutorials = [setup_en]


class AgeOfCalamityWorld(World):
    """
    Hyrule Warriors Age of Calamity is a hack-and-slash prequel to Breath of the Wild. Clear all
    twenty main story missions; heroes, upgrades, weapons and rewards are shuffled across the multiworld.
    """

    game = GAME_NAME
    web = AgeOfCalamityWebWorld()
    topology_present = False

    options_dataclass = AgeOfCalamityOptions
    options: AgeOfCalamityOptions

    item_name_to_id = items.ITEM_NAME_TO_ID
    location_name_to_id = locations.LOCATION_NAME_TO_ID

    item_name_groups = {
        "Characters": {items.character_item(c) for c in ALL_CHARACTERS},
        "Weapons": {items.weapon_item(w.name) for w in WEAPONS},
        "Features": {f"Feature: {f}" for f in FEATURES},
        "Runes": {items.rune_item(r) for r in RUNES},
        "Rods": set(RODS),
        "Healing": {APPLES},
        "Mission Unlocks": {items.unlock_item(m) for m in [*MISSION_NAMES, *DLC_STORY_MISSIONS]},
        "Quest Rewards": {g.item for g in REWARD_GROUPS},
        **{
            f"{family}s": {items.upgrade_item(family, c) for c in ALL_CHARACTERS}
            for family in items.UPGRADE_FAMILIES
        },
    }
    location_name_groups = {
        "Missions": {locations.mission_location(m.name) for m in MISSIONS},
        "Weapon Pickups": {locations.weapon_location(w.name) for w in WEAPONS},
        "Challenges": {locations.challenge_location(c.name) for c in CHALLENGES},
        "Quests": {locations.quest_location(q.name) for q in QUESTS},
        "Korok Seeds": {locations.korok_name(s, i) for s, _, i in locations.KOROKS},
        "Treasure Chests": {chest_location(m, i) for m, i in locations.CHESTS},
        **{
            f"Chapter {c}": {locations.mission_location(m.name) for m in MISSIONS if m.chapter == c}
            for c in range(1, 8)
        },
    }

    # Filled in generate_early.
    # max_story_missions / max_challenge_missions: missions the seed leaves out (closed in game)
    left_out: list[str]
    story_capped: bool = False
    challenges_capped: bool = False
    quests_capped: bool = False
    left_out_quests: list[str] = []
    extra_bonus_checks: dict[str, int] = {}  # quest / Korok / chest check -> extra checks sent with it
    characters: list[str]
    starting_characters: list[str]
    characters_matter: bool
    mission_order: list[str]
    slot_to_mission: dict[str, str]
    slot_prerequisites: dict[str, tuple[str, ...]]
    active_challenges: list[str]
    active_quests: list[str]
    checked_challenges: set[str]
    checked_quests: set[str]
    checked_koroks: list[tuple[str, str, int]]
    checked_chests: list[tuple[str, int]]
    checked_hero_levels: list[tuple[str, int]]  # 0.9.90 progress checks (data_progress)
    checked_weapon_levels: list[tuple[str, int]]
    checked_gathered: list[tuple[str, int]]
    checked_defeated: list[tuple[str, int]]
    gather_counts: dict[str, int]  # location name -> total needed
    checked_weapons: list[str]
    active_weapons: list[str]
    side_counted: list[str]
    goal_side_required: int
    post_goal_weapons: list[str]
    bonus_checks: dict[str, int]
    challenge_bonus_checks: dict[str, int] = {}
    difficulty_levels: int = 0  # per-difficulty checks: Normal (1) .. Very Hard (3)
    boss_goal: bool
    featured_challenge: str | None
    mission_party: dict[str, tuple[str, ...]]
    party_needs: dict[str, list[str]]
    starting_unlocks: list[str]
    hf_shuffled: bool = False  # 0.9.90: Hyrule Field shuffled (all modes but Challenges Only)
    slot_side_required: dict[str, int]
    reward_copies: dict[str, int]
    item_quests: dict[str, str]
    unlock_quests: dict[str, str]
    group_copies: dict[str, int]
    fairy_locked: bool
    goal_challenge_pool: list[str]
    reward_progression: set[str]
    side_random: bool  # challenges and/or quests open by completion count
    challenge_random: bool = False
    quest_random: bool = False
    completion_events: list[str]
    challenge_open_at: dict[str, int]
    quest_open_at: dict[str, int]
    _completion_set: frozenset[str] = frozenset()
    ut_data: dict[str, Any] | None = None  # Universal Tracker: this slot's slot_data, to rebuild the same seed

    # Universal Tracker regenerates the seed from slot_data alone (no YAML needed)
    ut_can_gen_without_yaml = True

    @staticmethod
    def interpret_slot_data(slot_data: dict[str, Any]) -> dict[str, Any]:
        return slot_data

    def _restore_ut_options(self) -> None:
        """Universal Tracker: the seed's own option values (slot_data "ut_options", 0.9.73+)."""
        for name, value in (self.ut_data or {}).get("ut_options", {}).items():
            current = getattr(self.options, name, None)
            if current is None:
                continue
            kind = type(current)
            try:
                setattr(self.options, name, kind.from_any(value))
            except Exception:
                # A seed from an older version may hold a value this version no longer accepts (0.9.9x seeds sent
                # goal_side_missions 0, now range_start 1): clamp numbers into range, else keep the default, so
                # the tracker still rebuilds the seed's logic.
                lo, hi = getattr(kind, "range_start", None), getattr(kind, "range_end", None)
                if lo is not None and isinstance(value, (int, float)) and not isinstance(value, bool):
                    setattr(self.options, name, kind(min(max(int(value), lo), hi)))

    def generate_early(self) -> None:
        passthrough = getattr(self.multiworld, "re_gen_passthrough", None) or {}
        self.ut_data = passthrough.get(self.game)
        ut = self.ut_data
        if ut:
            self._restore_ut_options()
        options = self.options
        # 0.9.87-0.9.88 forced start_with_all (the game gave runes out with clears); 0.9.89: the rune mod (client/
        # rune_mod.py, installed by the client) makes runes follow the client, so the option is back (user, 2026-11-15).
        self.item_runes = list(MOD_ITEM_RUNES)
        if ut:
            self.item_runes = list(ut.get("rune_items", ITEM_RUNES))
        if options.side_content.value == SideContent.default:  # the toggles decide unless the old list form was set
            options.side_content.value = {k for k, on in (("Weapons", options.weapon_checks), ("Challenges", options.challenge_checks),
                                                          ("Quests", options.quest_checks), ("Korok Seeds", options.korok_checks),
                                                          ("Chests", options.chest_checks)) if on}
        dlc = bool(options.include_dlc)
        self.characters = list(ALL_CHARACTERS if dlc else BASE_CHARACTERS)
        # max_heroes (user, 2026-12-03): Link and random heroes up to the cap; the rest leave the seed (their items, upgrades,
        # level checks, weapons, and the challenges / quests that need them). A Champion can be left out: the client keeps the
        # game from closing missions for want of one (2026-12-27).
        self.game_mode = options.game_mode.value
        if options.goal_hope_of_all_hyrule and self.game_mode == GameMode.option_challenges_only:
            # (Challenges Only keeps every map quest closed, so the map can never reach 100%.)
            logging.warning("%s: goal_hope_of_all_hyrule can't be reached in challenges_only: turned off.", self.player_name)
            options.goal_hope_of_all_hyrule.value = 0
        cap = options.max_heroes.value
        if cap < len(self.characters) and options.goal_hope_of_all_hyrule:
            # (user, 2026-12-03: the 100% map needs every challenge, some only left-out heroes can play: keep them all)
            logging.warning("%s: goal_hope_of_all_hyrule needs every hero: max_heroes %d ignored.", self.player_name, cap)
        elif cap < len(self.characters):
            keep = {"Link", *self.random.sample([c for c in self.characters if c != "Link"], cap - 1)}
            self.characters = [c for c in self.characters if c in keep]
        if ut and "all_characters" in ut:
            self.characters = list(ut["all_characters"])
        self.excluded_heroes = [c for c in (ALL_CHARACTERS if dlc else BASE_CHARACTERS) if c not in self.characters]
        if self.excluded_heroes and options.story_party == StoryParty.option_vanilla:
            logging.warning("%s: story_party vanilla can't force heroes the seed leaves out (max_heroes): using free.",
                            self.player_name)
            options.story_party.value = StoryParty.option_free
        self.left_out, self.story_capped, self.challenges_capped = [], False, False
        self.left_out_quests, self.quests_capped, self.extra_bonus_checks = [], False, {}
        limits = (options.max_story_missions, options.max_challenge_missions, options.max_map_quests)
        if options.goal_hope_of_all_hyrule and any(o.value < o.range_end for o in limits):
            logging.warning("%s: goal_hope_of_all_hyrule needs every mission and quest: max_story_missions, "
                            "max_challenge_missions and max_map_quests ignored.", self.player_name)
            for o in limits:
                o.value = o.range_end
        if self.game_mode == GameMode.option_standard and options.max_map_quests.value < sum(
                (bool(options.include_dlc) or not q.is_ex) and q.name not in UNUSED_QUESTS and
                not q.name.startswith("The Hope of ") for q in QUESTS):
            # The game opens some challenges by quests, which may not be in the seed: challenges open by completions
            if options.side_unlocks == SideUnlocks.option_game_rules:
                options.side_unlocks.value = SideUnlocks.option_shuffled
                options.challenge_unlock_order.value = ChallengeUnlockOrder.option_vanilla
                options.quest_unlock_order.value = QuestUnlockOrder.option_vanilla
            if options.challenge_unlock_order == ChallengeUnlockOrder.option_vanilla:
                logging.warning("%s: max_map_quests uses challenge_unlock_order randomized: the game opens some "
                                "challenges by quests.", self.player_name)
                options.challenge_unlock_order.value = ChallengeUnlockOrder.option_randomized
        if options.goal_all_heroes and options.goal == Goal.option_story:
            options.goal.value = Goal.option_story_and_all_characters
        self._apply_game_mode()

        pool = sorted(c for c in options.starting_character_pool.value if c in self.characters)
        count = options.starting_character_count.value
        if not pool:  # (empty pool, or max_heroes / include_dlc left out all of it: start from the seed's heroes -
            # user 2026-12-04: an error here stopped the whole multiworld)
            logging.warning("%s: no starting_character_pool hero is in the seed: any of its heroes.", self.player_name)
            pool = sorted(self.characters)
        if count > len(pool):
            logging.warning("%s: only %d starting characters are available, not %d.", self.player_name, len(pool), count)
            count = len(pool)
        self.starting_characters = self.random.sample(pool, count)
        if ut:
            self.starting_characters = list(ut["starting_characters"])

        # Story slots keep the vanilla unlock structure; mission order decides which mission sits in each slot.
        slots = [m.name for m in MISSIONS]
        assigned = list(slots)
        unlock_items = options.mission_unlocks == MissionUnlocks.option_items
        # 0.9.90 (user, 2026-11-19): the game mod stops the forced opening, so The Battle of
        # Hyrule Field is a normal mission (any slot, unlock item, real checks); `lo` = the first slot that shuffles.
        # Challenges Only keeps it pre-cleared (its one story mission, never played).
        self.hf_shuffled = self.game_mode != GameMode.option_challenges_only  # (always; no option, user 2026-11-19)
        if ut:
            self.hf_shuffled = bool(ut.get("hf_shuffled", False))
        lo = 0 if self.hf_shuffled else 1
        if unlock_items:
            if options.mission_order != MissionOrder.option_vanilla:
                logging.warning("%s: mission_unlocks: items ignores mission_order.", self.player_name)
        elif options.mission_order == MissionOrder.option_shuffle_all:
            rest = assigned[lo:]
            self.random.shuffle(rest)
            assigned[lo:] = rest
        elif options.mission_order == MissionOrder.option_shuffle_within_chapter:
            for chapter in {m.chapter for m in MISSIONS}:
                idx = [i for i, m in enumerate(MISSIONS) if m.chapter == chapter and i >= lo]
                names = [assigned[i] for i in idx]
                self.random.shuffle(names)
                for i, n in zip(idx, names):
                    assigned[i] = n
        # In Challenges Only (and seeds before 0.9.90) slot 1 stays The Battle of Hyrule Field, cleared in the starter save (the game
        # replays its opening until it is cleared) and first_mission picks the mission of slot 2; with it, first_mission
        # picks slot 1's. Either way that is the first one you play (with unlock items: one of your starting unlocks).
        pick = MISSIONS[lo].name

        if options.first_mission != FirstMission.option_vanilla:
            any_mission = options.first_mission == FirstMission.option_random_any
            # (never The Future of Hyrule: the final-mission rule moved it to the end and put the last slot's mission
            # first: the fill failed, option fuzz 2026-11-02)
            pick = self.random.choice([m.name for m in MISSIONS[lo:]
                                       if (any_mission or m.chapter <= 2) and m.name not in CHAINED_MISSIONS
                                       and m.name != FINAL_MISSION and not self._needs_rune(m.name)])
            i = assigned.index(pick)
            assigned[lo], assigned[i] = assigned[i], assigned[lo]
        # (0.9.66-0.9.71 pinned Calamity Strikes and the rescues to their story slots. The user saw no Champion trap
        # once all four were received, so since 0.9.72 they are shuffled like any mission and have unlock items.)
        if options.final_mission_goal:  # the goal mission sits in the last story slot (and is never the first)
            i = assigned.index(FINAL_MISSION)
            assigned[i], assigned[-1] = assigned[-1], assigned[i]
        self._keep_rune_missions_playable(assigned, lo, in_order=not unlock_items)
        if ut:
            assigned = [ut["mission_slots"].get(s, m) for s, m in zip(slots, assigned)]  # (max_story_missions: fewer slots)
        self.slot_to_mission = dict(zip(slots, assigned))
        self.slot_prerequisites = {m.name: m.prerequisites for m in MISSIONS}
        self.mission_order = assigned
        self.story_chain: list[str] = []
        self._pick_story(pick, lo, ut)
        if self.story_capped:
            self._plan_capped_story(pick, unlock_items, ut)
        elif self.game_mode == GameMode.option_story_only and not unlock_items:  # (with items: as Standard's story)
            self._plan_story_chain(pick)
        elif self.game_mode == GameMode.option_challenges_only:  # no story but the pre-cleared first mission
            first = MISSIONS[0].name
            self.slot_to_mission, self.slot_prerequisites, self.mission_order = {first: first}, {first: ()}, [first]
            pick = first
        # With unlock items the story has no order: the player starts with a few unlocks for early missions.
        early = [m.name for m in MISSIONS[lo:] if m.chapter <= 2 and m.name != pick and m.name not in self.left_out]
        want = options.starting_mission_unlocks.value
        if want == 1 and unlock_items and options.story_party == StoryParty.option_vanilla:
            # Fixed parties leave a single starting mission (one check) to begin the fill from: about 4 in 5 such seeds
            # failed to generate (option fuzz 2026-11-02). A second starting unlock always worked.
            logging.warning("%s: story_party vanilla with one starting mission unlock: using 2.", self.player_name)
            want = 2
        if self.story_capped and len(early) < want - 1:  # too few early ones picked
            early += [m for m in self.mission_order if m not in early and m not in (pick, FINAL_MISSION)
                      and m not in CHAINED_MISSIONS and not self._needs_rune(m)]
        count = min(want, len(early) + 1) if unlock_items else 0
        self.starting_unlocks = ([pick] + self.random.sample(early, count - 1)) if count else []
        if ut:
            self.starting_unlocks = list(ut.get("starting_unlocks", self.starting_unlocks))

        # Missions open before any check is reachable: the first two slots, or the first one plus the starting unlocks.
        playable_first = ([self.mission_order[0], *self.starting_unlocks] if unlock_items
                          else self.mission_order[:2 - lo])
        vanilla_party = options.story_party == StoryParty.option_vanilla
        self.mission_party = dict(MISSION_PARTY) if vanilla_party else {}
        if vanilla_party:
            # The missions open from the start must be playable from the start: before them the only reachable
            # check is slot 1, so a hero they need would have nowhere to go (this made ~15% of such seeds fail).
            for mission in playable_first:
                for needed in self.mission_party.get(mission, ()):
                    if needed not in self.starting_characters:
                        self.starting_characters.append(needed)
        # A story mission plays its support heroes as AI allies and won't let you pick them, so with a free party it
        # needs one other hero. Missions open from the start get one as a starter; later missions require one in logic.
        self.party_needs = {}
        if not vanilla_party:
            for mission in self.mission_order:
                allowed = [c for c in self.characters if c not in MISSION_SUPPORT.get(mission, ())]
                if any(c in allowed for c in self.starting_characters):
                    continue
                if mission in playable_first:
                    self.starting_characters.append(self.random.choice([c for c in pool if c in allowed] or allowed))
                else:
                    self.party_needs[mission] = allowed
        if ut:
            self.party_needs = {m: list(c) for m, c in ut["mission_party_any"].items()}

        if options.sheikah_runes == SheikahRunes.option_shuffled and options.hint_runes:  # free hints from the start
            options.start_hints.value |= {items.rune_item(r) for r in self.item_runes}
        side = options.side_content.value
        boss_goal = False  # the boss rush goal was removed (user, 2026-11-02); old seeds still finish in the client
        self.boss_goal = boss_goal
        self.characters_matter = bool(side) or vanilla_party or options.goal == Goal.option_story_and_all_characters
        self.characters_matter |= bool(self.party_needs)
        self.characters_matter = True  # 0.9.66: heroes are always progression
        if options.local_filler:
            options.local_items.value |= set(FILLER_ITEMS)
        density = options.side_check_density.value / 100

        def pick(names: list[str]) -> list[str]:
            keep = max(1, round(len(names) * density)) if names else 0
            return self.random.sample(names, keep) if keep < len(names) else list(names)

        if self.game_mode == GameMode.option_story_only:
            # the DLC story only (with mission unlock items there is no chain: every DLC story mission, with include_dlc)
            self.active_challenges = [c for c in (self.story_chain or (DLC_STORY_MISSIONS if dlc else ()))
                                      if c in DLC_STORY_MISSIONS]
        elif side:
            # EX Alerts stay vanilla (playable, replayable, never checks): the game assigns each one a sighting (monster)
            # when it appears, which the client can't set yet; one opened by hand crashed in its loading screen (user,
            # 2026-11-02). "EX Alert: Forgotten Temple" is the Battle-Tested Guardian fight, a normal mission: it stays.
            self.active_challenges = [c.name for c in CHALLENGES if (dlc or not c.is_ex) and c.name not in SIGHTING_ALERTS]
        else:
            self.active_challenges = list(BOSS_CHALLENGES) if boss_goal else []
        if self.excluded_heroes:  # challenges that need a left-out hero (or are a left-out Champion's Divine Beast)
            gone = set(self.excluded_heroes)  # (the Expansion Pass story stays: it is a story chain, played like the
            self.active_challenges = [c for c in self.active_challenges  # story - story_party swaps or lends)
                                      if c in DLC_STORY_MISSIONS
                                      or not gone & set(CHALLENGE_BY_NAME[c].required_characters)
                                      and not any(c in BEAST_BATTLES.get(h, ()) for h in gone)]
        self.active_challenges = [c for c in self.active_challenges if c not in self.left_out]
        self._cap_challenges(ut)
        active = set(self.active_challenges)
        # Heroes gate any active challenge whose party the game fixes (e.g. boss challenges), so they must be progression.
        self.characters_matter |= any(CHALLENGE_BY_NAME[c].required_characters for c in self.active_challenges)
        # Quests that depend on content that isn't present are dropped (cascading).
        quests = {q.name: q for q in QUESTS}
        alive: dict[str, bool] = {}

        def is_alive(name: str) -> bool:
            if name not in alive:
                alive[name] = False  # guards against cycles
                q = quests[name]
                alive[name] = all(c in active for c in q.challenge_prereqs) and all(is_alive(p) for p in q.quest_prereqs)
            return alive[name]

        self.active_quests = [q.name for q in QUESTS if side and (dlc or not q.is_ex) and is_alive(q.name)
                              and q.name not in UNUSED_QUESTS
                              # (a region's map never reaches 100% with missions left out)
                              and not (self.capped and q.name.startswith("The Hope of ")) and self.game_mode not in (
                                  GameMode.option_challenges_only, GameMode.option_story_only)]
        # (0.9.90: Story Only hides map quests in the client; with Korok/chest checks on by default `side` is no longer
        # empty there, so quests are left out here too, or logic could expect a quest the player never sees)
        # Post-story content that only opens after a story-only goal holds no checks (user, 2026-10-28): reaching it
        # means the game is won and everything released. post_story_unlock below the goal keeps it in.
        o = options
        self.post_goal_side = (o.goal == Goal.option_story and not o.goal_challenges.value
                               and not o.goal_quests.value and not o.goal_difficulty.value
                               and not o.goal_hope_of_all_hyrule  # (100% map: everything comes before the goal)
                               and o.post_story_unlock.value >= min(o.goal_story_missions.value, len(MISSIONS)))
        # (Challenges Only: every challenge holds a check - side_check_density left ~5% of them as checks and the
        # ~200 challenge unlock items had nowhere to go, fuzz 2026-11-19 seed 9024)
        pick_challenges = (lambda names: list(names)) if self.game_mode == GameMode.option_challenges_only else pick
        self.checked_challenges = set(pick_challenges([c for c in self.active_challenges
                                                       if not (self.post_goal_side and _post_story_challenge(c))]))             if "Challenges" in side else set()
        # Challenges that count for goal_challenges: every challenge of the seed's content
        # With include_dlc, Guardian of Remembrance's missions are story missions (goal, unlock items), not challenges
        self.dlc_story = [c for c in DLC_STORY_MISSIONS if c in self.active_challenges
                          and self.game_mode != GameMode.option_challenges_only]  # (there they are challenges)
        self.goal_challenge_pool = [c for c in self.active_challenges if c not in self.dlc_story] if "Challenges" in side else []
        self.checked_challenges |= set(self.dlc_story)  # story missions always hold their clear check
        if options.goal_challenges.value > len(self.goal_challenge_pool):
            logging.warning("%s: goal_challenges %d lowered to %d (challenges in the seed).", self.player_name,
                            options.goal_challenges.value, len(self.goal_challenge_pool))
        if ut:
            self.checked_challenges = set(ut["challenge_ids"])
        self.featured_challenge = None
        if options.featured_challenge and self.checked_challenges:
            choices = sorted(c for c in self.checked_challenges if not CHALLENGE_BY_NAME[c].is_ex)
            if choices:
                self.featured_challenge = self.random.choice(choices)
                options.priority_locations.value.add(locations.challenge_location(self.featured_challenge))
        if ut:
            self.featured_challenge = ut.get("featured_challenge")
        # Quest reward items: copies per group (capped at the quests the client enforces; 0 = vanilla).
        wanted = {canonical(k): v for k, v in self.options.quest_reward_items.value.items()}  # old names allowed
        quests_on = "Quests" in side  # quest-locking groups only make sense when quests are checks
        self.reward_copies = {g.item: max(0, min(int(wanted.get(g.item, 0)), reward_quest_count(g)))
                              if (dlc or not g.dlc) and (quests_on or g.kind == "store") else 0 for g in REWARD_GROUPS}
        # Other items that drive quests the same way: locked features, Weapon Fusion (the Smithy), Seal Slots.
        features = self.options.locked_features.value
        extra = {f"Feature: {f}": 1 for f in ("Cooking", "Shops", "Terrako Guardian") if f in features and quests_on}
        if "Shops" in features:
            self.reward_copies["Progressive Shop Unlock"] = 0  # one Feature: Shops opens every shop instead
        if self.options.weapon_fusion:
            extra["Weapon Fusion"] = 1
        if self.options.seal_slot_upgrades:
            extra["Progressive Seal Slot"] = self.options.seal_slot_upgrades.value
            self.reward_copies[canonical("Progressive Seal Removal")] = 0  # the same two seal-removal rewards
        # Quests done from the start (no check, no item): the services the options open, plus the Smithy, the Training
        # Camp and cooking unless an item holds them. Store rewards of those quests are given in full (pre_granted).
        o = self.options
        start_done = set(OPEN_SERVICE_QUESTS)
        if dlc:  # the Ancient Tech Lab: open from the start (else only after Road to the Ancient Lab)
            start_done.add("EX Ancient Tech Lab")
        self.pre_granted: dict[str, int] = {}

        def open_group(item: str, quests=None, grant: bool = False) -> None:
            group = ALL_GROUPS[item]
            start_done.update(quests if quests is not None else group.known)
            self.reward_copies[item] = 0
            extra.pop(item, None)
            if grant:
                self.pre_granted[item] = reward_quest_count(group)

        if o.start_with_sheikah_sensor:
            open_group("Progressive Sheikah Sensor", ("Needed: Researchers!",))
        if o.start_with_trackers:
            start_done.add("The Treasure Hunter's Technique")
            for g in ALL_GROUPS.values():
                if g.kind == "store" and {"The Treasure Detector", "A Most Peculiar Korok"} & set(g.known):
                    open_group(g.item, grant=True)
        if o.open_stables:
            open_group("Progressive Stable Unlock")
        shop_quests = [q for q in ALL_GROUPS["Progressive Shop Unlock"].known if q != DYE_SHOP_QUEST]
        if o.open_shops:
            open_group("Progressive Shop Unlock", shop_quests)
            open_group("Feature: Shops", shop_quests)
        if o.open_dye_shop:
            start_done.add(DYE_SHOP_QUEST)
        self.reward_copies["Progressive Region Hope"] = 0  # Hope quests complete by map %, nothing to buy or unlock
        if self.game_mode and not self.reward_copies.get("Progressive Recipe"):
            open_group("Progressive Recipe", grant=True)  # both modes: recipe items, else every recipe from the start
                                                          # (no quests on the map to earn them)
        # 0.9.81: Royal Ancient Lab nodes hold checks (the client clears their kill-count conditions and opens them all)
        self.checked_lab, self.lab_items, self.forced_items = [], {}, []
        if dlc and o.lab_checks and not self.game_mode:
            # (No checks behind The Future of Hyrule when clearing it wins: those nodes keep the game's reward.)
            self.checked_lab = [n.name for n in LAB_NODES if n.name not in LAB_MISSION_CONDITION
                                or LAB_MISSION_CONDITION[n.name] in self.active_challenges
                                or (LAB_MISSION_CONDITION[n.name] == FUTURE_OF_HYRULE and not o.final_mission_goal
                                    and FUTURE_OF_HYRULE not in self.left_out)]
            if self.excluded_heroes:  # (max_heroes) nodes tied to a left-out hero: their weapon research, their ally node
                self.checked_lab = [n for n in self.checked_lab
                                    if LAB_WEAPON_CONDITION.get(n, ("",))[0] not in self.excluded_heroes
                                    and not (n == "The Battle-Tested Guardian"
                                             and "Battle-Tested Guardian" in self.excluded_heroes)]
            self.lab_items = {item: copies for item, copies in LAB_ITEM_COPIES.items()
                              if any(n.item == item and n.name in self.checked_lab for n in LAB_NODES)}
            self.forced_items += list(LAB_WEAPON_ITEMS)
        if ut:
            self.checked_lab = list(ut.get("lab_ids", ()))
        # 0.9.81: royal gifts: the quest row is emptied and the champion weapon is an item of its own
        self.emptied_quests = []
        if self.reward_copies.get("Progressive EX Reward Quest"):
            self.forced_items += [f"Weapon: {w}" for w in ROYAL_GIFTS.values()]
            self.emptied_quests += list(ROYAL_GIFTS)
        if self.reward_copies.get("Progressive Research Quest"):
            self.emptied_quests += list(RESEARCH_REWARDS)
        # 0.9.78: groups of individual rewards become one item per quest (the counters stay progressive)
        for old, parts in SPLIT_INTO.items():
            if self.reward_copies.get(old):
                self.reward_copies[old] = 0
                for part in parts:  # (a quest open from the start, like the dye shop, needs no item)
                    if not set(ALL_GROUPS[part].known) <= start_done:
                        self.reward_copies[part] = reward_quest_count(ALL_GROUPS[part])
        if self.excluded_heroes:  # (max_heroes, 2026-12-28) what only a left-out hero can use isn't in the seed either
            gone = set(self.excluded_heroes)
            of_gone = {f"Weapon: {w.name}" for w in WEAPONS if w.character in gone}
            self.forced_items = [i for i in self.forced_items if i not in of_gone]  # (lab weapons, royal gifts)
            self.lab_items = {i: n for i, n in self.lab_items.items() if i not in LAB_ATTACK or LAB_ATTACK[i][1] not in gone}
            for quest in EX_ABILITY_QUESTS:
                if ability_hero(quest) in gone:
                    self.reward_copies[f"EX Ability ({quest[3:]})"] = 0
        if self.reward_copies.get(MASTER_CHEF_ITEM):  # 0.9.87: the trade pays nothing, the item gives the rupees
            self.emptied_quests.append(MASTER_CHEF_QUEST)
        self.group_copies = {**self.reward_copies, **extra}
        self.fairy_locked = "Fairy Fountains" in features
        # Quests whose service follows the quest state (shops, stables, the Smithy): buying is the check, the service
        # opens only once the item is in too.
        self.item_quests = {q: g.item for g in ALL_GROUPS.values() if g.kind == "quest" and self.group_copies.get(g.item)
                            for q in g.known}
        # Quests locked until their item arrives (reward address unknown): they stay checks, gated by the item.
        self.unlock_quests = {q: g.item for g in ALL_GROUPS.values() if g.kind == "unlock" and self.group_copies.get(g.item)
                              for q in g.known}
        self.open_quests = start_done - set(self.item_quests) - set(self.unlock_quests)
        self._cap_quests(ut)
        # challenges opened by quests in the game (Trial of the Ancients, fairy fountains): kept when those quests exist
        self.challenge_quests = {c: qs for c, qs in CHALLENGE_QUEST_PREREQS.items()
                                 if c in self.active_challenges and all(q in self.active_quests for q in qs)}
        if self.any_cap and options.challenge_unlock_order != ChallengeUnlockOrder.option_vanilla:
            self.challenge_quests = {}  # (such a quest may ask for something from a mission the seed left out)
        no_check = set(self.open_quests)  # open from the start: nothing to buy
        hope = {q for q in self.active_quests if q.startswith("The Hope of ")}
        no_check |= {"The Hope of All Hyrule"} | (set() if o.region_hope_checks else hope)
        self.checked_quests = set(pick([q for q in self.active_quests if q not in no_check
                                        and not (self.post_goal_side and QUEST_BY_NAME[q].gate == "HOPE")]))             if "Quests" in side else set()
        if ut:
            self.checked_quests = set(ut["quest_ids"])
        # Their items gate logic only through checked quests that need one of those quests first (at any depth).
        self.reward_progression = set()

        def needs(name: str, seen: set[str]) -> None:
            for p in set(QUEST_BY_NAME[name].quest_prereqs) | set(GAME_QUEST_PREREQS.get(name, ())):
                if p in self.item_quests or p in self.unlock_quests:
                    self.reward_progression.add(self.item_quests.get(p) or self.unlock_quests[p])
                elif p not in seen:
                    seen.add(p)
                    needs(p, seen)

        # (2026-12-27: also without a check of its own a quest the client locks counts as a completion and may open a
        # challenge, Trial of the Ancients: until then the logic didn't know it needed the item)
        for q in self.active_quests:
            if q in self.unlock_quests:
                self.reward_progression.add(self.unlock_quests[q])
        for qs in self.challenge_quests.values():
            for q in qs:
                needs(q, set())
        for q in self.checked_quests:
            needs(q, set())
        if self.fairy_locked and set(FEATURE_CHALLENGES["Fairy Fountains"]) & set(self.active_challenges):
            self.reward_progression.add("Feature: Fairy Fountains")
        self.checked_koroks = []
        if "Korok Seeds" in side:
            # Story Only: the story missions' seeds (no challenge holding one is in the run); Challenges Only: the 12
            # challenge seeds alone (the story is closed there)
            only = self.game_mode == GameMode.option_challenges_only
            all_koroks = [k for k in locations.KOROKS if (k[1] == "mission" and not only and k[0] not in self.left_out) or (k[1] != "mission" and k[0] in active)]
            names = {locations.korok_name(s, i): (s, k, i) for s, k, i in all_koroks}
            chosen = set(pick(list(names)))
            if ut:
                chosen = set(ut["korok_ids"])
            self.checked_koroks = [v for n, v in names.items() if n in chosen]
        self.checked_chests = []
        if "Chests" in side:
            # (Challenges Only: only the Expansion Pass story's chests: those missions are challenges there)
            names = {chest_location(m, i): (m, i) for m, i in locations.CHESTS
                     if (m not in DLC_CHESTS and self.game_mode != GameMode.option_challenges_only and m not in self.left_out)
                     or (m in DLC_CHESTS and dlc and m in self.active_challenges)}
            chosen = set(ut["chest_ids"]) if ut and "chest_ids" in ut else set(pick(list(names)))
            self.checked_chests = [v for n, v in names.items() if n in chosen]
        self._pick_progress_checks(ut)
        if self.checked_weapon_levels and self.options.weapon_fusion:
            self.reward_progression.add("Weapon Fusion")  # weapon levels need the Smithy (fusion)
        self.active_weapons = [w.name for w in WEAPONS if (dlc or not w.dlc) and w.name not in NOT_IN_GAME_WEAPONS
                               and (not w.character or w.character in self.characters)]
        # A hero's basic weapon is no check: a new game already hands several out, and the client gives the rest.
        self.checked_weapons = [w for w in self.active_weapons if w not in BASIC_WEAPONS
                                and f"Weapon: {w}" not in self.forced_items] if "Weapons" in side else []
        if self.story_capped:
            gates = {w.name: w.gate_mission for w in WEAPONS}
            self.checked_weapons = [w for w in self.checked_weapons if gates[w] not in self.left_out]
        shuffled = options.side_unlocks == SideUnlocks.option_shuffled  # (old option: game_rules = both vanilla)
        self.challenge_random = (shuffled and options.challenge_unlock_order == ChallengeUnlockOrder.option_randomized
                                 or self.game_mode == GameMode.option_challenges_only)
        # 0.9.87: challenge_unlock_order items (user: default off): every challenge opens with its own unlock item;
        # without challenge checks there is nowhere to put them, so it plays as Randomized.
        # Challenges Only can use them too (user, 2026-11-14): then a few start unlocked instead of the random chain.
        wants_items = (options.challenge_unlock_order == ChallengeUnlockOrder.option_items
                       and self.game_mode != GameMode.option_story_only)
        if wants_items and "Challenges" not in side:
            logging.warning("%s: challenge_unlock_order items needs challenge checks: using randomized.", self.player_name)
            self.challenge_random, wants_items = shuffled, False
        if wants_items:
            self.challenge_random = False
        self.challenge_item_unlocks = ([c for c in self.active_challenges if c not in self.dlc_story] if wants_items else [])
        self.quest_random = shuffled and options.quest_unlock_order == QuestUnlockOrder.option_randomized
        self.side_random = self.challenge_random or self.quest_random
        self.completion_events = ([regions.cleared_event(m) for m in self.mission_order]
                                  + [regions.challenge_event(c) for c in self.active_challenges]
                                  + [regions.quest_event(q) for q in self.active_quests])
        self._completion_set = frozenset(self.completion_events)
        # per-difficulty checks (none with a difficulty lock: one clear on the locked difficulty sends everything)
        self.difficulty_levels = 0 if options.difficulty_lock else options.difficulty_checks.value
        self.challenge_open_at, self.quest_open_at = self._plan_random_side() if self.side_random else ({}, {})
        if ut:
            self.challenge_open_at, self.quest_open_at = dict(ut["challenge_open_at"]), dict(ut["quest_open_at"])
        self._plan_side_gates()
        self.post_goal_weapons = self._post_goal_weapons()
        self.checked_weapons = [w for w in self.checked_weapons if w not in self.post_goal_weapons]
        if ut:
            self.checked_weapons = [w for w in self.active_weapons if w in ut["weapon_ids"]]
        self.starting_challenge_unlocks = self._pick_starting_challenges()
        if ut:
            self.starting_challenge_unlocks = list(ut.get("starting_challenge_unlocks", self.starting_challenge_unlocks))

    def _pick_starting_challenges(self) -> list[str]:
        """Challenges Only with challenge unlock items: there is no story to find the first items in, so a few
        challenges start unlocked. Only ones whose heroes you have; a rune or rod one may need is left to the logic (at most
        a few of the 12, so there is always something to play)."""
        if self.game_mode != GameMode.option_challenges_only or not self.challenge_item_unlocks:
            return []
        start = {items.character_item(c) for c in self.starting_characters}
        ready = [c for c in self.challenge_item_unlocks if not CHALLENGE_BY_NAME[c].is_ex  # (works without the DLC)
                 and all(r == items.unlock_item(c) or r in start or r.startswith("Rune: ") or r in RODS
                         for r in rules.challenge_requirements(self, c))]
        if self.challenges_capped and ready:  # a small seed starts with fewer
            return self.random.sample(ready, min(len(ready), CHALLENGES_ONLY_ITEM_START,
                                                 max(CAPPED_CHALLENGE_START, len(self.active_challenges) // 4)))
        if len(ready) < CHALLENGES_ONLY_ITEM_START:
            raise OptionError(f"{self.player_name}: too few challenges are playable at the start for challenge "
                              f"unlock items ({len(ready)}).")
        return self.random.sample(ready, CHALLENGES_ONLY_ITEM_START)

    @property
    def capped(self) -> bool:
        """max_story_missions or max_challenge_missions leaves missions out of this seed."""
        return self.story_capped or self.challenges_capped

    @property
    def any_cap(self) -> bool:
        """A mission limit or max_map_quests is in force."""
        return self.capped or self.quests_capped

    def _cap_quests(self, ut: dict[str, Any] | None) -> None:
        """max_map_quests (user, 2026-12-26): a random set of the map quests; the others leave the seed. Quests done from
        the start don't count. With the game's own quest order a picked quest brings the quests it needs."""
        pool = [q for q in self.active_quests if q not in self.open_quests and not q.startswith("The Hope of ")]
        cap = self.options.max_map_quests.value
        if ut:
            out = set(ut.get("left_out_quests", ()))
            keep = {q for q in pool if q not in out}
        elif cap >= len(pool):
            return
        elif (self.options.side_unlocks == SideUnlocks.option_shuffled
              and self.options.quest_unlock_order == QuestUnlockOrder.option_randomized):
            keep = set(self.random.sample(pool, cap))
        else:
            allowed, keep = set(pool), set()
            for q in self.random.sample(pool, len(pool)):
                chain, todo = set(), [q]
                while todo:
                    name = todo.pop()
                    if name in chain or name not in allowed:
                        continue
                    chain.add(name)
                    todo += [*QUEST_BY_NAME[name].quest_prereqs, *GAME_QUEST_PREREQS.get(name, ())]
                if len(keep | chain) <= cap:
                    keep |= chain
        self.left_out_quests = [q for q in pool if q not in keep]
        if not self.left_out_quests:
            return
        self.quests_capped = True
        if self.options.goal_quests.value > len(keep):
            logging.info("%s: goal_quests %d lowered to %d (max_map_quests).", self.player_name,
                         self.options.goal_quests.value, len(keep))
            self.options.goal_quests.value = len(keep)
        # (a region's map never reaches 100% with quests left out)
        self.active_quests = [q for q in self.active_quests if q in keep or q in self.open_quests]

    def _dlc_story_pool(self) -> list[str]:
        """The Expansion Pass story missions this seed can have (none in Standard without any side content)."""
        o = self.options
        return list(DLC_STORY_MISSIONS) if o.include_dlc and (
            o.side_content.value or self.game_mode == GameMode.option_story_only) else []

    def _pick_story(self, first: str, lo: int, ut: dict[str, Any] | None) -> None:
        """max_story_missions (user, 2026-12-26): a random set of the story missions (the Expansion Pass story too); the
        others leave the seed. Always in it: the first mission, the goal mission, and the two that hand out the runes
        with vanilla runes."""
        o = self.options
        if self.game_mode == GameMode.option_challenges_only:
            return
        pool = [m.name for m in MISSIONS[lo:]] + self._dlc_story_pool()
        cap = o.max_story_missions.value
        if ut:
            out = set(ut.get("left_out_missions", ()))
            self.left_out = [m for m in pool if m in out]
        elif cap < len(pool):
            keep = {first} | ({FINAL_MISSION} if o.final_mission_goal else set())
            if o.sheikah_runes == SheikahRunes.option_vanilla:
                keep |= set(rules.RUNE_SOURCE.values())
            keep |= set(self.random.sample([m for m in pool if m not in keep], cap - len(keep)))
            self.left_out = [m for m in pool if m not in keep]
        if not self.left_out:
            return
        self.story_capped = True
        size = len(pool) - len(self.left_out)
        if o.goal_story_missions.value > size:
            logging.info("%s: goal_story_missions %d lowered to %d (max_story_missions).", self.player_name,
                         o.goal_story_missions.value, size)
            o.goal_story_missions.value = size
        # The game's own order hangs on story missions that aren't in the seed: side content opens by completions.
        o.post_story_unlock.value = min(o.post_story_unlock.value, sum(m in MISSION_NAMES for m in pool) -
                                        sum(m in MISSION_NAMES for m in self.left_out))
        for option, random_order in ((o.challenge_unlock_order, ChallengeUnlockOrder.option_randomized),
                                     (o.quest_unlock_order, QuestUnlockOrder.option_randomized)):
            if option.value == type(option).option_vanilla:
                logging.warning("%s: %s vanilla needs the whole story: max_story_missions uses randomized.",
                                self.player_name, option.display_name)
                option.value = random_order
        o.side_unlocks.value = SideUnlocks.option_shuffled
        if o.side_missions_per_unlock.value:
            logging.warning("%s: max_story_missions ignores side_missions_per_unlock.", self.player_name)
            o.side_missions_per_unlock.value = 0

    def _plan_capped_story(self, first: str, unlock_items: bool, ut: dict[str, Any] | None) -> None:
        """max_story_missions: the picked missions, each in a slot of its own name. With unlock items any order, else a
        chain (each clear opens the next, as in Story Only)."""
        if not unlock_items:
            self._plan_story_chain(first)
            return
        last = [FINAL_MISSION] if self.options.final_mission_goal else []
        order = [first] + [m for m in MISSION_NAMES if m not in self.left_out and m != first and m not in last] + last
        if ut:
            order = list(ut["mission_slots"].values())
        self.mission_order = order
        self.slot_to_mission = {m: m for m in order}
        self.slot_prerequisites = {m: () for m in order}

    def _cap_challenges(self, ut: dict[str, Any] | None) -> None:
        """max_challenge_missions (user, 2026-12-26): a random set of the challenges; the others leave the seed."""
        only = self.game_mode == GameMode.option_challenges_only
        if self.game_mode == GameMode.option_story_only:
            return
        pool = [c for c in self.active_challenges if only or c not in DLC_STORY_MISSIONS]
        limit = self.options.max_challenge_missions
        # (its top value means no limit: Challenges Only has the Expansion Pass story on top of the 194)
        cap = max(limit.value, CHALLENGES_ONLY_LEAST if only else 0) if limit.value < limit.range_end else len(pool)
        if ut:
            out = set(ut.get("left_out_challenges", ()))
            gone = [c for c in pool if c in out]
        elif cap < len(pool):
            # (Challenges Only: a few that any party can play and that work without the DLC, to begin with)
            keep = set(self.random.sample([c for c in pool if not CHALLENGE_BY_NAME[c].is_ex
                                           and not CHALLENGE_BY_NAME[c].required_characters],
                                          CAPPED_CHALLENGE_START)) if only else set()
            keep |= set(self.random.sample([c for c in pool if c not in keep], cap - len(keep)))
            gone = [c for c in pool if c not in keep]
        else:
            return
        if not gone:
            return
        self.challenges_capped = True
        self.left_out += gone
        self.active_challenges = [c for c in self.active_challenges if c not in set(gone)]

    def _apply_game_mode(self) -> None:
        """Story Only / Challenges Only (user, 2026-11-02) override the options they replace."""
        o = self.options
        if self.game_mode:  # both modes: every service open from the start (user, 2026-11-02)
            for name in ("open_shops", "open_stables", "open_dye_shop", "start_with_sheikah_sensor"):
                getattr(o, name).value = 1
            o.weapon_fusion.value = 0
            o.locked_features.value = set()
        if self.game_mode == GameMode.option_story_only:
            # every check on story missions (bonus checks), DLC story included; Korok seeds and chests are in story missions
            o.side_content.value = set(o.side_content.value) & {"Korok Seeds", "Chests"}
            # (mission_unlocks story_order: each clear opens the next, story_chain; items: as Standard, user 2026-11-14)
            o.goal.value = Goal.option_story
            o.goal_challenges.value = 0
            o.goal_quests.value = 0
            o.goal_side_missions.value = 0
            o.side_missions_per_unlock.value = 0
        elif self.game_mode == GameMode.option_challenges_only:
            # Korok seeds and chests stay when on, but only those inside challenges (below: no story missions here)
            o.side_content.value = {"Challenges"} | (set(o.side_content.value) & {"Korok Seeds", "Chests"})
            o.mission_unlocks.value = MissionUnlocks.option_story_order
            o.final_mission_goal.value = 0
            o.goal.value = Goal.option_story
            o.goal_quests.value = 0
            o.goal_side_missions.value = 0
            o.side_missions_per_unlock.value = 0
            if not o.goal_challenges.value:
                o.goal_challenges.value = CHALLENGES_ONLY_GOAL
            o.side_unlocks.value = SideUnlocks.option_shuffled
            if o.sheikah_runes == SheikahRunes.option_vanilla:  # the vanilla runes come from story missions
                o.sheikah_runes.value = SheikahRunes.option_shuffled

    def _plan_story_chain(self, first: str) -> None:
        """Story Only: a random chain of every story mission (the DLC story too with include_dlc); clearing one opens
        the next. The Battle of Hyrule Field is first (pre-cleared), `first` second; with final_mission_goal The Future
        of Hyrule is the goal_story_missions-th."""
        o = self.options
        rest = [m.name for m in MISSIONS[(0 if self.hf_shuffled else 1):] if m.name != first]
        rest += self._dlc_story_pool()
        rest = [m for m in rest if m not in self.left_out]
        if self.story_capped and self.game_mode == GameMode.option_standard:
            rest = self._capped_order(rest)
        else:
            self.random.shuffle(rest)
        chain = ([] if self.hf_shuffled else [MISSIONS[0].name]) + [first] + rest
        if o.final_mission_goal and FINAL_MISSION in chain:
            chain.remove(FINAL_MISSION)
            chain.insert(max(2, min(o.goal_story_missions.value, len(chain) + 1) - 1), FINAL_MISSION)
        self._keep_rune_missions_playable(chain, 0 if self.hf_shuffled else 1, in_order=True)
        if (o.final_mission_goal and FINAL_MISSION in chain and o.sheikah_runes == SheikahRunes.option_vanilla
                and (o.goal_challenges.value or o.goal_quests.value)):
            # The goal mission waits for challenges and quests, which can need a rune: the missions that hand the runes out
            # come before it (seed 120270 of fuzz_fast.py, 2026-12-27: Remote Bombs behind the goal, not beatable)
            chain.remove(FINAL_MISSION)
            at = max((chain.index(m) + 1 for m in set(rules.RUNE_SOURCE.values()) if m in chain), default=0)
            chain.insert(max(at, 2, min(o.goal_story_missions.value, len(chain) + 1) - 1), FINAL_MISSION)
        if self.ut_data and self.ut_data.get("story_chain"):
            chain = list(self.ut_data["story_chain"])
        self.story_chain = chain
        base = [m for m in chain if m in MISSION_NAMES]
        self.mission_order = base
        self.slot_to_mission = {m: m for m in base}
        self.slot_prerequisites = {m: ((chain[chain.index(m) - 1],) if chain.index(m) else ()) for m in base}

    def _capped_order(self, missions: list[str]) -> list[str]:
        """max_story_missions with story_order: the picked missions as mission_order says (the Expansion Pass story after
        Calamity Strikes, as in the game)."""
        order = self.options.mission_order
        if order == MissionOrder.option_shuffle_all:
            return self.random.sample(missions, len(missions))
        chapter = {m.name: m.chapter for m in MISSIONS}
        after = chapter[CALAMITY] + 0.5
        spread = {m: self.random.random() for m in missions} if order == MissionOrder.option_shuffle_within_chapter else {}
        return sorted((m for m in [*MISSION_NAMES, *DLC_STORY_MISSIONS] if m in missions),
                      key=lambda m: (chapter.get(m, after), spread.get(m, 0)))  # (stable: vanilla order inside)

    def _needs_rune(self, mission: str) -> bool:
        """A story mission that can't be finished with the runes you start with (data.MISSION_RUNES)."""
        return mission in MISSION_RUNES and self.options.sheikah_runes != SheikahRunes.option_start_with_all

    def _keep_rune_missions_playable(self, order: list[str], lo: int, in_order: bool) -> None:
        """The first mission of the run is never one that needs a rune (nothing could be finished). With vanilla runes The
        Battle of Hyrule Field hands Remote Bombs out, so in an ordered story it comes before the missions that need them
        (or they would wait on each other). Nothing else is restricted: logic waits for the rune (user, 2026-11-23)."""
        if self._needs_rune(order[lo]):
            j = self.random.choice([k for k in range(lo + 1, len(order)) if not self._needs_rune(order[k])
                                    and order[k] not in CHAINED_MISSIONS and order[k] != FINAL_MISSION])
            order[lo], order[j] = order[j], order[lo]
        source = MISSIONS[0].name
        if in_order and self.options.sheikah_runes == SheikahRunes.option_vanilla and source in order:
            first = min((order.index(m) for m in MISSION_RUNES if m in order), default=len(order))
            at = order.index(source)
            if at > first:
                order[first], order[at] = order[at], order[first]

    def chain_before(self, name: str) -> str | None:
        """Story Only: the mission whose clear opens this one."""
        i = self.story_chain.index(name) if name in self.story_chain else 0
        return self.story_chain[i - 1] if i else None

    def _post_goal_weapons(self) -> list[str]:
        """Weapon drops the logic only opens after the whole story (weapon_check_logic after_story, unverified timing)
        come after a story-only goal, so they hold no check: nothing can hide behind the win condition."""
        o = self.options
        if o.weapon_check_logic == WeaponCheckLogic.option_after_character:
            return []
        if (o.goal != Goal.option_story or o.goal_challenges.value or o.goal_quests.value or self.goal_side_required
                or o.goal_difficulty.value):
            return []  # the goal needs more than story clears, so the story (and these drops) can come first
        by_name = {w.name: w for w in WEAPONS}
        return [w for w in self.checked_weapons if not by_name[w].verified]

    def _plan_random_side(self) -> tuple[dict[str, int], dict[str, int]]:
        """side_unlocks random: challenge/quest -> completions (story clears, challenges, quests) it opens after. A
        random order: RANDOM_SIDE_START open from the start (at least RANDOM_SIDE_MIN_EACH of each kind), then
        RANDOM_SIDE_STEP more per completion. Boss challenges of a boss-rush goal and services open from the start keep
        their own rules."""
        # post-story content joins the random openings unless post_story_unlock is 20 (vanilla: after the whole story)
        vanilla_post = self.options.post_story_unlock.value >= 20
        only = self.game_mode == GameMode.option_challenges_only  # every challenge joins (no story to wait for)
        challenges = [c for c in self.active_challenges if (only or not (self.boss_goal and c in BOSS_CHALLENGES)
                      and not (vanilla_post and _post_story_challenge(c) and not only) and c not in self.challenge_quests
                      and c not in self.dlc_story)  # story missions: unlock items or the game's chain, not side counts
                      and self.challenge_random]  # (Challenges Only with challenge unlock items: none)
        # Expansion Pass quests carry a conservative after-the-story gate in our data, but all of them can be handed in
        # whenever they're open (77 forced open, 2026-11-02): they join the random order (user: DLC pops up anytime)
        quests = [q for q in self.active_quests if q not in self.open_quests and not q.startswith("The Hope of ")
                  and not (vanilla_post and QUEST_BY_NAME[q].gate == "HOPE" and not q.startswith("EX "))
                  and self.quest_random]
        self.random.shuffle(challenges)
        self.random.shuffle(quests)
        capped_at: dict[str, int] = {}
        if self.any_cap and not only:
            # A few challenges must not wait behind the many quests: each completion opens 1-3 of them
            at, room = 0, CAPPED_CHALLENGE_START
            for c in challenges:
                if not room:
                    at, room = at + 1, self.random.randint(1, 3)
                capped_at[c], room = at, room - 1
            challenges = []
        first = challenges[:RANDOM_SIDE_MIN_EACH] + quests[:RANDOM_SIDE_MIN_EACH]
        rest = [("c", c) for c in challenges[RANDOM_SIDE_MIN_EACH:]] + [("q", q) for q in quests[RANDOM_SIDE_MIN_EACH:]]
        self.random.shuffle(rest)
        entries = [("c", c) for c in challenges[:RANDOM_SIDE_MIN_EACH]] + [("q", q) for q in quests[:RANDOM_SIDE_MIN_EACH]]
        entries += rest
        thresholds = [0] * max(len(first), RANDOM_SIDE_START)
        done = 0
        while len(thresholds) < len(entries):
            done += 1
            thresholds += [done] * self.random.randint(*(CHALLENGES_ONLY_STEP if only else RANDOM_SIDE_STEP))
        opens: dict[str, dict[str, int]] = {"c": {}, "q": {}}
        for (kind, name), at in zip(entries, thresholds):
            opens[kind][name] = at
        return {**opens["c"], **capped_at}, opens["q"]

    def _plan_side_gates(self) -> None:
        """Compute how many side missions each story slot needs, lowering anything that could deadlock."""
        per = self.options.side_missions_per_unlock.value
        if per and self.options.mission_unlocks == MissionUnlocks.option_items:
            logging.warning("%s: mission_unlocks: items ignores side_missions_per_unlock.", self.player_name)
            per = 0
        self.side_counted = []
        self.goal_side_required = 0
        self.slot_side_required = {m.name: 0 for m in MISSIONS}
        wants_goal = self.options.goal == Goal.option_story_and_side_missions
        if not per and not wants_goal:
            return
        if not self.active_challenges and not self.active_quests:
            logging.warning("%s: side-mission gates/goal need challenges or quests; ignoring them.", self.player_name)
            return
        # Only side missions that need no particular character count in logic (always safe).
        free_challenges = [c for c in self.active_challenges if not CHALLENGE_BY_NAME[c].required_characters]
        # (quests done from the start, the services the options open, are no side mission you complete: until 0.9.75
        # they counted, and a new seed showed "Side 23/30" before anything was played - user, 2026-11-02)
        quests = {q: QUEST_BY_NAME[q] for q in self.active_quests
                  if q not in self.item_quests and q not in self.unlock_quests and q not in self.open_quests}

        def counted_with(cleared: set[str]) -> set[str]:
            """Side events reachable once these missions are cleared (plain-Python mirror of rules.py)."""
            full = False  # Victory itself may depend on this count, so nothing behind Victory can count
            got: set[str] = set()
            if self.side_random:  # opens by completion count: grow until nothing more opens
                while True:
                    done = len(cleared) + len(got)
                    more = {regions.challenge_event(c) for c in free_challenges
                            if self.challenge_open_at.get(c, 0) <= done
                            and all(r in cleared_events(cleared, full) for r in rules.challenge_requirements(self, c)
                                    if not r.startswith("Character: "))}
                    more |= {regions.quest_event(q) for q in quests if q in self.quest_open_at
                             and self.quest_open_at[q] <= done}
                    more |= {regions.quest_event(name) for name, q in quests.items() if name not in self.quest_open_at
                             and all(regions.quest_event(p) in got for p in q.quest_prereqs)
                             and all(regions.challenge_event(c) in got for c in q.challenge_prereqs)
                             and rules.quest_gate_open(q.gate, cleared_events(cleared, full))}  # vanilla quests
                    if more <= got:
                        return got
                    got |= more
            for c in free_challenges:
                req = rules.challenge_requirements(self, c)
                if all(r in cleared_events(cleared, full) for r in req if not r.startswith("Character: ")):
                    got.add(regions.challenge_event(c))
            changed = True
            while changed:
                changed = False
                for name, q in quests.items():
                    ev = regions.quest_event(name)
                    if ev in got or not all(regions.quest_event(p) in got for p in q.quest_prereqs):
                        continue
                    if not all(regions.challenge_event(c) in got for c in q.challenge_prereqs):
                        continue
                    if rules.quest_gate_open(q.gate, cleared_events(cleared, full)):
                        got.add(ev)
                        changed = True
            return got

        def cleared_events(cleared: set[str], full: bool) -> set[str]:
            events = {regions.cleared_event(m) for m in cleared}
            if full:
                events.add(regions.STORY_EVENT)
                events.add(regions.POST_STORY_EVENT)
            return events

        order = [m.name for m in MISSIONS]
        required = {slot: per * i for i, slot in enumerate(order)}
        everything = counted_with(set(self.mission_order))
        self.side_counted = sorted(everything)
        if wants_goal:
            wanted = self.options.goal_side_missions.value
            self.goal_side_required = min(wanted, len(everything))
            if wanted > len(everything):
                logging.warning("%s: goal needs %d side missions but only %d can count; lowering it.",
                                self.player_name, wanted, len(everything))
        if not per:
            return
        cleared_slots: set[str] = set()
        while len(cleared_slots) < len(order):
            missions = {self.slot_to_mission[s] for s in cleared_slots}
            count = len(counted_with(missions))
            ready = [
                s for s in order
                if s not in cleared_slots
                and all(p in cleared_slots for p in self.slot_prerequisites[s])
            ]
            doable = [s for s in ready if required[s] <= count]
            if doable:
                cleared_slots.update(doable)
                continue
            lowest = min(ready, key=lambda s: required[s])
            logging.warning(
                "%s: story slot '%s' would need %d side missions but only %d are available by then; lowering it.",
                self.player_name, lowest, required[lowest], count,
            )
            required[lowest] = count
        self.slot_side_required = required

    def create_regions(self) -> None:
        regions.create_regions(self)

    def create_items(self) -> None:
        items.create_all_items(self)

    def set_rules(self) -> None:
        rules.set_all_rules(self)
        self.post_goal_excluded = pacing.exclude_post_goal(self)
        rules.apply_steady_rewards(self)
        rules.keep_progression_reachable(self)
        for loc in self.multiworld.get_locations(self.player):  # a harder clear needs what the clear itself needs
            base = getattr(loc, "difficulty_of", None)
            if base:
                loc.access_rule = self.get_location(base).access_rule

    def pre_fill(self) -> None:
        pacing.ensure_room(self)
        pacing.front_load(self)
        pacing.relax_steady_rewards(self)
        pacing.place_local_filler(self)

    def collect(self, state, item) -> bool:
        """Also count completion events in one counter, so side_unlocks rules are one lookup, not a 600-name sum."""
        changed = super().collect(state, item)
        if changed and item.name in self._completion_set:
            state.prog_items[self.player][COMPLETIONS] += 1
        return changed

    def remove(self, state, item) -> bool:
        changed = super().remove(state, item)
        if changed and item.name in self._completion_set:
            state.prog_items[self.player][COMPLETIONS] -= 1
        return changed

    def create_item(self, name: str) -> items.AgeOfCalamityItem:
        return items.create_item(self, name)

    def get_filler_item_name(self) -> str:
        return items.get_filler_item_name(self)

    def write_spoiler(self, spoiler_handle) -> None:
        spoiler_handle.write(f"\n{self.player_name} (Age of Calamity) story order:\n")
        spoiler_handle.write(f"  starting heroes: {', '.join(self.starting_characters)}\n")
        for i, (slot, mission) in enumerate(self.slot_to_mission.items(), 1):
            need = self.slot_side_required.get(slot, 0)
            spoiler_handle.write(f"  {i:2}. {mission}" + (f"  (needs {need} side missions)" if need else "") + "\n")
        if self.capped:
            if self.dlc_story:
                spoiler_handle.write(f"  Expansion Pass story in the seed: {', '.join(self.dlc_story)}\n")
            spoiler_handle.write(f"  challenges in the seed ({len(self.goal_challenge_pool)}): "
                                 f"{', '.join(self.goal_challenge_pool) or 'none'}\n")
        if self.quests_capped:
            quests = sorted(q for q in self.active_quests if q not in self.open_quests and not q.startswith("The Hope of "))
            spoiler_handle.write(f"  quests in the seed ({len(quests)}): {', '.join(quests) or 'none'}\n")

    def _pick_progress_checks(self, ut: dict[str, Any] | None) -> None:
        """Hero/weapon level checks and gathering checks (0.9.90, all off by default; data_progress)."""
        o = self.options
        heroes = list(self.characters)
        self.checked_hero_levels = [(h, lv) for h in heroes for lv in progress.level_steps(
            o.hero_level_check_interval.value, o.hero_level_check_max.value)] if o.hero_level_checks else []
        top = 20  # the game's weapon level cap; the cap quests raise it (left out when the seed doesn't have them)
        if "A Monumental Undertaking" in self.active_quests and not self.capped:
            top = 25 + (5 if "The Legendary Blacksmith" in self.active_quests else 0)
        self.checked_weapon_levels = [(h, lv) for h in heroes for lv in progress.level_steps(
            o.weapon_level_check_interval.value, min(o.weapon_level_check_max.value, top))] if o.weapon_level_checks else []
        tiers = range(1, o.gathering_check_tiers.value + 1)
        self.gather_counts = {}
        self.checked_gathered, self.checked_defeated = [], []
        def met(enemy: str) -> bool:  # an enemy the seed lets you meet (a challenge source must be in the seed)
            source = progress.ENEMIES[enemy][2]
            return source in progress.SOURCE_GATES or source in self.active_challenges or enemy in progress.ALSO_IN_STORY

        # With enemies shuffled or randomized, an enemy type isn't where the game puts it: its defeat counts and its
        # parts (monster drops) can't be counted on, so those checks are left out (2026-12-03).
        enemies_moved = o.enemy_randomizer.value != EnemyRandomizer.option_vanilla
        if o.material_checks:
            for name, (_, rarity, gate) in progress.MATERIALS.items():
                if gate[0] == "enemy" and (enemies_moved or not met(gate[1])):
                    continue
                if gate[0] == "missions" and self.game_mode == GameMode.option_challenges_only:
                    continue  # story mission rewards: no story in Challenges Only
                if gate[0] == "missions" and all(m in self.left_out for m in gate[1]):
                    continue  # every mission that gives it is left out (max_story_missions)
                for t in tiers:
                    self.checked_gathered.append((name, t))
                    self.gather_counts[progress.gathered_location(name, t)] = progress.scaled(
                        progress.RARITY_THRESHOLDS[rarity][t - 1], o.material_scale.value)
        if o.enemy_defeat_checks and not enemies_moved:
            for enemy, (_, counts, _) in progress.ENEMIES.items():
                if not met(enemy):
                    continue
                for t in tiers:
                    self.checked_defeated.append((enemy, t))
                    self.gather_counts[progress.defeated_location(enemy, t)] = progress.scaled(
                        counts[t - 1], o.enemy_defeat_scale.value)
        if ut:  # Universal Tracker: exactly the seed's checks
            keep = set(ut.get("hero_level_ids", {})) | set(ut.get("weapon_level_ids", {})) | \
                set(ut.get("gathered_ids", {})) | set(ut.get("defeated_ids", {}))
            self.checked_hero_levels = [(h, lv) for h, lv in self.checked_hero_levels
                                        if progress.hero_level_location(h, lv) in keep]
            self.checked_weapon_levels = [(h, lv) for h, lv in self.checked_weapon_levels
                                          if progress.weapon_level_location(h, lv) in keep]
            self.checked_gathered = [(m, t) for m, t in self.checked_gathered if progress.gathered_location(m, t) in keep]
            self.checked_defeated = [(e, t) for e, t in self.checked_defeated if progress.defeated_location(e, t) in keep]

    @property
    def first_real_slot(self) -> int:
        """Index of the first story slot played for checks: 1 when slot 1 is a pre-cleared Hyrule Field, else 0."""
        return 0 if self.hf_shuffled else 1

    def clear_checked(self, mission: str) -> bool:
        """Whether a story mission's clear holds a check: not The Future of Hyrule when clearing it is the goal (user,
        2026-11-18: anything there would only arrive after the win)."""
        return not (self.options.final_mission_goal and mission == FINAL_MISSION)

    def extend_hint_information(self, hint_data: dict[int, dict[int, str]]) -> None:
        info = {}
        for i, (slot, mission) in enumerate(self.slot_to_mission.items(), 1):
            if not self.clear_checked(mission):
                continue
            info[locations.LOCATION_NAME_TO_ID[locations.mission_location(mission)]] = f"Story slot {i}"
        hint_data[self.player] = info

    def pace(self) -> dict[str, Any]:
        """Hero level settings the client applies live."""
        o = self.options
        return {"min_level": o.minimum_character_level.value, "catch_up": bool(o.catch_up_levels.value)}

    def mission_reward_plan(self) -> dict[str, Any]:
        """Mission rewards for the client: mode and, when shuffled, record -> record whose vanilla rewards it gives.
        Only missions of the active content take part (the Expansion Pass stays vanilla without include_dlc)."""
        from .data_mission_rewards import has_rewards
        from .data_save import MISSION_RECORD_IDS
        mode = self.options.mission_rewards.value
        if not mode:
            return {"mode": 0}
        dlc = bool(self.options.include_dlc)
        records = sorted({r for name, recs in MISSION_RECORD_IDS.items() for r in recs
                          if (dlc or not name.startswith("EX ")) and has_rewards(r)})
        if mode == MissionRewards.option_none:
            return {"mode": mode, "records": records}
        if not hasattr(self, "_reward_shuffle"):
            sources = list(records)
            self.random.shuffle(sources)
            self._reward_shuffle = dict(zip(records, sources))
        return {"mode": mode, "map": {str(k): v for k, v in self._reward_shuffle.items()}}

    def _dlc_location_ids(self) -> list[int]:
        """This seed's checks in Expansion Pass content (EX challenges, quests, DLC weapons, Koroks in EX challenges,
        and their bonus / per-difficulty checks): the client sends them itself when the DLC isn't installed."""
        import re
        ex = {c.name for c in CHALLENGES if c.is_ex} | {q.name for q in QUESTS if q.is_ex}
        ex |= {w.name for w in WEAPONS if w.dlc} | {n.name for n in LAB_NODES}
        out = []
        for loc in self.multiworld.get_locations(self.player):
            if loc.address is None:
                continue
            name = re.sub(r" \((Bonus \d+|Normal|Hard|Very Hard)\)$", "", loc.name.partition(": ")[2])
            name = re.sub(r" #\d+$", "", name) if loc.name.startswith(("Korok Seed: ", "Treasure Chest: ")) else name
            if name in ex:
                out.append(loc.address)
        return sorted(out)

    def goal_quest_pool(self) -> set[str]:
        """Checked quests that count for goal_quests: those you can finish before the goal. A quest that waits for the
        end of the story (at any depth) would lock the goal behind itself."""
        def early(name: str, seen: set[str]) -> bool:
            quest = QUEST_BY_NAME[name]
            if quest.gate in ("HOPE", FINAL_MISSION) or quest.challenge_prereqs:
                return False
            seen.add(name)
            return all(p in seen or early(p, seen) for p in set(quest.quest_prereqs) | set(GAME_QUEST_PREREQS.get(name, ())))
        return {q for q in self.checked_quests if q in self.quest_open_at or early(q, set())}

    def _own_option_names(self) -> list[str]:
        from Options import PerGameCommonOptions
        common = set(PerGameCommonOptions.type_hints)
        return [n for n in self.options_dataclass.type_hints if n not in common]

    def fill_slot_data(self) -> Mapping[str, Any]:
        ids = locations.LOCATION_NAME_TO_ID
        option_names = [
            "side_content", "side_check_density", "include_dlc", "mission_order", "mission_unlocks", "side_missions_per_unlock", "story_pacing", "story_party", "goal", "minimum_character_level", "challenge_logic",
            "weapon_check_logic", "death_link", "combo_upgrades", "sheikah_runes", "rod_items", "apple_items",
            "xp_boost_percent",
        ]
        data = self.options.as_dict(*option_names)
        data["side_content"] = sorted(data["side_content"])
        pace = self.pace()
        data["combo_upgrades"] = getattr(self, "upgrade_copies", {}).get("Combo Upgrade", data["combo_upgrades"])
        data["upgrade_copies"] = dict(getattr(self, "upgrade_copies", {}))
        data["upgrade_copies"].update({name: int(getattr(self.options, option).value) for name, option in GLOBAL_UPGRADES.items()})
        data["quest_reward_items"] = {k: v for k, v in getattr(self, "group_copies", {}).items() if v}
        data["open_quests"] = sorted(getattr(self, "open_quests", ()))
        data["pre_granted"] = dict(getattr(self, "pre_granted", {}))
        data["hero_level_cap"] = int(bool(self.options.hero_level_cap))
        data["goal_banner"] = int(bool(self.options.goal_banner))
        data["shuffle_dialogue"] = int(bool(self.options.shuffle_dialogue))  # 0.9.95
        data["enemy_randomizer"] = int(self.options.enemy_randomizer.value)  # 0.9.95: 0 vanilla, 1 shuffled, 2 randomized
        data["ally_randomizer"] = int(self.options.ally_randomizer.value)  # 0.9.95
        data["mix_enemy_tiers"] = int(bool(self.options.mix_enemy_tiers))  # 0.9.95: elites and bosses mix
        data["keep_final_boss"] = int(bool(self.options.keep_final_boss))  # 0.9.95
        data["keep_lab_guardian"] = int(bool(self.options.keep_lab_guardian))  # 0.9.95
        data["item_notices"] = ("in_game", "overlay")[self.options.item_notices.value]  # 0.9.95
        data["frame_rate"] = ("60", "30", "off", "120", "unlimited")[self.options.frame_rate.value]  # 0.9.89+ (client/framerate.py)
        data["mission_rewards"] = self.mission_reward_plan()
        return {
            "world_version": WORLD_VERSION,
            "pace": pace,
            "starting_characters": list(self.starting_characters),
            "starting_unlocks": list(self.starting_unlocks),
            "starting_challenge_unlocks": list(self.starting_challenge_unlocks),
            # every option of this world, so Universal Tracker can rebuild the seed without the YAML
            "ut_options": self.options.as_dict(*self._own_option_names()),
            "mission_ids": {m: ids[locations.mission_location(m)] for m in self.mission_order},
            # extra checks sent together with a story clear (items outnumbered the checks)
            "mission_bonus_ids": {m: [ids[locations.bonus_location(m, k)] for k in range(1, n + 1)]
                                  for m, n in getattr(self, "bonus_checks", {}).items()},
            "challenge_bonus_ids": {c: [ids[locations.challenge_bonus_location(c, k)] for k in range(1, n + 1)]
                                    for c, n in self.challenge_bonus_checks.items()},
            # slot (vanilla mission) -> mission that sits there
            "mission_slots": dict(self.slot_to_mission),
            "mission_slot_prerequisites": {s: list(p) for s, p in self.slot_prerequisites.items()},
            "side_missions_required": dict(self.slot_side_required),
            "mission_party_required": {m: list(c) for m, c in self.mission_party.items()},
            # free parties: a mission whose support heroes can't be picked needs one of these heroes (any)
            "mission_party_any": {m: list(c) for m, c in self.party_needs.items()},
            # 0.9.65+: missions opened by another mission's clear instead of an unlock item (the rescues)
            "opened_by_clear": {},  # (0.9.66-0.9.71: the rescues opened with Calamity Strikes' clear)
            "calamity_unlock_item": 1,
            "final_goal": int(bool(self.options.final_mission_goal)),
            "challenge_quests": {c: list(q) for c, q in getattr(self, "challenge_quests", {}).items()},  # Calamity Strikes has an unlock item (mission_unlocks: items) since 0.9.72
            # (0.9.66-0.9.103: Calamity Strikes waited for all four Champions, since the game then closed what needs a
            # missing one. The client takes that lock out of the game since 0.9.104: live_hook.set_champion_locks)
            "opened_by_heroes": {},
            "all_characters": list(self.characters),
            "goal_side_missions": self.goal_side_required,
            "goal_difficulty": self.options.goal_difficulty.value,
            "goal_story_missions": self.options.goal_story_missions.value,
            "goal_challenges": min(self.options.goal_challenges.value, len(self.goal_challenge_pool)),
            "goal_challenge_pool": list(self.goal_challenge_pool),
            "goal_quests": min(self.options.goal_quests.value, len(self.goal_quest_pool())),
            "goal_quest_pool": sorted(self.goal_quest_pool()),
            "goal_hope_of_all_hyrule": bool(self.options.goal_hope_of_all_hyrule),  # 0.9.87
            "dlc_story_missions": list(self.dlc_story),
            "left_out_missions": [m for m in self.left_out if m in MISSION_NAMES or m in DLC_STORY_MISSIONS],
            "left_out_challenges": [m for m in self.left_out if m not in MISSION_NAMES],  # max_*_missions: kept closed
            "left_out_quests": list(self.left_out_quests),  # max_map_quests
            "extra_bonus_ids": {name: [ids[locations.extra_location(name, k)] for k in range(1, n + 1)]
                                for name, n in self.extra_bonus_checks.items()},
            "game_mode": self.game_mode,
            "story_chain": list(self.story_chain),
            "post_story_unlock": self.options.post_story_unlock.value,
            # side_unlocks random: challenge/quest -> completions it opens after; what counts as a completion
            "side_unlocks": self.options.side_unlocks.value,
            "challenge_item_unlocks": list(self.challenge_item_unlocks),  # 0.9.87: open by their "Unlock:" items
            "challenge_open_at": dict(self.challenge_open_at),
            "quest_open_at": dict(self.quest_open_at),
            "completion_challenges": list(self.active_challenges),
            "completion_quests": list(self.active_quests),
            # quests the logic opens after post_story_unlock clears (gate HOPE); the client opens them in game
            "post_story_quests": sorted(q for q in self.active_quests if QUEST_BY_NAME[q].gate == "HOPE"),
            "boss_rush": list(BOSS_CHALLENGES) if self.boss_goal else [],
            "featured_challenge": self.featured_challenge,
            "hint_every_missions": self.options.mission_hint_every.value,
            "stuck_rescue_minutes": self.options.stuck_rescue_minutes.value,
            "locked_features": sorted(self.options.locked_features.value),
            "final_mission": MISSIONS[-1].name,
            "starter_save": True,
            "rune_items": list(self.item_runes),  # 0.9.58-0.9.88: three (Remote Bombs always on); 0.9.89+: all four
            "rune_mod": 1,  # 0.9.89+: generated for the rune mod (runes follow the client in every mode)  # the client may install the starter save (skips the forced first mission)
            "first_mission": self.mission_order[0],
            "hf_shuffled": self.hf_shuffled,  # 0.9.90: Hyrule Field uncleared in the starter save, a normal mission
            "weapon_ids": {n: ids[locations.weapon_location(n)] for n in self.checked_weapons},
            "challenge_ids": {n: ids[locations.challenge_location(n)] for n in sorted(self.checked_challenges)},
            "quest_ids": {n: ids[locations.quest_location(n)] for n in sorted(self.checked_quests)},
            "lab_ids": {n: ids[locations.lab_location(n)] for n in self.checked_lab},
            "lab_items": dict(self.lab_items),
            "emptied_quests": list(self.emptied_quests),
            "korok_ids": {locations.korok_name(s, i): ids[locations.korok_name(s, i)] for s, _, i in self.checked_koroks},
            "chest_ids": {chest_location(m, i): ids[chest_location(m, i)] for m, i in self.checked_chests},
            # 0.9.90 progress checks: names carry hero + level / material or enemy + tier; gather_counts the totals
            "hero_level_ids": {n: ids[n] for n in (progress.hero_level_location(h, lv) for h, lv in self.checked_hero_levels)},
            "weapon_level_ids": {n: ids[n] for n in (progress.weapon_level_location(h, lv)
                                                     for h, lv in self.checked_weapon_levels)},
            "gathered_ids": {n: ids[n] for n in (progress.gathered_location(m, t) for m, t in self.checked_gathered)},
            "defeated_ids": {n: ids[n] for n in (progress.defeated_location(e, t) for e, t in self.checked_defeated)},
            "gather_counts": dict(self.gather_counts),
            # "<mission or challenge> (<difficulty>)" -> id: sent when the game shows it cleared on that difficulty+
            "difficulty_ids": {loc.name.partition(": ")[2]: loc.address for loc in self.multiworld.get_locations(self.player)
                               if getattr(loc, "difficulty_of", None)},
            "difficulty_lock": self.options.difficulty_lock.value,
            "dlc_location_ids": self._dlc_location_ids() if self.options.include_dlc else [],
            **data,
        }
