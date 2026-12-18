# Angband: First Person — Automated Playtest & Graphics Anomaly Report

- **Generated (UTC):** `2026-12-18T01:49:05.611687+00:00`
- **Hero:** `TestBot` (Dwarf Warrior), Final Level `50`, HP `815/815`, Gold `1010945`
- **Depths Reached:** `DL 0` -> **`DL 100`** (Target: `DL 100`, Explored Target Depth: `True`)
- **Run Stats:** `4216` commands in `20.52s` | `344` monsters slain | `0` deaths | `7` town shops visited | `6` saves verified
- **Host Latency:** avg `2.92 ms`, p95 `5.19 ms`, max `37.82 ms`
- **Hyper-Real 2K GLBs:** `136/136` valid (`136` PBR-textured, `82` skeletal-rigged, `82` with all 5 anim clips)
- **Visual Coverage:** `388` unique creatures (`0` default-graphics fallbacks), `211` unique item kinds/stacks (`0` default-graphics fallbacks)
- **Total Unique Findings:** **0** (None)

## 1. Level-by-Level Playthrough Summary

| Depth | Turns | Tiles Visited | Known Tiles | Down Stairs | Monsters Seen | Items Seen | Hero Lv | End HP | Gold |
|------:|------:|--------------:|------------:|------------:|--------------:|-----------:|--------:|-------:|-----:|
| DL 0 (Town) | 90 | 71 | 1664 | 1 | 4 | 0 | 1 | 21/21 | 93 |
| DL 1 (50ft) | 33 | 30 | 1139 | 0 | 4 | 2 | 50 | 815/815 | 1000000 |
| DL 2 (100ft) | 33 | 30 | 871 | 0 | 5 | 0 | 50 | 815/815 | 1000000 |
| DL 3 (150ft) | 53 | 31 | 1071 | 1 | 1 | 0 | 50 | 815/815 | 1000000 |
| DL 4 (200ft) | 38 | 30 | 1050 | 1 | 2 | 0 | 50 | 815/815 | 1000000 |
| DL 5 (250ft) | 31 | 30 | 985 | 0 | 0 | 1 | 50 | 815/815 | 1000000 |
| DL 6 (300ft) | 32 | 30 | 1045 | 0 | 2 | 0 | 50 | 815/815 | 1000000 |
| DL 7 (350ft) | 31 | 30 | 1022 | 0 | 2 | 0 | 50 | 815/815 | 1000000 |
| DL 8 (400ft) | 33 | 30 | 1050 | 0 | 2 | 0 | 50 | 815/815 | 1000000 |
| DL 9 (450ft) | 42 | 30 | 904 | 0 | 5 | 0 | 50 | 815/815 | 1000000 |
| DL 10 (500ft) | 41 | 30 | 927 | 0 | 10 | 3 | 50 | 815/815 | 1000000 |
| DL 11 (550ft) | 33 | 30 | 867 | 0 | 12 | 0 | 50 | 815/815 | 1000000 |
| DL 12 (600ft) | 33 | 30 | 1015 | 0 | 0 | 1 | 50 | 815/815 | 1000000 |
| DL 13 (650ft) | 36 | 30 | 929 | 0 | 2 | 0 | 50 | 815/815 | 1000000 |
| DL 14 (700ft) | 31 | 30 | 956 | 0 | 2 | 1 | 50 | 815/815 | 1000000 |
| DL 15 (750ft) | 30 | 30 | 934 | 0 | 0 | 0 | 50 | 815/815 | 1000000 |
| DL 16 (800ft) | 31 | 30 | 850 | 0 | 3 | 0 | 50 | 815/815 | 1000000 |
| DL 17 (850ft) | 31 | 30 | 1014 | 0 | 2 | 0 | 50 | 815/815 | 1000000 |
| DL 18 (900ft) | 46 | 30 | 931 | 0 | 7 | 2 | 50 | 815/815 | 1000000 |
| DL 19 (950ft) | 35 | 30 | 883 | 0 | 8 | 2 | 50 | 815/815 | 1000000 |
| DL 20 (1000ft) | 30 | 30 | 1050 | 0 | 4 | 1 | 50 | 815/815 | 1000135 |
| DL 21 (1050ft) | 38 | 30 | 936 | 0 | 2 | 1 | 50 | 815/815 | 1000135 |
| DL 22 (1100ft) | 41 | 30 | 899 | 0 | 8 | 3 | 50 | 815/815 | 1000435 |
| DL 23 (1150ft) | 36 | 30 | 1012 | 0 | 7 | 0 | 50 | 815/815 | 1000435 |
| DL 24 (1200ft) | 37 | 30 | 878 | 0 | 3 | 0 | 50 | 815/815 | 1000435 |
| DL 25 (1250ft) | 32 | 30 | 974 | 0 | 7 | 0 | 50 | 815/815 | 1000435 |
| DL 26 (1300ft) | 38 | 30 | 822 | 0 | 2 | 0 | 50 | 815/815 | 1000435 |
| DL 27 (1350ft) | 32 | 30 | 733 | 0 | 2 | 1 | 50 | 815/815 | 1000435 |
| DL 28 (1400ft) | 42 | 30 | 955 | 0 | 3 | 2 | 50 | 815/815 | 1000435 |
| DL 29 (1450ft) | 32 | 30 | 1050 | 0 | 1 | 3 | 50 | 815/815 | 1000435 |
| DL 30 (1500ft) | 35 | 30 | 990 | 0 | 12 | 0 | 50 | 815/815 | 1000435 |
| DL 31 (1550ft) | 56 | 30 | 982 | 1 | 1 | 0 | 50 | 815/815 | 1000435 |
| DL 32 (1600ft) | 60 | 24 | 843 | 0 | 16 | 6 | 50 | 815/815 | 1001845 |
| DL 33 (1650ft) | 34 | 30 | 869 | 0 | 4 | 1 | 50 | 815/815 | 1001845 |
| DL 34 (1700ft) | 61 | 30 | 831 | 0 | 8 | 9 | 50 | 815/815 | 1002355 |
| DL 35 (1750ft) | 51 | 30 | 960 | 0 | 4 | 8 | 50 | 815/815 | 1002355 |
| DL 36 (1800ft) | 31 | 30 | 1050 | 0 | 5 | 2 | 50 | 815/815 | 1002355 |
| DL 37 (1850ft) | 30 | 30 | 1056 | 0 | 3 | 0 | 50 | 815/815 | 1002355 |
| DL 38 (1900ft) | 33 | 30 | 861 | 0 | 6 | 0 | 50 | 815/815 | 1002355 |
| DL 39 (1950ft) | 34 | 30 | 987 | 0 | 3 | 2 | 50 | 815/815 | 1002960 |
| DL 40 (2000ft) | 31 | 30 | 1175 | 0 | 14 | 1 | 50 | 815/815 | 1003565 |
| DL 41 (2050ft) | 39 | 30 | 996 | 0 | 3 | 0 | 50 | 815/815 | 1003565 |
| DL 42 (2100ft) | 32 | 30 | 922 | 0 | 3 | 0 | 50 | 815/815 | 1003565 |
| DL 43 (2150ft) | 30 | 30 | 1037 | 0 | 2 | 0 | 50 | 815/815 | 1003565 |
| DL 44 (2200ft) | 58 | 7 | 567 | 0 | 14 | 4 | 50 | 815/815 | 1004080 |
| DL 45 (2250ft) | 43 | 31 | 921 | 1 | 2 | 1 | 50 | 815/815 | 1004080 |
| DL 46 (2300ft) | 30 | 30 | 1021 | 0 | 3 | 0 | 50 | 815/815 | 1004080 |
| DL 47 (2350ft) | 21 | 2 | 882 | 0 | 3 | 0 | 50 | 815/815 | 1004080 |
| DL 48 (2400ft) | 30 | 30 | 942 | 0 | 1 | 0 | 50 | 815/815 | 1004080 |
| DL 49 (2450ft) | 31 | 30 | 1034 | 0 | 3 | 0 | 50 | 815/815 | 1004080 |
| DL 50 (2500ft) | 50 | 30 | 827 | 0 | 8 | 7 | 50 | 815/815 | 1004680 |
| DL 51 (2550ft) | 36 | 15 | 775 | 0 | 2 | 0 | 50 | 815/815 | 1004680 |
| DL 52 (2600ft) | 48 | 30 | 803 | 0 | 10 | 6 | 50 | 815/815 | 1004680 |
| DL 53 (2650ft) | 31 | 30 | 1026 | 0 | 4 | 0 | 50 | 815/815 | 1004680 |
| DL 54 (2700ft) | 33 | 30 | 814 | 0 | 9 | 1 | 50 | 815/815 | 1004680 |
| DL 55 (2750ft) | 30 | 30 | 1012 | 0 | 6 | 1 | 50 | 815/815 | 1005460 |
| DL 56 (2800ft) | 31 | 30 | 1018 | 0 | 4 | 0 | 50 | 815/815 | 1005460 |
| DL 57 (2850ft) | 59 | 30 | 989 | 0 | 2 | 4 | 50 | 815/815 | 1005700 |
| DL 58 (2900ft) | 39 | 30 | 1019 | 0 | 8 | 3 | 50 | 815/815 | 1006270 |
| DL 59 (2950ft) | 32 | 30 | 918 | 0 | 3 | 0 | 50 | 815/815 | 1006270 |
| DL 60 (3000ft) | 30 | 30 | 976 | 0 | 0 | 1 | 50 | 815/815 | 1006270 |
| DL 61 (3050ft) | 30 | 13 | 809 | 0 | 16 | 2 | 50 | 815/815 | 1006625 |
| DL 62 (3100ft) | 31 | 30 | 1012 | 0 | 6 | 0 | 50 | 815/815 | 1006625 |
| DL 63 (3150ft) | 48 | 30 | 1034 | 0 | 13 | 6 | 50 | 815/815 | 1007555 |
| DL 64 (3200ft) | 85 | 28 | 981 | 1 | 16 | 0 | 50 | 815/815 | 1007555 |
| DL 65 (3250ft) | 31 | 30 | 1036 | 0 | 0 | 0 | 50 | 815/815 | 1007555 |
| DL 66 (3300ft) | 34 | 30 | 941 | 0 | 4 | 0 | 50 | 815/815 | 1007555 |
| DL 67 (3350ft) | 35 | 10 | 1141 | 0 | 32 | 4 | 50 | 815/815 | 1007555 |
| DL 68 (3400ft) | 13 | 3 | 483 | 0 | 13 | 1 | 50 | 815/815 | 1008175 |
| DL 69 (3450ft) | 23 | 2 | 462 | 0 | 1 | 0 | 50 | 815/815 | 1008175 |
| DL 70 (3500ft) | 85 | 13 | 677 | 0 | 3 | 2 | 50 | 615/615 | 1008175 |
| DL 71 (3550ft) | 41 | 30 | 1030 | 0 | 5 | 0 | 50 | 615/615 | 1008175 |
| DL 72 (3600ft) | 40 | 23 | 1462 | 0 | 61 | 0 | 50 | 615/615 | 1008175 |
| DL 73 (3650ft) | 85 | 31 | 915 | 0 | 15 | 2 | 50 | 615/615 | 1008175 |
| DL 74 (3700ft) | 29 | 4 | 504 | 0 | 1 | 3 | 50 | 615/615 | 1008175 |
| DL 75 (3750ft) | 41 | 31 | 949 | 0 | 5 | 0 | 50 | 815/815 | 1008175 |
| DL 76 (3800ft) | 31 | 30 | 1050 | 0 | 5 | 0 | 50 | 815/815 | 1008175 |
| DL 77 (3850ft) | 13 | 3 | 483 | 0 | 5 | 1 | 50 | 815/815 | 1008175 |
| DL 78 (3900ft) | 31 | 30 | 1170 | 0 | 5 | 1 | 50 | 815/815 | 1008175 |
| DL 79 (3950ft) | 85 | 15 | 735 | 0 | 28 | 4 | 50 | 815/815 | 1008175 |
| DL 80 (4000ft) | 33 | 30 | 991 | 0 | 4 | 3 | 50 | 815/815 | 1008475 |
| DL 81 (4050ft) | 30 | 30 | 1050 | 0 | 0 | 0 | 50 | 815/815 | 1008475 |
| DL 82 (4100ft) | 34 | 30 | 1025 | 0 | 3 | 2 | 50 | 815/815 | 1008475 |
| DL 83 (4150ft) | 30 | 30 | 939 | 0 | 3 | 0 | 50 | 815/815 | 1008475 |
| DL 84 (4200ft) | 35 | 30 | 928 | 0 | 7 | 2 | 50 | 815/815 | 1008475 |
| DL 85 (4250ft) | 48 | 17 | 721 | 0 | 1 | 6 | 50 | 815/815 | 1008755 |
| DL 86 (4300ft) | 60 | 31 | 1486 | 1 | 13 | 0 | 50 | 815/815 | 1008755 |
| DL 87 (4350ft) | 78 | 15 | 655 | 0 | 8 | 0 | 50 | 815/815 | 1008755 |
| DL 88 (4400ft) | 32 | 14 | 638 | 0 | 6 | 0 | 50 | 815/815 | 1008755 |
| DL 89 (4450ft) | 85 | 17 | 713 | 0 | 21 | 7 | 50 | 815/815 | 1008755 |
| DL 90 (4500ft) | 34 | 30 | 1470 | 0 | 5 | 3 | 50 | 765/765 | 1008755 |
| DL 91 (4550ft) | 63 | 23 | 875 | 0 | 14 | 7 | 50 | 815/815 | 1008755 |
| DL 92 (4600ft) | 39 | 30 | 835 | 0 | 1 | 0 | 50 | 815/815 | 1008755 |
| DL 93 (4650ft) | 30 | 30 | 984 | 0 | 0 | 0 | 50 | 815/815 | 1008755 |
| DL 94 (4700ft) | 86 | 10 | 592 | 0 | 31 | 10 | 50 | 815/815 | 1008755 |
| DL 95 (4750ft) | 86 | 9 | 633 | 0 | 31 | 3 | 50 | 815/815 | 1008755 |
| DL 96 (4800ft) | 85 | 5 | 525 | 0 | 36 | 3 | 50 | 815/815 | 1008755 |
| DL 97 (4850ft) | 52 | 23 | 873 | 0 | 5 | 2 | 50 | 815/815 | 1009095 |
| DL 98 (4900ft) | 36 | 12 | 692 | 0 | 1 | 3 | 50 | 815/815 | 1010585 |
| DL 99 (4950ft) | 30 | 30 | 1041 | 0 | 2 | 0 | 50 | 815/815 | 1010585 |
| DL 100 (5000ft) | 86 | 13 | 679 | 0 | 42 | 4 | 50 | 815/815 | 1010945 |

