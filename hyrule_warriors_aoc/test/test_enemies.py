"""Enemy randomizer (2026-11-28): tiers kept, shuffled = one type mapping, randomized = per enemy, the table format the
game mod reads, the option and the client loop."""
import struct
import unittest
from types import SimpleNamespace

from ..client import enemies as E
from ..data_enemies import ALLY_ROWS, MISSION_ROWS, POOL, SQUAD_MEMBER


def changes(record, mode, seed, ally_mode="vanilla"):
    words = struct.unpack(f"<{E.ROWS * 2}I", E.table(record, mode, seed, ally_mode))
    return {row: (words[2 * row] & 0xFFFF, words[2 * row] >> 16, words[2 * row + 1])
            for row in range(E.ROWS) if words[2 * row]}


class EnemyTableTests(unittest.TestCase):
    def test_vanilla_is_empty(self) -> None:
        self.assertEqual(E.table(26, "vanilla", "s"), bytes(E.TABLE_SIZE))
        self.assertEqual(len(E.table(26, "randomized", "s")), E.TABLE_SIZE)

    def test_every_change_keeps_the_tier_and_the_expected_id(self) -> None:
        for mode in ("shuffled", "randomized"):
            for record in MISSION_ROWS:
                rows = {r: (u, c) for r, u, c in MISSION_ROWS[record]}
                for row, (old, new, cls) in changes(record, mode, "seed-a").items():
                    self.assertEqual(rows[row][0], old)
                    self.assertEqual(POOL[old][1], POOL[new][1], (record, row, mode))
                    member_old, member_new = SQUAD_MEMBER.get(rows[row][1]), SQUAD_MEMBER.get(cls)
                    if cls != rows[row][1]:  # escorts changed: still regular enemies
                        self.assertEqual(POOL[member_new][1], "regular")
                        self.assertEqual(POOL[member_old][1], "regular")

    def test_escorts_follow_their_squad(self) -> None:
        # (user's run, 2026-11-29: Moblins named Electric Guardian - the leader changed, its escorts didn't)
        # (missions with a KO goal keep their squads on purpose: EnemyGoalTests)
        mapping = E.type_map("seed-e")
        for record in MISSION_ROWS:
            if record in E.KO_GOALS:
                continue
            rows = {r: (u, c) for r, u, c in MISSION_ROWS[record]}
            for mode in ("shuffled", "randomized"):
                for row, (old, new, cls) in changes(record, mode, "seed-e").items():
                    member_old, member_new = SQUAD_MEMBER.get(rows[row][1]), SQUAD_MEMBER.get(cls)
                    if member_old in POOL and POOL[member_old][1] == "regular" and member_new in POOL:
                        if mode == "shuffled":
                            want = mapping[POOL[member_old][0]]
                            if want in E.SQUADS:
                                self.assertEqual(POOL[member_new][0], want)
                        elif POOL[old][1] == "regular" and POOL[new][0] in E.SQUADS:
                            self.assertEqual(POOL[member_new][0], POOL[new][0])  # one type per regular squad

    def test_allies_have_their_own_option(self) -> None:
        record = next(r for r in ALLY_ROWS if len(ALLY_ROWS[r]) > 5)
        ally_rows = {r for r, _u, _c in ALLY_ROWS[record]}
        self.assertFalse(set(changes(record, "randomized", "s")) & ally_rows)  # enemies only
        both = changes(record, "vanilla", "s", "randomized")
        self.assertTrue(set(both) <= ally_rows and both)
        for row, (old, new, _cls) in both.items():
            self.assertEqual(POOL[old][1], POOL[new][1])
        self.assertFalse({u for v in MISSION_ROWS.values() for _r, u, _c in v} & set(range(1, 22)))  # heroes stay

    def test_shuffled_maps_each_type_to_one_type_everywhere(self) -> None:
        seen = {}
        for record in MISSION_ROWS:
            for _row, (old, new, _cls) in changes(record, "shuffled", "seed-b").items():
                self.assertEqual(seen.setdefault(POOL[old][0], POOL[new][0]), POOL[new][0])
        targets = list(seen.values())
        self.assertGreater(len(seen), 20)
        self.assertEqual(len(set(E.type_map("seed-b").values())), len(E.type_map("seed-b")))  # a permutation
        self.assertTrue(targets)

    def test_randomized_differs_per_enemy_and_is_seeded(self) -> None:
        a = changes(26, "randomized", "seed-c")
        self.assertEqual(a, changes(26, "randomized", "seed-c"))
        self.assertNotEqual(a, changes(26, "randomized", "seed-d"))
        by_type = {}
        for row, (old, new, _cls) in a.items():
            by_type.setdefault(POOL[old][0], set()).add(POOL[new][0])
        self.assertTrue(any(len(v) > 1 for v in by_type.values()))  # same original type, different new types

    def test_tiers_cover_the_planned_types(self) -> None:
        tiers = {}
        for name, tier, _hp, _cls in POOL.values():
            tiers.setdefault(tier, set()).add(name)
        self.assertLessEqual({"Bokoblin", "Silver Lizalfos", "Electric Keese", "Yiga Footsoldier", "Hylian Soldier"},
                             tiers["regular"])
        self.assertLessEqual({"Moblin", "Stone Talus", "Hinox", "Lynel", "Fire Wizzrobe", "Guardian", "Molduga",
                              "Yiga Blademaster", "Hylian Captain"}, tiers["elite"])
        self.assertLessEqual({"Fireblight Ganon", "Astor", "Master Kohga", "Harbinger Ganon"}, tiers["boss"])
        self.assertFalse(tiers["regular"] & tiers["elite"] or tiers["elite"] & tiers["boss"])


