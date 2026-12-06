"""XP multiplier (user, 2026-12-04: "an XP multiplier value that checks can increase"): game mod hook + XP Boost items."""
import pkgutil
import struct
import unittest

from .test_basic import AoCTestBase


class TestXpBoostItems(AoCTestBase):
    options = {"xp_boosts": 3, "xp_boost_percent": 100}

    def test_boosts_in_the_pool_and_slot_data(self) -> None:
        names = [i.name for i in self.multiworld.itempool if i.player == self.player]
        names += [i.name for i in self.multiworld.precollected_items[self.player]]
        self.assertEqual(names.count("XP Boost"), 3)
        data = self.world.fill_slot_data()
        self.assertEqual(data["xp_boost_percent"], 100)
        self.assertEqual(data["upgrade_copies"]["XP Boost"], 3)

    def test_session_multiplier(self) -> None:
        import json
        from ..client.session import Session
        s = Session(json.loads(json.dumps(self.world.fill_slot_data())))
        self.assertEqual(s.xp_multiplier(), 1.0)  # (user 2026-12-04: starts at 1, checks add to it)
        s.apply_received_item_names(["XP Boost", "XP Boost"])
        self.assertEqual(s.xp_multiplier(), 3.0)
        s.apply_received_item_names(["XP Boost"] * 5)  # never past the seed's copies
        self.assertEqual(s.xp_multiplier(), 4.0)


class TestOlderSeed(AoCTestBase):
    def test_no_option_means_the_games_own_xp(self) -> None:
        import json
        from ..client.session import Session
        data = json.loads(json.dumps(self.world.fill_slot_data()))
        data.pop("xp_boost_percent")
        data["upgrade_copies"].pop("XP Boost")
        s = Session(data)
        s.apply_received_item_names(["XP Boost"])
        self.assertEqual(s.xp_multiplier(), 1.0)


class PatchTests(unittest.TestCase):
    def test_patch_holds_the_hook_and_a_neutral_multiplier(self) -> None:
        from ..client.rune_mod import XP_HOOK, XP_HOOK_CODE, XP_MULTIPLIER
        data = pkgutil.get_data("worlds.hyrule_warriors_aoc.client", "rune_mod.ips")
        recs, i = {}, 5
        while data[i:i + 4] != b"EEOF":
            off, n = int.from_bytes(data[i:i + 4], "big"), int.from_bytes(data[i + 4:i + 6], "big")
            recs[off - 0x100] = data[i + 6:i + 6 + n]
            i += 6 + n
        self.assertEqual(recs[XP_HOOK], XP_HOOK_CODE)
        self.assertEqual(recs[XP_MULTIPLIER], struct.pack("<f", 1.0))  # without the client: the game's own XP
        self.assertEqual(recs[0xA49A74][3] & 0xFC, 0x14)  # the same multiplier on weapon fusion XP: a branch (b)
        self.assertFalse({0xCF0D4C, 0xEBF81C} & set(recs))  # not the Training Camp: it sells a chosen level (user)


if __name__ == "__main__":
    unittest.main()


class TestSeedFromBeforeTonight(AoCTestBase):
    """A seed generated on 2026-12-03 (the user's running room): its slot data has none of the 0.9.95 keys added on
    2026-12-04. The current client must load it and keep the old behaviour (user: "make sure my old run ... can still
    work")."""
    options = {"enemy_randomizer": "shuffled", "ally_randomizer": "vanilla"}

    def test_loads_without_new_keys(self) -> None:
        import json
        from ..client.session import Session
        data = json.loads(json.dumps(self.world.fill_slot_data()))
        for key in ("xp_boost_percent", "keep_lab_guardian"):
            data.pop(key, None)
        data["upgrade_copies"].pop("XP Boost", None)
        s = Session(data)
        self.assertEqual(s.xp_multiplier(), 1.0)
        self.assertTrue(s.keep_lab_guardian)
        self.assertTrue(s.ids)
