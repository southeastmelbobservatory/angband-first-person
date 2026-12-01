# Angband: First Person — Automated Playtest & Graphics Anomaly Report

- **Generated (UTC):** `2026-12-01T01:32:16.908658+00:00`
- **Playthrough Runs (4):** `TestBot1` (Dwarf Warrior, DL10, Lv10), `TestBot2_5` (Elf Ranger, DL10, Lv11), `TestBot3_6` (Dwarf Priest, DL10, Lv8), `TestBot4_4` (Half-Troll Paladin, DL10, Lv9)
- **Depths Reached:** `DL 0` -> **`DL 10`** (Target: `DL 10`, Explored Target Depth: `True`)
- **Run Stats:** `26839` commands in `94.22s` | `628` monsters slain | `12` deaths | `109` town shops visited | `119` saves verified
- **Host Latency:** avg `2.59 ms`, p95 `3.18 ms`, max `71.91 ms`
- **Visual Coverage:** `118` unique creatures (`0` default-graphics fallbacks), `536` unique item kinds/stacks (`0` default-graphics fallbacks)
- **Total Unique Findings:** **0** (None)

## 1. Level-by-Level Playthrough Summary

| Depth | Turns | Tiles Visited | Known Tiles | Down Stairs | Monsters Seen | Items Seen | Hero Lv | End HP | Gold |
|------:|------:|--------------:|------------:|------------:|--------------:|-----------:|--------:|-------:|-----:|
| DL 0 (Town) | 1422 | 1186 | 23288 | 16 | 58 | 0 | 1 | 19/19 | 289 |
| DL 1 (50ft) | 2983 | 1887 | 36399 | 19 | 55 | 51 | 5 | 38/38 | 459 |
| DL 2 (100ft) | 3617 | 2455 | 38495 | 8 | 85 | 57 | 6 | 47/47 | 568 |
| DL 3 (150ft) | 2784 | 1930 | 28359 | 9 | 62 | 67 | 7 | 52/52 | 596 |
| DL 4 (200ft) | 1260 | 921 | 16274 | 6 | 26 | 32 | 7 | 71/71 | 596 |
| DL 5 (250ft) | 1704 | 1152 | 20051 | 7 | 42 | 20 | 7 | 65/101 | 890 |
| DL 6 (300ft) | 3387 | 2516 | 36250 | 6 | 56 | 75 | 8 | 118/118 | 1762 |
| DL 7 (350ft) | 1482 | 866 | 15655 | 4 | 37 | 32 | 9 | 128/128 | 1910 |
| DL 8 (400ft) | 810 | 574 | 11736 | 4 | 13 | 17 | 10 | 128/128 | 1910 |
| DL 9 (450ft) | 1665 | 1117 | 13979 | 4 | 27 | 29 | 11 | 128/128 | 2990 |
| DL 10 (500ft) | 366 | 300 | 7220 | 0 | 8 | 5 | 11 | 128/128 | 2990 |

## 2. Graphics Anomalies & Default-Graphics Findings (0)

No graphics anomalies or default-graphics fallbacks detected.

## 3. Gameplay, Protocol & Stability Issues (0)

No gameplay, protocol, or state-invariant issues detected across the run.

## 4. Encountered Creatures Visual Resolution (118)