class ExpansionPassTests(unittest.TestCase):
    """User, 2026-12-05: "make sure the DLC is installed, otherwise have them default to non DLC types"."""

    def test_expansion_pass_missions_have_their_own_rows(self) -> None:
        # The scenario slots after the story are two later than the record order (tools/enemy_rando/units.slot):
        # with the old order EX Battle of Goponga Village had 3 rows and EX Searching Hyrule Forest another
        # mission's (Mipha and Sidon's) [found in game, 2026-12-05].
        self.assertGreater(len(MISSION_ROWS[301]), 50)
        self.assertIn("Rito Captain", {POOL[unit][0] for _row, unit, _cls in ALLY_ROWS[303]})
        self.assertIn("Stalkoblin", {POOL[unit][0] for _row, unit, _cls in MISSION_ROWS[303]})
        self.assertIn("Monk Maz Koshia", {POOL[unit][0] for _row, unit, _cls in MISSION_ROWS[186]})  # Trial of the Ancients
        for record in (300, 301, 302, 303, 304, 305, 306, 307):
            self.assertIn(record, MISSION_ROWS)

    def test_a_type_name_belongs_to_one_tier(self) -> None:
        # (shuffled maps type names across all tiers: one name in two tiers would get the other tier's target)
        tiers: dict[str, set[str]] = {}
        for name, tier, _hp, _cls in POOL.values():
            tiers.setdefault(name, set()).add(tier)
        self.assertEqual({n: t for n, t in tiers.items() if len(t) > 1}, {})
        self.assertEqual(POOL[128][:2], ("Yiga Captain", "elite"))  # the allied Yiga captain (EX The Yiga Clan's Retreat)

    def test_without_the_dlc_no_expansion_pass_unit_is_chosen(self) -> None:
        from ..data_enemies import DLC_ONLY
        self.assertTrue(DLC_ONLY)
        for mode in ("shuffled", "randomized"):
            for record in sorted(set(MISSION_ROWS) | set(ALLY_ROWS)):
                if record >= 300:
                    continue  # (Expansion Pass missions themselves can't be played without it)
                words = struct.unpack(f"<{E.ROWS * 2}I", E.table(record, mode, "seed-d", mode, dlc=False))
                for row in range(E.ROWS):
                    if words[2 * row]:
                        self.assertNotIn(words[2 * row] >> 16, DLC_ONLY, (record, row, mode))
                        self.assertNotIn(SQUAD_MEMBER.get(words[2 * row + 1]), DLC_ONLY, (record, row, mode))

    def test_with_the_dlc_its_types_are_in_the_mix(self) -> None:
        from ..data_enemies import DLC_ONLY
        chosen = set()
        for record in MISSION_ROWS:
            words = struct.unpack(f"<{E.ROWS * 2}I", E.table(record, "randomized", "seed-d", dlc=True))
            chosen |= {words[2 * r] >> 16 for r in range(E.ROWS) if words[2 * r]}
        self.assertTrue(chosen & DLC_ONLY)
        self.assertIn("Meteo Wizzrobe", E.types(True)["elite"])
        self.assertNotIn("Meteo Wizzrobe", E.types(False)["elite"])

    def test_client_uses_dlc_units_only_with_the_seed_and_the_game_having_it(self) -> None:
        from unittest import mock
        from ..client.ap_client import AoCContext
        ctx = AoCContext.__new__(AoCContext)
        ctx.session = SimpleNamespace(include_dlc=False)
        self.assertFalse(ctx.enemies_dlc())  # the YAML leaves the DLC out, or /no_dlc
        for missing, want in (([], True), (["Pulse of the Ancients"], False)):
            ctx.session, ctx._enemies_dlc = SimpleNamespace(include_dlc=True), None
            with mock.patch("worlds.hyrule_warriors_aoc.client.dlc.missing_waves", return_value=missing):
                self.assertEqual(ctx.enemies_dlc(), want)


