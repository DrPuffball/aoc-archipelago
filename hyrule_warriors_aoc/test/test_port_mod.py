"""The client tells the player when the PC port was built with another game mod than its own (2026-12-28)."""
import struct
import types
import unittest
from unittest import mock

from ..client import ap_client, rune_mod


def ips(*records) -> bytes:
    return b"IPS32" + b"".join((at + 0x100).to_bytes(4, "big") + len(d).to_bytes(2, "big") + d for at, d in records) + b"EEOF"


def stamp(patch: bytes, sites) -> bytes:
    return rune_mod.PORT_STAMP_MAGIC + rune_mod.port_mod_code(patch, sites) + struct.pack(f"<I{len(sites)}I", len(sites), *sites)


def reader(memory: bytes):
    """The port's memory from the stamp on (zeros after it, as in the game)."""
    memory = memory.ljust(4096, b"\0")
    return lambda at, size: memory[at - rune_mod.PORT_STAMP:at - rune_mod.PORT_STAMP + size]


class PortModTests(unittest.TestCase):
    def test_a_port_from_before_the_stamp_has_todays_mod(self) -> None:
        # (when the game mod changes for real this fails: publish a new builder with it, then turn this into assertFalse)
        self.assertTrue(rune_mod.port_mod_current(reader(b"")))

    def test_a_port_built_with_this_mod(self) -> None:
        self.assertTrue(rune_mod.port_mod_current(reader(stamp(rune_mod.patch_bytes(), rune_mod.PORT_FIRST_SITES))))

    def test_a_changed_mod_needs_a_rebuild(self) -> None:
        old, new = ips((0x1000, b"abcd")), ips((0x1000, b"abce"))
        with mock.patch.object(rune_mod, "patch_bytes", lambda: new):
            self.assertFalse(rune_mod.port_mod_current(reader(stamp(old, [0x2000]))))
            self.assertFalse(rune_mod.port_mod_current(reader(b"")))

    def test_a_change_the_port_leaves_out_needs_none(self) -> None:
        old, new = ips((0x1000, b"abcd"), (0x2000, b"1234")), ips((0x1000, b"abcd"), (0x2000, b"9999"))
        with mock.patch.object(rune_mod, "patch_bytes", lambda: new):
            self.assertTrue(rune_mod.port_mod_current(reader(stamp(old, [0x2000]))))

    def test_unreadable_or_unknown_says_nothing(self) -> None:
        self.assertIsNone(rune_mod.port_mod_current(lambda at, size: None))
        self.assertIsNone(rune_mod.port_mod_current(reader(b"AOCMOD2\0" + bytes(20))))
        self.assertIsNone(rune_mod.port_mod_current(reader(rune_mod.PORT_STAMP_MAGIC + bytes(16) + b"\xff" * 4)))

    def context(self, host: str, memory: bytes):
        from ..client.live_hook import MODULE_BASE
        read = reader(memory)
        shown = []
        ctx = types.SimpleNamespace(live=types.SimpleNamespace(host=host, g=types.SimpleNamespace(
            read=lambda at, size: read(at - MODULE_BASE, size))), overlay=types.SimpleNamespace(show=shown.append))
        ctx.on_native_port = types.MethodType(ap_client.AoCContext.on_native_port, ctx)
        return ctx, shown

    def test_the_player_is_told(self) -> None:
        old = stamp(ips((0x1000, b"abcd")), [0x2000])
        ctx, shown = self.context("Native", old)
        with self.assertLogs(ap_client.logger, "WARNING") as logs:
            ap_client.AoCContext._check_port_mod(ctx)
        self.assertIn("Check for Updates", logs.output[0])
        self.assertEqual(len(shown), 1)
        for host, memory in (("Eden", old), ("Native", b"")):  # emulators load the mod themselves; a current port is fine
            ctx, shown = self.context(host, memory)
            with self.assertNoLogs(ap_client.logger, "WARNING"):
                ap_client.AoCContext._check_port_mod(ctx)
            self.assertEqual(shown, [])


if __name__ == "__main__":
    unittest.main()
