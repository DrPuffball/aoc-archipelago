from __future__ import annotations

from .data_challenges import CHALLENGES, DLC_STORY_MISSIONS
from typing import TYPE_CHECKING

from BaseClasses import Item, ItemClassification

from .data import (
    FINAL_MISSION,
    ALL_CHARACTERS,
    CHARACTER_UPGRADES,
    FEATURES,
    FILLER_ITEMS,
    GAME_NAME,
    MISSIONS,
    GLOBAL_UPGRADES,
    ITEM_ID_BASE,
    ROD_CHALLENGES,
    RUNE_CHALLENGES,
    ITEM_RUNES,
    MISSION_RUNES,
    APPLES,
    RODS,
    RUNES,
    WEAPONS,
)

from .data_chests import CHEST_RUNES
from .data_koroks import KOROK_BALLOONS, KOROK_RUNES
from .data_lab import LAB_ITEMS
from .data_rewards import DIRECT_GROUPS, INDIVIDUAL_GROUPS, REWARD_BY_ITEM, REWARD_GROUPS
from .options import MissionUnlocks, SheikahRunes

if TYPE_CHECKING:
    from .world import AgeOfCalamityWorld


class AgeOfCalamityItem(Item):
    game = GAME_NAME


CHARACTER_PREFIX = "Character: "
WEAPON_PREFIX = "Weapon: "


def character_item(name: str) -> str:
    return f"{CHARACTER_PREFIX}{name}"


def weapon_item(name: str) -> str:
    return f"{WEAPON_PREFIX}{name}"


def upgrade_item(family: str, character: str) -> str:
    return f"{family}: {character}"


def rune_item(rune: str) -> str:
    return f"Rune: {rune}"


UNLOCK_PREFIX = "Unlock: "


def unlock_item(mission: str) -> str:
    return f"{UNLOCK_PREFIX}{mission}"


# Append-only ID ranges: characters 0-49, per-character upgrades 50-399 (50 per family),
# global upgrades 400-449, features 450-499, weapons 500-699, filler 700-799, runes 800-849,
# mission unlocks 850-899 (every story mission; Hyrule Field's is 869), quest reward groups 900-949, rods 1800-1809.
ITEM_NAME_TO_ID: dict[str, int] = {}


def _register(names: list[str], start: int, limit: int) -> None:
    assert len(names) <= limit, (start, len(names))
    for i, name in enumerate(names):
        assert name not in ITEM_NAME_TO_ID, name
        ITEM_NAME_TO_ID[name] = ITEM_ID_BASE + start + i


_register([character_item(c) for c in ALL_CHARACTERS], 0, 50)
for _f, _family in enumerate(CHARACTER_UPGRADES):
    _register([upgrade_item(_family, c) for c in ALL_CHARACTERS], 50 + 50 * _f, 50)
_register(list(GLOBAL_UPGRADES), 400, 50)
_register([f"Feature: {f}" for f in FEATURES], 450, 50)
_register([weapon_item(w.name) for w in WEAPONS], 500, 200)
_register(list(FILLER_ITEMS), 700, 100)
_register([rune_item(r) for r in RUNES], 800, 50)
_register([unlock_item(m.name) for m in MISSIONS[1:]], 850, 19)
_register([unlock_item(MISSIONS[0].name)], 869, 1)  # 0.9.54-0.9.56 seeds only (Hyrule Field is first again since)
_register([unlock_item(m) for m in DLC_STORY_MISSIONS], 870, 8)  # 0.9.74+: Guardian of Remembrance (include_dlc)
_register([g.item for g in REWARD_GROUPS], 900, 50)
_register([g.item for g in INDIVIDUAL_GROUPS], 1000, 200)  # 0.9.78: one item per individual reward
_register([g.item for g in DIRECT_GROUPS], 1200, 100)  # 0.9.81: rewards given directly (EX abilities, research)
_register(LAB_ITEMS, 1300, 50)  # 0.9.81: Royal Ancient Lab rewards
_register([unlock_item(c.name) for c in CHALLENGES if c.name not in DLC_STORY_MISSIONS], 1400, 400)  # 0.9.87: challenge_unlock_order items
_register([*RODS, APPLES], 1800, 10)  # 0.9.92: rod_items, apple_items

UPGRADE_FAMILIES = set(CHARACTER_UPGRADES)


