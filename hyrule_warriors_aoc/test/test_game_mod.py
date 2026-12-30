"""The bundled game mod (client/rune_mod.ips) must work on Ryujinx as well as Eden (2026-11-20: its code caves sat in
the page padding after the text segment, which Ryujinx doesn't load; the first cave run crashed Ryujinx at boot)."""
import struct
import unittest

TEXT_END = 0x1B55930  # v1.4.1 main NSO: the text segment's real length (Ryujinx loads only this much)
RODATA = 0x1B56000  # the next segment


def records(data: bytes):
    """(address, bytes) of each IPS32 record (address = NSO offset - 0x100 header = module offset)."""
    assert data.startswith(b"IPS32") and data.endswith(b"EEOF")
    pos, out = 5, []
    while data[pos:pos + 4] != b"EEOF":
        offset = int.from_bytes(data[pos:pos + 4], "big")
        size = int.from_bytes(data[pos + 4:pos + 6], "big")
        out.append((offset - 0x100, data[pos + 6:pos + 6 + size]))
        pos += 6 + size
    return out


class GameModTests(unittest.TestCase):
    def setUp(self) -> None:
        from ..client.rune_mod import emulator_patch_bytes
        self.records = records(emulator_patch_bytes())

    def test_nothing_in_the_padding_after_the_text_segment(self) -> None:
        for at, data in self.records:
            self.assertFalse(at < RODATA and at + len(data) > TEXT_END,
                             f"patch at {at:#x} lands in the text page padding (zeros on Ryujinx)")

    def test_every_branch_into_the_mod_stays_in_the_text_segment(self) -> None:
        for at, data in self.records:
            if at >= TEXT_END:
                continue  # (data patches)
            for k in range(0, len(data) - 3, 4):
                word = struct.unpack_from("<I", data, k)[0]
                if word >> 26 in (0b000101, 0b100101):  # b / bl
                    imm = word & 0x3FFFFFF
                    target = at + k + ((imm - (1 << 26) if imm >> 25 else imm) << 2)
                    self.assertLess(target, TEXT_END, f"branch at {at + k:#x} to {target:#x}")

    def test_client_recognises_the_deathlink_hook(self) -> None:
        from ..client.rune_mod import DEATHLINK_HOOK, DEATHLINK_HOOK_CODE
        self.assertIn((DEATHLINK_HOOK, DEATHLINK_HOOK_CODE), [(at, d) for at, d in self.records])

    def test_battle_info_for_uncleared_missions(self) -> None:
        # the map panel's "Battle Info available" flag (+0x11d) stores 1 instead of state == 3 (cset w8, eq at 0xde9e00)
        self.assertIn((0xDE9E00, struct.pack("<I", 0x52800028)), self.records)


class FrameRateFixTests(unittest.TestCase):
    """Frame-rate fixes carried over from the PC port (2026-12-21, tools/selftest/make_rune_patch.py)."""

    def setUp(self) -> None:
        from ..client.rune_mod import patch_bytes
        self.records = records(patch_bytes())
        self.words = {}
        for at, data in self.records:
            for k in range(0, len(data) - 3, 4):
                self.words[at + k] = struct.unpack_from("<I", data, k)[0]

    def branch_target(self, at: int) -> int:
        word = self.words[at]
        self.assertIn(word >> 26, (0b000101, 0b100101), f"{at:#x} is no branch")
        imm = word & 0x3FFFFFF
        return at + ((imm - (1 << 26) if imm >> 25 else imm) << 2)

    def cave_words(self, start: int, limit: int = 40) -> list[int]:
        """The cave's instructions in run order, following its chain of branches to the next gap."""
        out, at = [], start
        while len(out) < limit and at in self.words:
            w = self.words[at]
            if w >> 26 == 0b000101 and self.branch_target(at) >= 0x1B00000:  # b to the next gap of the chain
                at = self.branch_target(at)
                continue
            out.append(w)
            at += 4
        return out

    def test_every_site_is_hooked_and_keeps_its_vanilla_path(self) -> None:
        # (site, original instruction): the cave runs the original when the frame step is 2.0 (the game's own 30)
        for site, original in ((0xA19C0, 0x1E380009), (0x14C950, 0x1E380029), (0x11F3C8, 0x1E390009),
                               (0x1903D0, 0x1E380022), (0x190A00, 0x1E380022)):
            cave = self.cave_words(self.branch_target(site))
            self.assertIn(original, cave, f"{site:#x}")
            self.assertIn(0x1E312200, cave, f"{site:#x}: fcmp s16, s17 (step against 2.0)")
            self.assertIn(0x5AC00231, cave, f"{site:#x}: rbit (the dither phase)")

    def test_slot_calls_skip_updates_without_whole_ticks(self) -> None:
        for site, func in ((0x747954, 0x754C20), (0x7479C8, 0x754DB0)):
            self.assertEqual(self.words[site] >> 26, 0b100101, f"{site:#x} stays a bl")
            cave = self.branch_target(site)
            self.assertIn(0xD65F03C0, self.cave_words(cave), "ret when there are no whole ticks")

    def test_battle_countdown_follows_whole_ticks(self) -> None:
        self.assertIn((0x74AEE4, struct.pack("<II", 0xD503201F, 0xD503201F)), self.records)

    def test_fixed_frame_time_follows_the_frame_step(self) -> None:
        for site in (0x1A6074, 0xFA8334):
            cave = self.cave_words(self.branch_target(site))
            self.assertIn(0x1E311821, cave, f"{site:#x}: fdiv s1, s1, s17 (step / 60)")

    def test_dither_hands_out_the_right_number_of_ticks(self) -> None:
        """The caves' arithmetic: n = trunc(objstep + phase), phase = (2 * bitreverse5(counter) + 1) / 64."""
        def phase(counter: int) -> float:
            rev = int(f"{counter & 31:05b}"[::-1], 2)
            return (2 * rev + 1) / 64
        for objstep in (0.25, 0.41, 0.5, 0.55, 1.0, 1.1, 1.6, 3.2):
            for start in (0, 7, 1000):
                total = sum(int(objstep + phase(c)) for c in range(start, start + 320))
                self.assertAlmostEqual(total / 320, objstep, delta=0.02, msg=f"step {objstep}")
        self.assertEqual(int(2.0 + phase(5)), 2)  # whole steps stay whole


if __name__ == "__main__":
    unittest.main()


class LoadingFixTests(unittest.TestCase):
    """The emulator-only part (2026-12-30): missions that never left the loading screen."""

    def test_only_in_the_emulator_patch_and_no_record_overlaps(self) -> None:
        from ..client import rune_mod
        base, both = records(rune_mod.patch_bytes()), records(rune_mod.emulator_patch_bytes())
        self.assertEqual(both[:len(base)], base)
        for site in (0x17D2AF8, 0x17CAFE8, 0x17CD104, 0xFEF028, 0xFEF394, 0x8AD9AC, 0x8AF328):
            # (the PC port's build checks that these are the game's own)
            self.assertNotIn(site, [at for at, _ in base], hex(site))
            self.assertIn(site, [at for at, _ in both], hex(site))
        used = [at + i for at, d in both for i in range(len(d))]
        self.assertEqual(len(used), len(set(used)))

    def test_the_counters_are_outside_the_ports_slots(self) -> None:
        from ..client.rune_mod import LOAD_WAITS
        self.assertGreaterEqual(LOAD_WAITS, 0x277BF10)  # (port: stamp up to 0x277BF00, two sizes after it)
        self.assertLessEqual(LOAD_WAITS + 8, 0x277C000)
