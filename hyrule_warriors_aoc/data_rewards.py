"""
Quest rewards that become Archipelago items (every quest type not covered by the per-hero upgrade families).

Each group is one progressive item; its copies stand for the group's quests in order (item k gives quest k's reward,
each copy worth its share when the seed has fewer copies than quests, like Combo Upgrades). Two kinds:
  store  the reward is a stored byte the game writes at hand-in (tools/quest_survey_20261026.txt). The client forces
         every known byte to what the received items give, current and saved copy, so the vanilla hand-in is undone.
         The quests stay checks.
  quest  the service follows the quest state (shops, stables; the Smithy was confirmed this way). Buying the quest is
         its check; the client keeps a bought quest done (service open) only once its item is in, and closes it again
         (not available) until then, so buying alone never opens the service.
  unlock the quest itself is locked (kept not available) until its item arrives, then opened, so its reward can only be
         earned after the item. These quests stay checks. New seeds use it only where the quest IS the reward: Maz
         Koshia's trials (each opens the next fight) and the locked features.
  research  the quest table row is emptied, and the item gives the materials and outfit once (delivery ledger). The
         Master Chef uses it too: its row's rupees are emptied and the item gives 1000 rupees once.
A quest whose bytes are not known yet (writes None) is left vanilla and not counted; the group's item only covers
the quests before it. Labels: [survey] = seen written by that quest's hand-in; [guess] = inferred (neighbouring bytes
or a counter rising per quest of the type).
"""

from __future__ import annotations

from typing import NamedTuple

# Blocks off the save manager P = [module + 0x2780A48]: field -> distance to its saved copy (read from live memory:
# every survey byte holds the same value at both places).
PROFILE, FLAGS, RESEARCH, WARDROBE = 0x588, 0x5A0, 0x578, 0x570
# WARDROBE: outfits and dye colours ([P+0x570]; its saved copy found at +0xA890 by the dye flags, 2026-11-02)
BLOCK_SAVED_COPY = {PROFILE: 3 * 0xC30, FLAGS: 0x19B0, RESEARCH: 0x790, WARDROBE: 0xA890}

Write = tuple[int, int, int]  # (block, offset, value)


class RewardGroup(NamedTuple):
    item: str
    kind: str  # "store" or "quest"
    quests: tuple[str, ...]
    writes: tuple[tuple[Write, ...] | None, ...] = ()  # per quest (store kind)
    dlc: bool = False  # Expansion Pass quests: only with include_dlc

    @property
    def known(self) -> tuple[str, ...]:
        """Quests the client can enforce, in order (store kind stops at the first unknown one)."""
        if self.kind in ("quest", "unlock", "hearts", "research"):
            return self.quests
        out = []
        for quest, writes in zip(self.quests, self.writes):
            if writes is None:
                break
            out.append(quest)
        return tuple(out)


RECIPE_BASE = 0x2B5  # profile + RECIPE_BASE + recipe number = recipe learned (Hot Meals in a Pot is recipe 14)
RECIPES = {  # Progressive Recipe's quests in vanilla order -> recipe number (quest table +0x38)
    "A Feast of Greens": 7, "A Birthday Treat": 25, "Superb Fish Dish": 48, "Cooking for the Common Cold": 47,
    "Best-Ever Batter": 3, "Who's Shocked by Lightning?": 49, "Stumped by Shrooms": 4, "A Balm for the Soul": 9,
    "Just like Mama Made": 21, "Extreme Survival Cuisine": 50, "Bounty of the Sea": 32, "The Blessing of Deya Lake": 12,
    "Dish for a Diva": 22, "Really New Recipe": 17, "Unexpected Discovery": 46, "Fine Bites from Lurelin Village": 29,
    "Bee Very Careful": 38, "Needs a Splash of...": 13, "A Bird in the Hand": 33, "Extreme Foraging": 41,
    "The Pumpkin Hunt": 8, "Relieving Meat Fatigue": 18, "Mystery Meal for the Merchant": 45,
    "The Legendary Recipe": 34, "Afternoon Tea at Hyrule Castle": 42,
}


