# Angband: First Person — Automated Playtest & Graphics Anomaly Report

- **Generated (UTC):** `2026-12-01T00:44:24.758838+00:00`
- **Playthrough Runs (3):** `TestBot1` (Dwarf Warrior, DL6, Lv7), `TestBot2` (Elf Ranger, DL6, Lv7), `TestBot3_4` (High-Elf Mage, DL3, Lv2)
- **Depths Reached:** `DL 0` -> **`DL 6`** (Target: `DL 6`, Explored Target Depth: `False`)
- **Run Stats:** `6289` commands in `44.57s` | `122` monsters slain | `4` deaths | `41` town shops visited | `27` saves verified
- **Host Latency:** avg `2.91 ms`, p95 `3.79 ms`, max `43.32 ms`
- **Visual Coverage:** `65` unique creatures (`0` default-graphics fallbacks), `257` unique item kinds/stacks (`0` default-graphics fallbacks)
- **Total Unique Findings:** **22** (HIGH: **3**, MEDIUM: **13**, LOW: **6**)

## 1. Level-by-Level Playthrough Summary

| Depth | Turns | Tiles Visited | Known Tiles | Down Stairs | Monsters Seen | Items Seen | Hero Lv | End HP | Gold |
|------:|------:|--------------:|------------:|------------:|--------------:|-----------:|--------:|-------:|-----:|
| DL 0 (Town) | 222 | 188 | 3831 | 3 | 8 | 0 | 1 | 10/10 | 212 |
| DL 1 (50ft) | 957 | 572 | 9236 | 3 | 11 | 12 | 2 | 18/20 | 512 |
| DL 2 (100ft) | 1088 | 816 | 12206 | 2 | 14 | 16 | 4 | 2/20 | 799 |
| DL 3 (150ft) | 1523 | 1002 | 10775 | 2 | 18 | 21 | 5 | 45/45 | 619 |
| DL 4 (200ft) | 810 | 573 | 8191 | 2 | 8 | 10 | 6 | 45/45 | 944 |
| DL 5 (250ft) | 396 | 277 | 6366 | 2 | 10 | 17 | 7 | 50/50 | 1114 |
| DL 6 (300ft) | 315 | 200 | 3315 | 2 | 11 | 7 | 7 | 52/52 | 1114 |

## 2. Graphics Anomalies & Default-Graphics Findings (18)

### MEDIUM (12)