def _lab_progression(world: AgeOfCalamityWorld) -> set[str]:
    """Items a checked lab node's condition waits on."""
    from .rules import lab_needs
    return {item for node in world.checked_lab for part in lab_needs(world, node) for item in part
            if item in ITEM_NAME_TO_ID}


def classify(world: AgeOfCalamityWorld, name: str) -> ItemClassification:
    if name in FILLER_ITEMS:
        return ItemClassification.filler
    if getattr(world, "checked_lab", None) and name in _lab_progression(world):
        return ItemClassification.progression
    if name.startswith(CHARACTER_PREFIX):
        # Characters only matter to logic through restricted challenges, quests and weapon checks.
        return ItemClassification.progression if world.characters_matter else ItemClassification.useful
    if name.startswith("Rune: "):
        # Progression only when a story mission, a rune challenge, or a checked Korok seed or chest needs this rune.
        rune = name[len("Rune: "):]
        needed = {r for c in world.active_challenges for r in RUNE_CHALLENGES.get(c, ())}
        needed |= {r for m in world.mission_order for r in MISSION_RUNES.get(m, ())}
        needed |= {r for s, _, n in getattr(world, "checked_koroks", ()) for r in KOROK_RUNES.get((s, n), ())}
        if any((s, n) in KOROK_BALLOONS for s, _, n in getattr(world, "checked_koroks", ())):
            needed.add("Stasis")  # (a still balloon: Link's arrows or Stasis)
        needed |= {r for c in getattr(world, "checked_chests", ()) for r in CHEST_RUNES.get(tuple(c), ())}
        return ItemClassification.progression if rune in needed else ItemClassification.useful
    if name in RODS:
        needed_by = any(name in ROD_CHALLENGES.get(c, ()) for c in world.active_challenges)
        if needed_by:
            return ItemClassification.progression
    if name.startswith(UNLOCK_PREFIX):
        return ItemClassification.progression
    if name in getattr(world, "reward_progression", ()):  # an item a checked quest or challenge waits on
        return ItemClassification.progression
    if name in REWARD_BY_ITEM:
        # Only a shop/stable item whose quest another quest needs first gates anything (stored rewards never do).
        return ItemClassification.progression if name in world.reward_progression else ItemClassification.useful
    if name.startswith("Feature: "):
        # Progression only when a checked quest or challenge waits on it (reward_progression, above).
        return ItemClassification.useful
    return ItemClassification.useful


def create_item(world: AgeOfCalamityWorld, name: str) -> AgeOfCalamityItem:
    return AgeOfCalamityItem(name, classify(world, name), ITEM_NAME_TO_ID[name], world.player)


def get_filler_item_name(world: AgeOfCalamityWorld) -> str:
    weights = {k: v for k, v in world.options.filler_weights.value.items() if v > 0 and k in FILLER_ITEMS}
    if not weights:
        weights = {k: 1 for k in FILLER_ITEMS}
    return world.random.choices(list(weights), list(weights.values()))[0]


def options_unlock_items(world: AgeOfCalamityWorld) -> bool:
    return world.options.mission_unlocks == MissionUnlocks.option_items


CAPPED_ROOM = 6  # max_story_missions / max_challenge_missions: checks to spare for progression


def uncertain_check(name: str) -> bool:
    """Checks that ask for materials, drops or enemies: with missions left out (max_story_missions,
    max_challenge_missions) the source may be one of those, so they never hold progression."""
    return name.startswith(("Quest: ", "Lab: ", "Obtain: ", "Gathered: ", "Defeated: "))


