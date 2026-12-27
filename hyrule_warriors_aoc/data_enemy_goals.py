"""Enemies the missions' goals count, generated from the mission scripts by tools/enemy_rando/make_goals.py (do not
edit). KO_GOALS: mission record -> the KOs its script waits for. DEFEAT_ALL_ROWS: record -> unit-table rows of
regular enemies the script wants all defeated (two or more of one type). SAME_TYPE_ROWS: record -> {type: rows} the
same for elites and bosses."""

KO_GOALS: dict[int, int] = {
    108: 130,  # Anti-Lightning Training: II
    111: 180,  # Anti-Flame & Lightning Training
    121: 300,  # Polishing His Technique
    123: 400,  # The Chief-in-Training
    133: 300,  # Daily Drills: Goron
    141: 300,  # Mipha's Training
    142: 150,  # Daruk's Training
    145: 200,  # Impa's Training
    146: 750,  # Zelda's Training: Bows
    151: 50,  # Hestu's Training
    152: 150,  # Great Fairy Training
    155: 230,  # Terrako's Training
    156: 160,  # Ganon's Training
    164: 40,  # Hair-Width Trial: Beginner
    189: 290,  # Goron-Style Barbecue
    190: 80,  # Sidon vs. the Octoroks
    191: 300,  # Lizalfos Infestation
    250: 500,  # Explosive—Handle With Care
}

DEFEAT_ALL_ROWS: dict[int, frozenset[int]] = {
    1: frozenset([6, 7, 24, 59, 99, 100]),  # The Battle of Hyrule Field
    5: frozenset([62, 109, 114]),  # Daruk, the Goron Hero
    8: frozenset([58, 59, 61, 67, 69, 70, 71, 72]),  # Urbosa, the Gerudo Chief
    107: frozenset([14, 15, 16, 17]),  # Anti-Lightning Training: I
    108: frozenset([14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 67, 68, 69, 70, 71, 72, 73]),  # Anti-Lightning Training: II
    111: frozenset([23, 24, 25, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 42, 45, 47, 48, 49, 50, 51, 62, 63, 64, 65, 67, 68, 69, 70, 71, 72, 74, 75, 76, 77, 78, 79, 80, 81, 82, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95]),  # Anti-Flame & Lightning Training
    129: frozenset([18, 19, 20, 21]),  # Prince's Escort
    133: frozenset([8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18]),  # Daily Drills: Goron
    136: frozenset([16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27]),  # Link: One-Handed Weapons
    138: frozenset([4, 5, 6, 8, 9, 16, 17, 18, 19, 22, 23, 24, 25, 26, 27, 28, 29, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69]),  # Link: Spears
    142: frozenset([4, 5, 6, 7, 8, 9]),  # Daruk's Training
    143: frozenset([4, 5, 6, 8, 9, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29]),  # Revali's Training
    145: frozenset([4, 5, 6, 8, 9, 10, 11, 12, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34]),  # Impa's Training
    146: frozenset([4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33]),  # Zelda's Training: Bows
    147: frozenset([4, 5, 6, 8, 9, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27]),  # Sidon's Training
    148: frozenset([5, 6, 8, 9, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27]),  # Yunobo's Training
    149: frozenset([6, 7, 8, 9, 10, 11, 12, 13]),  # Teba's Training
    150: frozenset([4, 5, 6, 7, 8, 9, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44]),  # Riju's Training
    151: frozenset([5, 6, 7, 8, 9, 10, 11, 12, 13, 17, 18, 19, 20, 21, 22, 23, 24, 26, 27, 28, 29, 30]),  # Hestu's Training
    152: frozenset([5, 6, 8, 9]),  # Great Fairy Training
    153: frozenset([5, 6, 8, 9]),  # Master Kohga's Training
    156: frozenset([16, 17, 18, 19, 20, 21]),  # Ganon's Training
    157: frozenset([9, 10, 11, 12, 13, 14, 15]),  # Mastering Magnesis
    158: frozenset([9, 10, 11, 12]),  # Mastering Remote Bombs
    159: frozenset([9, 10, 11, 12]),  # Mastering Cryonis
    163: frozenset([57, 58]),  # Fairy Fountain: Desert Sands
    164: frozenset([4, 5, 6, 9]),  # Hair-Width Trial: Beginner
    165: frozenset([4, 5, 6, 8, 9]),  # Hair-Width Trial: Intermediate
    179: frozenset([7, 8, 12, 13, 16, 19, 21, 22, 23, 27, 28, 30, 32, 35, 37, 39, 41, 42, 43, 44, 48, 49, 52, 53, 56]),  # Fight Lightning with Lightning
    187: frozenset([15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 38, 39, 40, 41, 42, 43]),  # Chief-of-the-Dunes Battle
    189: frozenset([79, 80, 81]),  # Goron-Style Barbecue
    190: frozenset([25, 27, 52, 67, 68, 69]),  # Sidon vs. the Octoroks
    191: frozenset([7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66]),  # Lizalfos Infestation
    303: frozenset([90, 91, 92, 93, 94, 95]),  # EX Searching Hyrule Forest
    352: frozenset([12, 13, 14, 20, 21, 22, 23]),  # EX Battle-Tested Guardian Training
    359: frozenset([37, 38, 39, 40, 47, 49, 54, 55, 56, 59, 60, 61, 65, 66]),  # EX Road to Akkala Citadel
    362: frozenset([56, 57, 58, 59, 71, 72, 73, 75, 76, 78, 79, 80]),  # EX The Knight's Nightmare
    364: frozenset([18, 19, 20, 21, 22, 23, 24, 25]),  # EX Request from the Lab
    367: frozenset([10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38]),  # EX Purah & Robbie's Training
    368: frozenset([11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24]),  # EX Sooga's Training
    372: frozenset([29, 30, 32, 34, 35, 38, 42, 43]),  # EX Sooga's Daily Routine
}

