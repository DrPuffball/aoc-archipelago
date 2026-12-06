"""Mid-mission dialogue shuffle (shuffle_dialogue, 0.9.95): the table format, the shuffle, finding the loaded tables, and
the client loop (shuffle fresh tables, leave its own alone, put the game's back when switched off)."""
import random
import struct
import unittest
from collections import Counter
from types import SimpleNamespace

from ..client import text_mod as T


def table(lines, n=None) -> bytes:
    """A character-line table: lines = [(text, time, speaker)], padded with "0" rows to n."""
    rows = [list(x) for x in lines] + [[b"0", 0.0, 0] for _ in range((n or len(lines)) - len(lines))]
    return T.write_lines(rows)


def texts(body):
    return [r[0] for r in T.read_lines(body)]


class TableFormat(unittest.TestCase):
    def test_round_trip(self) -> None:
        body = table([(b"Good. Now, attack!", 20.5, 0x1B0507), (b"", 0.0, 0), (b"We are with you!", 22.0, 0x12014A)], 8)
        rows = T.read_lines(body)
        self.assertEqual(rows[0], [b"Good. Now, attack!", 20.5, 0x1B0507])
        self.assertEqual(rows[1][0], b"")
        self.assertEqual(T.write_lines(rows), body)
        self.assertEqual(struct.unpack_from("<I", body, 0)[0], 8)

    def test_rejects_other_data(self) -> None:
        with self.assertRaises(ValueError):
            T.read_lines(bytes(64))


