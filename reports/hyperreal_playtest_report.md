# Angband: First Person — Automated Playtest & Graphics Anomaly Report

- **Generated (UTC):** `2026-12-18T11:23:10.036187+00:00`
- **Hero:** `TestBot` (Dwarf Warrior), Final Level `50`, HP `827/827`, Gold `1018195`
- **Depths Reached:** `DL 0` -> **`DL 100`** (Target: `DL 100`, Explored Target Depth: `True`)
- **Run Stats:** `4508` commands in `22.22s` | `301` monsters slain | `0` deaths | `7` town shops visited | `6` saves verified
- **Host Latency:** avg `2.95 ms`, p95 `6.42 ms`, max `38.07 ms`
- **Hyper-Real 2K GLBs:** `136/136` valid (`136` PBR-textured, `82` skeletal-rigged, `82` with all 5 anim clips)
- **Visual Coverage:** `358` unique creatures (`0` default-graphics fallbacks), `319` unique item kinds/stacks (`0` default-graphics fallbacks)
- **Total Unique Findings:** **0** (None)

## 1. Level-by-Level Playthrough Summary

| Depth | Turns | Tiles Visited | Known Tiles | Down Stairs | Monsters Seen | Items Seen | Hero Lv | End HP | Gold |
|------:|------:|--------------:|------------:|------------:|--------------:|-----------:|--------:|-------:|-----:|
| DL 0 (Town) | 88 | 72 | 1546 | 1 | 3 | 0 | 1 | 21/21 | 140 |
| DL 1 (50ft) | 47 | 37 | 948 | 1 | 2 | 4 | 50 | 877/877 | 1000000 |
| DL 2 (100ft) | 32 | 30 | 1085 | 0 | 0 | 1 | 50 | 877/877 | 1000000 |
| DL 3 (150ft) | 30 | 30 | 881 | 0 | 1 | 0 | 50 | 877/877 | 1000000 |
| DL 4 (200ft) | 30 | 30 | 845 | 0 | 1 | 0 | 50 | 877/877 | 1000000 |
| DL 5 (250ft) | 30 | 30 | 1130 | 0 | 1 | 0 | 50 | 877/877 | 1000000 |
| DL 6 (300ft) | 30 | 30 | 1016 | 0 | 0 | 0 | 50 | 877/877 | 1000000 |
| DL 7 (350ft) | 31 | 30 | 1088 | 0 | 3 | 1 | 50 | 877/877 | 1000000 |
| DL 8 (400ft) | 30 | 30 | 1050 | 0 | 4 | 0 | 50 | 877/877 | 1000000 |
| DL 9 (450ft) | 30 | 30 | 1015 | 0 | 0 | 0 | 50 | 877/877 | 1000000 |
| DL 10 (500ft) | 31 | 30 | 1050 | 0 | 1 | 1 | 50 | 877/877 | 1000245 |
| DL 11 (550ft) | 30 | 30 | 877 | 0 | 5 | 0 | 50 | 877/877 | 1000245 |
| DL 12 (600ft) | 39 | 30 | 1050 | 0 | 6 | 0 | 50 | 877/877 | 1000245 |
| DL 13 (650ft) | 32 | 30 | 1057 | 0 | 5 | 0 | 50 | 877/877 | 1000245 |
| DL 14 (700ft) | 34 | 30 | 996 | 0 | 7 | 0 | 50 | 877/877 | 1000245 |
| DL 15 (750ft) | 31 | 30 | 1050 | 0 | 4 | 0 | 50 | 877/877 | 1000245 |
| DL 16 (800ft) | 33 | 30 | 1011 | 0 | 1 | 2 | 50 | 902/902 | 1000245 |
| DL 17 (850ft) | 30 | 30 | 1050 | 0 | 1 | 0 | 50 | 902/902 | 1000245 |
| DL 18 (900ft) | 43 | 23 | 903 | 0 | 0 | 0 | 50 | 902/902 | 1000245 |
| DL 19 (950ft) | 33 | 30 | 936 | 0 | 8 | 5 | 50 | 902/902 | 1000245 |
| DL 20 (1000ft) | 43 | 30 | 998 | 0 | 2 | 0 | 50 | 902/902 | 1000245 |
| DL 21 (1050ft) | 46 | 26 | 966 | 0 | 2 | 0 | 50 | 902/902 | 1000245 |
| DL 22 (1100ft) | 46 | 30 | 841 | 1 | 0 | 0 | 50 | 902/902 | 1000245 |
| DL 23 (1150ft) | 48 | 30 | 1050 | 1 | 8 | 6 | 50 | 902/902 | 1000960 |
| DL 24 (1200ft) | 38 | 30 | 973 | 0 | 11 | 0 | 50 | 902/902 | 1000960 |
| DL 25 (1250ft) | 42 | 30 | 865 | 0 | 1 | 3 | 50 | 902/902 | 1000960 |
| DL 26 (1300ft) | 45 | 30 | 1050 | 0 | 5 | 6 | 50 | 902/902 | 1001395 |
| DL 27 (1350ft) | 32 | 30 | 1021 | 0 | 5 | 0 | 50 | 902/902 | 1001395 |
| DL 28 (1400ft) | 34 | 30 | 824 | 0 | 8 | 2 | 50 | 902/902 | 1001835 |
| DL 29 (1450ft) | 42 | 30 | 878 | 0 | 8 | 10 | 50 | 902/902 | 1002895 |
| DL 30 (1500ft) | 31 | 30 | 990 | 0 | 2 | 0 | 50 | 902/902 | 1002895 |
| DL 31 (1550ft) | 31 | 30 | 1050 | 0 | 1 | 0 | 50 | 902/902 | 1002895 |
| DL 32 (1600ft) | 35 | 30 | 906 | 0 | 8 | 0 | 50 | 902/902 | 1002895 |
| DL 33 (1650ft) | 47 | 30 | 1000 | 0 | 3 | 0 | 50 | 902/902 | 1002895 |
| DL 34 (1700ft) | 51 | 30 | 843 | 1 | 1 | 1 | 50 | 902/902 | 1002895 |
| DL 35 (1750ft) | 30 | 30 | 876 | 0 | 0 | 0 | 50 | 902/902 | 1002895 |
| DL 36 (1800ft) | 30 | 30 | 929 | 0 | 2 | 1 | 50 | 902/902 | 1003485 |
| DL 37 (1850ft) | 31 | 30 | 1026 | 0 | 2 | 0 | 50 | 902/902 | 1003485 |
| DL 38 (1900ft) | 31 | 30 | 1068 | 0 | 4 | 0 | 50 | 902/902 | 1003485 |
| DL 39 (1950ft) | 36 | 30 | 936 | 0 | 11 | 2 | 50 | 902/902 | 1003485 |
| DL 40 (2000ft) | 30 | 30 | 978 | 0 | 0 | 1 | 50 | 902/902 | 1003770 |
| DL 41 (2050ft) | 33 | 30 | 913 | 0 | 4 | 1 | 50 | 902/902 | 1003770 |
| DL 42 (2100ft) | 32 | 30 | 1003 | 0 | 2 | 5 | 50 | 902/902 | 1003770 |
| DL 43 (2150ft) | 38 | 30 | 794 | 0 | 1 | 4 | 50 | 902/902 | 1004245 |
| DL 44 (2200ft) | 38 | 30 | 926 | 0 | 2 | 0 | 50 | 902/902 | 1004245 |
| DL 45 (2250ft) | 49 | 30 | 860 | 0 | 6 | 8 | 50 | 902/902 | 1005115 |
| DL 46 (2300ft) | 39 | 30 | 1050 | 0 | 6 | 1 | 50 | 902/902 | 1005115 |
| DL 47 (2350ft) | 33 | 30 | 1016 | 0 | 1 | 4 | 50 | 902/902 | 1005635 |
| DL 48 (2400ft) | 33 | 30 | 976 | 0 | 2 | 2 | 50 | 902/902 | 1006520 |
| DL 49 (2450ft) | 35 | 30 | 898 | 0 | 3 | 0 | 50 | 902/902 | 1006520 |
| DL 50 (2500ft) | 37 | 30 | 1022 | 0 | 5 | 3 | 50 | 902/902 | 1007565 |
| DL 51 (2550ft) | 39 | 30 | 949 | 0 | 3 | 1 | 50 | 902/902 | 1007565 |
| DL 52 (2600ft) | 22 | 2 | 462 | 0 | 12 | 4 | 50 | 902/902 | 1007565 |
| DL 53 (2650ft) | 36 | 30 | 924 | 0 | 7 | 2 | 50 | 902/902 | 1007565 |
| DL 54 (2700ft) | 30 | 30 | 884 | 0 | 1 | 0 | 50 | 902/902 | 1007565 |
| DL 55 (2750ft) | 49 | 27 | 763 | 1 | 13 | 6 | 50 | 902/902 | 1007980 |
| DL 56 (2800ft) | 38 | 20 | 840 | 0 | 4 | 2 | 50 | 902/902 | 1007980 |
| DL 57 (2850ft) | 50 | 39 | 918 | 1 | 0 | 0 | 50 | 902/902 | 1007980 |
| DL 58 (2900ft) | 40 | 30 | 931 | 0 | 4 | 2 | 50 | 902/902 | 1008360 |
| DL 59 (2950ft) | 34 | 30 | 776 | 0 | 2 | 0 | 50 | 902/902 | 1008360 |
| DL 60 (3000ft) | 33 | 19 | 785 | 0 | 5 | 0 | 50 | 902/902 | 1008360 |
| DL 61 (3050ft) | 65 | 15 | 706 | 0 | 7 | 2 | 50 | 902/902 | 1008360 |
| DL 62 (3100ft) | 36 | 30 | 902 | 0 | 9 | 3 | 50 | 902/902 | 1008360 |
| DL 63 (3150ft) | 44 | 8 | 588 | 0 | 3 | 4 | 50 | 902/902 | 1008360 |
| DL 64 (3200ft) | 85 | 15 | 660 | 0 | 18 | 8 | 50 | 902/902 | 1009510 |
| DL 65 (3250ft) | 32 | 30 | 880 | 0 | 1 | 2 | 50 | 902/902 | 1009510 |
| DL 66 (3300ft) | 85 | 25 | 870 | 0 | 10 | 118 | 45 | 803/803 | 1009510 |
| DL 67 (3350ft) | 52 | 15 | 867 | 0 | 7 | 6 | 44 | 784/784 | 1010430 |
| DL 68 (3400ft) | 31 | 30 | 1010 | 0 | 2 | 0 | 44 | 784/784 | 1010430 |
| DL 69 (3450ft) | 85 | 20 | 806 | 0 | 20 | 7 | 50 | 902/902 | 1010430 |
| DL 70 (3500ft) | 85 | 29 | 1001 | 0 | 22 | 10 | 50 | 902/902 | 1011850 |
| DL 71 (3550ft) | 85 | 23 | 832 | 0 | 1 | 0 | 50 | 877/877 | 1011850 |
| DL 72 (3600ft) | 85 | 4 | 504 | 0 | 6 | 0 | 50 | 877/877 | 1011850 |
| DL 73 (3650ft) | 31 | 10 | 1420 | 0 | 20 | 1 | 50 | 902/902 | 1012605 |
| DL 74 (3700ft) | 35 | 30 | 975 | 0 | 2 | 0 | 50 | 902/902 | 1012605 |
| DL 75 (3750ft) | 29 | 8 | 588 | 0 | 2 | 2 | 50 | 902/902 | 1012605 |
| DL 76 (3800ft) | 56 | 29 | 959 | 0 | 7 | 5 | 50 | 902/902 | 1013830 |
| DL 77 (3850ft) | 41 | 28 | 837 | 0 | 2 | 1 | 50 | 902/902 | 1013830 |
| DL 78 (3900ft) | 37 | 30 | 892 | 0 | 5 | 1 | 50 | 902/902 | 1013830 |
| DL 79 (3950ft) | 27 | 10 | 650 | 0 | 7 | 6 | 50 | 902/902 | 1013830 |
| DL 80 (4000ft) | 85 | 32 | 1821 | 0 | 40 | 13 | 50 | 639/639 | 1014320 |
| DL 81 (4050ft) | 71 | 2 | 462 | 0 | 7 | 0 | 50 | 639/639 | 1014320 |
| DL 82 (4100ft) | 66 | 4 | 924 | 0 | 54 | 10 | 50 | 902/902 | 1014320 |
| DL 83 (4150ft) | 85 | 29 | 925 | 0 | 7 | 0 | 50 | 852/852 | 1014320 |
| DL 84 (4200ft) | 32 | 30 | 1050 | 0 | 3 | 1 | 50 | 827/827 | 1014320 |
| DL 85 (4250ft) | 30 | 30 | 888 | 0 | 1 | 0 | 50 | 827/827 | 1014320 |
| DL 86 (4300ft) | 85 | 22 | 1242 | 0 | 33 | 13 | 50 | 877/877 | 1014320 |
| DL 87 (4350ft) | 38 | 30 | 1050 | 0 | 2 | 0 | 50 | 877/877 | 1014320 |
| DL 88 (4400ft) | 85 | 13 | 645 | 0 | 13 | 3 | 50 | 877/877 | 1014320 |
| DL 89 (4450ft) | 85 | 12 | 661 | 0 | 25 | 20 | 50 | 877/877 | 1015575 |
| DL 90 (4500ft) | 56 | 10 | 1050 | 0 | 32 | 1 | 50 | 877/877 | 1015575 |
| DL 91 (4550ft) | 30 | 30 | 930 | 0 | 6 | 0 | 50 | 877/877 | 1015575 |
| DL 92 (4600ft) | 42 | 30 | 1024 | 0 | 5 | 2 | 50 | 877/877 | 1015575 |
| DL 93 (4650ft) | 85 | 11 | 651 | 0 | 11 | 2 | 50 | 664/664 | 1015575 |
| DL 94 (4700ft) | 34 | 30 | 754 | 0 | 0 | 3 | 50 | 664/664 | 1016780 |
| DL 95 (4750ft) | 49 | 24 | 1821 | 0 | 13 | 7 | 50 | 877/877 | 1016780 |
| DL 96 (4800ft) | 39 | 30 | 1006 | 1 | 6 | 1 | 50 | 877/877 | 1017420 |
| DL 97 (4850ft) | 85 | 30 | 1050 | 0 | 17 | 4 | 50 | 852/852 | 1017420 |
| DL 98 (4900ft) | 51 | 30 | 914 | 0 | 5 | 1 | 50 | 852/852 | 1017420 |
| DL 99 (4950ft) | 47 | 16 | 1176 | 0 | 13 | 1 | 50 | 852/852 | 1018195 |
| DL 100 (5000ft) | 48 | 30 | 900 | 0 | 2 | 2 | 50 | 827/827 | 1018195 |