- **[TOWN_TERRAIN_UNSET_VEIN_SLOT] Mineral vein encountered in Town where TownTerrain.VeinWallVariants is unset** *(seen 23363x across DL0)* — TownTerrain only sets FloorVariants and WallVariants; veins in DL0 fall back to FallbackVeinMat cube. Examples: `Vein at (22,1) DL0; Vein at (24,1) DL0; Vein at (25,1) DL0`.
- **[DEFAULT_CUBE_SHOP_FACADE] Town shop entrances render as plain BasicShapes/Cube wood blocks** *(seen 2079x across DL0)* — import-assets-to-unreal.py sets town_terrain.shop_facade with Mesh=None and MaterialOverride=M_DungeonDoor_Wood, causing ABFPDungeonActor to draw plain scaled /Engine/BasicShapes/Cube blocks with no storefront mesh or shop signage. Examples: `Shop at (26,3) DL0; Shop at (26,10) DL0; Shop at (25,13) DL0`.
- **[DEFAULT_PRIMITIVE_PROJECTILE] Ranged/spell VFX uses default primitive mesh: physical missile (BasicShapes/Cube)** *(seen 42x across DL1, DL2, DL3, DL5, DL6)* — ABFPDungeonActor::SpawnProjectileEffect renders physical missiles with FallbackCubeMesh and spells/explosions with FallbackSphereMesh using /Engine/BasicShapes/BasicShapeMaterial. Examples: `val=0 (158,46)->(155,46) DL1; val=0 (93,5)->(99,2) DL2; val=0 (93,5)->(98,2) DL2`.
- **[COARSE_ITEM_VISUAL_PROXY] Crossbow bolts render using arrow quiver mesh (kk_arrows)** *(seen 8x across DL0)* — Item '40 Bolts (1d5) (+0,+0)' (TV_BOLT) fell through to blanket category mesh 'kk_arrows' (match_tier=blanket_tval) instead of a subtype-specific mesh. Examples: `40 Bolts (1d5) (+0,+0) [shop, DL0]; 40 Bolts (1d5) (+4,+1) [shop, DL0]`.
- **[COARSE_ITEM_VISUAL_PROXY] Robe/rags render using leather armor tunic mesh (abfp_leather_armor)** *(seen 6x across DL0)* — Item '23 Robes [2,+0]' (TV_SOFT_ARMOR) fell through to blanket category mesh 'abfp_leather_armor' (match_tier=blanket_tval) instead of a subtype-specific mesh. Examples: `23 Robes [2,+0] [shop, DL0]; 12 Robes [2,+0] [shop, DL0]; 5 Robes [2,+0] [shop, DL0]`.
- **[CREATURE_KEYWORD_COLLISION] Monster 'kobold shaman' rendered as human 'kaykit_mage' (via 'shaman') instead of 'quaternius_orc' (via 'kobold')** *(seen 5x across DL3)* — In assets/manifest.json, 'kaykit_mage' appears before 'quaternius_orc', so FindCreatureVisual matches role keyword 'shaman' first and renders a non-human monster using a human humanoid mesh. Examples: `kobold shaman -> kaykit_mage vs quaternius_orc (DL3)`.
- **[COARSE_ITEM_VISUAL_PROXY] Sling renders using longbow mesh (abfp_bow)** *(seen 4x across DL0)* — Item 'a Sling (x2) (+0,+0)' (TV_BOW) fell through to blanket category mesh 'abfp_bow' (match_tier=blanket_tval) instead of a subtype-specific mesh. Examples: `a Sling (x2) (+0,+0) [shop, DL0]; a Sling (x2) (+4,+6) [shop, DL0]`.
- **[COARSE_ITEM_VISUAL_PROXY] Drinkable ale/wine renders using food ration mesh (kk_food_ration)** *(seen 2x across DL0)* — Item '36 Pints of Fine Wine' (TV_FOOD) fell through to blanket category mesh 'kk_food_ration' (match_tier=blanket_tval) instead of a subtype-specific mesh. Examples: `36 Pints of Fine Wine [shop, DL0]; 3 Pints of Fine Wine [shop, DL0]`.
- **[COARSE_ITEM_VISUAL_PROXY] Slime mold renders using bread/ration mesh (kk_food_ration)** *(seen 2x across DL0)* — Item '4 Slime Molds' (TV_FOOD) fell through to blanket category mesh 'kk_food_ration' (match_tier=blanket_tval) instead of a subtype-specific mesh. Examples: `4 Slime Molds [shop, DL0]; 10 Slime Molds [shop, DL0]`.
- **[COARSE_ITEM_VISUAL_PROXY] Whip renders using spiked mace mesh (abfp_mace)** *(seen 2x across DL0)* — Item '13 Whips (1d3) (+0,+0)' (TV_HAFTED) fell through to blanket category mesh 'abfp_mace' (match_tier=blanket_tval) instead of a subtype-specific mesh. Examples: `13 Whips (1d3) (+0,+0) [shop, DL0]; a Whip (1d3) (+3,+2) [shop, DL0]`.
- **[COARSE_ITEM_VISUAL_PROXY] Crossbow renders using longbow mesh (abfp_bow)** *(seen 1x across DL0)* — Item 'a Light Crossbow (x3) (+0,+0)' (TV_BOW) fell through to blanket category mesh 'abfp_bow' (match_tier=blanket_tval) instead of a subtype-specific mesh. Examples: `a Light Crossbow (x3) (+0,+0) [shop, DL0]`.
- **[COARSE_ITEM_VISUAL_PROXY] Precious gems render using gold coins mesh (kk_gold_coins)** *(seen 1x across DL2)* — Item '500 gold pieces worth of garnets' (TV_GOLD) fell through to blanket category mesh 'kk_gold_coins' (match_tier=blanket_tval) instead of a subtype-specific mesh. Examples: `500 gold pieces worth of garnets [floor, DL2]`.