class Shuffle(unittest.TestCase):
    def setUp(self) -> None:
        rng = random.Random(1)
        self.tables = {}
        for k, n in ((0x1000, 256), (0x9000, 40), (0x20000, 60)):
            lines = [(f"line {k:x}-{i} ".encode() * rng.randint(1, 4), float(i), k + i) for i in range(n // 3)]
            self.tables[k] = table(lines, n)

    def test_mixes_lines_and_keeps_everything_else(self) -> None:
        out = T.shuffle_tables(self.tables, random.Random(7))
        self.assertEqual(set(out), set(self.tables))
        before = Counter(t for b in self.tables.values() for t in texts(b) if T.real_line(t))
        after = Counter(t for b in out.values() for t in texts(b) if T.real_line(t))
        self.assertEqual(before, after)  # every line is still there, once
        moved = 0
        for k, body in self.tables.items():
            self.assertEqual(len(out[k]), len(body))  # never grows
            self.assertEqual(out[k][:8], body[:8])  # header kept
            old, new = T.read_lines(body), T.read_lines(out[k])
            for a, b in zip(old, new):
                self.assertEqual(a[2], b[2])  # the speaker stays with the row
                self.assertEqual(T.real_line(a[0]), T.real_line(b[0]))  # placeholders stay placeholders
                moved += a[0] != b[0]
            for t, time, _ in new:
                if T.real_line(t):  # each line keeps its own display time
                    self.assertEqual(time, float(int(t.split(b"-")[1].split()[0])))
        self.assertGreater(moved, 80)
        cross = sum(1 for k, b in out.items() for t in texts(b) if T.real_line(t) and not t.startswith(f"line {k:x}".encode()))
        self.assertGreater(cross, 20)  # lines travel between tables

    def test_tight_table_still_fits(self) -> None:
        small = table([(b"hi", 1.0, 1), (b"yo", 2.0, 2)], 4)
        big = table([(b"a much longer line " * 20, 3.0, 3), (b"another long line " * 20, 4.0, 4)], 4)
        out = T.shuffle_tables({1: small, 2: big}, random.Random(3))
        self.assertEqual((len(out[1]), len(out[2])), (len(small), len(big)))
        T.read_lines(out[1]), T.read_lines(out[2])

    def test_same_seed_same_result(self) -> None:
        self.assertEqual(T.shuffle_tables(self.tables, random.Random("s")), T.shuffle_tables(self.tables, random.Random("s")))


class FakeMemory:
    """Guest memory as a dict of pages (u64/read/write like the client's guests)."""

    def __init__(self) -> None:
        self.mem = {}

    def write(self, va, data) -> bool:
        for i, b in enumerate(data):
            self.mem[va + i] = b
        return True

    def read(self, va, n):
        return bytes(self.mem.get(va + i, 0) for i in range(n))

    def u64(self, va):
        return struct.unpack("<Q", self.read(va, 8))[0]


def loaded_game(tables):
    """A LiveGame whose pointers lead to the given four tables (three chatter, one mission)."""
    from ..client import live_hook as H
    g = FakeMemory()
    game = H.LiveGame(g)
    root, mission, holders = 0x5000_0000, 0x5000_1000, [0x5000_2000 + 0x100 * i for i in range(4)]
    g.write(H.DIALOGUE, struct.pack("<Q", root))
    for off, holder in zip(H.DIALOGUE_CHATTER, holders):
        g.write(root + off, struct.pack("<Q", holder))
    g.write(root + H.DIALOGUE_MISSION[0], struct.pack("<Q", mission))
    g.write(mission + H.DIALOGUE_MISSION[1], struct.pack("<Q", holders[3]))
    for holder, (va, body) in zip(holders, tables.items()):
        g.write(holder + 0x30, struct.pack("<Q", va + 16))
        g.write(va, body)
    return game, g


class Finder(unittest.TestCase):
    def test_finds_the_four_tables(self) -> None:
        bodies = {0x6000_0000 + 0x10000 * i: table([(f"t{i} line {j}".encode(), 1.0, j) for j in range(5)], n)
                  for i, n in enumerate((1602, 3204, 1958, 256))}
        game, _ = loaded_game(bodies)
        self.assertEqual(game.dialogue_tables(), bodies)

    def test_nothing_outside_a_mission(self) -> None:
        from ..client import live_hook as H
        self.assertEqual(H.LiveGame(FakeMemory()).dialogue_tables(), {})


class ClientLoop(unittest.TestCase):
    def test_shuffle_keep_restore_reshuffle(self) -> None:
        from ..client.ap_client import AoCContext
        bodies = {0x6000_0000 + 0x10000 * i: table([(f"t{i} line {j}".encode(), 1.0, j) for j in range(20)], n)
                  for i, n in enumerate((1602, 3204, 1958, 256))}
        game, g = loaded_game(bodies)
        state = {"on": True}
        ctx = SimpleNamespace(live=game, slot=1, room_seed="room", seed_name="", _dialogue_at=0.0,
                              _dialogue_written={}, _dialogue_original={}, dialogue_on=lambda: state["on"])
        tick = lambda: (setattr(ctx, "_dialogue_at", 0.0), AoCContext._dialogue_tick(ctx))
        tick()
        first = game.dialogue_tables()
        self.assertNotEqual(first, bodies)
        tick()
        self.assertEqual(game.dialogue_tables(), first)  # its own tables are left alone
        mission = max(bodies)
        g.write(mission, bodies[mission])  # the game loads the mission's lines again
        tick()
        again = game.dialogue_tables()
        self.assertNotEqual(again[mission], bodies[mission])
        state["on"] = False
        tick()
        self.assertEqual(game.dialogue_tables(), bodies)  # switched off: the game's own lines are back


class Popups(unittest.TestCase):
    """Item notices in the game's own pop-up: the talk box at [[FLOW] + 0x28] + 0x12C670."""

    def game_with_box(self):
        from ..client import live_hook as H
        g = FakeMemory()
        flow, holder = 0x7000_0000, 0x7100_0000
        g.write(H.FLOW, struct.pack("<Q", flow))
        g.write(flow + H.TALK_BOX[0], struct.pack("<Q", holder))
        return H.LiveGame(g), g, holder + H.TALK_BOX[1]

    def test_show_line_when_free(self) -> None:
        game, g, box = self.game_with_box()
        self.assertTrue(game.show_line("JB sent Rune: Remote Bombs to you"))
        self.assertEqual(struct.unpack("<I", g.read(box, 4))[0], 1)
        self.assertEqual(g.read(box + 0x1D, 34), b"JB sent Rune: Remote Bombs to you\0")
        self.assertFalse(game.show_line("busy"))  # the game hasn't taken the first one yet
        g.write(box, bytes(4))
        self.assertTrue(game.show_line("next"))

    def test_no_box_outside_a_mission(self) -> None:
        from ..client import live_hook as H
        self.assertFalse(H.LiveGame(FakeMemory()).show_line("x"))

    def test_layout(self) -> None:
        self.assertEqual(T.popup_text("short"), "short")
        long = T.popup_text("Player One sent Progressive Weapon Capacity Upgrade (Quest Reward) to Somebody Else Entirely")
        lines = long.split("\n")
        self.assertEqual(len(lines), 2)
        self.assertTrue(all(len(x) <= 44 for x in lines))

    def test_client_queue(self) -> None:
        from ..client.ap_client import AoCContext
        game, g, box = self.game_with_box()
        ctx = SimpleNamespace(live=game, _popup_queue=[], _popup_at=0.0, popups_pref=None, session=None, _map_notice_restore_at=0.0,
                              POPUP_GAP=AoCContext.POPUP_GAP, POPUP_QUEUE=AoCContext.POPUP_QUEUE,
                              notice_speaker=lambda: None)
        ctx.popups_on = lambda: AoCContext.popups_on(ctx)
        AoCContext.queue_popup(ctx, "one")
        AoCContext.queue_popup(ctx, "two")
        AoCContext._popup_tick(ctx)
        self.assertEqual(ctx._popup_queue, ["two"])
        g.write(box, bytes(4))
        AoCContext._popup_tick(ctx)  # too soon: waits the gap
        self.assertEqual(ctx._popup_queue, ["two"])
        ctx._popup_at = 0.0
        AoCContext._popup_tick(ctx)
        self.assertEqual(ctx._popup_queue, [])
        ctx.popups_pref = "overlay"
        AoCContext.queue_popup(ctx, "off")
        self.assertEqual(ctx._popup_queue, [])
        ctx.popups_pref = None
        for k in range(10):
            AoCContext.queue_popup(ctx, str(k))
        g.write(box, bytes(4)); ctx._popup_at = 0.0
        AoCContext._popup_tick(ctx)
        self.assertEqual(ctx._popup_queue, [])  # a flood becomes one summary line
        self.assertIn(b"10 items", g.read(box + 0x1D, 40))

    def speaker_game(self):
        """A game with a talk box, the last line's speaker in it, and loaded line tables for Mipha (voice 4) and
        Kohga (voice 18)."""
        from ..client import live_hook as H
        bodies = {0x6000_0000: table([(b"Mipha line", 1.0, 0x0C0304), (b"Kohga line", 1.0, 0x110112),
                                      (b"0", 0.0, 0x220103)], 1602)}
        game, g = loaded_game(bodies)
        flow, holder = 0x7000_0000, 0x7100_0000
        g.write(H.FLOW, struct.pack("<Q", flow))
        g.write(flow + H.TALK_BOX[0], struct.pack("<Q", holder))
        box = holder + H.TALK_BOX[1]
        g.write(box + 4, struct.pack("<6I", 8, 0, 8, 8, 11, 5))  # Impa spoke last
        return game, g, box

    def test_speaker_fields_from_their_own_lines(self) -> None:
        game, g, box = self.speaker_game()
        self.assertEqual(game.speaker_fields("Mipha"), (4, 4, 4, 12, 3))
        self.assertEqual(game.speaker_fields("Master Kohga"), (15, 15, 18, 17, 1))
        self.assertIsNone(game.speaker_fields("Daruk"))  # no line of his loaded: keep the last speaker
        self.assertIsNone(game.speaker_fields("Nobody"))

    def test_show_line_with_a_speaker(self) -> None:
        game, g, box = self.speaker_game()
        self.assertTrue(game.show_line("sent", "Master Kohga"))
        self.assertEqual(struct.unpack("<6I", g.read(box + 4, 24)), (15, 0, 15, 18, 17, 1))
        g.write(box, bytes(4))
        self.assertTrue(game.show_line("kept", None))  # last speaker: the box's speaker is left alone
        self.assertEqual(struct.unpack("<6I", g.read(box + 4, 24)), (15, 0, 15, 18, 17, 1))
        g.write(box, bytes(4))
        g.write(box + 4, struct.pack("<6I", 8, 0, 8, 8, 11, 5))  # Impa spoke last
        self.assertTrue(game.show_line("other", "Daruk"))  # no lines of his: another speaker with lines, not Impa
        self.assertEqual(g.read(box + 0x1D, 6), b"other\0")
        self.assertIn(struct.unpack("<I", g.read(box + 4, 4))[0], (4, 15))

    def test_controlled_hero_speaks(self) -> None:
        from ..client import live_hook as H
        from ..client.ap_client import AoCContext
        from ..data_save import HERO_SLOTS
        game = SimpleNamespace(controlled_hero=lambda: hero[0])
        ctx = SimpleNamespace(live=game, speaker_pref="hero")
        for name, slot, expect in (("Zelda", 1, "Zelda"), ("Link", 0, "Terrako"), ("Master Kohga", 14, "Master Kohga"),
                                   ("Purah & Robbie", 19, "Purah"), ("Sooga", 20, "Sooga"),
                                   ("Calamity Ganon", 17, None), ("Battle-Tested Guardian", 18, None)):
            self.assertEqual(HERO_SLOTS[name], slot)
            hero = [slot + 1]
            if expect:
                self.assertEqual(AoCContext.notice_speaker(ctx), expect, name)
            else:  # no lines of their own: a random speaker (user, 2026-12-05: never the last speaker)
                self.assertIn(AoCContext.notice_speaker(ctx), H.SPEAKERS, name)
        hero = [None]  # (not in a mission)
        self.assertIn(AoCContext.notice_speaker(ctx), H.SPEAKERS)
        ctx.speaker_pref = "random"
        self.assertEqual({AoCContext.notice_speaker(ctx) for _ in range(400)}, set(H.SPEAKERS))
        for name, (unit, number, voice) in H.SPEAKERS.items():  # (the box's ranges, text 0x727c8c)
            self.assertTrue(1 <= unit <= 0x44C and 1 <= number <= 0x12B and 1 <= voice <= 0xC7, name)

    def test_in_game_or_overlay(self) -> None:
        from ..client.ap_client import AoCContext, _notices_pref
        shown = []
        ctx = SimpleNamespace(live=object(), _popup_queue=[], popups_pref=None,
                              session=SimpleNamespace(item_notices="in_game"),
                              overlay=SimpleNamespace(show=shown.append))
        ctx.popups_on = lambda: AoCContext.popups_on(ctx)
        ctx.queue_popup = lambda t: AoCContext.queue_popup(ctx, t)
        AoCContext._notice(ctx, "a")  # the seed's default: in the game only
        self.assertEqual((ctx._popup_queue, shown), (["a"], []))
        ctx.session.item_notices = "overlay"
        AoCContext._notice(ctx, "b")
        self.assertEqual((ctx._popup_queue, shown), (["a"], ["b"]))
        ctx.popups_pref = "in_game"  # /popups wins over the seed
        AoCContext._notice(ctx, "c")
        self.assertEqual(ctx._popup_queue, ["a", "c"])
        ctx.live = None  # no game connected: the overlay, so nothing is lost
        AoCContext._notice(ctx, "d")
        self.assertEqual(shown, ["b", "d"])
        self.assertEqual(_notices_pref({"ingame_popups": False}), "overlay")  # the old off setting
        self.assertIsNone(_notices_pref({"ingame_popups": True}))
        self.assertEqual(_notices_pref({"item_notices": "in_game"}), "in_game")

    def test_map_notice_layout(self) -> None:
        text, used = T.map_notice_text(["one", "two"])
        self.assertEqual((text, used), (b"one\n[cdb]two", 2))
        text, used = T.map_notice_text(["x" * 80] + [str(k) for k in range(6)])
        lines = text.split(b"\n[cdb]")
        self.assertEqual((len(lines), used), (4, 7))
        self.assertTrue(lines[0].endswith(b"...") and len(lines[0]) <= 46)
        self.assertIn(b"+4 more", lines[-1])

    def test_map_tick_batches_and_puts_rows_back(self) -> None:
        from ..client.ap_client import AoCContext
        shown, restored, ready = [], [], [True]

        def show(text):
            if not ready[0]:
                return False
            shown.append(text)
            return True
        live = SimpleNamespace(show_map_notice=show, restore_map_notice=lambda: restored.append(1))
        ctx = SimpleNamespace(live=live, _popup_queue=["a", "b", "c"], _popup_at=0.0, _map_notice_restore_at=0.0,
                              MAP_NOTICE_GAP=AoCContext.MAP_NOTICE_GAP)
        ready[0] = False
        AoCContext._map_popup_tick(ctx)  # map busy (a menu, another tab): waits
        self.assertEqual((shown, ctx._popup_queue), ([], ["a", "b", "c"]))
        ready[0] = True
        AoCContext._map_popup_tick(ctx)
        self.assertEqual((shown, ctx._popup_queue), ([b"a\n[cdb]b\n[cdb]c"], []))
        ctx._map_notice_restore_at = 0.001  # (due)
        AoCContext._map_popup_tick(ctx)
        self.assertEqual((restored, ctx._map_notice_restore_at), ([1], 0.0))


class MapRewards(unittest.TestCase):
    """Quest and challenge descriptions on the world map list what their checks hold (the overlay's cursor panel in the
    game's own text)."""

    def test_reward_text(self) -> None:
        desc = b"A great swordmaster wants to start a\n[cdb]monster-fighting workshop, but she\n[cdb]lacks materials."
        self.assertEqual(T.reward_text(desc, ["JB's Flippers"]), b"Reward: JB's Flippers")
        many = T.reward_text(desc, ["Rune: Stasis", "JB's Moon Pearl", "Hearty Meal"])
        self.assertEqual(many, b"Rewards:\n[cdb]Rune: Stasis\n[cdb]JB's Moon Pearl\n[cdb]Hearty Meal")
        tight = T.reward_text(desc[:60], ["A long reward name for testing"] * 6)
        self.assertLessEqual(len(tight), 60)
        self.assertTrue(tight.endswith(b"more"))

    def test_lines_like_the_overlay(self) -> None:
        from ..client.ap_client import AoCContext
        from ..locations import challenge_bonus_location, challenge_location, quest_location
        names = {1: quest_location("Unrelenting Power"), 2: challenge_location("Nap Quest!"),
                 3: challenge_bonus_location("Nap Quest!", 1), 4: quest_location("Keeping the Village Peace")}
        info = {1: SimpleNamespace(item=10, player=2), 2: SimpleNamespace(item=11, player=1)}
        ctx = SimpleNamespace(session=True, slot=1, missing_locations={1, 2, 3}, checked_locations={4},
                              locations_checked=set(), locations_info=info, player_names={2: "JB"},
                              NO_CHECK=AoCContext.NO_CHECK, ALL_DONE=AoCContext.ALL_DONE)
        ctx.location_names = SimpleNamespace(lookup_in_slot=lambda i, slot: names.get(i))
        ctx.item_names = SimpleNamespace(lookup_in_slot=lambda item, player: {10: "Flippers", 11: "Rune: Stasis"}[item])
        lines = AoCContext.reward_lines(ctx)
        self.assertEqual(lines[("quest", "Unrelenting Power")], ["JB's Flippers"])
        self.assertEqual(lines[("mission", "Nap Quest!")], ["Rune: Stasis", "?"])  # the bonus check isn't scouted
        self.assertEqual(lines[("quest", "Keeping the Village Peace")], [AoCContext.ALL_DONE])

    def test_tick_writes_in_place_and_puts_back(self) -> None:
        from ..client import live_hook as H
        from ..client.ap_client import AoCContext
        g = FakeMemory()
        game = H.LiveGame(g)
        root, vec = 0x5000_0000, 0x5100_0000
        g.write(H.DIALOGUE, struct.pack("<Q", root))
        g.write(root + H.TEXT_TABLES, struct.pack("<QQ", vec, 0x100))
        rows = [[b"Unrelenting Power", b"The fight to stop Calamity Ganon may\n[cdb]be over, but battles go on.", b"Done!"],
                [b"Other Quest", b"Some long description of a quest without a check.", b""]]
        strings, offsets = bytearray(), []
        head = 16 + 4 * 3 * len(rows)
        for r, row in enumerate(rows):
            for c, text in enumerate(row):
                offsets.append(head + len(strings) - (16 + 4 * (3 * r + c)))
                strings += text + b"\0"
        body = struct.pack("<4I", len(rows), len(strings), 0, 0) + struct.pack(f"<{len(offsets)}I", *offsets) + bytes(strings)
        table, holder = 0x6000_0000, 0x5200_0000
        g.write(vec + 8 * H.QUEST_TEXT, struct.pack("<Q", holder))
        g.write(holder + 0x30, struct.pack("<Q", table + 16))
        g.write(table, body)
        state = {"on": True}
        ctx = SimpleNamespace(live=game, session=True, _rewards_at=0.0, _rewards_written={}, _rewards_original={},
                              NO_CHECK=AoCContext.NO_CHECK, ALL_DONE=AoCContext.ALL_DONE,
                              map_rewards_on=lambda: state["on"],
                              reward_lines=lambda: {("quest", "Unrelenting Power"): ["JB's Flippers"]})
        tick = lambda: (setattr(ctx, "_rewards_at", 0.0), AoCContext._rewards_tick(ctx))
        tick()
        descs = lambda: [d for _, (_, d), _ in T.read_text_table(game.text_table(H.QUEST_TEXT)[1], 3)]
        self.assertEqual(descs(), [b"Reward: JB's Flippers", AoCContext.NO_CHECK.encode()])
        self.assertEqual(len(game.text_table(H.QUEST_TEXT)[1]), len(body))  # nothing grew
        tick()
        self.assertEqual(descs(), [b"Reward: JB's Flippers", AoCContext.NO_CHECK.encode()])
        state["on"] = False
        tick()
        self.assertEqual(descs(), [rows[0][1], rows[1][1]])  # /map_rewards off: the game's own text again
