# Angband: First Person — Automated Playtest & Graphics Anomaly Report

- **Generated (UTC):** `2026-12-02T23:56:36.859410+00:00`
- **Hero:** `TestBot` (Dwarf Warrior), Final Level `15`, HP `209/209`, Gold `2595`
- **Depths Reached:** `DL 0` -> **`DL 20`** (Target: `DL 20`, Explored Target Depth: `True`)
- **Run Stats:** `7375` commands in `32.8s` | `647` monsters slain | `10` deaths | `7` town shops visited | `66` saves verified
- **Host Latency:** avg `2.9 ms`, p95 `3.44 ms`, max `50.97 ms`
- **Visual Coverage:** `111` unique creatures (`0` default-graphics fallbacks), `162` unique item kinds/stacks (`0` default-graphics fallbacks)
- **Total Unique Findings:** **0** (None)

## 1. Level-by-Level Playthrough Summary

| Depth | Turns | Tiles Visited | Known Tiles | Down Stairs | Monsters Seen | Items Seen | Hero Lv | End HP | Gold |
|------:|------:|--------------:|------------:|------------:|--------------:|-----------:|--------:|-------:|-----:|
| DL 0 (Town) | 127 | 114 | 1939 | 1 | 2 | 0 | 1 | 21/21 | 140 |
| DL 1 (50ft) | 184 | 129 | 2289 | 1 | 4 | 2 | 2 | 30/30 | 140 |
| DL 2 (100ft) | 390 | 269 | 4794 | 1 | 18 | 10 | 5 | 76/76 | 210 |
| DL 3 (150ft) | 71 | 40 | 1103 | 2 | 2 | 0 | 6 | 94/94 | 355 |
| DL 4 (200ft) | 218 | 139 | 2811 | 1 | 0 | 3 | 6 | 94/94 | 355 |
| DL 5 (250ft) | 78 | 66 | 1426 | 1 | 0 | 0 | 6 | 94/94 | 355 |
| DL 6 (300ft) | 204 | 181 | 3676 | 1 | 4 | 2 | 7 | 113/113 | 510 |
| DL 7 (350ft) | 13 | 6 | 620 | 1 | 0 | 1 | 10 | 164/164 | 1035 |
| DL 8 (400ft) | 172 | 97 | 2396 | 1 | 5 | 3 | 10 | 164/164 | 1035 |
| DL 9 (450ft) | 302 | 231 | 3167 | 1 | 3 | 7 | 11 | 176/176 | 1215 |
| DL 10 (500ft) | 83 | 76 | 1747 | 1 | 3 | 3 | 11 | 176/176 | 1215 |
| DL 11 (550ft) | 41 | 21 | 1309 | 2 | 2 | 1 | 12 | 182/182 | 1215 |
| DL 12 (600ft) | 311 | 235 | 5632 | 1 | 7 | 0 | 12 | 182/182 | 1215 |
| DL 13 (650ft) | 187 | 128 | 1891 | 1 | 6 | 5 | 12 | 182/182 | 1505 |
| DL 14 (700ft) | 13 | 6 | 566 | 1 | 0 | 0 | 12 | 182/182 | 1505 |
| DL 15 (750ft) | 267 | 209 | 3938 | 4 | 7 | 10 | 13 | 195/195 | 1930 |
| DL 16 (800ft) | 612 | 436 | 8094 | 2 | 25 | 25 | 15 | 195/195 | 1930 |
| DL 17 (850ft) | 263 | 171 | 5975 | 5 | 16 | 18 | 15 | 191/195 | 2115 |
| DL 18 (900ft) | 297 | 196 | 6481 | 2 | 23 | 18 | 15 | 195/195 | 2115 |
| DL 19 (950ft) | 409 | 184 | 4884 | 2 | 9 | 16 | 17 | 204/204 | 4115 |
| DL 20 (1000ft) | 147 | 76 | 2185 | 0 | 6 | 7 | 15 | 209/209 | 2595 |

## 2. Graphics Anomalies & Default-Graphics Findings (0)

No graphics anomalies or default-graphics fallbacks detected.

## 3. Gameplay, Protocol & Stability Issues (0)

No gameplay, protocol, or state-invariant issues detected across the run.

## 4. Encountered Creatures Visual Resolution (111)