# Regional discount counters count every quest of the type handed in (2026-11-02: Rebuilding Akkala Bridge, type
# 18, raised all four type-18 bytes 3 -> 4). Type 19 (Great Bridge Repairs, What Bad Weather?, The Lazy Guards, The
# Marita Exchange) shares 0x5D9/0x5DD, so the Great Bridge Repairs item forcing them to its own count (0 or 1) undid the
# other three quests' discounts (Marita's hand-in vanished the same instant). The client adds the type's quests that
# no active store group holds to whatever a group forces here.
TYPE_19 = ("Great Bridge Repairs", "What Bad Weather?", "The Lazy Guards", "The Marita Exchange")
TYPE_18 = ("Lighting the Way", "Floria Bridge Protection", "Rebuilding Akkala Bridge", "Goods on the Move in Hyrule!")
# Counters the game keeps per quest type, shared by quests of different reward groups (hand-ins 2026-11-02:
# Shiny New Tools raised the forging-discount counter Quarry Recruiting uses, Tales of the Molten Forge the fusion one
# Off to the Hot Springs uses, The Legendary Blacksmith the weapon-cap one A Monumental Undertaking uses). The client
# sets each to the number of its quests rewarded: by a received item, or (no item holds it) handed in.
SHARED_COUNTERS: dict[tuple[int, int], tuple[str, ...]] = {
    **{(FLAGS, offset): TYPE_19 for offset in (0x5D9, 0x5DD)},
    **{(FLAGS, offset): TYPE_18 for offset in (0x5DA, 0x5DB, 0x5DC, 0x5DE)},
    (FLAGS, 0x5E0): ("Quarry Recruiting", "Shiny New Tools"),
    (FLAGS, 0x63E): ("Off to the Hot Springs", "Tales of the Molten Forge"),
    (FLAGS, 0x63F): ("A Monumental Undertaking", "The Legendary Blacksmith"),
}


def _counter(offset: int, n: int) -> tuple[tuple[Write, ...], ...]:
    """A profile byte that counts the type's quests handed in (first value [survey], later ones [guess])."""
    return tuple(((PROFILE, offset, i + 1),) for i in range(n))