## 2. Graphics Anomalies & Default-Graphics Findings (0)

No graphics anomalies or default-graphics fallbacks detected.

## 3. Gameplay, Protocol & Stability Issues (0)

No gameplay, protocol, or state-invariant issues detected across the run.

## 4. Encountered Creatures Visual Resolution (358)

| Monster | Kind ID | Depths | Resolved Mesh | Matched Keyword | Status |
|---------|--------:|--------|---------------|-----------------|--------|
| 2-headed hydra | 217 | DL66 | `abfp_hydra` | `hydra` | Hyper-Real 2K |
| 3-headed hydra | 240 | DL66 | `abfp_hydra` | `hydra` | Hyper-Real 2K |
| 4-headed hydra | 275 | DL64,DL66 | `abfp_hydra` | `hydra` | Hyper-Real 2K |
| 5-headed hydra | 311 | DL66 | `abfp_hydra` | `hydra` | Hyper-Real 2K |
| 6-headed hydra | 430 | DL66 | `abfp_hydra` | `hydra` | Hyper-Real 2K |
| 7-headed hydra | 436 | DL42,DL45,DL66,DL95 | `abfp_hydra` | `hydra` | Hyper-Real 2K |
| 8-headed hydra | 467 | DL66 | `abfp_hydra` | `hydra` | Hyper-Real 2K |
| 9-headed hydra | 526 | DL66,DL80,DL86 | `abfp_hydra` | `hydra` | Hyper-Real 2K |
| abyss spider | 425 | DL97 | `cc0_spider` | `spider` | Hyper-Real 2K |
| abyss worm mass | 289 | DL64 | `abfp_worm_mass` | `worm mass` | Hyper-Real 2K |
| Adunaphel the Quiet | 590 | DL82 | `abfp_archlich` | `adunaphel` | Hyper-Real 2K |
| aether hound | 578 | DL86,DL95 | `cc0_wolf` | `hound` | Hyper-Real 2K |
| aimless-looking merchant | 12 | DL0 | `abfp_townsfolk` | `aimless` | Hyper-Real 2K |
| air hound | 242 | DL20,DL23,DL32 | `cc0_wolf` | `hound` | Hyper-Real 2K |
| ancient black dragon | 499 | DL78 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| ancient blue dragon | 490 | DL52,DL86 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| ancient gold dragon | 501 | DL56,DL86 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| ancient green dragon | 492 | DL51,DL72,DL86 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| ancient multi-hued dragon | 510 | DL86,DL99 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| ancient red dragon | 500 | DL64,DL73,DL80,DL93 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| ancient spider | 483 | DL90,DL97 | `cc0_spider` | `spider` | Hyper-Real 2K |
| ancient white dragon | 491 | DL55,DL73,DL96 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| Angamaitë of Umbar | 279 | DL53 | `abfp_soldier` | `umbar` | Hyper-Real 2K |
| apprentice | 39 | DL7 | `abfp_apprentice` | `apprentice` | Hyper-Real 2K |
| Ar-Pharazôn the Golden | 521 | DL73,DL92 | `kaykit_knight` | `ar-pharazôn` | Hyper-Real 2K |
| archlich | 543 | DL70,DL83 | `abfp_archlich` | `archlich` | Hyper-Real 2K |
| baby black dragon | 134 | DL82 | `cc0_baby_dragon` | `baby` | Hyper-Real 2K |
| baby gold dragon | 139 | DL50 | `cc0_baby_dragon` | `baby` | Hyper-Real 2K |
| baby green dragon | 133 | DL69,DL95 | `cc0_baby_dragon` | `baby` | Hyper-Real 2K |
| baby multi-hued dragon | 157 | DL64,DL82 | `cc0_baby_dragon` | `baby` | Hyper-Real 2K |
| baby white dragon | 132 | DL30,DL60,DL86 | `cc0_baby_dragon` | `baby` | Hyper-Real 2K |
| banshee | 280 | DL68 | `abfp_spirit` | `banshee` | Hyper-Real 2K |
| barbazu | 522 | DL69,DL80,DL82,DL89 | `abfp_greater_demon` | `barbazu` | Hyper-Real 2K |
| barrow wight | 363 | DL82 | `kaykit_skeleton_minion` | `barrow wight` | Hyper-Real 2K |
| battle-scarred veteran | 14 | DL0 | `abfp_soldier` | `veteran` | Hyper-Real 2K |
| Beorn, the Shape-Changer | 321 | DL72,DL91 | `cc0_bear` | `beorn` | Hyper-Real 2K |
| berserker | 476 | DL55,DL62 | `kaykit_barbarian` | `berserker` | Hyper-Real 2K |
| Bert the Stone Troll | 342 | DL79 | `abfp_troll` | `troll` | Hyper-Real 2K |
| bile demon | 537 | DL66,DL69,DL82,DL88,DL89,DL90,DL93 | `quaternius_demon` | `demon` | Hyper-Real 2K |
| Bill the Stone Troll | 343 | DL79 | `abfp_troll` | `troll` | Hyper-Real 2K |
| black knight | 312 | DL29,DL30,DL32,DL55,DL80 | `kaykit_knight` | `knight` | Hyper-Real 2K |
| black mamba | 162 | DL14,DL20 | `abfp_cobra` | `mamba` | Hyper-Real 2K |
| black ogre | 193 | DL32,DL78,DL96 | `abfp_ogre` | `ogre` | Hyper-Real 2K |
| black reaver | 577 | DL73,DL80,DL83 | `abfp_morgoth` | `black reaver` | Hyper-Real 2K |
| black wraith | 488 | DL73,DL80,DL88,DL92 | `abfp_lich` | `wraith` | Hyper-Real 2K |
| black-hearted huorn | 455 | DL64,DL86 | `cc0_forest_monster` | `huorn` | Hyper-Real 2K |
| blackguard | 223 | DL82 | `kaykit_knight` | `blackguard` | Hyper-Real 2K |
| blacklock mage | 142 | DL32,DL38,DL95 | `kaykit_mage` | `mage` | Hyper-Real 2K |
| blink dog | 229 | DL19,DL89 | `cc0_town_dog` | `dog` | Hyper-Real 2K |
| blood falcon | 237 | DL79,DL80 | `cc0_eagle` | `falcon` | Hyper-Real 2K |
| blue dragon bat | 253 | DL33,DL80 | `cc0_vampire_bat` | `bat` | Hyper-Real 2K |
| blue worm mass | 77 | DL29 | `abfp_worm_mass` | `worm mass` | Hyper-Real 2K |
| blue yeek | 46 | DL8 | `abfp_yeek` | `yeek` | Hyper-Real 2K |
| bodak | 402 | DL88 | `quaternius_demon` | `bodak` | Hyper-Real 2K |
| bone golem | 556 | DL80 | `cc0_stone_golem` | `golem` | Hyper-Real 2K |
| brigand | 269 | DL28 | `kaykit_rogue_hooded` | `brigand` | Hyper-Real 2K |
| Bullroarer the Hobbit | 81 | DL26 | `abfp_townsfolk` | `hobbit` | Hyper-Real 2K |
| Cantoras, the Skeletal Lord | 607 | DL90 | `kaykit_skeleton_warrior` | `skeletal` | Hyper-Real 2K |
| Carcharoth, the Jaws of Thirst | 615 | DL97 | `cc0_wolf` | `carcharoth` | Hyper-Real 2K |
| cave bear | 140 | DL72,DL91 | `cc0_bear` | `bear` | Hyper-Real 2K |
| cave lizard | 70 | DL70 | `cc0_reptile_croc` | `lizard` | Hyper-Real 2K |
| cave ogre | 295 | DL37,DL78 | `abfp_ogre` | `ogre` | Hyper-Real 2K |
| cave orc | 104 | DL12,DL14,DL26,DL49,DL96 | `quaternius_orc` | `orc` | Hyper-Real 2K |
| chaos drake | 365 | DL39,DL80 | `cc0_wyvern` | `drake` | Hyper-Real 2K |
| chaos hound | 542 | DL82,DL97 | `cc0_wolf` | `hound` | Hyper-Real 2K |
| cloud giant | 395 | DL39,DL58,DL82 | `abfp_giant` | `cloud giant` | Hyper-Real 2K |
| cold hound | 226 | DL28,DL32,DL64,DL81,DL93 | `cc0_wolf` | `hound` | Hyper-Real 2K |
| cold vortex | 257 | DL27 | `abfp_vortex` | `vortex` | Hyper-Real 2K |
| craban | 213 | DL32 | `cc0_raven` | `craban` | Hyper-Real 2K |
| cutpurse | 37 | DL7,DL86 | `kaykit_rogue_hooded` | `cutpurse` | Hyper-Real 2K |
| dark dwarven lord | 249 | DL95 | `abfp_soldier` | `dwarven` | Hyper-Real 2K |
| death drake | 493 | DL73,DL75,DL82 | `cc0_wyvern` | `drake` | Hyper-Real 2K |
| death knight | 419 | DL38,DL87 | `abfp_lich` | `death knight` | Hyper-Real 2K |
| death mold | 482 | DL56,DL59,DL61 | `abfp_mold` | `mold` | Hyper-Real 2K |
| death quasit | 443 | DL99 | `quaternius_demon` | `quasit` | Hyper-Real 2K |
| demilich | 515 | DL70 | `abfp_archlich` | `demilich` | Hyper-Real 2K |
| demonic quylthulg | 473 | DL76 | `abfp_quylthulg` | `quylthulg` | Hyper-Real 2K |
| demonologist | 405 | DL61 | `abfp_sorcerer` | `demonologist` | Hyper-Real 2K |
| disenchanter worm mass | 433 | DL41,DL67 | `abfp_worm_mass` | `worm mass` | Hyper-Real 2K |
| doombat | 357 | DL42,DL50 | `cc0_vampire_bat` | `doombat` | Hyper-Real 2K |
| dracolich | 519 | DL79,DL86,DL89 | `cc0_dragon` | `dracolich` | Hyper-Real 2K |
| dracolisk | 520 | DL86 | `abfp_hydra` | `dracolisk` | Hyper-Real 2K |
| dread | 468 | DL63,DL70,DL80,DL82,DL89,DL95 | `abfp_spirit` | `dread` | Hyper-Real 2K |
| dreadlord | 538 | DL80 | `abfp_archlich` | `dreadlord` | Hyper-Real 2K |
| dreadmaster | 516 | DL60,DL70,DL80,DL82 | `abfp_archlich` | `dreadmaster` | Hyper-Real 2K |
| drolem | 514 | DL80 | `cc0_stone_golem` | `drolem` | Hyper-Real 2K |
| drúadan druid | 358 | DL34 | `abfp_priest` | `druid` | Hyper-Real 2K |
| Dwar, Dog Lord of Waw | 603 | DL99 | `abfp_archlich` | `dwar` | Hyper-Real 2K |
| dúnadan of Angmar | 403 | DL98 | `kaykit_knight` | `dúnadan` | Hyper-Real 2K |
| earth elemental | 379 | DL58,DL63,DL64 | `abfp_vortex` | `elemental` | Hyper-Real 2K |
| earth hound | 241 | DL51,DL55,DL64,DL77 | `cc0_wolf` | `hound` | Hyper-Real 2K |
| Easterling champion | 267 | DL24,DL28,DL55 | `abfp_soldier` | `easterling` | Hyper-Real 2K |
| eastern dwarf | 113 | DL95 | `abfp_soldier` | `dwarf` | Hyper-Real 2K |
| elder vampire | 528 | DL80,DL83 | `abfp_vampire` | `vampire` | Hyper-Real 2K |
| emperor wight | 416 | DL70 | `abfp_archlich` | `emperor wight` | Hyper-Real 2K |
| energy hound | 227 | DL53,DL62,DL99 | `cc0_wolf` | `hound` | Hyper-Real 2K |
| energy vortex | 331 | DL91 | `abfp_vortex` | `vortex` | Hyper-Real 2K |
| ethereal dragon | 495 | DL88,DL89 | `cc0_crystal_dragon` | `ethereal dragon` | Hyper-Real 2K |
| evil eye | 231 | DL49 | `abfp_floating_eye` | `eye` | Hyper-Real 2K |
| eye druj | 549 | DL73,DL80,DL86 | `abfp_floating_eye` | `eye` | Hyper-Real 2K |
| Feagwath, the Undead Sorcerer | 586 | DL80,DL95 | `abfp_archlich` | `feagwath` | Hyper-Real 2K |
| forest troll | 215 | DL17,DL33 | `abfp_troll` | `troll` | Hyper-Real 2K |
| forest wight | 272 | DL25,DL28,DL70 | `kaykit_skeleton_mage` | `forest wight` | Hyper-Real 2K |
| frost giant | 309 | DL64 | `cc0_yeti` | `frost giant` | Hyper-Real 2K |
| fruit bat | 31 | DL10 | `cc0_vampire_bat` | `bat` | Hyper-Real 2K |
| Fundin Bluecloak | 529 | DL62 | `abfp_soldier` | `fundin` | Hyper-Real 2K |
| fury | 593 | DL82,DL84,DL89,DL90 | `abfp_greater_demon` | `fury` | Hyper-Real 2K |
| gallant | 72 | DL7,DL52,DL86 | `abfp_soldier` | `gallant` | Hyper-Real 2K |
| gelatinous cube | 207 | DL23 | `abfp_gelatinous_cube` | `gelatinous cube` | Hyper-Real 2K |
| gelugon | 560 | DL69,DL88,DL89,DL90,DL97 | `abfp_greater_demon` | `gelugon` | Hyper-Real 2K |
| ghost | 345 | DL70,DL80 | `abfp_spirit` | `ghost` | Hyper-Real 2K |
| ghoul | 298 | DL36,DL86 | `quaternius_creep` | `ghoul` | Hyper-Real 2K |
| giant army ant | 337 | DL60 | `abfp_ant` | `ant` | Hyper-Real 2K |
| giant black scorpion | 324 | DL69,DL80 | `abfp_scorpion` | `scorpion` | Hyper-Real 2K |
| giant clear centipede | 200 | DL11 | `abfp_centipede` | `centipede` | Hyper-Real 2K |
| giant fire ant | 390 | DL81 | `abfp_ant` | `ant` | Hyper-Real 2K |
| giant fire tick | 294 | DL82,DL90,DL97 | `abfp_louse_beetle` | `tick` | Hyper-Real 2K |
| giant firefly | 290 | DL29 | `cc0_hornet` | `firefly` | Hyper-Real 2K |
| giant grey ant | 291 | DL82 | `abfp_ant` | `ant` | Hyper-Real 2K |
| giant red frog | 109 | DL36 | `abfp_frog` | `frog` | Hyper-Real 2K |
| giant red scorpion | 219 | DL11,DL90 | `abfp_scorpion` | `scorpion` | Hyper-Real 2K |
| giant roc | 440 | DL61 | `cc0_phoenix` | `roc` | Hyper-Real 2K |
| giant tarantula | 199 | DL90 | `cc0_spider` | `tarantula` | Hyper-Real 2K |
| giant white ant | 63 | DL12 | `abfp_ant` | `ant` | Hyper-Real 2K |
| giant white centipede | 20 | DL1 | `abfp_centipede` | `centipede` | Hyper-Real 2K |
| giant white tick | 147 | DL80,DL97 | `abfp_louse_beetle` | `tick` | Hyper-Real 2K |
| giant yellow scorpion | 263 | DL39,DL82,DL90,DL97 | `abfp_scorpion` | `scorpion` | Hyper-Real 2K |
| glabrezu | 463 | DL50,DL58,DL99 | `abfp_greater_demon` | `glabrezu` | Hyper-Real 2K |
| Golfimbul, the Hill Orc Chief | 166 | DL26 | `abfp_uruk_captain` | `golfimbul` | Hyper-Real 2K |
| Gorbag, the Orc Captain | 233 | DL23 | `abfp_uruk_captain` | `orc captain` | Hyper-Real 2K |
| gorgon | 485 | DL69 | `abfp_naga` | `gorgon` | Hyper-Real 2K |
| Gothmog, the High Captain of Balrogs | 618 | DL98 | `abfp_balrog` | `balrog` | Hyper-Real 2K |
| grand master mystic | 524 | DL62,DL82,DL97 | `abfp_priest` | `mystic` | Hyper-Real 2K |
| grave wight | 338 | DL82 | `kaykit_skeleton_mage` | `grave wight` | Hyper-Real 2K |
| great bile wyrm | 572 | DL82,DL86 | `cc0_dragon` | `wyrm` | Hyper-Real 2K |
| great crystal drake | 494 | DL100 | `cc0_wyvern` | `drake` | Hyper-Real 2K |
| great earth elemental | 533 | DL90 | `abfp_vortex` | `elemental` | Hyper-Real 2K |
| great hell wyrm | 571 | DL82,DL86,DL97 | `cc0_dragon` | `wyrm` | Hyper-Real 2K |
| great ice wyrm | 562 | DL86 | `cc0_dragon` | `wyrm` | Hyper-Real 2K |
| great storm wyrm | 561 | DL82,DL88 | `cc0_dragon` | `wyrm` | Hyper-Real 2K |
| great swamp wyrm | 563 | DL71,DL82 | `cc0_dragon` | `wyrm` | Hyper-Real 2K |
| great water elemental | 545 | DL64 | `abfp_vortex` | `elemental` | Hyper-Real 2K |
| great wyrm of annihilation | 594 | DL86 | `cc0_crystal_dragon` | `great wyrm` | Hyper-Real 2K |
| great wyrm of balance | 600 | DL82 | `cc0_crystal_dragon` | `great wyrm` | Hyper-Real 2K |
| great wyrm of chaos | 579 | DL82,DL86 | `cc0_crystal_dragon` | `great wyrm` | Hyper-Real 2K |
| great wyrm of law | 580 | DL86 | `cc0_crystal_dragon` | `great wyrm` | Hyper-Real 2K |
| great wyrm of many colours | 601 | DL82,DL86,DL99 | `cc0_crystal_dragon` | `great wyrm` | Hyper-Real 2K |
| great wyrm of thunder | 573 | DL82,DL86,DL99 | `cc0_crystal_dragon` | `great wyrm` | Hyper-Real 2K |
| greater Balrog | 608 | DL89,DL90 | `abfp_balrog` | `balrog` | Hyper-Real 2K |
| greater demonic quylthulg | 566 | DL95 | `abfp_quylthulg` | `quylthulg` | Hyper-Real 2K |
| greater rotting quylthulg | 568 | DL74,DL76 | `abfp_quylthulg` | `quylthulg` | Hyper-Real 2K |
| greater titan | 550 | DL67,DL73 | `abfp_giant` | `greater titan` | Hyper-Real 2K |
| green glutton ghost | 84 | DL70,DL82 | `abfp_spirit` | `ghost` | Hyper-Real 2K |
| green icky thing | 110 | DL8,DL14 | `abfp_slime_jelly` | `icky` | Hyper-Real 2K |
| green mold | 120 | DL12 | `abfp_mold` | `mold` | Hyper-Real 2K |
| green naga | 82 | DL15 | `abfp_naga` | `naga` | Hyper-Real 2K |
| green ooze | 54 | DL5 | `abfp_slime_jelly` | `ooze` | Hyper-Real 2K |
| grey mold | 17 | DL4 | `abfp_mold` | `mold` | Hyper-Real 2K |
| grey wraith | 478 | DL52,DL73,DL82,DL89 | `abfp_lich` | `wraith` | Hyper-Real 2K |
| griffon | 201 | DL21 | `cc0_griffin` | `griffon` | Hyper-Real 2K |
| Grip, Farmer Maggot's Dog | 47 | DL13 | `cc0_town_dog` | `dog` | Hyper-Real 2K |
| Grishnákh, the Hill Orc | 146 | DL26,DL96 | `quaternius_orc` | `orc` | Hyper-Real 2K |
| grizzly bear | 212 | DL72,DL91 | `cc0_bear` | `bear` | Hyper-Real 2K |
| half-orc | 198 | DL46 | `quaternius_orc` | `orc` | Hyper-Real 2K |
| hand druj | 525 | DL73,DL76,DL90 | `kaykit_skeleton_mage` | `hand druj` | Hyper-Real 2K |
| hasty ent | 507 | DL52 | `cc0_forest_monster` | `ent` | Hyper-Real 2K |
| hellhound | 454 | DL80,DL97 | `cc0_wolf` | `hellhound` | Hyper-Real 2K |
| hezrou | 509 | DL56,DL89,DL90,DL99 | `abfp_greater_demon` | `hezrou` | Hyper-Real 2K |
| hill giant | 284 | DL39,DL84,DL98 | `abfp_giant` | `hill giant` | Hyper-Real 2K |
| hippogriff | 158 | DL14,DL31 | `cc0_griffin` | `hippogriff` | Hyper-Real 2K |
| horned reaper | 569 | DL69,DL89,DL90 | `abfp_greater_demon` | `horned reaper` | Hyper-Real 2K |
| hound of Tindalos | 557 | DL80 | `cc0_wolf` | `hound` | Hyper-Real 2K |
| Huan, Wolfhound of the Valar | 614 | DL82 | `cc0_wolf` | `huan` | Hyper-Real 2K |
| huorn | 350 | DL52 | `cc0_forest_monster` | `huorn` | Hyper-Real 2K |
| Ibun, Son of Mîm | 273 | DL45 | `abfp_soldier` | `mîm` | Hyper-Real 2K |
| ice elemental | 407 | DL90 | `abfp_vortex` | `elemental` | Hyper-Real 2K |
| illusionist | 183 | DL13 | `kaykit_mage` | `illusionist` | Hyper-Real 2K |
| imp | 214 | DL87 | `quaternius_demon` | `imp` | Hyper-Real 2K |
| inertia hound | 387 | DL92 | `cc0_wolf` | `hound` | Hyper-Real 2K |
| ironfist priest | 169 | DL15 | `abfp_priest` | `priest` | Hyper-Real 2K |
| Itangast the Fire Drake | 508 | DL86,DL99 | `cc0_wyvern` | `drake` | Hyper-Real 2K |
| jabberwock | 554 | DL82 | `cc0_wyvern` | `jabberwock` | Hyper-Real 2K |
| Ji Indur Dawndeath | 599 | DL82 | `abfp_archlich` | `ji indur` | Hyper-Real 2K |
| Kavlax the Many-Headed | 453 | DL41 | `abfp_hydra` | `kavlax` | Hyper-Real 2K |
| Khamûl, the Black Easterling | 606 | DL82,DL83 | `abfp_archlich` | `khamûl` | Hyper-Real 2K |
| Khîm, Son of Mîm | 274 | DL27,DL45,DL59 | `abfp_soldier` | `mîm` | Hyper-Real 2K |
| killer brown beetle | 178 | DL11,DL13,DL70 | `abfp_louse_beetle` | `beetle` | Hyper-Real 2K |
| killer fire beetle | 300 | DL39,DL70 | `abfp_louse_beetle` | `beetle` | Hyper-Real 2K |
| killer red beetle | 288 | DL37 | `abfp_louse_beetle` | `beetle` | Hyper-Real 2K |
| killer stag beetle | 261 | DL64 | `abfp_louse_beetle` | `beetle` | Hyper-Real 2K |
| killer white beetle | 469 | DL64 | `abfp_louse_beetle` | `beetle` | Hyper-Real 2K |
| kobold | 32 | DL24 | `abfp_kobold` | `kobold` | Hyper-Real 2K |
| kobold archer | 79 | DL24 | `abfp_kobold_archer` | `kobold archer` | Hyper-Real 2K |
| kobold shaman | 69 | DL24 | `abfp_kobold_shaman` | `kobold shaman` | Hyper-Real 2K |
| large kobold | 86 | DL24 | `abfp_kobold` | `kobold` | Hyper-Real 2K |
| large white snake | 24 | DL21 | `abfp_cobra` | `snake` | Hyper-Real 2K |
| lemure | 122 | DL8 | `quaternius_demon` | `lemure` | Hyper-Real 2K |
| lesser Balrog | 487 | DL70,DL80,DL89 | `abfp_balrog` | `balrog` | Hyper-Real 2K |
| lich | 378 | DL80,DL81,DL83 | `abfp_lich` | `lich` | Hyper-Real 2K |
| lord of Carn Dûm | 479 | DL55 | `kaykit_knight` | `carn dûm` | Hyper-Real 2K |
| Lugdush, the Uruk | 252 | DL46 | `abfp_uruk_captain` | `uruk` | Hyper-Real 2K |
| Lungorthin, the Balrog of White Fire | 613 | DL89,DL90 | `abfp_balrog` | `balrog` | Hyper-Real 2K |
| Maeglin, the Traitor of Gondolin | 598 | DL89,DL91 | `kaykit_rogue_hooded` | `maeglin` | Hyper-Real 2K |
| mage | 314 | DL24,DL29,DL33,DL80,DL82 | `kaykit_mage` | `mage` | Hyper-Real 2K |
| magma elemental | 410 | DL90 | `abfp_vortex` | `elemental` | Hyper-Real 2K |
| Maia | 373 | DL39 | `cc0_phoenix` | `maia` | Hyper-Real 2K |
| Maia of Aulë | 532 | DL90 | `cc0_phoenix` | `maia` | Hyper-Real 2K |
| Maia of Mandos | 459 | DL90 | `cc0_phoenix` | `maia` | Hyper-Real 2K |
| Maia of Manwë | 564 | DL90 | `cc0_phoenix` | `maia` | Hyper-Real 2K |
| Maia of Nienna | 458 | DL90 | `cc0_phoenix` | `maia` | Hyper-Real 2K |
| Maia of Oromë | 506 | DL64 | `cc0_phoenix` | `maia` | Hyper-Real 2K |
| Maia of Ulmo | 544 | DL64,DL90 | `cc0_phoenix` | `maia` | Hyper-Real 2K |
| Maia of Varda | 565 | DL90 | `cc0_phoenix` | `maia` | Hyper-Real 2K |
| Maia of Yavanna | 531 | DL61,DL64 | `cc0_phoenix` | `maia` | Hyper-Real 2K |
| manticore | 335 | DL82 | `cc0_griffin` | `manticore` | Hyper-Real 2K |
| marilith | 481 | DL48,DL79,DL88,DL89 | `abfp_greater_demon` | `marilith` | Hyper-Real 2K |
| master lich | 450 | DL70,DL80 | `abfp_archlich` | `master lich` | Hyper-Real 2K |
| master mystic | 496 | DL80,DL86 | `abfp_priest` | `mystic` | Hyper-Real 2K |
| master thief | 376 | DL62,DL82 | `kaykit_rogue_hooded` | `thief` | Hyper-Real 2K |
| master vampire | 396 | DL38,DL67,DL69,DL70,DL73,DL82 | `abfp_vampire` | `vampire` | Hyper-Real 2K |
| mature black dragon | 448 | DL82 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| mature blue dragon | 428 | DL95 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| mature gold dragon | 447 | DL41,DL50 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| mature green dragon | 429 | DL69,DL86 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| mature multi-hued dragon | 460 | DL43 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| mature red dragon | 446 | DL53,DL92 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| mature white dragon | 427 | DL60,DL75,DL96 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| metallic blue centipede | 56 | DL11 | `abfp_centipede` | `centipede` | Hyper-Real 2K |
| metallic red centipede | 65 | DL3,DL11,DL23 | `abfp_centipede` | `centipede` | Hyper-Real 2K |
| mind flayer | 315 | DL28,DL69 | `abfp_mind_flayer` | `mind flayer` | Hyper-Real 2K |
| minotaur | 441 | DL55,DL56 | `cc0_auroch` | `minotaur` | Hyper-Real 2K |
| mountain troll | 414 | DL39 | `abfp_troll` | `troll` | Hyper-Real 2K |
| Mughash the Kobold Lord | 115 | DL24 | `abfp_kobold` | `kobold` | Hyper-Real 2K |
| multi-hued hound | 466 | DL73 | `cc0_wolf` | `hound` | Hyper-Real 2K |
| mummified troll | 408 | DL80 | `abfp_troll` | `troll` | Hyper-Real 2K |
| mystic | 362 | DL69 | `abfp_priest` | `mystic` | Hyper-Real 2K |
| Mîm, Betrayer of Turin | 299 | DL45 | `abfp_soldier` | `mîm` | Hyper-Real 2K |
| mûmak | 389 | DL64 | `cc0_mammoth` | `mûmak` | Hyper-Real 2K |
| nalfeshnee | 471 | DL46,DL50,DL69,DL70,DL88,DL93,DL97 | `abfp_greater_demon` | `nalfeshnee` | Hyper-Real 2K |
| Nan, the Giant | 558 | DL76 | `abfp_giant` | `nan, the giant` | Hyper-Real 2K |
| neekerbreeker | 259 | DL44 | `cc0_hornet` | `neekerbreeker` | Hyper-Real 2K |
| nether worm mass | 165 | DL38 | `abfp_worm_mass` | `worm mass` | Hyper-Real 2K |
| nether wraith | 517 | DL67,DL73,DL83,DL90 | `abfp_lich` | `wraith` | Hyper-Real 2K |
| night mare | 431 | DL69 | `cc0_unicorn` | `mare` | Hyper-Real 2K |
| nightcrawler | 559 | DL69 | `abfp_cobra` | `nightcrawler` | Hyper-Real 2K |
| nightwalker | 574 | DL80 | `abfp_vampire` | `nightwalker` | Hyper-Real 2K |
| nightwing | 536 | DL70,DL77 | `abfp_archlich` | `nightwing` | Hyper-Real 2K |
| ogre | 181 | DL14,DL45,DL78 | `abfp_ogre` | `ogre` | Hyper-Real 2K |
| ogre chieftain | 340 | DL78 | `abfp_ogre` | `ogre` | Hyper-Real 2K |
| ogre mage | 352 | DL93 | `abfp_ogre` | `ogre` | Hyper-Real 2K |
| olog | 393 | DL73 | `abfp_troll` | `olog` | Hyper-Real 2K |
| orc archer | 185 | DL14,DL19,DL23,DL62 | `abfp_kobold_archer` | `orc archer` | Hyper-Real 2K |
| orc tracker | 123 | DL13,DL19,DL23 | `abfp_kobold_archer` | `orc tracker` | Hyper-Real 2K |
| Ossë, Herald of Ulmo | 570 | DL98 | `abfp_spirit` | `ossë` | Hyper-Real 2K |
| osyluth | 547 | DL69,DL88,DL89,DL99 | `abfp_greater_demon` | `osyluth` | Hyper-Real 2K |
| paladin | 251 | DL29,DL32,DL55 | `kaykit_knight` | `paladin` | Hyper-Real 2K |
| panther | 155 | DL45 | `cc0_sabertooth` | `panther` | Hyper-Real 2K |
| patriarch | 444 | DL82 | `abfp_priest` | `patriarch` | Hyper-Real 2K |
| Pazuzu, Lord of Air | 602 | DL88,DL89,DL90 | `abfp_greater_demon` | `pazuzu` | Hyper-Real 2K |
| phantom | 435 | DL80 | `abfp_spirit` | `phantom` | Hyper-Real 2K |
| phase spider | 265 | DL62,DL90 | `cc0_spider` | `spider` | Hyper-Real 2K |
| pit fiend | 587 | DL88,DL89,DL93 | `abfp_greater_demon` | `pit fiend` | Hyper-Real 2K |
| poltergeist | 55 | DL95 | `abfp_spirit` | `poltergeist` | Hyper-Real 2K |
| priest | 168 | DL24,DL39,DL93 | `abfp_priest` | `priest` | Hyper-Real 2K |
| pseudo-dragon | 150 | DL24,DL44 | `cc0_baby_dragon` | `pseudo-dragon` | Hyper-Real 2K |
| Quaker, Master of Earth | 464 | DL89,DL90 | `abfp_vortex` | `quaker` | Hyper-Real 2K |
| ranger | 250 | DL28,DL32,DL55 | `abfp_archer` | `ranger` | Hyper-Real 2K |
| ranger chieftain | 452 | DL82,DL86 | `abfp_archer` | `ranger` | Hyper-Real 2K |
| Ren the Unclean | 597 | DL97 | `abfp_archlich` | `ren the unclean` | Hyper-Real 2K |
| Rogrog the Black Troll | 457 | DL73 | `abfp_troll` | `troll` | Hyper-Real 2K |
| rogue | 208 | DL29,DL39,DL55,DL80 | `kaykit_rogue_hooded` | `rogue` | Hyper-Real 2K |
| ruffian | 124 | DL97 | `kaykit_rogue` | `ruffian` | Hyper-Real 2K |
| sabre-tooth tiger | 243 | DL27,DL52,DL74 | `cc0_sabertooth` | `tiger` | Hyper-Real 2K |
| salamander | 44 | DL8,DL15 | `cc0_reptile_croc` | `salamander` | Hyper-Real 2K |
| Sangahyando of Umbar | 278 | DL53 | `abfp_soldier` | `umbar` | Hyper-Real 2K |
| Saruman of Many Colours | 535 | DL80 | `abfp_sorcerer` | `saruman of many` | Hyper-Real 2K |
| Sauron, the Sorcerer | 619 | DL99 | `abfp_morgoth` | `sauron` | Hyper-Real 2K |
| Scatha the Worm | 512 | DL86 | `cc0_crystal_dragon` | `scatha` | Hyper-Real 2K |
| scruffy looking hobbit | 62 | DL12 | `abfp_townsfolk` | `scruffy` | Hyper-Real 2K |
| shade | 375 | DL82 | `abfp_spirit` | `shade` | Hyper-Real 2K |
| shadow | 497 | DL52,DL70,DL82 | `abfp_spirit` | `shadow` | Hyper-Real 2K |
| shardstorm | 415 | DL66,DL72,DL90 | `abfp_vortex` | `shardstorm` | Hyper-Real 2K |
| shimmering mold | 308 | DL53 | `abfp_mold` | `mold` | Hyper-Real 2K |
| singing, happy drunk | 11 | DL0 | `abfp_townsfolk` | `drunk` | Hyper-Real 2K |
| skeleton etten | 364 | DL65,DL81 | `kaykit_skeleton_warrior` | `skeleton` | Hyper-Real 2K |
| skeleton human | 171 | DL98 | `kaykit_skeleton_warrior` | `skeleton` | Hyper-Real 2K |
| skeleton orc | 121 | DL29 | `kaykit_skeleton_warrior` | `skeleton` | Hyper-Real 2K |
| skeleton troll | 334 | DL83 | `kaykit_skeleton_warrior` | `skeleton` | Hyper-Real 2K |
| skull druj | 576 | DL89,DL90 | `kaykit_skeleton_mage` | `skull druj` | Hyper-Real 2K |
| small kobold | 25 | DL24 | `abfp_kobold` | `kobold` | Hyper-Real 2K |
| Smaug the Golden | 539 | DL61,DL89 | `cc0_crystal_dragon` | `smaug` | Hyper-Real 2K |
| snaga | 99 | DL23,DL49,DL82,DL97 | `quaternius_orc` | `snaga` | Hyper-Real 2K |
| snow troll | 318 | DL28,DL81 | `abfp_troll` | `troll` | Hyper-Real 2K |
| soldier ant | 30 | DL1 | `abfp_ant` | `soldier ant` | Hyper-Real 2K |
| southron assassin | 354 | DL55,DL80,DL82 | `kaykit_rogue_hooded` | `assassin` | Hyper-Real 2K |
| spectator | 320 | DL46 | `abfp_beholder` | `spectator` | Hyper-Real 2K |
| spectre | 409 | DL82 | `abfp_spirit` | `spectre` | Hyper-Real 2K |
| spider of Gorgoroth | 541 | DL80,DL90,DL97 | `cc0_spider` | `spider` | Hyper-Real 2K |
| spirit naga | 310 | DL88 | `abfp_naga` | `naga` | Hyper-Real 2K |
| spirit troll | 434 | DL70,DL73,DL80,DL82 | `abfp_spirit` | `spirit` | Hyper-Real 2K |
| spotted mushroom patch | 59 | DL12 | `abfp_mushroom_patch` | `mushroom patch` | Hyper-Real 2K |
| stegocentipede | 176 | DL27 | `abfp_centipede` | `stegocentipede` | Hyper-Real 2K |
| stiffbeard sorcerer | 449 | DL52 | `abfp_sorcerer` | `sorcerer` | Hyper-Real 2K |
| stone giant | 359 | DL51 | `abfp_giant` | `stone giant` | Hyper-Real 2K |
| stone troll | 286 | DL55,DL100 | `abfp_troll` | `troll` | Hyper-Real 2K |
| stonefoot warrior | 144 | DL15,DL24 | `abfp_soldier` | `stonefoot` | Hyper-Real 2K |
| storm giant | 486 | DL53,DL82,DL85 | `abfp_giant` | `storm giant` | Hyper-Real 2K |
| tamer | 73 | DL52 | `kaykit_barbarian` | `tamer` | Hyper-Real 2K |
| tengu | 151 | DL14 | `quaternius_demon` | `tengu` | Hyper-Real 2K |
| Tevildo, Prince of Cats | 551 | DL89 | `cc0_house_cat` | `cat` | Hyper-Real 2K |
| The Balrog of Moria | 498 | DL69,DL90 | `abfp_balrog` | `balrog` | Hyper-Real 2K |
| The Mouth of Sauron | 546 | DL73 | `abfp_morgoth` | `sauron` | Hyper-Real 2K |
| The Phoenix | 513 | DL61 | `cc0_phoenix` | `phoenix` | Hyper-Real 2K |
| The Witch-King of Angmar | 609 | DL82,DL86,DL99 | `abfp_archlich` | `witch-king` | Hyper-Real 2K |
| Thuringwethil, the Vampire Messenger | 552 | DL69 | `abfp_vampire` | `vampire` | Hyper-Real 2K |
| time hound | 503 | DL93 | `cc0_wolf` | `hound` | Hyper-Real 2K |
| Tom the Stone Troll | 344 | DL79,DL82 | `abfp_troll` | `troll` | Hyper-Real 2K |
| trapper | 401 | DL67 | `cc0_kraken` | `trapper` | Hyper-Real 2K |
| troll blackguard | 374 | DL95 | `abfp_troll` | `troll` | Hyper-Real 2K |
| troll priest | 372 | DL52,DL73,DL86 | `abfp_troll` | `troll` | Hyper-Real 2K |
| troll scavenger | 302 | DL73,DL86 | `abfp_troll` | `troll` | Hyper-Real 2K |
| Tselakus, the Dreadlord | 555 | DL70,DL82 | `abfp_archlich` | `dreadlord` | Hyper-Real 2K |
| umber hulk | 206 | DL64 | `abfp_umber_hulk` | `umber hulk` | Hyper-Real 2K |
| undead beholder | 472 | DL63 | `abfp_beholder` | `beholder` | Hyper-Real 2K |
| Ungoliant, the Unlight | 581 | DL79,DL80,DL82,DL90 | `cc0_spider` | `ungoliant` | Hyper-Real 2K |
| uruk | 211 | DL19,DL23,DL46 | `abfp_uruk_captain` | `uruk` | Hyper-Real 2K |
| Uvatha the Horseman | 588 | DL81 | `abfp_archlich` | `uvatha` | Hyper-Real 2K |
| vampire | 305 | DL69,DL80 | `abfp_vampire` | `vampire` | Hyper-Real 2K |
| vampire bat | 277 | DL52 | `cc0_vampire_bat` | `bat` | Hyper-Real 2K |
| vampire lord | 480 | DL69,DL70,DL73,DL80,DL82 | `abfp_vampire` | `vampire` | Hyper-Real 2K |
| Vampire-Sauron | 622 | DL99 | `abfp_vampire` | `vampire` | Hyper-Real 2K |
| vrock | 442 | DL70,DL82,DL88 | `abfp_greater_demon` | `vrock` | Hyper-Real 2K |
| warg | 190 | DL19,DL26 | `cc0_werewolf` | `warg` | Hyper-Real 2K |
| warrior | 175 | DL13,DL39,DL52,DL93 | `kaykit_knight` | `warrior` | Hyper-Real 2K |
| water vortex | 256 | DL60,DL64 | `abfp_vortex` | `vortex` | Hyper-Real 2K |
| werebear | 281 | DL72,DL91 | `cc0_bear` | `werebear` | Hyper-Real 2K |
| wereworm | 382 | DL82 | `abfp_worm_mass` | `wereworm` | Hyper-Real 2K |
| white harpy | 45 | DL27,DL55 | `abfp_harpy` | `harpy` | Hyper-Real 2K |
| white icky thing | 21 | DL46 | `abfp_slime_jelly` | `icky` | Hyper-Real 2K |
| white wolf | 163 | DL19,DL28,DL76 | `cc0_wolf` | `wolf` | Hyper-Real 2K |
| white wraith | 423 | DL70,DL80,DL92 | `abfp_lich` | `wraith` | Hyper-Real 2K |
| wild dog | 29 | DL19 | `cc0_town_dog` | `dog` | Hyper-Real 2K |
| winged horror | 484 | DL61,DL86 | `cc0_wyvern` | `winged horror` | Hyper-Real 2K |
| witch | 156 | DL93 | `kaykit_mage` | `witch` | Hyper-Real 2K |
| wolf | 153 | DL19,DL76,DL84,DL89,DL96 | `cc0_wolf` | `wolf` | Hyper-Real 2K |
| wolf chieftain | 297 | DL76 | `cc0_wolf` | `wolf` | Hyper-Real 2K |
| wyvern | 264 | DL67 | `cc0_wyvern` | `wyvern` | Hyper-Real 2K |
| xaren | 439 | DL48,DL62,DL93 | `abfp_umber_hulk` | `xaren` | Hyper-Real 2K |
| yellow mushroom patch | 40 | DL58 | `abfp_mushroom_patch` | `mushroom patch` | Hyper-Real 2K |
| yeti | 126 | DL12 | `cc0_yeti` | `yeti` | Hyper-Real 2K |
| young black dragon | 347 | DL47,DL82,DL86 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| young blue dragon | 328 | DL39,DL68,DL69,DL95 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| young gold dragon | 348 | DL41 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| young multi-hued dragon | 356 | DL54,DL67,DL89 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| young red dragon | 349 | DL53,DL80,DL97 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| young white dragon | 329 | DL29,DL62,DL86 | `cc0_dragon` | `dragon` | Hyper-Real 2K |
| zombified human | 172 | DL16 | `cc0_zombie` | `zombified` | Hyper-Real 2K |
| zombified orc | 159 | DL81 | `quaternius_orc` | `orc` | Hyper-Real 2K |