| Monster | Kind ID | Depths | Resolved Mesh | Matched Keyword | Status |
|---------|--------:|--------|---------------|-----------------|--------|
| acolyte | 38 | DL8 | `abfp_apprentice` | `acolyte` | OK |
| air hound | 242 | DL18 | `cc0_wolf` | `hound` | OK |
| apprentice | 39 | DL8,DL17 | `abfp_apprentice` | `apprentice` | OK |
| baby black dragon | 134 | DL9 | `cc0_baby_dragon` | `baby` | OK |
| baby blue dragon | 131 | DL13 | `cc0_baby_dragon` | `baby` | OK |
| baby white dragon | 132 | DL15 | `cc0_baby_dragon` | `baby` | OK |
| black mamba | 162 | DL16 | `abfp_cobra` | `mamba` | OK |
| black ogre | 193 | DL19 | `quaternius_blue_demon` | `ogre` | OK |
| blacklock mage | 142 | DL15 | `kaykit_mage` | `mage` | OK |
| blubbering icky thing | 34 | DL2,DL15 | `abfp_slime_jelly` | `icky` | OK |
| blue jelly | 74 | DL2,DL6 | `abfp_slime_jelly` | `jelly` | OK |
| blue yeek | 46 | DL18 | `abfp_yeek` | `yeek` | OK |
| boil-covered wretch | 6 | DL0 | `abfp_townsfolk` | `wretch` | OK |
| brown mold | 96 | DL8 | `abfp_mold` | `mold` | OK |
| Bullroarer the Hobbit | 81 | DL8 | `abfp_townsfolk` | `hobbit` | OK |
| cave orc | 104 | DL8,DL16 | `quaternius_orc` | `orc` | OK |
| cave spider | 50 | DL2,DL6 | `cc0_spider` | `spider` | OK |
| clay golem | 204 | DL16 | `cc0_stone_golem` | `golem` | OK |
| clear icky thing | 22 | DL1 | `abfp_slime_jelly` | `icky` | OK |
| creeping silver coins | 98 | DL8 | `kk_creeping_coins` | `creeping` | OK |
| crow | 52 | DL6 | `cc0_raven` | `crow` | OK |
| crow of Durthang | 103 | DL16 | `cc0_raven` | `crow` | OK |
| cutpurse | 37 | DL3,DL17 | `kaykit_rogue_hooded` | `cutpurse` | OK |
| drúadan mage | 160 | DL16 | `kaykit_mage` | `mage` | OK |
| earth spirit | 220 | DL15 | `abfp_spirit` | `spirit` | OK |
| Fang, Farmer Maggot's Dog | 48 | DL2 | `cc0_town_dog` | `dog` | OK |
| fire vortex | 255 | DL17,DL20 | `abfp_vortex` | `vortex` | OK |
| flesh golem | 189 | DL20 | `cc0_zombie` | `flesh` | OK |
| forest troll | 215 | DL19 | `abfp_troll` | `troll` | OK |
| fruit bat | 31 | DL3 | `cc0_vampire_bat` | `bat` | OK |
| giant black louse | 125 | DL16,DL18 | `abfp_louse_beetle` | `louse` | OK |
| giant brown bat | 97 | DL16 | `cc0_vampire_bat` | `bat` | OK |
| giant flea | 186 | DL15,DL20 | `abfp_louse_beetle` | `flea` | OK |
| giant fruit fly | 154 | DL13 | `cc0_hornet` | `fly` | OK |
| giant gold dragon fly | 102 | DL17 | `cc0_hornet` | `fly` | OK |
| giant green frog | 42 | DL2 | `abfp_frog` | `frog` | OK |
| giant grey rat | 128 | DL17 | `cc0_giant_rat` | `rat` | OK |
| giant red scorpion | 219 | DL17 | `cc0_spider` | `scorpion` | OK |
| giant silver ant | 271 | DL16 | `abfp_ant` | `ant` | OK |
| giant spider | 141 | DL16 | `cc0_spider` | `spider` | OK |
| giant tarantula | 199 | DL18 | `cc0_spider` | `tarantula` | OK |
| giant white ant | 63 | DL4 | `abfp_ant` | `ant` | OK |
| giant white centipede | 20 | DL1 | `abfp_centipede` | `centipede` | OK |
| giant white louse | 57 | DL4,DL8 | `abfp_louse_beetle` | `louse` | OK |
| giant white mouse | 23 | DL13 | `cc0_mouse` | `mouse` | OK |
| giant white tick | 147 | DL10 | `abfp_louse_beetle` | `tick` | OK |
| giant yellow scorpion | 263 | DL18 | `cc0_spider` | `scorpion` | OK |
| green jelly | 85 | DL8 | `abfp_slime_jelly` | `jelly` | OK |
| green mold | 120 | DL8,DL10 | `abfp_mold` | `mold` | OK |
| green worm mass | 49 | DL2 | `abfp_worm_mass` | `worm mass` | OK |
| grey mushroom patch | 18 | DL2,DL8 | `abfp_mushroom_patch` | `mushroom patch` | OK |
| Grip, Farmer Maggot's Dog | 47 | DL2 | `cc0_town_dog` | `dog` | OK |
| guardian naga | 195 | DL17 | `abfp_naga` | `naga` | OK |
| half-orc | 198 | DL19 | `quaternius_orc` | `orc` | OK |
| hippogriff | 158 | DL15,DL18 | `cc0_griffin` | `hippogriff` | OK |
| hummerhorn | 221 | DL20 | `cc0_hornet` | `hummerhorn` | OK |
| illusionist | 183 | DL16,DL20 | `kaykit_mage` | `illusionist` | OK |
| killer fire beetle | 300 | DL20 | `abfp_louse_beetle` | `beetle` | OK |
| kobold | 32 | DL2 | `abfp_kobold` | `kobold` | OK |
| kobold archer | 79 | DL4,DL10 | `abfp_kobold_archer` | `kobold archer` | OK |
| large grey snake | 78 | DL16 | `abfp_cobra` | `snake` | OK |
| lemure | 122 | DL12 | `quaternius_demon` | `lemure` | OK |
| metallic green centipede | 35 | DL6,DL8 | `abfp_centipede` | `centipede` | OK |
| metallic red centipede | 65 | DL8 | `abfp_centipede` | `centipede` | OK |
| neekerbreeker | 259 | DL18 | `cc0_hornet` | `neekerbreeker` | OK |
| nether worm mass | 165 | DL12 | `abfp_worm_mass` | `worm mass` | OK |
| night lizard | 114 | DL9,DL11 | `cc0_reptile_croc` | `lizard` | OK |
| ochre jelly | 179 | DL16 | `abfp_slime_jelly` | `jelly` | OK |
| ogre | 181 | DL17 | `quaternius_blue_demon` | `ogre` | OK |
| orc archer | 185 | DL16,DL19 | `abfp_kobold_archer` | `orc archer` | OK |
| orc shaman | 130 | DL17,DL19 | `abfp_kobold_shaman` | `orc shaman` | OK |
| orc tracker | 123 | DL13,DL15,DL16,DL19 | `abfp_kobold_archer` | `orc tracker` | OK |
| Orfax, Son of Boldor | 143 | DL18 | `abfp_yeek` | `boldor` | OK |
| paladin | 251 | DL20 | `kaykit_knight` | `paladin` | OK |
| panther | 155 | DL12 | `cc0_sabertooth` | `panther` | OK |
| poltergeist | 55 | DL2 | `kaykit_skeleton_rogue` | `poltergeist` | OK |
| pseudo-dragon | 150 | DL15 | `cc0_dragon` | `dragon` | OK |
| ranger | 250 | DL18 | `abfp_archer` | `ranger` | OK |
| red naga | 107 | DL17 | `abfp_naga` | `naga` | OK |
| rot jelly | 94 | DL4 | `abfp_slime_jelly` | `jelly` | OK |
| ruffian | 124 | DL8 | `kaykit_rogue` | `ruffian` | OK |
| salamander | 44 | DL2,DL8 | `cc0_reptile_croc` | `salamander` | OK |
| scruffy looking hobbit | 62 | DL8 | `abfp_townsfolk` | `scruffy` | OK |
| shrieker mushroom patch | 33 | DL2 | `abfp_mushroom_patch` | `mushroom patch` | OK |
| silver mouse | 80 | DL2 | `cc0_mouse` | `mouse` | OK |
| small kobold | 25 | DL1,DL2 | `abfp_kobold` | `kobold` | OK |
| snaga | 99 | DL8,DL9,DL16,DL18,DL19 | `quaternius_orc` | `snaga` | OK |
| spotted mushroom patch | 59 | DL13 | `abfp_mushroom_patch` | `mushroom patch` | OK |
| stonefoot warrior | 144 | DL17 | `abfp_soldier` | `stonefoot` | OK |
| terrified yeek | 118 | DL18 | `abfp_yeek` | `yeek` | OK |
| tiger | 173 | DL11,DL20 | `cc0_sabertooth` | `tiger` | OK |
| Ufthak of Cirith Ungol | 187 | DL16 | `quaternius_orc` | `ufthak` | OK |
| Ulfast, Son of Ulfang | 209 | DL16 | `kaykit_knight` | `ulfang` | OK |
| umber hulk | 206 | DL15,DL16,DL18,DL20 | `cc0_stone_golem` | `hulk` | OK |
| uruk | 211 | DL16,DL19 | `abfp_uruk_captain` | `uruk` | OK |
| village idiot | 7 | DL0 | `abfp_townsfolk` | `idiot` | OK |
| warg | 190 | DL16,DL19 | `cc0_werewolf` | `warg` | OK |
| warrior | 175 | DL16 | `kaykit_knight` | `warrior` | OK |
| white harpy | 45 | DL3,DL8 | `cc0_vampire_bat` | `harpy` | OK |
| white wolf | 163 | DL16 | `cc0_wolf` | `wolf` | OK |
| white worm mass | 26 | DL2 | `abfp_worm_mass` | `worm mass` | OK |
| wild cat | 51 | DL2 | `cc0_house_cat` | `wild cat` | OK |
| wild dog | 29 | DL1,DL2 | `cc0_town_dog` | `dog` | OK |
| witch | 156 | DL16 | `kaykit_mage` | `witch` | OK |
| wolf | 153 | DL16 | `cc0_wolf` | `wolf` | OK |
| wood spider | 105 | DL12 | `cc0_spider` | `spider` | OK |
| Wormtongue, Agent of Saruman | 116 | DL16 | `kaykit_rogue_hooded` | `wormtongue` | OK |
| yellow mold | 64 | DL8 | `abfp_mold` | `mold` | OK |
| yellow mushroom patch | 40 | DL2 | `abfp_mushroom_patch` | `mushroom patch` | OK |
| zombified human | 172 | DL12,DL18 | `cc0_zombie` | `zombified` | OK |
| zombified orc | 159 | DL12,DL13 | `cc0_zombie` | `zombified` | OK |