# Never force 0x651, 0x65B, 0x65C: they looked like rewards but 0x65B and 0x65C are set by unrelated hand-ins too, so they're
# one-shot "tutorial seen" flags. 0x70E/0x713 (also from The Master Chef's hand-in) were fought by the game all through a
# 30-hour run, and one crash came in a mission right after the client wrote 0x70E (probe findings, 2026-11-07): left alone too.
# one-shot "tutorial seen" flags. Forcing 0x65B back to 0 replayed "Contributions to Hyrule" after every A press (live, 2026-11-04).
# Order = item ids (append only).
REWARD_GROUPS: list[RewardGroup] = [
    RewardGroup("Inner Power", "store", ("Inner Power",), (((PROFILE, 0xC78, 1),),)),  # [guess] batch 1
    RewardGroup("Inner Knowing", "store", ("Inner Knowing",), (((PROFILE, 0xC79, 1),),)),  # [survey]
    RewardGroup("Inner Protection", "store", ("Inner Protection",), (((PROFILE, 0xC7A, 1),),)),  # [guess] batch 1
    RewardGroup("Progressive Hot Springs", "store",
                ("Roast and Relaxation", "Chilly Path to a Hot Bath", "A Light in the Dark"), _counter(0x79E, 3)),
    RewardGroup("Progressive Tailored Clothes", "store",
                ("The Finest Tailor in the Land", "Time for an Upgrade", "Blessing of the Great Fairies"),
                _counter(0x79F, 3)),
    RewardGroup("Progressive Tactics Research", "store",
                ("A Read on the Enemy", "Eager Learners in Hateno Village", "Hyrule Institute of Tactics Research"),
                _counter(0x7A0, 3)),
    RewardGroup("Progressive Remote Bombs Upgrade", "store",
                ("Explosive Endeavors", "Strange and Unusual Monsters"), _counter(0x7A1, 2)),
    # Types 12-14 were bought together (batch 1): +0x7A2..+0x7A4 all went to 1 [guess which is which, by type order].
    RewardGroup("Progressive Magnesis Upgrade", "store", ("Shocking Fear", "Zappy 'n' Bouncy"), _counter(0x7A2, 2)),
    RewardGroup("Progressive Stasis Upgrade", "store", ("A Stasis on Research", "There Must Be Rice"),
                _counter(0x7A3, 2)),
    RewardGroup("Progressive Cryonis Upgrade", "store", ("Keep a Cool Head", "Personal Distractions"),
                _counter(0x7A4, 2)),
    RewardGroup("Progressive Rod Mastery", "store", ("It Takes Two", "The Research of Rods"), _counter(0x7A5, 2)),
    RewardGroup("Weapon Appraisal", "store", ("An Eye for Weapons",), (((PROFILE, 0x870, 1),),)),  # [survey]
    RewardGroup("Korok Hiding Place", "store", ("A Most Peculiar Korok",), (((PROFILE, 0xC7C, 1),),)),  # [survey]
    RewardGroup("Progressive Treasure Detector", "store", ("The Treasure Detector", "Upgrading the Detector"),
                (((PROFILE, 0xC7D, 1),), ((PROFILE, 0xC7E, 1),))),  # [survey], [guess] batch 1
    RewardGroup("Progressive Trade Routes", "store",
                ("Great Bridge Repairs",), (((FLAGS, 0x5D9, 1), (FLAGS, 0x5DD, 1)),)),
    RewardGroup("Progressive Forging Discount", "store", ("Quarry Recruiting",), (((FLAGS, 0x5E0, 1),),)),
    RewardGroup("Progressive Blacksmith Vigor", "store", ("Off to the Hot Springs",), (((FLAGS, 0x63E, 1),),)),
    RewardGroup("Progressive Max Weapon Level", "store", ("A Monumental Undertaking",),
                (((FLAGS, 0x63F, 1),),)),
    RewardGroup("Progressive Seal Removal", "store", ("Caring for the Statues", "Secret of the Rito Artisans"),
                (((FLAGS, 0x1A04, 1),), ((FLAGS, 0x1A05, 1),))),
    RewardGroup("Progressive Rust Removal", "store",
                ("From Rusty to Trusty", "Better Rust-Busting"), (((FLAGS, 0x1A06, 1),), ((FLAGS, 0x641, 1),))),
    RewardGroup("Progressive Combat Training", "store",
                ("Tactics for Small Foes",), (((FLAGS, 0x642, 1),),)),
    RewardGroup("Progressive Sheikah Sensor Research", "store",
                ("Feed the Research",), (((RESEARCH, 0x780, 1), (RESEARCH, 0x781, 1), (RESEARCH, 0x783, 1)),)),
    # Type 16 services (shops; Relief for Soldier Stress improves the soldiers' meditation). The Smithy (Brawny
    # Blacksmiths) and the Military Training Camp (Entrance Test) are open from the start instead.
    RewardGroup("Progressive Shop Unlock", "quest",
                ("Brilliance for the Boutique", "Gotta Have a Sign", "Shop-Quick Store", "Pumpkin Burglars",
                 "Wanted: Shop Assistant", "An End to Fighting", "Dyeing to Make Contact", "Relief for Soldier Stress")),
    # Type 17 stables ("he reopened his stable"); following the quest state like the shops is a [guess].
    RewardGroup("Progressive Stable Unlock", "quest",
                ("Wedding Worry", "On the Hook", "Swanked-Up Stable", "Help Them on Their Way", "Curry Connoisseur",
                 "Anything but Bugs", "Hoping for Heat Relief")),
    # "unlock" groups: the reward's address is unknown, so the quest itself is the lock. The client keeps it hidden
    # until its item (share) arrives, then opens it; completing it gives the game's own reward and sends its check.
    # 0.9.77: direct rewards (were "unlock" groups). Discounts: the type's counters (SHARED_COUNTERS; confirmed with
    # Rebuilding Akkala Bridge and The Marita Exchange).
    RewardGroup("Progressive Regional Discount", "store",
                ("Lighting the Way", "What Bad Weather?", "Floria Bridge Protection", "The Marita Exchange",
                 "Rebuilding Akkala Bridge", "Goods on the Move in Hyrule!", "The Lazy Guards"),
                tuple(tuple((FLAGS, o, 1) for o in ((0x5D9, 0x5DD) if q in TYPE_19 else (0x5DA, 0x5DB, 0x5DC, 0x5DE)))
                      for q in ("Lighting the Way", "What Bad Weather?", "Floria Bridge Protection",
                                "The Marita Exchange", "Rebuilding Akkala Bridge", "Goods on the Move in Hyrule!",
                                "The Lazy Guards"))),
    # Smithy upgrades [hand-ins 2026-11-02]: forging discount, rust removal, fusion success, max weapon level 30.
    RewardGroup("Progressive Blacksmith Upgrade", "store",
                ("Shiny New Tools", "Road to Rust Research", "Tales of the Molten Forge", "The Legendary Blacksmith"),
                (((FLAGS, 0x5E0, 1),), ((FLAGS, 0x641, 1),), ((FLAGS, 0x63E, 1),),
                 ((FLAGS, 0x63F, 1),))),
    # Sheikah Sensor (0.9.73: store). Needed: Researchers! turns it on (profile 0xC7B [read: its hand-in]); the type-30
    # quests set three research levels to the values in their quest-table row (+0x34..+0x36; Feed the Research 1/1/1
    # matches its hand-in) [read from the quest table]. Until 0.9.73 the client undid Sweeten the Research's levels
    # (Feed the Research's store forced them back to 1: seen 2026-11-02).
    RewardGroup("Progressive Sheikah Sensor", "store",
                ("Needed: Researchers!", "Sweeten the Research", "Fuel Up with Plants"),
                (((PROFILE, 0xC7B, 1),),
                 ((RESEARCH, 0x780, 3), (RESEARCH, 0x781, 3), (RESEARCH, 0x783, 2)),
                 ((RESEARCH, 0x780, 4), (RESEARCH, 0x781, 4), (RESEARCH, 0x783, 2)))),
    # Lessons [hand-ins 2026-11-02]: a counter each (Training Camp 0x642: 1, 2; cooking 0x643: 1, 2, 3); The Master
    # Chef sets its own flags.
    RewardGroup("Progressive Training Camp Lesson", "store", ("Facing Powerful Enemies", "The Instructor's Problem"),
                (((FLAGS, 0x642, 1),), ((FLAGS, 0x642, 2),))),
    RewardGroup("Progressive Cooking Lesson", "store",
                ("Snowbound Cook", "Master Monster Roasts", "Expert Cooking Lesson", "The Master Chef"),
                (((FLAGS, 0x643, 1),), ((FLAGS, 0x643, 2),), ((FLAGS, 0x643, 3), (PROFILE, 0x2D8, 1)),
                 ())),  # The Master Chef: its reward is 1000 rupees (type 42 = banana trade, row +0x0C), no stored byte.
    # Type 34 recipes (0.9.73: store). Each quest's row (+0x38) names its recipe; the recipe is known when
    # profile + RECIPE_BASE + that number is 1 [read from the quest table; matches all 19 recipes seen handed in].
    RewardGroup("Progressive Recipe", "store", tuple(RECIPES),
                tuple(((PROFILE, RECIPE_BASE + n, 1),) for n in RECIPES.values())),
    RewardGroup("Progressive Maz Koshia Trial", "unlock",
                ("Offering Help on the Road", "The Trial of Monsters", "The Trial of Stones", "The Trial of the Mighty Foe")),
    RewardGroup("Progressive Research Quest", "unlock",
                ("A Rumor about Skull Lake", "Cold Desert Nights", "Search Party for Parts", "Gathering the Facts",
                 "The Eye That Sees Far", "Let's Dance", "A Secret in Song", "Right under Our Noses",
                 "No Extreme Too Extreme", "Searching Eventide Island", "Fang for Your Buck",
                 "Visiting a Special Shop", "Research of a Lifetime", "A Painter's Inspiration")),
    # Type 43: profile 0x871 + the beast number in the quest row (+0x3B: 1..4). Surveying the Volcano's hand-in set
    # 0x873 0 -> 1 (2026-11-02, confirmed); the other three [read: row + matching saved values].
    RewardGroup("Progressive Divine Beast Upgrade", "store",
                ("Regulating the Reservoir", "Surveying the Volcano", "Revitalize Those in the Skies",
                 "Patrolling the Desert"), tuple(((PROFILE, 0x871 + n, 1),) for n in range(1, 5))),
    # Dyes [hand-ins 2026-11-02]: 2, 3 and 5 colour flags in a row in the wardrobe block; apple capacity one flag.
    RewardGroup("Progressive Dye Colors", "store",
                ("A Sparkling Solution", "Custom-Made Color", "A Color Seen in a Dream"),
                (tuple((WARDROBE, o, 1) for o in range(0x2D6E, 0x2D70)),
                 tuple((WARDROBE, o, 1) for o in range(0x2D70, 0x2D73)),
                 tuple((WARDROBE, o, 1) for o in range(0x2D73, 0x2D78)))),
    RewardGroup("Apple Capacity Up", "store", ("The Korok Ballet",), (((PROFILE, 0xC0B, 1),),)),
    RewardGroup("Progressive Region Hope", "unlock",
                ("The Hope of Central Hyrule", "The Hope of Hebra", "The Hope of Akkala", "The Hope of Eldin",
                 "The Hope of Lanayru", "The Hope of Necluda", "The Hope of Faron", "The Hope of Gerudo")),
    # Type 46: +1 bonus heart for every hero per quest (the per-hero hearts array the client already forces).
    RewardGroup("Progressive Heart for All", "hearts",
                ("Painter's Pilgrimage", "Peace Offering for Hyrule", "The Lonely Goddess")),
    RewardGroup("Progressive EX Reward Quest", "unlock",
                ("EX A Royal Gift for Mipha", "EX A Royal Gift for Sidon", "EX A Royal Gift for Daruk",
                 "EX A Royal Gift for Yunobo", "EX A Royal Gift for Revali", "EX A Royal Gift for Teba",
                 "EX A Royal Gift for Urbosa", "EX A Royal Gift for Riju", "EX The Text of Tomorrow",
                 "EX Hasty Recovery", "EX Spear Master", "EX A Giant Leap", "EX Awkward Allies",
                 "EX Analysis and Countermeasures", "EX Keeping a Promise", "EX Survive the Training",
                 "EX The Art of Flight", "EX Law of the Gerudo", "EX Hard Defenses", "EX Unstoppable Sidon",
                 "EX Goron-Sized Appetites", "EX Aim True at the Calamity", "EX Sand-Seal Bonding",
                 "EX Korok Curiosity", "EX The Dazzling Crown", "EX Trial of Kema Kosassa", "EX Violent Obsessions",
                 "EX Master Kohga's Lightning Training", "EX Relic Lessons"), dlc=True),
]
# Item names say what the reward does, with the quest(s) behind it in brackets [effects read from Zelda Dungeon / Zelda
# Wiki quest pages]. The old names (seeds generated before 0.9.52, older YAMLs) are accepted through canonical().
ITEM_RENAMES = {
    "Inner Power": "Weak-Point Gauge Depletion Up (Inner Power)",
    "Inner Knowing": "Special Gauge Recovery Up (Inner Knowing)",
    "Inner Protection": "Stagger Resistance Up (Inner Protection)",
    "Progressive Hot Springs":
        "Progressive Heart Recovery Up (Roast and Relaxation, Chilly Path to a Hot Bath, A Light in the Dark)",
    "Progressive Tailored Clothes": "Progressive Damage Taken Down (The Finest Tailor in the Land, Time for an Upgrade, "
                                    "Blessing of the Great Fairies)",
    "Progressive Tactics Research": "Progressive Enemy XP Up (A Read on the Enemy, Eager Learners in Hateno Village, "
                                    "Hyrule Institute of Tactics Research)",
    "Progressive Remote Bombs Upgrade":
        "Progressive Remote Bombs Cooldown Down (Explosive Endeavors, Strange and Unusual Monsters)",
    "Progressive Magnesis Upgrade": "Progressive Magnesis Cooldown Down (Shocking Fear, Zappy 'n' Bouncy)",
    "Progressive Stasis Upgrade": "Progressive Stasis Cooldown Down (A Stasis on Research, There Must Be Rice)",
    "Progressive Cryonis Upgrade": "Progressive Cryonis Cooldown Down (Keep a Cool Head, Personal Distractions)",
    "Progressive Rod Mastery": "Progressive Rod Uses Up (It Takes Two, The Research of Rods)",
    "Weapon Appraisal": "Better Weapon Drops (An Eye for Weapons)",
    "Korok Hiding Place": "Korok Battle Info (A Most Peculiar Korok)",
    "Progressive Treasure Detector": "Progressive Treasure Detector (The Treasure Detector, Upgrading the Detector)",
    "Progressive Trade Routes": "West Hyrule Shop Discount (Great Bridge Repairs)",
    "Progressive Forging Discount": "Blacksmith Guild Discount (Quarry Recruiting)",
    "Progressive Blacksmith Vigor": "Better Fusion Success (Off to the Hot Springs)",
    "Progressive Max Weapon Level": "Max Weapon Level 25 (A Monumental Undertaking)",
    "Progressive Seal Removal": "Progressive Seal Removal (Caring for the Statues, Secret of the Rito Artisans)",
    "Progressive Rust Removal": "Progressive Rust Removal (From Rusty to Trusty, Better Rust-Busting)",
    "Progressive Combat Training": "Training Camp Discount (Tactics for Small Foes)",
    "Progressive Sheikah Sensor Research": "Sheikah Sensor Capacity Up (Feed the Research)",
    "Apple Capacity Up": "Apple Capacity Up (The Korok Ballet)",
    "Progressive Heart for All":
        "Progressive Heart for All (Painter's Pilgrimage, Peace Offering for Hyrule, The Lonely Goddess)",
}
REWARD_GROUPS = [g._replace(item=ITEM_RENAMES.get(g.item, g.item)) for g in REWARD_GROUPS]
REWARD_BY_ITEM = {g.item: g for g in REWARD_GROUPS}
HEART_FOR_ALL = ITEM_RENAMES["Progressive Heart for All"]