SAME_TYPE_ROWS: dict[int, dict[str, tuple[int, ...]]] = {
    1: {'Moblin': (11, 12, 13)},  # The Battle of Hyrule Field
    3: {'Electric Moblin': (11, 47, 52), 'Electric Wizzrobe': (9, 84), 'Moblin': (51, 56)},  # Mipha, the Zora Princess
    7: {'Rito Captain': (7, 8, 11, 12, 13, 21, 22)},  # Revali, the Rito Warrior
    8: {'Gerudo Captain': (15, 16)},  # Urbosa, the Gerudo Chief
    12: {'Stone Talus': (7, 53)},  # The Road Home, Besieged
    15: {'Yiga Blademaster': (13, 14)},  # Destroy the Yiga Clan!
    16: {'Blue Moblin': (11, 12), 'Electric Moblin': (46, 55)},  # When Courage Fails
    17: {'Guardian': (55, 56)},  # Calamity Strikes
    23: {'DLC unit #308': (13, 87, 88), 'Guardian': (31, 32, 74, 75), 'Silver Moblin': (59, 60)},  # Relentless as a Waterfall
    28: {'Guardian': (30, 31, 87, 88)},  # The Future of Hyrule
    101: {'Fire Wizzrobe': (5, 6)},  # Anti-Flame Training: I
    111: {'Electric Wizzrobe': (83, 84), 'Fire Wizzrobe': (43, 44)},  # Anti-Flame & Lightning Training
    118: {'Ice Moblin': (14, 15, 16), 'Silver Moblin': (17, 18, 19, 21, 22)},  # Heart's Escort
    119: {'Fire Moblin': (15, 16)},  # Wisdom of the Storm
    120: {'Blue-Maned Lynel': (15, 16)},  # Escorting the Injured
    121: {'Igneo Talus': (6, 23)},  # Polishing His Technique
    123: {'Yiga Blademaster': (5, 6)},  # The Chief-in-Training
    124: {'Ice Moblin': (15, 16)},  # Fish Out of Water
    125: {'Electric Moblin': (14, 15, 16)},  # Hero of the Rito
    126: {'Electric Moblin': (17, 18)},  # Leave None Behind
    127: {'Yiga Blademaster': (8, 11)},  # The Royal Escort
    128: {'Blue Moblin': (10, 12)},  # Messenger's Escort
    134: {'Rito Captain': (5, 8)},  # Daily Drills: Rito
    139: {'Moblin': (14, 17)},  # Zelda's Training
    144: {'Gerudo Captain': (4, 5, 6, 14)},  # Urbosa's Training
    152: {'Yiga Blademaster': (4, 7, 10)},  # Great Fairy Training
    155: {'Hylian Captain': (4, 5, 6, 7)},  # Terrako's Training
    156: {'Black Moblin': (4, 6, 7)},  # Ganon's Training
    163: {'Yiga Blademaster': (28, 33, 38, 47, 48)},  # Fairy Fountain: Desert Sands
    174: {'Blue-Maned Lynel': (8, 9)},  # Win Back the Mighty Bananas!
    183: {'Black Moblin': (8, 9, 10)},  # Hunting Partners
    208: {'Fire Wizzrobe': (10, 11)},  # Tough Bulwark of the Gorons
    216: {'Silver Moblin': (9, 10)},  # Gerudo Fury
    218: {'Black Moblin': (10, 13, 16, 19)},  # Defend Hyrule Castle
    219: {'Black Moblin': (11, 15), 'Silver Moblin': (8, 9)},  # Defend the Spring of Courage
    220: {'Blue Moblin': (17, 18)},  # Fairy Fountain: Deep Snows
    221: {'Fire Moblin': (4, 5)},  # Fairy Fountain: Grassy Plains
    222: {'Ice Moblin': (5, 6)},  # Cross the Hebra Mountains
    226: {'DLC unit #308': (16, 17)},  # Guardian Graveyard
    227: {'DLC unit #309': (7, 8)},  # A Royal Investigation
    229: {'Moblin': (6, 9), 'Yiga Blademaster': (27, 73, 74)},  # Fruit for the Princess!
    252: {'Black Moblin': (4, 5, 8), 'Electric Moblin': (6, 7)},  # Like Grains of Sand
    254: {'Yiga Blademaster': (8, 9, 10, 11, 13)},  # In the Clutches of the Yiga!
    256: {'Silver Moblin': (4, 12)},  # Questionable Escort Mission
    301: {'Black Moblin': (15, 35), 'Thunder Wizzrobe': (22, 23, 24)},  # EX Battle of Goponga Village
    302: {'Silver Moblin': (9, 12), 'Yiga Blademaster': (15, 16, 17)},  # EX Battle for Kakariko Village
    303: {'Electric Moblin': (23, 24), 'Silver Moblin': (21, 22, 25, 26, 27), 'Stalmoblin': (11, 12), 'Thunder Wizzrobe': (14, 17)},  # EX Searching Hyrule Forest
    304: {'Black Moblin': (16, 17), 'Guardian': (12, 81, 82), 'Silver Moblin': (13, 14)},  # EX Liberate the Ancient Lab
    305: {'Meteo Wizzrobe': (21, 24)},  # EX The Princess and the King
    306: {'DLC unit #300': (21, 22, 23, 24), 'Fire Moblin': (14, 15), 'Ice Moblin': (19, 20), 'Silver Moblin': (99, 100)},  # EX The Yiga Clan's Retreat
    324: {'Ice Moblin': (12, 13)},  # EX Alert: Akkala Citadel
    326: {'Electric Moblin': (12, 13)},  # EX Alert: Crenel Peak
    329: {'Silver Moblin': (12, 13)},  # EX Alert: Kakariko Village
    350: {'Hylian Captain': (4, 5, 6)},  # EX Link: Flails
    351: {'Moblin': (41, 42)},  # EX Zelda: Master Cycle
    352: {'Silver Moblin': (6, 7, 8, 9)},  # EX Battle-Tested Guardian Training
    353: {'Black Moblin': (8, 9), 'DLC unit #308': (4, 5), 'Fire Guardian': (6, 7), 'Guardian Scout II': (10, 11, 12)},  # EX Ancient Threats
    354: {'Blizzrobe': (13, 14), 'Electric Guardian': (8, 9, 10, 11), 'Guardian': (17, 18)},  # EX Purah & Robbie's Study
    356: {'Black Moblin': (12, 13, 14, 20, 21, 24, 28), 'Silver Moblin': (25, 26, 27, 29)},  # EX Rupee Rescue
    358: {'Silver Moblin': (9, 10)},  # EX Battle Research: Items
    359: {'Fire Moblin': (10, 11, 12), 'Guardian Scout II': (13, 14), 'Ice Wizzrobe': (16, 18), 'Silver Moblin': (19, 20, 21, 22)},  # EX Road to Akkala Citadel
    361: {'DLC unit #309': (5, 6), 'Silver Moblin': (15, 16)},  # EX The Final Battle
    362: {'Guardian': (11, 12, 14, 15, 17), 'Guardian Scout II': (9, 10)},  # EX The Knight's Nightmare
    366: {'Guardian Scout II': (24, 25), 'Silver Moblin': (18, 19, 27, 28)},  # EX Evacuating Hyrule
    367: {'Guardian Scout II': (5, 6, 7, 8)},  # EX Purah & Robbie's Training
    368: {'Yiga Blademaster': (7, 8, 9, 29, 30, 31)},  # EX Sooga's Training
    370: {'Black Moblin': (19, 20), 'Silver Moblin': (11, 12, 13, 14)},  # EX A Moblin Feast
    372: {'Ice Moblin': (21, 22), 'Silver Moblin': (12, 13, 14), 'Thunder Wizzrobe': (16, 17)},  # EX Sooga's Daily Routine
    373: {'DLC unit #309': (7, 8)},  # EX Coliseum: Master
}