class TypeLimitTests(unittest.TestCase):
    """0.9.106: a mission with too many unit types never finishes loading unless the game has the bigger texture memory."""

    def loaded(self, record, data=None):
        words = struct.unpack(f"<{E.ROWS * 2}I", data or bytes(E.TABLE_SIZE))
        out = set()
        for rows in (MISSION_ROWS, ALLY_ROWS):
            for row, unit, cls in rows.get(record, ()):
                if words[2 * row] or words[2 * row + 1]:
                    unit, cls = words[2 * row] >> 16, words[2 * row + 1]
                out |= E._row_types(unit, cls)
        return out

    def test_every_mission_stays_near_the_limit(self) -> None:
        over = 0
        for record in sorted(set(MISSION_ROWS) | set(ALLY_ROWS)):
            limit = max(E.MAX_TYPES, len(self.loaded(record)))
            for mode in ("shuffled", "randomized"):
                for k in range(4):
                    n = len(self.loaded(record, E.table(record, mode, f"s{k}", mode, dlc=bool(k % 2), mixed=k > 1)))
                    self.assertLessEqual(n, limit + 2, (record, mode, k))
                    over += n > limit
        self.assertLess(over, 40)

    def test_small_missions_and_big_memory_keep_every_random_type(self) -> None:
        changed = 0
        for record in MISSION_ROWS:
            free, held = (E.table(record, "randomized", "s", "randomized", max_types=n) for n in (E.NO_LIMIT, E.MAX_TYPES))
            if len(self.loaded(record, free)) <= E.MAX_TYPES:
                self.assertEqual(free, held, record)
            else:
                changed += 1
        self.assertGreater(changed, 10)
        self.assertGreater(len(self.loaded(27, E.table(27, "randomized", "s", "randomized", max_types=E.NO_LIMIT))), 45)

    def test_shuffled_keeps_its_one_mapping(self) -> None:
        for record in MISSION_ROWS:
            for k in range(3):
                self.assertEqual(E.table(record, "shuffled", f"s{k}", "shuffled"),
                                 E.table(record, "shuffled", f"s{k}", "shuffled", max_types=E.NO_LIMIT), record)