def canonical(name: str) -> str:
    """Current item name for an old one (rooms generated before the rename send the old names)."""
    return ITEM_RENAMES.get(name, name)


# Items outside quest_reward_items that drive quests the same way (locked_features, weapon_fusion, seal_slot_upgrades).
_SHOPS = REWARD_BY_ITEM["Progressive Shop Unlock"]
_SEALS = REWARD_BY_ITEM[ITEM_RENAMES["Progressive Seal Removal"]]
FEATURE_GROUPS = {
    "Feature: Cooking": RewardGroup("Feature: Cooking", "unlock", ("Hot Meals in a Pot",)),  # learn to cook
    "Feature: Shops": RewardGroup("Feature: Shops", "quest", _SHOPS.quests),  # every shop at once
    "Feature: Terrako Guardian": RewardGroup("Feature: Terrako Guardian", "unlock", ("Terrako's Return",)),
    "Weapon Fusion": RewardGroup("Weapon Fusion", "quest", ("Brawny Blacksmiths",)),  # the Smithy (fusion)
    # The game has no seal-slot upgrade; seal removal (two quests) is the real one.
    "Progressive Seal Slot": RewardGroup("Progressive Seal Slot", "store", _SEALS.quests, _SEALS.writes),
}
# Locked feature -> challenges kept closed on the map until its item arrives.
FEATURE_CHALLENGES = {"Fairy Fountains": ("Fairy Fountain: Grassy Plains", "Fairy Fountain: Deep Snows",
                                          "Fairy Fountain: Desert Sands", "Fairy Fountain: Battlefield")}