### LOW (6)

- **[PRIMITIVE_SPHERE_TORCH_FLAME] Dungeon room wall torch flames use /Engine/BasicShapes/Sphere** *(seen 119945x across DL1, DL2, DL3, DL4, DL5, DL6)* — ABFPDungeonActor renders TorchFlames on FallbackSphereMesh (stretched emissive sphere) rather than a sculpted flame mesh or Niagara particle emitter.
- **[NO_RANGED_VIEWMODEL] Equipped ranged launcher has no first-person bow/sling/crossbow viewmodel** *(seen 2467x across DL0, DL1, DL2, DL3, DL4, DL5, DL6)* — ABFPFirstPersonPawn::UpdateEquippedViewModels only renders melee weapon (wielding) and light source slots; bows/slings/crossbows in the shooting slot have no held viewmodel. Examples: `a Short Bow (x2) (+0,+0)`.
- **[FALLBACK_CUBE_BROKEN_DOOR] Broken doors use fallback BasicShapes/Cube geometry** *(seen 1024x across DL1, DL2, DL3, DL4, DL5)* — door_broken_panel has no dedicated splintered-door mesh in manifest.json (Mesh=None, wood PBR material on BasicShapes/Cube). Examples: `Broken door at (89,17) DL2; Broken door at (89,15) DL2; Broken door at (89,13) DL2`.
- **[FLYING_CREATURE_NOT_HOVERING] Flying/aerial monster 'crow' not in bFloatingSpecies hover list** *(seen 7x across DL1, DL3)* — ABFPCreatureActor::SetCreatureAppearance only enables hover/flight bobbing for eye, beholder, bat, ghost, wraith, phantom, spirit, spectre, phoenix, wyvern, hornet, vortex, raven, eagle, bird; 'crow' will stand grounded instead of hovering. Examples: `crow (DL3); crow (DL1)`.
- **[FLYING_CREATURE_NOT_HOVERING] Flying/aerial monster 'poltergeist' not in bFloatingSpecies hover list** *(seen 5x across DL3, DL5)* — ABFPCreatureActor::SetCreatureAppearance only enables hover/flight bobbing for eye, beholder, bat, ghost, wraith, phantom, spirit, spectre, phoenix, wyvern, hornet, vortex, raven, eagle, bird; 'poltergeist' will stand grounded instead of hovering. Examples: `poltergeist (DL5); poltergeist (DL3)`.
- **[FLYING_CREATURE_NOT_HOVERING] Flying/aerial monster 'white harpy' not in bFloatingSpecies hover list** *(seen 4x across DL2, DL4)* — ABFPCreatureActor::SetCreatureAppearance only enables hover/flight bobbing for eye, beholder, bat, ghost, wraith, phantom, spirit, spectre, phoenix, wyvern, hornet, vortex, raven, eagle, bird; 'white harpy' will stand grounded instead of hovering. Examples: `white harpy (DL2); white harpy (DL4)`.

## 3. Gameplay, Protocol & Stability Issues (4)