## 5. Encountered Items Visual Resolution (162 unique, 0 default fallbacks)

### Item Visual Coverage by Angband Category (TVAL)

| Angband Category | Unique Items | Default Fallbacks | Resolved Meshes | Sample Item |
|------------------|-------------:|------------------:|-----------------|-------------|
| `TV_AMULET (20)` | 4 | 0 | `abfp_amulet` | 4 Amulets of Resist Acid {unseen} |
| `TV_ARROW (3)` | 2 | 0 | `kk_arrows` | 26 Arrows (1d4) |
| `TV_BOLT (4)` | 1 | 0 | `abfp_bolts` | 40 Bolts (1d5) (+0,+0) |
| `TV_BOW (5)` | 3 | 0 | `abfp_bow`, `abfp_sling` | a Long Bow (x3) |
| `TV_CLOAK (15)` | 1 | 0 | `abfp_cloak` | 40 Cloaks [1,+0] |
| `TV_DIGGING (6)` | 4 | 0 | `abfp_pickaxe` | 40 Picks (1d3) (+0,+0) |
| `TV_FLASK (27)` | 2 | 0 | `kk_potion_brown` | 40 Flasks of oil |
| `TV_FOOD (28)` | 8 | 0 | `abfp_bottle_drink`, `abfp_slime_mold`, `kk_food_ration` | 16 Pints of Fine Wine |
| `TV_GLOVES (11)` | 1 | 0 | `abfp_gloves` | a Set of Leather Gloves |
| `TV_GOLD (35)` | 4 | 0 | `abfp_gems`, `kk_gold_coins` | 1100 gold pieces worth of sapphires |
| `TV_HAFTED (7)` | 1 | 0 | `kk_staff` | a Quarterstaff (1d9) |
| `TV_HELM (12)` | 2 | 0 | `abfp_helm` | 2 Hard Leather Caps [2,+0] |
| `TV_LIGHT (19)` | 4 | 0 | `Lantern_01`, `abfp_torch_hand` | 40 Wooden Torches (5000 turns) |
| `TV_MAGIC_BOOK (30)` | 4 | 0 | `kk_spellbook` | 40 Books of Magic Spells [Attacks and Knowledge] |
| `TV_MUSHROOM (29)` | 1 | 0 | `abfp_item_mushroom` | 2 Striped Mushrooms |
| `TV_NATURE_BOOK (32)` | 2 | 0 | `kk_spellbook` | 40 Books of Nature Magics [Gifts of Nature] |
| `TV_POLEARM (8)` | 13 | 0 | `abfp_spear`, `kk_axe` | 2 Beaked Axes (2d6) (+0,+0) |
| `TV_POTION (26)` | 16 | 0 | `kk_potion_green` | 14 Potions of True Seeing {unseen} |
| `TV_PRAYER_BOOK (31)` | 3 | 0 | `kk_spellbook` | 40 Holy Books of Prayers [Cleansing Power] |
| `TV_RING (21)` | 11 | 0 | `abfp_ring` | 5 Rings of Feather Falling {unseen} |
| `TV_ROD (24)` | 3 | 0 | `abfp_rod` | a Rod of Treasure Location {unseen} |
| `TV_SCROLL (25)` | 15 | 0 | `abfp_scroll` | 13 Scrolls of Light {unseen} |
| `TV_SHADOW_BOOK (33)` | 3 | 0 | `kk_spellbook` | 40 Necromantic Tomes [Dark Rituals] |
| `TV_SHIELD (14)` | 3 | 0 | `kk_shield` | 7 Wicker Shields [2,+0] |
| `TV_SHOT (2)` | 5 | 0 | `abfp_shot_pouch` | 15 Rounded Pebbles (1d2) (+0,+0) |
| `TV_SOFT_ARMOR (16)` | 12 | 0 | `abfp_leather_armor`, `abfp_robe` | 8 Robes [2,+0] |
| `TV_STAFF (22)` | 10 | 0 | `kk_staff` | 3 Staves of Teleportation (24 charges) {unseen} |
| `TV_SWORD (9)` | 15 | 0 | `antique_estoc`, `kk_dagger` | 2 Daggers (1d4) (+0,+0) |
| `TV_WAND (23)` | 9 | 0 | `kk_wand` | 7 Wands of Confuse Monster (50 charges) {unseen} |