def add_bonus_checks(world: AgeOfCalamityWorld, surplus: int, firm_room: int = 0) -> int:
    """Spread `surplus` extra checks evenly over the story clears and the challenge checks (one at a time around
    all of them, at most BONUS_PER_MISSION / BONUS_PER_CHALLENGE each), so no single clear sends a pile of items;
    each one is sent together with its clear. Returns how many were added."""
    from .locations import (BONUS_PER_CAPPED_CHALLENGE, BONUS_PER_CHALLENGE, BONUS_PER_FIND, BONUS_PER_MISSION,
                            BONUS_PER_QUEST, bonus_location, challenge_bonus_location, create_location, extra_location,
                            korok_name, quest_location)
    from .data_chests import chest_location
    per_challenge = BONUS_PER_CAPPED_CHALLENGE if world.any_cap else BONUS_PER_CHALLENGE
    # story slots before the goal, but not The Battle of Hyrule Field: the starter save has it cleared, so its checks
    # would all be sent the moment a player connects
    if options_unlock_items(world):
        # unlock items: any mission can be played before the goal, so all share them (user, 2026-11-15: with a goal of
        # 3 the first two slots got ~30 each and the rest one); the goal mission itself only ends the run
        order = [m for m in world.mission_order[world.first_real_slot:]
                 if not (world.options.final_mission_goal and m == FINAL_MISSION)]
    else:  # story order: only the slots before the goal can be played before it
        order = world.mission_order[world.first_real_slot:world.options.goal_story_missions.value]
    challenges = sorted(world.checked_challenges)
    # (the DLC story missions are story missions: as many as a story clear)
    caps = [(m, BONUS_PER_MISSION) for m in order] + [
        (c, BONUS_PER_MISSION if c in world.dlc_story else per_challenge) for c in challenges]
    # A mission or quest limit: quests, Korok seeds and chests hold their share too (keyed by their location names)
    extra = [(quest_location(q), BONUS_PER_QUEST) for q in sorted(world.checked_quests)] + [
        (n, BONUS_PER_FIND) for n in [*(korok_name(s, i) for s, _, i in world.checked_koroks),
                                      *(chest_location(m, i) for m, i in world.checked_chests)]] if world.any_cap else []
    clears = len(caps)
    caps += extra
    surplus = max(0, min(surplus, sum(cap for _, cap in caps)))
    counts = {name: 0 for name, _ in caps}
    left = surplus
    while left:
        for name, cap in caps:
            if left and counts[name] < cap:
                counts[name] += 1
                left -= 1
    # Progression needs checks that can hold it (keep_progression_reachable): the clears take what is still missing
    firm = firm_room - sum(n for name, n in counts.items() if not uncertain_check(name))
    while firm > 0 and (name := min((n for n, cap in caps[:clears] if counts[n] < cap), key=counts.get, default=None)):
        counts[name] += 1
        firm -= 1
        surplus += 1
    ut = getattr(world, "ut_data", None)
    if ut:  # Universal Tracker: the seed's own bonus checks (including those pacing added in pre_fill)
        counts = {name: 0 for name, _ in caps}
        counts.update({m: len(v) for m, v in ut.get("mission_bonus_ids", {}).items()})
        counts.update({c: len(v) for c, v in ut.get("challenge_bonus_ids", {}).items()})
        counts.update({n: len(v) for n, v in ut.get("extra_bonus_ids", {}).items()})
        order = [m for m in world.mission_order if counts.get(m)]
        found = {n for n, _ in extra}
        challenges = sorted(c for c in counts if c not in world.mission_order and c not in found and counts[c])
        surplus = sum(counts.values())
    world.bonus_checks, world.challenge_bonus_checks = {}, {}
    for mission in order:
        if counts[mission]:
            region = world.get_region(mission)
            for k in range(1, counts[mission] + 1):
                create_location(world, region, bonus_location(mission, k))
            world.bonus_checks[mission] = counts[mission]
    side = world.get_region("Side Content")
    world.extra_bonus_checks = {name: counts[name] for name, _ in extra if counts[name]}
    for name, n in world.extra_bonus_checks.items():
        for k in range(1, n + 1):
            create_location(world, side, extra_location(name, k))
    for challenge in challenges:
        if counts[challenge]:
            for k in range(1, counts[challenge] + 1):
                create_location(world, side, challenge_bonus_location(challenge, k))
            world.challenge_bonus_checks[challenge] = counts[challenge]
    return surplus


