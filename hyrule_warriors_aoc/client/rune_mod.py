"""The Age of Calamity Archipelago game mod "AoC Archipelago" (0.9.89+): one ExeFS patch (IPS32) for the game's v1.4.1
main module, installed by the client into Eden and Ryujinx. It holds every game patch the randomizer needs (so far the
rune patch below); the frame rate (client/framerate.py) is set live by the client, and the frame-step and whole-tick patches
let the game follow it (REVERSE_ENGINEERING.md "Frame timing and game speed").

Rune patch:

The game gives a rune when its story flag is set OR the mission it comes from is cleared (Remote Bombs and Cryonis:
The Battle of Hyrule Field; Magnesis and Stasis: Road to the Ancient Lab), so clears handed runes out whatever the
randomizer said. The patch points every constant rune check at unused story flags only the client sets (ids 96-99,
save 0x73-0x76, no linked mission) and the two Remote Bombs checks that gate the whole rune menu at id 111 (save 0x82,
"the Sheikah Slate"). Story scripts read the real flags through a register, so they still work (Hyrule Field's
moblins). Found with Eden's GDB stub 2026-11-14 (REVERSE_ENGINEERING.md "The story flag check and the rune mod").

With the patch in place, rune availability = what the client writes, for every seed: so the client always writes those
flags while the patch is active (vanilla runes follow the clears, start-with-all gives all four).

install() copies the patch into Eden's and Ryujinx's mod folders (load/<title>/AoC Archipelago/exefs and
mods/contents/<title>/AoC Archipelago/exefs), only while no emulator runs (it is read at boot), and removes copies under
an earlier name ("AoC Archipelago Runes", 0.9.89 test builds)."""
from __future__ import annotations

import os
import pkgutil

from .savewatch import AOC_TITLE, eden_config, eden_data_roots, eden_directory, ryujinx_data_roots

BUILD_ID = "E5F275B5D0889899E55DE1A164EEF060D547B0A8"  # v1.4.1 main NSO
MOD_NAME = "AoC Archipelago"
OLD_MOD_NAMES = ("AoC Archipelago Runes",)
PATCH_FILE = "rune_mod.ips"
# A patched instruction to recognise the patch in memory: text 0xF83D8 "mov w0, #111" (vanilla "mov w0, #6").
CHECK_OFFSET, CHECK_PATCHED, CHECK_VANILLA = 0xF83D8, bytes.fromhex("e00d8052"), bytes.fromhex("c0008052")
# DeathLink hook (0.9.91, tools/selftest/make_rune_patch.py): the battle flow update (text 0x863120) branches to a hook
# (a chain of unused alignment gaps from text 0x1B40054) that calls "unit defeated" (text 0x6B41C0) for unit
# (word - 1) when the word at main+0x26A2298 is set, then clears it. (0.9.92: was in the page padding after the text
# segment, 0x1B55940, which Ryujinx doesn't load: "b 0x1B55940" = 08ca4b14 is an older mod that crashes Ryujinx.)
DEATHLINK_HOOK, DEATHLINK_HOOK_CODE, DEATHLINK_REQUEST = 0x863120, bytes.fromhex("cd734b14"), 0x26A2298
# XP multiplier (0.9.95): the return of text 0xa568e0 (every hero XP gain the game earns: enemy defeats and the mission
# results' four-hero loop) branches to a cave that multiplies the XP by the float at main+0x26A229C (1.0 in the patch).
XP_HOOK, XP_HOOK_CODE, XP_MULTIPLIER = 0xA56A74, bytes.fromhex("58d14314"), 0x26A229C
# Story flag table offsets (from save 0x14, as live_hook.RUNE_FLAGS) of the flags the patched game reads.
MOD_RUNE_FLAGS = {"Remote Bombs": 0x73 - 0x14, "Cryonis": 0x74 - 0x14, "Magnesis": 0x75 - 0x14, "Stasis": 0x76 - 0x14,
                  "Sheikah Slate": 0x82 - 0x14}


def patch_bytes() -> bytes:
    data = pkgutil.get_data(__package__, PATCH_FILE)
    if not data or not data.startswith(b"IPS32"):
        raise OSError("rune mod patch missing from the apworld")
    return data


def mod_folders(name: str = MOD_NAME) -> list[str]:
    """exefs folders the patch goes into: every Eden user folder and every Ryujinx data folder found."""
    out = [os.path.join(eden_directory(root, "load"), AOC_TITLE, name, "exefs") for root in eden_data_roots()]
    out += [os.path.join(root, "mods", "contents", AOC_TITLE.lower(), name, "exefs") for root in ryujinx_data_roots()]
    return out