- **[HIGH / BLOCKING_TERMINAL_MORE_PROMPT] Angband blocked waiting for terminal '-more-' / keypress on 'ALTER_SOUTH_WEST'** *(seen 2x across DL1)* — OPT(player, auto_more) is false by default, so turns that emit multiple messages or EVENT_INPUT_FLUSH call msg_flush() -> anykey() on the hidden terminal. In WSL run-angband-headless.py this causes ~250ms PTY-poll input stalls; without a PTY auto-dismiss loop it freezes the host completely. Fix: set OPT(player, auto_more) = true in abfp_host when starting/loading a game. Examples: `ALTER_SOUTH_WEST -> msgs=['You failed to pick the lock.', 'You failed to pick the lock.', 'Cancelled.']`.
- **[HIGH / BLOCKING_TERMINAL_MORE_PROMPT] Angband blocked waiting for terminal '-more-' / keypress on 'REST'** *(seen 2x across DL1, DL4)* — OPT(player, auto_more) is false by default, so turns that emit multiple messages or EVENT_INPUT_FLUSH call msg_flush() -> anykey() on the hidden terminal. In WSL run-angband-headless.py this causes ~250ms PTY-poll input stalls; without a PTY auto-dismiss loop it freezes the host completely. Fix: set OPT(player, auto_more) = true in abfp_host when starting/loading a game. Examples: `REST -> msgs=[]`.
- **[HIGH / BLOCKING_TERMINAL_MORE_PROMPT] Angband blocked waiting for terminal '-more-' / keypress on 'ALTER_WEST'** *(seen 1x across DL2)* — OPT(player, auto_more) is false by default, so turns that emit multiple messages or EVENT_INPUT_FLUSH call msg_flush() -> anykey() on the hidden terminal. In WSL run-angband-headless.py this causes ~250ms PTY-poll input stalls; without a PTY auto-dismiss loop it freezes the host completely. Fix: set OPT(player, auto_more) = true in abfp_host when starting/loading a game. Examples: `ALTER_WEST -> msgs=['You failed to pick the lock.', 'You failed to pick the lock.', 'You have picked the lock.']`.
- **[MEDIUM / PLAYTEST_MAX_DEATHS_REACHED] Playtest bot exceeded max deaths (3) at DL2** *(seen 1x across DL2)* — Latest death messages: ["Grip, Farmer Maggot's Dog, bites you.", 'You die.']

## 4. Encountered Creatures Visual Resolution (65)

