# Angband: First Person — Automated Playtest & Graphics Anomaly Report

- **Generated (UTC):** `2026-12-10T07:25:16.374615+00:00`
- **Hero:** `TestBot` (Dwarf Warrior), Final Level `50`, HP `863/863`, Gold `1013310`
- **Depths Reached:** `DL 0` -> **`DL 100`** (Target: `DL 100`, Explored Target Depth: `True`)
- **Run Stats:** `5813` commands in `28.57s` | `402` monsters slain | `0` deaths | `7` town shops visited | `8` saves verified
- **Host Latency:** avg `2.86 ms`, p95 `5.18 ms`, max `54.95 ms`
- **Visual Coverage:** `397` unique creatures (`0` default-graphics fallbacks), `263` unique item kinds/stacks (`0` default-graphics fallbacks)
- **Total Unique Findings:** **0** (None)

## 1. Level-by-Level Playthrough Summary

| Depth | Turns | Tiles Visited | Known Tiles | Down Stairs | Monsters Seen | Items Seen | Hero Lv | End HP | Gold |
|------:|------:|--------------:|------------:|------------:|--------------:|-----------:|--------:|-------:|-----:|
| DL 0 (Town) | 87 | 76 | 1508 | 1 | 4 | 0 | 1 | 21/21 | 41 |
| DL 1 (50ft) | 48 | 40 | 1039 | 0 | 2 | 3 | 50 | 863/863 | 1000120 |
| DL 2 (100ft) | 41 | 40 | 1225 | 0 | 2 | 2 | 50 | 863/863 | 1000120 |
| DL 3 (150ft) | 52 | 40 | 1177 | 0 | 0 | 0 | 50 | 863/863 | 1000120 |
| DL 4 (200ft) | 41 | 40 | 1221 | 0 | 4 | 0 | 50 | 863/863 | 1000120 |
| DL 5 (250ft) | 41 | 40 | 1272 | 0 | 3 | 0 | 50 | 863/863 | 1000120 |
| DL 6 (300ft) | 40 | 40 | 1244 | 0 | 0 | 2 | 50 | 863/863 | 1000310 |
| DL 7 (350ft) | 61 | 40 | 1044 | 1 | 7 | 0 | 50 | 863/863 | 1000310 |
| DL 8 (400ft) | 46 | 40 | 874 | 0 | 0 | 0 | 50 | 863/863 | 1000310 |
| DL 9 (450ft) | 48 | 40 | 1065 | 0 | 1 | 1 | 50 | 863/863 | 1000310 |
| DL 10 (500ft) | 54 | 32 | 1112 | 0 | 5 | 1 | 50 | 863/863 | 1000310 |
| DL 11 (550ft) | 41 | 40 | 1156 | 0 | 3 | 2 | 50 | 863/863 | 1000310 |
| DL 12 (600ft) | 35 | 22 | 731 | 0 | 3 | 1 | 50 | 863/863 | 1000310 |
| DL 13 (650ft) | 44 | 40 | 941 | 0 | 2 | 2 | 50 | 863/863 | 1000310 |
| DL 14 (700ft) | 68 | 40 | 1098 | 0 | 13 | 11 | 50 | 863/863 | 1000815 |
| DL 15 (750ft) | 41 | 40 | 1260 | 0 | 3 | 1 | 50 | 863/863 | 1000815 |
| DL 16 (800ft) | 51 | 40 | 975 | 0 | 1 | 0 | 50 | 863/863 | 1000815 |
| DL 17 (850ft) | 42 | 40 | 1260 | 0 | 0 | 2 | 50 | 863/863 | 1000815 |
| DL 18 (900ft) | 52 | 40 | 1126 | 0 | 7 | 5 | 50 | 863/863 | 1001095 |
| DL 19 (950ft) | 41 | 40 | 1260 | 0 | 4 | 0 | 50 | 863/863 | 1001095 |
| DL 20 (1000ft) | 40 | 40 | 1191 | 0 | 5 | 0 | 50 | 863/863 | 1001095 |
| DL 21 (1050ft) | 40 | 40 | 1186 | 0 | 0 | 0 | 50 | 863/863 | 1001095 |
| DL 22 (1100ft) | 70 | 40 | 1156 | 1 | 7 | 2 | 50 | 863/863 | 1001240 |
| DL 23 (1150ft) | 40 | 40 | 1237 | 0 | 5 | 2 | 50 | 863/863 | 1001240 |
| DL 24 (1200ft) | 47 | 40 | 989 | 0 | 8 | 2 | 50 | 863/863 | 1001680 |
| DL 25 (1250ft) | 44 | 40 | 1107 | 0 | 2 | 1 | 50 | 863/863 | 1001680 |
| DL 26 (1300ft) | 56 | 40 | 1280 | 0 | 15 | 6 | 50 | 863/863 | 1002165 |
| DL 27 (1350ft) | 47 | 40 | 1228 | 0 | 3 | 2 | 50 | 863/863 | 1002535 |
| DL 28 (1400ft) | 46 | 40 | 939 | 0 | 3 | 2 | 50 | 863/863 | 1002535 |
| DL 29 (1450ft) | 44 | 40 | 1160 | 0 | 12 | 3 | 50 | 863/863 | 1003300 |
| DL 30 (1500ft) | 45 | 40 | 979 | 0 | 8 | 5 | 50 | 863/863 | 1003300 |
| DL 31 (1550ft) | 48 | 40 | 1245 | 0 | 11 | 0 | 50 | 863/863 | 1003300 |
| DL 32 (1600ft) | 67 | 40 | 967 | 0 | 12 | 2 | 50 | 863/863 | 1003725 |
| DL 33 (1650ft) | 43 | 40 | 912 | 0 | 1 | 2 | 50 | 863/863 | 1003725 |
| DL 34 (1700ft) | 68 | 40 | 1530 | 1 | 3 | 1 | 50 | 863/863 | 1003725 |
| DL 35 (1750ft) | 66 | 35 | 891 | 0 | 8 | 4 | 50 | 863/863 | 1003975 |
| DL 36 (1800ft) | 56 | 40 | 1222 | 0 | 1 | 0 | 50 | 863/863 | 1003975 |
| DL 37 (1850ft) | 57 | 40 | 1225 | 0 | 10 | 2 | 50 | 863/863 | 1003975 |
| DL 38 (1900ft) | 60 | 41 | 904 | 1 | 1 | 7 | 50 | 863/863 | 1003975 |
| DL 39 (1950ft) | 36 | 14 | 656 | 0 | 13 | 5 | 50 | 863/863 | 1004490 |
| DL 40 (2000ft) | 48 | 40 | 966 | 0 | 8 | 6 | 50 | 863/863 | 1004490 |
| DL 41 (2050ft) | 57 | 37 | 1197 | 0 | 6 | 0 | 50 | 863/863 | 1004490 |
| DL 42 (2100ft) | 52 | 40 | 1260 | 0 | 7 | 1 | 50 | 863/863 | 1004490 |
| DL 43 (2150ft) | 45 | 40 | 1260 | 0 | 2 | 4 | 50 | 863/863 | 1004490 |
| DL 44 (2200ft) | 51 | 40 | 1050 | 0 | 9 | 0 | 50 | 863/863 | 1004490 |
| DL 45 (2250ft) | 27 | 6 | 546 | 0 | 5 | 3 | 50 | 863/863 | 1004490 |
| DL 46 (2300ft) | 38 | 9 | 609 | 0 | 7 | 3 | 50 | 863/863 | 1004490 |
| DL 47 (2350ft) | 45 | 40 | 1112 | 0 | 2 | 3 | 50 | 863/863 | 1004950 |
| DL 48 (2400ft) | 47 | 40 | 1110 | 0 | 4 | 0 | 50 | 863/863 | 1004950 |
| DL 49 (2450ft) | 41 | 40 | 1224 | 0 | 2 | 0 | 50 | 863/863 | 1004950 |
| DL 50 (2500ft) | 52 | 40 | 963 | 0 | 5 | 3 | 50 | 863/863 | 1004950 |
| DL 51 (2550ft) | 86 | 16 | 638 | 0 | 6 | 3 | 50 | 863/863 | 1004950 |
| DL 52 (2600ft) | 41 | 40 | 1057 | 0 | 5 | 0 | 50 | 863/863 | 1004950 |
| DL 53 (2650ft) | 68 | 40 | 1173 | 1 | 6 | 1 | 50 | 863/863 | 1005330 |
| DL 54 (2700ft) | 73 | 38 | 1218 | 0 | 9 | 5 | 50 | 863/863 | 1006675 |
| DL 55 (2750ft) | 95 | 5 | 632 | 0 | 17 | 7 | 50 | 863/863 | 1006675 |
| DL 56 (2800ft) | 44 | 40 | 1046 | 0 | 16 | 0 | 50 | 863/863 | 1006675 |
| DL 57 (2850ft) | 18 | 7 | 567 | 1 | 4 | 5 | 50 | 863/863 | 1006985 |
| DL 58 (2900ft) | 95 | 7 | 706 | 0 | 14 | 3 | 50 | 813/813 | 1006985 |
| DL 59 (2950ft) | 58 | 14 | 714 | 0 | 3 | 1 | 50 | 813/813 | 1006985 |
| DL 60 (3000ft) | 95 | 5 | 525 | 0 | 18 | 30 | 50 | 863/863 | 1006985 |
| DL 61 (3050ft) | 95 | 2 | 462 | 0 | 15 | 3 | 50 | 863/863 | 1006985 |
| DL 62 (3100ft) | 44 | 40 | 770 | 0 | 0 | 0 | 50 | 863/863 | 1006985 |
| DL 63 (3150ft) | 47 | 19 | 755 | 0 | 10 | 1 | 50 | 863/863 | 1006985 |
| DL 64 (3200ft) | 95 | 7 | 567 | 0 | 11 | 4 | 50 | 863/863 | 1006985 |
| DL 65 (3250ft) | 15 | 3 | 483 | 0 | 8 | 0 | 50 | 863/863 | 1006985 |
| DL 66 (3300ft) | 86 | 9 | 653 | 0 | 20 | 4 | 50 | 838/838 | 1007410 |
| DL 67 (3350ft) | 80 | 16 | 718 | 1 | 18 | 5 | 50 | 863/863 | 1007705 |
| DL 68 (3400ft) | 40 | 40 | 1241 | 0 | 3 | 0 | 50 | 863/863 | 1007705 |
| DL 69 (3450ft) | 46 | 40 | 1174 | 0 | 4 | 2 | 50 | 863/863 | 1007705 |
| DL 70 (3500ft) | 15 | 4 | 504 | 0 | 1 | 0 | 50 | 863/863 | 1007705 |
| DL 71 (3550ft) | 95 | 17 | 777 | 0 | 11 | 27 | 48 | 831/831 | 1007705 |
| DL 72 (3600ft) | 54 | 13 | 713 | 0 | 15 | 5 | 50 | 863/863 | 1008175 |
| DL 73 (3650ft) | 95 | 2 | 462 | 0 | 21 | 4 | 50 | 588/588 | 1008175 |
| DL 74 (3700ft) | 29 | 2 | 462 | 0 | 2 | 0 | 50 | 863/863 | 1008175 |
| DL 75 (3750ft) | 69 | 40 | 1143 | 0 | 7 | 3 | 50 | 863/863 | 1010055 |
| DL 76 (3800ft) | 48 | 40 | 1095 | 0 | 5 | 2 | 50 | 863/863 | 1010605 |
| DL 77 (3850ft) | 95 | 7 | 1031 | 0 | 67 | 18 | 50 | 863/863 | 1010605 |
| DL 78 (3900ft) | 95 | 16 | 756 | 0 | 28 | 13 | 50 | 863/863 | 1010605 |
| DL 79 (3950ft) | 20 | 7 | 968 | 0 | 3 | 0 | 50 | 863/863 | 1010605 |
| DL 80 (4000ft) | 53 | 26 | 888 | 0 | 2 | 3 | 50 | 863/863 | 1010605 |
| DL 81 (4050ft) | 96 | 1 | 441 | 0 | 13 | 4 | 50 | 863/863 | 1010605 |
| DL 82 (4100ft) | 40 | 40 | 1254 | 0 | 1 | 0 | 50 | 863/863 | 1010605 |
| DL 83 (4150ft) | 95 | 28 | 1008 | 0 | 5 | 0 | 50 | 863/863 | 1010605 |
| DL 84 (4200ft) | 24 | 12 | 675 | 0 | 7 | 2 | 50 | 863/863 | 1011560 |
| DL 85 (4250ft) | 35 | 11 | 777 | 1 | 17 | 0 | 50 | 863/863 | 1011560 |
| DL 86 (4300ft) | 40 | 40 | 1238 | 0 | 0 | 0 | 50 | 863/863 | 1011560 |
| DL 87 (4350ft) | 61 | 29 | 1394 | 0 | 13 | 0 | 50 | 863/863 | 1011560 |
| DL 88 (4400ft) | 40 | 40 | 1222 | 0 | 0 | 0 | 50 | 863/863 | 1011560 |
| DL 89 (4450ft) | 32 | 12 | 672 | 0 | 1 | 0 | 50 | 863/863 | 1011560 |
| DL 90 (4500ft) | 50 | 30 | 1006 | 0 | 6 | 0 | 50 | 863/863 | 1011560 |
| DL 91 (4550ft) | 21 | 9 | 609 | 0 | 7 | 0 | 50 | 863/863 | 1011560 |
| DL 92 (4600ft) | 65 | 39 | 1071 | 0 | 18 | 2 | 50 | 863/863 | 1013310 |
| DL 93 (4650ft) | 95 | 13 | 1262 | 0 | 35 | 6 | 50 | 863/863 | 1013310 |
| DL 94 (4700ft) | 21 | 6 | 546 | 0 | 4 | 1 | 50 | 863/863 | 1013310 |
| DL 95 (4750ft) | 95 | 9 | 609 | 0 | 4 | 0 | 50 | 625/625 | 1013310 |
| DL 96 (4800ft) | 27 | 8 | 588 | 0 | 4 | 0 | 50 | 863/863 | 1013310 |
| DL 97 (4850ft) | 96 | 40 | 1220 | 0 | 24 | 6 | 50 | 863/863 | 1013310 |
| DL 98 (4900ft) | 95 | 20 | 783 | 0 | 19 | 3 | 50 | 788/788 | 1013310 |
| DL 99 (4950ft) | 59 | 19 | 785 | 0 | 15 | 0 | 50 | 863/863 | 1013310 |
| DL 100 (5000ft) | 96 | 20 | 843 | 0 | 39 | 1 | 50 | 863/863 | 1013310 |

