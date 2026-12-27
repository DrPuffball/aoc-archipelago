"""Enemy randomizer tables (2026-11-28). The game mod (client/rune_mod.ips, make_rune_patch.py ENEMY_HOOKS) rewrites a
mission's unit-table rows while the mission loads, from a 120-row table the client writes before the mission starts
(ENEMY_TABLE in the game's memory): per row 8 bytes, u32 expected unit id | new unit id << 16, then u32 new class. A
row only changes when its unit id is the expected one, so a table left over from another mission changes nothing.

Tiers (data_enemies.POOL): regular, elite and boss; an enemy only ever becomes another of its own tier (with
mix_enemy_tiers: regular, or elite and boss together).
- shuffled: one mapping per seed from enemy type (name) to another type of the same tier, used in every mission.
- randomized: every row gets its own random type from its tier (seeded by the seed, the mission and the row).
The variant of the new type is the one whose HP is closest to the original's, so weak and strong copies stay so.

A row is a leader (its unit id) and a squad: the row's class is a squad template whose member unit fills the escort
slots (data_enemies.SQUAD_MEMBER; the game copies it in at load, so changing only the leader left Moblin escorts
around a new leader [user's run, 2026-11-29]). Escorts are regular enemies and change too: shuffled maps their type
like any other; randomized gives a regular leader's squad the leader's new type and an elite or boss leader's escorts
a random regular type of their own. The class written is the template whose member is the new escort type.

Allies (data_enemies.ALLY_ROWS: soldiers, captains, story characters fighting with you; never your party) have an
option of their own with the same modes and tiers, seeded apart from the enemies'.

mix_enemy_tiers (user, 2026-12-05: "allow all types to randomize and bypass the categories", except the army /
lock-on split): elites and bosses become one "lock_on" group; regular enemies (the army, no lock-on) stay their own."""
from __future__ import annotations

import random
import struct

from ..data_enemies import ALLY_ROWS, DLC_ONLY, MISSION_ROWS, POOL, SQUAD_MEMBER
from ..data_enemy_goals import DEFEAT_ALL_ROWS, KO_GOALS, SAME_TYPE_ROWS

POOL_TIER = {name: tier for name, tier, _hp, _cls in POOL.values()}  # (a type name belongs to one tier)

ROWS = 120
TABLE_SIZE = ROWS * 8
MODES = ("vanilla", "shuffled", "randomized")


LOCK_ON = "lock_on"  # elite + boss, with mix_enemy_tiers


def group(tier: str, mixed: bool = False) -> str:
    """The group an enemy changes within: its tier, or with mix_enemy_tiers every lock-on tier (elite, boss) together;
    regular enemies (the army) always stay regular."""
    return LOCK_ON if mixed and tier != "regular" else tier


def _types(dlc: bool = True, mixed: bool = False) -> dict[str, dict[str, list[int]]]:
    """tier -> type name -> unit ids of that type (variants). Without the Expansion Pass (dlc False) the units only
    its missions use (data_enemies.DLC_ONLY: its new Wizzrobes, Moblin variants, unnamed DLC units...) are left out,
    so a base-game mission never gets a unit the game may not have (user, 2026-12-05)."""
    out: dict[str, dict[str, list[int]]] = {}
    for unit, (name, tier, _hp, _cls) in sorted(POOL.items()):
        if dlc or unit not in DLC_ONLY:
            out.setdefault(group(tier, mixed), {}).setdefault(name, []).append(unit)
    return out


_TYPES = {(d, m): _types(d, m) for d in (True, False) for m in (False, True)}


def types(dlc: bool = True, mixed: bool = False) -> dict[str, dict[str, list[int]]]:
    return _TYPES[(bool(dlc), bool(mixed))]


def _variant(name: str, tier: str, hp: int, dlc: bool = True, mixed: bool = False) -> int:
    """The unit id of type `name` whose HP is closest to `hp` (ties: the lower id)."""
    return min(types(dlc, mixed)[group(tier, mixed)][name], key=lambda u: (abs(POOL[u][2] - hp), u))


