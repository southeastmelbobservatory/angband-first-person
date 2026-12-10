# Angband: First Person — Automated Playtest & Graphics Anomaly Report

- **Generated (UTC):** `2026-12-10T04:38:05.337936+00:00`
- **Playthrough Runs (3):** `TestBot1` (Dwarf Warrior, DL12, Lv13), `TestBot2` (Elf Ranger, DL9, Lv7), `TestBot3_6` (Dwarf Priest, DL4, Lv5)
- **Depths Reached:** `DL 0` -> **`DL 12`** (Target: `DL 12`, Explored Target Depth: `True`)
- **Run Stats:** `11958` commands in `48.22s` | `439` monsters slain | `16` deaths | `28` town shops visited | `69` saves verified
- **Host Latency:** avg `2.93 ms`, p95 `3.51 ms`, max `85.21 ms`
- **Visual Coverage:** `101` unique creatures (`0` default-graphics fallbacks), `266` unique item kinds/stacks (`0` default-graphics fallbacks)
- **Total Unique Findings:** **1** (MEDIUM: **1**)

## 1. Level-by-Level Playthrough Summary

| Depth | Turns | Tiles Visited | Known Tiles | Down Stairs | Monsters Seen | Items Seen | Hero Lv | End HP | Gold |
|------:|------:|--------------:|------------:|------------:|--------------:|-----------:|--------:|-------:|-----:|
| DL 0 (Town) | 377 | 319 | 6589 | 4 | 13 | 0 | 1 | 14/14 | 50 |
| DL 1 (50ft) | 1450 | 874 | 20681 | 9 | 33 | 15 | 4 | 14/14 | 245 |
| DL 2 (100ft) | 1801 | 1319 | 23488 | 4 | 43 | 23 | 4 | 26/26 | 485 |
| DL 3 (150ft) | 1136 | 765 | 12142 | 4 | 17 | 23 | 6 | 49/49 | 273 |
| DL 4 (200ft) | 1108 | 722 | 14816 | 3 | 24 | 26 | 7 | 6/53 | 682 |
| DL 5 (250ft) | 344 | 196 | 4805 | 2 | 3 | 4 | 8 | 65/65 | 1198 |
| DL 6 (300ft) | 155 | 130 | 3254 | 2 | 5 | 3 | 8 | 62/65 | 1198 |
| DL 7 (350ft) | 563 | 425 | 7589 | 4 | 15 | 22 | 9 | 65/65 | 1838 |
| DL 8 (400ft) | 1521 | 524 | 10485 | 3 | 19 | 19 | 9 | 65/65 | 1993 |
| DL 9 (450ft) | 578 | 377 | 7078 | 2 | 16 | 9 | 10 | 5/65 | 1993 |
| DL 10 (500ft) | 639 | 346 | 6836 | 1 | 15 | 12 | 12 | 141/141 | 1993 |
| DL 11 (550ft) | 409 | 291 | 4486 | 1 | 14 | 20 | 13 | 162/162 | 2873 |
| DL 12 (600ft) | 80 | 75 | 2185 | 1 | 2 | 4 | 13 | 162/162 | 2873 |

## 2. Graphics Anomalies & Default-Graphics Findings (0)

No graphics anomalies or default-graphics fallbacks detected.

## 3. Gameplay, Protocol & Stability Issues (1)

- **[MEDIUM / PLAYTEST_MAX_DEATHS_REACHED] Playtest bot exceeded max deaths (6) at DL9** *(seen 2x across DL4, DL9)* — Latest death messages: ['The baby white dragon misses you.', 'The baby white dragon bites you.', 'You die.']

## 4. Encountered Creatures Visual Resolution (101)