| Monster | Kind ID | Depths | Resolved Mesh | Matched Keyword | Status |
|---------|--------:|--------|---------------|-----------------|--------|
| acolyte | 38 | DL2,DL6 | `kaykit_mage` | `acolyte` | OK |
| aimless-looking merchant | 12 | DL0 | `kaykit_rogue` | `merchant` | OK |
| apprentice | 39 | DL2,DL3,DL6 | `kaykit_mage` | `apprentice` | OK |
| battle-scarred veteran | 14 | DL0 | `kaykit_knight` | `veteran` | OK |
| black naga | 58 | DL5 | `abfp_cobra` | `naga` | OK |
| blubbering icky thing | 34 | DL1,DL2 | `abfp_slime_jelly` | `icky` | OK |
| blue jelly | 74 | DL4,DL6 | `abfp_slime_jelly` | `jelly` | OK |
| blue ooze | 83 | DL6 | `abfp_slime_jelly` | `ooze` | OK |
| blue worm mass | 77 | DL3 | `abfp_worm_mass` | `worm mass` | OK |
| blue yeek | 46 | DL2,DL3,DL5 | `quaternius_orc` | `yeek` | OK |
| cave lizard | 70 | DL6 | `cc0_reptile_croc` | `lizard` | OK |
| clear icky thing | 22 | DL3 | `abfp_slime_jelly` | `icky` | OK |
| clear worm mass | 67 | DL3 | `abfp_worm_mass` | `worm mass` | OK |
| crow | 52 | DL1,DL3 | `cc0_raven` | `crow` | OK |
| cutpurse | 37 | DL3,DL6 | `kaykit_rogue_hooded` | `cutpurse` | OK |
| Fang, Farmer Maggot's Dog | 48 | DL1,DL2 | `cc0_town_dog` | `dog` | OK |
| Farmer Maggot | 4 | DL0 | `kaykit_rogue` | `maggot` | OK |
| filthy street urchin | 1 | DL0 | `kaykit_rogue_hooded` | `street` | OK |
| fruit bat | 31 | DL1 | `cc0_vampire_bat` | `bat` | OK |
| gallant | 72 | DL5 | `kaykit_knight` | `gallant` | OK |
| giant black ant | 43 | DL5 | `abfp_ant` | `ant` | OK |
| giant brown bat | 97 | DL6 | `cc0_vampire_bat` | `bat` | OK |
| giant green frog | 42 | DL4 | `abfp_frog` | `frog` | OK |
| giant white ant | 63 | DL6 | `abfp_ant` | `ant` | OK |
| giant white centipede | 20 | DL1 | `abfp_centipede` | `centipede` | OK |
| giant white mouse | 23 | DL1,DL2 | `cc0_mouse` | `mouse` | OK |
| giant white rat | 76 | DL4 | `cc0_giant_rat` | `rat` | OK |
| giant yellow centipede | 19 | DL1,DL2 | `abfp_centipede` | `centipede` | OK |
| green naga | 82 | DL3 | `abfp_cobra` | `naga` | OK |
| grey mold | 17 | DL1 | `abfp_mold` | `mold` | OK |
| grey mushroom patch | 18 | DL1 | `abfp_mushroom_patch` | `mushroom patch` | OK |
| Grip, Farmer Maggot's Dog | 47 | DL2,DL5 | `cc0_town_dog` | `dog` | OK |
| kobold | 32 | DL2,DL3,DL4 | `quaternius_orc` | `kobold` | OK |
| kobold shaman | 69 | DL3 | `kaykit_mage` | `shaman` | OK |
| large grey snake | 78 | DL4 | `abfp_cobra` | `snake` | OK |
| large white snake | 24 | DL1 | `abfp_cobra` | `snake` | OK |
| mangy-looking leper | 9 | DL0 | `kaykit_rogue` | `leper` | OK |
| mean-looking mercenary | 13 | DL0 | `kaykit_knight` | `mercenary` | OK |
| metallic green centipede | 35 | DL4 | `abfp_centipede` | `centipede` | OK |
| pitiful-looking beggar | 8 | DL0 | `kaykit_rogue` | `beggar` | OK |
| poltergeist | 55 | DL3,DL5 | `kaykit_skeleton_rogue` | `poltergeist` | OK |
| radiation eye | 68 | DL3,DL6 | `abfp_floating_eye` | `eye` | OK |
| red worm mass | 90 | DL3 | `abfp_worm_mass` | `worm mass` | OK |
| rock lizard | 28 | DL1,DL3,DL4 | `cc0_reptile_croc` | `lizard` | OK |
| rot jelly | 94 | DL6 | `abfp_slime_jelly` | `jelly` | OK |
| salamander | 44 | DL3 | `cc0_reptile_croc` | `salamander` | OK |
| scout | 71 | DL5 | `kaykit_rogue` | `scout` | OK |
| scrawny cat | 2 | DL0 | `cc0_house_cat` | `scrawny cat` | OK |
| scruffy little dog | 3 | DL0 | `cc0_town_dog` | `little dog` | OK |
| shrieker mushroom patch | 33 | DL2 | `abfp_mushroom_patch` | `mushroom patch` | OK |
| singing, happy drunk | 11 | DL0 | `kaykit_rogue` | `drunk` | OK |
| small kobold | 25 | DL2,DL3 | `quaternius_orc` | `kobold` | OK |
| Sméagol | 53 | DL3 | `kaykit_rogue` | `sméagol` | OK |
| soldier | 36 | DL5 | `kaykit_knight` | `soldier` | OK |
| soldier ant | 30 | DL1,DL3 | `abfp_ant` | `soldier ant` | OK |
| squint-eyed rogue | 10 | DL0 | `kaykit_rogue_hooded` | `rogue` | OK |
| tamer | 73 | DL5 | `kaykit_rogue` | `tamer` | OK |
| village idiot | 7 | DL0 | `kaykit_rogue` | `idiot` | OK |
| white harpy | 45 | DL2,DL4 | `cc0_vampire_bat` | `harpy` | OK |
| white jelly | 41 | DL2,DL3,DL5 | `abfp_slime_jelly` | `jelly` | OK |
| white worm mass | 26 | DL2 | `abfp_worm_mass` | `worm mass` | OK |
| wild cat | 51 | DL2 | `cc0_house_cat` | `wild cat` | OK |
| wild dog | 29 | DL1,DL2,DL6 | `cc0_town_dog` | `dog` | OK |
| yellow jelly | 61 | DL3 | `abfp_slime_jelly` | `jelly` | OK |
| yellow mushroom patch | 40 | DL2,DL3 | `abfp_mushroom_patch` | `mushroom patch` | OK |

