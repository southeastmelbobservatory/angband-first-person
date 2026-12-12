# Angband: First Person — Automated Playtest & Graphics Anomaly Report

- **Generated (UTC):** `2026-12-12T01:41:32.151297+00:00`
- **Hero:** `TestBot` (Dwarf Warrior), Final Level `50`, HP `762/762`, Gold `1025650`
- **Depths Reached:** `DL 0` -> **`DL 100`** (Target: `DL 100`, Explored Target Depth: `True`)
- **Run Stats:** `5875` commands in `29.97s` | `397` monsters slain | `0` deaths | `7` town shops visited | `6` saves verified
- **Host Latency:** avg `3.1 ms`, p95 `5.33 ms`, max `24.46 ms`
- **Visual Coverage:** `401` unique creatures (`0` default-graphics fallbacks), `267` unique item kinds/stacks (`0` default-graphics fallbacks)
- **Total Unique Findings:** **0** (None)

## 1. Level-by-Level Playthrough Summary

| Depth | Turns | Tiles Visited | Known Tiles | Down Stairs | Monsters Seen | Items Seen | Hero Lv | End HP | Gold |
|------:|------:|--------------:|------------:|------------:|--------------:|-----------:|--------:|-------:|-----:|
| DL 0 (Town) | 81 | 70 | 1471 | 1 | 2 | 0 | 1 | 21/21 | 35 |
| DL 1 (50ft) | 49 | 40 | 1071 | 1 | 1 | 0 | 50 | 862/862 | 1000000 |
| DL 2 (100ft) | 41 | 40 | 1158 | 0 | 1 | 1 | 50 | 862/862 | 1000000 |
| DL 3 (150ft) | 75 | 45 | 1191 | 1 | 3 | 0 | 50 | 862/862 | 1000000 |
| DL 4 (200ft) | 61 | 40 | 1092 | 0 | 2 | 2 | 50 | 862/862 | 1000180 |
| DL 5 (250ft) | 45 | 40 | 1326 | 0 | 3 | 6 | 50 | 862/862 | 1000270 |
| DL 6 (300ft) | 53 | 40 | 1111 | 0 | 2 | 1 | 50 | 862/862 | 1000270 |
| DL 7 (350ft) | 42 | 40 | 1229 | 1 | 2 | 2 | 50 | 862/862 | 1000270 |
| DL 8 (400ft) | 76 | 40 | 1092 | 0 | 4 | 2 | 50 | 862/862 | 1000270 |
| DL 9 (450ft) | 42 | 40 | 897 | 0 | 1 | 1 | 50 | 862/862 | 1000270 |
| DL 10 (500ft) | 42 | 40 | 1260 | 0 | 3 | 0 | 50 | 862/862 | 1000270 |
| DL 11 (550ft) | 45 | 40 | 1036 | 1 | 1 | 0 | 50 | 862/862 | 1000270 |
| DL 12 (600ft) | 40 | 40 | 1039 | 0 | 2 | 0 | 50 | 862/862 | 1000270 |
| DL 13 (650ft) | 40 | 40 | 1028 | 0 | 0 | 0 | 50 | 862/862 | 1000270 |
| DL 14 (700ft) | 52 | 40 | 1156 | 0 | 2 | 1 | 50 | 862/862 | 1000450 |
| DL 15 (750ft) | 53 | 40 | 1264 | 0 | 0 | 5 | 50 | 862/862 | 1000675 |
| DL 16 (800ft) | 53 | 41 | 1149 | 1 | 10 | 1 | 50 | 862/862 | 1000855 |
| DL 17 (850ft) | 60 | 39 | 1239 | 0 | 5 | 0 | 50 | 862/862 | 1000855 |
| DL 18 (900ft) | 41 | 40 | 1209 | 0 | 10 | 0 | 50 | 862/862 | 1000855 |
| DL 19 (950ft) | 43 | 40 | 1059 | 0 | 3 | 0 | 50 | 862/862 | 1000855 |
| DL 20 (1000ft) | 46 | 40 | 1060 | 0 | 1 | 0 | 50 | 862/862 | 1000855 |
| DL 21 (1050ft) | 50 | 40 | 1264 | 0 | 2 | 0 | 50 | 862/862 | 1000855 |
| DL 22 (1100ft) | 50 | 42 | 1048 | 1 | 0 | 3 | 50 | 862/862 | 1000855 |
| DL 23 (1150ft) | 41 | 40 | 1236 | 0 | 5 | 0 | 50 | 862/862 | 1000855 |
| DL 24 (1200ft) | 42 | 40 | 876 | 0 | 4 | 1 | 50 | 862/862 | 1000855 |
| DL 25 (1250ft) | 72 | 40 | 1164 | 1 | 0 | 0 | 50 | 862/862 | 1000855 |
| DL 26 (1300ft) | 40 | 40 | 800 | 0 | 4 | 0 | 50 | 862/862 | 1000855 |
| DL 27 (1350ft) | 48 | 40 | 959 | 0 | 6 | 3 | 50 | 862/862 | 1000855 |
| DL 28 (1400ft) | 42 | 40 | 1008 | 0 | 0 | 1 | 50 | 862/862 | 1001190 |
| DL 29 (1450ft) | 60 | 40 | 1116 | 1 | 1 | 2 | 50 | 862/862 | 1001645 |
| DL 30 (1500ft) | 46 | 40 | 1280 | 0 | 4 | 2 | 50 | 862/862 | 1001645 |
| DL 31 (1550ft) | 67 | 40 | 1144 | 0 | 4 | 6 | 50 | 862/862 | 1001645 |
| DL 32 (1600ft) | 41 | 40 | 966 | 0 | 5 | 0 | 50 | 862/862 | 1001645 |
| DL 33 (1650ft) | 47 | 40 | 1260 | 1 | 8 | 0 | 50 | 862/862 | 1001645 |
| DL 34 (1700ft) | 44 | 40 | 1227 | 0 | 4 | 3 | 50 | 862/862 | 1001645 |
| DL 35 (1750ft) | 15 | 2 | 462 | 0 | 6 | 2 | 50 | 862/862 | 1001645 |
| DL 36 (1800ft) | 40 | 40 | 1139 | 0 | 16 | 0 | 50 | 862/862 | 1001645 |
| DL 37 (1850ft) | 52 | 40 | 1203 | 0 | 6 | 9 | 50 | 862/862 | 1001645 |
| DL 38 (1900ft) | 66 | 40 | 993 | 0 | 7 | 7 | 50 | 862/862 | 1002080 |
| DL 39 (1950ft) | 51 | 40 | 1868 | 1 | 70 | 5 | 50 | 862/862 | 1002410 |
| DL 40 (2000ft) | 41 | 40 | 1201 | 0 | 1 | 2 | 50 | 862/862 | 1002410 |
| DL 41 (2050ft) | 57 | 40 | 1231 | 1 | 5 | 0 | 50 | 862/862 | 1002410 |
| DL 42 (2100ft) | 38 | 18 | 798 | 0 | 9 | 1 | 50 | 862/862 | 1002410 |
| DL 43 (2150ft) | 21 | 3 | 503 | 0 | 12 | 3 | 50 | 862/862 | 1002680 |
| DL 44 (2200ft) | 57 | 31 | 835 | 0 | 13 | 2 | 50 | 862/862 | 1002885 |
| DL 45 (2250ft) | 73 | 40 | 1056 | 1 | 8 | 0 | 50 | 862/862 | 1002885 |
| DL 46 (2300ft) | 17 | 6 | 554 | 0 | 2 | 0 | 50 | 862/862 | 1002885 |
| DL 47 (2350ft) | 40 | 40 | 1079 | 0 | 1 | 0 | 50 | 862/862 | 1002885 |
| DL 48 (2400ft) | 42 | 40 | 1149 | 0 | 0 | 0 | 50 | 862/862 | 1002885 |
| DL 49 (2450ft) | 54 | 39 | 1339 | 0 | 5 | 4 | 50 | 862/862 | 1002885 |
| DL 50 (2500ft) | 77 | 41 | 955 | 1 | 9 | 6 | 50 | 862/862 | 1003050 |
| DL 51 (2550ft) | 63 | 40 | 1014 | 0 | 13 | 16 | 50 | 862/862 | 1004385 |
| DL 52 (2600ft) | 62 | 5 | 525 | 0 | 8 | 3 | 50 | 862/862 | 1004385 |
| DL 53 (2650ft) | 54 | 40 | 1135 | 0 | 5 | 2 | 50 | 862/862 | 1004385 |
| DL 54 (2700ft) | 94 | 15 | 735 | 0 | 4 | 4 | 50 | 862/862 | 1004875 |
| DL 55 (2750ft) | 49 | 40 | 1022 | 0 | 4 | 3 | 50 | 862/862 | 1004875 |
| DL 56 (2800ft) | 72 | 40 | 1109 | 1 | 1 | 0 | 50 | 862/862 | 1004875 |
| DL 57 (2850ft) | 66 | 41 | 1164 | 1 | 9 | 1 | 50 | 862/862 | 1005240 |
| DL 58 (2900ft) | 87 | 40 | 1200 | 1 | 4 | 1 | 50 | 862/862 | 1005240 |
| DL 59 (2950ft) | 57 | 11 | 651 | 0 | 4 | 13 | 50 | 862/862 | 1007350 |
| DL 60 (3000ft) | 69 | 11 | 633 | 0 | 16 | 7 | 50 | 862/862 | 1008780 |
| DL 61 (3050ft) | 43 | 40 | 1053 | 0 | 2 | 0 | 50 | 862/862 | 1008780 |
| DL 62 (3100ft) | 44 | 40 | 1260 | 0 | 2 | 2 | 50 | 862/862 | 1008780 |
| DL 63 (3150ft) | 59 | 33 | 1133 | 0 | 5 | 3 | 50 | 862/862 | 1008780 |
| DL 64 (3200ft) | 45 | 29 | 1012 | 0 | 15 | 1 | 50 | 862/862 | 1008780 |
| DL 65 (3250ft) | 46 | 40 | 1680 | 0 | 30 | 1 | 50 | 862/862 | 1009255 |
| DL 66 (3300ft) | 95 | 18 | 1404 | 0 | 41 | 14 | 50 | 862/862 | 1014710 |
| DL 67 (3350ft) | 64 | 33 | 1102 | 0 | 38 | 8 | 50 | 862/862 | 1015500 |
| DL 68 (3400ft) | 29 | 13 | 613 | 0 | 16 | 0 | 50 | 862/862 | 1015500 |
| DL 69 (3450ft) | 95 | 29 | 1029 | 0 | 12 | 5 | 50 | 862/862 | 1015500 |
| DL 70 (3500ft) | 89 | 21 | 889 | 0 | 19 | 3 | 50 | 662/662 | 1015500 |
| DL 71 (3550ft) | 62 | 40 | 1124 | 0 | 4 | 2 | 50 | 862/862 | 1016400 |
| DL 72 (3600ft) | 43 | 12 | 672 | 0 | 6 | 12 | 50 | 862/862 | 1016400 |
| DL 73 (3650ft) | 52 | 40 | 1067 | 0 | 3 | 1 | 50 | 862/862 | 1016400 |
| DL 74 (3700ft) | 58 | 35 | 1215 | 0 | 10 | 11 | 50 | 862/862 | 1018655 |
| DL 75 (3750ft) | 96 | 6 | 567 | 0 | 18 | 6 | 50 | 862/862 | 1018655 |
| DL 76 (3800ft) | 50 | 40 | 1099 | 0 | 1 | 3 | 50 | 862/862 | 1018655 |
| DL 77 (3850ft) | 66 | 40 | 917 | 0 | 9 | 5 | 50 | 862/862 | 1018655 |
| DL 78 (3900ft) | 75 | 40 | 1289 | 0 | 3 | 0 | 50 | 862/862 | 1018655 |
| DL 79 (3950ft) | 95 | 44 | 1488 | 0 | 25 | 11 | 50 | 862/862 | 1018655 |
| DL 80 (4000ft) | 65 | 26 | 932 | 0 | 9 | 8 | 50 | 862/862 | 1020095 |
| DL 81 (4050ft) | 63 | 5 | 646 | 0 | 15 | 10 | 50 | 862/862 | 1020860 |
| DL 82 (4100ft) | 95 | 15 | 811 | 1 | 26 | 2 | 50 | 612/612 | 1020860 |
| DL 83 (4150ft) | 95 | 22 | 938 | 0 | 8 | 2 | 50 | 862/862 | 1020860 |
| DL 84 (4200ft) | 95 | 29 | 1090 | 0 | 22 | 4 | 50 | 862/862 | 1020860 |
| DL 85 (4250ft) | 96 | 5 | 571 | 0 | 21 | 3 | 50 | 862/862 | 1020860 |
| DL 86 (4300ft) | 40 | 40 | 1086 | 0 | 4 | 0 | 50 | 862/862 | 1020860 |
| DL 87 (4350ft) | 54 | 40 | 1062 | 0 | 3 | 0 | 50 | 862/862 | 1020860 |
| DL 88 (4400ft) | 27 | 9 | 1030 | 0 | 25 | 0 | 50 | 862/862 | 1020860 |
| DL 89 (4450ft) | 96 | 34 | 1054 | 0 | 11 | 1 | 50 | 862/862 | 1020860 |
| DL 90 (4500ft) | 95 | 40 | 1320 | 0 | 14 | 0 | 50 | 862/862 | 1020860 |
| DL 91 (4550ft) | 66 | 21 | 949 | 0 | 24 | 2 | 50 | 862/862 | 1023650 |
| DL 92 (4600ft) | 73 | 34 | 1487 | 0 | 23 | 6 | 50 | 862/862 | 1023650 |
| DL 93 (4650ft) | 43 | 40 | 1321 | 0 | 7 | 0 | 50 | 862/862 | 1023650 |
| DL 94 (4700ft) | 93 | 41 | 1221 | 1 | 5 | 9 | 50 | 862/862 | 1025650 |
| DL 95 (4750ft) | 78 | 8 | 874 | 0 | 13 | 1 | 50 | 862/862 | 1025650 |
| DL 96 (4800ft) | 57 | 25 | 939 | 0 | 14 | 1 | 50 | 862/862 | 1025650 |
| DL 97 (4850ft) | 20 | 9 | 1051 | 0 | 12 | 4 | 50 | 862/862 | 1025650 |
| DL 98 (4900ft) | 40 | 40 | 1308 | 0 | 41 | 0 | 50 | 862/862 | 1025650 |
| DL 99 (4950ft) | 95 | 21 | 909 | 0 | 32 | 1 | 50 | 837/837 | 1025650 |
| DL 100 (5000ft) | 96 | 19 | 991 | 0 | 50 | 0 | 50 | 762/762 | 1025650 |