# 0.9.78: individual rewards are their own items (user rule, 2026-11-02: rewards with the exact same effect - a counter
# like lessons or capacity - stay progressive; anything individual is its own unique item). Maz Koshia's trials stay
# progressive: each opens the next fight (user's choice). New seeds replace each
# group below by one item per quest (named "<effect> (<quest>)"); seeds generated before keep the progressive item.
# Order = item ids (append only): items.py registers INDIVIDUAL_GROUPS in this order.
_DIVINE_BEASTS = {"Regulating the Reservoir": "Vah Ruta", "Surveying the Volcano": "Vah Rudania",
                  "Revitalize Those in the Skies": "Vah Medoh", "Patrolling the Desert": "Vah Naboris"}
_SMITHY = {"Shiny New Tools": "Forging Discount", "Road to Rust Research": "Rust Removal Up",
           "Tales of the Molten Forge": "Better Fusion Success", "The Legendary Blacksmith": "Max Weapon Level 30"}
_SPLIT_NAMES = {
    "Progressive Recipe": lambda q: f"Recipe ({q})",
    "Progressive Regional Discount": lambda q: f"Regional Discount ({q})",
    "Progressive Blacksmith Upgrade": lambda q: f"{_SMITHY[q]} ({q})",
    "Progressive Research Quest": lambda q: f"Research Reward ({q})",
    "Progressive Dye Colors": lambda q: f"Dye Colors ({q})",
    "Progressive Divine Beast Upgrade": lambda q: f"Divine Beast {_DIVINE_BEASTS[q]} Upgrade ({q})",
    "Progressive Shop Unlock": lambda q: f"Shop ({q})",
    "Progressive Stable Unlock": lambda q: f"Stable ({q})",
    "Progressive EX Reward Quest": lambda q: f"EX Reward ({q[3:]})",
}
COOKING_LESSONS = "Progressive Cooking Lessons (Snowbound Cook, Master Monster Roasts, Expert Cooking Lesson)"
INDIVIDUAL_GROUPS: list[RewardGroup] = []
SPLIT_INTO: dict[str, list[str]] = {}
for _old, _name in _SPLIT_NAMES.items():
    _g = REWARD_BY_ITEM[_old]
    _quests = _g.known if _g.kind == "store" else _g.quests
    SPLIT_INTO[_old] = []
    for _i, _q in enumerate(_quests):
        _new = RewardGroup(_name(_q), _g.kind, (_q,), (_g.writes[_i],) if _g.kind == "store" else (), _g.dlc)
        INDIVIDUAL_GROUPS.append(_new)
        SPLIT_INTO[_old].append(_new.item)
