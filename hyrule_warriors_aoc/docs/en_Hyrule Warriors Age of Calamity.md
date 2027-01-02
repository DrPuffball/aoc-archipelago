# Hyrule Warriors: Age of Calamity

## Before you start: the starter save

Start the Archipelago client and connect to your slot **before** booting the game. For a new seed the client
installs a **starter save** in your emulator (your old save is backed up in `%USERPROFILE%/AoC_Archipelago/
backups`). Then boot Age of Calamity in Ryujinx or Eden and pick **Continue**: the game's forced opening (The Battle
of Hyrule Field with Link and Impa) is skipped and you start on the world map with your starting heroes and the
seed's first missions (`first_mission`, default any story mission; with the default `mission_unlocks: items` you
start with 2 unlocked).

**The Battle of Hyrule Field** is a normal story mission: it can be in any slot,
has its own unlock item and real checks, and plays as the game's own first mission (the opening, then the battle as
Link) when you get to it. The client's game mod stops the game from forcing it at the start; the client installs the
mod by itself while the emulator is closed. (In Challenges Only it comes cleared in the starter save.)

**Switching seeds:** each save belongs to the seed it was played with. Connect to another seed with the game closed
and the client swaps the saves: the current one is kept in `%USERPROFILE%/AoC_Archipelago/saves`, and the other
seed gets its own save back (or a starter save if it's new). While the game runs another seed's save, the client
leaves the game alone until you close it. A save with progress the client has never seen with any seed is only
replaced by `/starter_save` (it's kept as "unclaimed"). `/saves` lists which save belongs to which seed.

**Switching emulators:** one seed's save can live in both Ryujinx and Eden. Start the game once in the other
emulator, close it, and type `/sync_saves`; the client then keeps both copies the same whenever no game runs. Open
only one emulator at a time.

**PC port:** the game can also be played without an emulator on the [PC port](https://github.com/DrPuffball/aoc-pc-port) (a separate
project, early test version). Start the port and connect in the window it opens; it sets up this seed's save by itself.
**Help > Check for Updates** in its window updates the port and this world.

## Where is the options page?

The [player options page for this game](../player-options) contains all the options you need to configure and export a
config file.

## What does randomization do to this game?

Heroes, upgrades, quest rewards, weapons and filler are shuffled into the multiworld; the things you accomplish become
checks that send items to other players.

**Checks (locations)** - story mission clears always; optionally (the `weapon_checks`, `challenge_checks` and
`quest_checks` toggles, default challenges and quests): weapon pickups, challenge missions and side quests.
`difficulty_checks` adds one check per mission (and challenge) for each harder difficulty you clear it on. When
there are more items than checks, story and challenge clears get bonus checks (sent with the clear).
`side_check_density` thins the quest, challenge and Korok checks for shorter games. Quests for services open from
the start (stables, shops, dye shop, Sheikah Sensor, the Expansion Pass's Royal Ancient Lab; options in the "Open from the Start" group) hold no check. Expansion Pass
content (on by default with `include_dlc`) is treated like the base game's: the 8 Guardian of Remembrance missions
are story missions (goal, unlock items), EX challenges and quests are checks, and the DLC heroes are items. Without
the DLC in your emulator the client warns you, and `/no_dlc` takes it out of the goal and sends its checks.

**Items**
- Heroes: you start with `starting_character_count` (default 4) random heroes from `starting_character_pool`
  (any of the seed's heroes if none of the pool is in the seed, e.g. an empty pool); the rest arrive as items. `hint_heroes` hints them all from the start.
- Mission unlocks (`mission_unlocks: items`): each story mission opens with its own item; `hint_mission_unlocks`
  hints them all.
- Upgrades: Heart Containers, Combo Upgrades, Special Gauge Upgrades and Enhanced Abilities per hero, plus
  Progressive Weapon Capacity, Progressive Seal Slot and Weapon Fusion.
- XP Boost (`xp_boosts`, default 4): all XP is multiplied by one value that starts at 1x (the game's own XP), and
  each XP Boost raises it by `xp_boost_percent` (default 50%, so the defaults reach 3x). It applies to hero XP from
  enemy defeats and mission results and to weapon XP from fusion; the Training Camp (it sells a chosen level) and XP
  gifts are unchanged. It needs the game mod, which the client installs.
- Quest rewards (`quest_reward_items`, 0 = vanilla). Rewards that only raise a number (hearts, lessons, apple
  capacity...) are progressive items; groups of different rewards (recipes, shops, stables, discounts, Smithy
  upgrades, research quests, dyes, Divine Beast upgrades, EX reward quests) are one item per reward, named after
  its quest, such as `Recipe (A Feast of Greens)`. Most give their reward directly: recipes, the
  Sheikah Sensor and its research, Divine Beast upgrades, rune cooldowns, heart recovery, damage taken, enemy XP, treasure detector,
  blacksmith and rust/seal upgrades, discounts, Smithy upgrades, Training Camp and cooking lessons, dyes, apple
  capacity, research rewards, Expansion Pass abilities and royal gift weapons. The client undoes a quest's own reward until its item arrives. Maz Koshia's trials are the exception: each trial is the next fight, so its item opens the quest.
- Royal Ancient Lab rewards (with `lab_checks`): each node you buy sends a check; its reward is an item, such as `Buy Apples (An Abundance of Apples)` or a lab weapon. All 35 nodes are open from the start; each still needs its materials and its own condition, such as defeating 100 enemies with Remote Bombs.
- Weapons.
- Filler (weights set by `filler_weights`): character XP gifts, free weapons (Extra Weapon 1, Weapon Bundle 3, Large
  Weapon Bundle 5, for different heroes), Rupee Pouches, Small / regular / Large Material Bundles, Hearty Meals.

## Goal

Shorter runs: `max_story_missions` (4-28), `max_challenge_missions` (0-194) and `max_map_quests` (0-445) limit how many of
each your seed has; their highest number means no limit. They are picked at random, everything else leaves the seed (no
checks, no unlock items) and stays closed in the game. A goal higher than its limit becomes the limit. Items that no longer
fit get extra checks, spread evenly over the story missions, challenges, quests, Korok seeds and chests that are left, so one
of them can send several items. With a story or challenge limit, quests, lab nodes, weapon pickups and gathering checks never
hold an item someone needs to progress. The Future of Hyrule is always in with `final_mission_goal`. Not used with
`goal_hope_of_all_hyrule`; the story limit doesn't apply to Challenges Only, the challenge limit not to Story Only.

`goal_story_missions` (2-28, default 20; the base game has 20, the DLC adds 8) sets how many story missions the
goal needs, and `goal_challenges`
(0-168, default 50) how many challenge missions on top. With `final_mission_goal` (on by default) The Future of Hyrule
has no unlock item: it opens once you have the other clears, and clearing it wins. `goal_difficulty` makes the goal's
clears count only on that difficulty or a harder one (a harder clear counts for every easier difficulty).
`difficulty_lock` goes further: no clear below that difficulty counts for anything, and the client raises the game's
difficulty setting to at least that level whenever you are on the map.
`goal_hope_of_all_hyrule` adds The Hope of All Hyrule (every region's map at 100%) to the goal: a very long run. With `final_mission_goal`, clear The Future of Hyrule first (some of the map opens only after it); the goal is done once both are. Not available in `challenges_only`.

## Game modes

`game_mode` changes the shape of the run. Both alternatives open every service from the start and put every check
on level clears, spread evenly (bonus checks sent with each clear); recipes are items.
- **Story Only:** every check is on story missions (the Guardian of Remembrance missions too with the DLC). Each
  clear opens one new random story mission; with `mission_unlocks: items` (the default) story missions open by
  their unlock items instead, as in Standard. The goal is `goal_story_missions` clears. Korok seed and chest checks
  are the story missions' own (122 seeds, 153 chests, plus the Expansion Pass story's 28 chests).
- **Challenges Only:** every check is on challenge missions; story missions (except the pre-cleared Battle of
  Hyrule Field) and map quests don't appear. Each clear opens 3-8 more challenges; with
  `challenge_unlock_order: items` each challenge opens by its own unlock item instead, and 12 start unlocked. The goal
  is `goal_challenges` clears (0 = 50). Korok seed checks are the 12 seeds inside challenges; chest checks are only
  the Expansion Pass story's 28 chests (with the DLC those missions are challenges here).

## Pacing and DeathLink

There are no traps. With `steady_rewards` (on by default) story mission clears never hold your own filler.
`hero_level_cap` keeps heroes at 99 (they still level up and refill). With `death_link` on, your hero's HP reaching 0
in a mission is sent to the others, and a death from someone else defeats you at once: your health drops to 0 and the
game's normal defeat menu comes up (Restart Battle / Exit Scenario). Deaths that arrive while you're not in a mission are
ignored, and one that arrives while the game is paused lands when you unpause. (This needs the client's game mod from
0.9.91; with an older copy still installed your health stays at 0 until the next hit instead. Close the emulator once
and the client updates it.)

## Side content

With `challenge_unlock_order` and `quest_unlock_order` randomized (default), a random handful of challenges and
quests is open from the start and every completion (story clear, challenge or quest) opens 2-4 more. The client opens
and closes them in game and shows "Now open: ..." over the emulator window. Set either to vanilla to keep the game's
own order. `challenge_unlock_order: items` (off by default) makes every challenge open with its own
"Unlock: <challenge>" item instead, like story missions with `mission_unlocks: items`; it needs challenge checks.
Maz Koshia's trial and the fairy fountain challenges still wait for their quests. When another player
releases or collects, quests whose checks are already gone are completed for you (with their reward when the client
knows it). `region_hope_checks` makes each region's 100% "Hope" quest a check.

## Korok seeds, chests and progress checks

`korok_checks` and `chest_checks` (on by default) make every Korok seed ("Korok Seed: <mission> #n") and treasure chest
("Treasure Chest: <mission> #n") a check, sent the moment you find it. The 14 seeds and 14 chests that need a
rune (see "Sheikah Slate runes") expect that rune first; the others only need their mission.

The client's **Tracker** tab shows what is left in your seed, coloured green (found), gold (in logic now) and red
(out of logic), with the same logic as the generator:
- **Overview**: a card per mission and challenge, grouped by chapter, with its Korok seeds and chests found, what is
  in logic, whether it still needs its Unlock item, and a progress bar.
- **Items**: a tile per hero, rune, rod, upgrade and feature (lit once received, with have / in the seed counts; the
  XP Boost tile shows your XP multiplier), plus mission unlocks, weapons, quest and lab rewards.
- **Map & checks**: a mission's Korok seeds (leaves) and treasure chests (chest icons) drawn where they are on a map of
  the stage (traced from the game's own minimap, so it matches what you see when you pause), with the Korok puzzle
  type and any rune or rod a spot needs (point at one), and its checks listed beside it. On stages with more than one
  level, pick a level above the map (like the game's level switch): that level lights up and seeds and chests on
  other levels fade. During a mission a yellow arrow shows where your hero is and which way it faces.
With "Follow game" on, it picks the mission under the world map's cursor in the game. During a mission, opening the
Tracker tab shows that mission's map first. Only this seed's missions are listed: with Story Only, Challenges Only or
without the Expansion Pass, the others stay out.

Off by default ("Progress Checks" group):
- `hero_level_checks`: a check per hero every `hero_level_check_interval` levels up to `hero_level_check_max`
  ("Hero Level: Link Lv 20"). A level is in logic once you have the hero and have cleared any story mission
  recommended at that level or higher.
- `weapon_level_checks`: a check per hero when their best weapon reaches every `weapon_level_check_interval` levels
  up to `weapon_level_check_max` ("Weapon Level: Link Lv 10"). The game caps weapons at 20, 25 after A Monumental
  Undertaking and 30 after The Legendary Blacksmith; levels above a cap need its quest (or are left out). Logic
  asks only for the hero, the Smithy (with `weapon_fusion` as an item) and those quests, not for story progress.
- `enemy_defeat_checks`: enough of an enemy type defeated, counted by the trophies earned in total ("Defeated: Lynel
  (1)"). `material_checks`: enough of a material gathered in total ("Gathered: Hyrule Herb (2)"). Up to
  `gathering_check_tiers` rising counts each, scaled by `enemy_defeat_scale` / `material_scale` (percent). The client
  keeps the totals from the moment the seed first connects: spending doesn't lower them, and materials the client
  hands you don't count. Type `/gathered` (or use the Options tab) to see your totals and the next count each needs.
  A material held at the game's 999 limit gains nothing until some is spent.

## Sheikah Slate runes

`sheikah_runes` (default `shuffled`): all four runes from the start (`start_with_all`), `shuffled` (each rune is an item, Remote
Bombs too) or `vanilla` (from the story: Remote Bombs and Cryonis in The Battle of Hyrule Field, Magnesis and Stasis in
Road to the Ancient Lab).

Some missions can't be finished without a rune, and logic waits for it:

- **Remote Bombs:** Revali, the Rito Warrior; Urbosa, the Gerudo Chief; When Courage Fails.
- The matching rune for each Mastering challenge, and all four runes for EX Battle Research: Items.
- If rods are items: the Fire Rod for EX Battle Research: Items and the Ice Rod for EX The Budget Battle.
- Royal Ancient Lab (`lab_checks`): Remote Bombs for Power Play: Bombs Away, Magnesis for Magnetic Mayhem, Stasis for Go
  with the Flow, Cryonis for Nice and Icy, and the Fire Rod (if rods are items) for An Apple a Day.

Korok seeds and treasure chests that need one (the numbers are the ones in their check names):

| Rune | Korok seeds | Treasure chests |
|---|---|---|
| Remote Bombs | Revali #8, Urbosa #9, The Road Home, Besieged #3, Calamity Strikes #5, Air and Lightning #5, The Great Plateau #7, Defend Hyrule Castle #1 | Calamity Strikes #7, The Future of Hyrule #7 and #8 |
| Stasis | Revali #7, Urbosa #7, Destroy the Yiga Clan! #2, When Courage Fails #1, Water and Fire #2, Air and Lightning #4, All Hyrule, United #6 | none |
| Magnesis | none | Road to the Ancient Lab #2 and #6, Revali #3, Urbosa #9, The Yiga Clan Attacks! #8, The Road Home, Besieged #9, When Courage Fails #8, Air and Lightning #9, The Great Plateau #10, EX Battle of Goponga Village #5, EX Battle for Kakariko Village #6 |

The six still-balloon Korok seeds (The Battle of Hyrule Field #2, Road to the Ancient Lab #3, Mipha #1, The Yiga Clan
Attacks! #3, Freeing Korok Forest #8, Hair-Width Trial: Expert+ #1) dodge melee hits: logic expects Link (his arrows)
or Stasis for them.

Universal Tracker uses the same logic. The very first mission of a run is always one you can finish, and `/todo`
marks a story mission you can't finish yet.

The unmodded game hands runes out whenever those story missions count as cleared, so the client installs a small game
patch (the "AoC Archipelago" mod for game version 1.4.1, which also does the frame rates below) into Eden's and Ryujinx's mod folders while the emulator is
closed. With it, the game shows exactly the runes the client gives. Start the client before the game.

## In-game pop-ups

- Items you receive or send, and hints, also show in the game itself: in a mission in the character pop-up (one every
  few seconds; a flood becomes one summary line), on the world map in the map's own message window (several notices
  in one window, up to four lines; press A to close it, as with the game's own notices). On the map they wait while a
  menu or another tab is open. `/popups off` (or the client's Options tab) keeps them to the notices over the game
  window only. `/notice_speaker random|hero` picks who says them in missions: a random character (default) or
  the hero you control (Terrako speaks for Link).
- Every mission on the world map offers Battle Info (X), cleared or not (the game normally waits for a clear), so
  story missions' descriptions with their rewards can be read before playing them.
- Quest, challenge and story mission descriptions in the game show what their checks really hold ("Reward: JB's
  Flippers", or "Rewards:" with one per line; "?" until the server has said, "All checks done", "No check in this
  seed"). `/map_rewards off` (or the Options tab) puts the game's own descriptions back. `/check_panel on` also
  lists the checks in a box over the map, for Royal Ancient Lab nodes too (off by default).
- `shuffle_dialogue` (off by default, just for fun): the character lines that pop up during missions are shuffled, so
  everyone says someone else's lines. Objectives and mission notices stay as they are, and voices aren't changed.
  `/dialogue on|off|seed` or the Options tab change it for your own game at any time.

## Enemies, allies and heroes

- `enemy_randomizer` (`shuffled` by default): changes which enemies appear in missions, always within a tier:
  regular enemies (the ones you can't lock onto: Bokoblins, Lizalfos, Chuchus, Keese, Octoroks, Pebblits, Yiga
  Footsoldiers, soldiers), elites (Moblins, Taluses, Hinoxes, Lynels, Wizzrobes, Guardians, Blademasters, captains,
  Moldugas) and bosses (the Blights, Ganon, Astor, Sooga, Kohga and the other story characters you fight).
  `shuffled`: every enemy type becomes another type of its tier, the same in every mission (all Bokoblins become, say,
  Lizalfos). `randomized`: every single enemy gets its own random type from its tier. Strong and weak copies of a
  type stay strong or weak, and an enemy's escort troops change with it (a regular squad stays one type). Big missions
  reuse some types so that they can load, unless the emulator gives the game 8 GB of memory (setup guide). Needs the
  game mod the client installs. The setting is fixed for the seed (`/enemies` only shows it). Missions that count
  enemies stay possible: where you must reach a number of KOs or defeat every enemy of one regular type, those enemies
  stay as they are, while elites and bosses still change (all the ones of one goal into the same type). The challenge-only
  stand-ins (the 1 HP enemies of some challenges) stay as they are. With shuffled or randomized enemies,
  `enemy_defeat_checks` and the monster-part `material_checks` are left out (the enemies aren't where their counts
  expect them). Story missions, challenges and Expansion Pass missions all change; the Expansion Pass's own enemy
  types (its new Wizzrobes, Moblin variants and others) are only used with `include_dlc` and when your game has the
  DLC (or until `/no_dlc`). Units a mission's script needs where they are (escort targets such as the Rito child,
  Purah and Robbie, objective units) and your own party never change.
- `mix_enemy_tiers` (off by default): with enemies or allies shuffled or randomized, elites and bosses (every enemy
  you can lock onto) change into each other, so a Moblin can become a Blight and Astor a Lynel. Regular enemies (the
  army you can't lock onto) still only change among themselves. Off: each tier stays separate.
- `keep_final_boss` (on by default): Calamity Ganon stays the final boss of The Future of Hyrule when enemies change
  (the rest of that mission's bosses still change).
- `keep_lab_guardian` (on by default): the Guardian in Road to the Ancient Lab stays a Guardian when enemies change.
  Off: it can become any other elite.
- `max_heroes` (4-21, all heroes by default): how many heroes the seed has. Link is always in it,
  the rest are picked at random; the others leave the seed entirely (unlock
  items, upgrades, level checks, weapons and weapon checks, their training challenges, their Royal Ancient Lab nodes, and
  the quests behind those). For a short run, use it with `max_story_missions`, `max_challenge_missions` and `max_map_quests`. The
  Expansion Pass story missions stay. A story mission that forces a left-out hero plays as `story_party` says for a hero you don't have (`vanilla` plays as
  `free` here). `goal_hope_of_all_hyrule` needs every hero, so with it `max_heroes` is ignored. The every-hero goal
  counts only the seed's heroes.
- `ally_randomizer` (`vanilla` by default): the same for your allies (soldiers, captains and story characters
  fighting with you; never your own party), with the same tiers and modes (and `mix_enemy_tiers`). Fixed for the
  seed too.

## Elemental rods and apples

`rod_items` (default on): the Fire Rod, Ice Rod and Lightning Rod are items. A rod whose item hasn't been found has no
slot in the item palette (hold L) at all, and one picked up in a mission is taken away again. The palette is set up when
a mission loads, so a rod found mid-mission appears from the next mission on. The lab's
"An Apple a Day" research (fire rod kills) expects the Fire Rod first. Off: the rods work as in the normal game.

`apple_items` (default off): healing apples are an item ("Apples"). Until it is found the apple slot (hold L, then B)
has no slot in the palette, and the apple count stays at 0 in missions as a fail-safe. Like the rods, it appears
from the next mission after the item arrives.

## Frame rate

`frame_rate` (default `off`, the game's own 30 left alone; the higher modes are experimental): `fps_60`, `fps_120` or `unlimited` let the game draw up to that many frames a second
in gameplay (cutscenes, menus and the world map stay at the game's own 30). An older YAML's `fps_30` means `off`. The game normally slows down when it can't draw its target frame rate; the client keeps it at real-time
speed whatever your PC draws, by choosing how many of the game's 1/60 s steps each drawn frame takes. How many frames
you get depends on your PC and emulator settings (resolution scale and GPU accuracy cost the most).
In the client, the Options tab or `/fps 60`, `/fps 120`, `/fps unlimited`, `/fps off` or `/fps seed` change it for your game;
`/fps` shows it. Remove other 60 FPS cheats for the game: they fight the client.
These settings are for Eden and Ryujinx only. The [PC port](https://github.com/DrPuffball/aoc-pc-port) ignores them and sets its own frame rate in its Graphics menu.

## Rules of the story

Story missions start with your own heroes in their party (`story_party: free`); a hero you don't have yet is never
forced in. With `story_party: borrowed` missions keep their own forced heroes, and any you
don't have are lent to you for that mission only (while the map cursor is on it and during the battle). Nothing closes after Calamity
Strikes: the client switches off the game's rule that locks missions and quests until you have their Champion. Only challenges that restrict the party in the base game (for example "Daruk's Training") need the matching hero.

`mission_order` can shuffle which mission sits in each story slot. `side_missions_per_unlock` makes each
later slot also require completed challenges and quests (slot N needs N x that many).

## Known limitations

- EX Alerts stay playable but never hold checks (except Forgotten Temple): the game gives each one a monster when it
  appears, which the client can't set yet.
- Windows only; the PC port (early test version), Ryujinx (Memory Manager Mode Software) or Eden (CPU accuracy Unsafe or Auto; recommended); both emulators tested in full play.
- Universal Tracker works with this world without your YAML.
