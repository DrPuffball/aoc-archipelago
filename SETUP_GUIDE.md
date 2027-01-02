# Setup guide: Hyrule Warriors: Age of Calamity in Archipelago

For a new player, from nothing to playing. Windows only: the client works with the game's memory. Two emulators are supported,
**Eden** and **Ryujinx**, and the [PC port](https://github.com/DrPuffball/aoc-pc-port) (early test version; see
"Playing on the PC port"). The client detects which one you are using. New features are built and tested on Eden first.

## What you need

1. **Your own copy of Age of Calamity, updated to v1.4.1**, running in **Ryujinx** (tested with 1.3.3) or **Eden**
   (tested with 0.2.1) on Windows, or built into the [PC port](https://github.com/DrPuffball/aoc-pc-port). The Expansion Pass (both waves) is used by default; without it, set
   `include_dlc: false`.
2. **Archipelago 0.6.7 or newer**: https://github.com/ArchipelagoMW/Archipelago/releases/latest (install it normally).
3. **`hyrule_warriors_aoc.apworld`** (from this project).

No emulator, keys, firmware or game files are provided or linked here.

## One-time setup

1. **Install the apworld:** double-click `hyrule_warriors_aoc.apworld`, or copy it into Archipelago's
   `custom_worlds` folder (usually `C:\ProgramData\Archipelago\custom_worlds`). Restart the Archipelago Launcher.
2. **Set up your emulator:** see "Emulator settings" below.
3. **The game mod installs itself:** the client puts the "AoC Archipelago" mod into Eden and Ryujinx whenever no
   emulator is running (start the client before the game). It shows in the game's Add-Ons list; leave it on. It makes
   shuffled runes work and holds the optional frame-rate support. Remove any other 60 FPS cheat or mod for the game:
   they fight it. The old "AoC Archipelago Runes" mod is removed for you.
4. **Have a save:** start Age of Calamity once in your emulator so a save exists. If you never played, pick New Game,
   wait for the first cutscene, then close the game. Your existing save is safe: the client keeps every save it
   replaces and gives it back (see "Switching seeds").

**Open only one emulator at a time.** With Ryujinx and Eden both open, the client leaves the game and your saves
alone until one is closed.

## Emulator settings

Change these while no game is running, then start the game.

**Eden** (recommended: actively updated, and the faster of the two): Emulation > Configure

| Where | Setting | Value | |
|---|---|---|---|
| CPU | Accuracy | **Unsafe** or Auto | **Needed.** Unsafe gives about 10% more frames in battle. With Accurate or Paranoid the client can't read the game. |
| System, under Core | Memory Layout | **8GB DRAM** | Only for `randomized` enemies or allies, see below. |

**Ryujinx**: Options > Settings

| Where | Setting | Value | |
|---|---|---|---|
| CPU | Memory Manager Mode | **Software** | **Needed.** The client can't read the game without it. |
| System, under Hacks | DRAM Size | **8GiB** | Only for `randomized` enemies or allies, see below. |

Eden can also have settings for one game (right-click the game > Properties); they win over the ones above.

**When do I need the 8 GB setting?** Only if your seed has `enemy_randomizer` or `ally_randomizer` on `randomized` and you want every
random enemy type in the big missions. Those load many more kinds of enemies than the normal game, and with the normal 4 GB they don't
all fit. The game mod uses the extra memory by itself.
- Without it everything still works: the client lets big missions, such as All Hyrule, United, reuse some types. Its log says so.
- The emulator then takes more of your PC's memory. With 16 GB or less in your PC, stay on 4 GB.
- With `shuffled` or `vanilla` enemies and allies you don't need it.

## Playing on the PC port

The [Age of Calamity PC Port](https://github.com/DrPuffball/aoc-pc-port) plays the game without an emulator. It is a separate
project and an early test version: an app builds it on your PC from your own game files and keys. Its
[setup guide](https://github.com/DrPuffball/aoc-pc-port/blob/main/SETUP_GUIDE.md) says what it needs and how to build it.

1. Install Archipelago and the apworld (step 1 above). The other one-time steps are for emulators only.
2. Start the port. In the window that opens, type the room's address, your slot name and the password. The client connects,
   sets up this seed's save and starts the game.

**Updates:** from version 0.1.2 on, the port looks for a newer port and a newer Age of Calamity world when it starts, and installs
them when you say yes. **Help > Check for Updates** in the game's window asks at any time. For a new Archipelago world, close the
Archipelago windows when the updater asks; in the middle of a game with friends you can also wait until it is over. Ports 0.1.0 and
0.1.1 have no updater: run the [newest builder](https://github.com/DrPuffball/aoc-pc-port/releases) once with the same game files and the same
install folder. More in the port's [setup guide](https://github.com/DrPuffball/aoc-pc-port/blob/main/SETUP_GUIDE.md#8-updates).

What is different from an emulator: each seed and slot has its own save, so there is nothing to switch and `/sync_saves` isn't
needed. The game mod is built into the port, and the client tells you when it was built with a different one. Frame rate is set
in the port's **Graphics** menu, not with `/fps`. Problems with the port itself go to
[its own issues page](https://github.com/DrPuffball/aoc-pc-port/issues).

## Make your options (YAML)

Open the Archipelago Launcher > **Options Creator**, pick Hyrule Warriors: Age of Calamity, set what you like and
export the YAML. Or edit `Hyrule Warriors Age of Calamity.yaml` from this project. Give the YAML to whoever generates
the multiworld (they need the apworld too). Every option has a tooltip; good defaults are already set. The options
most people change:

- `starting_character_count`: how many random heroes you start with (default 4).
- `challenge_checks`, `quest_checks`, `lab_checks`, `weapon_checks`, `korok_checks`, `chest_checks`: what holds
  checks (default: challenges, quests, the Royal Ancient Lab, Korok seeds and treasure chests on, weapons off).
- Progress checks, all off by default: `hero_level_checks`, `weapon_level_checks` (a check every few levels),
  `enemy_defeat_checks`, `material_checks` (defeat or gather enough in total; `gathering_check_tiers` and the scales
  set how many and how far).
- `rod_items` (on): the Fire, Ice and Lightning Rod are items and a rod's slot stays hidden until you find it.
  `apple_items` (off): healing apples are an item too.
- `challenge_unlock_order`, `quest_unlock_order`: randomized (a few open, 2-4 more after each completion) or vanilla.
- `mission_unlocks`: `items` (default) = each story mission opens with its own item from the multiworld (you start
  with 2, hinted for free); `story_order` = in order. `first_mission` (default any) picks the starting ones.
- `goal_story_missions`, `goal_challenges`, `goal_quests`, `goal_all_heroes`: what the goal needs (default 20 of the 28 story missions and 50
  challenges). With `final_mission_goal` (on), The Future of Hyrule opens once you have those and clearing it wins.
- `max_heroes` (4-21), `max_story_missions` (4-28), `max_challenge_missions` (0-194), `max_map_quests` (0-445): a shorter run
  with only that many, picked at random; the highest number means no limit. Link is always in. Example for a short run: 4 heroes,
  6 story missions, 15 challenges and 20 quests, with `starting_character_count: 2` so there are heroes left to find.
- `game_mode`: `standard`, `story_only` (every check on story missions, each clear opens the next) or
  `challenges_only` (every check on challenges; no story missions or map quests).
- `difficulty_checks` (extra checks for harder clears) or `difficulty_lock` (clears below a difficulty don't count).
- "Open from the Start" group: Sheikah Sensor, stables, shops and the dye shop open from the start (on), trackers (off).
- `hint_mission_unlocks`, `hint_heroes`: free hints at the start. `hero_level_cap`: heroes stay at 99.
- `sheikah_runes`: `shuffled` (default) = all four runes, Remote Bombs included, are items (uses the game mod);
  `start_with_all` or `vanilla`. Remote Bombs are needed to finish Revali, the Rito Warrior; Urbosa, the Gerudo Chief;
  and When Courage Fails; logic knows this and every other place a rune is required.
- `frame_rate` (experimental): `off` (default, the game's own 30), `fps_60`, `fps_120` or `unlimited`. Above 30 the
  game stays at real speed however many frames your PC manages (`unlimited` goes up to 240). Change it any time in the
  client's Options tab or with `/fps`. Eden and Ryujinx only: the PC port sets its own frame rate.
- `death_link`: share deaths with the other players. A received death defeats your hero at once (the game's normal
  defeat menu; Restart Battle works).

## Play

1. Keep the game **closed**. Open the Archipelago Launcher > **Age of Calamity Client** and connect to the room:
   the address (for example `archipelago.gg:38281`) and your slot name.
2. The client sets up this seed's save by itself and says so in its window ("Starter save installed"), and
   installs or updates the game mod. A new seed starts on the world map with your random starting heroes. The Battle
   of Hyrule Field is shuffled into the story like any other mission (pre-cleared in `challenges_only`).
3. Start Age of Calamity in your emulator and pick **Continue**. The client finds the game by itself
   ("Connected to Age of Calamity in Ryujinx" or "... in Eden", then "Archipelago game mod active").
4. Play. Everything is automatic:
   - Clears, quests and challenges you complete are sent to the multiworld, and Korok seeds and chests the moment you
     pick them up.
   - Heroes, upgrades, quest rewards, runes, weapons, rupees, materials and XP you receive appear in game.
   - The world map only lets you start what your seed has opened, and new challenges and quests open as you go. The
     map redraws by itself when something opens (while you're on its Map tab).
   - The map's own mission and quest descriptions say what their checks hold, and your goal progress is at the top of the
     game window on the world map. `/check_panel on` also lists the checks in a box over the map (lab nodes too).
   - When other players release or collect, quests whose checks are already gone are completed for you. Their
     reward is given too where the client knows it; otherwise they stay open so you can still earn it.

## Switching seeds

Each save belongs to the seed it was played with. To play another seed, close the game, then connect the client to
the other room: it swaps the saves (the one you leave is kept in `%USERPROFILE%\AoC_Archipelago\saves`). Connecting
back to the first room brings its save back, with every hero, level, weapon and clear as you left them. If the game
is still open when you connect, the client waits and switches as soon as you close it.

## Switching emulators (Ryujinx and Eden with one seed)

The client keeps a seed's save the same in both emulators, so you can go back and forth:

1. Start the game once in the other emulator (the title screen is enough) and close it.
2. Type `/sync_saves` in the client. The other emulator's save now belongs to your seed and gets your progress
   (its old content is backed up first).
3. From then on, whenever no game is running, the client copies the newest save over the older one, with a backup in
   `%USERPROFILE%\AoC_Archipelago\backups\save_sync`. It never copies a save with fewer story clears over one with
   more (for example after a New Game); `/sync_saves force` does that on purpose.

Close the game in one emulator before opening the other, and keep the client connected for a few seconds in
between.

## Universal Tracker

Universal Tracker works with this world without your YAML: connect it to your slot and it rebuilds the seed from the
server.

## Client commands (optional)

The client window's **Options** tab has a button or switch for every command, grouped by what it's for: frame rate,
display, your progress, saves and troubleshooting. Hover one to see what it does; buttons ending in "…" ask before
doing anything. Or type them:

`/todo` your goal progress and what you can play now · `/inventory` what you have received · `/gathered` your progress-check totals · `/check_hook` the game connection ·
`/deliver` items waiting for the game · `/saves` which save belongs to which seed · `/sync_saves` copy your save to
the other emulator now · `/emulator_folder` where the client looks for Ryujinx and Eden saves · `/starter_save` replace a save
the client doesn't recognise (it is kept, not deleted) · `/goal_banner on|off` the goal progress banner on the map · `/deathlink on|off|seed` DeathLink on or off
whenever you like (`seed` = your YAML's `death_link`) ·
`/research on|off` game research for testers: records what the game did with each change, on your PC only ·
`/enemies` what the seed does with enemies and allies · `/no_dlc` you don't have the Expansion Pass: takes it out of the goal and
sends its checks (can't be undone) · `/export_mod` save the game mod to install it by hand · `/popups`, `/notice_speaker`,
`/map_rewards`, `/dialogue` what the game's own pop-ups and descriptions show · `/check_panel on|off` a box over the map
with what the highlighted mission, quest or lab node holds (off by default) · `/fps_cutscenes on|off` the higher frame rate in the
pause menu too · `/fps 60|120|unlimited|off|seed` the frame-rate mode (experimental; `seed` goes back to your YAML's choice) ·
`/accept_save` send the clears of a save the client held back (it holds them when a save looks like it belongs to
another seed, for example many clears the server has never seen; only accept if the save really is this seed's).

## Troubleshooting

The full guide is `TROUBLESHOOTING.md`. The most common ones:

- **"No Age of Calamity save found":** start the game once in your emulator. If your Ryujinx is portable or keeps
  its data elsewhere, click **Pick emulator folder…** in the client's Options tab and choose the folder (Ryujinx >
  File > Open Ryujinx Folder shows it), or type `/emulator_folder <that path>`. A portable Eden is found while Eden
  is running.
- **"An emulator is running Age of Calamity but the client can't read the game":** Ryujinx: check Memory Manager
  Mode is Software (then restart the game). Eden: check CPU accuracy is Unsafe or Auto. Both: the game must be v1.4.1 (the
  window title shows it), and pick Continue to load a save.
- **"Several emulators are open":** close all but one.
- **"Save not changed: ...":** the client refused to replace a save it can't place (it says why). Nothing is lost.
- **Something looks wrong in game:** quit without saving, or restore a copy from `%USERPROFILE%\AoC_Archipelago\backups`.
- **Version warning when connecting:** the room was made with an older apworld; it still works, but options added
  later only apply to new rooms.

## Known limits

- Shuffled runes, rods, instant DeathLink and the higher frame rates need the game mod (installed by the client).
  The Battle of Hyrule Field's moblins spawn without runes.
- Frame rates above 30 are experimental: cutscenes and the world map stay at 30, and the pause menu does too
  unless you switch it on in the Options tab. How many frames you get depends
  on your PC (the emulated CPU is the usual limit). In Eden keep "Fast CPU time" off: it makes the game run fast.
- A rod or apple found mid-mission shows in your item palette from the next mission on.
- The Expansion Pass is on by default (include_dlc): the Guardian of Remembrance missions are story missions, EX
  challenges and quests hold checks, and Purah & Robbie, Sooga and the Battle-Tested Guardian are items. EX Alerts
  stay playable but never hold checks (except Forgotten Temple). Without the DLC, set include_dlc: false. If a
  seed includes it anyway, the client warns you; type /no_dlc to take the DLC out of the goal and send its checks.
- Maz Koshia's trials: each trial is the next fight, so its item opens the quest. Other quest rewards come straight from their items.
- Ryujinx and Eden are both tested in full play (Eden 0.2.1).