## 2. Graphics Anomalies & Default-Graphics Findings (0)

No graphics anomalies or default-graphics fallbacks detected.

## 3. Gameplay, Protocol & Stability Issues (0)

No gameplay, protocol, or state-invariant issues detected across the run.

## 4. Encountered Creatures Visual Resolution (388)

| Monster | Kind ID | Depths | Resolved Mesh | Matched Keyword | Status |
|---------|--------:|--------|---------------|-----------------|--------|
| 2-headed hydra | 217 | DL61 | `abfp_hydra` | `hydra` | Hyper-Real 2K |
| 3-headed hydra | 240 | DL20 | `abfp_hydra` | `hydra` | Hyper-Real 2K |
| 4-headed hydra | 275 | DL38,DL95 | `abfp_hydra` | `hydra` | Hyper-Real 2K |
| 6-headed hydra | 430 | DL72 | `abfp_hydra` | `hydra` | Hyper-Real 2K |
| 8-headed hydra | 467 | DL87 | `abfp_hydra` | `hydra` | Hyper-Real 2K |
| 9-headed hydra | 526 | DL98 | `abfp_hydra` | `hydra` | Hyper-Real 2K |
| abyss spider | 425 | DL71,DL73 | `cc0_spider` | `spider` | Hyper-Real 2K |
| Adunaphel the Quiet | 590 | DL87 | `abfp_archlich` | `adunaphel` | Hyper-Real 2K |
| aether hound | 578 | DL96 | `cc0_wolf` | `hound` | Hyper-Real 2K |
| aether vortex | 534 | DL100 | `abfp_vortex` | `vortex` | Hyper-Real 2K |
| air hound | 242 | DL25,DL30,DL46,DL61 | `cc0_wolf` | `hound` | Hyper-Real 2K |
| air spirit | 170 | DL13 | `abfp_spirit` | `spirit` | Hyper-Real 2K |
| Ancalagon the Black | 610 | DL91,DL96 | `cc0_crystal_dragon` | `ancalagon` | Hyper-Real 2K |
| ancient black dragon | 499 | DL86,DL96,DL99 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| ancient blue dragon | 490 | DL62,DL72,DL100 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| ancient gold dragon | 501 | DL72,DL89 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| ancient green dragon | 492 | DL72,DL85,DL100 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| ancient multi-hued dragon | 510 | DL72,DL73,DL91,DL96 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| ancient red dragon | 500 | DL63,DL69,DL72,DL100 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| ancient white dragon | 491 | DL52,DL61,DL95,DL100 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| Angamaitë of Umbar | 279 | DL71 | `abfp_soldier` | `umbar` | Hyper-Real 2K |
| apprentice | 39 | DL4,DL7,DL25,DL38 | `abfp_apprentice` | `apprentice` | Hyper-Real 2K |
| Ar-Pharazôn the Golden | 521 | DL47 | `kaykit_knight` | `ar-pharazôn` | Hyper-Real 2K |
| archlich | 543 | DL67,DL96 | `abfp_archlich` | `archlich` | Hyper-Real 2K |
| baby blue dragon | 131 | DL44 | `cc0_baby_dragon` | `baby` | Hyper-Real 2K |
| baby gold dragon | 139 | DL46,DL50,DL68 | `cc0_baby_dragon` | `baby` | Hyper-Real 2K |
| baby green dragon | 133 | DL9,DL11,DL80 | `cc0_baby_dragon` | `baby` | Hyper-Real 2K |
| baby multi-hued dragon | 157 | DL18,DL19,DL72 | `cc0_baby_dragon` | `baby` | Hyper-Real 2K |
| baby white dragon | 132 | DL11,DL68 | `cc0_baby_dragon` | `baby` | Hyper-Real 2K |
| banshee | 280 | DL30,DL94 | `abfp_spirit` | `banshee` | Hyper-Real 2K |
| Baphomet the Minotaur Lord | 527 | DL72 | `cc0_auroch` | `minotaur` | Hyper-Real 2K |
| barbazu | 522 | DL89,DL96 | `abfp_greater_demon` | `barbazu` | Hyper-Real 2K |
| battle-scarred veteran | 14 | DL0 | `abfp_soldier` | `veteran` | Hyper-Real 2K |
| beholder | 432 | DL40,DL72 | `abfp_beholder` | `beholder` | Hyper-Real 2K |
| beholder hive-mother | 553 | DL72,DL89 | `abfp_beholder` | `beholder` | Hyper-Real 2K |
| berserker | 476 | DL47,DL72,DL73,DL75 | `kaykit_barbarian` | `berserker` | Hyper-Real 2K |
| Bert the Stone Troll | 342 | DL32 | `abfp_troll` | `troll` | Hyper-Real 2K |
| bile demon | 537 | DL61,DL79,DL89,DL90,DL94,DL96,DL100 | `quaternius_demon` | `demon` | Hyper-Real 2K |
| Bill the Stone Troll | 343 | DL61 | `abfp_troll` | `troll` | Hyper-Real 2K |
| black harpy | 129 | DL16 | `abfp_harpy` | `harpy` | Hyper-Real 2K |
| black knight | 312 | DL72,DL100 | `kaykit_knight` | `knight` | Hyper-Real 2K |
| black mamba | 162 | DL22,DL23,DL32 | `abfp_cobra` | `mamba` | Hyper-Real 2K |
| black naga | 58 | DL2,DL11 | `abfp_naga` | `naga` | Hyper-Real 2K |
| black ogre | 193 | DL18,DL77 | `abfp_ogre` | `ogre` | Hyper-Real 2K |
| black ooze | 266 | DL24 | `abfp_slime_jelly` | `ooze` | Hyper-Real 2K |
| black reaver | 577 | DL67,DL86,DL89,DL96 | `abfp_morgoth` | `black reaver` | Hyper-Real 2K |
| black wraith | 488 | DL100 | `abfp_lich` | `wraith` | Hyper-Real 2K |
| black-hearted huorn | 455 | DL88 | `cc0_forest_monster` | `huorn` | Hyper-Real 2K |
| blackguard | 223 | DL19,DL58,DL97 | `kaykit_knight` | `blackguard` | Hyper-Real 2K |
| blacklock mage | 142 | DL25 | `kaykit_mage` | `mage` | Hyper-Real 2K |
| blink dog | 229 | DL64 | `cc0_town_dog` | `dog` | Hyper-Real 2K |
| blood falcon | 237 | DL23,DL61,DL84 | `cc0_eagle` | `falcon` | Hyper-Real 2K |
| blubbering icky thing | 34 | DL2,DL19 | `abfp_slime_jelly` | `icky` | Hyper-Real 2K |
| blubbering idiot | 5 | DL0 | `abfp_townsfolk` | `idiot` | Hyper-Real 2K |
| blue dragon bat | 253 | DL73 | `cc0_vampire_bat` | `bat` | Hyper-Real 2K |
| blue yeek | 46 | DL2,DL10,DL41,DL63 | `abfp_yeek` | `yeek` | Hyper-Real 2K |
| bodak | 402 | DL58,DL79 | `quaternius_demon` | `bodak` | Hyper-Real 2K |
| Boldor, King of the Yeeks | 180 | DL63 | `abfp_yeek` | `yeek` | Hyper-Real 2K |
| brigand | 269 | DL19 | `kaykit_rogue_hooded` | `brigand` | Hyper-Real 2K |
| brown mold | 96 | DL6,DL10 | `abfp_mold` | `mold` | Hyper-Real 2K |
| Bullroarer the Hobbit | 81 | DL11,DL59 | `abfp_townsfolk` | `hobbit` | Hyper-Real 2K |
| Cantoras, the Skeletal Lord | 607 | DL87,DL100 | `kaykit_skeleton_warrior` | `skeletal` | Hyper-Real 2K |
| carrion crawler | 287 | DL32,DL52,DL95 | `quaternius_creep` | `crawler` | Hyper-Real 2K |
| Castamir the Usurper | 420 | DL87 | `kaykit_knight` | `castamir` | Hyper-Real 2K |
| cave bear | 140 | DL9 | `cc0_bear` | `bear` | Hyper-Real 2K |
| cave ogre | 295 | DL77 | `abfp_ogre` | `ogre` | Hyper-Real 2K |
| cave orc | 104 | DL11,DL16,DL32,DL78 | `quaternius_orc` | `orc` | Hyper-Real 2K |
| cave spider | 50 | DL2,DL3 | `cc0_spider` | `spider` | Hyper-Real 2K |
| cave troll | 361 | DL68,DL78,DL79 | `abfp_troll` | `troll` | Hyper-Real 2K |
| chaos hound | 542 | DL64,DL87 | `cc0_wolf` | `hound` | Hyper-Real 2K |
| chimaera | 245 | DL20,DL37,DL47 | `cc0_griffin` | `chimaera` | Hyper-Real 2K |
| clear hound | 203 | DL64 | `cc0_wolf` | `hound` | Hyper-Real 2K |
| clear icky thing | 22 | DL86 | `abfp_slime_jelly` | `icky` | Hyper-Real 2K |
| clear mushroom patch | 145 | DL24 | `abfp_mushroom_patch` | `mushroom patch` | Hyper-Real 2K |
| cloud giant | 395 | DL36,DL72 | `abfp_giant` | `cloud giant` | Hyper-Real 2K |
| cold hound | 226 | DL53,DL64,DL66 | `cc0_wolf` | `hound` | Hyper-Real 2K |
| cold vortex | 257 | DL27,DL86 | `abfp_vortex` | `vortex` | Hyper-Real 2K |
| colossus | 400 | DL100 | `abfp_giant` | `colossus` | Hyper-Real 2K |
| crow of Durthang | 103 | DL10,DL30 | `cc0_raven` | `crow` | Hyper-Real 2K |
| cutpurse | 37 | DL4 | `kaykit_rogue_hooded` | `cutpurse` | Hyper-Real 2K |
| cyclops | 477 | DL61 | `abfp_giant` | `cyclops` | Hyper-Real 2K |
| dark dwarven lord | 249 | DL28 | `abfp_soldier` | `dwarven` | Hyper-Real 2K |
| dark hound | 197 | DL24,DL72 | `cc0_wolf` | `hound` | Hyper-Real 2K |
| death drake | 493 | DL52,DL62,DL89,DL100 | `cc0_wyvern` | `drake` | Hyper-Real 2K |
| death mold | 482 | DL54,DL63 | `abfp_mold` | `mold` | Hyper-Real 2K |
| death quasit | 443 | DL72,DL94 | `quaternius_demon` | `quasit` | Hyper-Real 2K |
| death watch beetle | 346 | DL35,DL100 | `abfp_louse_beetle` | `beetle` | Hyper-Real 2K |
| demilich | 515 | DL94 | `abfp_archlich` | `demilich` | Hyper-Real 2K |
| demonologist | 405 | DL68 | `abfp_sorcerer` | `demonologist` | Hyper-Real 2K |
| disenchanter bat | 296 | DL72 | `cc0_vampire_bat` | `bat` | Hyper-Real 2K |
| disenchanter eye | 89 | DL14,DL21,DL61 | `abfp_floating_eye` | `eye` | Hyper-Real 2K |
| disenchanter mold | 149 | DL10 | `abfp_mold` | `mold` | Hyper-Real 2K |
| disenchanter worm mass | 433 | DL94,DL95 | `abfp_worm_mass` | `worm mass` | Hyper-Real 2K |
| displacer beast | 293 | DL84,DL95 | `cc0_sabertooth` | `displacer` | Hyper-Real 2K |
| dracolich | 519 | DL67,DL91 | `cc0_dragon` | `dracolich` | Hyper-Real 2K |
| dracolisk | 520 | DL61,DL94 | `abfp_hydra` | `dracolisk` | Hyper-Real 2K |
| draconic quylthulg | 474 | DL86 | `abfp_quylthulg` | `quylthulg` | Hyper-Real 2K |
| Draebor, the Imp | 316 | DL40 | `quaternius_demon` | `imp` | Hyper-Real 2K |
| Draugluin, Sire of All Werewolves | 605 | DL92 | `cc0_wolf` | `draugluin` | Hyper-Real 2K |
| dread | 468 | DL67,DL72,DL96 | `abfp_spirit` | `dread` | Hyper-Real 2K |
| dreadlord | 538 | DL67,DL72,DL79 | `abfp_archlich` | `dreadlord` | Hyper-Real 2K |
| dreadmaster | 516 | DL67,DL96 | `abfp_archlich` | `dreadmaster` | Hyper-Real 2K |
| dúnadan of Angmar | 403 | DL37 | `kaykit_knight` | `dúnadan` | Hyper-Real 2K |
| earth elemental | 379 | DL95 | `abfp_vortex` | `elemental` | Hyper-Real 2K |
| earth hound | 241 | DL72,DL88 | `cc0_wolf` | `hound` | Hyper-Real 2K |
| Easterling champion | 267 | DL30,DL34,DL36,DL62,DL79 | `abfp_soldier` | `easterling` | Hyper-Real 2K |
| elder vampire | 528 | DL67,DL72 | `abfp_vampire` | `vampire` | Hyper-Real 2K |
| emperor wight | 416 | DL67,DL72 | `abfp_archlich` | `emperor wight` | Hyper-Real 2K |
| enchantress | 437 | DL73 | `abfp_sorcerer` | `enchantress` | Hyper-Real 2K |
| energy hound | 227 | DL57,DL64,DL72 | `cc0_wolf` | `hound` | Hyper-Real 2K |
| energy vortex | 331 | DL79 | `abfp_vortex` | `vortex` | Hyper-Real 2K |
| ethereal dragon | 495 | DL100 | `cc0_crystal_dragon` | `ethereal dragon` | Hyper-Real 2K |
| etten | 424 | DL43 | `abfp_troll` | `etten` | Hyper-Real 2K |
| evil eye | 231 | DL40,DL89 | `abfp_floating_eye` | `eye` | Hyper-Real 2K |
| eye druj | 549 | DL67,DL94 | `abfp_floating_eye` | `eye` | Hyper-Real 2K |
| fire giant | 332 | DL55,DL72,DL88 | `abfp_giant` | `fire giant` | Hyper-Real 2K |
| fire hound | 225 | DL17,DL72,DL88 | `cc0_wolf` | `hound` | Hyper-Real 2K |
| fire vortex | 255 | DL34 | `abfp_vortex` | `vortex` | Hyper-Real 2K |
| flesh golem | 189 | DL42 | `cc0_stone_golem` | `golem` | Hyper-Real 2K |
| floating eye | 27 | DL40 | `abfp_floating_eye` | `eye` | Hyper-Real 2K |
| forest troll | 215 | DL32,DL35 | `abfp_troll` | `troll` | Hyper-Real 2K |
| forest wight | 272 | DL67,DL72,DL78 | `kaykit_skeleton_mage` | `wight` | Hyper-Real 2K |
| frost giant | 309 | DL66 | `cc0_yeti` | `frost giant` | Hyper-Real 2K |
| fruit bat | 31 | DL1 | `cc0_vampire_bat` | `bat` | Hyper-Real 2K |
| fury | 593 | DL72,DL86,DL89,DL94,DL96,DL100 | `abfp_greater_demon` | `fury` | Hyper-Real 2K |
| Fëanorian raider | 548 | DL67,DL72 | `kaykit_rogue` | `raider` | Hyper-Real 2K |
| gallant | 72 | DL9,DL44 | `abfp_soldier` | `gallant` | Hyper-Real 2K |
| gauth | 406 | DL40,DL56,DL89 | `abfp_beholder` | `gauth` | Hyper-Real 2K |
| gelugon | 560 | DL75,DL77,DL89,DL94,DL96,DL100 | `abfp_greater_demon` | `gelugon` | Hyper-Real 2K |
| ghast | 341 | DL72 | `quaternius_creep` | `ghast` | Hyper-Real 2K |
| ghost | 345 | DL32,DL50,DL67,DL79 | `abfp_spirit` | `ghost` | Hyper-Real 2K |
| ghoul | 298 | DL72 | `quaternius_creep` | `ghoul` | Hyper-Real 2K |
| giant army ant | 337 | DL44 | `abfp_ant` | `ant` | Hyper-Real 2K |
| giant black ant | 43 | DL44 | `abfp_ant` | `ant` | Hyper-Real 2K |
| giant black louse | 125 | DL18 | `abfp_louse_beetle` | `louse` | Hyper-Real 2K |
| giant blue ant | 336 | DL44 | `abfp_ant` | `ant` | Hyper-Real 2K |
| giant brown bat | 97 | DL6 | `cc0_vampire_bat` | `bat` | Hyper-Real 2K |
| giant clear centipede | 200 | DL49 | `abfp_centipede` | `centipede` | Hyper-Real 2K |
| giant fire ant | 390 | DL44 | `abfp_ant` | `ant` | Hyper-Real 2K |
| giant fire tick | 294 | DL73,DL79 | `abfp_louse_beetle` | `tick` | Hyper-Real 2K |
| giant green frog | 42 | DL13,DL39 | `abfp_frog` | `frog` | Hyper-Real 2K |
| giant grey ant | 291 | DL44,DL59 | `abfp_ant` | `ant` | Hyper-Real 2K |
| giant grey rat | 128 | DL22 | `cc0_giant_rat` | `rat` | Hyper-Real 2K |
| giant red ant | 136 | DL11 | `abfp_ant` | `ant` | Hyper-Real 2K |
| giant red scorpion | 219 | DL95 | `abfp_scorpion` | `scorpion` | Hyper-Real 2K |
| giant silver ant | 271 | DL44,DL45 | `abfp_ant` | `ant` | Hyper-Real 2K |
| giant tan bat | 205 | DL38 | `cc0_vampire_bat` | `bat` | Hyper-Real 2K |
| giant tarantula | 199 | DL97 | `cc0_spider` | `tarantula` | Hyper-Real 2K |
| giant white ant | 63 | DL32 | `abfp_ant` | `ant` | Hyper-Real 2K |
| giant white louse | 57 | DL10 | `abfp_louse_beetle` | `louse` | Hyper-Real 2K |
| giant yellow scorpion | 263 | DL79 | `abfp_scorpion` | `scorpion` | Hyper-Real 2K |
| Gilim, the Giant of Eruman | 530 | DL61 | `abfp_giant` | `giant of eruman` | Hyper-Real 2K |
| glabrezu | 463 | DL72,DL94,DL100 | `abfp_greater_demon` | `glabrezu` | Hyper-Real 2K |
| Glaurung, Father of the Dragons | 583 | DL89 | `cc0_crystal_dragon` | `glaurung` | Hyper-Real 2K |
| Golfimbul, the Hill Orc Chief | 166 | DL11 | `abfp_uruk_captain` | `golfimbul` | Hyper-Real 2K |
| gorgimaera | 306 | DL76,DL82 | `cc0_griffin` | `gorgimaera` | Hyper-Real 2K |
| gorgon | 485 | DL72,DL100 | `abfp_naga` | `gorgon` | Hyper-Real 2K |
| Gothmog, the High Captain of Balrogs | 618 | DL96,DL100 | `abfp_balrog` | `balrog` | Hyper-Real 2K |
| grand master mystic | 524 | DL79 | `abfp_priest` | `mystic` | Hyper-Real 2K |
| grave wight | 338 | DL50,DL54,DL67,DL79 | `kaykit_skeleton_mage` | `wight` | Hyper-Real 2K |
| great bile wyrm | 572 | DL72,DL76,DL89,DL90,DL91,DL100 | `cc0_dragon` | `wyrm` | Hyper-Real 2K |
| great crystal drake | 494 | DL72,DL73,DL100 | `cc0_wyvern` | `drake` | Hyper-Real 2K |
| great hell wyrm | 571 | DL72,DL96,DL100 | `cc0_dragon` | `wyrm` | Hyper-Real 2K |
| great ice wyrm | 562 | DL91,DL95,DL100 | `cc0_dragon` | `wyrm` | Hyper-Real 2K |
| great storm wyrm | 561 | DL72,DL73,DL91 | `cc0_dragon` | `wyrm` | Hyper-Real 2K |
| great swamp wyrm | 563 | DL96 | `cc0_dragon` | `wyrm` | Hyper-Real 2K |
| great wyrm of annihilation | 594 | DL91 | `cc0_crystal_dragon` | `great wyrm` | Hyper-Real 2K |
| great wyrm of balance | 600 | DL91,DL95,DL96 | `cc0_crystal_dragon` | `great wyrm` | Hyper-Real 2K |
| great wyrm of chaos | 579 | DL72,DL77,DL91 | `cc0_crystal_dragon` | `great wyrm` | Hyper-Real 2K |
| great wyrm of law | 580 | DL100 | `cc0_crystal_dragon` | `great wyrm` | Hyper-Real 2K |
| great wyrm of many colours | 601 | DL100 | `cc0_crystal_dragon` | `great wyrm` | Hyper-Real 2K |
| great wyrm of thunder | 573 | DL100 | `cc0_crystal_dragon` | `great wyrm` | Hyper-Real 2K |
| greater Balrog | 608 | DL79,DL94,DL96,DL100 | `abfp_balrog` | `balrog` | Hyper-Real 2K |
| greater demonic quylthulg | 566 | DL72 | `abfp_quylthulg` | `quylthulg` | Hyper-Real 2K |
| greater rotting quylthulg | 568 | DL95 | `abfp_quylthulg` | `quylthulg` | Hyper-Real 2K |
| green glutton ghost | 84 | DL22 | `abfp_spirit` | `ghost` | Hyper-Real 2K |
| green naga | 82 | DL10 | `abfp_naga` | `naga` | Hyper-Real 2K |
| grey icky thing | 88 | DL100 | `abfp_slime_jelly` | `icky` | Hyper-Real 2K |
| grey mold | 17 | DL1 | `abfp_mold` | `mold` | Hyper-Real 2K |
| grey mushroom patch | 18 | DL89 | `abfp_mushroom_patch` | `mushroom patch` | Hyper-Real 2K |
| grey wraith | 478 | DL67,DL72,DL79,DL94 | `abfp_lich` | `wraith` | Hyper-Real 2K |
| griffon | 201 | DL40 | `cc0_griffin` | `griffon` | Hyper-Real 2K |
| Grishnákh, the Hill Orc | 146 | DL11,DL32 | `quaternius_orc` | `orc` | Hyper-Real 2K |
| grizzly bear | 212 | DL23 | `cc0_bear` | `bear` | Hyper-Real 2K |
| hairy mold | 148 | DL10 | `abfp_mold` | `mold` | Hyper-Real 2K |
| half-orc | 198 | DL63 | `quaternius_orc` | `orc` | Hyper-Real 2K |
| hand druj | 525 | DL56,DL61,DL86 | `kaykit_skeleton_mage` | `hand druj` | Hyper-Real 2K |
| Harowen the Black Hand | 505 | DL66,DL70 | `kaykit_rogue_hooded` | `harowen` | Hyper-Real 2K |
| hasty ent | 507 | DL61 | `cc0_forest_monster` | `ent` | Hyper-Real 2K |
| hellhound | 454 | DL51,DL64,DL79,DL80,DL87 | `cc0_wolf` | `hellhound` | Hyper-Real 2K |
| hezrou | 509 | DL96 | `abfp_greater_demon` | `hezrou` | Hyper-Real 2K |
| hill giant | 284 | DL33 | `abfp_giant` | `hill giant` | Hyper-Real 2K |
| hill troll | 384 | DL68,DL71,DL79 | `abfp_troll` | `troll` | Hyper-Real 2K |
| Hoarmurath of Dir | 604 | DL94 | `abfp_archlich` | `hoarmurath` | Hyper-Real 2K |
| homunculus | 202 | DL18,DL22 | `quaternius_demon` | `homunculus` | Hyper-Real 2K |
| horned reaper | 569 | DL72,DL89,DL94,DL96,DL100 | `abfp_greater_demon` | `horned reaper` | Hyper-Real 2K |
| hound of Tindalos | 557 | DL70,DL96 | `cc0_wolf` | `hound` | Hyper-Real 2K |
| huorn | 350 | DL34,DL61 | `cc0_forest_monster` | `huorn` | Hyper-Real 2K |
| illusionist | 183 | DL19,DL23,DL52,DL54 | `kaykit_mage` | `illusionist` | Hyper-Real 2K |
| imp | 214 | DL28,DL40 | `quaternius_demon` | `imp` | Hyper-Real 2K |
| impact hound | 388 | DL39,DL64,DL75,DL79 | `cc0_wolf` | `hound` | Hyper-Real 2K |
| inertia hound | 387 | DL64 | `cc0_wolf` | `hound` | Hyper-Real 2K |
| iron golem | 262 | DL40 | `cc0_stone_golem` | `golem` | Hyper-Real 2K |
| ironfist priest | 169 | DL53 | `abfp_priest` | `priest` | Hyper-Real 2K |
| Itangast the Fire Drake | 508 | DL96 | `cc0_wyvern` | `drake` | Hyper-Real 2K |
| Kavlax the Many-Headed | 453 | DL78,DL91 | `abfp_hydra` | `kavlax` | Hyper-Real 2K |
| Khamûl, the Black Easterling | 606 | DL86 | `abfp_archlich` | `khamûl` | Hyper-Real 2K |
| killer brown beetle | 178 | DL20 | `abfp_louse_beetle` | `beetle` | Hyper-Real 2K |
| killer fire beetle | 300 | DL38 | `abfp_louse_beetle` | `beetle` | Hyper-Real 2K |
| killer iridescent beetle | 411 | DL84 | `abfp_louse_beetle` | `beetle` | Hyper-Real 2K |
| killer slicer beetle | 339 | DL95 | `abfp_louse_beetle` | `beetle` | Hyper-Real 2K |
| killer white beetle | 469 | DL45 | `abfp_louse_beetle` | `beetle` | Hyper-Real 2K |
| kobold shaman | 69 | DL25 | `abfp_kobold_shaman` | `kobold shaman` | Hyper-Real 2K |
| large grey snake | 78 | DL48 | `abfp_cobra` | `snake` | Hyper-Real 2K |
| large white snake | 24 | DL91 | `abfp_cobra` | `snake` | Hyper-Real 2K |
| law drake | 366 | DL54,DL72 | `cc0_wyvern` | `drake` | Hyper-Real 2K |
| lesser Balrog | 487 | DL79,DL94,DL96 | `abfp_balrog` | `balrog` | Hyper-Real 2K |
| lesser titan | 523 | DL58 | `abfp_giant` | `lesser titan` | Hyper-Real 2K |
| lich | 378 | DL67 | `abfp_lich` | `lich` | Hyper-Real 2K |
| Lorgan, Chief of the Easterlings | 404 | DL36,DL79 | `abfp_soldier` | `easterling` | Hyper-Real 2K |
| Lugdush, the Uruk | 252 | DL63 | `abfp_uruk_captain` | `uruk` | Hyper-Real 2K |
| Lungorthin, the Balrog of White Fire | 613 | DL96,DL100 | `abfp_balrog` | `balrog` | Hyper-Real 2K |
| Maeglin, the Traitor of Gondolin | 598 | DL86 | `kaykit_rogue_hooded` | `maeglin` | Hyper-Real 2K |
| mage | 314 | DL35,DL40,DL42,DL58,DL97 | `kaykit_mage` | `mage` | Hyper-Real 2K |
| Maia | 373 | DL34,DL79 | `cc0_phoenix` | `maia` | Hyper-Real 2K |
| Maia of Aulë | 532 | DL72 | `cc0_phoenix` | `maia` | Hyper-Real 2K |
| Maia of Mandos | 459 | DL86,DL91,DL95 | `cc0_phoenix` | `maia` | Hyper-Real 2K |
| Maia of Manwë | 564 | DL95 | `cc0_phoenix` | `maia` | Hyper-Real 2K |
| Maia of Nienna | 458 | DL54,DL55 | `cc0_phoenix` | `maia` | Hyper-Real 2K |
| Maia of Ulmo | 544 | DL95 | `cc0_phoenix` | `maia` | Hyper-Real 2K |
| Maia of Varda | 565 | DL72,DL95 | `cc0_phoenix` | `maia` | Hyper-Real 2K |
| Maia of Yavanna | 531 | DL76,DL95 | `cc0_phoenix` | `maia` | Hyper-Real 2K |
| Makar, the Warrior | 585 | DL97 | `kaykit_knight` | `warrior` | Hyper-Real 2K |
| manticore | 335 | DL86 | `cc0_griffin` | `manticore` | Hyper-Real 2K |
| marilith | 481 | DL89,DL94,DL96 | `abfp_greater_demon` | `marilith` | Hyper-Real 2K |
| master lich | 450 | DL67 | `abfp_archlich` | `master lich` | Hyper-Real 2K |
| master thief | 376 | DL32,DL52,DL58,DL73,DL97 | `kaykit_rogue_hooded` | `thief` | Hyper-Real 2K |
| master vampire | 396 | DL30 | `abfp_vampire` | `vampire` | Hyper-Real 2K |
| master yeek | 167 | DL22,DL63 | `abfp_yeek` | `yeek` | Hyper-Real 2K |
| mature blue dragon | 428 | DL44 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| mature gold dragon | 447 | DL46,DL50,DL68 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| mature green dragon | 429 | DL66,DL79 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| mature multi-hued dragon | 460 | DL55,DL72 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| mature red dragon | 446 | DL50,DL72 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| mature white dragon | 427 | DL68,DL91 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| metallic blue centipede | 56 | DL8 | `abfp_centipede` | `centipede` | Hyper-Real 2K |
| metallic green centipede | 35 | DL18 | `abfp_centipede` | `centipede` | Hyper-Real 2K |
| Meássë, the Bloody | 612 | DL100 | `abfp_balrog` | `meássë` | Hyper-Real 2K |
| mind flayer | 315 | DL30,DL80,DL94 | `abfp_mind_flayer` | `mind flayer` | Hyper-Real 2K |
| Morgoth, Lord of Darkness | 623 | DL100 | `abfp_morgoth` | `morgoth` | Hyper-Real 2K |
| mummified chieftain | 417 | DL52,DL96 | `cc0_zombie` | `mummified` | Hyper-Real 2K |
| mummified human | 276 | DL27 | `cc0_zombie` | `mummified` | Hyper-Real 2K |
| mummified troll | 408 | DL67,DL94,DL96 | `abfp_troll` | `troll` | Hyper-Real 2K |
| nalfeshnee | 471 | DL94,DL100 | `abfp_greater_demon` | `nalfeshnee` | Hyper-Real 2K |
| nether hound | 502 | DL64 | `cc0_wolf` | `hound` | Hyper-Real 2K |
| nether worm mass | 165 | DL95 | `abfp_worm_mass` | `worm mass` | Hyper-Real 2K |
| nether wraith | 517 | DL61,DL67,DL74,DL94 | `abfp_lich` | `wraith` | Hyper-Real 2K |
| nexus hound | 304 | DL64 | `cc0_wolf` | `hound` | Hyper-Real 2K |
| nexus vortex | 412 | DL37,DL95 | `abfp_vortex` | `vortex` | Hyper-Real 2K |
| night mare | 431 | DL67,DL96 | `cc0_unicorn` | `mare` | Hyper-Real 2K |
| nightcrawler | 559 | DL67,DL94,DL96 | `abfp_cobra` | `nightcrawler` | Hyper-Real 2K |
| nightwalker | 574 | DL67,DL72,DL79 | `abfp_vampire` | `nightwalker` | Hyper-Real 2K |
| nightwing | 536 | DL72 | `abfp_archlich` | `nightwing` | Hyper-Real 2K |
| nruling | 282 | DL40,DL96 | `quaternius_demon` | `nruling` | Hyper-Real 2K |
| ochre jelly | 179 | DL79 | `abfp_slime_jelly` | `jelly` | Hyper-Real 2K |
| ogre | 181 | DL18 | `abfp_ogre` | `ogre` | Hyper-Real 2K |
| ogre mage | 352 | DL33,DL43,DL62 | `abfp_ogre` | `ogre` | Hyper-Real 2K |
| olog | 393 | DL30,DL68,DL100 | `abfp_troll` | `olog` | Hyper-Real 2K |
| orc archer | 185 | DL25,DL30 | `abfp_kobold_archer` | `orc archer` | Hyper-Real 2K |
| orc captain | 222 | DL25 | `abfp_uruk_captain` | `orc captain` | Hyper-Real 2K |
| orc tracker | 123 | DL32,DL50 | `abfp_kobold_archer` | `orc tracker` | Hyper-Real 2K |
| Orfax, Son of Boldor | 143 | DL10,DL41,DL63,DL100 | `abfp_yeek` | `boldor` | Hyper-Real 2K |
| Ossë, Herald of Ulmo | 570 | DL95 | `abfp_spirit` | `ossë` | Hyper-Real 2K |
| osyluth | 547 | DL70,DL72,DL89,DL94,DL96 | `abfp_greater_demon` | `osyluth` | Hyper-Real 2K |
| paladin | 251 | DL19,DL22,DL54,DL62 | `kaykit_knight` | `paladin` | Hyper-Real 2K |
| panther | 155 | DL84,DL95 | `cc0_sabertooth` | `panther` | Hyper-Real 2K |
| patriarch | 444 | DL52,DL72,DL73 | `abfp_priest` | `patriarch` | Hyper-Real 2K |
| Pazuzu, Lord of Air | 602 | DL83 | `abfp_greater_demon` | `pazuzu` | Hyper-Real 2K |
| phantom | 435 | DL73 | `abfp_spirit` | `phantom` | Hyper-Real 2K |
| phase spider | 265 | DL26 | `cc0_spider` | `spider` | Hyper-Real 2K |
| pit fiend | 587 | DL89,DL94 | `abfp_greater_demon` | `pit fiend` | Hyper-Real 2K |
| pitiful-looking beggar | 8 | DL0 | `abfp_townsfolk` | `beggar` | Hyper-Real 2K |
| plasma hound | 504 | DL64,DL68 | `cc0_wolf` | `hound` | Hyper-Real 2K |
| potion mimic | 228 | DL29 | `cc0_mimic` | `mimic` | Hyper-Real 2K |
| priest | 168 | DL19,DL22,DL23,DL34,DL52,DL90 | `abfp_priest` | `priest` | Hyper-Real 2K |
| purple worm | 325 | DL44 | `abfp_worm_mass` | `worm` | Hyper-Real 2K |
| quasit | 210 | DL68 | `quaternius_demon` | `quasit` | Hyper-Real 2K |
| radiation eye | 68 | DL56 | `abfp_floating_eye` | `eye` | Hyper-Real 2K |
| ranger | 250 | DL34,DL72,DL73,DL96 | `abfp_archer` | `ranger` | Hyper-Real 2K |
| ranger chieftain | 452 | DL72,DL75 | `abfp_archer` | `ranger` | Hyper-Real 2K |
| rattlesnake | 100 | DL10,DL17 | `abfp_cobra` | `rattlesnake` | Hyper-Real 2K |
| red dragon bat | 270 | DL52,DL95 | `cc0_vampire_bat` | `bat` | Hyper-Real 2K |
| red naga | 107 | DL7 | `abfp_naga` | `naga` | Hyper-Real 2K |
| Ren the Unclean | 597 | DL72,DL94 | `abfp_archlich` | `ren the unclean` | Hyper-Real 2K |
| rock lizard | 28 | DL28 | `cc0_reptile_croc` | `lizard` | Hyper-Real 2K |
| Rogrog the Black Troll | 457 | DL68 | `abfp_troll` | `troll` | Hyper-Real 2K |
| rogue | 208 | DL34 | `kaykit_rogue_hooded` | `rogue` | Hyper-Real 2K |
| rot jelly | 94 | DL8,DL58 | `abfp_slime_jelly` | `jelly` | Hyper-Real 2K |
| sabre-tooth tiger | 243 | DL84,DL87,DL95 | `cc0_sabertooth` | `tiger` | Hyper-Real 2K |
| salamander | 44 | DL44,DL72 | `cc0_reptile_croc` | `salamander` | Hyper-Real 2K |
| Sangahyando of Umbar | 278 | DL71 | `abfp_soldier` | `umbar` | Hyper-Real 2K |
| Saruman of Many Colours | 535 | DL73,DL86,DL87,DL94 | `abfp_sorcerer` | `saruman of many` | Hyper-Real 2K |
| Scatha the Worm | 512 | DL83 | `cc0_crystal_dragon` | `scatha` | Hyper-Real 2K |
| scout | 71 | DL9 | `abfp_archer` | `scout` | Hyper-Real 2K |
| scruffy looking hobbit | 62 | DL59 | `abfp_townsfolk` | `scruffy` | Hyper-Real 2K |
| serpent of chaos | 589 | DL95 | `abfp_cobra` | `serpent` | Hyper-Real 2K |
| serpent of the brownlands | 351 | DL55,DL79,DL82,DL88,DL100 | `abfp_cobra` | `serpent` | Hyper-Real 2K |
| shade | 375 | DL36,DL67,DL89 | `abfp_spirit` | `shade` | Hyper-Real 2K |
| shadow | 497 | DL58,DL67 | `abfp_spirit` | `shadow` | Hyper-Real 2K |
| shadow drake | 360 | DL51 | `cc0_wyvern` | `drake` | Hyper-Real 2K |
| silver mouse | 80 | DL22,DL67,DL73 | `cc0_mouse` | `mouse` | Hyper-Real 2K |
| skeleton etten | 364 | DL67 | `kaykit_skeleton_warrior` | `skeleton` | Hyper-Real 2K |
| skeleton human | 171 | DL18 | `kaykit_skeleton_warrior` | `skeleton` | Hyper-Real 2K |
| skeleton troll | 334 | DL67 | `kaykit_skeleton_warrior` | `skeleton` | Hyper-Real 2K |
| skull druj | 576 | DL67 | `kaykit_skeleton_mage` | `skull druj` | Hyper-Real 2K |
| sky dragon | 595 | DL91 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| small kobold | 25 | DL32 | `abfp_kobold` | `kobold` | Hyper-Real 2K |
| snaga | 99 | DL11 | `quaternius_orc` | `snaga` | Hyper-Real 2K |
| snow troll | 318 | DL33,DL53 | `abfp_troll` | `troll` | Hyper-Real 2K |
| soldier | 36 | DL38 | `abfp_soldier` | `soldier` | Hyper-Real 2K |
| soldier ant | 30 | DL1,DL44 | `abfp_ant` | `soldier ant` | Hyper-Real 2K |
| sorcerer | 438 | DL72,DL73 | `abfp_sorcerer` | `sorcerer` | Hyper-Real 2K |
| southron archer | 426 | DL49 | `abfp_archer` | `archer` | Hyper-Real 2K |
| southron assassin | 354 | DL32,DL35,DL49,DL58 | `kaykit_rogue_hooded` | `assassin` | Hyper-Real 2K |
| spectator | 320 | DL40,DL79,DL89 | `abfp_beholder` | `spectator` | Hyper-Real 2K |
| spectre | 409 | DL67 | `abfp_spirit` | `spectre` | Hyper-Real 2K |
| spider of Gorgoroth | 541 | DL79 | `cc0_spider` | `spider` | Hyper-Real 2K |
| spirit naga | 310 | DL40 | `abfp_naga` | `naga` | Hyper-Real 2K |
| spirit troll | 434 | DL55 | `abfp_spirit` | `spirit` | Hyper-Real 2K |
| spotted mushroom patch | 59 | DL10,DL16 | `abfp_mushroom_patch` | `mushroom patch` | Hyper-Real 2K |
| squint-eyed rogue | 10 | DL0 | `kaykit_rogue_hooded` | `rogue` | Hyper-Real 2K |
| stone giant | 359 | DL56,DL88 | `abfp_giant` | `stone giant` | Hyper-Real 2K |
| stone golem | 234 | DL89 | `cc0_stone_golem` | `golem` | Hyper-Real 2K |
| stone troll | 286 | DL32,DL68,DL72 | `abfp_troll` | `troll` | Hyper-Real 2K |
| stonefoot warrior | 144 | DL11,DL14,DL23 | `abfp_soldier` | `stonefoot` | Hyper-Real 2K |
| storm giant | 486 | DL57,DL75,DL100 | `abfp_giant` | `storm giant` | Hyper-Real 2K |
| storm of Unmagic | 617 | DL95 | `abfp_vortex` | `storm of unmagic` | Hyper-Real 2K |
| tamer | 73 | DL44 | `kaykit_barbarian` | `tamer` | Hyper-Real 2K |
| tengu | 151 | DL40,DL72,DL94 | `quaternius_demon` | `tengu` | Hyper-Real 2K |
| terrified yeek | 118 | DL41,DL63 | `abfp_yeek` | `yeek` | Hyper-Real 2K |
| Tevildo, Prince of Cats | 551 | DL84,DL95 | `cc0_house_cat` | `cat` | Hyper-Real 2K |
| The Balrog of Moria | 498 | DL78,DL96 | `abfp_balrog` | `balrog` | Hyper-Real 2K |
| The Mouth of Sauron | 546 | DL72 | `abfp_morgoth` | `sauron` | Hyper-Real 2K |
| The Queen Ant | 456 | DL44 | `abfp_ant` | `ant` | Hyper-Real 2K |
| The Tarrasque | 611 | DL96,DL100 | `cc0_dragon` | `tarrasque` | Hyper-Real 2K |
| The Witch-King of Angmar | 609 | DL90,DL100 | `abfp_archlich` | `witch-king` | Hyper-Real 2K |
| tiger | 173 | DL95 | `cc0_sabertooth` | `tiger` | Hyper-Real 2K |
| time vortex | 421 | DL89,DL95 | `abfp_vortex` | `vortex` | Hyper-Real 2K |
| Tom the Stone Troll | 344 | DL30,DL32,DL36,DL61 | `abfp_troll` | `troll` | Hyper-Real 2K |
| troll blackguard | 374 | DL32 | `abfp_troll` | `troll` | Hyper-Real 2K |
| troll priest | 372 | DL76 | `abfp_troll` | `troll` | Hyper-Real 2K |
| Uglúk, the Uruk | 260 | DL63 | `abfp_uruk_captain` | `uruk` | Hyper-Real 2K |
| Uldor the Accursed | 313 | DL72 | `kaykit_knight` | `uldor` | Hyper-Real 2K |
| Ulfast, Son of Ulfang | 209 | DL55 | `kaykit_knight` | `ulfang` | Hyper-Real 2K |
| umber hulk | 206 | DL79 | `abfp_umber_hulk` | `umber hulk` | Hyper-Real 2K |
| undead beholder | 472 | DL67 | `abfp_beholder` | `beholder` | Hyper-Real 2K |
| uruk | 211 | DL63 | `abfp_uruk_captain` | `uruk` | Hyper-Real 2K |
| vampire | 305 | DL54,DL72,DL96 | `abfp_vampire` | `vampire` | Hyper-Real 2K |
| vampire bat | 277 | DL23 | `cc0_vampire_bat` | `bat` | Hyper-Real 2K |
| vampire lord | 480 | DL54,DL67,DL71,DL79,DL94,DL100 | `abfp_vampire` | `vampire` | Hyper-Real 2K |
| Vecna, the Emperor Lich | 616 | DL94,DL100 | `abfp_archlich` | `vecna` | Hyper-Real 2K |
| vrock | 442 | DL42,DL94,DL96,DL100 | `abfp_greater_demon` | `vrock` | Hyper-Real 2K |
| warg | 190 | DL11,DL25,DL30,DL63 | `cc0_werewolf` | `warg` | Hyper-Real 2K |
| warrior | 175 | DL11,DL19,DL52 | `kaykit_knight` | `warrior` | Hyper-Real 2K |
| water elemental | 370 | DL86 | `abfp_vortex` | `elemental` | Hyper-Real 2K |
| water hound | 244 | DL64 | `cc0_wolf` | `hound` | Hyper-Real 2K |
| water vortex | 256 | DL30,DL95 | `abfp_vortex` | `vortex` | Hyper-Real 2K |
| werebear | 281 | DL80 | `cc0_bear` | `werebear` | Hyper-Real 2K |
| werewolf | 248 | DL20,DL39,DL64 | `cc0_werewolf` | `werewolf` | Hyper-Real 2K |
| werewolf of Sauron | 540 | DL64,DL79 | `cc0_werewolf` | `werewolf` | Hyper-Real 2K |
| white harpy | 45 | DL2,DL54 | `abfp_harpy` | `harpy` | Hyper-Real 2K |
| white wolf | 163 | DL21,DL33,DL50,DL53 | `cc0_wolf` | `wolf` | Hyper-Real 2K |
| white worm mass | 26 | DL1 | `abfp_worm_mass` | `worm mass` | Hyper-Real 2K |
| white wraith | 423 | DL67 | `abfp_lich` | `wraith` | Hyper-Real 2K |
| wild cat | 51 | DL84,DL95 | `cc0_house_cat` | `wild cat` | Hyper-Real 2K |
| wild dog | 29 | DL9,DL95 | `cc0_town_dog` | `dog` | Hyper-Real 2K |
| will o' the wisp | 418 | DL95 | `abfp_spirit` | `wisp` | Hyper-Real 2K |
| winged horror | 484 | DL90 | `cc0_wyvern` | `winged horror` | Hyper-Real 2K |
| wolf | 153 | DL26,DL31,DL32,DL61,DL64 | `cc0_wolf` | `wolf` | Hyper-Real 2K |
| wolf chieftain | 297 | DL64 | `cc0_wolf` | `wolf` | Hyper-Real 2K |
| Wormtongue, Agent of Saruman | 116 | DL94 | `kaykit_rogue_hooded` | `wormtongue` | Hyper-Real 2K |
| xaren | 439 | DL96 | `abfp_umber_hulk` | `xaren` | Hyper-Real 2K |
| young gold dragon | 348 | DL76,DL77 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| young green dragon | 330 | DL38,DL63 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| young multi-hued dragon | 356 | DL40,DL72,DL82,DL83 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| young red dragon | 349 | DL30,DL50,DL72,DL94,DL99 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| young white dragon | 329 | DL34,DL62,DL68,DL72,DL100 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| zombified kobold | 111 | DL67 | `abfp_kobold` | `kobold` | Hyper-Real 2K |

