# Troubleshooting: Hyrule Warriors: Age of Calamity in Archipelago

## The normal way to start (avoids most problems)

1. Keep the game **closed**. Open the Archipelago Launcher > **Age of Calamity Client** and connect to your room.
2. The client puts the right save in place by itself: a new seed gets a starter save ("Starter save installed"), and a
   seed you played before gets its own save back. Whatever save was there is backed up first. It also installs or
   updates the "AoC Archipelago" game mod in Eden and Ryujinx.
3. Start the game in Ryujinx or Eden and pick **Continue**.

On the [PC port](https://github.com/DrPuffball/aoc-pc-port), start the port instead and connect in the window it opens: it starts the
client and sets up the save. Problems with building or running the port:
[its own troubleshooting guide](https://github.com/DrPuffball/aoc-pc-port/blob/main/TROUBLESHOOTING.md).

The game only reads its save when it boots, so the client can only switch saves while the game is closed.

## Common problems

**A banner says "This save belongs to another seed".**
The game loaded the save of a different seed (or a save the client doesn't know). Close the emulator and wait until the
client says the save was set up (about 10 seconds), then start the game again. If the client says it won't replace
a save with progress it can't place, type `/starter_save` (that save is kept in `%USERPROFILE%\AoC_Archipelago\saves`).

**The Smithy, the Training Camp or new icons are missing on the map.**
The client redraws the map by itself, but only while the Map tab is showing (not the Chapters or Quests list): go
back to the Map tab, or pause and return to the map once. If the Smithy is still missing, check your YAML: with
`weapon_fusion: true` it opens only with the Weapon Fusion item (and its quest bought).

**The client holds clears back and asks for `/accept_save`** (notice "Clears held back").
The save in the emulator showed many clears the server has never seen, or would finish your goal at once. That usually
means another seed's save is in the slot. Close the game and check `/saves`. Type `/accept_save` only if the save
really is this seed's (for example you played offline for a while).

**I can't finish a mission: it needs Remote Bombs and I don't have them.**
Revali, the Rito Warrior (rocks on the updrafts); Urbosa, the Gerudo Chief (defeat the Yiga with bombs); and When Courage
Fails (topple the trees) can't be finished without them. Leave the mission and come back later: `!hint Rune: Remote Bombs`
shows where they are. Seeds made before 0.9.94 could expect you to finish these without bombs; new seeds never do. If such
a seed is truly stuck, the host can send the rune with `/send <your name> Rune: Remote Bombs`.

**Runes: the Sheikah Slate shows runes I don't have, or none of mine.**
The game mod isn't active. Close the emulator with the client open: it installs the mod within about 10 seconds. Check
"AoC Archipelago" is enabled in the game's Add-Ons list (Eden: right-click the game > Properties; Ryujinx: right-click
the game > Manage Mods). When the game starts, the client log says "Archipelago game mod active".

**The frame rate stays at 30, or the game runs too fast or too slow.**
`frame_rate` above 30 is experimental and needs the client connected and the game mod active. Check the mode with
`/fps` (or the client's Options tab) and change it there or with `/fps 60`, `/fps unlimited` and so on. Remove any
other 60 FPS cheat or mod for the game. In Eden keep "Fast CPU time" off (it makes the game run fast). Cutscenes and the
world map always stay at 30; the pause menu does too unless switched on in the Options tab. `/fps off` leaves the
game's frame timing alone. These settings are for Eden and Ryujinx; the PC port ignores them; set its
frame rate in its Graphics menu.

**"This PC port was built with a different Archipelago game mod than this client has".**
The PC port has the game mod built in. In the game's window choose **Help > Check for Updates**: it updates the port and the Age of
Calamity world together. A port without that entry (0.1.0 or 0.1.1): get the newest builder from
https://github.com/DrPuffball/aoc-pc-port/releases and run it once with the same game files and the same install folder. Your saves
and settings stay. Eden and Ryujinx never show this: the client
installs the mod there itself.

**A rod or apples are missing from my item palette.**
With `rod_items` (or `apple_items`) each one appears once you have its item, from the next mission you start: one
found mid-mission shows after that mission.

**The client says it can't find or read the game.**
Load your save (the title screen isn't enough). Ryujinx: Options > Settings > CPU > Memory Manager Mode
**Software**. Eden: CPU accuracy **Unsafe** or **Auto** (not Accurate or Paranoid). The game must be v1.4.1. Open only one emulator at a time.

**"Several emulators are open".**
Close all but one. The client won't touch the game or your saves while it can't tell which one is playing.

**The goal isn't completing.**
Type `/todo`: it lists what the goal still needs. The banner on the map shows it too. Check `goal_difficulty`: if it's
set, only clears on that difficulty or harder count (a notice tells you when a clear was too easy).

**A mission or challenge isn't open.**
`/todo` lists the story missions you can play. With `mission_unlocks: items`, a story mission needs its "Unlock:"
item. Challenges and quests open a few at a time as you complete things (the client shows "Now open: ...").

**I don't have the Expansion Pass.**
Set `include_dlc: false` in your YAML. If a seed includes the DLC anyway, the client warns you
when the game starts. Type `/no_dlc` to take it out of the goal and send its checks, so the seed stays winnable. If you
do have the DLC, check it's installed and enabled for the game in your emulator, and ignore the warning.

**An EX Alert won't hold a check / can't be opened early.**
That's expected: the game gives each Alert its monster when it appears, which the client can't do yet. Alerts appear
and play as in the normal game (Forgotten Temple, the Battle-Tested Guardian fight, is a normal check).

**DeathLink: my health went to 0 but I'm still alive.**
With the game mod active a received death defeats your hero at once. Without it (an older mod, or the mod off) the
death holds your health at 0 until your next hit, which brings up the defeat menu; healing and switching heroes won't
save you, and leaving or restarting the mission ends it. Close the emulator with the client open to install the mod.

**Switching between Ryujinx and Eden.**
Start the game once in the other emulator, close it, and type `/sync_saves`. After that the client keeps both copies
of your seed's save the same whenever no game is running.

**A mission never finishes loading: the bar stops just before the end (All Hyrule, United and other big missions).**
Fixed in 0.9.106. It came from `randomized` enemies or allies: too many kinds of units for the game's memory. Update the apworld,
close the emulator, open the client and wait 10 seconds: it updates the game mod by itself. Then start the game again. Your seed and
save stay as they are. If it still happens, please report it with the client's log and say which mission it is.

**Big missions repeat the same enemy types, or the client says that they reuse some.**
With `randomized` enemies or allies and the emulator's normal 4 GB, big missions use fewer kinds of units so that they can load. For
every random type, close the game and set Eden: Emulation > Configure > System > Memory Layout: **8GB DRAM**, or Ryujinx: Options >
Settings > System > DRAM Size: **8GiB**. Not with 16 GB or less in your PC (SETUP_GUIDE, "Emulator settings").

**Enemies or allies look the same as in the normal game.**
Type `/enemies`: it shows what the seed uses (enemy_randomizer and ally_randomizer are fixed by the YAML). If it says
NOT working, the Archipelago game mod isn't loaded in the game, and the client lists what to check: open the client
first, close the emulator and wait 10 seconds (the client installs the mod only while no emulator runs), then start
the game again; in Eden, right-click Age of Calamity > Properties > Add-Ons and make sure "AoC Archipelago" is ticked;
the game must be version 1.4.1. If Eden is portable or keeps its data somewhere else, point the client at it with the
Options tab's emulator folder button (or `/emulator_folder`). To install the mod by hand, use the Options tab's
"Export game mod" button (or `/export_mod`): it saves the mod with a HOW TO INSTALL.txt and opens the folder. The change is set while you are on the world map, for the mission under the cursor, so start
missions from the map with the client connected. Units a mission needs where they are (escort targets, objective
units) and your own party never change. Before 0.9.95, challenges and Expansion Pass missions mostly stayed vanilla.

**The Tracker tab shows a pin on the wrong level, or no map.**
Stages with more than one level have level buttons above the map; "All levels" shows every pin. Please report a pin
that sits on the wrong level (mission and check name), as for Road to the Ancient Lab's light seed in 0.9.95.

**The goal counts story missions I haven't played (before 0.9.96).**
When another player finishes and their items are collected, the server marks your locations that held their items as
checked, and clients before 0.9.96 counted those for your goal. Update the apworld and reconnect: the goal then counts
only what your game shows done, and `/todo` lists the collected story missions you still have to play.

**Something went wrong in game.**
Quit without saving, or restore a copy from `%USERPROFILE%\AoC_Archipelago\backups` (the client backs up every save it
replaces).

## Reporting a problem

Open an issue at https://github.com/DrPuffball/aoc-archipelago/issues with what happened and what you expected, your YAML, and the client log (Archipelago `logs`
folder, newest `Launcher_*.txt`). Testers can type `/research on` in the client and attach
`%USERPROFILE%\AoC_Archipelago\research\findings.jsonl` too.