| Monster | Kind ID | Depths | Resolved Mesh | Matched Keyword | Status |
|---------|--------:|--------|---------------|-----------------|--------|
| acolyte | 38 | DL2,DL3,DL5,DL6,DL7 | `kaykit_mage` | `acolyte` | OK |
| aimless-looking merchant | 12 | DL0 | `kaykit_rogue` | `merchant` | OK |
| apprentice | 39 | DL1,DL2,DL3,DL6,DL7,DL8 | `kaykit_mage` | `apprentice` | OK |
| baby black dragon | 134 | DL9 | `cc0_baby_dragon` | `baby` | OK |
| baby green dragon | 133 | DL10 | `cc0_baby_dragon` | `baby` | OK |
| battle-scarred veteran | 14 | DL0 | `kaykit_knight` | `veteran` | OK |
| black mamba | 162 | DL9 | `abfp_cobra` | `mamba` | OK |
| black naga | 58 | DL3,DL5,DL6 | `abfp_cobra` | `naga` | OK |
| blubbering icky thing | 34 | DL1,DL2,DL3,DL4,DL8 | `abfp_slime_jelly` | `icky` | OK |
| blubbering idiot | 5 | DL0 | `kaykit_rogue` | `idiot` | OK |
| blue jelly | 74 | DL5,DL9 | `abfp_slime_jelly` | `jelly` | OK |
| blue ooze | 83 | DL5,DL6 | `abfp_slime_jelly` | `ooze` | OK |
| blue worm mass | 77 | DL6,DL7 | `abfp_worm_mass` | `worm mass` | OK |
| blue yeek | 46 | DL1,DL2,DL3,DL4,DL5,DL6,DL7 | `quaternius_orc` | `yeek` | OK |
| boil-covered wretch | 6 | DL0 | `kaykit_rogue` | `wretch` | OK |
| brown mold | 96 | DL5 | `abfp_mold` | `mold` | OK |
| cave lizard | 70 | DL4,DL5,DL6,DL8,DL9 | `cc0_reptile_croc` | `lizard` | OK |
| cave orc | 104 | DL7,DL9 | `quaternius_orc` | `orc` | OK |
| cave spider | 50 | DL2,DL4,DL9 | `cc0_spider` | `spider` | OK |
| clear icky thing | 22 | DL1,DL2,DL5 | `abfp_slime_jelly` | `icky` | OK |
| clear worm mass | 67 | DL7,DL8 | `abfp_worm_mass` | `worm mass` | OK |
| copperhead snake | 91 | DL5 | `abfp_cobra` | `snake` | OK |
| creeping copper coins | 75 | DL9 | `kk_creeping_coins` | `creeping` | OK |
| crow | 52 | DL2,DL4,DL6 | `cc0_raven` | `crow` | OK |
| crow of Durthang | 103 | DL10 | `cc0_raven` | `crow` | OK |
| cutpurse | 37 | DL2,DL3,DL4,DL5,DL7,DL8 | `kaykit_rogue_hooded` | `cutpurse` | OK |
| disenchanter eye | 89 | DL5 | `abfp_floating_eye` | `eye` | OK |
| eastern dwarf | 113 | DL7 | `kaykit_knight` | `dwarf` | OK |
| Fang, Farmer Maggot's Dog | 48 | DL2,DL3 | `cc0_town_dog` | `dog` | OK |
| filthy street urchin | 1 | DL0 | `kaykit_rogue_hooded` | `street` | OK |
| floating eye | 27 | DL1,DL2,DL5,DL6 | `abfp_floating_eye` | `eye` | OK |
| fruit bat | 31 | DL1,DL2 | `cc0_vampire_bat` | `bat` | OK |
| gallant | 72 | DL3,DL5,DL7,DL8,DL10 | `kaykit_knight` | `gallant` | OK |
| giant black ant | 43 | DL2,DL3,DL7 | `abfp_ant` | `ant` | OK |
| giant black louse | 125 | DL9 | `abfp_louse_beetle` | `louse` | OK |
| giant brown bat | 97 | DL6,DL8 | `cc0_vampire_bat` | `bat` | OK |
| giant gold dragon fly | 102 | DL7,DL8 | `cc0_hornet` | `fly` | OK |
| giant green dragon fly | 93 | DL5,DL7,DL8 | `cc0_hornet` | `fly` | OK |
| giant green frog | 42 | DL2,DL3,DL5 | `abfp_frog` | `frog` | OK |
| giant red ant | 136 | DL9 | `abfp_ant` | `ant` | OK |
| giant red frog | 109 | DL7 | `abfp_frog` | `frog` | OK |
| giant salamander | 119 | DL7 | `cc0_reptile_croc` | `salamander` | OK |
| giant white ant | 63 | DL3,DL5,DL6 | `abfp_ant` | `ant` | OK |
| giant white centipede | 20 | DL1,DL2,DL4,DL9 | `abfp_centipede` | `centipede` | OK |
| giant white dragon fly | 92 | DL6 | `cc0_hornet` | `fly` | OK |
| giant white louse | 57 | DL3,DL4,DL5,DL6 | `abfp_louse_beetle` | `louse` | OK |
| giant white mouse | 23 | DL1,DL2,DL6 | `cc0_mouse` | `mouse` | OK |
| giant white rat | 76 | DL5,DL6,DL9 | `cc0_giant_rat` | `rat` | OK |
| giant yellow centipede | 19 | DL1,DL2,DL3,DL5,DL6 | `abfp_centipede` | `centipede` | OK |
| green glutton ghost | 84 | DL6,DL7,DL8,DL9 | `kaykit_skeleton_mage` | `ghost` | OK |
| green icky thing | 110 | DL8,DL10 | `abfp_slime_jelly` | `icky` | OK |
| green jelly | 85 | DL6,DL7,DL9 | `abfp_slime_jelly` | `jelly` | OK |
| green mold | 120 | DL7 | `abfp_mold` | `mold` | OK |
| green naga | 82 | DL10 | `abfp_cobra` | `naga` | OK |
| green ooze | 54 | DL3,DL4,DL8 | `abfp_slime_jelly` | `ooze` | OK |
| green worm mass | 49 | DL1,DL2,DL8 | `abfp_worm_mass` | `worm mass` | OK |
| grey icky thing | 88 | DL5,DL6,DL7 | `abfp_slime_jelly` | `icky` | OK |
| grey mold | 17 | DL1,DL2,DL5,DL6 | `abfp_mold` | `mold` | OK |
| grey mushroom patch | 18 | DL1,DL2 | `abfp_mushroom_patch` | `mushroom patch` | OK |
| Grip, Farmer Maggot's Dog | 47 | DL1,DL2,DL3,DL5 | `cc0_town_dog` | `dog` | OK |
| kobold | 32 | DL1,DL2,DL3,DL8 | `quaternius_orc` | `kobold` | OK |
| kobold archer | 79 | DL2,DL7 | `quaternius_orc` | `kobold` | OK |
| kobold shaman | 69 | DL2,DL3,DL4,DL7,DL9 | `quaternius_orc` | `kobold` | OK |
| large grey snake | 78 | DL4,DL6,DL9,DL10 | `abfp_cobra` | `snake` | OK |
| large kobold | 86 | DL5,DL9 | `quaternius_orc` | `kobold` | OK |
| large white snake | 24 | DL1,DL2 | `abfp_cobra` | `snake` | OK |
| lost soul | 112 | DL7 | `kaykit_skeleton_mage` | `soul` | OK |
| mangy-looking leper | 9 | DL0 | `kaykit_rogue` | `leper` | OK |
| mean-looking mercenary | 13 | DL0 | `kaykit_knight` | `mercenary` | OK |
| metallic blue centipede | 56 | DL3,DL4,DL6 | `abfp_centipede` | `centipede` | OK |
| metallic green centipede | 35 | DL2,DL4,DL6 | `abfp_centipede` | `centipede` | OK |
| metallic red centipede | 65 | DL3,DL4,DL6 | `abfp_centipede` | `centipede` | OK |
| Mughash the Kobold Lord | 115 | DL7 | `quaternius_orc` | `kobold` | OK |
| night lizard | 114 | DL9 | `cc0_reptile_croc` | `lizard` | OK |
| orc shaman | 130 | DL9 | `quaternius_orc` | `orc` | OK |
| pitiful-looking beggar | 8 | DL0 | `kaykit_rogue` | `beggar` | OK |
| poltergeist | 55 | DL8,DL9 | `kaykit_skeleton_rogue` | `poltergeist` | OK |
| purple mushroom patch | 95 | DL6,DL8 | `abfp_mushroom_patch` | `mushroom patch` | OK |
| radiation eye | 68 | DL1,DL3,DL5,DL6 | `abfp_floating_eye` | `eye` | OK |
| red jelly | 108 | DL6,DL9 | `abfp_slime_jelly` | `jelly` | OK |
| red naga | 107 | DL7,DL8 | `abfp_cobra` | `naga` | OK |
| red worm mass | 90 | DL5,DL6,DL9 | `abfp_worm_mass` | `worm mass` | OK |
| rock lizard | 28 | DL1,DL2,DL5,DL7 | `cc0_reptile_croc` | `lizard` | OK |
| rot jelly | 94 | DL5 | `abfp_slime_jelly` | `jelly` | OK |
| salamander | 44 | DL1,DL2,DL3,DL5,DL6 | `cc0_reptile_croc` | `salamander` | OK |
| scout | 71 | DL3,DL4,DL6,DL8 | `kaykit_rogue` | `scout` | OK |
| scrawny cat | 2 | DL0 | `cc0_house_cat` | `scrawny cat` | OK |
| scruffy little dog | 3 | DL0 | `cc0_town_dog` | `little dog` | OK |
| scruffy looking hobbit | 62 | DL3,DL4,DL7,DL9 | `kaykit_rogue` | `scruffy` | OK |
| shrieker mushroom patch | 33 | DL2,DL3 | `abfp_mushroom_patch` | `mushroom patch` | OK |
| silver jelly | 60 | DL6 | `abfp_slime_jelly` | `jelly` | OK |
| silver mouse | 80 | DL4,DL5,DL8 | `cc0_mouse` | `mouse` | OK |
| singing, happy drunk | 11 | DL0 | `kaykit_rogue` | `drunk` | OK |
| skeleton kobold | 87 | DL5,DL6,DL7,DL10 | `kaykit_skeleton_warrior` | `skeleton` | OK |
| skeleton orc | 121 | DL4,DL8 | `kaykit_skeleton_warrior` | `skeleton` | OK |
| small kobold | 25 | DL1,DL2,DL7,DL9 | `quaternius_orc` | `kobold` | OK |
| Sméagol | 53 | DL2,DL6 | `kaykit_rogue` | `sméagol` | OK |
| snaga | 99 | DL4,DL7,DL9 | `quaternius_orc` | `snaga` | OK |
| soldier | 36 | DL1,DL2,DL3,DL4,DL8 | `kaykit_knight` | `soldier` | OK |
| soldier ant | 30 | DL1,DL2 | `abfp_ant` | `soldier ant` | OK |
| spotted mushroom patch | 59 | DL4,DL5,DL6,DL7 | `abfp_mushroom_patch` | `mushroom patch` | OK |
| squint-eyed rogue | 10 | DL0 | `kaykit_rogue_hooded` | `rogue` | OK |
| tamer | 73 | DL3,DL4,DL6,DL7,DL8,DL10 | `kaykit_rogue` | `tamer` | OK |
| tengu | 151 | DL6 | `quaternius_demon` | `tengu` | OK |
| village idiot | 7 | DL0 | `kaykit_rogue` | `idiot` | OK |
| white harpy | 45 | DL2,DL6 | `cc0_vampire_bat` | `harpy` | OK |
| white icky thing | 21 | DL1,DL2,DL3 | `abfp_slime_jelly` | `icky` | OK |
| white jelly | 41 | DL2 | `abfp_slime_jelly` | `jelly` | OK |
| white worm mass | 26 | DL1,DL2,DL3 | `abfp_worm_mass` | `worm mass` | OK |
| wild cat | 51 | DL1,DL2,DL3,DL5,DL6,DL7 | `cc0_house_cat` | `wild cat` | OK |
| wild dog | 29 | DL1,DL2,DL3 | `cc0_town_dog` | `dog` | OK |
| witch | 156 | DL3 | `kaykit_mage` | `witch` | OK |
| wood spider | 105 | DL7 | `cc0_spider` | `spider` | OK |
| Wormtongue, Agent of Saruman | 116 | DL7 | `kaykit_rogue` | `agent` | OK |
| yellow jelly | 61 | DL3,DL5,DL6,DL7 | `abfp_slime_jelly` | `jelly` | OK |
| yellow mold | 64 | DL3,DL6,DL8 | `abfp_mold` | `mold` | OK |
| yellow mushroom patch | 40 | DL2,DL5,DL6 | `abfp_mushroom_patch` | `mushroom patch` | OK |
| yellow worm mass | 66 | DL4,DL6 | `abfp_worm_mass` | `worm mass` | OK |