## 2. Graphics Anomalies & Default-Graphics Findings (0)

No graphics anomalies or default-graphics fallbacks detected.

## 3. Gameplay, Protocol & Stability Issues (0)

No gameplay, protocol, or state-invariant issues detected across the run.

## 4. Encountered Creatures Visual Resolution (401)

| Monster | Kind ID | Depths | Resolved Mesh | Matched Keyword | Status |
|---------|--------:|--------|---------------|-----------------|--------|
| 2-headed hydra | 217 | DL64 | `abfp_hydra` | `hydra` | OK |
| 3-headed hydra | 240 | DL43,DL64 | `abfp_hydra` | `hydra` | OK |
| 4-headed hydra | 275 | DL64 | `abfp_hydra` | `hydra` | OK |
| 5-headed hydra | 311 | DL59,DL64,DL81 | `abfp_hydra` | `hydra` | OK |
| 6-headed hydra | 430 | DL59,DL64,DL67,DL80 | `abfp_hydra` | `hydra` | OK |
| 7-headed hydra | 436 | DL60,DL64,DL75,DL77,DL98 | `abfp_hydra` | `hydra` | OK |
| 8-headed hydra | 467 | DL39,DL59,DL64 | `abfp_hydra` | `hydra` | OK |
| 9-headed hydra | 526 | DL59,DL64,DL67 | `abfp_hydra` | `hydra` | OK |
| abyss spider | 425 | DL84 | `cc0_spider` | `spider` | OK |
| abyss worm mass | 289 | DL38 | `abfp_worm_mass` | `worm mass` | OK |
| acolyte | 38 | DL35 | `abfp_apprentice` | `acolyte` | OK |
| Adunaphel the Quiet | 590 | DL82,DL99 | `abfp_archlich` | `adunaphel` | OK |
| aether hound | 578 | DL89,DL90,DL91,DL95,DL100 | `cc0_wolf` | `hound` | OK |
| aether vortex | 534 | DL79 | `abfp_vortex` | `vortex` | OK |
| air elemental | 380 | DL79 | `abfp_vortex` | `elemental` | OK |
| air hound | 242 | DL24,DL66,DL68,DL82,DL88 | `cc0_wolf` | `hound` | OK |
| Ancalagon the Black | 610 | DL85 | `cc0_crystal_dragon` | `ancalagon` | OK |
| ancient black dragon | 499 | DL57,DL66,DL92,DL100 | `cc0_dragon` | `dragon` | OK |
| ancient blue dragon | 490 | DL39,DL57,DL66,DL75,DL85 | `cc0_dragon` | `dragon` | OK |
| ancient gold dragon | 501 | DL52,DL77,DL85 | `cc0_dragon` | `dragon` | OK |
| ancient green dragon | 492 | DL39,DL84,DL100 | `cc0_dragon` | `dragon` | OK |
| ancient multi-hued dragon | 510 | DL54,DL57,DL66,DL84,DL100 | `cc0_dragon` | `dragon` | OK |
| ancient red dragon | 500 | DL39,DL53,DL92,DL93 | `cc0_dragon` | `dragon` | OK |
| ancient spider | 483 | DL84 | `cc0_spider` | `spider` | OK |
| ancient white dragon | 491 | DL39,DL69,DL75,DL81,DL94 | `cc0_dragon` | `dragon` | OK |
| Angamaitë of Umbar | 279 | DL36,DL98 | `abfp_soldier` | `umbar` | OK |
| Ar-Pharazôn the Golden | 521 | DL72,DL93,DL97 | `kaykit_knight` | `ar-pharazôn` | OK |
| archlich | 543 | DL66,DL79,DL82,DL92,DL99 | `abfp_archlich` | `archlich` | OK |
| baby black dragon | 134 | DL14,DL50,DL65,DL98 | `cc0_baby_dragon` | `baby` | OK |
| baby blue dragon | 131 | DL44 | `cc0_baby_dragon` | `baby` | OK |
| baby gold dragon | 139 | DL74 | `cc0_baby_dragon` | `baby` | OK |
| baby green dragon | 133 | DL43,DL52,DL66 | `cc0_baby_dragon` | `baby` | OK |
| baby multi-hued dragon | 157 | DL29,DL100 | `cc0_baby_dragon` | `baby` | OK |
| baby red dragon | 135 | DL64 | `cc0_baby_dragon` | `baby` | OK |
| balance drake | 367 | DL39,DL75 | `cc0_wyvern` | `drake` | OK |
| banshee | 280 | DL75,DL98 | `abfp_spirit` | `banshee` | OK |
| Baphomet the Minotaur Lord | 527 | DL85 | `cc0_auroch` | `minotaur` | OK |
| barbazu | 522 | DL65,DL70,DL99 | `abfp_greater_demon` | `barbazu` | OK |
| barrow wight | 363 | DL67 | `kaykit_skeleton_mage` | `wight` | OK |
| basilisk | 317 | DL51 | `abfp_basilisk` | `basilisk` | OK |
| beholder | 432 | DL39,DL66,DL69 | `abfp_beholder` | `beholder` | OK |
| beholder hive-mother | 553 | DL69,DL93,DL94 | `abfp_beholder` | `beholder` | OK |
| berserker | 476 | DL45,DL65,DL100 | `kaykit_barbarian` | `berserker` | OK |
| Bert the Stone Troll | 342 | DL98 | `abfp_troll` | `troll` | OK |
| bile demon | 537 | DL66,DL70,DL83,DL99,DL100 | `quaternius_demon` | `demon` | OK |
| black knight | 312 | DL39,DL100 | `kaykit_knight` | `knight` | OK |
| black mamba | 162 | DL16 | `abfp_cobra` | `mamba` | OK |
| black reaver | 577 | DL79,DL82,DL83,DL90,DL99,DL100 | `abfp_morgoth` | `black reaver` | OK |
| black-hearted huorn | 455 | DL66,DL74,DL88,DL100 | `cc0_forest_monster` | `huorn` | OK |
| blackguard | 223 | DL37,DL39 | `kaykit_knight` | `blackguard` | OK |
| blacklock mage | 142 | DL19,DL43 | `kaykit_mage` | `mage` | OK |
| blood falcon | 237 | DL24 | `cc0_eagle` | `falcon` | OK |
| blue dragon bat | 253 | DL23,DL32,DL42,DL98 | `cc0_vampire_bat` | `bat` | OK |
| blue worm mass | 77 | DL10 | `abfp_worm_mass` | `worm mass` | OK |
| blue yeek | 46 | DL2,DL98 | `abfp_yeek` | `yeek` | OK |
| bodak | 402 | DL78 | `quaternius_demon` | `bodak` | OK |
| bone golem | 556 | DL99 | `cc0_stone_golem` | `golem` | OK |
| brigand | 269 | DL27,DL39,DL67,DL100 | `kaykit_rogue_hooded` | `brigand` | OK |
| bronze golem | 582 | DL92 | `cc0_stone_golem` | `golem` | OK |
| Cantoras, the Skeletal Lord | 607 | DL99 | `kaykit_skeleton_warrior` | `skeletal` | OK |
| Carcharoth, the Jaws of Thirst | 615 | DL90,DL91,DL95,DL100 | `cc0_wolf` | `carcharoth` | OK |
| carrion crawler | 287 | DL60,DL70 | `quaternius_creep` | `crawler` | OK |
| catoblepas | 326 | DL60,DL86 | `cc0_auroch` | `catoblepas` | OK |
| cave bear | 140 | DL34,DL36 | `cc0_bear` | `bear` | OK |
| cave orc | 104 | DL36,DL39,DL65 | `quaternius_orc` | `orc` | OK |
| cave spider | 50 | DL73 | `cc0_spider` | `spider` | OK |
| cave troll | 361 | DL39,DL43,DL44,DL65,DL66,DL72,DL77 | `abfp_troll` | `troll` | OK |
| chaos hound | 542 | DL66,DL67,DL68,DL75,DL82,DL90,DL91,DL95 | `cc0_wolf` | `hound` | OK |
| chaos vortex | 511 | DL76,DL79,DL100 | `abfp_vortex` | `vortex` | OK |
| clay golem | 204 | DL43 | `cc0_stone_golem` | `golem` | OK |
| clear hound | 203 | DL23,DL88 | `cc0_wolf` | `hound` | OK |
| clear worm mass | 67 | DL32 | `abfp_worm_mass` | `worm mass` | OK |
| cloud giant | 395 | DL85 | `abfp_giant` | `cloud giant` | OK |
| cold hound | 226 | DL68,DL74 | `cc0_wolf` | `hound` | OK |
| colossus | 400 | DL54,DL88 | `abfp_giant` | `colossus` | OK |
| copperhead snake | 91 | DL6,DL82 | `abfp_cobra` | `snake` | OK |
| craban | 213 | DL17 | `cc0_raven` | `craban` | OK |
| creeping adamantite coins | 301 | DL27 | `kk_creeping_coins` | `creeping` | OK |
| crystal drake | 371 | DL65 | `cc0_wyvern` | `drake` | OK |
| cutpurse | 37 | DL60 | `kaykit_rogue_hooded` | `cutpurse` | OK |
| dark dwarven lord | 249 | DL39,DL42 | `abfp_soldier` | `dwarven` | OK |
| dark hound | 197 | DL88 | `cc0_wolf` | `hound` | OK |
| death drake | 493 | DL66 | `cc0_wyvern` | `drake` | OK |
| death knight | 419 | DL39,DL67 | `abfp_lich` | `death knight` | OK |
| death quasit | 443 | DL51,DL65 | `quaternius_demon` | `quasit` | OK |
| demilich | 515 | DL79,DL92,DL100 | `abfp_archlich` | `demilich` | OK |
| demonic quylthulg | 473 | DL66 | `abfp_quylthulg` | `quylthulg` | OK |
| demonologist | 405 | DL77,DL82 | `abfp_sorcerer` | `demonologist` | OK |
| disenchanter bat | 296 | DL39 | `cc0_vampire_bat` | `bat` | OK |
| disenchanter eye | 89 | DL98 | `abfp_floating_eye` | `eye` | OK |
| disenchanter worm mass | 433 | DL63 | `abfp_worm_mass` | `worm mass` | OK |
| displacer beast | 293 | DL30,DL65,DL80 | `cc0_sabertooth` | `displacer` | OK |
| doombat | 357 | DL43,DL53,DL56,DL67,DL84 | `cc0_vampire_bat` | `doombat` | OK |
| dracolich | 519 | DL82,DL85,DL88,DL96 | `cc0_dragon` | `dracolich` | OK |
| draconic quylthulg | 474 | DL69 | `abfp_quylthulg` | `quylthulg` | OK |
| Draebor, the Imp | 316 | DL39 | `quaternius_demon` | `imp` | OK |
| Draugluin, Sire of All Werewolves | 605 | DL88,DL96 | `cc0_wolf` | `draugluin` | OK |
| dread | 468 | DL72,DL79,DL94,DL98,DL100 | `abfp_spirit` | `dread` | OK |
| dreadlord | 538 | DL94 | `abfp_archlich` | `dreadlord` | OK |
| dreadmaster | 516 | DL66 | `abfp_archlich` | `dreadmaster` | OK |
| drolem | 514 | DL69 | `cc0_stone_golem` | `drolem` | OK |
| druid | 184 | DL36,DL100 | `abfp_priest` | `druid` | OK |
| drúadan druid | 358 | DL67,DL92,DL98,DL99 | `abfp_priest` | `druid` | OK |
| drúadan mage | 160 | DL16,DL93 | `kaykit_mage` | `mage` | OK |
| Dwar, Dog Lord of Waw | 603 | DL82,DL99 | `abfp_archlich` | `dwar` | OK |
| earth elemental | 379 | DL39 | `abfp_vortex` | `elemental` | OK |
| earth hound | 241 | DL38,DL39,DL84,DL89,DL95 | `cc0_wolf` | `hound` | OK |
| Easterling champion | 267 | DL36,DL45,DL57,DL81,DL88,DL98 | `abfp_soldier` | `easterling` | OK |
| eastern dwarf | 113 | DL42,DL96 | `abfp_soldier` | `dwarf` | OK |
| elder vampire | 528 | DL92 | `abfp_vampire` | `vampire` | OK |
| emperor wight | 416 | DL89,DL99 | `abfp_archlich` | `emperor wight` | OK |
| enchantress | 437 | DL39,DL97 | `abfp_sorcerer` | `enchantress` | OK |
| energy hound | 227 | DL38,DL39,DL66,DL91,DL92,DL95,DL98 | `cc0_wolf` | `hound` | OK |
| energy vortex | 331 | DL51 | `abfp_vortex` | `vortex` | OK |
| ethereal dragon | 495 | DL63,DL85,DL92 | `cc0_crystal_dragon` | `ethereal dragon` | OK |
| ethereal drake | 368 | DL39 | `cc0_wyvern` | `drake` | OK |
| evil eye | 231 | DL69 | `abfp_floating_eye` | `eye` | OK |
| eye druj | 549 | DL79,DL96,DL99 | `abfp_floating_eye` | `eye` | OK |
| Eöl, the Dark Elf | 489 | DL65 | `abfp_archer` | `elf` | OK |
| Feagwath, the Undead Sorcerer | 586 | DL79,DL98 | `abfp_archlich` | `feagwath` | OK |
| fire giant | 332 | DL39,DL49,DL87,DL100 | `abfp_giant` | `fire giant` | OK |
| fire hound | 225 | DL24,DL87,DL90,DL91 | `cc0_wolf` | `hound` | OK |
| fire vortex | 255 | DL19,DL21,DL44 | `abfp_vortex` | `vortex` | OK |
| floating eye | 27 | DL1,DL3,DL14 | `abfp_floating_eye` | `eye` | OK |
| forest troll | 215 | DL35 | `abfp_troll` | `troll` | OK |
| frost giant | 309 | DL74 | `cc0_yeti` | `frost giant` | OK |
| Fundin Bluecloak | 529 | DL96 | `abfp_soldier` | `fundin` | OK |
| fury | 593 | DL70,DL79,DL83,DL92,DL96,DL100 | `abfp_greater_demon` | `fury` | OK |
| Fëanorian raider | 548 | DL75,DL97 | `kaykit_rogue` | `raider` | OK |
| gallant | 72 | DL60 | `abfp_soldier` | `gallant` | OK |
| gauth | 406 | DL69,DL81,DL88 | `abfp_beholder` | `gauth` | OK |
| gelugon | 560 | DL70,DL79,DL100 | `abfp_greater_demon` | `gelugon` | OK |
| ghast | 341 | DL33,DL100 | `quaternius_creep` | `ghast` | OK |
| ghost | 345 | DL79,DL85 | `abfp_spirit` | `ghost` | OK |
| ghoul | 298 | DL33,DL39,DL50 | `quaternius_creep` | `ghoul` | OK |
| giant army ant | 337 | DL38 | `abfp_ant` | `ant` | OK |
| giant blue ant | 336 | DL67,DL70,DL90 | `abfp_ant` | `ant` | OK |
| giant brown bat | 97 | DL7 | `cc0_vampire_bat` | `bat` | OK |
| giant fire ant | 390 | DL67 | `abfp_ant` | `ant` | OK |
| giant fire tick | 294 | DL67,DL84 | `abfp_louse_beetle` | `tick` | OK |
| giant green dragon fly | 93 | DL7 | `cc0_hornet` | `fly` | OK |
| giant green frog | 42 | DL5,DL49 | `abfp_frog` | `frog` | OK |
| giant grey ant | 291 | DL63,DL67 | `abfp_ant` | `ant` | OK |
| giant red scorpion | 219 | DL84,DL96 | `abfp_scorpion` | `scorpion` | OK |
| giant silver ant | 271 | DL51 | `abfp_ant` | `ant` | OK |
| giant spider | 141 | DL10,DL84 | `cc0_spider` | `spider` | OK |
| giant tarantula | 199 | DL33 | `cc0_spider` | `tarantula` | OK |
| giant white ant | 63 | DL4,DL6 | `abfp_ant` | `ant` | OK |
| giant white rat | 76 | DL16,DL18 | `cc0_giant_rat` | `rat` | OK |
| giant white tick | 147 | DL63,DL67,DL84 | `abfp_louse_beetle` | `tick` | OK |
| giant yellow scorpion | 263 | DL78,DL84 | `abfp_scorpion` | `scorpion` | OK |
| Gilim, the Giant of Eruman | 530 | DL69 | `abfp_giant` | `giant of eruman` | OK |
| glabrezu | 463 | DL62,DL70 | `abfp_greater_demon` | `glabrezu` | OK |
| Glaurung, Father of the Dragons | 583 | DL85 | `cc0_crystal_dragon` | `glaurung` | OK |
| Gorbag, the Orc Captain | 233 | DL39 | `abfp_uruk_captain` | `orc captain` | OK |
| gorgon | 485 | DL83 | `abfp_naga` | `gorgon` | OK |
| Gorlim, Betrayer of Barahir | 451 | DL39,DL44 | `kaykit_knight` | `gorlim` | OK |
| Gothmog, the High Captain of Balrogs | 618 | DL83 | `abfp_balrog` | `balrog` | OK |
| grand master mystic | 524 | DL97 | `abfp_priest` | `mystic` | OK |
| grave wight | 338 | DL32,DL33,DL39,DL99,DL100 | `kaykit_skeleton_mage` | `wight` | OK |
| gravity hound | 386 | DL39,DL66,DL68,DL88,DL91 | `cc0_wolf` | `hound` | OK |
| great bile wyrm | 572 | DL89,DL92,DL98 | `cc0_dragon` | `wyrm` | OK |
| great crystal drake | 494 | DL64,DL82 | `cc0_wyvern` | `drake` | OK |
| great hell wyrm | 571 | DL92,DL97,DL98 | `cc0_dragon` | `wyrm` | OK |
| great ice wyrm | 562 | DL66,DL98 | `cc0_dragon` | `wyrm` | OK |
| great storm wyrm | 561 | DL98 | `cc0_dragon` | `wyrm` | OK |
| great swamp wyrm | 563 | DL84,DL100 | `cc0_dragon` | `wyrm` | OK |
| great wyrm of annihilation | 594 | DL84,DL100 | `cc0_crystal_dragon` | `great wyrm` | OK |
| great wyrm of balance | 600 | DL88,DL89,DL93,DL100 | `cc0_crystal_dragon` | `great wyrm` | OK |
| great wyrm of chaos | 579 | DL100 | `cc0_crystal_dragon` | `great wyrm` | OK |
| great wyrm of many colours | 601 | DL85,DL98,DL100 | `cc0_crystal_dragon` | `great wyrm` | OK |
| great wyrm of thunder | 573 | DL88 | `cc0_crystal_dragon` | `great wyrm` | OK |
| greater Balrog | 608 | DL83,DL96 | `abfp_balrog` | `balrog` | OK |
| greater basilisk | 475 | DL66,DL67 | `abfp_basilisk` | `basilisk` | OK |
| greater demonic quylthulg | 566 | DL79 | `abfp_quylthulg` | `quylthulg` | OK |
| greater titan | 550 | DL66 | `abfp_giant` | `greater titan` | OK |
| green elf archer | 323 | DL31,DL62 | `abfp_archer` | `archer` | OK |
| green glutton ghost | 84 | DL75,DL92 | `abfp_spirit` | `ghost` | OK |
| green icky thing | 110 | DL16 | `abfp_slime_jelly` | `icky` | OK |
| grey mushroom patch | 18 | DL5 | `abfp_mushroom_patch` | `mushroom patch` | OK |
| grey wraith | 478 | DL49,DL52,DL55,DL65,DL79,DL92 | `abfp_lich` | `wraith` | OK |
| griffon | 201 | DL20,DL36,DL51,DL99 | `cc0_griffin` | `griffon` | OK |
| Grishnákh, the Hill Orc | 146 | DL65 | `quaternius_orc` | `orc` | OK |
| grizzly bear | 212 | DL65 | `cc0_bear` | `bear` | OK |
| guardian naga | 195 | DL39 | `abfp_naga` | `naga` | OK |
| half-orc | 198 | DL41 | `quaternius_orc` | `orc` | OK |
| Harowen the Black Hand | 505 | DL64 | `kaykit_rogue_hooded` | `harowen` | OK |
| hasty ent | 507 | DL52 | `cc0_forest_monster` | `ent` | OK |
| hellhound | 454 | DL39,DL65,DL68,DL82,DL90,DL91,DL95 | `cc0_wolf` | `hellhound` | OK |
| hezrou | 509 | DL70,DL91,DL100 | `abfp_greater_demon` | `hezrou` | OK |
| hill giant | 284 | DL68 | `abfp_giant` | `hill giant` | OK |
| hill troll | 384 | DL38,DL54 | `abfp_troll` | `troll` | OK |
| hippogriff | 158 | DL19,DL27,DL36,DL39 | `cc0_griffin` | `hippogriff` | OK |
| Hoarmurath of Dir | 604 | DL99 | `abfp_archlich` | `hoarmurath` | OK |
| horned reaper | 569 | DL70,DL79,DL96,DL99,DL100 | `abfp_greater_demon` | `horned reaper` | OK |
| hound of Tindalos | 557 | DL66,DL91,DL95 | `cc0_wolf` | `hound` | OK |
| Huan, Wolfhound of the Valar | 614 | DL60 | `cc0_wolf` | `huan` | OK |
| huorn | 350 | DL46,DL52,DL75,DL80,DL88 | `cc0_forest_monster` | `huorn` | OK |
| ice elemental | 407 | DL81 | `abfp_vortex` | `elemental` | OK |
| illusionist | 183 | DL16,DL57,DL67,DL82,DL98 | `kaykit_mage` | `illusionist` | OK |
| imp | 214 | DL39 | `quaternius_demon` | `imp` | OK |
| impact hound | 388 | DL66,DL67,DL68 | `cc0_wolf` | `hound` | OK |
| inertia hound | 387 | DL64,DL66,DL67,DL68,DL91,DL95 | `cc0_wolf` | `hound` | OK |
| ironfist priest | 169 | DL16,DL39,DL72,DL90 | `abfp_priest` | `priest` | OK |
| Itangast the Fire Drake | 508 | DL85 | `cc0_wyvern` | `drake` | OK |
| jabberwock | 554 | DL75,DL91,DL97 | `cc0_wyvern` | `jabberwock` | OK |
| Ji Indur Dawndeath | 599 | DL99 | `abfp_archlich` | `ji indur` | OK |
| Kavlax the Many-Headed | 453 | DL85 | `abfp_hydra` | `kavlax` | OK |
| Khamûl, the Black Easterling | 606 | DL82,DL92,DL98 | `abfp_archlich` | `khamûl` | OK |
| killer brown beetle | 178 | DL24 | `abfp_louse_beetle` | `beetle` | OK |
| killer fire beetle | 300 | DL32,DL74 | `abfp_louse_beetle` | `beetle` | OK |
| killer slicer beetle | 339 | DL74,DL77,DL84 | `abfp_louse_beetle` | `beetle` | OK |
| killer stag beetle | 261 | DL67,DL93 | `abfp_louse_beetle` | `beetle` | OK |
| killer white beetle | 469 | DL67 | `abfp_louse_beetle` | `beetle` | OK |
| kobold | 32 | DL18 | `abfp_kobold` | `kobold` | OK |
| kobold archer | 79 | DL50 | `abfp_kobold_archer` | `kobold archer` | OK |
| kobold shaman | 69 | DL50,DL71 | `abfp_kobold_shaman` | `kobold shaman` | OK |
| large grey snake | 78 | DL12,DL49 | `abfp_cobra` | `snake` | OK |
| large kobold | 86 | DL50,DL71 | `abfp_kobold` | `kobold` | OK |
| law drake | 366 | DL37,DL75,DL100 | `cc0_wyvern` | `drake` | OK |
| lemure | 122 | DL10 | `quaternius_demon` | `lemure` | OK |
| lesser Balrog | 487 | DL58,DL68,DL70,DL79,DL83,DL99 | `abfp_balrog` | `balrog` | OK |
| lesser titan | 523 | DL67,DL100 | `abfp_giant` | `lesser titan` | OK |
| lich | 378 | DL77,DL79,DL98,DL99 | `abfp_lich` | `lich` | OK |
| light hound | 196 | DL91 | `cc0_wolf` | `hound` | OK |
| lord of Carn Dûm | 479 | DL39 | `kaykit_knight` | `carn dûm` | OK |
| Lorgan, Chief of the Easterlings | 404 | DL81,DL98 | `abfp_soldier` | `easterling` | OK |
| Lugdush, the Uruk | 252 | DL41 | `abfp_uruk_captain` | `uruk` | OK |
| Lungorthin, the Balrog of White Fire | 613 | DL96,DL99,DL100 | `abfp_balrog` | `balrog` | OK |
| mage | 314 | DL36,DL39,DL43,DL67,DL98 | `kaykit_mage` | `mage` | OK |
| magma elemental | 410 | DL53 | `abfp_vortex` | `elemental` | OK |
| Maia | 373 | DL34,DL81 | `cc0_phoenix` | `maia` | OK |
| Maia of Aulë | 532 | DL75,DL86,DL100 | `cc0_phoenix` | `maia` | OK |
| Maia of Mandos | 459 | DL77 | `cc0_phoenix` | `maia` | OK |
| Maia of Manwë | 564 | DL79,DL81,DL85 | `cc0_phoenix` | `maia` | OK |
| Maia of Oromë | 506 | DL60,DL98,DL100 | `cc0_phoenix` | `maia` | OK |
| Maia of Ulmo | 544 | DL85,DL98 | `cc0_phoenix` | `maia` | OK |
| Maia of Varda | 565 | DL85,DL98 | `cc0_phoenix` | `maia` | OK |
| Maia of Yavanna | 531 | DL81,DL98 | `cc0_phoenix` | `maia` | OK |
| Makar, the Warrior | 585 | DL88,DL89,DL99,DL100 | `kaykit_knight` | `warrior` | OK |
| mangy-looking leper | 9 | DL0 | `abfp_townsfolk` | `leper` | OK |
| manticore | 335 | DL39,DL96 | `cc0_griffin` | `manticore` | OK |
| marilith | 481 | DL70,DL84 | `abfp_greater_demon` | `marilith` | OK |
| master lich | 450 | DL79,DL80,DL99 | `abfp_archlich` | `master lich` | OK |
| master mystic | 496 | DL67,DL78,DL82,DL84,DL86 | `abfp_priest` | `mystic` | OK |
| master thief | 376 | DL37,DL39,DL44,DL45,DL50,DL65 | `kaykit_rogue_hooded` | `thief` | OK |
| master vampire | 396 | DL39,DL69,DL80,DL82 | `abfp_vampire` | `vampire` | OK |
| mature black dragon | 448 | DL50,DL65,DL75,DL98 | `cc0_dragon` | `dragon` | OK |
| mature blue dragon | 428 | DL44,DL45,DL51 | `cc0_dragon` | `dragon` | OK |
| mature gold dragon | 447 | DL61,DL74 | `cc0_dragon` | `dragon` | OK |
| mature green dragon | 429 | DL43,DL52,DL66,DL69,DL84 | `cc0_dragon` | `dragon` | OK |
| mature multi-hued dragon | 460 | DL66,DL88,DL100 | `cc0_dragon` | `dragon` | OK |
| mature red dragon | 446 | DL39,DL64,DL66,DL80 | `cc0_dragon` | `dragon` | OK |
| mature white dragon | 427 | DL66,DL89,DL92 | `cc0_dragon` | `dragon` | OK |
| metallic blue centipede | 56 | DL9 | `abfp_centipede` | `centipede` | OK |
| Meássë, the Bloody | 612 | DL100 | `abfp_balrog` | `meássë` | OK |
| mind flayer | 315 | DL34,DL47,DL97 | `abfp_mind_flayer` | `mind flayer` | OK |
| minotaur | 441 | DL39,DL53 | `cc0_auroch` | `minotaur` | OK |
| Mirkwood spider | 238 | DL72,DL82,DL98 | `cc0_spider` | `spider` | OK |
| moaning spirit | 174 | DL55 | `abfp_spirit` | `spirit` | OK |
| Morgoth, Lord of Darkness | 623 | DL100 | `abfp_morgoth` | `morgoth` | OK |
| multi-hued hound | 466 | DL60,DL65,DL67,DL82,DL84,DL91 | `cc0_wolf` | `hound` | OK |
| mummified chieftain | 417 | DL67,DL100 | `cc0_zombie` | `mummified` | OK |
| mummified human | 276 | DL30,DL38,DL67 | `cc0_zombie` | `mummified` | OK |
| mummified orc | 258 | DL67 | `quaternius_orc` | `orc` | OK |
| mummified troll | 408 | DL67,DL70 | `abfp_troll` | `troll` | OK |
| mystic | 362 | DL63,DL97 | `abfp_priest` | `mystic` | OK |
| mûmak | 389 | DL35,DL42,DL67 | `cc0_mammoth` | `mûmak` | OK |
| nalfeshnee | 471 | DL65,DL70,DL99,DL100 | `abfp_greater_demon` | `nalfeshnee` | OK |
| Nan, the Giant | 558 | DL75 | `abfp_giant` | `nan, the giant` | OK |
| nether hound | 502 | DL60,DL65,DL66,DL67,DL88,DL90,DL91,DL95 | `cc0_wolf` | `hound` | OK |
| nether wraith | 517 | DL79,DL81 | `abfp_lich` | `wraith` | OK |
| nexus hound | 304 | DL65,DL66,DL91 | `cc0_wolf` | `hound` | OK |
| night lizard | 114 | DL8 | `cc0_reptile_croc` | `lizard` | OK |
| night mare | 431 | DL79,DL92 | `cc0_unicorn` | `mare` | OK |
| nightcrawler | 559 | DL92 | `abfp_cobra` | `nightcrawler` | OK |
| nightwalker | 574 | DL99 | `abfp_vampire` | `nightwalker` | OK |
| nightwing | 536 | DL75,DL79 | `abfp_archlich` | `nightwing` | OK |
| ogre | 181 | DL33 | `abfp_ogre` | `ogre` | OK |
| ogre mage | 352 | DL44,DL53,DL64 | `abfp_ogre` | `ogre` | OK |
| old forest tree | 161 | DL12,DL42 | `cc0_forest_monster` | `tree` | OK |
| olog | 393 | DL39,DL44,DL66,DL72 | `abfp_troll` | `olog` | OK |
| orc archer | 185 | DL18,DL36,DL39,DL44,DL58 | `abfp_kobold_archer` | `orc archer` | OK |
| orc captain | 222 | DL41,DL58 | `abfp_uruk_captain` | `orc captain` | OK |
| orc tracker | 123 | DL11,DL16,DL18,DL36,DL39,DL58 | `abfp_kobold_archer` | `orc tracker` | OK |
| Ossë, Herald of Ulmo | 570 | DL81,DL85 | `abfp_spirit` | `ossë` | OK |
| osyluth | 547 | DL70,DL74,DL100 | `abfp_greater_demon` | `osyluth` | OK |
| paladin | 251 | DL27,DL39,DL51,DL57,DL98 | `kaykit_knight` | `paladin` | OK |
| patriarch | 444 | DL50,DL60,DL65,DL97 | `abfp_priest` | `patriarch` | OK |
| Pazuzu, Lord of Air | 602 | DL70,DL99,DL100 | `abfp_greater_demon` | `pazuzu` | OK |
| phase spider | 265 | DL60,DL82,DL92 | `cc0_spider` | `spider` | OK |
| pit fiend | 587 | DL70,DL100 | `abfp_greater_demon` | `pit fiend` | OK |
| pitiful-looking beggar | 8 | DL0 | `abfp_townsfolk` | `beggar` | OK |
| plasma hound | 504 | DL68,DL89,DL91,DL95 | `cc0_wolf` | `hound` | OK |
| plasma vortex | 413 | DL43,DL66 | `abfp_vortex` | `vortex` | OK |
| priest | 168 | DL16,DL18,DL39,DL51,DL57,DL67,DL98 | `abfp_priest` | `priest` | OK |
| pukelman | 285 | DL54 | `cc0_stone_golem` | `pukelman` | OK |
| purple worm | 325 | DL39 | `abfp_worm_mass` | `worm` | OK |
| quasit | 210 | DL39,DL42,DL44,DL77,DL82 | `quaternius_demon` | `quasit` | OK |
| quylthulg | 246 | DL27,DL51 | `abfp_quylthulg` | `quylthulg` | OK |
| radiation eye | 68 | DL3,DL8 | `abfp_floating_eye` | `eye` | OK |
| ranger | 250 | DL27,DL36,DL45,DL51,DL97 | `abfp_archer` | `ranger` | OK |
| ranger chieftain | 452 | DL39,DL60,DL65,DL66,DL81 | `abfp_archer` | `ranger` | OK |
| red dragon bat | 270 | DL66,DL84,DL88 | `cc0_vampire_bat` | `bat` | OK |
| red mold | 235 | DL90 | `abfp_mold` | `mold` | OK |
| Ren the Unclean | 597 | DL82 | `abfp_archlich` | `ren the unclean` | OK |
| rock lizard | 28 | DL18,DL31 | `cc0_reptile_croc` | `lizard` | OK |
| Rogrog the Black Troll | 457 | DL39 | `abfp_troll` | `troll` | OK |
| rogue | 208 | DL36,DL39,DL51,DL98 | `kaykit_rogue_hooded` | `rogue` | OK |
| rotting quylthulg | 470 | DL46 | `abfp_quylthulg` | `quylthulg` | OK |
| ruffian | 124 | DL8 | `kaykit_rogue` | `ruffian` | OK |
| sabre-tooth tiger | 243 | DL80,DL90,DL92 | `cc0_sabertooth` | `tiger` | OK |
| Sangahyando of Umbar | 278 | DL36,DL98 | `abfp_soldier` | `umbar` | OK |
| Saruman of Many Colours | 535 | DL65,DL92,DL96 | `abfp_sorcerer` | `saruman of many` | OK |
| sasquatch | 247 | DL42,DL65 | `cc0_yeti` | `sasquatch` | OK |
| Sauron, the Sorcerer | 619 | DL99,DL100 | `abfp_morgoth` | `sauron` | OK |
| Scatha the Worm | 512 | DL85 | `cc0_crystal_dragon` | `scatha` | OK |
| serpent of chaos | 589 | DL39,DL88 | `abfp_cobra` | `serpent` | OK |
| serpent of the brownlands | 351 | DL37,DL45,DL88 | `abfp_cobra` | `serpent` | OK |
| Serpent-Sauron | 621 | DL99 | `abfp_cobra` | `serpent` | OK |
| shade | 375 | DL37,DL43,DL75 | `abfp_spirit` | `shade` | OK |
| shadow | 497 | DL39,DL65,DL79,DL99 | `abfp_spirit` | `shadow` | OK |
| shadow drake | 360 | DL35 | `cc0_wyvern` | `drake` | OK |
| Shagrat, the Orc Captain | 232 | DL36 | `abfp_uruk_captain` | `orc captain` | OK |
| shardstorm | 415 | DL100 | `abfp_vortex` | `shardstorm` | OK |
| Shelob, Spider of Darkness | 518 | DL98 | `cc0_spider` | `spider` | OK |
| shimmering mold | 308 | DL30 | `abfp_mold` | `mold` | OK |
| shimmering vortex | 422 | DL49 | `abfp_vortex` | `vortex` | OK |
| silver mouse | 80 | DL4 | `cc0_mouse` | `mouse` | OK |
| skeleton etten | 364 | DL79 | `kaykit_skeleton_warrior` | `skeleton` | OK |
| skeleton human | 171 | DL77 | `kaykit_skeleton_warrior` | `skeleton` | OK |
| sky dragon | 595 | DL89,DL96,DL100 | `cc0_dragon` | `dragon` | OK |
| small kobold | 25 | DL5 | `abfp_kobold` | `kobold` | OK |
| Smaug the Golden | 539 | DL85 | `cc0_crystal_dragon` | `smaug` | OK |
| snaga | 99 | DL39 | `quaternius_orc` | `snaga` | OK |
| snow troll | 318 | DL67 | `abfp_troll` | `troll` | OK |
| soldier | 36 | DL94 | `abfp_soldier` | `soldier` | OK |
| sorcerer | 438 | DL39,DL97 | `abfp_sorcerer` | `sorcerer` | OK |
| southron assassin | 354 | DL37,DL39,DL44 | `kaykit_rogue_hooded` | `assassin` | OK |
| spectator | 320 | DL69,DL87 | `abfp_beholder` | `spectator` | OK |
| spider of Gorgoroth | 541 | DL84,DL86 | `cc0_spider` | `spider` | OK |
| spirit troll | 434 | DL98 | `abfp_spirit` | `spirit` | OK |
| stiffbeard sorcerer | 449 | DL65 | `abfp_sorcerer` | `sorcerer` | OK |
| stone giant | 359 | DL39,DL45,DL55 | `abfp_giant` | `stone giant` | OK |
| stone troll | 286 | DL39,DL84,DL98 | `abfp_troll` | `troll` | OK |
| stonefoot warrior | 144 | DL39 | `abfp_soldier` | `stonefoot` | OK |
| storm giant | 486 | DL39,DL42,DL67,DL98 | `abfp_giant` | `storm giant` | OK |
| tengu | 151 | DL17,DL39,DL65,DL70 | `quaternius_demon` | `tengu` | OK |
| terrified yeek | 118 | DL8,DL17 | `abfp_yeek` | `yeek` | OK |
| Tevildo, Prince of Cats | 551 | DL80 | `cc0_house_cat` | `cat` | OK |
| The Balrog of Moria | 498 | DL65,DL70,DL99,DL100 | `abfp_balrog` | `balrog` | OK |
| The Mouth of Sauron | 546 | DL98 | `abfp_morgoth` | `sauron` | OK |
| The Tarrasque | 611 | DL83 | `cc0_dragon` | `tarrasque` | OK |
| The Witch-King of Angmar | 609 | DL82 | `abfp_archlich` | `witch-king` | OK |
| tiger | 173 | DL26 | `cc0_sabertooth` | `tiger` | OK |
| time hound | 503 | DL51,DL60,DL88,DL91,DL95 | `cc0_wolf` | `hound` | OK |
| time vortex | 421 | DL42,DL74,DL85 | `abfp_vortex` | `vortex` | OK |
| trapper | 401 | DL81 | `cc0_kraken` | `trapper` | OK |
| troll blackguard | 374 | DL35,DL44,DL67,DL73 | `abfp_troll` | `troll` | OK |
| troll chieftain | 445 | DL43 | `abfp_troll` | `troll` | OK |
| troll priest | 372 | DL30,DL35,DL39 | `abfp_troll` | `troll` | OK |
| troll scavenger | 302 | DL33,DL39,DL73,DL91 | `abfp_troll` | `troll` | OK |
| Tselakus, the Dreadlord | 555 | DL99 | `abfp_archlich` | `dreadlord` | OK |
| Ulfang the Black | 377 | DL97 | `kaykit_knight` | `ulfang` | OK |
| undead beholder | 472 | DL69,DL75 | `abfp_beholder` | `beholder` | OK |
| uruk | 211 | DL18,DL23,DL39,DL41,DL98 | `abfp_uruk_captain` | `uruk` | OK |
| Uvatha the Horseman | 588 | DL99,DL100 | `abfp_archlich` | `uvatha` | OK |
| vampire | 305 | DL65 | `abfp_vampire` | `vampire` | OK |
| vampire bat | 277 | DL36,DL71 | `cc0_vampire_bat` | `bat` | OK |
| vampire lord | 480 | DL66,DL99 | `abfp_vampire` | `vampire` | OK |
| Vargo, Tyrant of Fire | 461 | DL71,DL85 | `abfp_vortex` | `vargo` | OK |
| Vecna, the Emperor Lich | 616 | DL92 | `abfp_archlich` | `vecna` | OK |
| vibration hound | 303 | DL39,DL68,DL88,DL91 | `cc0_wolf` | `hound` | OK |
| vrock | 442 | DL39,DL66,DL70,DL80,DL99 | `abfp_greater_demon` | `vrock` | OK |
| warg | 190 | DL18,DL23,DL41,DL60,DL66,DL67,DL68,DL90 | `cc0_werewolf` | `warg` | OK |
| warrior | 175 | DL16,DL17,DL18,DL39,DL82 | `kaykit_knight` | `warrior` | OK |
| water elemental | 370 | DL57,DL88 | `abfp_vortex` | `elemental` | OK |
| water hound | 244 | DL40,DL65,DL67,DL82,DL91 | `cc0_wolf` | `hound` | OK |
| water vortex | 256 | DL84 | `abfp_vortex` | `vortex` | OK |
| werebear | 281 | DL26,DL34 | `cc0_bear` | `werebear` | OK |
| werewolf | 248 | DL39,DL66,DL68,DL88,DL91,DL95,DL98 | `cc0_werewolf` | `werewolf` | OK |
| werewolf of Sauron | 540 | DL66,DL67,DL68,DL81,DL82,DL89,DL90,DL91,DL100 | `cc0_werewolf` | `werewolf` | OK |
| white harpy | 45 | DL88 | `abfp_harpy` | `harpy` | OK |
| white icky thing | 21 | DL3 | `abfp_slime_jelly` | `icky` | OK |
| white wolf | 163 | DL16,DL17,DL18,DL33,DL60,DL68,DL82 | `cc0_wolf` | `wolf` | OK |
| white wraith | 423 | DL55,DL79 | `abfp_lich` | `wraith` | OK |
| wild dog | 29 | DL89,DL90,DL91 | `cc0_town_dog` | `dog` | OK |
| winged horror | 484 | DL39 | `cc0_wyvern` | `winged horror` | OK |
| wolf | 153 | DL21,DL23,DL82 | `cc0_wolf` | `wolf` | OK |
| wolf chieftain | 297 | DL60,DL66,DL68,DL88,DL96,DL100 | `cc0_wolf` | `wolf` | OK |
| wyvern | 264 | DL26,DL67 | `cc0_wyvern` | `wyvern` | OK |
| xaren | 439 | DL91 | `abfp_umber_hulk` | `xaren` | OK |
| xorn | 399 | DL45,DL66 | `abfp_umber_hulk` | `xorn` | OK |
| young black dragon | 347 | DL26,DL31,DL50,DL51,DL74,DL75,DL95,DL98 | `cc0_dragon` | `dragon` | OK |
| young blue dragon | 328 | DL31,DL32,DL36,DL39,DL44 | `cc0_dragon` | `dragon` | OK |
| young gold dragon | 348 | DL38,DL39,DL66,DL81 | `cc0_dragon` | `dragon` | OK |
| young green dragon | 330 | DL33,DL43,DL52,DL57,DL66 | `cc0_dragon` | `dragon` | OK |
| young multi-hued dragon | 356 | DL52,DL85 | `cc0_dragon` | `dragon` | OK |
| young red dragon | 349 | DL39,DL61,DL64,DL67,DL92,DL93 | `cc0_dragon` | `dragon` | OK |
| young white dragon | 329 | DL65 | `cc0_dragon` | `dragon` | OK |
| zombified human | 172 | DL100 | `cc0_zombie` | `zombified` | OK |

