HYRULE WARRIORS: AGE OF CALAMITY - ARCHIPELAGO RANDOMIZER
=========================================================

An Archipelago (https://archipelago.gg) multiworld randomizer for Hyrule Warriors: Age of Calamity, played on
the Eden or Ryujinx emulator on Windows, or on the PC port (see THE PC PORT below). New features are built and tested on
Eden first. A live client runs beside the game and does everything automatically: it sends
your checks, gives you the items your friends find, locks and unlocks heroes, missions, challenges and quests, and
shows short notices over the game window.

DOWNLOAD THE APWORLD (latest version):
  https://github.com/DrPuffball/aoc-archipelago/releases/latest/download/hyrule_warriors_aoc.apworld

Latest version, ready to install (double-click it). All versions and notes: https://github.com/DrPuffball/aoc-archipelago/releases.

PC PORT (plays the game without an emulator, early test version):
  https://github.com/DrPuffball/aoc-pc-port

Testing release. The game is huge and there is a lot of ground to cover. Please report anything odd (see
REPORTING PROBLEMS below).

WHAT YOU NEED
-------------

- Computer: Windows (the client reads and writes the emulator's memory; Linux/macOS are not supported)
- Emulator: Eden (tested 0.2.1; recommended, actively updated and faster) or Ryujinx (tested 1.3.3), set up with your own keys and firmware dumped from your
  own Switch. The client detects which one you use; open only one at a time. No emulator, keys, firmware or game
  files are provided or linked here. Or, instead of an emulator, the PC port (see THE PC PORT below).
- Game: Your own legally dumped Hyrule Warriors: Age of Calamity (Switch, title ID 01002B00111A2000) updated to v1.4.1. The Expansion Pass (both waves) is used by default; without it, set include_dlc: false. This project contains no game files.
- Archipelago: 0.6.7 or newer (download: https://github.com/ArchipelagoMW/Archipelago/releases/latest)
- This world: hyrule_warriors_aoc.apworld (direct download: https://github.com/DrPuffball/aoc-archipelago/releases/latest/download/hyrule_warriors_aoc.apworld)

INSTALLATION (ONCE)
-------------------

1. Install Archipelago.
2. Download hyrule_warriors_aoc.apworld
   (https://github.com/DrPuffball/aoc-archipelago/releases/latest/download/hyrule_warriors_aoc.apworld)
   and double-click it (or copy it into Archipelago's custom_worlds folder,
   usually C:\ProgramData\Archipelago\custom_worlds). Restart the Archipelago Launcher.
3. Emulator settings (change them while no game is running).
   Eden, Emulation > Configure:
     CPU > Accuracy: Unsafe (about 10% faster in battle) or Auto. Not Accurate or Paranoid: the client can't read the
     game with those.
   Ryujinx, Options > Settings:
     CPU > Memory Manager Mode: Software. The client can't read the game without it.
   Only for seeds with enemy_randomizer or ally_randomizer on randomized, if you want every random enemy type in the big
   missions, and only with more than 16 GB of memory in your PC:
     Eden: System > Memory Layout: 8GB DRAM. Ryujinx: System > DRAM Size: 8GiB.
     Without it the client lets big missions reuse some enemy types so that they can load.
4. Make sure the game is updated to v1.4.1 in your emulator.
5. Nothing to install in the emulator: the client puts the "AoC Archipelago" game mod into Eden and Ryujinx by
   itself whenever no emulator is running (start the client before the game) and keeps it up to date. Leave it on in
   the game's Add-Ons list, and remove any other 60 FPS cheat or mod for the game.
6. Start the game once in your emulator so a save exists (if you never played: New Game, wait for the first
   cutscene, close the game).

THE PC PORT (INSTEAD OF AN EMULATOR)
------------------------------------

https://github.com/DrPuffball/aoc-pc-port

An app that turns your own copy of the game (v1.4.1) into a native PC program, with your own game files and keys. It is a
separate project and an early test version; what it needs, how to build it and what is known to work is in its own guide.

With this randomizer: install Archipelago and this apworld as above (steps 1 and 2; steps 3 to 6 are for emulators), start the
port, and type the room address, your slot name and the password in the window that opens. The client connects, sets up this
seed's save and starts the game. Each seed and slot has its own save there. The game mod is built into the port; the client
tells you when the port was built with a different one. From 0.1.2 on the port updates itself and this apworld: it asks at start, or
choose Help > Check for Updates in the game's window. Frame rate is set in the port's Graphics menu. Report problems with
the port itself at https://github.com/DrPuffball/aoc-pc-port/issues.

MAKING YOUR OPTIONS
-------------------

Archipelago Launcher > Options Creator > Hyrule Warriors: Age of Calamity, or edit the sample
Hyrule Warriors Age of Calamity.yaml (change name:). Give the YAML to whoever generates the multiworld; they need
this apworld installed too. The defaults are the tested setup; the options most people change:

- starting_character_count: random heroes you start with (default 4).
- challenge_checks / quest_checks / lab_checks / weapon_checks / korok_checks / chest_checks: what holds checks
  (default: challenges, quests, the Royal Ancient Lab, Korok seeds and treasure chests on, weapons off).
- Progress checks (all off by default): hero_level_checks, weapon_level_checks (a check every few levels),
  enemy_defeat_checks and material_checks (defeat or gather enough in total), with gathering_check_tiers and scales.
- rod_items (on): the Fire, Ice and Lightning Rod are items; a rod's slot stays hidden until you find it.
  apple_items (off): healing apples are an item too.
- challenge_unlock_order / quest_unlock_order: randomized (default) or vanilla.
- mission_unlocks: items (default) = each story mission opens with its own item from the multiworld (you start
  with 2); story_order = in order.
- first_mission: which missions you can start on (default any story mission; random_early = chapters 1-2).
- goal_story_missions / goal_challenges / goal_quests / goal_all_heroes: what the goal needs (default 20 of the 28
  story missions and 50 challenges). With final_mission_goal (on), The Future of Hyrule opens once you have them and clearing it wins.
- max_story_missions / max_challenge_missions / max_map_quests: a shorter run with only that many random story missions,
  challenges and quests (highest number = no limit). A goal above a limit becomes the limit; items that don't fit get extra
  checks spread evenly over what is left (clears, quests, Korok seeds, chests).
- game_mode: standard, story_only (every check on story missions, each clear opens the next) or challenges_only
  (every check on challenges, no story or map quests).
- difficulty_checks / difficulty_lock: extra checks for harder clears, or clears below a difficulty don't count.
- Open from the Start: Sheikah Sensor, stables, shops and dye shop open from the start (on); trackers pre-done (off).
- hint_mission_unlocks / hint_heroes: free hints; hero_level_cap: heroes stay at 99 (level-ups still refill you).
- filler_weights: filler mix (default about 40% material bundles in three sizes).
- sheikah_runes: shuffled (default; all four runes, Remote Bombs included, are items) | start_with_all | vanilla.
- frame_rate (experimental): off (default, the game's own 30) | fps_60 | fps_120 | unlimited. Above 30 the game
  stays at real speed however many frames your PC manages (unlimited goes up to 240). Change it any time in the
  client's Options tab or with /fps. Eden and Ryujinx only: the PC port sets its own frame rate.
- death_link: share deaths with the other players. A received death defeats your hero at once (the game's normal
  defeat menu, Restart Battle works).

GENERATING AND HOSTING A ROOM (the host does this once per run)
---------------------------------------------------------------

The archipelago.gg website can't generate games for custom worlds like this one, so the host generates locally:

1. Install this apworld (see above) and put every player's YAML into Archipelago's "Players" folder
   (usually C:\ProgramData\Archipelago\Players).
2. Archipelago Launcher > Generate. The finished game appears as a .zip in Archipelago's "output" folder.
3. Host it: upload that .zip at https://archipelago.gg/uploads (free, gives you a room address to share),
   or Archipelago Launcher > Host to run the server on your own PC.
4. Every player connects the Age of Calamity Client to that room address with their slot name.

PLAYING
-------

1. Keep the game closed. Archipelago Launcher > Age of Calamity Client > connect to the room (address, e.g.
   archipelago.gg:38281, and your slot name).
2. For a new seed the client installs a starter save by itself ("Starter save installed"): the game's forced
   opening is skipped, and you start on the world map with your random starting heroes and the seed's opening
   missions. The Battle of Hyrule Field is shuffled into the story like any other mission (pre-cleared in
   challenges_only). Your previous save is kept (see below).
3. Start Age of Calamity in Ryujinx or Eden and pick Continue. The client finds the game by itself.
4. Play normally. Notices appear in the emulator window: items sent and received, what a gift went to, and - when you
   highlight a mission, challenge or quest on the world map - what its checks hold. When an item opens something, the
   world map redraws by itself.

Switching emulators: the client keeps a seed's save the same in Ryujinx and Eden. Start the game once in the other
emulator, close it, and type /sync_saves; after that, whenever no game runs, the newest save is copied over the
older one (with a backup; never a New Game over progress).

Switching between seeds: each save belongs to the room it was played in. Close the game and connect to another
room: the client swaps the saves (yours are kept in %USERPROFILE%\AoC_Archipelago\saves) and gives each room its own
save back. It never replaces a save while the game runs, nor a save with progress it can't place
(/starter_save does that on purpose, keeping a copy).

The client window's Options tab has a button or switch for every command, grouped by what it's for (frame rate,
display, your progress, saves, troubleshooting); hover one to see what it does. The Tracker tab shows mission cards with progress bars (found / in logic /
out of logic), an item grid of what you have, and each mission's Korok seeds and treasure chests drawn where they are. Typed commands work too: /todo (goal
progress, what to play), /inventory, /gathered, /check_hook, /deliver, /saves, /sync_saves, /emulator_folder, /export_mod,
/starter_save, /goal_banner, /deathlink (on/off any time), /popups, /notice_speaker, /map_rewards, /check_panel, /dialogue, /enemies,
/no_dlc, /research, /fps (frame-rate mode), /fps_cutscenes (pause menu), /accept_save. Full details: SETUP_GUIDE.md.

Save safety: if the first read after connecting shows many clears the server has never seen, or would finish your
goal at once (another seed's save in the slot), the client holds them back. Type /accept_save only if the save really
is this seed's.

HOW THE RANDOMIZER WORKS
------------------------

- Checks: clearing story missions, challenges and quests, Korok seeds ("Korok Seed: <mission> #n") and treasure
  chests ("Treasure Chest: <mission> #n"), sent the moment you pick them up (weapon pickups and progress checks
  optional). When there are more items than
  checks, extra "bonus" checks are spread evenly over the missions you can play before the goal.
- Items: heroes, per-hero upgrades (hearts, combo moves, special gauge, abilities), quest rewards, mission unlock
  items, the four Sheikah Slate runes (with sheikah_runes: shuffled), the three rods (rod_items), XP Boosts (each raises the XP multiplier for heroes and weapons, from 1x:
  xp_boosts, xp_boost_percent; needs the game mod the client installs), and filler (hero XP gifts, weapon bundles, rupees, material bundles,
  meals). Most quest-reward items give their reward directly (recipes, Sheikah Sensor, rune and stat upgrades,
  discounts, Smithy upgrades, lessons, dyes, research, Expansion Pass abilities and royal gifts). Buying the quest only
  sends its check. Maz Koshia's trials are the exception: each trial is the next fight, so its item opens the quest.
- Royal Ancient Lab (with lab_checks): the lab is on the map from the start and all 35 nodes are open. Each node you buy
  sends a check. It still needs its materials and its own condition, such as 100 Remote Bomb kills. The two relic nodes
  need The Future of Hyrule, so with final_mission_goal they hold no checks. Most rewards are items.
- Side content opens at random by default: a few challenges and quests are open from the start and every completion
  opens 2-4 more (post-story ones included). Either kind can be set to the game's own order instead.
- Pop-ups: item notices also show in the game itself: the character pop-up in missions, the map's message window
  on the world map (several in one window; A closes it). /popups to switch off. /notice_speaker picks who says them
  in missions: a random character (default) or the hero you control.
- Quest, challenge and story mission descriptions in the game list what their checks really hold (/map_rewards).
- Battle Info (X) on the world map works for every mission, cleared or not (game mod).
- shuffle_dialogue (off by default) mixes up the character lines that pop up during missions, just for fun.
- enemy_randomizer (shuffled by default; also vanilla or randomized): shuffled (each enemy type becomes another of its tier, everywhere) or
  randomized (every enemy gets its own random type). Tiers: regular, elite (Moblins, Hinoxes, Lynels...), boss (the
  Blights, Astor, story characters); escorts change with their leader. ally_randomizer does the same for your allies.
  mix_enemy_tiers (off by default) lets elites and bosses (all lock-on enemies) change into each other; regular
  enemies (the army you can't lock onto) still only change among themselves.
  Both are fixed for the seed and cover story missions, challenges and Expansion Pass missions. The Expansion Pass's
  own enemy types are only used with include_dlc and when your game has the DLC. keep_final_boss (on by default)
  keeps Calamity Ganon as the final boss, keep_lab_guardian (on by default) keeps the Guardian in Road to the Ancient
  Lab. With enemies shuffled or randomized, enemy defeat checks and monster-part material checks are left out.
- max_heroes (4-21, all by default): Link and random heroes up to the number; the rest leave the seed.
  goal_all_heroes counts only the seed's heroes; goal_hope_of_all_hyrule keeps every hero (the cap is ignored).
- Rune requirements: Remote Bombs are needed to finish Revali, the Rito Warrior; Urbosa, the Gerudo Chief; and When
  Courage Fails: logic makes sure the bombs are reachable before it expects these clears. Some challenges, Royal Ancient Lab nodes, Korok seeds (14 of 134)
  and treasure chests (14 of 181) need a rune or rod too; the six still-balloon Korok seeds need Link (his arrows)
  or Stasis. Logic and Universal Tracker know exactly which: the list comes
  from the game's own data (REVERSE_ENGINEERING.md). /todo marks a story mission you can't finish yet.
- Nothing locks after Calamity Strikes: the game closes missions and quests there until you have their Champion; the
  client switches that rule off. Every story mission, Calamity Strikes too, follows the seed's order. (In seeds made
  before 0.9.104 Calamity Strikes still waits for Mipha, Daruk, Revali and Urbosa.)
- Heroes you don't have are locked (never during a battle); story missions put your own heroes in their forced party
  slots.
- When another player releases or collects, quests whose checks are gone are completed for you (with their reward
  where the client knows it).

KNOWN LIMITATIONS
-----------------

- Windows only, game v1.4.1 only. The PC port is an early test version, tried on one PC. Ryujinx needs Memory Manager Mode Software; Eden needs CPU accuracy Unsafe or Auto. Both are
  tested in full play (Eden 0.2.1: a whole session of missions, quests, items, DLC and save switching).
- Shuffled runes, rods, instant DeathLink and the higher frame rates need the game mod (the client installs it).
- Frame rates above 30 are experimental: cutscenes and the world map stay at 30, and the pause menu does
  too unless you switch it on in the Options tab. Flurry rushes can feel a little off. Frames depend on your PC (the emulated
  CPU is the usual limit). In Eden keep "Fast CPU time" off: it makes the game run fast.
- A rod or apple found mid-mission shows in your item palette from the next mission on.
- The Expansion Pass is on by default (include_dlc): the Guardian of Remembrance missions are story missions, EX
  challenges and quests hold checks, and Purah & Robbie, Sooga and the Battle-Tested Guardian are items. EX Alerts
  stay playable but never hold checks (except Forgotten Temple). Without the DLC, set include_dlc: false. If a
  seed includes it anyway, the client warns you; type /no_dlc to take the DLC out of the goal and send its checks.
- Post-story missions started before the story ends are untested: report any that won't load or behave oddly.
- The world map has twice got stuck in its "new icons appear" sequence (under investigation): returning to the title
  screen usually helps; save often.
- Three lab nodes keep the game's own reward (Roll Out the Research, The Technology of Disassembly, Sensor of the Heart).
- Universal Tracker works without your YAML: connect it to your slot and it rebuilds the seed from the server.

REPORTING PROBLEMS
------------------

First see TROUBLESHOOTING.md (the usual fixes: close the game before switching seeds, start the client
before the emulator so it can install the game mod, /todo for what the goal needs).

Open an issue: https://github.com/DrPuffball/aoc-archipelago/issues with: what happened and what you expected, your YAML, the client log (Archipelago's
logs folder, newest Launcher_*.txt).
Testers can also type /research on in the client: it then records which of its changes the game kept
or undid, quest rewards, and the client's last actions if the game crashes, in
%USERPROFILE%\AoC_Archipelago\research\findings.jsonl; attach that file too.

SOURCE
------

hyrule_warriors_aoc/ is the world (logic, items, options), its client (client/) and tests (test/).
REVERSE_ENGINEERING.md explains how the game keeps its state and how the client reads and changes it (for anyone,
human or AI, picking up the project).