## 5. Encountered Items Visual Resolution (536 unique, 0 default fallbacks)

### Item Visual Coverage by Angband Category (TVAL)

| Angband Category | Unique Items | Default Fallbacks | Resolved Meshes | Sample Item |
|------------------|-------------:|------------------:|-----------------|-------------|
| `TV_AMULET (20)` | 10 | 0 | `abfp_amulet` | 2 Amulets of Resist Acid {unseen} |
| `TV_ARROW (3)` | 5 | 0 | `kk_arrows` | 10 Arrows (1d4) (+5,+4) |
| `TV_BOLT (4)` | 5 | 0 | `abfp_bolts` | 20 Bolts of Wounding (1d5) (+11,+8) |
| `TV_BOOTS (10)` | 23 | 0 | `abfp_boots` | 11 Pairs of Leather Sandals [1,+1] |
| `TV_BOW (5)` | 13 | 0 | `abfp_bow`, `abfp_crossbow`, `abfp_sling` | 2 Long Bows (x3) (+0,+0) |
| `TV_CHEST (1)` | 1 | 0 | `kk_chest_gold` | a Small wooden chest (poison needle) |
| `TV_CLOAK (15)` | 5 | 0 | `abfp_cloak` | 40 Cloaks [1,+0] |
| `TV_DIGGING (6)` | 6 | 0 | `abfp_pickaxe` | 40 Picks (1d3) (+0,+0) |
| `TV_FLASK (27)` | 2 | 0 | `kk_potion_brown` | 2 Flasks of oil |
| `TV_FOOD (28)` | 10 | 0 | `abfp_bottle_drink`, `abfp_slime_mold`, `kk_food_ration` | 10 Pints of Fine Wine |
| `TV_GLOVES (11)` | 8 | 0 | `abfp_gloves` | 14 Sets of Gauntlets [3,+0] |
| `TV_GOLD (35)` | 4 | 0 | `abfp_gems`, `kk_gold_coins` | 210 gold pieces worth of silver |
| `TV_HAFTED (7)` | 17 | 0 | `abfp_flail`, `abfp_mace`, `abfp_whip`, `kk_staff` | 8 Whips (1d3) (+0,+0) |
| `TV_HARD_ARMOR (17)` | 7 | 0 | `abfp_plate_armor` | 2 Chain Mails (-2) [32,+0] |
| `TV_HELM (12)` | 14 | 0 | `abfp_helm` | 12 Metal Caps [3,+0] |
| `TV_LIGHT (19)` | 6 | 0 | `Lantern_01`, `abfp_torch_hand` | 2 Wooden Torches (5000 turns) |
| `TV_MAGIC_BOOK (30)` | 4 | 0 | `kk_spellbook` | 40 Books of Magic Spells [Attacks and Knowledge] |
| `TV_MUSHROOM (29)` | 12 | 0 | `abfp_item_mushroom` | 2 Mushrooms of Stoneskin {unseen} |
| `TV_NATURE_BOOK (32)` | 3 | 0 | `kk_spellbook` | 40 Books of Nature Magics [Gifts of Nature] |
| `TV_POLEARM (8)` | 40 | 0 | `abfp_spear`, `kk_axe` | 2 Beaked Axes (2d6) (+0,+0) |
| `TV_POTION (26)` | 70 | 0 | `kk_potion_green` | 14 Potions of Boldness {unseen} |
| `TV_PRAYER_BOOK (31)` | 4 | 0 | `kk_spellbook` | 40 Holy Books of Prayers [Cleansing Power] |
| `TV_RING (21)` | 20 | 0 | `abfp_ring` | 2 Rings of Open Wounds {unseen} |
| `TV_ROD (24)` | 2 | 0 | `abfp_rod` | a Rod of Light {unseen} |
| `TV_SCROLL (25)` | 68 | 0 | `abfp_scroll` | 10 Scrolls of Teleportation {unseen} |
| `TV_SHADOW_BOOK (33)` | 4 | 0 | `kk_spellbook` | 40 Necromantic Tomes [Dark Rituals] |
| `TV_SHIELD (14)` | 23 | 0 | `kk_shield` | 13 Wicker Shields [2,+0] |
| `TV_SHOT (2)` | 9 | 0 | `abfp_shot_pouch` | 10 Iron Shots (1d4) (+5,+3) |
| `TV_SOFT_ARMOR (16)` | 32 | 0 | `abfp_leather_armor`, `abfp_robe` | 11 Robes [2,+2] |
| `TV_STAFF (22)` | 20 | 0 | `kk_staff` | 2 Dogwood Staves |
| `TV_SWORD (9)` | 61 | 0 | `antique_estoc`, `kk_dagger` | 2 Rapiers (1d6) (+0,+0) |
| `TV_WAND (23)` | 28 | 0 | `kk_wand` | 2 Wands of Confuse Monster (9 charges) {unseen} |