def eden_disabled(name: str = MOD_NAME) -> list[str]:
    """Eden user folders where the mod is switched off for Age of Calamity (right-click the game > Properties >
    Add-Ons, or Configure Game)."""
    import re
    title = str(int(AOC_TITLE, 16))
    out = []
    for root in eden_data_roots():
        config = eden_config(root)
        # keys: "DisabledAddOns/<n>\title_id" = the game's title id (decimal), "DisabledAddOns/<n>\disabled\<m>\d" =
        # the name of a switched-off add-on
        rows = {m.group(1) for k, v in config.items() if v == title
                and (m := re.fullmatch(r"DisabledAddOns/(\d+)\\title_id", k))}
        if any(v == name and (m := re.fullmatch(r"DisabledAddOns/(\d+)\\disabled\\\d+\\d", k)) and m.group(1) in rows
               for k, v in config.items()):
            out.append(root)
    return out


def not_loaded_help() -> str:
    """Why the game mod may not be in the running game, for the client window."""
    tips = []
    if off := eden_disabled():
        tips.append(f"it is switched off in Eden ({', '.join(off)}): right-click Age of Calamity > Properties > "
                    f"Add-Ons and tick \"{MOD_NAME}\"")
    folders = [os.path.dirname(f) for f in mod_folders()
               if os.path.isfile(os.path.join(f, BUILD_ID + ".ips"))]
    tips.append("installed in: " + (", ".join(folders) if folders else
                "nowhere yet (the client installs it while no emulator runs; if Eden is portable or keeps its data "
                "elsewhere, set its user folder with /emulator_folder)"))
    tips.append("the game must be version 1.4.1 (install the update in the emulator)")
    tips.append("start the game after the client installed it: close the emulator, wait 10 seconds with the client "
                "open, then start the game again")
    return "; ".join(tips)


EXPORT_HELP = r"""The Age of Calamity Archipelago game mod, for installing by hand (the client normally installs it by itself).

Needed for the enemy and ally randomizer, rune items, the XP multiplier and DeathLink deaths. The game must be 1.4.1.

Eden: right-click Age of Calamity > Open Mod Data Location, and copy the "AoC Archipelago" folder from here into it,
  so the file ends up in  ...\01002B00111A2000\AoC Archipelago\exefs\{build}.ips
  Then right-click the game > Properties > Add-Ons and make sure "AoC Archipelago" is ticked.
Ryujinx: right-click Age of Calamity > Open Mods Directory, and copy the "AoC Archipelago" folder from here into it.

Keep the file name exactly as it is. Then start the game: with the client connected, the client window says
"Archipelago game mod active", and /enemies no longer says NOT working.
"""


def export(dest: str) -> str:
    """Write the mod, ready to copy into an emulator's mod folder, to dest/"AoC Archipelago"/exefs, with a how-to next
    to it (user, 2026-12-07: a backup for when the client can't put it in place itself). Returns the .ips path."""
    folder = os.path.join(dest, MOD_NAME, "exefs")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, BUILD_ID + ".ips")
    with open(path, "wb") as f:
        f.write(patch_bytes())
    with open(os.path.join(dest, "HOW TO INSTALL.txt"), "w", encoding="utf-8") as f:
        f.write(EXPORT_HELP.format(build=BUILD_ID))
    return path


def remove_old() -> list[str]:
    """Remove the mod's copies under earlier names (two copies of the same patch would both apply)."""
    import shutil
    removed = []
    for name in OLD_MOD_NAMES:
        for exefs in mod_folders(name):
            folder = os.path.dirname(exefs)
            files = set(os.listdir(exefs)) if os.path.isdir(exefs) else set()
            if os.path.isdir(folder) and set(os.listdir(folder)) <= {"exefs"} and files <= {BUILD_ID + ".ips"}:
                shutil.rmtree(folder, ignore_errors=True)
                removed.append(folder)
    return removed


def install(folders: list[str] | None = None) -> list[str]:
    """Write the patch where it is missing or outdated. Returns the files written. Call only with no emulator running."""
    data = patch_bytes()
    written = []
    for folder in mod_folders() if folders is None else folders:
        path = os.path.join(folder, BUILD_ID + ".ips")
        try:
            with open(path, "rb") as f:
                if f.read() == data:
                    continue
        except OSError:
            pass
        os.makedirs(folder, exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)
        written.append(path)
    return written