## 2. Graphics Anomalies & Default-Graphics Findings (0)

No graphics anomalies or default-graphics fallbacks detected.

## 3. Gameplay, Protocol & Stability Issues (0)

No gameplay, protocol, or state-invariant issues detected across the run.

## 4. Encountered Creatures Visual Resolution (397)

| Monster | Kind ID | Depths | Resolved Mesh | Matched Keyword | Status |
|---------|--------:|--------|---------------|-----------------|--------|
| 2-headed hydra | 217 | DL55,DL71 | `abfp_hydra` | `hydra` | OK |
| 3-headed hydra | 240 | DL60,DL71 | `abfp_hydra` | `hydra` | OK |
| 4-headed hydra | 275 | DL60,DL71,DL77 | `abfp_hydra` | `hydra` | OK |
| 5-headed hydra | 311 | DL37,DL60,DL71,DL73,DL77 | `abfp_hydra` | `hydra` | OK |
| 6-headed hydra | 430 | DL60,DL71 | `abfp_hydra` | `hydra` | OK |
| 7-headed hydra | 436 | DL60,DL71,DL77,DL81,DL100 | `abfp_hydra` | `hydra` | OK |
| 8-headed hydra | 467 | DL60,DL71,DL90 | `abfp_hydra` | `hydra` | OK |
| 9-headed hydra | 526 | DL60,DL71,DL77 | `abfp_hydra` | `hydra` | OK |
| abyss spider | 425 | DL73 | `cc0_spider` | `spider` | OK |
| abyss worm mass | 289 | DL24 | `abfp_worm_mass` | `worm mass` | OK |
| acolyte | 38 | DL76 | `abfp_apprentice` | `acolyte` | OK |
| Adunaphel the Quiet | 590 | DL91,DL97 | `abfp_archlich` | `adunaphel` | OK |
| aether hound | 578 | DL85,DL98 | `cc0_wolf` | `hound` | OK |
| air hound | 242 | DL48,DL77 | `cc0_wolf` | `hound` | OK |
| Akhorahil the Blind | 592 | DL80,DL98 | `abfp_archlich` | `akhorahil` | OK |
| Ancalagon the Black | 610 | DL97 | `cc0_crystal_dragon` | `ancalagon` | OK |
| ancient black dragon | 499 | DL64,DL77,DL78,DL80,DL87,DL97 | `cc0_dragon` | `dragon` | OK |
| ancient blue dragon | 490 | DL51,DL67,DL73,DL77 | `cc0_dragon` | `dragon` | OK |
| ancient gold dragon | 501 | DL56,DL67,DL74,DL87,DL98 | `cc0_dragon` | `dragon` | OK |
| ancient green dragon | 492 | DL69,DL84,DL99 | `cc0_dragon` | `dragon` | OK |
| ancient multi-hued dragon | 510 | DL58,DL59,DL78 | `cc0_dragon` | `dragon` | OK |
| ancient red dragon | 500 | DL58,DL65,DL66,DL71,DL72,DL73,DL77,DL78,DL96 | `cc0_dragon` | `dragon` | OK |
| ancient spider | 483 | DL58 | `cc0_spider` | `spider` | OK |
| ancient white dragon | 491 | DL51,DL77,DL78,DL96 | `cc0_dragon` | `dragon` | OK |
| apprentice | 39 | DL76 | `abfp_apprentice` | `apprentice` | OK |
| Ar-Pharazôn the Golden | 521 | DL78 | `kaykit_knight` | `ar-pharazôn` | OK |
| archlich | 543 | DL73,DL77,DL81,DL85,DL97 | `abfp_archlich` | `archlich` | OK |
| baby black dragon | 134 | DL54 | `cc0_baby_dragon` | `baby` | OK |
| baby blue dragon | 131 | DL50 | `cc0_baby_dragon` | `baby` | OK |
| baby multi-hued dragon | 157 | DL75,DL100 | `cc0_baby_dragon` | `baby` | OK |
| barbazu | 522 | DL56,DL64,DL92,DL100 | `abfp_greater_demon` | `barbazu` | OK |
| basilisk | 317 | DL30,DL100 | `cc0_hydra` | `basilisk` | OK |
| Beorn, the Shape-Changer | 321 | DL32,DL35 | `cc0_bear` | `beorn` | OK |
| berserker | 476 | DL46,DL66,DL72 | `kaykit_barbarian` | `berserker` | OK |
| Bert the Stone Troll | 342 | DL30 | `abfp_troll` | `troll` | OK |
| bile demon | 537 | DL58,DL78,DL93,DL97,DL100 | `quaternius_demon` | `demon` | OK |
| Bill the Stone Troll | 343 | DL30 | `abfp_troll` | `troll` | OK |
| black knight | 312 | DL35,DL53 | `kaykit_knight` | `knight` | OK |
| black naga | 58 | DL23 | `abfp_naga` | `naga` | OK |
| black ogre | 193 | DL22,DL55 | `quaternius_blue_demon` | `ogre` | OK |
| black ooze | 266 | DL77 | `abfp_slime_jelly` | `ooze` | OK |
| black reaver | 577 | DL85,DL93,DL100 | `abfp_morgoth` | `black reaver` | OK |
| black wraith | 488 | DL64,DL77,DL82,DL93 | `abfp_lich` | `wraith` | OK |
| black-hearted huorn | 455 | DL66 | `cc0_forest_monster` | `huorn` | OK |
| blackguard | 223 | DL19,DL24,DL46,DL63 | `kaykit_knight` | `blackguard` | OK |
| blood falcon | 237 | DL55,DL60,DL61 | `cc0_eagle` | `falcon` | OK |
| blue worm mass | 77 | DL4,DL18 | `abfp_worm_mass` | `worm mass` | OK |
| blue yeek | 46 | DL10,DL14,DL15 | `abfp_yeek` | `yeek` | OK |
| bodak | 402 | DL97 | `quaternius_demon` | `bodak` | OK |
| boil-covered wretch | 6 | DL0 | `abfp_townsfolk` | `wretch` | OK |
| Boldor, King of the Yeeks | 180 | DL14 | `abfp_yeek` | `yeek` | OK |
| Bolg, Son of Azog | 239 | DL67 | `abfp_uruk_captain` | `bolg` | OK |
| bone golem | 556 | DL64,DL97,DL98 | `cc0_stone_golem` | `golem` | OK |
| brigand | 269 | DL72 | `kaykit_rogue_hooded` | `brigand` | OK |
| Brodda, the Easterling | 137 | DL97 | `abfp_soldier` | `easterling` | OK |
| bronze golem | 582 | DL78,DL97 | `cc0_stone_golem` | `golem` | OK |
| brown mold | 96 | DL24 | `abfp_mold` | `mold` | OK |
| Carcharoth, the Jaws of Thirst | 615 | DL97 | `cc0_wolf` | `carcharoth` | OK |
| carrion crawler | 287 | DL22 | `abfp_centipede` | `carrion crawler` | OK |
| catoblepas | 326 | DL63 | `cc0_auroch` | `catoblepas` | OK |
| cave bear | 140 | DL32,DL35 | `cc0_bear` | `bear` | OK |
| cave lizard | 70 | DL10 | `cc0_reptile_croc` | `lizard` | OK |
| cave ogre | 295 | DL37,DL55 | `quaternius_blue_demon` | `ogre` | OK |
| cave orc | 104 | DL7,DL14,DL32,DL44,DL67 | `quaternius_orc` | `orc` | OK |
| cave spider | 50 | DL73 | `cc0_spider` | `spider` | OK |
| cave troll | 361 | DL54,DL77,DL78 | `abfp_troll` | `troll` | OK |
| chaos drake | 365 | DL40 | `cc0_wyvern` | `drake` | OK |
| chaos hound | 542 | DL73,DL98 | `cc0_wolf` | `hound` | OK |
| chaos vortex | 511 | DL77 | `abfp_vortex` | `vortex` | OK |
| clear hound | 203 | DL23,DL100 | `cc0_wolf` | `hound` | OK |
| cloud giant | 395 | DL42,DL56,DL60 | `abfp_giant` | `cloud giant` | OK |
| cold hound | 226 | DL40,DL48,DL53 | `cc0_wolf` | `hound` | OK |
| copperhead snake | 91 | DL7 | `abfp_cobra` | `snake` | OK |
| craban | 213 | DL61 | `cc0_raven` | `craban` | OK |
| creeping mithril coins | 182 | DL28 | `kk_creeping_coins` | `creeping` | OK |
| crow | 52 | DL61 | `cc0_raven` | `crow` | OK |
| crow of Durthang | 103 | DL55,DL61 | `cc0_raven` | `crow` | OK |
| cutpurse | 37 | DL2,DL76 | `kaykit_rogue_hooded` | `cutpurse` | OK |
| cyclops | 477 | DL66,DL77 | `abfp_giant` | `cyclops` | OK |
| death drake | 493 | DL51 | `cc0_wyvern` | `drake` | OK |
| death knight | 419 | DL68,DL77 | `abfp_lich` | `death knight` | OK |
| death mold | 482 | DL48,DL52,DL61 | `abfp_mold` | `mold` | OK |
| demilich | 515 | DL64,DL76,DL77,DL93,DL98 | `abfp_archlich` | `demilich` | OK |
| demonologist | 405 | DL56 | `abfp_sorcerer` | `demonologist` | OK |
| disenchanter eye | 89 | DL26 | `abfp_floating_eye` | `eye` | OK |
| disenchanter mold | 149 | DL66 | `abfp_mold` | `mold` | OK |
| displacer beast | 293 | DL96 | `cc0_sabertooth` | `displacer` | OK |
| doombat | 357 | DL94 | `cc0_vampire_bat` | `doombat` | OK |
| dracolich | 519 | DL56,DL58,DL77,DL90,DL93,DL97 | `cc0_dragon` | `dracolich` | OK |
| dracolisk | 520 | DL87 | `abfp_hydra` | `dracolisk` | OK |
| draconic quylthulg | 474 | DL77 | `cc0_horror_monster` | `quylthulg` | OK |
| Draugluin, Sire of All Werewolves | 605 | DL98 | `cc0_wolf` | `draugluin` | OK |
| dread | 468 | DL77,DL93 | `abfp_spirit` | `dread` | OK |
| dreadlord | 538 | DL64,DL77,DL93 | `abfp_archlich` | `dreadlord` | OK |
| dreadmaster | 516 | DL63,DL67,DL72,DL77,DL83,DL91,DL93 | `abfp_archlich` | `dreadmaster` | OK |
| druid | 184 | DL16 | `abfp_priest` | `druid` | OK |
| Dwar, Dog Lord of Waw | 603 | DL95,DL98 | `abfp_archlich` | `dwar` | OK |
| earth hound | 241 | DL31,DL42 | `cc0_wolf` | `hound` | OK |
| Easterling champion | 267 | DL23,DL29,DL41,DL63,DL66,DL100 | `abfp_soldier` | `easterling` | OK |
| elder vampire | 528 | DL67,DL93,DL97 | `kaykit_skeleton_rogue` | `vampire` | OK |
| emperor wight | 416 | DL52,DL93,DL94 | `abfp_archlich` | `emperor wight` | OK |
| energy hound | 227 | DL42,DL97 | `cc0_wolf` | `hound` | OK |
| energy vortex | 331 | DL61,DL71 | `abfp_vortex` | `vortex` | OK |
| ethereal dragon | 495 | DL52,DL63 | `cc0_crystal_dragon` | `ethereal dragon` | OK |
| ethereal drake | 368 | DL39,DL40,DL83 | `cc0_wyvern` | `drake` | OK |
| etten | 424 | DL60 | `abfp_troll` | `etten` | OK |
| evil eye | 231 | DL26 | `abfp_floating_eye` | `eye` | OK |
| eye druj | 549 | DL64,DL77,DL81,DL84,DL93,DL94 | `abfp_floating_eye` | `eye` | OK |
| Eöl, the Dark Elf | 489 | DL49,DL65,DL72,DL92 | `abfp_archer` | `elf` | OK |
| Feagwath, the Undead Sorcerer | 586 | DL85 | `abfp_archlich` | `feagwath` | OK |
| filthy street urchin | 1 | DL0 | `abfp_townsfolk` | `urchin` | OK |
| fire giant | 332 | DL30,DL56,DL60,DL87 | `abfp_giant` | `fire giant` | OK |
| fire hound | 225 | DL56,DL60,DL87 | `cc0_wolf` | `hound` | OK |
| fire vortex | 255 | DL28,DL31 | `abfp_vortex` | `vortex` | OK |
| flesh golem | 189 | DL75,DL87 | `cc0_stone_golem` | `golem` | OK |
| floating eye | 27 | DL26 | `abfp_floating_eye` | `eye` | OK |
| forest troll | 215 | DL77 | `abfp_troll` | `troll` | OK |
| forest wight | 272 | DL23,DL24,DL31,DL54 | `kaykit_skeleton_mage` | `wight` | OK |
| frost giant | 309 | DL48,DL53,DL75 | `cc0_yeti` | `frost giant` | OK |
| fruit bat | 31 | DL2 | `cc0_vampire_bat` | `bat` | OK |
| Fundin Bluecloak | 529 | DL61,DL96 | `abfp_soldier` | `fundin` | OK |
| fury | 593 | DL81,DL83,DL93,DL97,DL100 | `abfp_greater_demon` | `fury` | OK |
| Fëanorian raider | 548 | DL91 | `kaykit_rogue` | `raider` | OK |
| gallant | 72 | DL22 | `abfp_soldier` | `gallant` | OK |
| gauth | 406 | DL26,DL42,DL66 | `abfp_beholder` | `gauth` | OK |
| gelugon | 560 | DL78,DL81,DL97,DL100 | `abfp_greater_demon` | `gelugon` | OK |
| ghast | 341 | DL72 | `cc0_zombie` | `ghast` | OK |
| ghost | 345 | DL34,DL35,DL55,DL93,DL99,DL100 | `abfp_spirit` | `ghost` | OK |
| ghoul | 298 | DL77,DL100 | `kaykit_skeleton_minion` | `ghoul` | OK |
| giant army ant | 337 | DL43,DL77,DL97 | `abfp_ant` | `ant` | OK |
| giant black ant | 43 | DL77,DL97 | `abfp_ant` | `ant` | OK |
| giant black scorpion | 324 | DL69,DL73 | `abfp_scorpion` | `scorpion` | OK |
| giant blue ant | 336 | DL77,DL97 | `abfp_ant` | `ant` | OK |
| giant fire ant | 390 | DL77,DL97 | `abfp_ant` | `ant` | OK |
| giant fire tick | 294 | DL22,DL60,DL73 | `abfp_louse_beetle` | `tick` | OK |
| giant grey ant | 291 | DL77,DL97 | `abfp_ant` | `ant` | OK |
| giant red ant | 136 | DL77,DL97 | `abfp_ant` | `ant` | OK |
| giant roc | 440 | DL55,DL60,DL61,DL93 | `cc0_phoenix` | `roc` | OK |
| giant salamander | 119 | DL51 | `cc0_reptile_croc` | `salamander` | OK |
| giant silver ant | 271 | DL77,DL97 | `abfp_ant` | `ant` | OK |
| giant spider | 141 | DL25 | `cc0_spider` | `spider` | OK |
| giant tan bat | 205 | DL37,DL85 | `cc0_vampire_bat` | `bat` | OK |
| giant white ant | 63 | DL77,DL97 | `abfp_ant` | `ant` | OK |
| giant white louse | 57 | DL51 | `abfp_louse_beetle` | `louse` | OK |
| giant white mouse | 23 | DL7 | `cc0_mouse` | `mouse` | OK |
| giant yellow centipede | 19 | DL5,DL22 | `abfp_centipede` | `centipede` | OK |
| giant yellow scorpion | 263 | DL52 | `abfp_scorpion` | `scorpion` | OK |
| glabrezu | 463 | DL65,DL78,DL97,DL100 | `abfp_greater_demon` | `glabrezu` | OK |
| Gorbag, the Orc Captain | 233 | DL32,DL44 | `abfp_uruk_captain` | `orc captain` | OK |
| gorgimaera | 306 | DL49 | `cc0_griffin` | `gorgimaera` | OK |
| gorgon | 485 | DL60,DL72,DL100 | `abfp_naga` | `gorgon` | OK |
| Gothmog, the High Captain of Balrogs | 618 | DL97,DL99,DL100 | `abfp_balrog` | `balrog` | OK |
| grand master mystic | 524 | DL73 | `abfp_priest` | `mystic` | OK |
| grave wight | 338 | DL40,DL67,DL81,DL93,DL100 | `kaykit_skeleton_mage` | `wight` | OK |
| gravity hound | 386 | DL73 | `cc0_wolf` | `hound` | OK |
| great bile wyrm | 572 | DL77 | `cc0_dragon` | `wyrm` | OK |
| great crystal drake | 494 | DL77 | `cc0_wyvern` | `drake` | OK |
| great hell wyrm | 571 | DL77,DL87,DL97 | `cc0_dragon` | `wyrm` | OK |
| great ice wyrm | 562 | DL97 | `cc0_dragon` | `wyrm` | OK |
| great storm wyrm | 561 | DL77,DL94,DL97,DL99 | `cc0_dragon` | `wyrm` | OK |
| great swamp wyrm | 563 | DL76,DL77,DL87,DL100 | `cc0_dragon` | `wyrm` | OK |
| great wyrm of annihilation | 594 | DL92,DL98 | `cc0_crystal_dragon` | `great wyrm` | OK |
| great wyrm of balance | 600 | DL85,DL100 | `cc0_crystal_dragon` | `great wyrm` | OK |
| great wyrm of chaos | 579 | DL74,DL77 | `cc0_crystal_dragon` | `great wyrm` | OK |
| great wyrm of law | 580 | DL77,DL97,DL100 | `cc0_crystal_dragon` | `great wyrm` | OK |
| great wyrm of many colours | 601 | DL97 | `cc0_crystal_dragon` | `great wyrm` | OK |
| great wyrm of thunder | 573 | DL100 | `cc0_crystal_dragon` | `great wyrm` | OK |
| greater Balrog | 608 | DL97,DL99,DL100 | `abfp_balrog` | `balrog` | OK |
| greater demonic quylthulg | 566 | DL81 | `cc0_horror_monster` | `quylthulg` | OK |
| greater rotting quylthulg | 568 | DL97 | `cc0_horror_monster` | `quylthulg` | OK |
| greater titan | 550 | DL79 | `abfp_giant` | `greater titan` | OK |
| green elf archer | 323 | DL96 | `abfp_archer` | `archer` | OK |
| green glutton ghost | 84 | DL5,DL11,DL81,DL100 | `abfp_spirit` | `ghost` | OK |
| green jelly | 85 | DL58 | `abfp_slime_jelly` | `jelly` | OK |
| grey icky thing | 88 | DL9 | `abfp_slime_jelly` | `icky` | OK |
| grey wraith | 478 | DL59,DL77,DL81,DL93,DL95 | `abfp_lich` | `wraith` | OK |
| griffon | 201 | DL24 | `cc0_griffin` | `griffon` | OK |
| Grip, Farmer Maggot's Dog | 47 | DL46 | `cc0_town_dog` | `dog` | OK |
| Grishnákh, the Hill Orc | 146 | DL14 | `quaternius_orc` | `orc` | OK |
| grizzly bear | 212 | DL32,DL35,DL65 | `cc0_bear` | `bear` | OK |
| guardian naga | 195 | DL45 | `abfp_naga` | `naga` | OK |
| hairy mold | 148 | DL15 | `abfp_mold` | `mold` | OK |
| half-orc | 198 | DL26 | `quaternius_orc` | `orc` | OK |
| hand druj | 525 | DL65,DL77,DL93 | `kaykit_skeleton_mage` | `hand druj` | OK |
| Harowen the Black Hand | 505 | DL53,DL79 | `kaykit_rogue_hooded` | `harowen` | OK |
| hasty ent | 507 | DL73 | `cc0_forest_monster` | `ent` | OK |
| hellhound | 454 | DL73,DL98 | `cc0_wolf` | `hellhound` | OK |
| hezrou | 509 | DL78,DL81 | `abfp_greater_demon` | `hezrou` | OK |
| hill giant | 284 | DL35 | `abfp_giant` | `hill giant` | OK |
| hill troll | 384 | DL39,DL44,DL54,DL92 | `abfp_troll` | `troll` | OK |
| hippogriff | 158 | DL12 | `cc0_griffin` | `hippogriff` | OK |
| Hoarmurath of Dir | 604 | DL84,DL85,DL95 | `abfp_archlich` | `hoarmurath` | OK |
| horned reaper | 569 | DL91,DL97,DL100 | `abfp_greater_demon` | `horned reaper` | OK |
| hound of Tindalos | 557 | DL73,DL91,DL98 | `cc0_wolf` | `hound` | OK |
| Huan, Wolfhound of the Valar | 614 | DL99 | `cc0_wolf` | `huan` | OK |
| huorn | 350 | DL73,DL78 | `cc0_forest_monster` | `huorn` | OK |
| Ibun, Son of Mîm | 273 | DL41 | `abfp_soldier` | `mîm` | OK |
| illusionist | 183 | DL39,DL72,DL100 | `kaykit_mage` | `illusionist` | OK |
| impact hound | 388 | DL30,DL63,DL66 | `cc0_wolf` | `hound` | OK |
| inertia hound | 387 | DL54 | `cc0_wolf` | `hound` | OK |
| ironfist priest | 169 | DL63 | `abfp_priest` | `priest` | OK |
| Itangast the Fire Drake | 508 | DL73 | `cc0_wyvern` | `drake` | OK |
| jabberwock | 554 | DL72 | `cc0_wyvern` | `jabberwock` | OK |
| Ji Indur Dawndeath | 599 | DL67,DL85,DL95,DL98 | `abfp_archlich` | `ji indur` | OK |
| Kavlax the Many-Headed | 453 | DL79 | `abfp_hydra` | `kavlax` | OK |
| Khamûl, the Black Easterling | 606 | DL85,DL91,DL97 | `abfp_archlich` | `khamûl` | OK |
| killer brown beetle | 178 | DL47 | `abfp_louse_beetle` | `beetle` | OK |
| killer fire beetle | 300 | DL50,DL67,DL77 | `abfp_louse_beetle` | `beetle` | OK |
| killer slicer beetle | 339 | DL77 | `abfp_louse_beetle` | `beetle` | OK |
| killer white beetle | 469 | DL58 | `abfp_louse_beetle` | `beetle` | OK |
| kobold | 32 | DL18,DL29 | `abfp_kobold` | `kobold` | OK |
| kobold archer | 79 | DL11,DL18,DL29 | `abfp_kobold_archer` | `kobold archer` | OK |
| kobold shaman | 69 | DL4,DL7,DL14,DL18,DL29 | `abfp_kobold_shaman` | `kobold shaman` | OK |
| Lagduf, the Snaga | 117 | DL97 | `quaternius_orc` | `snaga` | OK |
| large kobold | 86 | DL18,DL29 | `abfp_kobold` | `kobold` | OK |
| large white snake | 24 | DL4 | `abfp_cobra` | `snake` | OK |
| law drake | 366 | DL38,DL66,DL77 | `cc0_wyvern` | `drake` | OK |
| lesser Balrog | 487 | DL78,DL97,DL99,DL100 | `abfp_balrog` | `balrog` | OK |
| lesser titan | 523 | DL58 | `abfp_giant` | `lesser titan` | OK |
| lich | 378 | DL39,DL93,DL99 | `abfp_lich` | `lich` | OK |
| light hound | 196 | DL69 | `cc0_wolf` | `hound` | OK |
| Lokkak, the Ogre Chieftain | 383 | DL55 | `quaternius_blue_demon` | `ogre` | OK |
| Lorgan, Chief of the Easterlings | 404 | DL66 | `abfp_soldier` | `easterling` | OK |
| Lugdush, the Uruk | 252 | DL26,DL37 | `abfp_uruk_captain` | `uruk` | OK |
| Lungorthin, the Balrog of White Fire | 613 | DL93,DL97,DL99,DL100 | `abfp_balrog` | `balrog` | OK |
| Maeglin, the Traitor of Gondolin | 598 | DL97 | `kaykit_rogue_hooded` | `maeglin` | OK |
| mage | 314 | DL37 | `kaykit_mage` | `mage` | OK |
| Maia of Aulë | 532 | DL56,DL60 | `cc0_phoenix` | `maia` | OK |
| Maia of Nienna | 458 | DL46 | `cc0_phoenix` | `maia` | OK |
| Maia of Ulmo | 544 | DL78 | `cc0_phoenix` | `maia` | OK |
| Maia of Varda | 565 | DL92,DL96 | `cc0_phoenix` | `maia` | OK |
| Maia of Yavanna | 531 | DL84,DL92 | `cc0_phoenix` | `maia` | OK |
| manticore | 335 | DL85 | `cc0_griffin` | `manticore` | OK |
| marilith | 481 | DL78,DL97,DL100 | `abfp_greater_demon` | `marilith` | OK |
| master lich | 450 | DL41,DL55,DL58,DL69,DL83,DL85 | `abfp_archlich` | `master lich` | OK |
| master quylthulg | 584 | DL100 | `cc0_horror_monster` | `quylthulg` | OK |
| master thief | 376 | DL57 | `kaykit_rogue_hooded` | `thief` | OK |
| master vampire | 396 | DL43,DL55,DL61,DL67 | `kaykit_skeleton_rogue` | `vampire` | OK |
| master yeek | 167 | DL14,DL99 | `abfp_yeek` | `yeek` | OK |
| mature black dragon | 448 | DL54 | `cc0_dragon` | `dragon` | OK |
| mature blue dragon | 428 | DL45,DL50 | `cc0_dragon` | `dragon` | OK |
| mature gold dragon | 447 | DL68,DL77 | `cc0_dragon` | `dragon` | OK |
| mature green dragon | 429 | DL66 | `cc0_dragon` | `dragon` | OK |
| mature multi-hued dragon | 460 | DL75 | `cc0_dragon` | `dragon` | OK |
| mature red dragon | 446 | DL58 | `cc0_dragon` | `dragon` | OK |
| mature white dragon | 427 | DL72 | `cc0_dragon` | `dragon` | OK |
| metallic red centipede | 65 | DL10 | `abfp_centipede` | `centipede` | OK |
| mind flayer | 315 | DL42,DL45 | `cc0_horror_monster` | `mind flayer` | OK |
| minotaur | 441 | DL66,DL70 | `cc0_auroch` | `minotaur` | OK |
| Mirkwood spider | 238 | DL78 | `cc0_spider` | `spider` | OK |
| moaning spirit | 174 | DL77 | `abfp_spirit` | `spirit` | OK |
| Morgoth, Lord of Darkness | 623 | DL100 | `abfp_morgoth` | `morgoth` | OK |
| Mughash the Kobold Lord | 115 | DL7,DL18,DL29 | `abfp_kobold` | `kobold` | OK |
| multi-hued hound | 466 | DL56 | `cc0_wolf` | `hound` | OK |
| mummified chieftain | 417 | DL90 | `cc0_zombie` | `mummified` | OK |
| mummified human | 276 | DL93 | `cc0_zombie` | `mummified` | OK |
| mummified orc | 258 | DL26,DL31,DL90 | `quaternius_orc` | `orc` | OK |
| mummified troll | 408 | DL90,DL93 | `abfp_troll` | `troll` | OK |
| mûmak | 389 | DL41,DL56,DL66 | `cc0_mammoth` | `mûmak` | OK |
| nalfeshnee | 471 | DL78,DL84,DL92,DL99,DL100 | `abfp_greater_demon` | `nalfeshnee` | OK |
| Nan, the Giant | 558 | DL77 | `abfp_giant` | `nan, the giant` | OK |
| necromancer | 283 | DL27 | `abfp_lich` | `necromancer` | OK |
| neekerbreeker | 259 | DL31 | `cc0_hornet` | `neekerbreeker` | OK |
| nether hound | 502 | DL67,DL87,DL98,DL100 | `cc0_wolf` | `hound` | OK |
| nether wraith | 517 | DL61,DL64,DL77,DL91,DL93,DL100 | `abfp_lich` | `wraith` | OK |
| night lizard | 114 | DL11 | `cc0_reptile_croc` | `lizard` | OK |
| nightcrawler | 559 | DL73,DL77 | `abfp_cobra` | `nightcrawler` | OK |
| nightwalker | 574 | DL93 | `kaykit_skeleton_rogue` | `nightwalker` | OK |
| nightwing | 536 | DL67,DL93,DL100 | `abfp_archlich` | `nightwing` | OK |
| nruling | 282 | DL31,DL50 | `quaternius_demon` | `nruling` | OK |
| ogre | 181 | DL55 | `quaternius_blue_demon` | `ogre` | OK |
| ogre mage | 352 | DL55,DL56,DL63 | `quaternius_blue_demon` | `ogre` | OK |
| old forest tree | 161 | DL12,DL29 | `cc0_forest_monster` | `tree` | OK |
| olog | 393 | DL54,DL73 | `abfp_troll` | `olog` | OK |
| Omarax, the Eye Tyrant | 575 | DL92 | `abfp_beholder` | `eye tyrant` | OK |
| orc archer | 185 | DL13,DL14,DL15,DL20,DL32,DL44,DL67 | `abfp_kobold_archer` | `orc archer` | OK |
| orc captain | 222 | DL26,DL37 | `abfp_uruk_captain` | `orc captain` | OK |
| orc shaman | 130 | DL20 | `abfp_kobold_shaman` | `orc shaman` | OK |
| orc tracker | 123 | DL32,DL44,DL67 | `abfp_kobold_archer` | `orc tracker` | OK |
| Orfax, Son of Boldor | 143 | DL10,DL14 | `abfp_yeek` | `boldor` | OK |
| osyluth | 547 | DL65,DL78,DL81,DL97,DL99 | `abfp_greater_demon` | `osyluth` | OK |
| paladin | 251 | DL39,DL46,DL100 | `kaykit_knight` | `paladin` | OK |
| patriarch | 444 | DL46,DL77 | `abfp_priest` | `patriarch` | OK |
| Pazuzu, Lord of Air | 602 | DL93,DL97,DL100 | `abfp_greater_demon` | `pazuzu` | OK |
| phantom | 435 | DL55,DL61,DL97 | `abfp_spirit` | `phantom` | OK |
| pit fiend | 587 | DL97,DL99,DL100 | `abfp_greater_demon` | `pit fiend` | OK |
| plasma hound | 504 | DL73 | `cc0_wolf` | `hound` | OK |
| plasma vortex | 413 | DL37,DL39,DL57 | `abfp_vortex` | `vortex` | OK |
| priest | 168 | DL39,DL63,DL72,DL100 | `abfp_priest` | `priest` | OK |
| pseudo-dragon | 150 | DL20 | `cc0_baby_dragon` | `pseudo-dragon` | OK |
| purple worm | 325 | DL31 | `abfp_worm_mass` | `worm` | OK |
| quylthulg | 246 | DL29 | `cc0_horror_monster` | `quylthulg` | OK |
| radiation eye | 68 | DL5,DL26,DL39,DL75 | `abfp_floating_eye` | `eye` | OK |
| ranger | 250 | DL19,DL29,DL44,DL56,DL63,DL100 | `abfp_archer` | `ranger` | OK |
| ranger chieftain | 452 | DL72 | `abfp_archer` | `ranger` | OK |
| rattlesnake | 100 | DL7,DL19 | `abfp_cobra` | `rattlesnake` | OK |
| red dragon bat | 270 | DL24,DL27,DL84,DL85 | `cc0_vampire_bat` | `bat` | OK |
| red mold | 235 | DL24 | `abfp_mold` | `mold` | OK |
| red naga | 107 | DL14 | `abfp_naga` | `naga` | OK |
| ring mimic | 327 | DL29 | `cc0_mimic` | `mimic` | OK |
| Rogrog the Black Troll | 457 | DL54 | `abfp_troll` | `troll` | OK |
| rogue | 208 | DL36,DL39,DL56 | `kaykit_rogue_hooded` | `rogue` | OK |
| rotting quylthulg | 470 | DL66 | `cc0_horror_monster` | `quylthulg` | OK |
| sabre-tooth tiger | 243 | DL28,DL35,DL55,DL90 | `cc0_sabertooth` | `tiger` | OK |
| salamander | 44 | DL26 | `cc0_reptile_croc` | `salamander` | OK |
| Saruman of Many Colours | 535 | DL64,DL78,DL87,DL92,DL93 | `abfp_sorcerer` | `saruman of many` | OK |
| Sauron, the Sorcerer | 619 | DL100 | `abfp_morgoth` | `sauron` | OK |
| scout | 71 | DL4,DL22 | `abfp_archer` | `scout` | OK |
| scruffy little dog | 3 | DL0 | `cc0_town_dog` | `little dog` | OK |
| serpent of the brownlands | 351 | DL33 | `abfp_cobra` | `serpent` | OK |
| shade | 375 | DL44 | `abfp_spirit` | `shade` | OK |
| shadow | 497 | DL57,DL64,DL77,DL93 | `abfp_spirit` | `shadow` | OK |
| shardstorm | 415 | DL66 | `abfp_vortex` | `shardstorm` | OK |
| Shelob, Spider of Darkness | 518 | DL78,DL97 | `cc0_spider` | `spider` | OK |
| shimmering mold | 308 | DL31,DL77 | `abfp_mold` | `mold` | OK |
| shimmering vortex | 422 | DL55 | `abfp_vortex` | `vortex` | OK |
| silver mouse | 80 | DL22 | `cc0_mouse` | `mouse` | OK |
| skeleton human | 171 | DL23 | `kaykit_skeleton_warrior` | `skeleton` | OK |
| skeleton kobold | 87 | DL92 | `kaykit_skeleton_warrior` | `skeleton` | OK |
| skeleton orc | 121 | DL27,DL31 | `kaykit_skeleton_warrior` | `skeleton` | OK |
| skeleton troll | 334 | DL56,DL58,DL72 | `kaykit_skeleton_warrior` | `skeleton` | OK |
| skull druj | 576 | DL77,DL93 | `kaykit_skeleton_mage` | `skull druj` | OK |
| sky dragon | 595 | DL77,DL97,DL100 | `cc0_dragon` | `dragon` | OK |
| small kobold | 25 | DL7,DL18,DL29 | `abfp_kobold` | `kobold` | OK |
| Smaug the Golden | 539 | DL87,DL92 | `cc0_crystal_dragon` | `smaug` | OK |
| snaga | 99 | DL14,DL32,DL44,DL97,DL100 | `quaternius_orc` | `snaga` | OK |
| snow troll | 318 | DL32,DL40,DL99 | `abfp_troll` | `troll` | OK |
| soldier ant | 30 | DL1,DL77,DL97 | `abfp_ant` | `soldier ant` | OK |
| sorcerer | 438 | DL57,DL72,DL77,DL85 | `abfp_sorcerer` | `sorcerer` | OK |
| southron assassin | 354 | DL46,DL53,DL77 | `kaykit_rogue_hooded` | `assassin` | OK |
| spectator | 320 | DL26 | `abfp_beholder` | `spectator` | OK |
| spectre | 409 | DL93 | `abfp_spirit` | `spectre` | OK |
| spirit naga | 310 | DL42 | `abfp_naga` | `naga` | OK |
| spirit troll | 434 | DL45,DL77,DL92,DL98 | `abfp_spirit` | `spirit` | OK |
| stone giant | 359 | DL42,DL52 | `abfp_giant` | `stone giant` | OK |
| stone golem | 234 | DL58 | `cc0_stone_golem` | `golem` | OK |
| stone troll | 286 | DL24,DL31,DL78 | `abfp_troll` | `troll` | OK |
| stonefoot warrior | 144 | DL77 | `abfp_soldier` | `stonefoot` | OK |
| storm giant | 486 | DL77,DL97 | `abfp_giant` | `storm giant` | OK |
| storm of Unmagic | 617 | DL100 | `abfp_vortex` | `storm of unmagic` | OK |
| tamer | 73 | DL77 | `kaykit_barbarian` | `tamer` | OK |
| terrified yeek | 118 | DL14,DL25,DL96,DL99 | `abfp_yeek` | `yeek` | OK |
| Tevildo, Prince of Cats | 551 | DL96 | `cc0_house_cat` | `cat` | OK |
| The Balrog of Moria | 498 | DL81 | `abfp_balrog` | `balrog` | OK |
| The Mouth of Sauron | 546 | DL78 | `abfp_morgoth` | `sauron` | OK |
| The Phoenix | 513 | DL60,DL61 | `cc0_phoenix` | `phoenix` | OK |
| The Queen Ant | 456 | DL77,DL97 | `abfp_ant` | `ant` | OK |
| The Witch-King of Angmar | 609 | DL85,DL87,DL92,DL97 | `abfp_archlich` | `witch-king` | OK |
| Thuringwethil, the Vampire Messenger | 552 | DL67 | `kaykit_skeleton_rogue` | `vampire` | OK |
| tiger | 173 | DL96 | `cc0_sabertooth` | `tiger` | OK |
| time hound | 503 | DL73 | `cc0_wolf` | `hound` | OK |
| time vortex | 421 | DL66,DL100 | `abfp_vortex` | `vortex` | OK |
| Tom the Stone Troll | 344 | DL30 | `abfp_troll` | `troll` | OK |
| troll chieftain | 445 | DL92 | `abfp_troll` | `troll` | OK |
| troll scavenger | 302 | DL54,DL78 | `abfp_troll` | `troll` | OK |
| Uglúk, the Uruk | 260 | DL26,DL37 | `abfp_uruk_captain` | `uruk` | OK |
| Uldor the Accursed | 313 | DL30,DL34 | `kaykit_knight` | `uldor` | OK |
| Ulfang the Black | 377 | DL41 | `kaykit_knight` | `ulfang` | OK |
| undead beholder | 472 | DL61,DL93 | `abfp_beholder` | `beholder` | OK |
| uruk | 211 | DL20,DL26,DL32,DL37,DL44,DL67,DL78 | `abfp_uruk_captain` | `uruk` | OK |
| Uvatha the Horseman | 588 | DL85 | `abfp_archlich` | `uvatha` | OK |
| vampire | 305 | DL85,DL93 | `kaykit_skeleton_rogue` | `vampire` | OK |
| vampire bat | 277 | DL51 | `cc0_vampire_bat` | `bat` | OK |
| vampire lord | 480 | DL55,DL64,DL67,DL77,DL89,DL93 | `kaykit_skeleton_rogue` | `vampire` | OK |
| vibration hound | 303 | DL98 | `cc0_wolf` | `hound` | OK |
| village idiot | 7 | DL0 | `abfp_townsfolk` | `idiot` | OK |
| vrock | 442 | DL40,DL56,DL78 | `abfp_greater_demon` | `vrock` | OK |
| Waldern, King of Water | 462 | DL78 | `abfp_vortex` | `waldern` | OK |
| warg | 190 | DL14,DL20,DL26,DL37,DL41,DL59,DL67 | `cc0_werewolf` | `warg` | OK |
| warrior | 175 | DL77 | `kaykit_knight` | `warrior` | OK |
| water hound | 244 | DL65 | `cc0_wolf` | `hound` | OK |
| water vortex | 256 | DL87 | `abfp_vortex` | `vortex` | OK |
| werebear | 281 | DL32,DL35 | `cc0_bear` | `werebear` | OK |
| wererat | 192 | DL19 | `cc0_giant_rat` | `wererat` | OK |
| werewolf | 248 | DL31,DL58,DL65 | `cc0_werewolf` | `werewolf` | OK |
| werewolf of Sauron | 540 | DL98 | `cc0_werewolf` | `werewolf` | OK |
| white harpy | 45 | DL61 | `abfp_harpy` | `harpy` | OK |
| white wolf | 163 | DL32,DL40,DL71 | `cc0_wolf` | `wolf` | OK |
| white wraith | 423 | DL39,DL77,DL78,DL81,DL85,DL92,DL93 | `abfp_lich` | `wraith` | OK |
| wild dog | 29 | DL1 | `cc0_town_dog` | `dog` | OK |
| will o' the wisp | 418 | DL84 | `abfp_spirit` | `wisp` | OK |
| winged horror | 484 | DL55,DL61,DL83,DL92,DL98 | `cc0_wyvern` | `winged horror` | OK |
| wolf | 153 | DL13,DL14,DL56 | `cc0_wolf` | `wolf` | OK |
| Wormtongue, Agent of Saruman | 116 | DL10,DL78,DL92,DL93 | `kaykit_rogue_hooded` | `wormtongue` | OK |
| wyvern | 264 | DL26,DL98 | `cc0_wyvern` | `wyvern` | OK |
| xaren | 439 | DL66,DL75 | `abfp_umber_hulk` | `xaren` | OK |
| xorn | 399 | DL40 | `abfp_umber_hulk` | `xorn` | OK |
| yellow mold | 64 | DL12 | `abfp_mold` | `mold` | OK |
| young black dragon | 347 | DL47,DL92,DL100 | `cc0_dragon` | `dragon` | OK |
| young blue dragon | 328 | DL30,DL39,DL45,DL50,DL93,DL96 | `cc0_dragon` | `dragon` | OK |
| young gold dragon | 348 | DL66,DL68,DL77,DL99 | `cc0_dragon` | `dragon` | OK |
| young green dragon | 330 | DL29,DL53 | `cc0_dragon` | `dragon` | OK |
| young multi-hued dragon | 356 | DL39,DL75 | `cc0_dragon` | `dragon` | OK |
| young red dragon | 349 | DL39,DL58,DL60,DL73,DL98 | `cc0_dragon` | `dragon` | OK |
| young white dragon | 329 | DL34,DL66 | `cc0_dragon` | `dragon` | OK |
| zombified kobold | 111 | DL66 | `abfp_kobold` | `kobold` | OK |
| zombified orc | 159 | DL72 | `quaternius_orc` | `orc` | OK |