## 6. First-Person ViewModel Coverage

| ViewModel Archetype | Sightings | Sample Items |
|---------------------|----------:|--------------|
| `AXE` | 4605 | 2 Beaked Axes (2d6) (+0,+0), a Broad Axe (2d6) (+0,+0), a Broad Axe (2d6) |
| `BOW` | 41 | a Short Bow (x2) (+0,+0), a Long Bow (x3) |
| `DAGGER` | 14620 | a Dagger (1d4) (+0,+0), a Dagger (1d4), a Dagger (1d4) (+5,+4) |
| `LIGHT_LANTERN_DEFAULT` | 4882 | a Lantern (7500 turns), a Lantern (7499 turns), a Lantern (7498 turns) |
| `LIGHT_TORCH` | 14770 | a Wooden Torch (5000 turns), 40 Wooden Torches (5000 turns), 2 Wooden Torches (5000 turns) |
| `MACE` | 35 | a Lucerne Hammer (2d5) (+0,+0), a Lucerne Hammer (2d5) |
| `PICKAXE` | 23 | 40 Shovels (1d2) (+0,+0), 40 Picks (1d3) (+0,+0), a Shovel (1d2) |
| `SLING` | 2 | a Sling (x2) (+2,+5) |
| `SPEAR` | 4548 | 3 Tridents (1d10) (+0,+0), a Pike of Slay Giant (2d5) (+3,+2) {??}, a Lance (2d8) (+5,+3) |
| `STAFF` | 13 | a Quarterstaff (1d9) |
| `SWORD_DEFAULT` | 4626 | a Scimitar (4d2) (+3,+1), a Tulwar of *Slay Demon* (2d6) (+4,+1) {??}, a Long Sword (2d5) (+0,+0) |

## 7. Full Angband 4.2.6 DL 0–20 Gamedata Visual Cross-Check

Audited all `251` monsters and `211` objects defined for `DL 0..20` in Angband 4.2.6 `lib/gamedata/` (including species that did not spawn in this RNG seed):

- **Default-Graphics Monster Fallbacks:** None (0)
- **Default-Graphics Object Fallbacks:** None (0)