| Monster | Kind ID | Depths | Resolved Mesh | Matched Keyword | Status |
|---------|--------:|--------|---------------|-----------------|--------|
| acolyte | 38 | DL2,DL3,DL4,DL7 | `abfp_apprentice` | `acolyte` | OK |
| apprentice | 39 | DL2,DL7 | `abfp_apprentice` | `apprentice` | OK |
| baby white dragon | 132 | DL9 | `cc0_baby_dragon` | `baby` | OK |
| battle-scarred veteran | 14 | DL0 | `abfp_soldier` | `veteran` | OK |
| black naga | 58 | DL3,DL11 | `abfp_naga` | `naga` | OK |
| blacklock mage | 142 | DL10,DL12 | `kaykit_mage` | `mage` | OK |
| blubbering icky thing | 34 | DL2,DL6 | `abfp_slime_jelly` | `icky` | OK |
| blue jelly | 74 | DL8 | `abfp_slime_jelly` | `jelly` | OK |
| blue ooze | 83 | DL4 | `abfp_slime_jelly` | `ooze` | OK |
| blue yeek | 46 | DL2,DL6,DL10 | `abfp_yeek` | `yeek` | OK |
| boil-covered wretch | 6 | DL0 | `abfp_townsfolk` | `wretch` | OK |
| Brodda, the Easterling | 137 | DL10 | `abfp_soldier` | `easterling` | OK |
| cave bear | 140 | DL9 | `cc0_bear` | `bear` | OK |
| cave lizard | 70 | DL5 | `cc0_reptile_croc` | `lizard` | OK |
| cave spider | 50 | DL2,DL4,DL5 | `cc0_spider` | `spider` | OK |
| clear icky thing | 22 | DL1,DL2,DL3,DL7,DL9 | `abfp_slime_jelly` | `icky` | OK |
| creeping copper coins | 75 | DL12 | `kk_creeping_coins` | `creeping` | OK |
| creeping gold coins | 152 | DL11 | `kk_creeping_coins` | `creeping` | OK |
| crow | 52 | DL2 | `cc0_raven` | `crow` | OK |
| crow of Durthang | 103 | DL7 | `cc0_raven` | `crow` | OK |
| cutpurse | 37 | DL2,DL3 | `kaykit_rogue_hooded` | `cutpurse` | OK |
| disenchanter eye | 89 | DL6 | `abfp_floating_eye` | `eye` | OK |
| disenchanter mold | 149 | DL10 | `abfp_mold` | `mold` | OK |
| drúadan mage | 160 | DL8,DL11 | `kaykit_mage` | `mage` | OK |
| Fang, Farmer Maggot's Dog | 48 | DL2,DL3 | `cc0_town_dog` | `dog` | OK |
| Farmer Maggot | 4 | DL0 | `abfp_townsfolk` | `maggot` | OK |
| filthy street urchin | 1 | DL0 | `abfp_townsfolk` | `urchin` | OK |
| fruit bat | 31 | DL2,DL8 | `cc0_vampire_bat` | `bat` | OK |
| gallant | 72 | DL4 | `abfp_soldier` | `gallant` | OK |
| giant black ant | 43 | DL3,DL4,DL8 | `abfp_ant` | `ant` | OK |
| giant brown bat | 97 | DL7,DL8,DL11 | `cc0_vampire_bat` | `bat` | OK |
| giant green frog | 42 | DL7 | `abfp_frog` | `frog` | OK |
| giant red frog | 109 | DL8,DL9,DL10 | `abfp_frog` | `frog` | OK |
| giant tan bat | 205 | DL10 | `cc0_vampire_bat` | `bat` | OK |
| giant white ant | 63 | DL4,DL11 | `abfp_ant` | `ant` | OK |
| giant white centipede | 20 | DL1,DL2 | `abfp_centipede` | `centipede` | OK |
| giant white dragon fly | 92 | DL6,DL9 | `cc0_hornet` | `fly` | OK |
| giant white louse | 57 | DL6 | `abfp_louse_beetle` | `louse` | OK |
| giant white mouse | 23 | DL1,DL2 | `cc0_mouse` | `mouse` | OK |
| giant white rat | 76 | DL4,DL5,DL6,DL7 | `cc0_giant_rat` | `rat` | OK |
| giant white tick | 147 | DL11 | `abfp_louse_beetle` | `tick` | OK |
| giant yellow centipede | 19 | DL1,DL2,DL3 | `abfp_centipede` | `centipede` | OK |
| green jelly | 85 | DL8 | `abfp_slime_jelly` | `jelly` | OK |
| green naga | 82 | DL7 | `abfp_naga` | `naga` | OK |
| green ooze | 54 | DL3,DL4,DL8 | `abfp_slime_jelly` | `ooze` | OK |
| green worm mass | 49 | DL2,DL4,DL7 | `abfp_worm_mass` | `worm mass` | OK |
| grey mold | 17 | DL3 | `abfp_mold` | `mold` | OK |
| grey mushroom patch | 18 | DL1,DL6 | `abfp_mushroom_patch` | `mushroom patch` | OK |
| Grip, Farmer Maggot's Dog | 47 | DL1,DL2 | `cc0_town_dog` | `dog` | OK |
| illusionist | 183 | DL11 | `kaykit_mage` | `illusionist` | OK |
| ironfist priest | 169 | DL10 | `abfp_priest` | `priest` | OK |
| kobold | 32 | DL2,DL4,DL11 | `abfp_kobold` | `kobold` | OK |
| kobold archer | 79 | DL4,DL9,DL11 | `abfp_kobold_archer` | `kobold archer` | OK |
| kobold shaman | 69 | DL3,DL9,DL11 | `abfp_kobold_shaman` | `kobold shaman` | OK |
| large grey snake | 78 | DL4,DL5,DL8 | `abfp_cobra` | `snake` | OK |
| large kobold | 86 | DL4,DL5,DL11 | `abfp_kobold` | `kobold` | OK |
| large white snake | 24 | DL2,DL6 | `abfp_cobra` | `snake` | OK |
| magic mushroom patch | 194 | DL10 | `abfp_mushroom_patch` | `mushroom patch` | OK |
| mangy-looking leper | 9 | DL0 | `abfp_townsfolk` | `leper` | OK |
| metallic red centipede | 65 | DL3,DL5,DL8 | `abfp_centipede` | `centipede` | OK |
| Mughash the Kobold Lord | 115 | DL9,DL11 | `abfp_kobold` | `kobold` | OK |
| night lizard | 114 | DL9 | `cc0_reptile_croc` | `lizard` | OK |
| orc shaman | 130 | DL9 | `abfp_kobold_shaman` | `orc shaman` | OK |
| Orfax, Son of Boldor | 143 | DL10 | `abfp_yeek` | `boldor` | OK |
| panther | 155 | DL10 | `cc0_sabertooth` | `panther` | OK |
| pitiful-looking beggar | 8 | DL0 | `abfp_townsfolk` | `beggar` | OK |
| pseudo-dragon | 150 | DL10 | `cc0_baby_dragon` | `pseudo-dragon` | OK |
| purple mushroom patch | 95 | DL8 | `abfp_mushroom_patch` | `mushroom patch` | OK |
| radiation eye | 68 | DL3,DL6,DL8 | `abfp_floating_eye` | `eye` | OK |
| rattlesnake | 100 | DL7,DL9 | `abfp_cobra` | `rattlesnake` | OK |
| rock lizard | 28 | DL1,DL6,DL7,DL8 | `cc0_reptile_croc` | `lizard` | OK |
| rot jelly | 94 | DL7,DL10 | `abfp_slime_jelly` | `jelly` | OK |
| salamander | 44 | DL2,DL4,DL8 | `cc0_reptile_croc` | `salamander` | OK |
| scout | 71 | DL3,DL6 | `abfp_archer` | `scout` | OK |
| scrawny cat | 2 | DL0 | `cc0_house_cat` | `scrawny cat` | OK |
| scruffy little dog | 3 | DL0 | `cc0_town_dog` | `little dog` | OK |
| scruffy looking hobbit | 62 | DL3,DL4,DL7 | `abfp_townsfolk` | `scruffy` | OK |
| shrieker mushroom patch | 33 | DL4 | `abfp_mushroom_patch` | `mushroom patch` | OK |
| silver mouse | 80 | DL3,DL4,DL6 | `cc0_mouse` | `mouse` | OK |
| singing, happy drunk | 11 | DL0 | `abfp_townsfolk` | `drunk` | OK |
| small kobold | 25 | DL1,DL9,DL11 | `abfp_kobold` | `kobold` | OK |
| snaga | 99 | DL8 | `quaternius_orc` | `snaga` | OK |
| soldier | 36 | DL2,DL4 | `abfp_soldier` | `soldier` | OK |
| soldier ant | 30 | DL1,DL2 | `abfp_ant` | `soldier ant` | OK |
| spotted mushroom patch | 59 | DL7,DL8 | `abfp_mushroom_patch` | `mushroom patch` | OK |
| squint-eyed rogue | 10 | DL0 | `kaykit_rogue_hooded` | `rogue` | OK |
| tamer | 73 | DL4,DL7 | `kaykit_barbarian` | `tamer` | OK |
| terrified yeek | 118 | DL8 | `abfp_yeek` | `yeek` | OK |
| village idiot | 7 | DL0 | `abfp_townsfolk` | `idiot` | OK |
| white icky thing | 21 | DL1,DL2 | `abfp_slime_jelly` | `icky` | OK |
| white jelly | 41 | DL2 | `abfp_slime_jelly` | `jelly` | OK |
| white worm mass | 26 | DL1,DL4,DL6 | `abfp_worm_mass` | `worm mass` | OK |
| wild cat | 51 | DL2,DL6 | `cc0_house_cat` | `wild cat` | OK |
| wild dog | 29 | DL1,DL6 | `cc0_town_dog` | `dog` | OK |
| witch | 156 | DL10,DL11 | `kaykit_mage` | `witch` | OK |
| wood spider | 105 | DL6,DL9,DL10 | `cc0_spider` | `spider` | OK |
| yellow jelly | 61 | DL3,DL4,DL8 | `abfp_slime_jelly` | `jelly` | OK |
| yellow mold | 64 | DL1,DL4 | `abfp_mold` | `mold` | OK |
| yellow mushroom patch | 40 | DL2,DL4 | `abfp_mushroom_patch` | `mushroom patch` | OK |
| yeti | 126 | DL9 | `cc0_yeti` | `yeti` | OK |
| zombified kobold | 111 | DL8,DL9 | `cc0_zombie` | `zombified` | OK |