## 5. Encountered Items Visual Resolution (263 unique, 0 default fallbacks)

### Item Visual Coverage by Angband Category (TVAL)

| Angband Category | Unique Items | Default Fallbacks | Resolved Meshes | Sample Item |
|------------------|-------------:|------------------:|-----------------|-------------|
| `TV_AMULET (20)` | 12 | 0 | `abfp_amulet` | 2 Driftwood Amulets {??} |
| `TV_ARROW (3)` | 1 | 0 | `abfp_arrows` | 40 Arrows (1d4) (+0,+0) |
| `TV_BOLT (4)` | 3 | 0 | `abfp_bolts` | 20 Bolts (1d5) |
| `TV_BOOTS (10)` | 5 | 0 | `abfp_boots` | 24 Pairs of Leather Sandals [1,+0] |
| `TV_BOW (5)` | 2 | 0 | `abfp_bow`, `abfp_sling` | a Short Bow (x2) (+5,+2) |
| `TV_CLOAK (15)` | 3 | 0 | `abfp_cloak` | 40 Cloaks [1,+0] |
| `TV_DIGGING (6)` | 4 | 0 | `abfp_pickaxe` | 40 Picks (1d3) (+0,+0) |
| `TV_FLASK (27)` | 2 | 0 | `abfp_flask` | 40 Flasks of oil |
| `TV_FOOD (28)` | 7 | 0 | `abfp_bottle_drink`, `abfp_food_ration`, `abfp_slime_mold` | 15 Pints of Fine Wine |
| `TV_GLOVES (11)` | 18 | 0 | `abfp_gloves` | a Set of Caestus |
| `TV_GOLD (35)` | 8 | 0 | `abfp_gems`, `abfp_gold_coins` | 120 gold pieces worth of copper |
| `TV_HAFTED (7)` | 9 | 0 | `abfp_flail`, `abfp_mace`, `abfp_staff`, `abfp_whip` | a Ball-and-Chain (2d4) |
| `TV_HARD_ARMOR (17)` | 7 | 0 | `abfp_plate_armor` | Augmented Chain Mail |
| `TV_HELM (12)` | 7 | 0 | `abfp_helm` | 2 Hard Leather Caps [2,+0] |
| `TV_LIGHT (19)` | 4 | 0 | `Lantern_01`, `abfp_torch_hand` | 40 Wooden Torches (5000 turns) |
| `TV_MAGIC_BOOK (30)` | 3 | 0 | `abfp_spellbook` | 40 Books of Magic Spells [Attacks and Knowledge] |
| `TV_MUSHROOM (29)` | 4 | 0 | `abfp_item_mushroom` | 2 Fragile Mushrooms |
| `TV_NATURE_BOOK (32)` | 2 | 0 | `abfp_spellbook` | 40 Books of Nature Magics [Gifts of Nature] |
| `TV_POLEARM (8)` | 8 | 0 | `abfp_axe`, `abfp_scythe` | a Battle Axe of Slay Animal (2d8) (+1,+3) {??} |
| `TV_POTION (26)` | 26 | 0 | `abfp_potion` | 10 Potions of Cure Critical Wounds {unseen} |
| `TV_PRAYER_BOOK (31)` | 2 | 0 | `abfp_spellbook` | 40 Holy Books of Prayers [Cleansing Power] |
| `TV_RING (21)` | 15 | 0 | `abfp_ring` | 3 Rings of Open Wounds {unseen} |
| `TV_ROD (24)` | 6 | 0 | `abfp_rod` | 2 Copper Rods |
| `TV_SCROLL (25)` | 30 | 0 | `abfp_scroll` | 2 Scrolls of Recharging {unseen} |
| `TV_SHADOW_BOOK (33)` | 5 | 0 | `abfp_spellbook` | 40 Necromantic Tomes [Dark Rituals] |
| `TV_SHIELD (14)` | 3 | 0 | `abfp_shield` | 2 Small Metal Shields [5,+0] |
| `TV_SHOT (2)` | 6 | 0 | `abfp_shot_pouch` | 10 Iron Shots of Slay Animal (1d4) (+4,+4) {??} |
| `TV_SOFT_ARMOR (16)` | 12 | 0 | `abfp_leather_armor`, `abfp_robe` | 2 Robes [2,+0] |
| `TV_STAFF (22)` | 14 | 0 | `abfp_staff` | 2 Staves of Teleportation (14 charges) {unseen} |
| `TV_SWORD (9)` | 16 | 0 | `abfp_dagger`, `antique_estoc` | 8 Mains Gauches (1d5) (+0,+0) |
| `TV_WAND (23)` | 19 | 0 | `abfp_wand` | 4 Wands of Confuse Monster (26 charges) {unseen} |