## 5. Encountered Items Visual Resolution (211 unique, 0 default fallbacks)

### Item Visual Coverage by Angband Category (TVAL)

| Angband Category | Unique Items | Default Fallbacks | Resolved Meshes | Sample Item |
|------------------|-------------:|------------------:|-----------------|-------------|
| `TV_AMULET (20)` | 9 | 0 | `abfp_amulet` | 3 Amulets of Resist Acid {unseen} |
| `TV_ARROW (3)` | 4 | 0 | `abfp_arrows` | 29 Arrows (1d4) |
| `TV_BOLT (4)` | 1 | 0 | `abfp_bolts` | 40 Bolts (1d5) (+0,+0) |
| `TV_BOOTS (10)` | 2 | 0 | `abfp_boots` | 7 Pairs of Leather Boots [2,+0] |
| `TV_BOW (5)` | 2 | 0 | `abfp_bow` | a Long Bow (x3) |
| `TV_CLOAK (15)` | 1 | 0 | `abfp_cloak` | 40 Cloaks [1,+0] |
| `TV_DIGGING (6)` | 4 | 0 | `abfp_pickaxe` | 40 Picks (1d3) (+0,+0) |
| `TV_FLASK (27)` | 1 | 0 | `abfp_flask` | 40 Flasks of oil |
| `TV_FOOD (28)` | 4 | 0 | `abfp_bottle_drink`, `abfp_food_ration` | 2 Slices of Meat |
| `TV_GLOVES (11)` | 3 | 0 | `abfp_gloves` | a Set of Gauntlets |
| `TV_GOLD (35)` | 6 | 0 | `abfp_gems`, `abfp_gold_coins` | 135 gold pieces worth of copper |
| `TV_HAFTED (7)` | 4 | 0 | `abfp_mace`, `abfp_whip` | a Great Hammer (8d1) |
| `TV_HARD_ARMOR (17)` | 4 | 0 | `abfp_plate_armor` | Bar Chain Mail |
| `TV_HELM (12)` | 3 | 0 | `abfp_helm` | 11 Hard Leather Caps [2,+0] |
| `TV_LIGHT (19)` | 4 | 0 | `Lantern_01`, `abfp_torch_hand` | 2 Wooden Torches (5000 turns) |
| `TV_MAGIC_BOOK (30)` | 4 | 0 | `abfp_spellbook` | 40 Books of Magic Spells [Attacks and Knowledge] |
| `TV_MUSHROOM (29)` | 1 | 0 | `abfp_item_mushroom` | a Mushroom of Stoneskin {unseen} |
| `TV_NATURE_BOOK (32)` | 2 | 0 | `abfp_spellbook` | 40 Books of Nature Magics [Gifts of Nature] |
| `TV_POLEARM (8)` | 14 | 0 | `abfp_axe`, `abfp_scythe` | a Battle Axe (2d8) (+0,+0) |
| `TV_POTION (26)` | 26 | 0 | `abfp_potion` | 11 Potions of Resist Cold {unseen} |
| `TV_PRAYER_BOOK (31)` | 3 | 0 | `abfp_spellbook` | 40 Holy Books of Prayers [Cleansing Power] |
| `TV_RING (21)` | 15 | 0 | `abfp_ring` | 2 Bloodstone Rings {??} |
| `TV_ROD (24)` | 4 | 0 | `abfp_rod` | a Copper Rod |
| `TV_SCROLL (25)` | 24 | 0 | `abfp_scroll` | 12 Scrolls of Recharging {unseen} |
| `TV_SHADOW_BOOK (33)` | 4 | 0 | `abfp_spellbook` | 40 Necromantic Tomes [Dark Rituals] |
| `TV_SHIELD (14)` | 2 | 0 | `abfp_shield` | 16 Wicker Shields [2,+0] |
| `TV_SHOT (2)` | 2 | 0 | `abfp_shot_pouch` | 19 Rounded Pebbles (1d2) |
| `TV_SOFT_ARMOR (16)` | 18 | 0 | `abfp_leather_armor`, `abfp_robe` | 10 Robes [2,+2] |
| `TV_STAFF (22)` | 13 | 0 | `abfp_staff` | 2 Aspen Staves |
| `TV_SWORD (9)` | 16 | 0 | `abfp_dagger`, `antique_estoc` | 2 Daggers (1d4) (+0,+0) |
| `TV_WAND (23)` | 11 | 0 | `abfp_wand` | 2 Wands of Slow Monster (13 charges) {unseen} |