## 5. Encountered Items Visual Resolution (267 unique, 0 default fallbacks)

### Item Visual Coverage by Angband Category (TVAL)

| Angband Category | Unique Items | Default Fallbacks | Resolved Meshes | Sample Item |
|------------------|-------------:|------------------:|-----------------|-------------|
| `TV_AMULET (20)` | 11 | 0 | `abfp_amulet` | a Sea Shell Amulet |
| `TV_ARROW (3)` | 4 | 0 | `abfp_arrows` | 19 Arrows (1d4) |
| `TV_BOLT (4)` | 4 | 0 | `abfp_bolts` | 18 Bolts (1d5) |
| `TV_BOW (5)` | 1 | 0 | `abfp_bow` | a Short Bow (x2) |
| `TV_CLOAK (15)` | 5 | 0 | `abfp_cloak` | 40 Cloaks [1,+0] |
| `TV_CROWN (13)` | 1 | 0 | `abfp_crown` | an Iron Crown |
| `TV_DIGGING (6)` | 4 | 0 | `abfp_pickaxe` | 40 Picks (1d3) (+0,+0) |
| `TV_DRAG_ARMOR (18)` | 2 | 0 | `abfp_dragon_armor` | Red Dragon Scale Mail |
| `TV_FLASK (27)` | 2 | 0 | `abfp_flask` | 40 Flasks of oil |
| `TV_FOOD (28)` | 5 | 0 | `abfp_bottle_drink`, `abfp_food_ration`, `abfp_slime_mold` | 12 Pints of Fine Wine |
| `TV_GLOVES (11)` | 2 | 0 | `abfp_gloves` | 12 Sets of Gauntlets [3,+0] |
| `TV_GOLD (35)` | 7 | 0 | `abfp_gems`, `abfp_gold_coins` | 225 gold pieces worth of silver |
| `TV_HAFTED (7)` | 20 | 0 | `abfp_flail`, `abfp_mace` | a Flail (2d6) (+5,+7) {??} |
| `TV_HARD_ARMOR (17)` | 5 | 0 | `abfp_plate_armor` | Bar Chain Mail |
| `TV_HELM (12)` | 12 | 0 | `abfp_helm` | a Hard Leather Cap |
| `TV_LIGHT (19)` | 6 | 0 | `Lantern_01`, `abfp_phial`, `abfp_torch_hand` | 40 Wooden Torches (5000 turns) |
| `TV_MAGIC_BOOK (30)` | 4 | 0 | `abfp_spellbook` | 40 Books of Magic Spells [Attacks and Knowledge] |
| `TV_MUSHROOM (29)` | 3 | 0 | `abfp_item_mushroom` | 9 Mushrooms of Debility {unseen} |
| `TV_NATURE_BOOK (32)` | 4 | 0 | `abfp_spellbook` | 40 Books of Nature Magics [Gifts of Nature] |
| `TV_POLEARM (8)` | 7 | 0 | `abfp_axe`, `abfp_scythe` | a Beaked Axe (2d6) |
| `TV_POTION (26)` | 32 | 0 | `abfp_potion` | 10 Potions of Heroism {unseen} |
| `TV_PRAYER_BOOK (31)` | 3 | 0 | `abfp_spellbook` | 40 Holy Books of Prayers [Cleansing Power] |
| `TV_RING (21)` | 20 | 0 | `abfp_ring` | a Beryl Ring |
| `TV_ROD (24)` | 6 | 0 | `abfp_rod` | a Chromium Rod |
| `TV_SCROLL (25)` | 32 | 0 | `abfp_scroll` | 11 Scrolls of Monster Confusion {unseen} |
| `TV_SHADOW_BOOK (33)` | 4 | 0 | `abfp_spellbook` | 40 Necromantic Tomes [Dark Rituals] |
| `TV_SHIELD (14)` | 17 | 0 | `abfp_shield` | 9 Leather Shields [8,+0] |
| `TV_SHOT (2)` | 5 | 0 | `abfp_shot_pouch` | 19 Mithril Shots (2d4) |
| `TV_SOFT_ARMOR (16)` | 9 | 0 | `abfp_leather_armor` | 11 Soft Leather Armours [8,+0] |
| `TV_STAFF (22)` | 13 | 0 | `abfp_staff` | 2 Staves of Mapping (19 charges) {unseen} |
| `TV_SWORD (9)` | 7 | 0 | `abfp_dagger`, `antique_estoc` | a Blade of Chaos (6d5) |
| `TV_WAND (23)` | 10 | 0 | `abfp_wand` | 2 Wands of Magic Missile (25 charges) {unseen} |