## 5. Encountered Items Visual Resolution (266 unique, 0 default fallbacks)

### Item Visual Coverage by Angband Category (TVAL)

| Angband Category | Unique Items | Default Fallbacks | Resolved Meshes | Sample Item |
|------------------|-------------:|------------------:|-----------------|-------------|
| `TV_AMULET (20)` | 5 | 0 | `abfp_amulet` | 4 Amulets of Slow Digestion {unseen} |
| `TV_ARROW (3)` | 3 | 0 | `abfp_arrows` | 38 Arrows (1d4) (+5,+4) |
| `TV_BOLT (4)` | 2 | 0 | `abfp_bolts` | 15 Bolts of Slay Animal (1d5) (+3,+4) {??} |
| `TV_BOOTS (10)` | 9 | 0 | `abfp_boots` | 10 Pairs of Leather Sandals [1,+2] |
| `TV_BOW (5)` | 6 | 0 | `abfp_bow`, `abfp_crossbow`, `abfp_sling` | a Light Crossbow of Accuracy (x3) (+17,+6) |
| `TV_CLOAK (15)` | 3 | 0 | `abfp_cloak` | 40 Cloaks [1,+0] |
| `TV_DIGGING (6)` | 2 | 0 | `abfp_pickaxe` | 40 Picks (1d3) (+0,+0) |
| `TV_DRAG_ARMOR (18)` | 1 | 0 | `abfp_dragon_armor` | Shining Dragon Scale Mail |
| `TV_FLASK (27)` | 1 | 0 | `abfp_flask` | 40 Flasks of oil |
| `TV_FOOD (28)` | 10 | 0 | `abfp_bottle_drink`, `abfp_food_ration`, `abfp_slime_mold` | 10 Pints of Fine Wine |
| `TV_GLOVES (11)` | 6 | 0 | `abfp_gloves` | 12 Sets of Leather Gloves [1,+0] |
| `TV_GOLD (35)` | 3 | 0 | `abfp_gold_coins` | 215 gold pieces worth of gold |
| `TV_HAFTED (7)` | 9 | 0 | `abfp_mace`, `abfp_whip` | 6 Whips (1d3) (+0,+0) |
| `TV_HARD_ARMOR (17)` | 3 | 0 | `abfp_plate_armor` | Chain Mail (-2) [32,+0] |
| `TV_HELM (12)` | 5 | 0 | `abfp_helm` | 5 Metal Caps [3,+0] |
| `TV_LIGHT (19)` | 3 | 0 | `Lantern_01`, `abfp_torch_hand` | 40 Wooden Torches (5000 turns) |
| `TV_MAGIC_BOOK (30)` | 5 | 0 | `abfp_spellbook` | 40 Books of Magic Spells [Attacks and Knowledge] |
| `TV_MUSHROOM (29)` | 4 | 0 | `abfp_item_mushroom` | 2 Mushrooms of Purging {unseen} |
| `TV_NATURE_BOOK (32)` | 3 | 0 | `abfp_spellbook` | 40 Books of Nature Magics [Gifts of Nature] |
| `TV_POLEARM (8)` | 11 | 0 | `abfp_axe`, `abfp_spear` | a Battle Axe (2d8) (+0,+0) |
| `TV_POTION (26)` | 36 | 0 | `abfp_potion` | 10 Potions of True Seeing {unseen} |
| `TV_PRAYER_BOOK (31)` | 3 | 0 | `abfp_spellbook` | 40 Holy Books of Prayers [Cleansing Power] |
| `TV_RING (21)` | 14 | 0 | `abfp_ring` | 3 Rings of Feather Falling {unseen} |
| `TV_ROD (24)` | 3 | 0 | `abfp_rod` | a Chromium Rod |
| `TV_SCROLL (25)` | 37 | 0 | `abfp_scroll` | 10 Scrolls of Holy Chant {unseen} |
| `TV_SHADOW_BOOK (33)` | 4 | 0 | `abfp_spellbook` | 40 Necromantic Tomes [Dark Rituals] |
| `TV_SHIELD (14)` | 6 | 0 | `abfp_shield` | 4 Wicker Shields [2,+1] |
| `TV_SHOT (2)` | 4 | 0 | `abfp_shot_pouch` | 16 Rounded Pebbles (1d2) |
| `TV_SOFT_ARMOR (16)` | 16 | 0 | `abfp_leather_armor`, `abfp_robe` | 10 Robes [2,+0] |
| `TV_STAFF (22)` | 14 | 0 | `abfp_staff` | 2 Staves of Detect Evil (33 charges) {unseen} |
| `TV_SWORD (9)` | 20 | 0 | `abfp_dagger`, `antique_estoc` | 10 Mains Gauches (1d5) (+0,+0) |
| `TV_WAND (23)` | 15 | 0 | `abfp_wand` | 2 Wands of Magic Missile (29 charges) {unseen} |