## 5. Encountered Items Visual Resolution (257 unique, 0 default fallbacks)

### Item Visual Coverage by Angband Category (TVAL)

| Angband Category | Unique Items | Default Fallbacks | Resolved Meshes | Sample Item |
|------------------|-------------:|------------------:|-----------------|-------------|
| `TV_AMULET (20)` | 4 | 0 | `abfp_amulet` | 2 Amulets of Resist Acid {unseen} |
| `TV_ARROW (3)` | 4 | 0 | `kk_arrows` | 22 Arrows (1d4) |
| `TV_BOLT (4)` | 2 | 0 | `kk_arrows` | 40 Bolts (1d5) (+0,+0) |
| `TV_BOOTS (10)` | 11 | 0 | `abfp_boots` | 12 Pairs of Leather Boots [2,+0] |
| `TV_BOW (5)` | 6 | 0 | `abfp_bow` | a Light Crossbow (x3) (+0,+0) |
| `TV_CLOAK (15)` | 1 | 0 | `abfp_cloak` | 40 Cloaks [1,+0] |
| `TV_DIGGING (6)` | 2 | 0 | `abfp_pickaxe` | 40 Picks (1d3) (+0,+0) |
| `TV_FLASK (27)` | 1 | 0 | `kk_potion_brown` | 40 Flasks of oil |
| `TV_FOOD (28)` | 9 | 0 | `kk_food_ration` | 13 Flasks of Whisky |
| `TV_GLOVES (11)` | 4 | 0 | `abfp_gloves` | 14 Sets of Leather Gloves [1,+0] |
| `TV_GOLD (35)` | 2 | 0 | `kk_gold_coins` | 130 gold pieces worth of copper |
| `TV_HAFTED (7)` | 3 | 0 | `abfp_mace` | 13 Whips (1d3) (+0,+0) |
| `TV_HARD_ARMOR (17)` | 2 | 0 | `abfp_plate_armor` | Chain Mail (-2) [32,+0] |
| `TV_HELM (12)` | 11 | 0 | `abfp_helm` | 10 Metal Caps [3,+1] |
| `TV_LIGHT (19)` | 3 | 0 | `Lantern_01`, `abfp_torch_hand` | 2 Wooden Torches (5000 turns) |
| `TV_MAGIC_BOOK (30)` | 4 | 0 | `kk_spellbook` | 40 Books of Magic Spells [Attacks and Knowledge] |
| `TV_MUSHROOM (29)` | 4 | 0 | `abfp_item_mushroom` | 2 Mushrooms of Stoneskin {unseen} |
| `TV_NATURE_BOOK (32)` | 4 | 0 | `kk_spellbook` | 40 Books of Nature Magics [Gifts of Nature] |
| `TV_POLEARM (8)` | 19 | 0 | `abfp_spear`, `kk_axe` | 2 Lucerne Hammers (2d5) (+0,+0) |
| `TV_POTION (26)` | 39 | 0 | `kk_potion_green` | 13 Potions of True Seeing {unseen} |
| `TV_PRAYER_BOOK (31)` | 2 | 0 | `kk_spellbook` | 40 Holy Books of Prayers [Cleansing Power] |
| `TV_RING (21)` | 9 | 0 | `abfp_ring` | 2 Rings of Feather Falling {unseen} |
| `TV_ROD (24)` | 2 | 0 | `abfp_rod` | a Rod of Curing {unseen} |
| `TV_SCROLL (25)` | 30 | 0 | `abfp_scroll` | 12 Scrolls of Teleportation {unseen} |
| `TV_SHADOW_BOOK (33)` | 3 | 0 | `kk_spellbook` | 40 Necromantic Tomes [Dark Rituals] |
| `TV_SHIELD (14)` | 9 | 0 | `kk_shield` | 12 Wicker Shields [2,+0] |
| `TV_SHOT (2)` | 5 | 0 | `abfp_shot_pouch` | 10 Iron Shots (1d4) (+4,+5) |
| `TV_SOFT_ARMOR (16)` | 10 | 0 | `abfp_leather_armor` | 23 Robes [2,+0] |
| `TV_STAFF (22)` | 13 | 0 | `kk_staff` | 2 Staves of Detect Evil (38 charges) {unseen} |
| `TV_SWORD (9)` | 24 | 0 | `antique_estoc`, `kk_dagger` | 2 Broad Swords (2d5) (+0,+0) |
| `TV_WAND (23)` | 15 | 0 | `kk_wand` | 2 Wands of Confuse Monster (14 charges) {unseen} |