## 6. First-Person ViewModel Coverage

| ViewModel Archetype | Sightings | Sample Items |
|---------------------|----------:|--------------|
| `AXE` | 49 | a Battle Axe of Slay Animal (2d8) (+1,+3) {??}, a Throwing Axe (2d3), a Lochaber Axe (3d8) |
| `BOW` | 1 | a Short Bow (x2) (+5,+2) |
| `DAGGER` | 5814 | a Dagger (1d4) (+0,+0), 8 Mains Gauches (1d5) (+0,+0), a Dagger (1d4) |
| `FLAIL` | 38 | a Morning Star (2d6) (+0,+0), a Two-Handed Great Flail (3d6) |
| `LIGHT_LANTERN_DEFAULT` | 25 | a Lantern (7500 turns) |
| `LIGHT_TORCH` | 8645 | a Wooden Torch (5000 turns), 40 Wooden Torches (5000 turns), a Wooden Torch (4999 turns) |
| `MACE` | 32 | a Lucerne Hammer (2d5) (+0,+0), a Mace (2d4), a Lead-Filled Mace (4d3) |
| `PICKAXE` | 42 | 40 Shovels (1d2) (+0,+0), 40 Picks (1d3) (+0,+0), a Pick (1d3) (+6,+7) |
| `SLING` | 1 | a Sling of Power (x2) (+7,+15) |
| `SPEAR` | 6 | a Lance (2d8) (+5,+3), a Trident (1d10) (+0,+0), a Spear (1d6) (+0,+0) |
| `STAFF` | 20 | a Quarterstaff (1d9) |
| `SWORD_DEFAULT` | 659 | a Rapier (1d6) (+0,+0), a Cutlass (1d8) (+6,+4), a Broad Sword (2d5) (+3,+3) |
| `WHIP` | 3 | a Whip (1d3), a Whip (1d3) (+0,+0) |

## 7. Full Angband 4.2.6 DL 0–100 Gamedata Visual Cross-Check

Audited all `623` monsters and `363` objects defined for `DL 0..100` in Angband 4.2.6 `lib/gamedata/` (including species that did not spawn in this RNG seed):

- **Default-Graphics Monster Fallbacks:** None (0)
- **Default-Graphics Object Fallbacks:** None (0)