def _classes(dlc: bool = True) -> dict[str, list[int]]:
    """regular type name -> the squad classes whose escorts are that type."""
    out: dict[str, list[int]] = {}
    for cls, member in sorted(SQUAD_MEMBER.items()):
        if member in POOL and POOL[member][1] == "regular" and (dlc or member not in DLC_ONLY):
            out.setdefault(POOL[member][0], []).append(cls)
    return out


SQUADS = _classes()
SQUADS_NO_DLC = _classes(False)


def new_class(cls: int, escort_type: str | None, dlc: bool = True) -> int:
    """The class whose escorts are `escort_type`, the variant closest in HP to the original escorts (the same class
    when the original escorts aren't a pool enemy or no template has that type)."""
    squads = SQUADS if dlc else SQUADS_NO_DLC
    member = SQUAD_MEMBER.get(cls)
    if member not in POOL or not escort_type or escort_type not in squads or POOL[member][0] == escort_type:
        return cls
    hp = POOL[member][2]
    return min(squads[escort_type], key=lambda c: (abs(POOL[SQUAD_MEMBER[c]][2] - hp), c))


def escort_type(cls: int, leader_old: int, leader_new: int, mode: str, seed: str, record: int, row: int,
                mapping: dict[str, str] | None, dlc: bool = True, mixed: bool = False) -> str | None:
    """The type the row's escorts become (None = they stay)."""
    member = SQUAD_MEMBER.get(cls)
    if member not in POOL or POOL[member][1] != "regular":
        return None
    if mode == "shuffled":
        return (mapping or type_map(seed, dlc=dlc, mixed=mixed)).get(POOL[member][0])
    if leader_old in POOL and POOL[leader_old][1] == "regular" and leader_new in POOL:
        return POOL[leader_new][0]  # a regular squad stays one type: its leader's
    return random.Random(f"{seed}:escort:{record}:{row}").choice(sorted(types(dlc)["regular"]))  # (row: unique per side)


def type_map(seed: str, side: str = "enemy", dlc: bool = True, mixed: bool = False) -> dict[str, str]:
    """shuffled: type name -> new type name, a permutation inside each tier (seeded; enemies and allies apart). A type
    only the Expansion Pass has (without the DLC) maps to itself and is never a target. mixed: inside each group
    (regular; elite and boss together)."""
    rng = random.Random(f"{seed}:enemy types" if side == "enemy" else f"{seed}:{side} types")
    out = {}
    pool = types(dlc, mixed)
    for tier in sorted(pool):
        names = sorted(pool[tier])
        shuffled = names[:]
        rng.shuffle(shuffled)
        out.update(zip(names, shuffled))
    return out


def new_unit(unit: int, mode: str, seed: str, record: int, row: int, mapping: dict[str, str] | None = None,
             dlc: bool = True, mixed: bool = False) -> int:
    """The unit id that replaces `unit` in mission `record`, row `row` (the same id when nothing changes)."""
    if unit not in POOL or mode not in ("shuffled", "randomized"):
        return unit
    name, tier, hp, _cls = POOL[unit]
    pool = types(dlc, mixed)
    tier_group = group(tier, mixed)
    if name not in pool.get(tier_group, {}):
        return unit  # (an Expansion Pass-only type, without the DLC: left as it is)
    if mode == "shuffled":
        target = (mapping or type_map(seed, dlc=dlc, mixed=mixed))[name]
    else:
        target = random.Random(f"{seed}:enemy:{record}:{row}").choice(sorted(pool[tier_group]))
    return unit if target == name else _variant(target, POOL_TIER[target], hp, dlc, mixed)


