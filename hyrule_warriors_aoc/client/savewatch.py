"""Detect clears by watching the game's save file (``svdt``) instead of game memory.

The save is a plain, unencrypted 1 MiB file with one record per mission (data_save.py). The game
writes it when it saves (manual save or autosave), not the instant the results screen closes, so
detection waits for that. It needs no hook and survives restarts.
"""
from __future__ import annotations

import glob
import os
from collections.abc import Callable

from ..data import MISSION_NAMES
from ..data_save import QUEST_STATE_IDS, WEAPON_KINDS
from .savefile import SaveFormatError, check_save, cleared_missions, completed_quests

_STORY = set(MISSION_NAMES)


def ryujinx_data_roots() -> list[str]:
    """Where Ryujinx may keep its data: the folder set with /emulator_folder (or /ryujinx_folder), a portable
    install next to a running Ryujinx (<program folder>/portable), and the default user folders."""
    from .ryujinx import ryujinx_exe_dirs
    from .settings import load_settings, save_setting
    settings = load_settings()
    roots = []
    if folder := settings.get("ryujinx_folder"):
        roots.append(folder)
    # a portable Ryujinx seen running is remembered, so the game mod can go there while it is closed (2026-12-06)
    seen = list(settings.get("ryujinx_seen_folders", ()))
    running = [os.path.join(d, "portable") for d in ryujinx_exe_dirs()]
    if new := [r for r in running if r not in seen and os.path.isdir(os.path.join(r, "bis"))]:
        seen += new
        save_setting("ryujinx_seen_folders", seen)
    roots += running + seen
    roots += [os.path.expandvars(r"%APPDATA%\Ryujinx"), os.path.expanduser("~/.config/Ryujinx")]
    return [r for r in dict.fromkeys(roots) if os.path.isdir(r)]


AOC_TITLE = "01002B00111A2000"