## 6. First-Person ViewModel Coverage

| ViewModel Archetype | Sightings | Sample Items |
|---------------------|----------:|--------------|
| `AXE` | 121 | a Lochaber Axe (3d8), a Lochaber Axe (3d8) (+6,+2), a Beaked Axe (2d6) |
| `BOW` | 1 | a Short Bow (x2) |
| `DAGGER` | 5875 | a Dagger (1d4) (+0,+0), a Dagger (1d4), a Dagger (1d4) (-1,-1) |
| `FLAIL` | 2444 | a Two-Handed Great Flail (3d6), a Two-Handed Great Flail (3d6) (+5,+3), a Two-Handed Great Flail (3d6) (+17,+11) {??} |
| `LIGHT_ARTIFACT` | 8 | a Phial, the Phial of Galadriel {??} |
| `LIGHT_LANTERN_DEFAULT` | 12 | a Lantern (7500 turns) |
| `LIGHT_TORCH` | 11066 | a Wooden Torch (5000 turns), 40 Wooden Torches (5000 turns), a Wooden Torch (4999 turns) |
| `MACE` | 33 | a Maul (4d4), a Maul (4d4) (+6,+12) {??}, a Lucerne Hammer (2d5) |
| `PICKAXE` | 28 | 40 Shovels (1d2) (+0,+0), 40 Picks (1d3) (+0,+0), a Pick (1d3) |
| `SPEAR` | 2 | an Awl-Pike (1d8), a Glaive (2d6) |
| `SWORD_DEFAULT` | 59 | a Zweihander (3d6), a Short Sword (1d7), a Cutlass (1d8) |

## 7. Full Angband 4.2.6 DL 0–100 Gamedata Visual Cross-Check

Audited all `623` monsters and `363` objects defined for `DL 0..100` in Angband 4.2.6 `lib/gamedata/` (including species that did not spawn in this RNG seed):

- **Default-Graphics Monster Fallbacks:** None (0)
- **Default-Graphics Object Fallbacks:** None (0)