## 6. First-Person ViewModel Coverage

| ViewModel Archetype | Sightings | Sample Items |
|---------------------|----------:|--------------|
| `AXE` | 1 | a Battle Axe (2d8) (+0,+0) |
| `BOW` | 3365 | a Short Bow of Lothlórien (x2) (+9,+10) {??}, a Short Bow (x2), a Short Bow (x2) (+1,+4) |
| `CROSSBOW` | 1 | a Light Crossbow of Accuracy (x3) (+17,+6) |
| `DAGGER` | 18646 | a Dagger (1d4) (+0,+0), a Dagger (1d4), the Dagger 'Narthanc' (1d4) (+9,+12) [+10] {??} |
| `LIGHT_LANTERN_DEFAULT` | 2472 | a Lantern (7500 turns), a Lantern (7499 turns), a Lantern (7498 turns) |
| `LIGHT_TORCH` | 24120 | a Wooden Torch (5000 turns), 40 Wooden Torches (5000 turns), a Wooden Torch (4999 turns) |
| `MACE` | 3220 | a Mace (2d4), a Mace (2d4) (+3,+3), a Mace (2d4) (+0,+0) |
| `PICKAXE` | 16 | 40 Shovels (1d2) (+0,+0), 40 Picks (1d3) (+0,+0) |
| `SLING` | 2 | a Sling (x2) (+0,+0) |
| `SPEAR` | 33 | a Spear of Acid (1d6) (+3,+1) {??}, an Awl-Pike (1d8) (+0,+0), a Spear (1d6) |
| `SWORD_DEFAULT` | 1610 | a Bastard Sword (3d4), a Rapier (1d6), a Cutlass (1d8) |
| `WHIP` | 4663 | a Whip of Slay Demon (1d3) (+10,+5) {??}, 6 Whips (1d3) (+0,+0), a Whip (1d3) |

## 7. Full Angband 4.2.6 DL 0–12 Gamedata Visual Cross-Check

Audited all `177` monsters and `153` objects defined for `DL 0..12` in Angband 4.2.6 `lib/gamedata/` (including species that did not spawn in this RNG seed):

- **Default-Graphics Monster Fallbacks:** None (0)
- **Default-Graphics Object Fallbacks:** None (0)
