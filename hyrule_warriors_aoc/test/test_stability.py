"""Client stability (2026-12-03 review): one failing pass of the background loop must not stop the client."""
import asyncio
import unittest


class SaveLoopTests(unittest.IsolatedAsyncioTestCase):
    async def test_an_error_in_one_pass_keeps_the_loop_going(self) -> None:
        from ..client import ap_client
        from ..client.ap_client import AoCContext
        ctx = AoCContext.__new__(AoCContext)
        ctx.exit_event = asyncio.Event()
        closed = []
        ctx.live = type("Live", (), {"close": lambda self: closed.append(1)})()
        ctx._rune_mod_noted = True
        passes = []

        async def once() -> None:
            passes.append(1)
            if len(passes) == 1:
                raise struct_error("unpack requires a buffer of 4 bytes")  # (a half-read game state)
            if len(passes) >= 3:
                ctx.exit_event.set()

        ctx._save_loop_once = once
        real_sleep = asyncio.sleep
        ap_client.asyncio.sleep = lambda s: real_sleep(0)
        try:
            with self.assertLogs(ap_client.logger, "WARNING") as logs:
                await asyncio.wait_for(ctx._save_loop(), 5)
        finally:
            ap_client.asyncio.sleep = real_sleep
        self.assertEqual(len(passes), 3)  # it went on after the error
        self.assertIsNone(ctx.live)  # and attaches to the game again from scratch
        self.assertEqual(closed, [1])
        self.assertIn("keeps running", logs.output[0])


def struct_error(text: str) -> Exception:
    import struct
    return struct.error(text)


if __name__ == "__main__":
    unittest.main()