def eden_config(root: str) -> dict[str, str]:
    """Eden's qt-config.ini in a user folder as {"Section/key": value} (empty when there is none)."""
    out, section = {}, ""
    try:
        with open(os.path.join(root, "config", "qt-config.ini"), encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if line.startswith("[") and line.endswith("]"):
                    section = line[1:-1]
                elif "=" in line:
                    key, _, value = line.partition("=")
                    out[f"{section}/{key}"] = value
    except OSError:
        pass
    return out


def eden_directory(root: str, kind: str, config: dict[str, str] | None = None) -> str:
    """Eden's "nand" or "load" (mod) folder for a user folder: the one set in Eden's Configure > Filesystem when it
    was changed there, else <user folder>/<kind> (a Discord report 2026-12-06: the enemy randomizer never worked
    because the game mod went into a folder Eden doesn't read)."""
    config = eden_config(root) if config is None else config
    value = config.get(f"Data%20Storage/{kind}_directory", "").strip()
    if config.get(f"Data%20Storage/{kind}_directory\\default", "true") == "false" and value:
        return os.path.normpath(value)
    return os.path.join(root, kind)


def eden_data_roots() -> list[str]:
    """Eden's user folders: the one set with /emulator_folder, <program folder>/user next to a running (portable)
    Eden (remembered, so the game mod can go there while Eden is closed), then %APPDATA%/eden."""
    from .ryujinx import emulator_processes, ryujinx_exe_dirs
    from .settings import load_settings, save_setting
    settings = load_settings()
    roots = []
    if folder := settings.get("eden_folder"):
        roots.append(folder)
    seen = list(settings.get("eden_seen_folders", ()))
    if any(name == "Eden" for _, name in emulator_processes()):
        running = [os.path.join(d, "user") for d in ryujinx_exe_dirs()]
        new = [r for r in running if r not in seen and os.path.isdir(os.path.join(r, "config"))]
        if new:
            seen += new
            save_setting("eden_seen_folders", seen)
        roots += running
    roots += seen
    roots.append(os.path.expandvars(r"%APPDATA%\eden"))
    return [r for r in dict.fromkeys(roots)
            if os.path.isdir(os.path.join(r, "nand")) or os.path.isdir(eden_directory(r, "nand"))]


def native_save_dirs() -> list[str]:
    """The native port's save folders (<build folder>/save): next to a running AoCNative.exe (remembered, so the save
    is found while the port is closed too)."""
    from .ryujinx import ryujinx_exe_dirs
    from .settings import load_settings, save_setting
    seen = list(load_settings().get("native_folders", ()))
    new = [d for d in ryujinx_exe_dirs("Native") if d not in seen]
    if new:
        seen += new
        save_setting("native_folders", seen)
    out = [os.path.dirname(p) for d in seen for p in glob.glob(os.path.join(d, "saves", "*", "svdt"))]
    out += [os.path.dirname(p) for d in seen for p in glob.glob(os.path.join(d, "saves", "ap", "*", "svdt"))]
    return out


def find_save_files() -> list[str]:
    """Ryujinx keeps each save in bis/user/save/<id>/0 (committed) and /1 (working copy); Eden in its nand folder;
    the native port in <build folder>/save/svdt."""
    roots = ryujinx_data_roots()
    paths = [p for root in roots for p in glob.glob(os.path.join(root, "bis", "user", "save", "*", "0", "svdt"))]
    # Eden: nand/user/save/0000000000000000/<user id>/<title id>/svdt (one copy)
    paths += [p for root in eden_data_roots()
              for p in glob.glob(os.path.join(eden_directory(root, "nand"), "user", "save", "0000000000000000", "*",
                                              AOC_TITLE, "svdt"))]
    paths += [os.path.join(d, "svdt") for d in native_save_dirs() if os.path.isfile(os.path.join(d, "svdt"))]
    out = []
    for path in paths:
        try:
            with open(path, "rb") as f:
                check_save(f.read())
            out.append(path)
        except (OSError, SaveFormatError):
            continue
    return out


def save_copies(path: str) -> list[str]:
    """The committed copy plus Ryujinx's working copy next to it, if there is one."""
    folder = os.path.dirname(path)
    other = os.path.join(os.path.dirname(folder), "1" if os.path.basename(folder) == "0" else "0", "svdt")
    return [path] + ([other] if os.path.isfile(other) else [])


def message_for(name: str) -> dict:
    if name in _STORY:
        return {"type": "mission_cleared", "mission": name}
    if name in QUEST_STATE_IDS:
        return {"type": "quest_completed", "quest": name}
    if name in WEAPON_KINDS:
        return {"type": "weapon_obtained", "weapon": name}
    if name.startswith("Korok Seed: "):
        return {"type": "korok_found", "korok": name}
    if name.startswith("Treasure Chest: "):
        return {"type": "chest_opened", "chest": name}
    for prefix, kind in (("Hero Level: ", "hero_level"), ("Weapon Level: ", "weapon_level"),
                         ("Gathered: ", "gathered"), ("Defeated: ", "defeated")):  # 0.9.90 progress checks
        if name.startswith(prefix):
            return {"type": "progress_reached", "kind": kind, "name": name}
    if name.endswith((" (Normal)", " (Hard)", " (Very Hard)")):  # per-difficulty check (session.difficulty_ids)
        return {"type": "difficulty_cleared", "name": name}
    return {"type": "challenge_cleared", "challenge": name}


class SaveWatcher:
    """Polls the save file; ``poll()`` returns client messages for missions cleared since the last read."""

    def __init__(self, path: str, ignore: set[str] | None = None,
                 on_ignore_change: Callable[[set[str]], None] | None = None) -> None:
        self.path = path
        # Clears that were already in the save when this seed started. A mission that later shows as not
        # cleared (a New Game) leaves this set, so clearing it again counts.
        self.ignore = set(ignore or ())
        self.on_ignore_change = on_ignore_change
        self._mtime = 0.0
        self._seen: set[str] | None = None
        self.error = ""

    def read(self) -> set[str] | None:
        try:
            with open(self.path, "rb") as f:
                data = f.read()
            check_save(data)
        except (OSError, SaveFormatError) as e:
            self.error = str(e)
            return None
        self.error = ""
        return cleared_missions(data) | completed_quests(data)

    def poll(self) -> list[dict]:
        try:
            mtime = os.stat(self.path).st_mtime
        except OSError:
            return []
        if mtime == self._mtime:
            return []
        cleared = self.read()
        if cleared is None:
            return []
        self._mtime = mtime
        if self.ignore - cleared:
            self.ignore &= cleared
            if self.on_ignore_change:
                self.on_ignore_change(self.ignore)
        # On the first read everything already cleared is reported (resync after a restart);
        # the client ignores locations it has already checked.
        new = cleared - (self._seen or set()) - self.ignore
        self._seen = cleared
        return [message_for(n) for n in sorted(new)]