def create_all_items(world: AgeOfCalamityWorld) -> None:
    options = world.options
    for character in world.starting_characters:
        world.push_precollected(create_item(world, character_item(character)))

    # The Battle of Hyrule Field comes cleared (on Easy) in the starter save, so its clear is sent the moment a player
    # connects: it holds one of your own filler items, never anything for someone else (user request 2026-10-28).
    from .locations import mission_location
    if not world.hf_shuffled:  # (shuffled: a normal mission with real checks)
        world.get_location(mission_location(world.mission_order[0])).place_locked_item(
            create_item(world, get_filler_item_name(world)))

    # Heroes, locked features and runes must always exist: without them content stays locked for good. Anything that
    # finds no check (small seeds) is given at the start of the run instead of being lost.
    slots = len(world.multiworld.get_unfilled_locations(world.player))
    for mission in [*world.starting_unlocks, *world.starting_challenge_unlocks]:  # (Challenges Only: challenges)
        world.push_precollected(create_item(world, unlock_item(mission)))
    wanted = []
    if options.mission_unlocks == MissionUnlocks.option_items:  # first, so they get checks before anything else
        wanted += [unlock_item(m) for m in world.mission_order[1:]  # (slot 1 is open from the start)
                   if m not in world.starting_unlocks
                   and not (m == FINAL_MISSION and options.final_mission_goal)]  # opens by the goal's counts
        wanted += [unlock_item(m) for m in world.dlc_story]  # DLC story missions open by their own items too
    story_unlocks = {name for name in wanted if name.startswith(UNLOCK_PREFIX)}
    wanted += [unlock_item(c) for c in world.challenge_item_unlocks  # 0.9.87: challenge_unlock_order items
               if c not in world.starting_challenge_unlocks]
    wanted += [character_item(c) for c in world.characters if c not in world.starting_characters]
    wanted += list(world.forced_items)  # weapons a lab node or royal gift stands for: their only source
    wanted += [f"Feature: {f}" for f in sorted(f for f in FEATURES if f in options.locked_features.value)
               if not (f == "Shops" and options.open_shops)]  # open_shops wins over a locked Shops feature
    if options.sheikah_runes == SheikahRunes.option_shuffled:
        wanted += [rune_item(r) for r in world.item_runes]  # 0.9.89+: all four (rune mod)
    if options.rod_items:  # 0.9.92: the client holds each rod at 0 uses until its item arrives
        wanted += list(RODS)
    if options.apple_items:  # 0.9.92: no healing apples in missions until this item arrives
        wanted.append(APPLES)
    if options.hint_mission_unlocks:  # free hints at the room start (user options)
        options.start_hints.value |= story_unlocks  # (not the challenge unlocks: far too many to hint)
    if options.hint_heroes:
        options.start_hints.value |= {character_item(c) for c in world.characters if c not in world.starting_characters}

    # Upgrades are kept whole: every hero gets every copy the options promise. When checks are short, a random share
    # of them is given at the start of the run instead.
    copies = {family: getattr(options, option_name).value for family, option_name in CHARACTER_UPGRADES.items()}
    global_copies = {name: int(getattr(options, option_name).value) for name, option_name in GLOBAL_UPGRADES.items()}
    world.upgrade_copies = copies
    upgrades = [upgrade_item(f, c) for f, n in copies.items() for c in world.characters for _ in range(n)]
    upgrades += [name for name, n in global_copies.items() for _ in range(n)]
    upgrades += [name for name, n in world.reward_copies.items() for _ in range(n)]
    upgrades += [name for name, n in world.lab_items.items() for _ in range(n)]

    weapon_names = [w for w in world.active_weapons if w not in world.post_goal_weapons  # those drop as vanilla
                    and weapon_item(w) not in world.forced_items]
    world.random.shuffle(weapon_names)
    weapons = [weapon_item(n) for n in weapon_names[: options.weapon_items.value]]
    # More items than checks: story clears hold extra checks (sent with the clear) instead of handing items out
    surplus, firm_room = len(wanted) + len(upgrades) + len(weapons) - slots, 0
    if world.capped:  # some checks take no progression (rules.keep_progression_reachable): the rest must have the room
        need = sum(classify(world, n) == ItemClassification.progression for n in wanted + upgrades + weapons)
        firm = sum(not uncertain_check(loc.name) for loc in world.multiworld.get_unfilled_locations(world.player))
        firm_room = need + CAPPED_ROOM - firm
    slots += add_bonus_checks(world, surplus, firm_room)
    core = wanted[:slots]
    for name in wanted[slots:]:
        world.push_precollected(create_item(world, name))
    room = slots - len(core)
    extra = upgrades + weapons
    world.random.shuffle(extra)
    optional = extra[:room]
    for name in extra[room:]:
        world.push_precollected(create_item(world, name))

    filler_count = room - len(optional)
    names = core + optional + [get_filler_item_name(world) for _ in range(filler_count)]
    world.multiworld.itempool += [create_item(world, n) for n in names]