## 5. Encountered Items Visual Resolution (319 unique, 0 default fallbacks)

### Item Visual Coverage by Angband Category (TVAL)

| Angband Category | Unique Items | Default Fallbacks | Resolved Meshes | Sample Item |
|------------------|-------------:|------------------:|-----------------|-------------|
| `TV_AMULET (20)` | 9 | 0 | `abfp_amulet` | 5 Amulets of Slow Digestion {unseen} |
| `TV_ARROW (3)` | 3 | 0 | `abfp_arrows` | 20 Arrows (1d4) |
| `TV_BOLT (4)` | 1 | 0 | `abfp_bolts` | 5 Bolts (1d5) (+0,+0) |
| `TV_BOOTS (10)` | 13 | 0 | `abfp_boots` | 2 Pairs of Iron Shod Boots [4,+0] |
| `TV_BOW (5)` | 1 | 0 | `abfp_bow` | a Short Bow (x2) |
| `TV_CHEST (1)` | 1 | 0 | `abfp_chest` | a Small wooden chest (gas trap) |
| `TV_CLOAK (15)` | 2 | 0 | `abfp_cloak` | 40 Cloaks [1,+0] |
| `TV_DIGGING (6)` | 3 | 0 | `abfp_pickaxe` | 40 Picks (1d3) (+0,+0) |
| `TV_DRAG_ARMOR (18)` | 1 | 0 | `abfp_dragon_armor` | White Dragon Scale Mail |
| `TV_FLASK (27)` | 2 | 0 | `abfp_flask` | 40 Flasks of oil |
| `TV_FOOD (28)` | 3 | 0 | `abfp_food_ration`, `abfp_slime_mold` | 2 Slime Molds |
| `TV_GLOVES (11)` | 2 | 0 | `abfp_gloves` | a Set of Alchemist's Gloves |
| `TV_GOLD (35)` | 7 | 0 | `abfp_gems`, `abfp_gold_coins` | 1255 gold pieces worth of rubies |
| `TV_HAFTED (7)` | 55 | 0 | `abfp_flail`, `abfp_mace`, `abfp_staff`, `abfp_whip` | 9 Whips (1d3) (+0,+0) |
| `TV_HARD_ARMOR (17)` | 4 | 0 | `abfp_plate_armor` | Adamantite Plate Mail |
| `TV_HELM (12)` | 19 | 0 | `abfp_helm` | 10 Hard Leather Caps [2,+3] |
| `TV_LIGHT (19)` | 3 | 0 | `Lantern_01`, `abfp_torch_hand` | 40 Wooden Torches (5000 turns) |
| `TV_MAGIC_BOOK (30)` | 4 | 0 | `abfp_spellbook` | 40 Books of Magic Spells [Attacks and Knowledge] |
| `TV_MUSHROOM (29)` | 3 | 0 | `abfp_item_mushroom` | a Firm Mushroom |
| `TV_NATURE_BOOK (32)` | 2 | 0 | `abfp_spellbook` | 40 Books of Nature Magics [Gifts of Nature] |
| `TV_POLEARM (8)` | 16 | 0 | `abfp_axe`, `abfp_scythe`, `abfp_spear` | a Broad Axe (2d6) |
| `TV_POTION (26)` | 21 | 0 | `abfp_potion` | 2 Hazy Potions |
| `TV_PRAYER_BOOK (31)` | 4 | 0 | `abfp_spellbook` | 40 Holy Books of Prayers [Cleansing Power] |
| `TV_RING (21)` | 19 | 0 | `abfp_ring` | 2 Rings of Open Wounds {unseen} |
| `TV_ROD (24)` | 7 | 0 | `abfp_rod` | a Chromium Rod |
| `TV_SCROLL (25)` | 22 | 0 | `abfp_scroll` | 12 Scrolls of Blessing {unseen} |
| `TV_SHADOW_BOOK (33)` | 5 | 0 | `abfp_spellbook` | 40 Necromantic Tomes [Dark Rituals] |
| `TV_SHIELD (14)` | 5 | 0 | `abfp_shield` | 7 Small Metal Shields [5,+0] |
| `TV_SHOT (2)` | 2 | 0 | `abfp_shot_pouch` | 19 Mithril Shots (2d4) |
| `TV_SOFT_ARMOR (16)` | 32 | 0 | `abfp_leather_armor`, `abfp_robe` | 4 Robes [2,+0] |
| `TV_STAFF (22)` | 15 | 0 | `abfp_staff` | 2 Staves of Sleep Monsters (14 charges) {unseen} |
| `TV_SWORD (9)` | 21 | 0 | `abfp_dagger`, `antique_estoc` | a Bastard Sword (3d4) |
| `TV_WAND (23)` | 12 | 0 | `abfp_wand` | 2 Bronze Wands |