class EnemyClientTests(unittest.TestCase):
    def make(self, mode_pref=None, slot_value=0, selection=(26, 2), hook=True, big=False):
        from ..client.ap_client import AoCContext
        ctx = AoCContext.__new__(AoCContext)
        ctx.enemies_pref = mode_pref
        ctx.session = SimpleNamespace(enemy_randomizer=slot_value, enemy_randomizer_fixed=True, ally_randomizer=0)
        ctx.room_seed, ctx.seed_name, ctx.slot = "room", "seed", 1
        ctx._enemies_written, ctx._enemies_at, ctx._enemies_dlc = None, 0.0, True
        written = []
        ctx.live = SimpleNamespace(enemy_hook_active=lambda: hook, big_texture_memory=lambda: big, map_selection=lambda: selection,
                                   enemy_table=lambda n: written[-1] if written else bytes(n),
                                   write_enemy_table=lambda data: written.append(data) or True)
        return ctx, written

    def test_mode_is_locked_to_the_seed(self) -> None:
        ctx, _ = self.make(slot_value=2)
        ctx.session.enemy_randomizer_fixed = True
        ctx.enemies_pref = "vanilla"  # (a setting left on this PC) changes nothing for a seed with the option
        self.assertEqual(ctx.enemies_mode(), "randomized")
        ctx.session.enemy_randomizer_fixed = False  # a seed from before the option: the PC's setting
        ctx.enemies_pref = "shuffled"
        self.assertEqual(ctx.enemies_mode(), "shuffled")

    def test_allies_locked_or_pc_setting_for_old_seeds(self) -> None:
        from unittest import mock
        ctx, _ = self.make(slot_value=0)
        ctx.session.ally_randomizer = 2
        with mock.patch("worlds.hyrule_warriors_aoc.client.settings.load_settings",
                        return_value={"ally_randomizer": "shuffled"}):
            self.assertEqual(ctx.allies_mode(), "randomized")  # a 0.9.95 seed: its YAML
            ctx.session.enemy_randomizer_fixed = False  # an older seed: the PC's setting
            self.assertEqual(ctx.allies_mode(), "shuffled")

    def test_tick_writes_the_mission_under_the_cursor_once(self) -> None:
        ctx, written = self.make(slot_value=1)
        ctx._enemies_tick()
        self.assertEqual(written, [E.table(26, "shuffled", "room:1")])
        ctx._enemies_at = 0.0
        ctx._enemies_tick()
        self.assertEqual(len(written), 1)

    def test_type_limit_follows_the_texture_memory(self) -> None:
        for big, limit in ((False, E.MAX_TYPES), (True, E.NO_LIMIT)):
            ctx, written = self.make(slot_value=2, selection=(27, 2), big=big)
            ctx.session.ally_randomizer = 2
            ctx._enemies_tick()
            self.assertEqual(written, [E.table(27, "randomized", "room:1", "randomized", max_types=limit)])
        self.assertNotEqual(E.table(27, "randomized", "room:1", "randomized"), written[0])

    def test_vanilla_clears_and_no_hook_does_nothing(self) -> None:
        ctx, written = self.make(mode_pref="vanilla")
        ctx._enemies_written = b"x"
        ctx._enemies_tick()
        self.assertEqual(written, [bytes(E.TABLE_SIZE)])
        ctx, written = self.make(slot_value=2, hook=False)
        ctx._enemies_tick()
        self.assertEqual(written, [])

    def test_option_and_slot_data(self) -> None:
        from ..options import EnemyRandomizer
        self.assertEqual((EnemyRandomizer.option_vanilla, EnemyRandomizer.option_shuffled,
                          EnemyRandomizer.option_randomized, EnemyRandomizer.default), (0, 1, 2, 1))
        from ..options import AllyRandomizer
        self.assertEqual(AllyRandomizer.default, 0)  # (user, 2026-12-03: enemies shuffled, allies off by default)


class EnemyLogicTests(unittest.TestCase):
    def test_enemy_dependent_checks_only_with_vanilla_enemies(self) -> None:
        from worlds.AutoWorld import call_all
        from BaseClasses import MultiWorld
        from Generate import get_seed_name
        from Options import PerGameCommonOptions
        from ..world import AgeOfCalamityWorld
        from test.general import setup_solo_multiworld
        for value, want in ((0, True), (1, False)):
            mw = setup_solo_multiworld(AgeOfCalamityWorld, ("generate_early",), seed=7)
            w = mw.worlds[1]
            w.options.enemy_randomizer.value = value
            w.options.enemy_defeat_checks.value = 1
            w.options.material_checks.value = 1
            w.generate_early()
            self.assertEqual(bool(w.checked_defeated), want)
            drops = {"Bokoblin Horn", "Moblin Guts", "Lynel Horn"}
            self.assertEqual(bool({m for m, _t in w.checked_gathered} & drops), want)


class FinalBossTests(unittest.TestCase):
    def test_calamity_ganon_stays_in_the_finale_by_default(self) -> None:
        from ..options import KeepFinalBoss
        self.assertEqual(KeepFinalBoss.default, 1)
        ganon = {r for r, u, _c in MISSION_ROWS[28] if POOL[u][0] == "Calamity Ganon"}
        self.assertTrue(ganon)
        for mode in ("shuffled", "randomized"):
            self.assertFalse(set(changes(28, mode, "s")) & ganon)
            words = struct.unpack(f"<{E.ROWS * 2}I", E.table(28, mode, "s", keep_final_boss=False))
            self.assertTrue(any(words[2 * r] for r in ganon))  # off: he can be swapped