FINAL_MISSION_RECORD, FINAL_BOSS = 28, "Calamity Ganon"  # The Future of Hyrule (keep_final_boss)
LAB_MISSION_RECORD, LAB_GUARDIAN = 2, "Guardian"  # Road to the Ancient Lab (keep_lab_guardian; user 2026-12-04)
# Missions whose allies always stay as they are: they must follow you to marked spots, and an ally turned into some
# other unit type can't (user, 2026-12-17: EX The Princess and the King, record 305, its captains and soldiers).
KEEP_ALLY_RECORDS = frozenset({305})
# Enemy rows that always stay as they are: units the mission script spawns mid-mission (unit-table column 2 != 0) in
# missions where the script needs them - a randomized one never appeared and the mission locked up (user, 2026-12-20):
# Water and Fire (record 18: the enemies you defeat to break the malice eyes) and The Future of Hyrule (record 28: the
# four Blights, Harbinger Ganon and the rest that spawn there; Calamity Ganon follows keep_final_boss). Most mid-mission spawns elsewhere change without trouble.
# The Future of Hyrule, 2026-12-21: with only those rows kept the Blights still never came (the live table showed
# them untouched; a unit placed from the start - hidden ones beside Astor and the Blights' spots - must set them off),
# so every enemy there stays as it is except Calamity Ganon (keep_final_boss decides him).
# Water and Fire, 2026-12-21: the same again (the malice-eye enemies still never came with only their rows kept), so
# every enemy there stays as it is too.
KEEP_ENEMY_ROWS = {
    18: frozenset(r for r, _u, _c in MISSION_ROWS.get(18, ())),
    FINAL_MISSION_RECORD: frozenset(r for r, u, _c in MISSION_ROWS.get(FINAL_MISSION_RECORD, ()) if POOL[u][0] != FINAL_BOSS),
}

# Goals that count enemies (Discord report and user, 2026-12-26: "defeat X of enemy Y" missions often couldn't be finished):
# the scripts wait for a number of KOs or for a list of units (data_enemy_goals, read from the scripts).
# - KO_GOALS: smaller squads can leave too few enemies (Lizalfos Infestation: 295 KOs from 60 squads), so every regular
#   enemy and every squad there stays; elites and bosses still change.
# - DEFEAT_ALL_ROWS: regular enemies of one type that must all be defeated stay as they are.
# - SAME_TYPE_ROWS: elites and bosses of one type that must all be defeated still change, all to one new type
#   ("randomized" would give each its own while the goal names one).
SAME_TYPE_KEY = {(record, row): min(rows) for record, groups in SAME_TYPE_ROWS.items()
                 for rows in groups.values() for row in rows}


def table(record: int, mode: str, seed: str, ally_mode: str = "vanilla", keep_final_boss: bool = True,
          keep_lab_guardian: bool = True, dlc: bool = True, mixed: bool = False) -> bytes:
    """The 960-byte table for mission `record`: enemies by `mode`, allies by `ally_mode` (all zeros = no change).
    keep_final_boss: Calamity Ganon's rows in The Future of Hyrule stay as they are. keep_lab_guardian: the same for
    the Guardian in Road to the Ancient Lab. dlc: the seed includes the Expansion Pass and the game has it; without it
    no Expansion Pass-only unit is ever chosen. mixed: mix_enemy_tiers (elites and bosses change into each other)."""
    words = [0] * (ROWS * 2)
    for side, side_mode, rows in (("enemy", mode, MISSION_ROWS), ("ally", ally_mode, ALLY_ROWS)):
        if side_mode not in ("shuffled", "randomized"):
            continue
        side_seed = seed if side == "enemy" else f"{seed}:allies"
        mapping = type_map(seed, side, dlc, mixed) if side_mode == "shuffled" else None
        if side == "ally" and record in KEEP_ALLY_RECORDS:
            continue
        for row, unit, cls in rows.get(record, ()):
            if side == "enemy" and row in KEEP_ENEMY_ROWS.get(record, ()):
                continue
            if keep_final_boss and record == FINAL_MISSION_RECORD and POOL[unit][0] == FINAL_BOSS:
                continue
            if keep_lab_guardian and side == "enemy" and record == LAB_MISSION_RECORD and POOL[unit][0] == LAB_GUARDIAN:
                continue
            ko_goal = side == "enemy" and record in KO_GOALS
            if side == "enemy" and POOL[unit][1] == "regular" and (ko_goal or row in DEFEAT_ALL_ROWS.get(record, ())):
                continue
            type_row = SAME_TYPE_KEY.get((record, row), row) if side == "enemy" else row
            new = new_unit(unit, side_mode, side_seed, record, type_row, mapping, dlc, mixed)
            cls_new = cls if ko_goal else new_class(
                cls, escort_type(cls, unit, new, side_mode, side_seed, record, row, mapping, dlc, mixed), dlc)
            if new != unit or cls_new != cls:
                words[2 * row] = (unit & 0xFFFF) | (new << 16)
                words[2 * row + 1] = cls_new
    return struct.pack(f"<{ROWS * 2}I", *words)