## 6. First-Person ViewModel Coverage

| ViewModel Archetype | Sightings | Sample Items |
|---------------------|----------:|--------------|
| `AXE` | 6 | a Broad Axe (2d6), a Lochaber Axe (3d8) |
| `BOW` | 2 | a Short Bow (x2) |
| `DAGGER` | 4540 | a Dagger (1d4) (+0,+0), a Dagger (1d4) (-1,-1), a Dagger (1d4) (-2,-2) |
| `FLAIL` | 3504 | a Flail (2d6), a Flail (2d6) (+6,+3), a Flail (2d6) (+5,+2) |
| `LIGHT_LANTERN_DEFAULT` | 1 | a Lantern (7500 turns) |
| `LIGHT_TORCH` | 7029 | a Wooden Torch (5000 turns), 40 Wooden Torches (5000 turns), a Wooden Torch (4999 turns) |
| `MACE` | 12970 | a Lucerne Hammer (2d5) (+0,+0), a Mace (2d4) (+5,+6), a Mace (2d4) |
| `PICKAXE` | 14 | 40 Shovels (1d2) (+0,+0), 40 Picks (1d3) (+0,+0), a Mattock (1d8) |
| `SPEAR` | 352 | a Scythe (5d3), the Scythe 'Avavir' (5d3) (+18,+12) [+30] <+3> {??}, a Scythe (5d3) (+5,+4) |
| `STAFF` | 11 | a Quarterstaff (1d9) |
| `SWORD_DEFAULT` | 7316 | a Rapier (1d6) (+0,+0), a Bastard Sword (3d4), a Bastard Sword (3d4) (+0,+0) |
| `WHIP` | 3505 | 9 Whips (1d3) (+0,+0), a Whip (1d3), a Whip (1d3) (+4,+6) |

## 7. Full Angband 4.2.6 DL 0–100 Gamedata Visual Cross-Check

Audited all `623` monsters and `363` objects defined for `DL 0..100` in Angband 4.2.6 `lib/gamedata/` (including species that did not spawn in this RNG seed):

- **Default-Graphics Monster Fallbacks:** None (0)
- **Default-Graphics Object Fallbacks:** None (0)