## 6. First-Person ViewModel Coverage

| ViewModel Archetype | Sightings | Sample Items |
|---------------------|----------:|--------------|
| `AXE` | 8 | a Battle Axe (2d8) (+4,+4), a Beaked Axe of Slay Dragon (2d6) (+4,+8) {??}, a Beaked Axe (2d6) (+0,+0) |
| `DAGGER` | 4696 | a Dagger (1d4) (+0,+0), a Main Gauche (1d5) (+0,+0) |
| `LIGHT_LANTERN_DEFAULT` | 3 | a Lantern (7500 turns) |
| `LIGHT_TORCH` | 12552 | a Wooden Torch (5000 turns), 2 Wooden Torches (5000 turns), 40 Wooden Torches (5000 turns) |
| `MACE` | 7 | a Lucerne Hammer of Slay Dragon (2d5) (+3,+2) {??}, 2 Lucerne Hammers (2d5) (+0,+0), 13 Whips (1d3) (+0,+0) |
| `PICKAXE` | 14 | 40 Shovels (1d2) (+0,+0), 40 Picks (1d3) (+0,+0) |
| `SPEAR` | 8 | an Awl-Pike (1d8) (+0,+0), a Lance (2d8) (+5,+5), a Spear (1d6) (+6,+2) |
| `SWORD_DEFAULT` | 1936 | a Short Sword (1d7) (+4,+2), a Cutlass (1d8) (+0,+0), a Long Sword (2d5) (+0,+0) |

## 7. Full Angband 4.2.6 DL 0–6 Gamedata Visual Cross-Check

Audited all `102` monsters and `99` objects defined for `DL 0..6` in Angband 4.2.6 `lib/gamedata/` (including species that did not spawn in this RNG seed):

- **Default-Graphics Monster Fallbacks (1):**
  - `DL6` **rattlesnake** -> `Default_kaykit_rogue_hooded` *(not spawned in this seed)*
- **Monster Keyword-Order Collisions (2):**
  - `DL3` **kobold shaman** -> matched `kaykit_mage ('shaman')` instead of `quaternius_orc ('kobold')` *(encountered live)*
  - `DL4` **kobold archer** -> matched `kaykit_rogue ('archer')` instead of `quaternius_orc ('kobold')` *(not spawned in this seed)*
- **Default-Graphics Object Fallbacks:** None (0)