# Cooking: the three lessons raise one counter (stay progressive); The Master Chef is its own reward.
# 0.9.87: The Master Chef's reward is 1000 rupees (type 42, row +0x0C u32; a repeatable banana trade). Like research,
# its row is emptied (the trade pays 0) and the item gives the rupees once (delivery ledger). Before 0.9.87 the item
# had no known reward and was never in the pool.
MASTER_CHEF_ITEM, MASTER_CHEF_QUEST, MASTER_CHEF_RUPEES = "Master Chef (The Master Chef)", "The Master Chef", 1000
_cook = REWARD_BY_ITEM["Progressive Cooking Lesson"]
INDIVIDUAL_GROUPS.append(RewardGroup(COOKING_LESSONS, "store", _cook.quests[:3], _cook.writes[:3]))
INDIVIDUAL_GROUPS.append(RewardGroup(MASTER_CHEF_ITEM, "research", (MASTER_CHEF_QUEST,)))
SPLIT_INTO["Progressive Cooking Lesson"] = [COOKING_LESSONS, MASTER_CHEF_ITEM]
INDIVIDUAL_BY_ITEM = {g.item: g for g in INDIVIDUAL_GROUPS}
# 0.9.81: the last "item only opens the quest" rewards become direct (new seeds; older seeds keep the items above, which
# still open their quests). The quest stays a check; its table row is emptied so buying it gives nothing, and the item
# gives the reward.
#   Expansion Pass abilities: a flag per quest, profile +0x185 + id - 463 (ids 463-465), + id - 461 (466+) [hand-ins; seen as
#   [P+0x578]+0x2725.., the same place: [0x578] + 0x25A0 = [0x588], live 2026-11-04].
#   Research: material (row +0x3A = index + 1; 3 of it [the hand-ins gave 2-3]) and maybe an outfit (row +0x3D).
#   Royal gifts: the champion weapon in the row (+0x1C) is the existing "Weapon: <name>" item.
EX_ABILITY_QUESTS = {
    "EX The Text of Tomorrow": 463, "EX Hasty Recovery": 464, "EX Spear Master": 465, "EX A Giant Leap": 466,
    "EX Awkward Allies": 467, "EX Analysis and Countermeasures": 468, "EX Keeping a Promise": 469,
    "EX Survive the Training": 470, "EX The Art of Flight": 471, "EX Law of the Gerudo": 472, "EX Hard Defenses": 473,
    "EX Unstoppable Sidon": 474, "EX Goron-Sized Appetites": 475, "EX Aim True at the Calamity": 476,
    "EX Sand-Seal Bonding": 477, "EX Korok Curiosity": 478, "EX The Dazzling Crown": 479,
    "EX Master Kohga's Lightning Training": 480, "EX Trial of Kema Kosassa": 481, "EX Relic Lessons": 482,
    "EX Violent Obsessions": 483,
}
def ability_hero(quest: str) -> str | None:
    """Whose ability an EX ability quest teaches: its flag number is the combo category (the quest texts name the same hero;
    category 6, "EX Awkward Allies", has none known)."""
    from .data_save import UPGRADE_CATEGORY_HERO  # (data_save imports this module)
    number = EX_ABILITY_QUESTS[quest]
    return UPGRADE_CATEGORY_HERO.get(number - (463 if number < 466 else 461))