## 6. First-Person ViewModel Coverage

| ViewModel Archetype | Sightings | Sample Items |
|---------------------|----------:|--------------|
| `AXE` | 18 | a Beaked Axe (2d6) (+1,+1), a Battle Axe (2d8) (+2,+1), 2 Beaked Axes (2d6) (+0,+0) |
| `BOW` | 9896 | a Short Bow of Power (x2) (+9,+15), a Short Bow (x2) (+0,+0), 2 Long Bows (x3) (+0,+0) |
| `CROSSBOW` | 6 | a Light Crossbow (x3) (+0,+0) |
| `DAGGER` | 30817 | a Dagger (1d4) (+0,+0), a Dagger (1d4), a Dagger (1d4) (+5,+5) |
| `LIGHT_LANTERN_DEFAULT` | 3973 | 3 Lanterns (7500 turns), a Lantern (7500 turns), a Lantern (7499 turns) |
| `LIGHT_TORCH` | 54653 | a Wooden Torch (5000 turns), 2 Wooden Torches (5000 turns), a Wooden Torch (4999 turns) |
| `MACE` | 11031 | a Whip (1d3) (+3,+5), 8 Whips (1d3) (+0,+0), a Whip (1d3) (+2,+3) |
| `PICKAXE` | 2946 | 40 Shovels (1d2) (+0,+0), 40 Picks (1d3) (+0,+0), a Shovel (1d2) |
| `SLING` | 880 | a Sling (x2) (+0,+0), a Sling (x2), a Sling (x2) (+3,+3) |
| `SPEAR` | 9521 | a Spear (1d6) (+2,+4), a Trident (1d10) (+4,+2), a Trident (1d10) (+0,+0) |
| `STAFF` | 1 | a Quarterstaff (1d9) (+0,+0) |
| `SWORD_DEFAULT` | 2370 | a Rapier (1d6) (+2,+5), a Broad Sword (2d5) (+0,+0), a Bastard Sword (3d4) (+5,+4) |

## 7. Full Angband 4.2.6 DL 0–10 Gamedata Visual Cross-Check

Audited all `156` monsters and `152` objects defined for `DL 0..10` in Angband 4.2.6 `lib/gamedata/` (including species that did not spawn in this RNG seed):

- **Default-Graphics Monster Fallbacks:** None (0)
- **Default-Graphics Object Fallbacks:** None (0)