class LabGuardianTests(unittest.TestCase):
    def test_road_to_the_ancient_lab_guardian_stays_by_default(self) -> None:
        from ..options import KeepLabGuardian
        self.assertEqual(KeepLabGuardian.default, 1)
        guardian = {r for r, u, _c in MISSION_ROWS[E.LAB_MISSION_RECORD] if POOL[u][0] == "Guardian"}
        self.assertTrue(guardian)
        for mode in ("shuffled", "randomized"):
            self.assertFalse(set(changes(E.LAB_MISSION_RECORD, mode, "s")) & guardian)
            self.assertTrue(set(changes(E.LAB_MISSION_RECORD, mode, "s")))  # the rest of the mission still changes
            swapped = False
            for seed in ("s", "t", "u", "v", "w", "x"):  # off: it can be swapped (some seed changes it)
                words = struct.unpack(f"<{E.ROWS * 2}I", E.table(E.LAB_MISSION_RECORD, mode, seed,
                                                                  keep_lab_guardian=False))
                swapped |= any(words[2 * r] for r in guardian)
            self.assertTrue(swapped)


class EnemyModTests(unittest.TestCase):
    def test_game_mod_has_both_hooks(self) -> None:
        from ..client.rune_mod import patch_bytes
        from .test_game_mod import records
        at = {a for a, _d in records(patch_bytes())}
        self.assertTrue({0x6DBA58, 0x75F8CC} <= at)


if __name__ == "__main__":
    unittest.main()


class MixEnemyTiersTests(unittest.TestCase):
    """User, 2026-12-05: an option (off by default) to bypass the tiers, except the army (no lock-on) stays apart from
    the enemies you can lock onto."""

    def mixed_changes(self, record, mode, seed, ally_mode="vanilla"):
        words = struct.unpack(f"<{E.ROWS * 2}I", E.table(record, mode, seed, ally_mode, mixed=True))
        return {row: (words[2 * row] & 0xFFFF, words[2 * row] >> 16) for row in range(E.ROWS) if words[2 * row]}

    def test_off_by_default(self) -> None:
        from ..options import MixEnemyTiers
        self.assertEqual(MixEnemyTiers.default, 0)
        self.assertEqual(E.table(26, "shuffled", "s"), E.table(26, "shuffled", "s", mixed=False))

    def test_army_stays_army_and_lock_on_crosses_tiers(self) -> None:
        crossed = set()
        for mode in ("shuffled", "randomized"):
            for seed in ("m1", "m2", "m3"):
                for record in MISSION_ROWS:
                    for _row, (old, new) in self.mixed_changes(record, mode, seed, mode).items():
                        self.assertEqual(POOL[old][1] == "regular", POOL[new][1] == "regular", (record, old, new))
                        if POOL[old][1] != POOL[new][1]:
                            crossed.add((POOL[old][1], POOL[new][1]))
        self.assertEqual(crossed, {("elite", "boss"), ("boss", "elite")})

    def test_shuffled_mixed_is_one_permutation(self) -> None:
        m = E.type_map("seed-x", dlc=True, mixed=True)
        self.assertEqual(sorted(m), sorted(m.values()))
        self.assertTrue(all((E.POOL_TIER[a] == "regular") == (E.POOL_TIER[b] == "regular") for a, b in m.items()))

    def test_no_dlc_still_holds_when_mixed(self) -> None:
        from ..data_enemies import DLC_ONLY
        for record in MISSION_ROWS:
            words = struct.unpack(f"<{E.ROWS * 2}I", E.table(record, "randomized", "d", "randomized", dlc=False,
                                                             mixed=True))
            for row in range(E.ROWS):
                old, new = words[2 * row] & 0xFFFF, words[2 * row] >> 16
                if words[2 * row] and new != old:  # (a DLC-only unit left as it is may still get new escorts)
                    self.assertNotIn(new, DLC_ONLY)