RESEARCH_REWARDS: dict[str, tuple[int, int | None]] = {  # quest -> (material index, outfit id)
    "A Rumor about Skull Lake": (50, 19), "Cold Desert Nights": (50, 20), "Search Party for Parts": (149, None),
    "Gathering the Facts": (149, None), "The Eye That Sees Far": (149, None), "Let's Dance": (149, None),
    "A Secret in Song": (149, None), "Right under Our Noses": (149, None), "No Extreme Too Extreme": (149, None),
    "Searching Eventide Island": (149, None), "Fang for Your Buck": (50, None), "Visiting a Special Shop": (50, 21),
    "Research of a Lifetime": (145, None), "A Painter's Inspiration": (103, None),
}
RESEARCH_AMOUNT = 3
ROYAL_GIFTS = {
    "EX A Royal Gift for Mipha": "Serene Champion's Spear", "EX A Royal Gift for Sidon": "Gallant Hero's Spear",
    "EX A Royal Gift for Daruk": "Steadfast Champion's Greatsword", "EX A Royal Gift for Yunobo": "Stalwart Hero's Feast",
    "EX A Royal Gift for Revali": "Soaring Champion's Bow", "EX A Royal Gift for Teba": "Swift Hero's Bow",
    "EX A Royal Gift for Urbosa": "Nimble Champion's Sword", "EX A Royal Gift for Riju": "Thunderous Hero's Bridle",
}
RESEARCH_ITEM = "Research Rewards ({})"
DIRECT_GROUPS: list[RewardGroup] = [
    RewardGroup(f"EX Ability ({q[3:]})", "store", (q,),
                (((PROFILE, 0x185 + i - (463 if i < 466 else 461), 1),),), dlc=True)
    for q, i in EX_ABILITY_QUESTS.items()
] + [RewardGroup(RESEARCH_ITEM.format(q), "research", (q,)) for q in RESEARCH_REWARDS]
DIRECT_BY_ITEM = {g.item: g for g in DIRECT_GROUPS}
RESEARCH_BY_ITEM = {RESEARCH_ITEM.format(q): q for q in RESEARCH_REWARDS}
SPLIT_INTO["Progressive Research Quest"] = [RESEARCH_ITEM.format(q) for q in REWARD_BY_ITEM["Progressive Research Quest"].quests]
SPLIT_INTO["Progressive EX Reward Quest"] = [f"EX Ability ({q[3:]})" for q in EX_ABILITY_QUESTS]
ALL_GROUPS = {**REWARD_BY_ITEM, **FEATURE_GROUPS, **INDIVIDUAL_BY_ITEM, **DIRECT_BY_ITEM}
# Open from the start (quest kept done, no check): Smithy, Training Camp, and cooking (user, 2026-11-02: cooking and the
# pre-mission meal menu open by default; Feature: Cooking in locked_features still holds it back). [cooking: guess that
# the quest-done state alone opens it, like the Smithy (confirmed for the Smithy)]
OPEN_SERVICE_QUESTS = ("Brawny Blacksmiths", "Entrance Test", "Hot Meals in a Pot")
DYE_SHOP_QUEST = "Dyeing to Make Contact"
# Quests that unlock a hero who is a Character item; the client keeps the hero locked until the item arrives.
HERO_QUESTS = {"Terrako's Return": "Terrako"}


def reward_quest_count(group: RewardGroup) -> int:
    return len(group.known)


def given_quests(group: RewardGroup, received: int, copies: int) -> int:
    """How many of the group's quests the received copies stand for (each copy worth its share)."""
    if copies <= 0:
        return 0
    return -(-min(received, copies) * reward_quest_count(group) // copies)


def reward_writes(group: RewardGroup, given: int) -> dict[tuple[int, int], int]:
    """(block, offset) -> value the game should hold when the first `given` known quests are rewarded."""
    values: dict[tuple[int, int], int] = {}
    for i, quest in enumerate(group.known):
        for block, offset, value in group.writes[i]:
            key = (block, offset)
            values[key] = max(values.get(key, 0), value if i < given else 0)
    return values