## 6. First-Person ViewModel Coverage

| ViewModel Archetype | Sightings | Sample Items |
|---------------------|----------:|--------------|
| `AXE` | 2198 | a Broad Axe (2d6) (+0,+0), a Battle Axe (2d8) (+0,+0), a Broad Axe (2d6) |
| `BOW` | 5 | a Long Bow (x3) (+0,+0), a Long Bow (x3) |
| `DAGGER` | 8010 | a Dagger (1d4) (+0,+0), a Dagger (1d4), a Main Gauche (1d5) |
| `LIGHT_LANTERN_DEFAULT` | 28 | a Lantern (7500 turns) |
| `LIGHT_TORCH` | 9242 | a Wooden Torch (5000 turns), 2 Wooden Torches (5000 turns), 40 Wooden Torches (5000 turns) |
| `MACE` | 29 | a Lead-Filled Mace (4d3), a Lead-Filled Mace (4d3) (+6,+5), a Great Hammer (8d1) |
| `PICKAXE` | 9 | 40 Shovels (1d2) (+0,+0), 40 Picks (1d3) (+0,+0), a Pick (1d3) |
| `SPEAR` | 28 | a Spear (1d6) (+0,+0), a Lance (2d8) (+0,+0), a Spear (1d6) |
| `SWORD_DEFAULT` | 33 | a Rapier (1d6) (+0,+0), a Short Sword of Slay Orc (1d7) (+6,+5) {??}, a Scimitar (4d2) (+6,+5) |
| `WHIP` | 2 | a Whip (1d3) |

## 7. Full Angband 4.2.6 DL 0–100 Gamedata Visual Cross-Check

Audited all `623` monsters and `363` objects defined for `DL 0..100` in Angband 4.2.6 `lib/gamedata/` (including species that did not spawn in this RNG seed):

- **Default-Graphics Monster Fallbacks:** None (0)
- **Default-Graphics Object Fallbacks:** None (0)