class EscortAlliesTests(unittest.TestCase):
    def test_princess_and_the_king_allies_never_change(self) -> None:
        """EX The Princess and the King (record 305): its allies must follow you to marked spots (user, 2026-12-17)."""
        allies = {r for r, _u, _c in ALLY_ROWS[305]}
        self.assertTrue(allies)
        for mode in ("shuffled", "randomized"):
            for seed in ("s", "t", "u", "v"):
                changed = set(changes(305, "vanilla", seed, mode))
                self.assertFalse(changed & allies)
                self.assertTrue(set(changes(305, mode, seed, mode)) - allies)  # its enemies still change
        self.assertTrue(set(changes(304, "vanilla", "s", "randomized")))  # other missions' allies still change


class EnemyGoalTests(unittest.TestCase):
    """Missions that count enemies stay possible (Discord report and user, 2026-12-26; data_enemy_goals)."""

    @staticmethod
    def changed(record, mode, seed="S", **kw):
        words = struct.unpack(f"<{E.ROWS * 2}I", E.table(record, mode, seed, **kw))
        return {r: (words[2 * r] >> 16, words[2 * r + 1]) for r in range(E.ROWS) if words[2 * r]}

    def test_ko_goal_missions_keep_their_army_and_squads(self) -> None:
        from ..data_enemy_goals import KO_GOALS
        self.assertEqual(KO_GOALS[191], 300)  # Lizalfos Infestation
        elites_changed = 0
        for record in KO_GOALS:
            rows = {r: (u, c) for r, u, c in MISSION_ROWS[record]}
            for mode in ("shuffled", "randomized"):
                for mixed in (False, True):
                    for row, (new, cls) in self.changed(record, mode, mixed=mixed).items():
                        self.assertNotEqual(POOL[rows[row][0]][1], "regular", (record, row))
                        self.assertEqual(cls, rows[row][1], (record, row))  # the same squad
                        elites_changed += 1
        self.assertGreater(elites_changed, 50)  # (big enemies there are still randomized)
        self.assertEqual(self.changed(191, "randomized"), {})

    def test_defeat_all_rows_stay(self) -> None:
        from ..data_enemy_goals import DEFEAT_ALL_ROWS
        for record, rows in DEFEAT_ALL_ROWS.items():
            for mode in ("shuffled", "randomized"):
                self.assertFalse(rows & set(self.changed(record, mode)), record)
        self.assertTrue(self.changed(138, "randomized"))  # Link: Spears: the enemies outside the goal still change

    def test_elites_of_one_goal_become_one_type(self) -> None:
        from ..data_enemy_goals import SAME_TYPE_ROWS
        seen = set()
        for record, groups in SAME_TYPE_ROWS.items():
            units = {r: u for r, u, _c in MISSION_ROWS[record]}
            for seed in ("A", "B", "C"):
                table = self.changed(record, "randomized", seed)
                for name, rows in groups.items():
                    self.assertEqual({POOL[units[r]][0] for r in rows}, {name})
                    names = {POOL[table[r][0] if r in table else units[r]][0] for r in rows}
                    self.assertEqual(len(names), 1, (record, name))
                    seen |= names
        self.assertGreater(len(seen), 15)


class ScriptSpawnTests(unittest.TestCase):
    def test_script_spawned_enemies_never_change(self) -> None:
        """Water and Fire's malice-eye enemies and The Future of Hyrule's Blights (user, 2026-12-20)."""
        for record, rows in E.KEEP_ENEMY_ROWS.items():
            self.assertTrue(rows <= {r for r, _u, _c in MISSION_ROWS[record]})
            for mode in ("shuffled", "randomized"):
                for seed in ("s", "t", "u", "v", "w"):
                    changed = set(changes(record, mode, seed))
                    self.assertFalse(changed & rows)
                    if record not in (18, 28):
                        self.assertTrue(changed)  # the rest of the mission still changes
                    else:  # (2026-12-21: the whole mission stays; in 28 but for Calamity Ganon with keep_final_boss off)
                        self.assertFalse(changed)
        blights = {r for r, u, _c in MISSION_ROWS[28] if POOL[u][0].endswith("blight Ganon")}
        self.assertEqual(len(blights), 4)
        self.assertTrue(blights <= E.KEEP_ENEMY_ROWS[28])
