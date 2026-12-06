"""The Tracker tab's live player marker (user, 2026-12-04: "display a player position marker that looks similar to the
one ingame ... and have it update live"): where the hero is and which way it faces, read from the game."""
import math
import struct
import unittest

from ..client import live_hook as H
from ..client.tracker import place_stage


class Memory:
    """A few pages of fake guest memory (unwritten bytes read as zero)."""

    def __init__(self) -> None:
        self.pages: dict[int, bytearray] = {}
        self.shift = 0

    def write(self, addr: int, data: bytes) -> None:
        for i, b in enumerate(data):
            self.pages.setdefault((addr + i) >> 12, bytearray(4096))[(addr + i) & 0xFFF] = b

    def read(self, addr: int, n: int) -> bytes:
        return bytes(self.pages[a >> 12][a & 0xFFF] if a >> 12 in self.pages else 0 for a in range(addr, addr + n)) \
            if n <= 0x10000 else b"".join(self.read(a, min(0x10000, addr + n - a)) for a in range(addr, addr + n, 0x10000))


HOLDER = 0x22_8000_0000
CHARS = 0x22_8001_0000  # the party's character objects (0x6D0 apart)


def game(party=((1, 1000.0, 2000.0, 0.0), (3, 1300.0, 2100.0, 1.0)), me: int = 0) -> H.LiveGame:
    """A mission whose party slots hold (hero id, x, z, game angle) each; you control slot `me`."""
    mem = Memory()
    mem.write(H.BATTLE, struct.pack("<Q", HOLDER))
    for slot, (hero, x, z, angle) in enumerate(party):
        mem.write(CHARS + slot * H.CHAR_STRIDE, struct.pack("<2I", slot, hero))
        rec = HOLDER + H.PARTY_TABLE + slot * H.PARTY_STRIDE
        mem.write(rec, struct.pack("<3f", x, 50.0, z))
        mem.write(rec + H.PARTY_ANGLE, struct.pack("<f", angle))
        mem.write(rec + H.PARTY_SLOT, struct.pack("<I", slot))
    live = H.LiveGame(mem)
    live._battle_character = lambda: CHARS + me * H.CHAR_STRIDE  # (in a mission)
    return live


class PlayerMarkerTests(unittest.TestCase):
    def test_position_of_the_controlled_hero(self) -> None:
        self.assertEqual(game().player_position(), (1000.0, 50.0, 2000.0))
        self.assertEqual(game(me=1).player_position(), (1300.0, 50.0, 2100.0))  # (switched: not slot 1)

    def test_no_position_outside_missions(self) -> None:
        live = game()
        live._battle_character = lambda: None
        self.assertIsNone(live.player_position())
        self.assertIsNone(live.party())

    def test_every_party_slot_with_its_heading(self) -> None:
        """(user, 2026-12-05: "it should display all characters with the correct arrow color ... live updates for all
        4 character positions")"""
        party = ((1, 1000.0, 2000.0, 0.0), (3, 1300.0, 2100.0, math.pi / 2), (2, 900.0, 1500.0, math.pi),
                 (17, 700.0, 2500.0, -math.pi / 2))
        me, heroes = game(party, me=2).party()
        self.assertEqual(me, 2)
        self.assertEqual([(s, x, z) for s, x, _y, z, _h in heroes],
                         [(0, 1000.0, 2000.0), (1, 1300.0, 2100.0), (2, 900.0, 1500.0), (3, 700.0, 2500.0)])
        # game angle 0 = down the map (+z), pi/2 = right (+x); heading = atan2(dz, dx)
        for (_s, _x, _y, _z, heading), (dx, dz) in zip(heroes, ((0, 1), (1, 0), (0, -1), (-1, 0))):
            self.assertAlmostEqual(math.cos(heading), dx, places=5)
            self.assertAlmostEqual(math.sin(heading), dz, places=5)

    def test_empty_slots_are_left_out(self) -> None:
        _me, heroes = game(((1, 1000.0, 2000.0, 0.0), (0, 1300.0, 2100.0, 0.0), (2, 900.0, 1500.0, 0.0))).party()
        self.assertEqual([s for s, *_rest in heroes], [0, 2])

    def test_marker_shows_on_maps_of_the_same_stage(self) -> None:
        self.assertEqual(place_stage("Road to the Ancient Lab"), place_stage("EX Liberate the Ancient Lab"))
        self.assertIsNone(place_stage(None))
        self.assertIsNone(place_stage("Quests"))


if __name__ == "__main__":
    unittest.main()
