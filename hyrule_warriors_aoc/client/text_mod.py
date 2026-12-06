"""Game text: the mid-mission character lines (shuffle_dialogue) and the data archive they come from.

The client shuffles the lines live, in the tables the game has loaded (live_hook.dialogue_tables): shuffle_tables
below. The archive classes are for research and tests (a LayeredFS romfs build worked too, but needs the player's own
dump of the game files).

The game's data archive is data/LinkData2.bin, indexed by data/LinkInfo2.bin (REVERSE_ENGINEERING.md "Where a rune or rod
is required": 40-byte entries u64 offset, size, stored size, compressed flag, 8-byte hash). A changed entry is written
uncompressed at the end of a copy of LinkData2.bin (16-byte aligned, as the game's own raw entries are) and its index entry
points there; every other entry stays where it is.

Text tables: u32 row count, u32 string bytes, 8 zero bytes, then row count * columns u32 offsets (each relative to its own
position, 0 = no string), then the strings (UTF-8, NUL-terminated). Character lines have three columns; only the first
holds text ("0" = an unused row).
"""
from __future__ import annotations

import os
import struct
import zlib

ARCHIVE, INDEX = "LinkData2.bin", "LinkInfo2.bin"
ENTRY = struct.Struct("<4Q8s")


class Archive:
    """LinkData2 + LinkInfo2, with entries that can be replaced."""

    def __init__(self, data_dir: str) -> None:
        with open(os.path.join(data_dir, INDEX), "rb") as f:
            self.index = f.read()
        self.data_path = os.path.join(data_dir, ARCHIVE)
        self.entries = [list(ENTRY.unpack_from(self.index, ENTRY.size * i)) for i in range(len(self.index) // ENTRY.size)]
        self.changed: dict[int, bytes] = {}
        self._data: bytes | None = None

    @property
    def data(self) -> bytes:
        if self._data is None:
            with open(self.data_path, "rb") as f:
                self._data = f.read()
        return self._data

    def get(self, i: int) -> bytes:
        if i in self.changed:
            return self.changed[i]
        off, _, stored, packed = self.entries[i][:4]
        raw = self.data[off:off + stored]
        if not packed:
            return raw
        n = struct.unpack_from("<I", raw, 4)[0]
        p, out = (12 + 4 * n + 127) & ~127, []
        for size in struct.unpack_from("<%dI" % n, raw, 12):
            chunk = raw[p:p + size]
            out.append(zlib.decompress(chunk[4:]) if chunk[4:5] == b"x" else zlib.decompress(chunk) if chunk[:1] == b"x" else chunk)
            p = (p + size + 127) & ~127
        return b"".join(out)

    def put(self, i: int, content: bytes) -> None:
        self.changed[i] = content

    def write(self, out_dir: str) -> None:
        """The archive with the changed entries appended (raw), and its index."""
        os.makedirs(out_dir, exist_ok=True)
        tmp = os.path.join(out_dir, ARCHIVE + ".tmp")
        entries = [list(e) for e in self.entries]
        with open(tmp, "wb") as f:
            f.write(self.data)
            end = len(self.data)
            for i, content in sorted(self.changed.items()):
                pad = -end % 16
                f.write(b"\0" * pad)
                end += pad
                entries[i][:4] = [end, len(content), len(content), 0]
                f.write(content)
                end += len(content)
        index = b"".join(ENTRY.pack(*e) for e in entries)
        with open(os.path.join(out_dir, INDEX + ".tmp"), "wb") as f:
            f.write(index)
        os.replace(tmp, os.path.join(out_dir, ARCHIVE))
        os.replace(os.path.join(out_dir, INDEX + ".tmp"), os.path.join(out_dir, INDEX))


LINE = struct.Struct("<IfI")  # text offset (from the row), display time, speaker (voice id | style << 8 | clip << 16)


def read_lines(content: bytes) -> list[list]:
    """A character-line table: rows of [text (bytes, b"" = none), time, speaker]."""
    n, size = struct.unpack_from("<II", content, 0)
    if not n or 16 + LINE.size * n + size != len(content):
        raise ValueError("not a character-line table")
    rows = []
    for r in range(n):
        p = 16 + LINE.size * r
        offset, time, speaker = LINE.unpack_from(content, p)
        end = content.find(b"\0", p + offset)
        rows.append([content[p + offset:end if end >= 0 else len(content)] if offset else b"", time, speaker])
    return rows


def write_lines(rows: list[list]) -> bytes:
    n = len(rows)
    strings, at = bytearray(), {}
    head = 16 + LINE.size * n
    packed = []
    for r, (text, time, speaker) in enumerate(rows):
        if text not in at:
            at[text] = head + len(strings)
            strings += text + b"\0"
        packed.append(LINE.pack(at[text] - (16 + LINE.size * r), time, speaker))
    return struct.pack("<4I", n, len(strings), 0, 0) + b"".join(packed) + bytes(strings)


def popup_text(text: str, width: int = 44) -> str:
    """A notice laid out for the game's pop-up: at most two lines of about `width` characters."""
    words, lines, line = text.split(), [], ""
    for w in words:
        if line and len(line) + 1 + len(w) > width:
            lines.append(line)
            line = w
        else:
            line = f"{line} {w}" if line else w
    lines.append(line)
    if len(lines) > 2:
        lines = [lines[0], " ".join(lines[1:])[:width - 3] + "..."]
    return "\n".join(lines)


def map_notice_text(items: list[str], width: int = 46, max_lines: int = 4) -> tuple[bytes, int]:
    """Notices laid out for the world map's message window: one line each (cut to `width` with "..."), at most
    `max_lines`; with more waiting, the last line counts the rest. Lines are joined the way the game's own text is
    (a line break, then the [cdb] code). Returns (text, how many notices it covers)."""
    def cut(t: str) -> str:
        t = " ".join(t.split())
        return t if len(t) <= width else t[:width - 3].rstrip() + "..."
    if len(items) <= max_lines:
        lines, used = [cut(t) for t in items], len(items)
    else:
        lines = [cut(t) for t in items[:max_lines - 1]] + [f"+{len(items) - max_lines + 1} more (see the client)"]
        used = len(items)
    return "\n[cdb]".join(lines).encode("utf8"), used


def read_text_table(content: bytes, columns: int) -> list[list[tuple[int, bytes]]]:
    """A plain text table (quest text: 3 columns name, description, completion; mission text: 2, name and description):
    rows of (string position in the table, string); position 0 = no string."""
    n = struct.unpack_from("<I", content, 0)[0]
    rows = []
    for r in range(n):
        row = []
        for c in range(columns):
            p = 16 + 4 * (r * columns + c)
            offset = struct.unpack_from("<I", content, p)[0]
            if not offset:
                row.append((0, b""))
                continue
            end = content.find(b"\0", p + offset)
            row.append((p + offset, content[p + offset:end if end >= 0 else len(content)]))
        rows.append(row)
    return rows


def reward_text(description: bytes, rewards: list[str]) -> bytes:
    """What replaces a description (rewritten in place, so never longer than the original): only the rewards, one per
    line ("Reward: X" for one; "Rewards:" then one per line for several), with the [cdb] code the game puts at the start
    of each following line. What doesn't fit becomes "+N more"."""
    lead = b"[cdb]" if b"\n[cdb]" in description else b""
    if len(rewards) == 1:
        lines = [f"Reward: {rewards[0]}".encode("utf8")]
    else:
        lines = [b"Rewards:"] + [r.encode("utf8") for r in rewards]

    def build(parts, more=0):
        parts = parts + ([f"+{more} more".encode()] if more else [])
        return b"\n".join(parts[:1] + [lead + x for x in parts[1:]])

    shown = len(lines)
    while shown > 1 and len(build(lines[:shown], len(lines) - shown)) > len(description):
        shown -= 1
    out = build(lines[:shown], len(lines) - shown)
    return out if len(out) <= len(description) else out[:len(description)].decode("utf8", "ignore").encode("utf8")


def real_line(text: bytes) -> bool:
    """A line the game shows ("0" and "" fill unused rows)."""
    return text not in (b"", b"0")


def shuffle_tables(tables: dict, rng) -> dict:
    """Character lines mixed across the given tables (key -> table bytes). Each table's string block is full, so a
    line only trades places with another line of the same length (from any table): every table keeps its exact size,
    and lengths vary enough that the mix looks random. Each line keeps its display time, each row its speaker (so
    characters say each other's lines); placeholder rows stay.
    Returns key -> new table bytes (the same length as before)."""
    parsed = {k: read_lines(v) for k, v in tables.items()}
    units = {}  # (table, text) -> rows showing it (a table stores each distinct string once)
    for k, rows in parsed.items():
        for r, row in enumerate(rows):
            if real_line(row[0]):
                units.setdefault((k, row[0]), []).append(r)
    by_length = {}
    for (k, text), rows in units.items():
        by_length.setdefault(len(text), []).append((k, text, parsed[k][rows[0]][1]))
    for group in by_length.values():
        moved = [(text, time) for _, text, time in group]
        rng.shuffle(moved)
        for (k, text, _), (new, time) in zip(group, moved):
            for r in units[(k, text)]:
                parsed[k][r][0], parsed[k][r][1] = new, time
    out = {}
    for k, rows in parsed.items():
        new = write_lines(rows)
        if len(new) > len(tables[k]):  # (can't happen: same lengths; never write a bigger table)
            out[k] = tables[k]
            continue
        size = struct.unpack_from("<I", tables[k], 4)[0]  # the header keeps the block size the game allocated
        out[k] = new[:4] + struct.pack("<I", size) + new[8:] + bytes(len(tables[k]) - len(new))
    return out
