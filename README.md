# Hyrule Warriors: Age of Calamity for Archipelago

An [Archipelago](https://archipelago.gg) multiworld randomizer for Hyrule Warriors: Age of Calamity (v1.4.1), for Windows. A live
client runs beside the game and does everything by itself: it sends your checks, gives you the items your friends find, and
opens heroes, missions, challenges and quests as your seed says.

**This is a testing release.** Please [report anything odd](https://github.com/DrPuffball/aoc-archipelago/issues).

## Downloads

- **[Newest apworld](https://github.com/DrPuffball/aoc-archipelago/releases/latest/download/hyrule_warriors_aoc.apworld)**:
  double-click it to install it into Archipelago 0.6.7 or newer
- [All versions and release notes](https://github.com/DrPuffball/aoc-archipelago/releases)

## Ways to play

| | State |
|---|---|
| **Eden** emulator (0.2.1) | Recommended; new features are tested here first |
| **Ryujinx** emulator (1.3.3) | Works |
| **[Age of Calamity PC Port](https://github.com/DrPuffball/aoc-pc-port)** | No emulator needed; updates itself and this world. A separate project and an early test version |

You need your own legally dumped copy of the game. No game files, keys, firmware or emulators are provided or linked here.

## Documents

- [SETUP_GUIDE.md](SETUP_GUIDE.md): from nothing to playing, on an emulator or the PC port
- [Emulator settings](SETUP_GUIDE.md#emulator-settings): what to set in Eden and Ryujinx
- [README.txt](README.txt): the full manual: options, playing, how the randomizer works, known limits
- [TROUBLESHOOTING.md](TROUBLESHOOTING.md): common problems and how to report one
- [All options and rules in detail](hyrule_warriors_aoc/docs/en_Hyrule%20Warriors%20Age%20of%20Calamity.md)
- [REVERSE_ENGINEERING.md](REVERSE_ENGINEERING.md): how the game keeps its state and how the client uses it

## Source

`hyrule_warriors_aoc/` holds the world (logic, items, options), its client (`client/`) and tests (`test/`).
Licence: [LICENSE](LICENSE).
