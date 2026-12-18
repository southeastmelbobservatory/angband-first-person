#!/usr/bin/env python3
"""Autonomous Playtest & Graphics-Anomaly Audit Agent for Angband: First Person.

Plays the real authoritative Angband 4.2.6 C host across Town (DL 0) and at
least the first 6 dungeon levels (DL 1..6), exercising birth, town shopping,
exploration, door interaction, combat, healing, loot pickup/equipping,
quick-saving, and stairs while continuously auditing:

  1. Visual & Graphics Anomalies (default/fallback creature meshes, default/
     fallback item meshes, unidentified zero-category items, coarse visual
     proxies, first-person viewmodel fallbacks, primitive BasicShapes terrain/
     projectiles, stacked-item Z-fighting overlaps, missing flying-species
     hover rules, and assets/raw file/GLB integrity).
  2. Gameplay, Protocol & State Issues (desynced occupancy flags, visible
     UNKNOWN terrain, zero-HP ghost monsters, tile collisions, impassable
     player coordinates, stuck commands, command latency spikes, buffer
     truncation, save-turn invariants, shop activation, and unexpected deaths).
  3. Optional Live Unreal Runtime Cross-Check (--unreal-project / --unreal-log)
     ingesting [ABFP VisualAudit] warnings, engine warnings/errors, and stalls.

Uses Python 3 standard library only (zero pip dependencies).
"""

from __future__ import annotations

import argparse
import collections
import concurrent.futures
import dataclasses
import datetime
import json
import math
import os
import pathlib
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
from typing import Any, Optional

# ---------------------------------------------------------------------------
# Protocol & Angband 4.2.6 Authoritative Tables
# ---------------------------------------------------------------------------

TERRAIN_UNKNOWN = 0
TERRAIN_FLOOR = 1
TERRAIN_WALL = 2
TERRAIN_DOOR_CLOSED = 3
TERRAIN_STAIRS_UP = 4
TERRAIN_STAIRS_DOWN = 5
TERRAIN_RUBBLE = 6
TERRAIN_SHOP = 7
TERRAIN_DOOR_OPEN = 8
TERRAIN_DOOR_BROKEN = 9
TERRAIN_TRAP = 10
TERRAIN_VEIN = 11
TERRAIN_LAVA = 12

TERRAIN_NAMES: dict[int, str] = {
    TERRAIN_UNKNOWN: "UNKNOWN",
    TERRAIN_FLOOR: "FLOOR",
    TERRAIN_WALL: "WALL",
    TERRAIN_DOOR_CLOSED: "DOOR_CLOSED",
    TERRAIN_STAIRS_UP: "STAIRS_UP",
    TERRAIN_STAIRS_DOWN: "STAIRS_DOWN",
    TERRAIN_RUBBLE: "RUBBLE",
    TERRAIN_SHOP: "SHOP",
    TERRAIN_DOOR_OPEN: "DOOR_OPEN",
    TERRAIN_DOOR_BROKEN: "DOOR_BROKEN",
    TERRAIN_TRAP: "TRAP",
    TERRAIN_VEIN: "VEIN",
    TERRAIN_LAVA: "LAVA",
}

WALKABLE_TERRAINS = {
    TERRAIN_FLOOR,
    TERRAIN_STAIRS_UP,
    TERRAIN_STAIRS_DOWN,
    TERRAIN_SHOP,
    TERRAIN_DOOR_OPEN,
    TERRAIN_DOOR_BROKEN,
    TERRAIN_TRAP,
    TERRAIN_LAVA,
}

IMPASSABLE_TERRAINS = {
    TERRAIN_UNKNOWN,
    TERRAIN_WALL,
    TERRAIN_VEIN,
    TERRAIN_DOOR_CLOSED,
    TERRAIN_RUBBLE,
}

ENTITY_MONSTER = 1
ENTITY_OBJECT = 2

EVENT_NAMES: dict[int, str] = {
    0: "NONE",
    1: "ENTITY_MOVED",
    2: "ATTACK",
    3: "DAMAGE",
    4: "SPELL",
    5: "PICKUP",
    6: "DEATH",
    7: "TERRAIN_CHANGED",
}

# Exact Angband 4.2.6 src/list-tvals.h enum values
TVAL_NAMES: dict[int, str] = {
    0: "TV_NULL",
    1: "TV_CHEST",
    2: "TV_SHOT",
    3: "TV_ARROW",
    4: "TV_BOLT",
    5: "TV_BOW",
    6: "TV_DIGGING",
    7: "TV_HAFTED",
    8: "TV_POLEARM",
    9: "TV_SWORD",
    10: "TV_BOOTS",
    11: "TV_GLOVES",
    12: "TV_HELM",
    13: "TV_CROWN",
    14: "TV_SHIELD",
    15: "TV_CLOAK",
    16: "TV_SOFT_ARMOR",
    17: "TV_HARD_ARMOR",
    18: "TV_DRAG_ARMOR",
    19: "TV_LIGHT",
    20: "TV_AMULET",
    21: "TV_RING",
    22: "TV_STAFF",
    23: "TV_WAND",
    24: "TV_ROD",
    25: "TV_SCROLL",
    26: "TV_POTION",
    27: "TV_FLASK",
    28: "TV_FOOD",
    29: "TV_MUSHROOM",
    30: "TV_MAGIC_BOOK",
    31: "TV_PRAYER_BOOK",
    32: "TV_NATURE_BOOK",
    33: "TV_SHADOW_BOOK",
    34: "TV_OTHER_BOOK",
    35: "TV_GOLD",
}

ITEM_FLAG_USABLE = 0x001
ITEM_FLAG_WEARABLE = 0x002
ITEM_FLAG_POTION = 0x004
ITEM_FLAG_SCROLL = 0x008
ITEM_FLAG_FOOD = 0x010
ITEM_FLAG_FUEL = 0x020
ITEM_FLAG_SELLABLE = 0x040
ITEM_FLAG_AMMO = 0x080
ITEM_FLAG_QUIVER = 0x100
ITEM_FLAG_THROWABLE = 0x200

DIR_INFO: dict[tuple[int, int], tuple[str, str, int]] = {
    (0, -1): ("MOVE_NORTH", "ALTER_NORTH", 8),
    (0, 1): ("MOVE_SOUTH", "ALTER_SOUTH", 2),
    (-1, 0): ("MOVE_WEST", "ALTER_WEST", 4),
    (1, 0): ("MOVE_EAST", "ALTER_EAST", 6),
    (-1, -1): ("MOVE_NORTH_WEST", "ALTER_NORTH_WEST", 7),
    (1, -1): ("MOVE_NORTH_EAST", "ALTER_NORTH_EAST", 9),
    (-1, 1): ("MOVE_SOUTH_WEST", "ALTER_SOUTH_WEST", 1),
    (1, 1): ("MOVE_SOUTH_EAST", "ALTER_SOUTH_EAST", 3),
}

# Exact floating-species tokens from ABFPCreatureActor.cpp:SetCreatureAppearance
CPP_FLOATING_TOKENS = (
    "eye", "beholder", "bat", "ghost", "wraith", "phantom", "spirit",
    "spectre", "phoenix", "wyvern", "hornet", "vortex", "raven", "eagle", "bird",
)

# Flying/hovering creatures that look grounded if not matched by CPP_FLOATING_TOKENS
EXPECTED_FLYING_KEYWORDS = (
    "hawk", "falcon", "crow", "sparrow", "pigeon", "woodpecker", "owl",
    "wasp", "bee", "mosquito", "butterfly", "moth", "dragonfly", "fruit fly",
    "bluebottle", "harpy", "griffin", "griffon", "hippogriff", "imp",
    "angel", "seraph", "sylph", "fairy", "pixie", "will-o'-wisp", "quasit",
    "mephit", "homunculus", "drake", "dragon", "shadow", "poltergeist",
)

# Severity ranking
SEVERITY_ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3, "INFO": 4}


# ---------------------------------------------------------------------------
# Exact C++ Word-Boundary Matcher (ABFPVisualCatalog.cpp:MatchesWordKeyword)
# ---------------------------------------------------------------------------

def matches_word_keyword(lower_name: str, lower_keyword: str) -> bool:
    """Bit-for-bit port of ABFPVisualCatalog.cpp::MatchesWordKeyword."""
    if not lower_keyword:
        return False
    name_len = len(lower_name)
    key_len = len(lower_keyword)
    search_start = 0
    while search_start <= name_len - key_len:
        pos = lower_name.find(lower_keyword, search_start)
        if pos == -1:
            return False
        left_ok = (pos == 0) or (not lower_name[pos - 1].isalpha())
        after = pos + key_len
        right_ok = (after >= name_len) or (not lower_name[after].isalpha())
        if not right_ok and lower_name[after] == "s":
            right_ok = (after + 1 >= name_len) or (not lower_name[after + 1].isalpha())
        elif (
            not right_ok
            and lower_name[after] == "e"
            and after + 1 < name_len
            and lower_name[after + 1] == "s"
        ):
            right_ok = (after + 2 >= name_len) or (not lower_name[after + 2].isalpha())
        if left_ok and right_ok:
            return True
        search_start = pos + 1
    return False


# ---------------------------------------------------------------------------
# Finding Data Structure
# ---------------------------------------------------------------------------

@dataclasses.dataclass
class AuditFinding:
    key: str
    severity: str       # CRITICAL, HIGH, MEDIUM, LOW, INFO
    domain: str         # GRAPHICS, GAMEPLAY, PROTOCOL, ASSET_INTEGRITY, UNREAL_LOG
    code: str
    title: str
    details: str
    depths: set[int] = dataclasses.field(default_factory=set)
    occurrences: int = 0
    first_turn: int = 0
    examples: list[str] = dataclasses.field(default_factory=list)

    def record(self, depth: int, turn: int, example: str = "") -> None:
        self.occurrences += 1
        if self.occurrences == 1:
            self.first_turn = turn
        self.depths.add(depth)
        if example and example not in self.examples and len(self.examples) < 6:
            self.examples.append(example)

    def to_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "severity": self.severity,
            "domain": self.domain,
            "code": self.code,
            "title": self.title,
            "details": self.details,
            "depths": sorted(self.depths),
            "occurrences": self.occurrences,
            "first_turn": self.first_turn,
            "examples": self.examples,
        }


# ---------------------------------------------------------------------------
# Visual Catalog & Asset Auditor (Mirrors Unreal Client Resolution)
# ---------------------------------------------------------------------------

@dataclasses.dataclass
class CreatureRule:
    entry_id: str
    entry_name: str
    keyword: str
    source: str
    dest: str
    rigged: bool
    has_raw_file: bool
    is_hyperreal: bool = False


@dataclasses.dataclass
class ItemRule:
    entry_id: str
    entry_name: str
    category_id: int       # -1 for unscoped
    variant_id: int        # -1 for any
    name_contains: str     # "" for blanket tval
    dest: str
    has_raw_file: bool
    is_hyperreal: bool = False


class VisualCatalogAuditor:
    """Reproduces Unreal's DA_DungeonVisualCatalog, ABFPCreatureActor,
    ABFPItemActor, ABFPDungeonActor, and ABFPFirstPersonPawn asset lookups
    against assets/manifest.json, assets/hyperreal/meshes/, and assets/raw/."""

    def __init__(self, repo_root: pathlib.Path, findings: dict[str, AuditFinding]) -> None:
        self.repo_root = repo_root
        self.manifest_path = repo_root / "assets" / "manifest.json"
        self.raw_root = repo_root / "assets" / "raw"
        self.hyperreal_root = repo_root / "assets" / "hyperreal" / "meshes"
        self.findings = findings
        self.manifest: dict[str, Any] = json.loads(self.manifest_path.read_text(encoding="utf-8"))

        self.creature_rules: list[CreatureRule] = []
        self.default_creature_id: str = "kaykit_rogue_hooded"
        self.item_rules: list[ItemRule] = []
        self.default_item_id: str = "brass_goblets"
        self.terrain_slots: dict[str, dict[str, Any]] = {}
        self.item_meshes_by_id: set[str] = set()
        self.raw_assets_present = self.raw_root.is_dir() and any(self.raw_root.iterdir())
        self.hyperreal_assets_present = self.hyperreal_root.is_dir() and any(self.hyperreal_root.rglob("*.glb"))
        self.hyperreal_creature_ids: set[str] = set()
        self.hyperreal_item_ids: set[str] = set()

        # Dynamically inspect live C++ & importer wiring so resolved fixes stop flagging
        # and future regressions are caught immediately.
        self.cpp_floating_tokens: tuple[str, ...] = self._read_cpp_floating_tokens()
        self.has_town_vein_variants = False
        self.has_custom_shop_facade = False
        self.has_custom_broken_door = False
        self.has_custom_torch_flame = False
        self.has_custom_arrow_projectile = False
        self.has_custom_spell_projectile = False
        self.has_stack_item_spread = False
        self.has_ranged_viewmodels = False

        # Coverage tracking
        self.creatures_seen: dict[str, dict[str, Any]] = {}
        self.items_seen: dict[tuple[int, str], dict[str, Any]] = {}
        self.viewmodels_seen: dict[str, dict[str, Any]] = {}
        self.terrains_seen: dict[tuple[int, int], int] = collections.Counter()

        self._build_catalog_tables()
        self._inspect_client_wiring()

    def _read_cpp_floating_tokens(self) -> tuple[str, ...]:
        cpp_path = self.repo_root / "client" / "Source" / "AngbandFirstPerson" / "Private" / "ABFPCreatureActor.cpp"
        if not cpp_path.is_file():
            return CPP_FLOATING_TOKENS
        src = cpp_path.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"bFloatingSpecies\s*=\s*([\s\S]*?);", src)
        if not m:
            return CPP_FLOATING_TOKENS
        tokens = tuple(re.findall(r'TEXT\("([^"]+)"\)', m.group(1)))
        return tokens if tokens else CPP_FLOATING_TOKENS

    def _inspect_client_wiring(self) -> None:
        imp_path = self.repo_root / "tools" / "import-assets-to-unreal.py"
        dungeon_cpp = self.repo_root / "client" / "Source" / "AngbandFirstPerson" / "Private" / "ABFPDungeonActor.cpp"
        pawn_cpp = self.repo_root / "client" / "Source" / "AngbandFirstPerson" / "Private" / "ABFPFirstPersonPawn.cpp"

        imp_src = imp_path.read_text(encoding="utf-8", errors="replace") if imp_path.is_file() else ""
        dng_src = dungeon_cpp.read_text(encoding="utf-8", errors="replace") if dungeon_cpp.is_file() else ""
        pwn_src = pawn_cpp.read_text(encoding="utf-8", errors="replace") if pawn_cpp.is_file() else ""

        self.has_town_vein_variants = 'town_terrain.set_editor_property("vein_wall_variants"' in imp_src
        self.has_custom_shop_facade = (
            "dungeon.shop" in self.terrain_slots and "has_custom_shop_facade" in imp_src
        )
        self.has_custom_broken_door = (
            "dungeon.door_broken" in self.terrain_slots and "has_custom_broken_door" in imp_src
        )
        self.has_custom_torch_flame = (
            "dungeon.torch_flame" in self.terrain_slots and "TorchFlameMesh" in dng_src
        )
        self.has_custom_arrow_projectile = (
            "abfp_projectile_arrow" in self.item_meshes_by_id and "ProjectileArrowMesh" in dng_src
        )
        self.has_custom_spell_projectile = (
            "abfp_projectile_bolt" in self.item_meshes_by_id and "ProjectileSpellMesh" in dng_src
        )
        self.has_stack_item_spread = "ItemStackSlotByTile" in dng_src
        self.has_ranged_viewmodels = (
            "FirstPersonBow" in pwn_src and "FirstPersonCrossbow" in pwn_src and "FirstPersonSling" in pwn_src
        )

    def _add_finding(
        self,
        key: str,
        severity: str,
        domain: str,
        code: str,
        title: str,
        details: str,
        depth: int,
        turn: int,
        example: str = "",
    ) -> None:
        f = self.findings.get(key)
        if f is None:
            f = AuditFinding(
                key=key,
                severity=severity,
                domain=domain,
                code=code,
                title=title,
                details=details,
            )
            self.findings[key] = f
        f.record(depth, turn, example)

    def _build_catalog_tables(self) -> None:
        # 1. Terrain slots
        for entry in self.manifest.get("terrain_meshes", []):
            slot = entry.get("catalog_slot", "")
            if slot:
                self.terrain_slots[slot] = entry

        # 2. Item rules (exact order of import-assets-to-unreal.py: item_meshes then polyhaven_models)
        def _emit_item(entry_id: str, cfg: dict[str, Any], dest: str, has_raw: bool) -> None:
            base = cfg.get("entry_name", entry_id)
            scoped_cid = cfg.get("scoped_category_id")
            if scoped_cid is not None:
                for kw in cfg.get("scoped_keywords", []):
                    self.item_rules.append(
                        ItemRule(entry_id, f"{base}_Cat{scoped_cid}_{kw}", int(scoped_cid), -1, kw, dest, has_raw)
                    )
            for cid in cfg.get("category_ids", []):
                self.item_rules.append(
                    ItemRule(entry_id, f"{base}_Cat{cid}", int(cid), -1, "", dest, has_raw)
                )
            kws = cfg.get("keywords") or ([cfg["name_contains"]] if cfg.get("name_contains") else [])
            for kw in kws:
                self.item_rules.append(
                    ItemRule(entry_id, f"{base}_{kw}", -1, -1, kw, dest, has_raw)
                )

        for entry in self.manifest.get("item_meshes", []):
            dest = entry.get("dest", "")
            hr_item = self.hyperreal_root / "items" / f"{entry['id']}.glb"
            is_hr = hr_item.is_file() and hr_item.stat().st_size > 8192
            if is_hr:
                self.hyperreal_item_ids.add(entry["id"])
            has_raw = is_hr or ((self.raw_root / dest).is_file() if dest else False)
            self.item_meshes_by_id.add(entry["id"])
            _emit_item(entry["id"], entry, f"hyperreal/meshes/items/{entry['id']}.glb" if is_hr else dest, has_raw)
            if is_hr:
                for ir in reversed(self.item_rules):
                    if ir.entry_id != entry["id"]:
                        break
                    ir.is_hyperreal = True

        for entry in self.manifest.get("polyhaven_models", []):
            dest_dir = entry.get("dest_dir", "")
            model_dir = self.raw_root / dest_dir if dest_dir else None
            has_raw = bool(model_dir and model_dir.is_dir() and any(model_dir.glob("*.gltf")))
            if "catalog_item" in entry:
                _emit_item(entry["id"], entry["catalog_item"], dest_dir, has_raw)
            if entry["id"] == "brass_goblets":
                self.default_item_id = "brass_goblets"

        # 3. Creature rules (exact order of manifest["creatures"])
        default_candidates = {
            "kaykit_rogue_hooded": 0,
            "kaykit_rogue": 1,
            "quaternius_orc": 2,
            "quaternius_demon": 3,
        }
        best_prio = 999
        for entry in self.manifest.get("creatures", []):
            dest = entry.get("dest", "")
            hr_creature = self.hyperreal_root / "creatures" / f"{entry['id']}.glb"
            is_hr = hr_creature.is_file() and hr_creature.stat().st_size > 8192
            if is_hr:
                self.hyperreal_creature_ids.add(entry["id"])
            has_raw = is_hr or ((self.raw_root / dest).is_file() if dest else False)
            prio = default_candidates.get(entry["id"], 999)
            if prio < best_prio:
                best_prio = prio
                self.default_creature_id = entry["id"]
            for kw in entry.get("keywords", []):
                self.creature_rules.append(
                    CreatureRule(
                        entry_id=entry["id"],
                        entry_name=f"{entry['id']}_{kw}",
                        keyword=kw,
                        source="hyperreal_2k" if is_hr else entry.get("source", "external"),
                        dest=f"hyperreal/meshes/creatures/{entry['id']}.glb" if is_hr else dest,
                        rigged=bool(entry.get("rigged", False)),
                        has_raw_file=has_raw,
                        is_hyperreal=is_hr,
                    )
                )

    def audit_raw_assets_integrity(self) -> dict[str, int]:
        """Verify manifest files in assets/raw/ and hyper-real 2K GLBs in assets/hyperreal/meshes/."""
        stats = {
            "checked": 0,
            "ok": 0,
            "missing": 0,
            "corrupt": 0,
            "hyperreal_checked": 0,
            "hyperreal_ok": 0,
            "hyperreal_corrupt": 0,
            "hyperreal_rigged": 0,
            "hyperreal_5anim_ok": 0,
            "hyperreal_textured": 0,
        }

        # Always audit hyper-real 2K GLBs when present (independent of assets/raw/)
        if self.hyperreal_assets_present:
            hr_catalog_path = self.repo_root / "assets" / "hyperreal" / "concepts" / "catalog.json"
            rig_strategies: dict[str, str] = {}
            if hr_catalog_path.is_file():
                try:
                    hr_cat = json.loads(hr_catalog_path.read_text(encoding="utf-8"))
                    rig_strategies = {a["id"]: a.get("rig_strategy", "") for a in hr_cat.get("assets", [])}
                except Exception:
                    pass
            expected_anim_keys = ("idle", "walk", "attack", "hit", "death")
            for sub, section, kind in (("creatures", "creatures", "creature"), ("items", "item_meshes", "item")):
                for entry in self.manifest.get(section, []):
                    aid = entry["id"]
                    p = self.hyperreal_root / sub / f"{aid}.glb"
                    if not p.is_file():
                        continue
                    stats["hyperreal_checked"] += 1
                    err = self._validate_binary_header(p)
                    if err:
                        stats["hyperreal_corrupt"] += 1
                        self._add_finding(
                            key=f"ASSET:hr_corrupt:{sub}/{aid}",
                            severity="CRITICAL",
                            domain="ASSET_INTEGRITY",
                            code="CORRUPT_HYPERREAL_GLB",
                            title=f"Corrupt hyper-real {kind} GLB: {aid}",
                            details=f"Hyper-real GLB '{p.relative_to(self.repo_root)}' failed validation: {err}",
                            depth=0,
                            turn=0,
                            example=str(p.relative_to(self.repo_root)),
                        )
                        continue
                    stats["hyperreal_ok"] += 1
                    # Inspect textures, skeleton, and baked animations from GLB JSON header
                    try:
                        data = p.read_bytes()
                        jlen = struct.unpack_from("<I", data, 12)[0]
                        gltf = json.loads(data[20 : 20 + jlen].decode("utf-8"))
                        imgs = gltf.get("images", [])
                        if imgs:
                            stats["hyperreal_textured"] += 1
                        else:
                            self._add_finding(
                                key=f"ASSET:hr_notex:{sub}/{aid}",
                                severity="HIGH",
                                domain="ASSET_INTEGRITY",
                                code="HYPERREAL_GLB_NO_TEXTURES",
                                title=f"Hyper-real {kind} GLB has no embedded textures: {aid}",
                                details=f"'{p.relative_to(self.repo_root)}' has 0 embedded glTF images (will render untextured in UE 5.8).",
                                depth=0,
                                turn=0,
                                example=aid,
                            )
                        if sub == "creatures":
                            has_skin = bool(gltf.get("skins"))
                            anim_names = [str(a.get("name", "")).lower() for a in gltf.get("animations", [])]
                            if has_skin:
                                stats["hyperreal_rigged"] += 1
                                missing_clips = [k for k in expected_anim_keys if not any(k in an for an in anim_names)]
                                if not missing_clips:
                                    stats["hyperreal_5anim_ok"] += 1
                                else:
                                    self._add_finding(
                                        key=f"ASSET:hr_missing_anims:{aid}",
                                        severity="MEDIUM",
                                        domain="ASSET_INTEGRITY",
                                        code="HYPERREAL_MISSING_ANIM_CLIPS",
                                        title=f"Hyper-real creature '{aid}' missing baked animation clips: {', '.join(missing_clips)}",
                                        details=f"Found clips {anim_names} in '{p.relative_to(self.repo_root)}'.",
                                        depth=0,
                                        turn=0,
                                        example=aid,
                                    )
                            elif rig_strategies.get(aid) == "skeletal_unirig":
                                self._add_finding(
                                    key=f"ASSET:hr_unrigged:{aid}",
                                    severity="MEDIUM",
                                    domain="ASSET_INTEGRITY",
                                    code="HYPERREAL_CREATURE_UNRIGGED",
                                    title=f"Expected articulated hyper-real creature '{aid}' has no glTF skin",
                                    details=f"'{p.relative_to(self.repo_root)}' has rig_strategy=skeletal_unirig in catalog.json but 0 glTF skins.",
                                    depth=0,
                                    turn=0,
                                    example=aid,
                                )
                    except Exception:
                        pass

        if not self.raw_assets_present:
            self._add_finding(
                key="ASSET:raw_dir_absent",
                severity="INFO",
                domain="ASSET_INTEGRITY",
                code="RAW_ASSETS_NOT_FETCHED",
                title="assets/raw/ directory is not populated on this host",
                details="Run tools/fetch-assets.py to download/generate raw assets for on-disk GLB/texture integrity verification; catalog resolution audit still ran against assets/manifest.json.",
                depth=0,
                turn=0,
            )
            return stats

        def _check_file(entry_id: str, rel: str, kind: str) -> None:
            stats["checked"] += 1
            path = self.raw_root / rel
            if not path.is_file() or path.stat().st_size == 0:
                stats["missing"] += 1
                self._add_finding(
                    key=f"ASSET:missing:{rel}",
                    severity="CRITICAL",
                    domain="ASSET_INTEGRITY",
                    code="MISSING_RAW_ASSET",
                    title=f"Missing raw {kind} asset: {entry_id}",
                    details=f"Manifest entry '{entry_id}' points to '{rel}', which is missing or empty in assets/raw/ (Unreal import will skip it and fall back to default graphics).",
                    depth=0,
                    turn=0,
                    example=rel,
                )
                return
            err = self._validate_binary_header(path)
            if err:
                stats["corrupt"] += 1
                self._add_finding(
                    key=f"ASSET:corrupt:{rel}",
                    severity="CRITICAL",
                    domain="ASSET_INTEGRITY",
                    code="CORRUPT_RAW_ASSET",
                    title=f"Corrupt raw {kind} asset: {entry_id}",
                    details=f"File '{rel}' failed format validation: {err}",
                    depth=0,
                    turn=0,
                    example=rel,
                )
            else:
                stats["ok"] += 1

        for section, kind in (
            ("terrain_meshes", "terrain"),
            ("creatures", "creature"),
            ("item_meshes", "item"),
            ("support_textures", "texture"),
            ("audio", "audio"),
        ):
            for entry in self.manifest.get(section, []):
                if entry.get("dest"):
                    _check_file(entry["id"], entry["dest"], kind)

        for entry in self.manifest.get("polyhaven_models", []):
            stats["checked"] += 1
            mdir = self.raw_root / entry["dest_dir"]
            gltf = next(mdir.glob("*.gltf"), None) if mdir.is_dir() else None
            if not gltf:
                stats["missing"] += 1
                self._add_finding(
                    key=f"ASSET:missing:{entry['dest_dir']}",
                    severity="CRITICAL",
                    domain="ASSET_INTEGRITY",
                    code="MISSING_POLYHAVEN_MODEL",
                    title=f"Missing Poly Haven 3D model: {entry['id']}",
                    details=f"Expected .gltf under assets/raw/{entry['dest_dir']}.",
                    depth=0,
                    turn=0,
                )
            else:
                stats["ok"] += 1

        for entry in self.manifest.get("pbr_materials", []):
            stats["checked"] += 1
            tdir = self.raw_root / entry["dest_dir"]
            files = list(tdir.iterdir()) if tdir.is_dir() else []
            if len(files) < 2:
                stats["missing"] += 1
                self._add_finding(
                    key=f"ASSET:missing_pbr:{entry['id']}",
                    severity="HIGH",
                    domain="ASSET_INTEGRITY",
                    code="MISSING_PBR_TEXTURES",
                    title=f"Incomplete PBR texture set: {entry['id']}",
                    details=f"Expected Diffuse/Normal/ARM maps under assets/raw/{entry['dest_dir']} (found {len(files)} files).",
                    depth=0,
                    turn=0,
                )
            else:
                stats["ok"] += 1

        return stats

    @staticmethod
    def _validate_binary_header(path: pathlib.Path) -> Optional[str]:
        ext = path.suffix.lower()
        data = path.read_bytes()
        if ext == ".glb":
            if len(data) < 20 or data[:4] != b"glTF":
                return "missing glTF binary magic header"
            version, total_len = struct.unpack_from("<II", data, 4)
            if version != 2 or total_len > len(data):
                return f"invalid glTF header version={version} declared_len={total_len} file_len={len(data)}"
            chunk_len, chunk_type = struct.unpack_from("<II", data, 12)
            if chunk_type != 0x4E4F534A or 20 + chunk_len > len(data):
                return "missing or truncated JSON chunk in GLB"
            try:
                gltf = json.loads(data[20 : 20 + chunk_len].decode("utf-8"))
            except Exception as exc:
                return f"unparseable GLB JSON chunk: {exc}"
            meshes = gltf.get("meshes", [])
            if not meshes or not any(m.get("primitives") for m in meshes):
                return "GLB contains zero mesh primitives"
            return None
        if ext == ".gltf":
            return None if data.lstrip().startswith(b"{") else "invalid glTF JSON"
        if ext == ".png":
            return None if data[:8] == b"\x89PNG\r\n\x1a\n" else "invalid PNG header"
        if ext in (".jpg", ".jpeg"):
            return None if data[:2] == b"\xff\xd8" else "invalid JPEG header"
        if ext == ".wav":
            return None if (data[:4] == b"RIFF" and data[8:12] == b"WAVE") else "invalid WAV header"
        return None

    def resolve_creature(self, name: str) -> tuple[Optional[CreatureRule], bool, list[CreatureRule]]:
        lower = name.lower()
        all_matches: list[CreatureRule] = []
        seen_ids: set[str] = set()
        for rule in self.creature_rules:
            if matches_word_keyword(lower, rule.keyword.lower()):
                if rule.entry_id not in seen_ids:
                    all_matches.append(rule)
                    seen_ids.add(rule.entry_id)
        if all_matches:
            return all_matches[0], False, all_matches
        return None, True, []

    def audit_creature(self, name: str, kind_id: int, depth: int, turn: int) -> None:
        rule, is_default, all_matches = self.resolve_creature(name)
        matched_id = f"Default_{self.default_creature_id}" if is_default else rule.entry_id
        matched_kw = "<DEFAULT_FALLBACK>" if is_default else rule.keyword

        rec = self.creatures_seen.setdefault(
            name,
            {
                "name": name,
                "kind_id": kind_id,
                "resolved_mesh": matched_id,
                "matched_keyword": matched_kw,
                "is_default": is_default,
                "is_hyperreal": (self.default_creature_id in self.hyperreal_creature_ids) if is_default else bool(rule.is_hyperreal),
                "depths": set(),
                "count": 0,
            },
        )
        rec["depths"].add(depth)
        rec["count"] += 1

        if not name.strip():
            self._add_finding(
                key=f"PROTO:empty_monster_name:{kind_id}",
                severity="CRITICAL",
                domain="PROTOCOL",
                code="EMPTY_MONSTER_NAME",
                title=f"Monster kind_id={kind_id} has empty name",
                details="Snapshot emitted a monster entity with an empty name string, preventing catalog keyword lookup and HUD target labels.",
                depth=depth,
                turn=turn,
            )
            return

        if len(name) >= 62:
            self._add_finding(
                key=f"PROTO:trunc_monster:{name[:32]}",
                severity="MEDIUM",
                domain="PROTOCOL",
                code="MONSTER_NAME_TRUNCATED",
                title=f"Monster name near 64-byte protocol buffer limit: '{name}'",
                details="abfp_entity_state.name is char[64]; names >= 62 chars may truncate trailing keywords.",
                depth=depth,
                turn=turn,
                example=name,
            )

        if is_default:
            self._add_finding(
                key=f"GFX:default_creature:{name.lower()}",
                severity="HIGH",
                domain="GRAPHICS",
                code="DEFAULT_CREATURE_FALLBACK",
                title=f"Monster '{name}' falls back to default graphics (Default_{self.default_creature_id})",
                details=(
                    f"No creature keyword in assets/manifest.json matched '{name}' (kind_id={kind_id}). "
                    f"In Unreal, UABFPVisualCatalog::FindCreatureVisual falls back to Default_{self.default_creature_id} "
                    f"(hooded rogue) or procedural BasicShapes primitives if catalog is missing."
                ),
                depth=depth,
                turn=turn,
                example=f"{name} (kind={kind_id}, DL{depth})",
            )
        else:
            if self.raw_assets_present and not rule.has_raw_file:
                self._add_finding(
                    key=f"GFX:missing_creature_file:{rule.entry_id}",
                    severity="CRITICAL",
                    domain="GRAPHICS",
                    code="MISSING_CREATURE_MESH_FILE",
                    title=f"Matched creature mesh '{rule.entry_id}' missing raw file",
                    details=f"Monster '{name}' matched '{rule.entry_id}' ({rule.dest}), which is missing in assets/raw/.",
                    depth=depth,
                    turn=turn,
                    example=name,
                )

            # Detect keyword-ordering collisions where a generic human role (kaykit_rogue/mage/knight/barbarian)
            # steals a non-human monster species (e.g. "kobold archer" -> kaykit_rogue instead of quaternius_orc)
            human_roles = {"kaykit_rogue", "kaykit_rogue_hooded", "kaykit_mage", "kaykit_knight", "kaykit_barbarian"}
            if len(all_matches) > 1 and rule.entry_id in human_roles:
                non_human = [m for m in all_matches[1:] if m.entry_id not in human_roles]
                if non_human:
                    alt = non_human[0]
                    self._add_finding(
                        key=f"GFX:creature_kw_collision:{name.lower()}",
                        severity="MEDIUM",
                        domain="GRAPHICS",
                        code="CREATURE_KEYWORD_COLLISION",
                        title=f"Monster '{name}' rendered as human '{rule.entry_id}' (via '{rule.keyword}') instead of '{alt.entry_id}' (via '{alt.keyword}')",
                        details=(
                            f"In assets/manifest.json, '{rule.entry_id}' appears before '{alt.entry_id}', so "
                            f"FindCreatureVisual matches role keyword '{rule.keyword}' first and renders a "
                            f"non-human monster using a human humanoid mesh."
                        ),
                        depth=depth,
                        turn=turn,
                        example=f"{name} -> {rule.entry_id} vs {alt.entry_id} (DL{depth})",
                    )

        # Check flying species hover heuristic (ABFPCreatureActor.cpp)
        lower = name.lower()
        is_cpp_floating = any(tok in lower for tok in self.cpp_floating_tokens)
        if not is_cpp_floating and any(matches_word_keyword(lower, kw) for kw in EXPECTED_FLYING_KEYWORDS):
            self._add_finding(
                key=f"GFX:grounded_flyer:{name.lower()}",
                severity="LOW",
                domain="GRAPHICS",
                code="FLYING_CREATURE_NOT_HOVERING",
                title=f"Flying/aerial monster '{name}' not in bFloatingSpecies hover list",
                details=(
                    f"ABFPCreatureActor::SetCreatureAppearance bFloatingSpecies does not match '{name}'; "
                    f"it will stand grounded instead of hovering."
                ),
                depth=depth,
                turn=turn,
                example=f"{name} (DL{depth})",
            )

    def resolve_item(self, name: str, category_id: int, variant_id: int) -> tuple[Optional[ItemRule], str]:
        lower = name.lower()
        # Tier 3: category-scoped keyword overrides
        if category_id > 0:
            for rule in self.item_rules:
                if rule.category_id == category_id and rule.variant_id < 0 and rule.name_contains:
                    if matches_word_keyword(lower, rule.name_contains.lower()):
                        return rule, "scoped_keyword"
            # Tier 4: blanket tval category
            for rule in self.item_rules:
                if rule.category_id == category_id and rule.variant_id < 0 and not rule.name_contains:
                    return rule, "blanket_tval"
        # Tier 5: unscoped word-boundary keyword
        for rule in self.item_rules:
            if rule.category_id < 0 and rule.name_contains:
                if matches_word_keyword(lower, rule.name_contains.lower()):
                    return rule, "unscoped_keyword"
        # Tier 6: DefaultItem fallback (brass_goblets / ProceduralBasicShapes)
        return None, "DEFAULT_ITEM_FALLBACK"

    def audit_item(
        self,
        name: str,
        kind_id: int,
        category_id: int,
        variant_id: int,
        source_location: str,  # "floor", "shop", "inventory"
        depth: int,
        turn: int,
    ) -> None:
        rule, tier = self.resolve_item(name, category_id, variant_id)
        is_default = rule is None
        resolved_mesh = f"Default_Loot({self.default_item_id})" if is_default else rule.entry_id
        tval_label = TVAL_NAMES.get(category_id, f"TV_UNKNOWN_{category_id}")

        # Normalize quantity prefix and dynamic fuel/charge counters so torches ticking every turn dedup cleanly
        norm_name = re.sub(r"^(an?\s+|\d+\s+)", "", name.strip(), flags=re.IGNORECASE)
        norm_name = re.sub(r"\s*\((?:with\s+)?\d+\s+turns?(?:\s+of\s+light)?\)", "", norm_name, flags=re.IGNORECASE)
        norm_name = re.sub(r"\s*\(\d+\s+charges?\)", "", norm_name, flags=re.IGNORECASE)
        norm_name = norm_name.strip()
        key_tuple = (category_id, norm_name)
        rec = self.items_seen.setdefault(
            key_tuple,
            {
                "sample_name": name,
                "tval": category_id,
                "tval_name": tval_label,
                "sval": variant_id,
                "resolved_mesh": resolved_mesh,
                "match_tier": tier,
                "is_default": is_default,
                "sources": set(),
                "depths": set(),
                "count": 0,
            },
        )
        rec["sources"].add(source_location)
        rec["depths"].add(depth)
        rec["count"] += 1

        if source_location == "floor" and category_id == 0:
            self._add_finding(
                key=f"GFX:zero_cat_item:{norm_name.lower()}",
                severity="HIGH",
                domain="GRAPHICS",
                code="UNIDENTIFIED_ZERO_CATEGORY_ITEM",
                title=f"Floor item '{name}' exported with category_id=0",
                details=(
                    "abfp_upstream_adapter exported category_id=0 for a floor item, bypassing all tval "
                    "mesh rules in FindItemVisual and risking Default_Loot (brass_goblets) fallback."
                ),
                depth=depth,
                turn=turn,
                example=f"{name} (DL{depth})",
            )

        if is_default:
            self._add_finding(
                key=f"GFX:default_item:{category_id}:{norm_name.lower()}",
                severity="HIGH",
                domain="GRAPHICS",
                code="DEFAULT_ITEM_FALLBACK",
                title=f"Item '{norm_name}' ({tval_label}) falls back to default graphics (Default_Loot / brass_goblets)",
                details=(
                    f"No rule in DA_DungeonVisualCatalog matched item '{name}' "
                    f"(kind_id={kind_id}, tval={category_id}/{tval_label}, sval={variant_id}, seen in {source_location}). "
                    f"In Unreal it renders as Default_Loot ({self.default_item_id}) or procedural sphere+cone shapes."
                ),
                depth=depth,
                turn=turn,
                example=f"{name} [{source_location}, DL{depth}]",
            )
        else:
            # Check meaningful visual proxy mismatches (e.g. Sling rendering as Longbow, Whip rendering as Mace)
            lower = name.lower()
            proxy_mismatch: Optional[tuple[str, str]] = None
            if category_id == 5 and rule.entry_id == "abfp_bow":
                if "sling" in lower:
                    proxy_mismatch = ("sling_as_bow", "Sling renders using longbow mesh (abfp_bow)")
                elif "crossbow" in lower:
                    proxy_mismatch = ("crossbow_as_bow", "Crossbow renders using longbow mesh (abfp_bow)")
            elif category_id == 7 and rule.entry_id == "abfp_mace":
                if "whip" in lower:
                    proxy_mismatch = ("whip_as_mace", "Whip renders using spiked mace mesh (abfp_mace)")
                elif "flail" in lower:
                    proxy_mismatch = ("flail_as_mace", "Flail renders using rigid mace mesh (abfp_mace)")
                elif "club" in lower:
                    proxy_mismatch = ("club_as_mace", "Club renders using steel mace mesh (abfp_mace)")
            elif category_id == 8 and rule.entry_id == "abfp_spear":
                if "scythe" in lower:
                    proxy_mismatch = ("scythe_as_spear", "Scythe renders using spear mesh (abfp_spear)")
            elif category_id == 4 and rule.entry_id in ("kk_arrows", "abfp_arrows"):
                if "bolt" in lower:
                    proxy_mismatch = ("bolts_as_arrows", f"Crossbow bolts render using arrow quiver mesh ({rule.entry_id})")
            elif category_id == 28 and rule.entry_id in ("kk_food_ration", "abfp_food_ration"):
                if any(w in lower for w in ("ale", "wine", "pint", "whisky", "whiskey")):
                    proxy_mismatch = ("drink_as_ration", f"Drinkable ale/wine/whisky renders using food ration mesh ({rule.entry_id})")
                elif "slime mold" in lower:
                    proxy_mismatch = ("slime_mold_as_ration", f"Slime mold renders using bread/ration mesh ({rule.entry_id})")
            elif category_id == 35 and rule.entry_id in ("kk_gold_coins", "abfp_gold_coins"):
                if any(w in lower for w in ("garnet", "opal", "sapphire", "ruby", "rubies", "emerald", "diamond")):
                    proxy_mismatch = ("gems_as_coins", f"Precious gems render using gold coins mesh ({rule.entry_id})")
            elif category_id == 16 and rule.entry_id == "abfp_leather_armor":
                if any(w in lower for w in ("robe", "rag")):
                    proxy_mismatch = ("robe_as_leather", "Robe/rags render using leather armor tunic mesh (abfp_leather_armor)")

            if proxy_mismatch:
                m_code, m_title = proxy_mismatch
                self._add_finding(
                    key=f"GFX:proxy:{m_code}",
                    severity="MEDIUM",
                    domain="GRAPHICS",
                    code="COARSE_ITEM_VISUAL_PROXY",
                    title=m_title,
                    details=(
                        f"Item '{name}' ({tval_label}) fell through to blanket category mesh '{rule.entry_id}' "
                        f"(match_tier={tier}) instead of a subtype-specific mesh."
                    ),
                    depth=depth,
                    turn=turn,
                    example=f"{name} [{source_location}, DL{depth}]",
                )

        # Also check first-person viewmodel resolution for weapons (tval 6..9) and lights (tval 19)
        if category_id in (5, 6, 7, 8, 9, 19):
            self.audit_viewmodel(name, category_id, source_location, depth, turn)

        # Buffer truncation checks
        limit = 62 if source_location == "floor" else 94
        if len(name) >= limit:
            self._add_finding(
                key=f"PROTO:trunc_item:{source_location}:{norm_name[:30]}",
                severity="MEDIUM",
                domain="PROTOCOL",
                code="ITEM_NAME_TRUNCATED",
                title=f"{source_location.capitalize()} item name near protocol buffer limit ({limit+2} bytes)",
                details=f"Truncated item name '{name}' may drop enchantment/fuel suffixes needed for UI & viewmodel logic.",
                depth=depth,
                turn=turn,
                example=name,
            )

    def audit_viewmodel(self, name: str, category_id: int, source_location: str, depth: int, turn: int) -> None:
        """Mirrors ABFPFirstPersonPawn::UpdateEquippedViewModels()."""
        lower = name.lower()
        if category_id == 5:
            if not self.has_ranged_viewmodels:
                if source_location == "inventory":
                    self._add_finding(
                        key="GFX:no_ranged_viewmodel",
                        severity="LOW",
                        domain="GRAPHICS",
                        code="NO_RANGED_VIEWMODEL",
                        title="Equipped ranged launcher has no first-person bow/sling/crossbow viewmodel",
                        details=(
                            "ABFPFirstPersonPawn::UpdateEquippedViewModels only renders melee weapon (wielding) "
                            "and light source slots; bows/slings/crossbows in the shooting slot have no held viewmodel."
                        ),
                        depth=depth,
                        turn=turn,
                        example=name,
                    )
                return
            vm = "SLING" if "sling" in lower else ("CROSSBOW" if "crossbow" in lower else "BOW")
            self.viewmodels_seen.setdefault(vm, {"examples": [], "count": 0})
            self.viewmodels_seen[vm]["count"] += 1
            if name not in self.viewmodels_seen[vm]["examples"] and len(self.viewmodels_seen[vm]["examples"]) < 4:
                self.viewmodels_seen[vm]["examples"].append(name)
            return

        if category_id in (6, 7, 8, 9):
            if category_id == 6 or any(w in lower for w in ("pick", "shovel", "mattock")):
                vm = "PICKAXE"
            elif "quarterstaff" in lower or "staff" in lower:
                vm = "STAFF"
            elif any(w in lower for w in ("axe", "hatchet", "lochaber")):
                vm = "AXE"
            elif "whip" in lower:
                vm = "WHIP"
            elif any(w in lower for w in ("flail", "morningstar", "morning star")):
                vm = "FLAIL"
            elif category_id == 7 or any(
                w in lower
                for w in (
                    "mace", "hammer", "club", "maul", "lucerne", "moondust",
                )
            ):
                vm = "MACE"
            elif category_id == 8 or any(
                w in lower
                for w in (
                    "spear", "pike", "halberd", "trident", "lance", "glaive",
                    "scythe", "fauchard", "gisarme", "ranseur",
                )
            ):
                vm = "SPEAR"
            elif any(
                w in lower
                for w in (
                    "dagger", "knife", "dirk", "gauche", "stiletto", "scalpel",
                    "baselard", "tanto",
                )
            ):
                vm = "DAGGER"
            else:
                vm = "SWORD_DEFAULT"
                # Flag if a non-sword item fell into the default sword catch-all
                sword_words = (
                    "sword", "blade", "rapier", "sabre", "scimitar", "cutlass",
                    "katana", "tulwar", "estoc", "claymore", "zweihander", "falchion",
                )
                if not any(w in lower for w in sword_words):
                    self._add_finding(
                        key=f"GFX:vm_default_sword:{lower[:32]}",
                        severity="MEDIUM",
                        domain="GRAPHICS",
                        code="DEFAULT_WEAPON_VIEWMODEL_FALLBACK",
                        title=f"Weapon '{name}' falls back to default Sword viewmodel (antique_estoc)",
                        details=(
                            f"UpdateEquippedViewModels did not match '{name}' (tval={category_id}) to a specific "
                            f"weapon archetype and defaulted to FirstPersonWeapon (antique_estoc)."
                        ),
                        depth=depth,
                        turn=turn,
                        example=name,
                    )
            self.viewmodels_seen.setdefault(vm, {"examples": [], "count": 0})
            self.viewmodels_seen[vm]["count"] += 1
            if name not in self.viewmodels_seen[vm]["examples"] and len(self.viewmodels_seen[vm]["examples"]) < 4:
                self.viewmodels_seen[vm]["examples"].append(name)

        elif category_id == 19:
            if any(
                w in lower
                for w in ("phial", "arkenstone", "palantir", "elendil", "galadriel", "thrain", "star of")
            ):
                vm = "LIGHT_ARTIFACT"
            elif "torch" in lower:
                vm = "LIGHT_TORCH"
            else:
                vm = "LIGHT_LANTERN_DEFAULT"
                if not any(w in lower for w in ("lantern", "lamp")):
                    self._add_finding(
                        key=f"GFX:vm_default_light:{lower[:32]}",
                        severity="MEDIUM",
                        domain="GRAPHICS",
                        code="DEFAULT_LIGHT_VIEWMODEL_FALLBACK",
                        title=f"Light source '{name}' falls back to default Lantern viewmodel",
                        details=f"UpdateEquippedViewModels fell back to FirstPersonLantern for '{name}'.",
                        depth=depth,
                        turn=turn,
                        example=name,
                    )
            self.viewmodels_seen.setdefault(vm, {"examples": [], "count": 0})
            self.viewmodels_seen[vm]["count"] += 1
            if name not in self.viewmodels_seen[vm]["examples"] and len(self.viewmodels_seen[vm]["examples"]) < 4:
                self.viewmodels_seen[vm]["examples"].append(name)

    def audit_terrain_and_world(
        self,
        depth: int,
        turn: int,
        cells: list[list[int]],
        entities: list[list[Any]],
        events: list[list[Any]],
    ) -> None:
        # 1. Track terrain usage & flag default-primitive terrain props
        for cell in cells:
            x, y, terrain, visible, lit, occ_mon, occ_obj = cell
            if terrain != TERRAIN_UNKNOWN:
                self.terrains_seen[(depth, terrain)] += 1

            if visible and terrain == TERRAIN_UNKNOWN:
                self._add_finding(
                    key="GFX:visible_unknown_terrain",
                    severity="HIGH",
                    domain="GRAPHICS",
                    code="VISIBLE_UNKNOWN_TERRAIN",
                    title="Visible cell rendered with TERRAIN_UNKNOWN (0)",
                    details=(
                        "Snapshot marked a cell visible=1 with terrain=UNKNOWN. ABFPDungeonActor skips unknown "
                        "cells or replaces them with DarknessShroud black void cubes."
                    ),
                    depth=depth,
                    turn=turn,
                    example=f"({x},{y}) DL{depth}",
                )

            if terrain == TERRAIN_SHOP and not self.has_custom_shop_facade:
                self._add_finding(
                    key="GFX:cube_shop_facade",
                    severity="MEDIUM",
                    domain="GRAPHICS",
                    code="DEFAULT_CUBE_SHOP_FACADE",
                    title="Town shop entrances render as plain BasicShapes/Cube wood blocks",
                    details=(
                        "import-assets-to-unreal.py sets town_terrain.shop_facade with Mesh=None and "
                        "MaterialOverride=M_DungeonDoor_Wood, causing ABFPDungeonActor to draw plain scaled "
                        "/Engine/BasicShapes/Cube blocks with no storefront mesh or shop signage."
                    ),
                    depth=depth,
                    turn=turn,
                    example=f"Shop at ({x},{y}) DL{depth}",
                )
            elif terrain == TERRAIN_DOOR_BROKEN and not self.has_custom_broken_door:
                self._add_finding(
                    key="GFX:cube_broken_door",
                    severity="LOW",
                    domain="GRAPHICS",
                    code="FALLBACK_CUBE_BROKEN_DOOR",
                    title="Broken doors use fallback BasicShapes/Cube geometry",
                    details=(
                        "door_broken_panel has no dedicated splintered-door mesh in manifest.json (Mesh=None, "
                        "wood PBR material on BasicShapes/Cube)."
                    ),
                    depth=depth,
                    turn=turn,
                    example=f"Broken door at ({x},{y}) DL{depth}",
                )
            elif terrain == TERRAIN_VEIN and depth == 0 and not self.has_town_vein_variants:
                self._add_finding(
                    key="GFX:town_vein_fallback",
                    severity="MEDIUM",
                    domain="GRAPHICS",
                    code="TOWN_TERRAIN_UNSET_VEIN_SLOT",
                    title="Mineral vein encountered in Town where TownTerrain.VeinWallVariants is unset",
                    details="TownTerrain only sets FloorVariants and WallVariants; veins in DL0 fall back to FallbackVeinMat cube.",
                    depth=depth,
                    turn=turn,
                    example=f"Vein at ({x},{y}) DL{depth}",
                )

            if depth > 0 and visible and lit and terrain == TERRAIN_FLOOR and not self.has_custom_torch_flame:
                self._add_finding(
                    key="GFX:sphere_torch_flame",
                    severity="LOW",
                    domain="GRAPHICS",
                    code="PRIMITIVE_SPHERE_TORCH_FLAME",
                    title="Dungeon room wall torch flames use /Engine/BasicShapes/Sphere",
                    details=(
                        "ABFPDungeonActor renders TorchFlames on FallbackSphereMesh (stretched emissive sphere) "
                        "rather than a sculpted flame mesh or Niagara particle emitter."
                    ),
                    depth=depth,
                    turn=turn,
                )

        # 2. Detect stacked floor items on identical tile (Z-fighting / overlapping meshes)
        if not self.has_stack_item_spread:
            items_per_tile: dict[tuple[int, int], list[str]] = collections.defaultdict(list)
            for ent in entities:
                if ent[3] == ENTITY_OBJECT:
                    items_per_tile[(ent[1], ent[2])].append(ent[10])
            for (ix, iy), names in items_per_tile.items():
                if len(names) >= 2:
                    self._add_finding(
                        key="GFX:stacked_floor_items_overlap",
                        severity="MEDIUM",
                        domain="GRAPHICS",
                        code="STACKED_FLOOR_ITEMS_OVERLAP",
                        title="Multiple floor items on one tile spawn at identical (X, Y, Z) coordinates",
                        details=(
                            "ABFPDungeonActor places every floor item at GridToWorld(X, Y) + LocationOffset with no "
                            "per-stack horizontal spread, causing overlapping/Z-fighting meshes and obscuring buried loot."
                        ),
                        depth=depth,
                        turn=turn,
                        example=f"({ix},{iy}) DL{depth}: {', '.join(names[:3])}",
                    )

        # 3. Detect projectile events using BasicShapes/Cube & BasicShapes/Sphere + BasicShapeMaterial
        for ev in events:
            ev_type = ev[0]
            if ev_type == 4:  # ABFP_EVENT_SPELL (includes arrows, bolts, spells, explosions)
                val = int(ev[8]) if len(ev) > 8 else 0
                if val == 0 and self.has_custom_arrow_projectile:
                    continue
                if val != 0 and self.has_custom_spell_projectile:
                    continue
                kind = "physical missile (BasicShapes/Cube)" if val == 0 else (
                    "spell explosion (BasicShapes/Sphere)" if val >= 1000 else "spell bolt (BasicShapes/Sphere)"
                )
                self._add_finding(
                    key=f"GFX:primitive_projectile:{'missile' if val == 0 else 'spell'}",
                    severity="MEDIUM",
                    domain="GRAPHICS",
                    code="DEFAULT_PRIMITIVE_PROJECTILE",
                    title=f"Ranged/spell VFX uses default primitive mesh: {kind}",
                    details=(
                        "ABFPDungeonActor::SpawnProjectileEffect renders physical missiles with FallbackCubeMesh "
                        "and spells/explosions with FallbackSphereMesh using /Engine/BasicShapes/BasicShapeMaterial."
                    ),
                    depth=depth,
                    turn=turn,
                    example=f"val={val} ({ev[4]},{ev[5]})->({ev[6]},{ev[7]}) DL{depth}",
                )


# ---------------------------------------------------------------------------
# Protocol & Gameplay Invariant Auditor
# ---------------------------------------------------------------------------

class GameplayAuditor:
    """Checks authoritative state invariants, latency, messages, and command
    semantics on every turn."""

    ERROR_MSG_RE = re.compile(
        r"\b(bug|assertion|corrupt|segfault|panic save|internal error|illegal|invalid command)\b",
        re.IGNORECASE,
    )

    def __init__(self, findings: dict[str, AuditFinding]) -> None:
        self.findings = findings
        self.latencies_ms: list[float] = []
        self.prev_depth: Optional[int] = None
        self.prev_turn: Optional[int] = None
        self.command_counts: collections.Counter[str] = collections.Counter()
        self.deaths: list[dict[str, Any]] = []
        self.kills: int = 0
        self.saves_ok: int = 0
        self.shops_visited: set[tuple[int, int, str]] = set()
        self.player_blind: bool = False

    def _add_finding(
        self,
        key: str,
        severity: str,
        domain: str,
        code: str,
        title: str,
        details: str,
        depth: int,
        turn: int,
        example: str = "",
    ) -> None:
        f = self.findings.get(key)
        if f is None:
            f = AuditFinding(
                key=key,
                severity=severity,
                domain=domain,
                code=code,
                title=title,
                details=details,
            )
            self.findings[key] = f
        f.record(depth, turn, example)

    def record_latency(self, cmd: str, elapsed_ms: float, depth: int, turn: int) -> None:
        self.latencies_ms.append(elapsed_ms)
        self.command_counts[cmd.split()[0]] += 1
        # REST legitimately runs multiple turns internally; allow a wider budget there
        warn_ms = 2500.0 if cmd.startswith(("REST", "GO_DOWN", "GO_UP", "LOAD", "BIRTH_ACCEPT")) else 500.0
        crit_ms = 5000.0 if cmd.startswith(("REST", "GO_DOWN", "GO_UP", "LOAD", "BIRTH_ACCEPT")) else 1500.0
        if elapsed_ms >= crit_ms:
            self._add_finding(
                key=f"PERF:latency_high:{cmd.split()[0]}",
                severity="HIGH",
                domain="PROTOCOL",
                code="HIGH_COMMAND_LATENCY",
                title=f"Command '{cmd.split()[0]}' took {elapsed_ms:.0f} ms (> {crit_ms:.0f} ms)",
                details="Severe response delay from Angband host may indicate blocking prompt or heavy level-gen stall.",
                depth=depth,
                turn=turn,
                example=f"{cmd} -> {elapsed_ms:.1f}ms (DL{depth} T{turn})",
            )
        elif elapsed_ms >= warn_ms:
            self._add_finding(
                key=f"PERF:latency_warn:{cmd.split()[0]}",
                severity="MEDIUM",
                domain="PROTOCOL",
                code="COMMAND_LATENCY_SPIKE",
                title=f"Command '{cmd.split()[0]}' latency spike ({elapsed_ms:.0f} ms)",
                details=f"Host response exceeded {warn_ms:.0f} ms threshold.",
                depth=depth,
                turn=turn,
                example=f"{cmd} -> {elapsed_ms:.1f}ms (DL{depth} T{turn})",
            )

    def audit_snapshot(self, st: dict[str, Any], last_cmd: str, prev_st: Optional[dict[str, Any]]) -> None:
        if st.get("birth"):
            self.player_blind = False
            return

        depth = int(st.get("depth", 0))
        turn = int(st.get("turn", 0))
        px, py = int(st["player"][0]), int(st["player"][1])
        pstats = st["player_stats"]
        is_dead = bool(pstats[6])
        cells = st.get("cells", [])
        entities = st.get("entities", [])
        messages = st.get("messages", [])
        events = st.get("events", [])

        # Count kills
        for ev in events:
            if ev[0] == 6:  # ABFP_EVENT_DEATH
                self.kills += 1

        # Build visible cell lookup
        cell_map: dict[tuple[int, int], list[int]] = {}
        visible_count = 0
        for c in cells:
            cell_map[(c[0], c[1])] = c
            if c[3]:
                visible_count += 1

        # 1. Player cell invariants
        pcell = cell_map.get((px, py))
        if pcell is None:
            self._add_finding(
                key="PROTO:player_missing_from_cells",
                severity="CRITICAL",
                domain="PROTOCOL",
                code="PLAYER_CELL_MISSING",
                title="Player coordinate absent from snapshot cells array",
                details=f"Player at ({px},{py}) was not present in the 21x21 snapshot cells array.",
                depth=depth,
                turn=turn,
            )
        elif not is_dead:
            p_terrain = pcell[2]
            if p_terrain in IMPASSABLE_TERRAINS:
                self._add_finding(
                    key=f"GAME:player_on_impassable:{p_terrain}",
                    severity="CRITICAL",
                    domain="GAMEPLAY",
                    code="PLAYER_ON_IMPASSABLE_TILE",
                    title=f"Living player standing on impassable terrain: {TERRAIN_NAMES.get(p_terrain, p_terrain)}",
                    details=f"Player at ({px},{py}) has terrain={TERRAIN_NAMES.get(p_terrain, p_terrain)} after '{last_cmd}'.",
                    depth=depth,
                    turn=turn,
                    example=f"({px},{py}) DL{depth} T{turn}",
                )
            if p_terrain == TERRAIN_SHOP:
                shop = st.get("shop")
                if not shop:
                    self._add_finding(
                        key="GAME:shop_tile_no_shop_payload",
                        severity="HIGH",
                        domain="GAMEPLAY",
                        code="SHOP_TILE_WITHOUT_SHOP_STATE",
                        title="Standing on TERRAIN_SHOP tile but snapshot.shop is missing",
                        details="Player stepped onto a town shop entrance tile without receiving active shop stock JSON.",
                        depth=depth,
                        turn=turn,
                        example=f"({px},{py}) DL{depth}",
                    )
                else:
                    self.shops_visited.add((px, py, shop.get("name", "Shop")))

        # 1b. Validate extended player_status payload when present
        pstatus = st.get("player_status")
        if pstatus is not None and not st.get("birth"):
            if not isinstance(pstatus, list) or len(pstatus) < 9:
                self._add_finding(
                    key="PROTO:bad_player_status_len",
                    severity="HIGH",
                    domain="PROTOCOL",
                    code="MALFORMED_PLAYER_STATUS",
                    title="player_status array has fewer than 9 elements",
                    details=f"Expected [status_flags, recall_turns, next_exp, blows_x100, STR, INT, WIS, DEX, CON], got {pstatus!r}",
                    depth=depth,
                    turn=turn,
                )
            else:
                blows_x100 = int(pstatus[3])
                live_stats = [int(v) for v in pstatus[4:9]]
                if not is_dead and (blows_x100 < 50 or any(s < 3 or s > 260 for s in live_stats)):
                    self._add_finding(
                        key="PROTO:invalid_player_live_stats",
                        severity="MEDIUM",
                        domain="PROTOCOL",
                        code="INVALID_PLAYER_LIVE_STATS",
                        title=f"Out-of-range player_status blows={blows_x100} stats={live_stats}",
                        details="Expected blows_x100 >= 50 and all 5 Angband stats in [3, 260].",
                        depth=depth,
                        turn=turn,
                    )

        # 2. Entity & occupancy flag consistency
        mon_positions: dict[tuple[int, int], list[str]] = collections.defaultdict(list)
        obj_positions: set[tuple[int, int]] = set()
        for ent in entities:
            eid, ex, ey, etype, kind_id, cat_id, var_id, hp, max_hp, qty, ename = ent
            if etype == ENTITY_MONSTER:
                mon_positions[(ex, ey)].append(ename)
                if hp <= 0 or max_hp <= 0:
                    self._add_finding(
                        key=f"PROTO:ghost_monster:{ename}",
                        severity="CRITICAL",
                        domain="PROTOCOL",
                        code="ZERO_HP_GHOST_MONSTER",
                        title=f"Snapshot emitted non-positive HP monster '{ename}' (hp={hp}/{max_hp})",
                        details="Dead or zero-HP monsters should be excluded from snapshot.entities.",
                        depth=depth,
                        turn=turn,
                        example=f"{ename} hp={hp}/{max_hp} at ({ex},{ey}) DL{depth}",
                    )
            elif etype == ENTITY_OBJECT:
                obj_positions.add((ex, ey))

        for (mx, my), mnames in mon_positions.items():
            if len(mnames) > 1:
                self._add_finding(
                    key="PROTO:overlapping_monsters",
                    severity="CRITICAL",
                    domain="PROTOCOL",
                    code="OVERLAPPING_MONSTERS_SAME_TILE",
                    title="Multiple living monsters exported on identical tile",
                    details=f"Monsters {mnames} share coordinate ({mx},{my}).",
                    depth=depth,
                    turn=turn,
                    example=f"({mx},{my}) DL{depth}: {mnames}",
                )
            c = cell_map.get((mx, my))
            if c and c[3] and not c[5]:
                self._add_finding(
                    key="PROTO:mon_flag_desync_missing",
                    severity="HIGH",
                    domain="PROTOCOL",
                    code="CELL_MONSTER_OCCUPANCY_DESYNC",
                    title="Monster entity exported on cell with occupied_by_monster=0",
                    details=f"Cell ({mx},{my}) has occupied_by_monster=0 despite living monster '{mnames[0]}'.",
                    depth=depth,
                    turn=turn,
                    example=f"({mx},{my}) {mnames[0]} DL{depth}",
                )

        for (ox, oy) in obj_positions:
            c = cell_map.get((ox, oy))
            if c and c[3] and not c[6]:
                self._add_finding(
                    key="PROTO:obj_flag_desync_missing",
                    severity="HIGH",
                    domain="PROTOCOL",
                    code="CELL_OBJECT_OCCUPANCY_DESYNC",
                    title="Floor object exported on cell with occupied_by_object=0",
                    details=f"Cell ({ox},{oy}) has occupied_by_object=0 despite floor item entity present.",
                    depth=depth,
                    turn=turn,
                    example=f"({ox},{oy}) DL{depth}",
                )

        for c in cells:
            x, y, terrain, visible, lit, occ_mon, occ_obj = c
            if visible and occ_mon and (x, y) not in mon_positions:
                self._add_finding(
                    key="PROTO:mon_flag_desync_orphan",
                    severity="HIGH",
                    domain="PROTOCOL",
                    code="CELL_MONSTER_FLAG_WITHOUT_ENTITY",
                    title="Visible cell has occupied_by_monster=1 with no matching monster entity",
                    details=f"Cell ({x},{y}) claims a monster is present, but entities[] has none there.",
                    depth=depth,
                    turn=turn,
                    example=f"({x},{y}) DL{depth}",
                )
            if visible and occ_obj and (x, y) not in obj_positions:
                self._add_finding(
                    key="PROTO:obj_flag_desync_orphan",
                    severity="HIGH",
                    domain="PROTOCOL",
                    code="CELL_OBJECT_FLAG_WITHOUT_ENTITY",
                    title="Visible cell has occupied_by_object=1 with no matching object entity",
                    details=f"Cell ({x},{y}) claims an object is present, but entities[] has none there.",
                    depth=depth,
                    turn=turn,
                    example=f"({x},{y}) DL{depth}",
                )

        # 3. SAVE invariant check (must consume 0 turns and confirm save)
        if last_cmd == "SAVE" and prev_st is not None and not is_dead:
            prev_t = int(prev_st.get("turn", 0))
            msg_texts = [m[1] for m in messages]
            if turn != prev_t:
                self._add_finding(
                    key="GAME:save_consumed_turn",
                    severity="HIGH",
                    domain="GAMEPLAY",
                    code="SAVE_CONSUMED_TURN",
                    title=f"Quick SAVE advanced turn counter ({prev_t} -> {turn})",
                    details="SAVE command is expected to execute out-of-turn (0 turns elapsed).",
                    depth=depth,
                    turn=turn,
                )
            if any("Game saved" in t for t in msg_texts):
                self.saves_ok += 1
            else:
                self._add_finding(
                    key="GAME:save_missing_confirm",
                    severity="HIGH",
                    domain="GAMEPLAY",
                    code="SAVE_FAILED_OR_SILENT",
                    title="SAVE command did not produce confirmation message",
                    details=f"Messages received after SAVE: {msg_texts}",
                    depth=depth,
                    turn=turn,
                )

        # 4. Message checks
        for m in messages:
            text = m[1] if len(m) > 1 else ""
            if not text.strip():
                self._add_finding(
                    key="PROTO:empty_message",
                    severity="LOW",
                    domain="PROTOCOL",
                    code="EMPTY_MESSAGE_TEXT",
                    title="Empty message string emitted in snapshot.messages",
                    details="Snapshot included a message entry with blank text.",
                    depth=depth,
                    turn=turn,
                )
            if len(text) >= 158:
                self._add_finding(
                    key=f"PROTO:trunc_msg:{text[:28]}",
                    severity="LOW",
                    domain="PROTOCOL",
                    code="MESSAGE_TRUNCATED",
                    title="Message text reached 160-byte buffer cap",
                    details=f"Message may have been truncated: '{text}'",
                    depth=depth,
                    turn=turn,
                    example=text,
                )
            if self.ERROR_MSG_RE.search(text):
                self._add_finding(
                    key=f"GAME:error_msg:{text[:40]}",
                    severity="HIGH",
                    domain="GAMEPLAY",
                    code="ANOMALOUS_ENGINE_MESSAGE",
                    title=f"Suspicious engine message: '{text}'",
                    details=f"Triggered after command '{last_cmd}' at DL{depth} turn {turn}.",
                    depth=depth,
                    turn=turn,
                    example=text,
                )

        # 5. Visibility sanity (when alive, not blind, and carrying a positive-radius lit light source or in sunlit Town)
        pstatus = st.get("player_status") or []
        sflags = int(pstatus[0]) if len(pstatus) >= 1 else 0
        is_blind_status = bool(sflags & (1 << 2))  # ABFP_STATUS_BLIND
        msg_join = " ".join(m[1] for m in messages).lower()
        if is_dead or visible_count > 0 or "can see again" in msg_join or "no longer blind" in msg_join or "eyes clear" in msg_join:
            self.player_blind = False
        if is_blind_status or any(tok in msg_join for tok in ("blind", "veil of darkness", "darkness surrounds you", "cannot see", "eyes sting")):
            self.player_blind = True
        inv = st.get("inventory", [])
        equipped_light = next((i for i in inv if i[2] and (i[5] == 19 or "light" in i[8].lower())), None)
        has_lit_light = False
        if depth == 0:
            has_lit_light = True
        elif equipped_light is not None:
            lname = equipped_light[9].lower()
            is_unlit = "(0 turns" in lname or "0 turns of light" in lname or "(empty)" in lname
            # Negative-light ego lights (e.g. Lantern of Shadows <+1, -4>) genuinely reduce cur_light <= 0
            is_shadow_light = "of shadows" in lname or bool(re.search(r"<[^>]*-\d+", lname))
            has_lit_light = not is_unlit and not is_shadow_light
        if not is_dead and visible_count == 0 and has_lit_light and not self.player_blind and not is_blind_status:
            eq_desc = equipped_light[9] if equipped_light is not None else "none"
            self._add_finding(
                key="GAME:zero_visible_cells",
                severity="HIGH",
                domain="GAMEPLAY",
                code="ZERO_VISIBLE_CELLS",
                title="Snapshot contains zero visible cells for living non-blind player with active light",
                details=f"Player at ({px},{py}) DL{depth} has 0 visible cells after '{last_cmd}' (light='{eq_desc}', sflags=0x{sflags:x}).",
                depth=depth,
                turn=turn,
            )

        # 6. Turn monotonicity on same depth
        if self.prev_depth == depth and self.prev_turn is not None and turn < self.prev_turn and not last_cmd.startswith(("LOAD", "NEW_CHAR", "BIRTH_")):
            self._add_finding(
                key="PROTO:turn_went_backwards",
                severity="CRITICAL",
                domain="PROTOCOL",
                code="TURN_REGRESSED",
                title=f"Turn counter regressed ({self.prev_turn} -> {turn}) without LOAD/NEW_CHAR",
                details=f"After command '{last_cmd}' on DL{depth}.",
                depth=depth,
                turn=turn,
            )

        self.prev_depth = depth
        self.prev_turn = turn


# ---------------------------------------------------------------------------
# Optional Unreal Project / Log Cross-Check
# ---------------------------------------------------------------------------

def audit_unreal_runtime(
    unreal_project: Optional[pathlib.Path],
    unreal_log: Optional[pathlib.Path],
    findings: dict[str, AuditFinding],
) -> dict[str, Any]:
    info: dict[str, Any] = {"enabled": False, "log_lines_parsed": 0, "visual_audit_hits": 0, "stalls": 0}
    log_path = unreal_log
    if log_path is None and unreal_project is not None:
        candidate = unreal_project / "Saved" / "Logs" / "AngbandFirstPerson.log"
        if candidate.is_file():
            log_path = candidate

    if log_path is not None and log_path.is_file():
        info["enabled"] = True
        info["log_path"] = str(log_path)
        for line in log_path.read_text(encoding="utf-8", errors="replace").splitlines():
            info["log_lines_parsed"] += 1
            if "[ABFP VisualAudit]" in line:
                info["visual_audit_hits"] += 1
                key = f"UE_LOG:visual:{line.split('[ABFP VisualAudit]', 1)[1].strip()[:80]}"
                f = findings.setdefault(
                    key,
                    AuditFinding(
                        key=key,
                        severity="HIGH",
                        domain="UNREAL_LOG",
                        code="UNREAL_RUNTIME_VISUAL_FALLBACK",
                        title=f"Unreal runtime fallback: {line.split('[ABFP VisualAudit]', 1)[1].strip()}",
                        details="Confirmed directly by live Unreal Engine 5.8 runtime log.",
                    ),
                )
                f.record(0, 0, line.strip()[:140])
            elif "Stall Detector:" in line or "Stall Duration:" in line:
                info["stalls"] += 1
                key = "UE_LOG:stall_detected"
                f = findings.setdefault(
                    key,
                    AuditFinding(
                        key=key,
                        severity="HIGH",
                        domain="UNREAL_LOG",
                        code="UNREAL_GAMETHREAD_STALL",
                        title="Unreal Engine GameThread stall detected in log",
                        details="Stall Detector triggered in Saved/Logs/AngbandFirstPerson.log.",
                    ),
                )
                f.record(0, 0, line.strip()[:140])
            elif "Ensure condition failed:" in line or "Fatal error:" in line:
                key = f"UE_LOG:fatal:{line[:64]}"
                f = findings.setdefault(
                    key,
                    AuditFinding(
                        key=key,
                        severity="CRITICAL",
                        domain="UNREAL_LOG",
                        code="UNREAL_ENGINE_ERROR",
                        title="Unreal Engine ensure/fatal error in runtime log",
                        details=line.strip()[:200],
                    ),
                )
                f.record(0, 0, line.strip()[:140])

    if unreal_project is not None and (unreal_project / "Content").is_dir():
        info["enabled"] = True
        catalog_asset = unreal_project / "Content" / "Data" / "DA_DungeonVisualCatalog.uasset"
        if not catalog_asset.is_file():
            key = "UE_PROJ:missing_catalog_uasset"
            f = findings.setdefault(
                key,
                AuditFinding(
                    key=key,
                    severity="CRITICAL",
                    domain="UNREAL_LOG",
                    code="MISSING_VISUAL_CATALOG_UASSET",
                    title="DA_DungeonVisualCatalog.uasset missing from Unreal Content/Data/",
                    details="Without DA_DungeonVisualCatalog.uasset, ALL creatures, items, and terrain render using default BasicShapes primitives! Run setup-assets.ps1.",
                ),
            )
            f.record(0, 0, str(catalog_asset))

    return info


# ---------------------------------------------------------------------------
# TCP Protocol Client & Headless Host Launcher
# ---------------------------------------------------------------------------

class ABFPClient:
    def __init__(self, host: str, port: int, timeout: float = 15.0) -> None:
        self.host = host
        self.port = port
        self.timeout = timeout
        self.sock: Optional[socket.socket] = None
        self.buf = b""

    def connect(self, deadline_sec: float = 12.0, proc: Optional[subprocess.Popen[bytes]] = None) -> None:
        end = time.monotonic() + deadline_sec
        last_err: Optional[Exception] = None
        while time.monotonic() < end:
            if proc is not None and proc.poll() is not None:
                out, err = proc.communicate(timeout=2)
                raise RuntimeError(
                    f"Angband host exited prematurely (rc={proc.returncode}):\n"
                    f"STDERR: {err.decode('utf-8', 'replace')[:800]}"
                )
            try:
                s = socket.create_connection((self.host, self.port), timeout=2.0)
                s.settimeout(self.timeout)
                self.sock = s
                self.buf = b""
                return
            except OSError as exc:
                last_err = exc
                time.sleep(0.05)
        raise RuntimeError(f"Timed out connecting to ABFP host {self.host}:{self.port}: {last_err}")

    def recv_state(self) -> dict[str, Any]:
        assert self.sock is not None
        while b"\n" not in self.buf:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise EOFError("Angband host closed TCP connection unexpectedly")
            self.buf += chunk
        line, self.buf = self.buf.split(b"\n", 1)
        data = json.loads(line.decode("utf-8"))
        if data.get("type") != "state":
            raise RuntimeError(f"Unexpected protocol packet type: {data.get('type')}")
        return data

    def send_command(self, cmd: str) -> tuple[dict[str, Any], float]:
        assert self.sock is not None
        t0 = time.monotonic()
        self.sock.sendall((cmd.strip() + "\n").encode("utf-8"))
        state = self.recv_state()
        elapsed_ms = (time.monotonic() - t0) * 1000.0
        return state, elapsed_ms

    def recv_state_with_timeout(self, timeout_sec: float) -> dict[str, Any]:
        assert self.sock is not None
        old = self.sock.gettimeout()
        self.sock.settimeout(timeout_sec)
        try:
            return self.recv_state()
        finally:
            self.sock.settimeout(old)

    def close(self) -> None:
        if self.sock is not None:
            try:
                self.sock.close()
            except OSError:
                pass
            self.sock = None


def build_headless_test_binary(repo_root: pathlib.Path, work_dir: pathlib.Path) -> tuple[pathlib.Path, pathlib.Path]:
    """Build a standalone -mtest patched Angband 4.2.6 binary without touching the repo tree."""
    ang_dir = work_dir / "engine" / "upstream" / "angband"
    bin_path = work_dir / "angband-test"
    if bin_path.is_file() and (ang_dir / "lib").is_dir():
        return bin_path, ang_dir

    work_dir.mkdir(parents=True, exist_ok=True)
    (work_dir / "engine" / "upstream").mkdir(parents=True, exist_ok=True)
    for rel in ("engine/host", "engine/bridge", "protocol"):
        link = work_dir / rel
        if link.is_symlink() or link.exists():
            link.unlink()
        link.symlink_to(repo_root / rel)

    if not (ang_dir / ".git").exists():
        subprocess.run(
            ["git", "clone", "--filter=blob:none", "https://github.com/angband/angband.git", str(ang_dir)],
            check=True,
        )
    subprocess.run(
        ["git", "-C", str(ang_dir), "checkout", "--detach", "f3082213b73f3e463e3d0d60bff4b00462beae6e"],
        check=True,
    )
    patch = repo_root / "engine" / "upstream" / "patches" / "angband-4.2.6-abfp.patch"
    check_rev = subprocess.run(
        ["git", "-C", str(ang_dir), "apply", "--reverse", "--check", str(patch)],
        capture_output=True,
    )
    if check_rev.returncode != 0:
        subprocess.run(["git", "-C", str(ang_dir), "apply", str(patch)], check=True)

    obj_dir = work_dir / "obj"
    obj_dir.mkdir(parents=True, exist_ok=True)
    skip_prefixes = (
        "main-gcu", "main-x11", "main-sdl", "main-win", "main-cocoa",
        "main-nds", "main-spoil", "main-stats", "snd-", "borg", "win-",
    )
    srcs = [p for p in sorted((ang_dir / "src").glob("*.c")) if not p.name.startswith(skip_prefixes)]
    srcs += [
        repo_root / "engine/bridge/src/abfp_bridge.c",
        repo_root / "engine/bridge/src/abfp_adapter.c",
        repo_root / "engine/bridge/src/abfp_frontend.c",
        repo_root / "engine/bridge/src/abfp_upstream_adapter.c",
        repo_root / "engine/host/src/abfp_host.c",
        repo_root / "engine/host/src/abfp_transport.c",
    ]
    base_flags = [
        "gcc", "-std=c99", "-O2",
        "-DUSE_TEST=1", "-DABFP_WITH_ANGBAND=1",
        '-DDEFAULT_CONFIG_PATH="./lib"',
        '-DDEFAULT_LIB_PATH="./lib"',
        '-DDEFAULT_DATA_PATH="./lib"',
        f"-I{ang_dir / 'src'}",
        f"-I{repo_root / 'protocol'}",
        f"-I{repo_root / 'engine/bridge/include'}",
        f"-I{repo_root / 'engine/host/include'}",
    ]

    abfp_header_mtime = max(
        (p.stat().st_mtime for p in list((repo_root / "protocol").glob("*.h"))
         + list((repo_root / "engine/bridge/include").glob("*.h"))
         + list((repo_root / "engine/host/include").glob("*.h"))),
        default=0.0,
    )

    def _cc(src: pathlib.Path) -> pathlib.Path:
        out = obj_dir / f"{src.stem}.o"
        req_mtime = max(src.stat().st_mtime, abfp_header_mtime if src.name.startswith("abfp_") else 0.0)
        if out.exists() and out.stat().st_mtime >= req_mtime:
            return out
        res = subprocess.run(base_flags + ["-c", str(src), "-o", str(out)], capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"Failed compiling {src.name}:\n{res.stderr}")
        return out

    with concurrent.futures.ThreadPoolExecutor(max_workers=max(2, os.cpu_count() or 4)) as ex:
        objs = list(ex.map(_cc, srcs))
    subprocess.run(
        ["gcc", "-o", str(bin_path)] + [str(o) for o in objs] + ["-lm", "-lpthread"],
        check=True,
    )
    return bin_path, ang_dir


def launch_angband_host(
    angband_bin: pathlib.Path,
    angband_cwd: pathlib.Path,
    user_dir: pathlib.Path,
    use_test_frontend: bool,
    enable_wizard_audit: bool = False,
) -> tuple[subprocess.Popen[bytes], Optional[int]]:
    """Launch Angband 4.2.6 headless using -mtest (stdin) or -mgcu (PTY)."""
    user_dir.mkdir(parents=True, exist_ok=True)
    save_dir = user_dir / "save"
    save_dir.mkdir(parents=True, exist_ok=True)

    env = dict(os.environ)
    env["ABFP_CLIENT_BIRTH"] = "1"
    if enable_wizard_audit:
        env["ABFP_ENABLE_WIZARD_AUDIT"] = "1"
    env.setdefault("TERM", "xterm-256color")

    if use_test_frontend:
        cmd = [str(angband_bin), f"-duser={user_dir}", f"-dsave={save_dir}", "-mtest", "-n"]
        proc = subprocess.Popen(
            cmd,
            cwd=str(angband_cwd),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
        )
        assert proc.stdin is not None
        proc.stdin.write(b"key space\nnoop\nnoop\n")
        proc.stdin.flush()
        return proc, None

    # Fallback: real GCU frontend in a PTY (e.g. WSL build-angband/game/angband)
    import pty
    master_fd, slave_fd = pty.openpty()
    cmd = [str(angband_bin), f"-duser={user_dir}", f"-dsave={save_dir}", "-mgcu", "-n"]
    proc = subprocess.Popen(
        cmd,
        cwd=str(angband_cwd),
        stdin=slave_fd,
        stdout=slave_fd,
        stderr=slave_fd,
        env=env,
        close_fds=True,
    )
    os.close(slave_fd)
    time.sleep(0.35)
    try:
        os.write(master_fd, b" ")
    except OSError:
        pass
    return proc, master_fd


# ---------------------------------------------------------------------------
# Autonomous Angband 4.2.6 Player Bot (Town DL0 -> DL6+)
# ---------------------------------------------------------------------------

@dataclasses.dataclass
class LevelMemory:
    depth: int
    terrain: dict[tuple[int, int], int] = dataclasses.field(default_factory=dict)
    visited: set[tuple[int, int]] = dataclasses.field(default_factory=set)
    down_stairs: set[tuple[int, int]] = dataclasses.field(default_factory=set)
    up_stairs: set[tuple[int, int]] = dataclasses.field(default_factory=set)
    shops: set[tuple[int, int]] = dataclasses.field(default_factory=set)
    visited_shops: set[tuple[int, int]] = dataclasses.field(default_factory=set)
    door_attempts: collections.Counter[tuple[int, int]] = dataclasses.field(default_factory=collections.Counter)
    rubble_attempts: collections.Counter[tuple[int, int]] = dataclasses.field(default_factory=collections.Counter)
    failed_pickups: set[tuple[int, int]] = dataclasses.field(default_factory=set)
    visited_item_tiles: set[tuple[int, int]] = dataclasses.field(default_factory=set)
    blocked_targets: dict[tuple[int, int], int] = dataclasses.field(default_factory=dict)
    turns_spent: int = 0
    saved_once: bool = False
    saved_on_stairs: bool = False
    monsters_seen: set[str] = dataclasses.field(default_factory=set)
    items_seen: set[str] = dataclasses.field(default_factory=set)
    start_turn: int = 0
    end_turn: int = 0
    player_level_end: int = 1
    player_hp_end: str = ""
    player_gold_end: int = 0
    recent_positions: collections.deque[tuple[int, int]] = dataclasses.field(
        default_factory=lambda: collections.deque(maxlen=14)
    )
    wall_hug_attempts: int = 0
    last_visited_count: int = 0
    stagnant_turns: int = 0


class PlaytestBot:
    """Autonomous Angband 4.2.6 playtester targeting Town -> DL 6+ exploration."""

    def __init__(
        self,
        client: ABFPClient,
        visual_auditor: VisualCatalogAuditor,
        gameplay_auditor: GameplayAuditor,
        target_depth: int = 6,
        min_explore_tiles: int = 75,
        max_turns_per_level: int = 550,
        max_total_commands: int = 4500,
        max_deaths: int = 3,
        preferred_race: str = "Dwarf",
        preferred_class: str = "Warrior",
        hero_name: str = "TestBot",
        verbose: bool = False,
        host_proc: Optional[subprocess.Popen[bytes]] = None,
        use_test_fe: bool = True,
        save_dir: Optional[pathlib.Path] = None,
        checkpoint_resume: bool = False,
        all_depths_audit: bool = False,
    ) -> None:
        self.client = client
        self.visual = visual_auditor
        self.gameplay = gameplay_auditor
        self.target_depth = target_depth
        self.min_explore_tiles = min_explore_tiles
        self.max_turns_per_level = max_turns_per_level
        self.max_total_commands = max_total_commands
        self.max_deaths = max_deaths
        self.preferred_race = preferred_race
        self.preferred_class = preferred_class
        self.hero_name = hero_name
        self.verbose = verbose
        self.host_proc = host_proc
        self.use_test_fe = use_test_fe
        self.save_dir = save_dir
        self.checkpoint_resume = checkpoint_resume
        self.all_depths_audit = all_depths_audit
        self.wiz_advanced = False
        self.last_wiz_cure_cmd = 0
        self.checkpoints: dict[int, tuple[str, dict[str, bytes], int]] = {}  # depth -> (hero_name, files, retries)

        self.levels: dict[int, LevelMemory] = {}
        self.archived_levels: dict[int, dict[str, Any]] = {}
        self.level_history: list[dict[str, Any]] = []
        self.total_commands = 0
        self.max_depth_reached = 0
        self.max_depth_this_life = 0
        self.recalls_done = 0
        self.deaths_count = 0
        self.has_saved_checkpoint = False
        self.cur_state: Optional[dict[str, Any]] = None
        self.prev_state: Optional[dict[str, Any]] = None
        self.last_cmd = "<INIT>"
        self.cmd_history: collections.deque[str] = collections.deque(maxlen=15)
        self.target_depth_explored = False
        self.visited_up_stair_check = False
        self.bought_items_in_town = 0
        self.last_equipped_weapon_score = 0
        self.failed_cmds_turn = -1
        self.failed_cmds_at_turn: set[str] = set()

    def _can_try(self, cmd: str, turn: int) -> bool:
        return not (turn == self.failed_cmds_turn and cmd in self.failed_cmds_at_turn)

    def _log(self, msg: str) -> None:
        if self.verbose:
            print(msg, flush=True)

    def _send(self, cmd: str) -> dict[str, Any]:
        self.prev_state = self.cur_state
        self.last_cmd = cmd
        depth_before = int(self.cur_state.get("depth", 0)) if self.cur_state else 0
        turn_before = int(self.cur_state.get("turn", 0)) if self.cur_state else 0
        self.cmd_history.append(f"DL{depth_before}:T{turn_before}:{cmd}")

        # Use a tighter initial timeout (3.5s) when controlling -mtest so blocking -more- prompts are
        # detected quickly, logged as a real HIGH finding, and unblocked with 'key space' to continue playtesting.
        assert self.client.sock is not None
        t0 = time.monotonic()
        self.client.sock.sendall((cmd.strip() + "\n").encode("utf-8"))
        recovered_from_more = False
        try:
            wait_sec = 4.0 if (self.host_proc is not None and self.use_test_fe) else 15.0
            st = self.client.recv_state_with_timeout(wait_sec)
        except (TimeoutError, socket.timeout):
            if self.host_proc is not None and self.use_test_fe and self.host_proc.stdin is not None:
                # Attempt to dismiss an Angband blocking terminal prompt (-more- / anykey / get_check)
                recovered = None
                for attempt in range(4):
                    try:
                        self.host_proc.stdin.write(b"key space\nnoop\n")
                        self.host_proc.stdin.flush()
                        recovered = self.client.recv_state_with_timeout(2.5)
                        break
                    except (TimeoutError, socket.timeout):
                        continue
                if recovered is not None:
                    recovered_from_more = True
                    msgs = [m[1] for m in recovered.get("messages", [])]
                    self.gameplay._add_finding(
                        key=f"GAME:blocking_more_prompt:{cmd.split()[0]}",
                        severity="HIGH",
                        domain="GAMEPLAY",
                        code="BLOCKING_TERMINAL_MORE_PROMPT",
                        title=f"Angband blocked waiting for terminal '-more-' / keypress on '{cmd.split()[0]}'",
                        details=(
                            "OPT(player, auto_more) is false by default, so turns that emit multiple messages "
                            "or EVENT_INPUT_FLUSH call msg_flush() -> anykey() on the hidden terminal. In WSL "
                            "run-angband-headless.py this causes ~250ms PTY-poll input stalls; without a PTY "
                            "auto-dismiss loop it freezes the host completely. Fix: set OPT(player, auto_more) = true "
                            "in abfp_host when starting/loading a game."
                        ),
                        depth=depth_before,
                        turn=turn_before,
                        example=f"{cmd} -> msgs={msgs[-3:]}",
                    )
                    self._log(f"[BOT] Detected & dismissed blocking '-more-' prompt on '{cmd}' (DL{depth_before} T{turn_before})")
                    st = recovered
                else:
                    raise
            else:
                raise

        ms = (time.monotonic() - t0) * 1000.0
        self.total_commands += 1
        self.cur_state = st
        depth = int(st.get("depth", 0))
        turn = int(st.get("turn", 0))
        if turn != self.failed_cmds_turn:
            self.failed_cmds_turn = turn
            self.failed_cmds_at_turn.clear()
        if turn == turn_before and not cmd.startswith(("SAVE", "BIRTH_", "NEW_CHAR", "LOAD")):
            self.failed_cmds_at_turn.add(cmd)
        if not recovered_from_more:
            self.gameplay.record_latency(cmd, ms, depth, turn)
        self._audit_state(st)
        return st

    def _audit_state(self, st: dict[str, Any]) -> None:
        self.gameplay.audit_snapshot(st, self.last_cmd, self.prev_state)
        if st.get("birth"):
            return
        depth = int(st.get("depth", 0))
        turn = int(st.get("turn", 0))
        self.visual.audit_terrain_and_world(
            depth, turn, st.get("cells", []), st.get("entities", []), st.get("events", [])
        )
        for ent in st.get("entities", []):
            etype = ent[3]
            if etype == ENTITY_MONSTER:
                self.visual.audit_creature(ent[10], int(ent[4]), depth, turn)
            elif etype == ENTITY_OBJECT:
                self.visual.audit_item(ent[10], int(ent[4]), int(ent[5]), int(ent[6]), "floor", depth, turn)
        for inv in st.get("inventory", []):
            # [index, label, equipped, flags, qty, cat, var, sell_price, slot_name, name]
            self.visual.audit_item(inv[9], -1, int(inv[5]), int(inv[6]), "inventory", depth, turn)
        shop = st.get("shop")
        if shop and shop.get("items"):
            for si in shop["items"]:
                # [index, qty, price, cat, var, name]
                self.visual.audit_item(si[5], -1, int(si[3]), int(si[4]), "shop", depth, turn)

    def _do_birth(self, st: dict[str, Any], suffix: str = "") -> dict[str, Any]:
        birth = st.get("birth") or {}
        races = birth.get("races", [])
        classes = birth.get("classes", [])

        race_idx = 0
        for r in races:
            if r[1].lower() == self.preferred_race.lower():
                race_idx = int(r[0])
                break
        class_idx = 0
        for c in classes:
            if c[1].lower() == self.preferred_class.lower():
                class_idx = int(c[0])
                break

        st = self._send(f"BIRTH_RACE {race_idx}")
        st = self._send(f"BIRTH_CLASS {class_idx}")
        # Roll stats once or keep point-buy default (point-buy default for Warrior puts points into STR/DEX/CON)
        name = f"{self.hero_name}{suffix}"
        st = self._send(f"BIRTH_ACCEPT {name}")
        self._log(f"[BOT] Born: {st['player_meta'][3]} ({st['player_meta'][4]} {st['player_meta'][5]}), HP={st['player_stats'][0]}/{st['player_stats'][1]}, DL={st['depth']}")
        return st

    def _archive_levels(self) -> None:
        for d, m in self.levels.items():
            slot = self.archived_levels.setdefault(
                d,
                {
                    "depth": d,
                    "turns_spent": 0,
                    "tiles_visited": 0,
                    "known_tiles": 0,
                    "down_stairs_found": 0,
                    "shops_visited": 0,
                    "unique_monsters": 0,
                    "unique_items": 0,
                    "player_level_end": 1,
                    "player_hp_end": "",
                    "player_gold_end": 0,
                },
            )
            slot["turns_spent"] += m.turns_spent
            slot["tiles_visited"] += len(m.visited)
            slot["known_tiles"] += len(m.terrain)
            slot["down_stairs_found"] += len(m.down_stairs)
            slot["shops_visited"] += len(m.visited_shops)
            slot["unique_monsters"] += len(m.monsters_seen)
            slot["unique_items"] += len(m.items_seen)
            slot["player_level_end"] = max(slot["player_level_end"], m.player_level_end)
            slot["player_hp_end"] = m.player_hp_end
            slot["player_gold_end"] = max(slot["player_gold_end"], m.player_gold_end)

    def _get_level_mem(self, depth: int, turn: int) -> LevelMemory:
        mem = self.levels.get(depth)
        if mem is None:
            mem = LevelMemory(depth=depth, start_turn=turn)
            self.levels[depth] = mem
        return mem

    def _update_memory(self, st: dict[str, Any]) -> LevelMemory:
        depth = int(st["depth"])
        turn = int(st["turn"])
        mem = self._get_level_mem(depth, turn)
        px, py = int(st["player"][0]), int(st["player"][1])
        mem.visited.add((px, py))
        if len(mem.visited) > mem.last_visited_count:
            mem.last_visited_count = len(mem.visited)
            mem.stagnant_turns = 0
        else:
            mem.stagnant_turns += 1
        mem.recent_positions.append((px, py))
        mem.end_turn = turn
        mem.player_level_end = int(st["player_stats"][2])
        mem.player_hp_end = f"{st['player_stats'][0]}/{st['player_stats'][1]}"
        mem.player_gold_end = int(st["player_stats"][3])

        for c in st.get("cells", []):
            x, y, t, vis = int(c[0]), int(c[1]), int(c[2]), int(c[3])
            if t != TERRAIN_UNKNOWN or (x, y) not in mem.terrain:
                mem.terrain[(x, y)] = t
            if t == TERRAIN_STAIRS_DOWN:
                mem.down_stairs.add((x, y))
            elif t == TERRAIN_STAIRS_UP:
                mem.up_stairs.add((x, y))
            elif t == TERRAIN_SHOP:
                mem.shops.add((x, y))
            if (x, y) == (px, py) and t == TERRAIN_SHOP:
                mem.visited_shops.add((x, y))

        # Also decode player-known RLE level_map (populated by Magic Mapping / Detect Stairs / exploration)
        lmap = st.get("level_map")
        if lmap and len(lmap) >= 5 and isinstance(lmap[4], str):
            lm_x0, lm_y0, lm_w, lm_h, rle = int(lmap[0]), int(lmap[1]), int(lmap[2]), int(lmap[3]), lmap[4]
            if lm_w > 0 and lm_h > 0 and rle != getattr(mem, "_last_lmap_rle", ""):
                mem._last_lmap_rle = rle
                idx_pos = 0
                num_acc = 0
                for ch in rle:
                    if "0" <= ch <= "9":
                        num_acc = num_acc * 10 + (ord(ch) - 48)
                    else:
                        cnt = num_acc if num_acc > 0 else 1
                        num_acc = 0
                        tv = ord(ch) - 97  # 'a' == 0 (TERRAIN_UNKNOWN)
                        if tv > 0:
                            for k in range(cnt):
                                p = idx_pos + k
                                gx = lm_x0 + (p % lm_w)
                                gy = lm_y0 + (p // lm_w)
                                mem.terrain[(gx, gy)] = tv
                                if tv == TERRAIN_STAIRS_DOWN:
                                    mem.down_stairs.add((gx, gy))
                                elif tv == TERRAIN_STAIRS_UP:
                                    mem.up_stairs.add((gx, gy))
                                elif tv == TERRAIN_SHOP:
                                    mem.shops.add((gx, gy))
                        idx_pos += cnt

        for ent in st.get("entities", []):
            if ent[3] == ENTITY_MONSTER:
                mem.monsters_seen.add(ent[10])
            elif ent[3] == ENTITY_OBJECT:
                mem.items_seen.add(ent[10])

        # Track failed pickups on current tile
        msg_join = " ".join(m[1] for m in st.get("messages", [])).lower()
        if self.last_cmd == "AUTOPICKUP" and ("too full" in msg_join or "no room" in msg_join or "cannot" in msg_join):
            mem.failed_pickups.add((px, py))

        if depth > self.max_depth_reached:
            self.max_depth_reached = depth
        return mem

    @staticmethod
    def _estimate_armor_score(name: str) -> int:
        m = re.search(r"\[(\d+)(?:,\s*([+-]\d+))?\]", name)
        if not m:
            return 0
        base_ac = int(m.group(1))
        plus_ac = int(m.group(2)) if m.group(2) else 0
        if re.search(r"\(-\d+", name) or "cursed" in name.lower() or plus_ac < 0:
            return -999
        return base_ac + plus_ac

    @staticmethod
    def _estimate_weapon_score(name: str) -> int:
        m = re.search(r"\((\d+)d(\d+)\)", name)
        dice_score = int(m.group(1)) * (int(m.group(2)) + 1) * 5 if m else 0
        bonus = 0
        m2 = re.search(r"\(([+-]\d+),\s*([+-]\d+)\)", name)
        if m2:
            bonus = int(m2.group(1)) * 2 + int(m2.group(2)) * 4
        if re.search(r"\(-\d+", name) or "cursed" in name.lower():
            return -999
        return dice_score + bonus

    def _find_inventory_action(self, st: dict[str, Any], visible_monsters: list[list[Any]], depth: int) -> Optional[str]:
        pstats = st["player_stats"]
        hp, max_hp, food_pct = int(pstats[0]), max(1, int(pstats[1])), int(pstats[11])
        turn = int(st.get("turn", 0))
        inv = st.get("inventory", [])
        hp_ratio = hp / float(max_hp)
        recent_msgs = " ".join(m[1].lower() for m in st.get("messages", [])[-4:])
        pstatus = st.get("player_status") or []
        sflags = int(pstatus[0]) if len(pstatus) >= 1 else 0
        is_poisoned = bool(sflags & (1 << 0)) or ("poisoned" in recent_msgs and "no longer poisoned" not in recent_msgs)
        is_confused = bool(sflags & (1 << 1))
        is_blind = bool(sflags & (1 << 2))
        is_afraid = bool(sflags & (1 << 3)) or (("too afraid" in recent_msgs or "terrified" in recent_msgs) and "no longer afraid" not in recent_msgs)
        is_stunned = bool(sflags & (1 << 4))
        is_cut = bool(sflags & (1 << 5))

        # 1. Emergency healing / poison / blind / confusion cure potion
        if hp_ratio < 0.64 or is_poisoned or is_confused or is_blind or is_stunned or (is_cut and hp_ratio < 0.80):
            if is_poisoned:
                heal_priority = (
                    ("neutralize poison", "cure poison", "cure critical", "cure serious", "healing", "cure light")
                    if (hp_ratio < 0.85 or hp <= 24)
                    else ("neutralize poison", "cure poison", "cure critical")
                )
            elif is_confused or is_blind or is_stunned:
                heal_priority = ("cure critical", "cure serious", "cure light", "healing")
            else:
                heal_priority = ("healing", "cure critical", "cure serious", "cure light")
            for kw in heal_priority:
                for item in inv:
                    idx, _lbl, eq, flags, _qty, _cat, _var, _sp, _slot, name = item
                    cand = f"QUAFF {idx}"
                    if not eq and (flags & ITEM_FLAG_POTION) and kw in name.lower() and self._can_try(cand, turn):
                        return cand

        # 1b. Boldness / Heroism / Speed potion if afraid or fighting deep monsters
        if (is_afraid or (depth >= 10 and hp_ratio < 0.58)) and visible_monsters:
            for kw in ("boldness", "heroism", "berserk", "speed"):
                for item in inv:
                    idx, _lbl, eq, flags, _qty, _cat, _var, _sp, _slot, name = item
                    cand = f"QUAFF {idx}"
                    if not eq and (flags & ITEM_FLAG_POTION) and kw in name.lower() and self._can_try(cand, turn):
                        return cand

        # 2. Emergency Phase Door / Teleport if wounded, impaired, swarmed, hit by unseen foe, or threatened by a boss/caster
        unseen_attack = (
            not visible_monsters
            and any(t in recent_msgs for t in ("someone ", "something", "it hits", "it bites", "it claws", "it touches", "it gazes", "drains your", "breathes "))
        )
        if unseen_attack and hp_ratio < 0.85:
            for kw in ("phase door", "teleportation"):
                for item in inv:
                    idx, _lbl, eq, flags, _qty, _cat, _var, _sp, _slot, name = item
                    cand = f"READ {idx}"
                    if not eq and (flags & ITEM_FLAG_SCROLL) and kw in name.lower() and self._can_try(cand, turn):
                        return cand

        if visible_monsters:
            px, py = int(st["player"][0]), int(st["player"][1])
            adj_mons = [m for m in visible_monsters if max(abs(m[1] - px), abs(m[2] - py)) <= 1]
            ranged_mons = [m for m in visible_monsters if max(abs(m[1] - px), abs(m[2] - py)) <= 8]
            def _is_boss_or_heavy(m: list[Any]) -> bool:
                mn = str(m[10])
                ml = mn.lower()
                return (
                    int(m[8]) > max(int(max_hp * 0.85), 35)
                    or (bool(mn) and (mn[0].isupper() or bool(int(m[6]) & (1 << 8))))
                    or any(t in ml for t in ("mage", "priest", "shaman", "ranger", "archer", "sorcerer", "necromancer", "blacklock", "ironfist", "dragon", "drake", "hound", "jelly", "vampire", "wraith"))
                )
            danger_adj = any(_is_boss_or_heavy(m) for m in adj_mons)
            danger_ranged = any(_is_boss_or_heavy(m) for m in ranged_mons)
            swarmed = (len(adj_mons) >= 2 and hp_ratio < 0.78) or (len(visible_monsters) >= 4 and hp_ratio < 0.72)
            need_escape = (
                swarmed
                or (adj_mons and (hp_ratio < 0.58 or is_poisoned or is_confused or is_blind or is_stunned or (is_afraid and hp_ratio < 0.75) or (danger_adj and hp_ratio < 0.80)))
                or (ranged_mons and (hp_ratio < 0.50 or (danger_ranged and hp_ratio < 0.72)))
            )
            if need_escape:
                for kw in ("teleportation", "phase door") if (hp_ratio < 0.50 or danger_adj or danger_ranged) else ("phase door", "teleportation"):
                    for item in inv:
                        idx, _lbl, eq, flags, _qty, _cat, _var, _sp, _slot, name = item
                        cand = f"READ {idx}"
                        if not eq and (flags & ITEM_FLAG_SCROLL) and kw in name.lower() and self._can_try(cand, turn):
                            return cand
                # Also try Staff of Teleportation (USE)
                for item in inv:
                    idx, _lbl, eq, flags, _qty, cat, _var, _sp, _slot, name = item
                    cand = f"USE {idx}"
                    if not eq and cat == 22 and (flags & ITEM_FLAG_USABLE) and "teleport" in name.lower() and "(0 charges)" not in name.lower() and self._can_try(cand, turn):
                        return cand

        # 2b. Utility scrolls: Magic Mapping reveals rooms/stairs on deeper levels
        if depth >= 4 and not visible_monsters:
            for item in inv:
                idx, _lbl, eq, flags, _qty, _cat, _var, _sp, _slot, name = item
                low = name.lower()
                cand = f"READ {idx}"
                if not eq and (flags & ITEM_FLAG_SCROLL) and "magic mapping" in low and self._can_try(cand, turn):
                    return cand

        # 2c. Speed / Resistance / Heroism potions when a dragon/drake/hound/mage is in sight!
        if visible_monsters and depth >= 6:
            caster_or_breather = any(
                any(t in str(m[10]).lower() for t in ("dragon", "drake", "hound", "mage", "sorcerer", "necromancer", "vampire", "wraith", "lich"))
                for m in visible_monsters
            )
            if caster_or_breather:
                for kw in ("speed", "resist heat", "resist cold", "heroism", "berserk"):
                    for item in inv:
                        idx, _lbl, eq, flags, _qty, _cat, _var, _sp, _slot, name = item
                        cand = f"QUAFF {idx}"
                        if not eq and (flags & ITEM_FLAG_POTION) and kw in name.lower() and self._can_try(cand, turn):
                            return cand

        # 3. Eat safe food if hungry (< 40%)
        if food_pct < 40:
            safe_food = ("ration", "biscuit", "bread", "waybread", "lembas", "slime mold", "jerky", "ale", "wine")
            for item in inv:
                idx, _lbl, eq, flags, _qty, _cat, _var, _sp, _slot, name = item
                lower = name.lower()
                cand = f"EAT {idx}"
                if not eq and (flags & ITEM_FLAG_FOOD) and any(w in lower for w in safe_food) and self._can_try(cand, turn):
                    return cand

        # 4. Upgrade torch -> normal lit lantern, swap off negative-light Lantern of Shadows, or refuel when low (< 600 turns)
        def _is_good_light(lname: str) -> bool:
            low = lname.lower()
            if "(0 turns" in low or "0 turns of light" in low or "(empty)" in low:
                return False
            if "of shadows" in low or re.search(r"<[^>]*-\d+", low):
                return False
            return True

        equipped_light = next((i for i in inv if i[2] and (i[5] == 19 or "light" in i[8].lower())), None)
        if equipped_light is not None:
            eq_light_lower = equipped_light[9].lower()
            eq_is_shadow = "of shadows" in eq_light_lower or bool(re.search(r"<[^>]*-\d+", eq_light_lower))
            if eq_is_shadow:
                # Immediately replace negative-light gear (e.g. Lantern of Shadows <-4>) with any normal lit light!
                for item in inv:
                    idx, _lbl, eq, flags, _qty, cat, _var, _sp, _slot, name = item
                    cand = f"WIELD {idx}"
                    if not eq and cat == 19 and (flags & ITEM_FLAG_WEARABLE) and _is_good_light(name) and "{??}" not in name and self._can_try(cand, turn):
                        return cand
            if "torch" in eq_light_lower:
                for item in inv:
                    idx, _lbl, eq, flags, _qty, cat, _var, _sp, _slot, name = item
                    cand = f"WIELD {idx}"
                    if not eq and cat == 19 and (flags & ITEM_FLAG_WEARABLE) and "lantern" in name.lower() and _is_good_light(name) and "{??}" not in name and self._can_try(cand, turn):
                        return cand
            m_turns = re.search(r"\((?:with\s+)?(\d+)\s+turns?", eq_light_lower)
            turns_left = int(m_turns.group(1)) if m_turns else 9999
            if turns_left < 600:
                for item in inv:
                    idx, _lbl, eq, flags, _qty, cat, _var, _sp, _slot, name = item
                    cand = f"REFILL {idx}"
                    if not eq and (flags & ITEM_FLAG_FUEL) and self._can_try(cand, turn):
                        return cand
                # If no refillable fuel, swap to another lit light source if carried
                for item in inv:
                    idx, _lbl, eq, flags, _qty, cat, _var, _sp, _slot, name = item
                    cand = f"WIELD {idx}"
                    if not eq and cat == 19 and (flags & ITEM_FLAG_WEARABLE) and _is_good_light(name) and self._can_try(cand, turn):
                        return cand
        else:
            # Equip any lit light source if none equipped
            for item in inv:
                idx, _lbl, eq, flags, _qty, cat, _var, _sp, _slot, name = item
                cand = f"WIELD {idx}"
                if not eq and cat == 19 and (flags & ITEM_FLAG_WEARABLE) and _is_good_light(name) and self._can_try(cand, turn):
                    return cand

        # 5. Equip obvious non-cursed upgrades when no monsters are immediately adjacent
        px, py = int(st["player"][0]), int(st["player"][1])
        adj_mon = any(max(abs(m[1] - px), abs(m[2] - py)) <= 2 for m in visible_monsters)
        if not adj_mon:
            equipped_cats = {int(i[5]) for i in inv if i[2]}
            equipped_weapon = next((i for i in inv if i[2] and i[5] in (6, 7, 8, 9)), None)
            cur_w_score = self._estimate_weapon_score(equipped_weapon[9]) if equipped_weapon else 0
            equipped_body = next((i for i in inv if i[2] and i[5] in (16, 17, 18)), None)
            cur_body_ac = self._estimate_armor_score(equipped_body[9]) if equipped_body else 0
            equipped_by_cat = {int(i[5]): i for i in inv if i[2]}

            for item in inv:
                idx, _lbl, eq, flags, _qty, cat, _var, _sp, _slot, name = item
                if eq or not (flags & ITEM_FLAG_WEARABLE):
                    continue
                lower = name.lower()
                if "cursed" in lower or re.search(r"\(-\d+", name) or re.search(r",\s*-\d+\]", name):
                    continue
                cand = f"WIELD {idx}"
                if not self._can_try(cand, turn):
                    continue
                # Fill empty armor/bow/shield/cloak/helm/gloves/boots slots
                if cat in (5, 10, 11, 12, 13, 14, 15, 16, 17, 18) and cat not in equipped_cats:
                    # Don't swap mutually exclusive body-armor or head-gear categories unless strictly better AC
                    if cat in (16, 17, 18) and equipped_body is not None:
                        if self._estimate_armor_score(name) > cur_body_ac + 4:
                            return cand
                        continue
                    if cat in (12, 13) and any(c in equipped_cats for c in (12, 13)):
                        cur_head = equipped_by_cat.get(12) or equipped_by_cat.get(13)
                        if cur_head and self._estimate_armor_score(name) > self._estimate_armor_score(cur_head[9]) + 2:
                            return cand
                        continue
                    return cand
                # Upgrade worn armor pieces (body, shield, boots, gloves, helm, cloak) when strictly higher AC!
                if cat in (10, 11, 12, 13, 14, 15, 16, 17, 18):
                    cur_piece = equipped_body if cat in (16, 17, 18) else equipped_by_cat.get(cat)
                    if cur_piece is not None:
                        new_ac = self._estimate_armor_score(name)
                        old_ac = self._estimate_armor_score(cur_piece[9])
                        if new_ac > old_ac + 3:
                            return cand
                # Equip clearly beneficial known rings / amulets (Protection, Slaying, Damage, Speed, Free Action, Resist)
                if cat in (20, 21) and "{??}" not in name and any(
                    k in lower for k in ("protection", "slaying", "damage", "accuracy", "strength", "constitution", "dexterity", "speed", "free action", "resist", "sustain")
                ):
                    if cat == 20 and 20 not in equipped_cats:
                        return cand
                    if cat == 21 and sum(1 for i in inv if i[2] and i[5] == 21) < 2:
                        return cand
                # Upgrade melee weapon if strictly higher expected dice/bonus
                if cat in (7, 8, 9):
                    score = self._estimate_weapon_score(name)
                    if score > cur_w_score + 12:
                        return cand
        return None

    def _try_town_shop_purchase(self, st: dict[str, Any]) -> Optional[str]:
        shop = st.get("shop")
        if not shop or shop.get("is_home") or self.bought_items_in_town >= 24:
            return None
        gold = int(st["player_stats"][3])
        inv = st.get("inventory", [])
        pack_count = sum(1 for i in inv if not i[2] and not (i[3] & ITEM_FLAG_QUIVER))
        if pack_count >= 19:
            return None

        has_lantern = any("lantern" in i[9].lower() for i in inv)
        heal_count = sum(int(i[4]) for i in inv if any(k in i[9].lower() for k in ("cure light", "cure serious", "cure critical", "healing", "neutralize poison", "cure poison")))
        phase_count = sum(int(i[4]) for i in inv if any(k in i[9].lower() for k in ("phase door", "teleportation")))
        recall_count = sum(int(i[4]) for i in inv if "word of recall" in i[9].lower())
        food_count = sum(int(i[4]) for i in inv if (i[3] & ITEM_FLAG_FOOD))
        oil_count = sum(int(i[4]) for i in inv if "flask of oil" in i[9].lower())
        torch_count = sum(int(i[4]) for i in inv if "torch" in i[9].lower())

        equipped_cats = {int(i[5]) for i in inv if i[2]}
        equipped_weapon = next((i for i in inv if i[2] and i[5] in (6, 7, 8, 9)), None)
        cur_w_score = self._estimate_weapon_score(equipped_weapon[9]) if equipped_weapon else 0
        equipped_body = next((i for i in inv if i[2] and i[5] in (16, 17, 18)), None)
        cur_body_ac = self._estimate_armor_score(equipped_body[9]) if equipped_body else 0
        equipped_by_cat = {int(i[5]): i for i in inv if i[2]}

        turn = int(st.get("turn", 0))
        for si in shop.get("items", []):
            idx, qty, price, cat, _var, name = si
            lower = name.lower()
            if price <= 0 or price > gold:
                continue
            def _try_buy(bqty: int) -> Optional[str]:
                cand = f"BUY {idx} {bqty}"
                if not self._can_try(cand, turn):
                    return None
                self.bought_items_in_town += 1
                return cand
            # Prioritize life-saving escapes, healing, and anti-starvation food first!
            if food_count < 10 and "ration of food" in lower and price <= 6 and price <= gold:
                buy_qty = min(int(qty), 10 - food_count, max(1, gold // max(1, price)))
                if buy_qty >= 1:
                    res_b = _try_buy(buy_qty)
                    if res_b:
                        return res_b
            if phase_count < 8 and any(k in lower for k in ("teleportation", "phase door")) and price <= gold:
                res_b = _try_buy(1)
                if res_b:
                    return res_b
            if heal_count < 10 and any(k in lower for k in ("cure critical wounds", "cure serious wounds", "cure light wounds", "neutralize poison", "cure poison")) and price <= gold:
                res_b = _try_buy(1)
                if res_b:
                    return res_b
            if "deep descent" in lower and price <= gold - 60:
                res_b = _try_buy(1)
                if res_b:
                    return res_b
            if "magic mapping" in lower and price <= gold - 30:
                res_b = _try_buy(1)
                if res_b:
                    return res_b
            if recall_count < 2 and "word of recall" in lower and gold >= 280 and price <= gold - 100:
                res_b = _try_buy(1)
                if res_b:
                    return res_b
            # Upgrade weapon or armor on rich Town recall visits (reserve 220g for scrolls/potions!)
            if gold >= 340 and cat in (7, 8, 9) and price <= gold - 220:
                if self._estimate_weapon_score(name) > cur_w_score + 14:
                    res_b = _try_buy(1)
                    if res_b:
                        return res_b
            if gold >= 340 and cat in (10, 11, 12, 14, 15, 16, 17) and price <= gold - 220:
                cur_piece = equipped_body if cat in (16, 17) else equipped_by_cat.get(cat)
                old_ac = self._estimate_armor_score(cur_piece[9]) if cur_piece is not None else 0
                if self._estimate_armor_score(name) > old_ac + 4:
                    res_b = _try_buy(1)
                    if res_b:
                        return res_b
            if not has_lantern and "lantern" in lower and "shadows" not in lower and price <= gold - 100:
                res_b = _try_buy(1)
                if res_b:
                    return res_b
            if has_lantern and oil_count < 2 and "flask of oil" in lower and price <= gold - 60:
                res_b = _try_buy(1)
                if res_b:
                    return res_b
            if not has_lantern and torch_count < 4 and "wooden torch" in lower and price <= gold - 40:
                res_b = _try_buy(1)
                if res_b:
                    return res_b
        return None

    def _bfs_first_step(
        self,
        mem: LevelMemory,
        start: tuple[int, int],
        goal_predicate,
        avoid_coords: set[tuple[int, int]],
        allow_doors: bool = True,
        allow_rubble: bool = False,
        max_nodes: int = 3500,
    ) -> Optional[tuple[tuple[int, int], tuple[int, int]]]:
        """Dijkstra/BFS returning (first_step_coord, goal_coord) using known terrain map."""
        import heapq
        heap: list[tuple[int, int, int, tuple[int, int], Optional[tuple[int, int]]]] = []
        heapq.heappush(heap, (0, start[0], start[1], start, None))
        best_cost: dict[tuple[int, int], int] = {start: 0}
        expanded = 0

        while heap and expanded < max_nodes:
            cost, _cx, _cy, cur, first_step = heapq.heappop(heap)
            if cost > best_cost.get(cur, 10**9):
                continue
            expanded += 1

            if cur != start and goal_predicate(cur):
                assert first_step is not None
                return first_step, cur

            for dx, dy in DIR_INFO:
                nx, ny = cur[0] + dx, cur[1] + dy
                nxt = (nx, ny)
                if nxt in avoid_coords and not goal_predicate(nxt):
                    continue
                t = mem.terrain.get(nxt, TERRAIN_UNKNOWN)
                step_cost = 0
                if t in WALKABLE_TERRAINS:
                    step_cost = 8 if t == TERRAIN_TRAP else (2 if (dx and dy) else 1)
                elif allow_doors and t == TERRAIN_DOOR_CLOSED and mem.door_attempts[nxt] < 24:
                    step_cost = 6
                elif allow_rubble and t == TERRAIN_RUBBLE and mem.rubble_attempts[nxt] < 30:
                    step_cost = 12
                elif goal_predicate(nxt) and t in (TERRAIN_DOOR_CLOSED, TERRAIN_RUBBLE):
                    step_cost = 6
                else:
                    continue

                ncost = cost + step_cost
                if ncost < best_cost.get(nxt, 10**9):
                    best_cost[nxt] = ncost
                    fstep = nxt if first_step is None else first_step
                    heapq.heappush(heap, (ncost, nx, ny, nxt, fstep))
        return None

    def _step_command(self, mem: LevelMemory, cur: tuple[int, int], nxt: tuple[int, int]) -> str:
        dx, dy = nxt[0] - cur[0], nxt[1] - cur[1]
        move_cmd, alter_cmd, _kp = DIR_INFO[(dx, dy)]
        t = mem.terrain.get(nxt, TERRAIN_FLOOR)
        if t == TERRAIN_DOOR_CLOSED:
            mem.door_attempts[nxt] += 1
            return alter_cmd
        if t == TERRAIN_RUBBLE:
            mem.rubble_attempts[nxt] += 1
            return alter_cmd
        return move_cmd

    def _choose_action(self, st: dict[str, Any], mem: LevelMemory) -> Optional[str]:
        depth = int(st["depth"])
        px, py = int(st["player"][0]), int(st["player"][1])
        cur = (px, py)
        pstats = st["player_stats"]
        hp, max_hp, food_pct = int(pstats[0]), max(1, int(pstats[1])), int(pstats[11])
        hp_ratio = hp / float(max_hp)
        has_launcher = bool(st["player_meta"][2])

        entities = st.get("entities", [])
        monsters = [e for e in entities if e[3] == ENTITY_MONSTER]
        floor_items = [e for e in entities if e[3] == ENTITY_OBJECT]
        monster_coords = {(int(m[1]), int(m[2])) for m in monsters}

        # 0. Opt-in all-depths audit empowerment (strictly for --all-depths DL0..DL100 sweep)
        if self.all_depths_audit and depth >= 1:
            hero_lv0 = int(pstats[2])
            if (not self.wiz_advanced) or hero_lv0 < 40:
                self.wiz_advanced = True
                self.last_wiz_cure_cmd = self.total_commands
                return "WIZ_ADVANCE"
            pstatus0 = st.get("player_status") or []
            sflags0 = int(pstatus0[0]) if len(pstatus0) >= 1 else 0
            debuffed0 = bool(sflags0 & ((1 << 0) | (1 << 1) | (1 << 2) | (1 << 3) | (1 << 4) | (1 << 6) | (1 << 7)))
            if hp_ratio < 0.72 or debuffed0 or (self.total_commands - self.last_wiz_cure_cmd) >= 220:
                self.last_wiz_cure_cmd = self.total_commands
                return "WIZ_CURE"
            # Once per-level turn budget is hit in all-depths audit, move straight to next depth
            # even if an adjacent deep-level boss/summoner is still locked in melee!
            if mem.turns_spent >= self.max_turns_per_level:
                if depth >= self.target_depth:
                    if not mem.saved_once:
                        mem.saved_once = True
                        return "SAVE"
                    self.target_depth_explored = True
                    return None
                return f"WIZ_JUMP {depth + 1}"

        # 1. Checkpoint quick-save once per level after taking a few steps (tests SAVE on every depth)
        want_save_here = (not self.all_depths_audit) or (depth in (0, 1, 10, 25, 50, 75, 99, 100))
        if want_save_here and not mem.saved_once and (mem.turns_spent >= 3 or depth == 0) and not monsters:
            mem.saved_once = True
            self.has_saved_checkpoint = True
            return "SAVE"

        # 1b. Study available spells if playing a spellcaster (exercises STUDY & spellbook UI/protocol)
        new_spells = int(st["player_meta"][0])
        spells = st.get("spells", [])
        if new_spells > 0:
            for sp in spells:
                # [index, book_index, level, mana, fail, flags, name, info]
                if int(sp[5]) & 0x04:  # ABFP_SPELL_FLAG_CAN_STUDY
                    return f"STUDY {int(sp[0])} {int(sp[1])}"

        recent_msgs = " ".join(m[1].lower() for m in st.get("messages", [])[-4:])
        pstatus = st.get("player_status") or []
        sflags = int(pstatus[0]) if len(pstatus) >= 1 else 0
        is_poisoned = bool(sflags & (1 << 0)) or ("poisoned" in recent_msgs and "no longer poisoned" not in recent_msgs)
        is_confused = bool(sflags & (1 << 1))
        is_blind = bool(sflags & (1 << 2))
        is_afraid = bool(sflags & (1 << 3)) or (("too afraid" in recent_msgs or "terrified" in recent_msgs) and "no longer afraid" not in recent_msgs)
        is_stunned = bool(sflags & (1 << 4))

        # 1c. Cast defensive/healing/cure/escape spells for spellcasters (Priest/Paladin/Ranger/Rogue/Mage)
        cur_mana = int(pstats[4])
        if depth > 0 and spells:
            if is_poisoned:
                for sp in spells:
                    sp_idx, _bidx, _slv, smana, sp_fail, sp_flags, sp_name, _sinfo = sp
                    if (int(sp_flags) & 0x02) and cur_mana >= int(smana) and int(sp_fail) <= 65 and any(k in sp_name.lower() for k in ("neutralize poison", "cure poison", "herbal curing", "cure serious", "cure critical", "minor healing")):
                        return f"CAST {int(sp_idx)} 5"
            if is_afraid:
                for sp in spells:
                    sp_idx, _bidx, _slv, smana, sp_fail, sp_flags, sp_name, _sinfo = sp
                    if (int(sp_flags) & 0x02) and cur_mana >= int(smana) and int(sp_fail) <= 65 and any(k in sp_name.lower() for k in ("remove fear", "heroism", "herbal curing")):
                        return f"CAST {int(sp_idx)} 5"
            if hp_ratio < 0.74:
                for sp in spells:
                    sp_idx, _bidx, _slv, smana, sp_fail, sp_flags, sp_name, _sinfo = sp
                    if (int(sp_flags) & 0x02) and cur_mana >= int(smana) and int(sp_fail) <= 65 and any(k in sp_name.lower() for k in ("heal", "minor healing", "herbal curing", "cure critical", "cure serious", "cure light")):
                        return f"CAST {int(sp_idx)} 5"
            if food_pct < 38:
                for sp in spells:
                    sp_idx, _bidx, _slv, smana, sp_fail, sp_flags, sp_name, _sinfo = sp
                    if (int(sp_flags) & 0x02) and cur_mana >= int(smana) and int(sp_fail) <= 65 and any(k in sp_name.lower() for k in ("satisfy hunger", "remove hunger")):
                        return f"CAST {int(sp_idx)} 5"
            # Buff Sense Invisible / Bless / Heroism / Protection from Evil when enemies are in sight
            if monsters and hp_ratio >= 0.65:
                see_inv = bool(sflags & (1 << 15))
                blessed = bool(sflags & (1 << 10))
                hero = bool(sflags & (1 << 11))
                if not see_inv and depth >= 4:
                    for sp in spells:
                        sp_idx, _bidx, _slv, smana, sp_fail, sp_flags, sp_name, _sinfo = sp
                        if (int(sp_flags) & 0x02) and cur_mana >= int(smana) and int(sp_fail) <= 55 and "sense invisible" in sp_name.lower():
                            return f"CAST {int(sp_idx)} 5"
                if not hero and not blessed:
                    for sp in spells:
                        sp_idx, _bidx, _slv, smana, sp_fail, sp_flags, sp_name, _sinfo = sp
                        if (int(sp_flags) & 0x02) and cur_mana >= int(smana) and int(sp_fail) <= 55 and any(k in sp_name.lower() for k in ("heroism", "bless", "protection from evil")):
                            return f"CAST {int(sp_idx)} 5"
            # Emergency escape spell (Portal / Phase Door / Teleport Self) when low HP with adjacent monster
            if hp_ratio < 0.55 and monsters and any(max(abs(int(m[1]) - px), abs(int(m[2]) - py)) <= 1 for m in monsters):
                for sp in spells:
                    sp_idx, _bidx, _slv, smana, sp_fail, sp_flags, sp_name, _sinfo = sp
                    if (int(sp_flags) & 0x02) and cur_mana >= int(smana) and int(sp_fail) <= 60 and any(k in sp_name.lower() for k in ("teleport self", "portal", "phase door")):
                        return f"CAST {int(sp_idx)} 5"

        # 2. Inventory survival / healing / food / light / upgrades
        inv_cmd = self._find_inventory_action(st, monsters, depth)
        if inv_cmd:
            return inv_cmd

        # 3. Town shopping (DL 0)
        if depth == 0 and mem.terrain.get(cur) == TERRAIN_SHOP:
            buy_cmd = self._try_town_shop_purchase(st)
            if buy_cmd:
                return buy_cmd

        # 4. Rest when injured, low mana (for spellcasters), or impaired and safe (DL >= 1; never rest while hit by unseen foe!)
        unseen_hit = any(t in recent_msgs for t in ("someone ", "something", "it hits", "it bites", "it claws", "it touches", "it gazes", "drains your"))
        max_mana = int(pstats[5])
        low_mana = max_mana >= 6 and cur_mana < max(2, int(max_mana * 0.35)) and mem.stagnant_turns < 4 and depth >= 2
        if depth > 0 and (hp_ratio < 0.88 or low_mana or is_confused or is_blind or is_stunned) and not monsters and not unseen_hit and food_pct > 38 and not is_poisoned and (mem.stagnant_turns < 25 or hp_ratio < 0.55):
            return "REST"

        # 5. Combat & threat avoidance (never attack passive townspeople in DL 0!)
        dangerous_coords: set[tuple[int, int]] = set()
        if depth > 0 and monsters:
            # Sort monsters by Chebyshev distance
            monsters_sorted = sorted(monsters, key=lambda m: max(abs(int(m[1]) - px), abs(int(m[2]) - py)))
            nearest = monsters_sorted[0]
            nx, ny = int(nearest[1]), int(nearest[2])
            dist = max(abs(nx - px), abs(ny - py))
            mon_hp, mon_max_hp = int(nearest[7]), max(1, int(nearest[8]))

            # Always avoid paralyzing/draining/deadly deep breathers in melee, while freely
            # slaying low-HP early monsters (molds, icky things, kobolds, orcs) to level up!
            always_avoid_melee = (
                "floating eye", "radiation eye", "bloodshot eye", "evil eye", "disenchanter",
                "jelly", "gelatinous cube", "hydra", "umber hulk", "quylthulg",
                "dragon", "drake", "hound", "vampire", "wraith", "troll", "ogre",
                "lich", "golem", "demon", "elemental", "chimaera", "basilisk", "gorgon",
                "wyvern", "manticore",
            )
            # Early heavy/poisonous foes to step past when still low HP
            fragile_avoid_melee = (
                "naga", "orc captain", "uruk", "rattlesnake", "copperhead", "spider", "centipede",
                "spotted mushroom", "purple mushroom", "mamba", "scorpion", "harpy",
                "orc shaman", "dark elf", "ogre", "hill orc",
            )
            deep_avoid_melee = (
                "tiger", "panther", "sabre-tooth", "grizzly", "bear", "griffon", "hippogriff",
                "mummy", "wight", "spectre", "ghost", "shade", "spirit", "minotaur", "giant",
                "warrior", "paladin", "ranger", "berserker", "sorcerer", "necromancer", "illusionist",
            )
            hp_threat_cap = max(int(max_hp * 1.05), 22) if max_hp <= 45 else max(int(max_hp * 1.08), 45)
            unique_threat_cap = max(int(max_hp * 0.55), 18)
            for m in monsters:
                m_name = str(m[10])
                m_lower = m_name.lower()
                is_unique = bool(m_name) and (m_name[0].isupper() or bool(int(m[6]) & (1 << 8)))
                if self.all_depths_audit:
                    # Lv-50 audit hero only steps away when critically hurt
                    if hp_ratio < 0.45:
                        dangerous_coords.add((int(m[1]), int(m[2])))
                elif (
                    is_afraid or is_confused or is_blind or is_stunned or is_poisoned
                    or int(m[8]) > hp_threat_cap
                    or (is_unique and int(m[8]) > unique_threat_cap)
                    or any(tok in m_lower for tok in always_avoid_melee)
                    or ((max_hp < 105 or hp_ratio < 0.85) and any(tok in m_lower for tok in fragile_avoid_melee))
                    or (depth >= 10 and (max_hp < 155 or hp_ratio < 0.82) and any(tok in m_lower for tok in deep_avoid_melee))
                ):
                    dangerous_coords.add((int(m[1]), int(m[2])))

            n_name = str(nearest[10])
            n_lower = n_name.lower()
            n_is_unique = bool(n_name) and (n_name[0].isupper() or bool(int(nearest[6]) & (1 << 8)))
            is_dangerous = (hp_ratio < 0.45) if self.all_depths_audit else (
                is_afraid or is_confused or is_blind or is_stunned or is_poisoned
                or (mon_max_hp > hp_threat_cap)
                or (n_is_unique and mon_max_hp > unique_threat_cap)
                or (hp_ratio < 0.55 and mon_hp > max_hp * 0.30)
                or any(tok in n_lower for tok in always_avoid_melee)
                or ((max_hp < 105 or hp_ratio < 0.85) and any(tok in n_lower for tok in fragile_avoid_melee))
                or (depth >= 10 and (max_hp < 155 or hp_ratio < 0.82) and any(tok in n_lower for tok in deep_avoid_melee))
            )

            if dist == 1:
                # If we have been stuck >80 turns because a stationary blocker sits in our only corridor,
                # fight through it when healthy instead of ping-ponging forever!
                forced_breakthrough = (
                    (mem.stagnant_turns >= 80 and not any(tok in n_lower for tok in ("jelly", "eye", "dragon", "drake", "hydra")))
                    or mem.stagnant_turns >= 160
                ) and hp_ratio >= 0.65 and mon_max_hp <= max(int(max_hp * 1.25), 40) and not is_afraid
                if is_dangerous and not forced_breakthrough:
                    # Only step away if an escape tile actually increases distance to >= 2
                    # (never orbit a monster at dist==1 getting hit every turn!).
                    best_escape = None
                    best_score = -999
                    for dx, dy in DIR_INFO:
                        ex, ey = px + dx, py + dy
                        if (ex, ey) in monster_coords:
                            continue
                        if mem.terrain.get((ex, ey)) not in WALKABLE_TERRAINS:
                            continue
                        min_d = min(max(abs(ex - int(m[1])), abs(ey - int(m[2]))) for m in monsters)
                        sc = min_d * 10 - (5 if mem.terrain.get((ex, ey)) == TERRAIN_TRAP else 0)
                        if sc > best_score:
                            best_score = sc
                            best_escape = (ex, ey)
                    if best_escape is not None and best_score >= 20:
                        return self._step_command(mem, cur, best_escape)
                    # If standing on stairs while cornered by a dangerous monster, escape via stairs!
                    if cur in mem.down_stairs and depth < self.target_depth:
                        return "GO_DOWN"
                    if cur in mem.up_stairs and depth > 1:
                        self.levels.pop(depth, None)
                        return "GO_UP"
                # Otherwise fight adjacent monster (unless afraid and we can fire/cast instead)
                if not is_afraid:
                    move_cmd, _alter, _kp = DIR_INFO[(nx - px, ny - py)]
                    return move_cmd

            # Cast an offensive aimed spell if playing a caster and enemy is in range
            if spells and 1 <= dist <= 7 and hp_ratio >= 0.45:
                offense_kws = (
                    "magic missile", "bolt", "stinking cloud", "orb", "arrow",
                    "spear", "blast", "shock", "smite", "lightning", "fire", "frost",
                    "dispel evil", "dispel undead",
                )
                for sp in spells:
                    sp_idx, _bidx, _slv, smana, sp_fail, sp_flags, sp_name, _sinfo = sp
                    if (int(sp_flags) & 0x02) and cur_mana >= int(smana) and int(sp_fail) <= 65 and any(k in sp_name.lower() for k in offense_kws):
                        step_dx = 0 if nx == px else (1 if nx > px else -1)
                        step_dy = 0 if ny == py else (1 if ny > py else -1)
                        _mc, _ac, kp = DIR_INFO[(step_dx, step_dy)]
                        if int(sp_flags) & 0x08:  # NEEDS_AIM
                            return f"CAST {int(sp_idx)} {kp} {nx} {ny}"
                        return f"CAST {int(sp_idx)} {kp}"

            # Ranged attack if launcher+ammo equipped and enemy in range (especially great vs dangerous eyes/jellies!)
            if has_launcher and 1 <= dist <= 6 and hp_ratio >= 0.50:
                inv = st.get("inventory", [])
                if any((i[3] & ITEM_FLAG_AMMO) for i in inv):
                    step_dx = 0 if nx == px else (1 if nx > px else -1)
                    step_dy = 0 if ny == py else (1 if ny > py else -1)
                    _mc, _ac, kp = DIR_INFO[(step_dx, step_dy)]
                    return f"FIRE -1 {kp} {nx} {ny}"

            # Engage moderate nearby monster to earn XP & clear rooms (focus on leveling early;
            # on deeper levels, prioritize safe frontier exploration once adequately leveled).
            hero_lv = int(pstats[2])
            want_xp_fight = (depth <= 5 and hero_lv < depth + 3) or (depth <= 10 and hero_lv < depth + 1)
            if not is_dangerous and want_xp_fight and dist <= 4 and hp_ratio >= 0.72 and mem.turns_spent < self.max_turns_per_level - 80:
                res = self._bfs_first_step(
                    mem,
                    cur,
                    lambda p: max(abs(p[0] - nx), abs(p[1] - ny)) <= 1 and p not in monster_coords,
                    avoid_coords=dangerous_coords,
                    allow_doors=False,
                )
                if res:
                    return self._step_command(mem, cur, res[0])

        # Build a 1-tile threat halo around dangerous monsters so exploration BFS never
        # steps into melee range (dist==1) of a floating eye or deadly boss only to flee back.
        dangerous_halo: set[tuple[int, int]] = set(dangerous_coords)
        for dcx, dcy in dangerous_coords:
            for ddx, ddy in DIR_INFO:
                dangerous_halo.add((dcx + ddx, dcy + ddy))
        dangerous_halo.discard(cur)

        # 6. Pick up item directly underfoot
        items_here = [e for e in floor_items if int(e[1]) == px and int(e[2]) == py]
        if items_here and cur not in mem.failed_pickups:
            pack_count = sum(1 for i in st.get("inventory", []) if not i[2] and not (i[3] & ITEM_FLAG_QUIVER))
            is_gold_here = any(int(e[5]) == 35 for e in items_here)
            if pack_count < 20 or is_gold_here:
                return "AUTOPICKUP"

        # 7. Check if level exploration goal is met -> head to STAIRS_DOWN (or finish if on target depth!)
        is_recalling = bool(sflags & (1 << 23))  # ABFP_STATUS_RECALL
        if depth == 0:
            # In Town, visit up to 7 distinct shops to audit shop stock & gear up, then descend or recall back deep!
            want_more_shops = len(mem.visited_shops) < 7 and mem.turns_spent < 220
            if want_more_shops:
                unvisited_shops = mem.shops - mem.visited_shops
                if unvisited_shops:
                    res = self._bfs_first_step(mem, cur, lambda p: p in unvisited_shops, avoid_coords=monster_coords)
                    if res:
                        return self._step_command(mem, cur, res[0])
            # Once shops sampled: if we recalled from deep dungeon, Word of Recall straight back down!
            if not want_more_shops and self.max_depth_this_life >= 5:
                if is_recalling:
                    # CMD_HOLD (WAIT) on a TERRAIN_SHOP tile re-enters the store for 0 turns! Step onto street first.
                    if mem.terrain.get(cur) == TERRAIN_SHOP:
                        for dx, dy in DIR_INFO:
                            adj = (px + dx, py + dy)
                            if mem.terrain.get(adj) == TERRAIN_FLOOR and adj not in monster_coords:
                                return self._step_command(mem, cur, adj)
                    return "WAIT"
                turn_now = int(st.get("turn", 0))
                for item in st.get("inventory", []):
                    idx, _lbl, eq, flags, _qty, _cat, _var, _sp, _slot, name = item
                    cand = f"READ {idx}"
                    if not eq and (flags & ITEM_FLAG_SCROLL) and "word of recall" in name.lower() and self._can_try(cand, turn_now):
                        return cand
            # Otherwise take down stairs into DL 1
            if mem.down_stairs and not want_more_shops:
                if cur in mem.down_stairs:
                    return "GO_DOWN"
                res = self._bfs_first_step(mem, cur, lambda p: p in mem.down_stairs, avoid_coords=monster_coords)
                if res:
                    return self._step_command(mem, cur, res[0])
        else:
            # Mid-dungeon Word of Recall restock ONLY if we hold >= 2 Word of Recall scrolls
            # (guarantees an immediate recall return straight back to our deepest depth!)
            gold_now = int(pstats[3])
            cur_ac = int(pstats[9])
            if (
                not self.all_depths_audit
                and 6 <= depth < self.target_depth
                and gold_now >= 650
                and self.recalls_done < 2
                and not is_recalling
                and not monsters
            ):
                inv_now = st.get("inventory", [])
                recall_n = sum(int(i[4]) for i in inv_now if "word of recall" in i[9].lower())
                phase_n = sum(int(i[4]) for i in inv_now if any(k in i[9].lower() for k in ("phase door", "teleportation")))
                heal_n = sum(int(i[4]) for i in inv_now if any(k in i[9].lower() for k in ("cure light", "cure serious", "cure critical", "healing")))
                food_n = sum(int(i[4]) for i in inv_now if (i[3] & ITEM_FLAG_FOOD))
                if recall_n >= 2 and (phase_n <= 1 or heal_n <= 1 or food_n <= 1 or cur_ac < 24):
                    turn_now = int(st.get("turn", 0))
                    for item in inv_now:
                        idx, _lbl, eq, flags, _qty, _cat, _var, _sp, _slot, name = item
                        cand = f"READ {idx}"
                        if not eq and (flags & ITEM_FLAG_SCROLL) and "word of recall" in name.lower() and self._can_try(cand, turn_now):
                            self.recalls_done += 1
                            return cand
            if is_recalling and not monsters and hp_ratio >= 0.70:
                return "WAIT"
            effective_min_tiles = (
                self.min_explore_tiles
                if (self.all_depths_audit or depth < 4 or depth >= self.target_depth)
                else (min(self.min_explore_tiles, 12) if depth < 7 else min(self.min_explore_tiles, 6))
            )
            explored_enough = (
                len(mem.visited) >= effective_min_tiles
                or mem.turns_spent >= self.max_turns_per_level
                or (mem.stagnant_turns >= (20 if self.all_depths_audit else 40) and len(mem.visited) >= 8 and (bool(mem.down_stairs) or self.all_depths_audit))
                or (not self.all_depths_audit and depth >= 5 and depth < self.target_depth and bool(dangerous_coords) and bool(mem.down_stairs) and len(mem.visited) >= 5)
            )
            # Use Scroll of Deep Descent on mid-levels when explored enough (skipped in --all-depths so no level is skipped!)
            if not self.all_depths_audit and 5 <= depth <= self.target_depth - 2 and explored_enough and not monsters:
                turn_now = int(st.get("turn", 0))
                for item in st.get("inventory", []):
                    idx, _lbl, eq, flags, _qty, _cat, _var, _sp, _slot, name = item
                    cand = f"READ {idx}"
                    if not eq and (flags & ITEM_FLAG_SCROLL) and "deep descent" in name.lower() and self._can_try(cand, turn_now):
                        return cand
            # Don't rush an under-leveled squishy hero deeper before building safe HP/level
            hero_lv_now = int(pstats[2])
            if depth == 1 and max_hp <= 24 and hero_lv_now < 2 and mem.turns_spent < 220 and mem.stagnant_turns < 45:
                explored_enough = False
            elif 2 <= depth <= 6 and max_hp < depth * 12 and hero_lv_now < depth + 1 and mem.turns_spent < 180 and mem.stagnant_turns < 35:
                explored_enough = False
            # Also don't step into danger when standing right next to a dangerous ranged/breathing enemy: step away!
            if depth >= 6 and dangerous_coords and hp_ratio < 0.72 and cur not in mem.down_stairs:
                for kw in ("teleportation", "phase door"):
                    for item in st.get("inventory", []):
                        idx, _lbl, eq, flags, _qty, _cat, _var, _sp, _slot, name = item
                        cand = f"READ {idx}"
                        if not eq and (flags & ITEM_FLAG_SCROLL) and kw in name.lower() and self._can_try(cand, int(st.get("turn", 0))):
                            return cand
            # On target depth (e.g. DL 10): once explored enough (and saved), we're DONE!
            if depth >= self.target_depth and explored_enough:
                if not mem.saved_once:
                    mem.saved_once = True
                    return "SAVE"
                self.target_depth_explored = True
                return None

            # If we've explored enough on DL 1..N-1 and know where down stairs are, descend!
            if depth < self.target_depth and explored_enough:
                if mem.down_stairs and (not self.all_depths_audit or depth < 99):
                    if cur in mem.down_stairs:
                        if (not self.all_depths_audit) and (not mem.saved_once or (self.checkpoint_resume and not mem.saved_on_stairs and hp_ratio >= 0.65)):
                            mem.saved_once = True
                            mem.saved_on_stairs = True
                            return "SAVE"
                        return "GO_DOWN"
                    res = self._bfs_first_step(
                        mem, cur, lambda p: p in mem.down_stairs, avoid_coords=dangerous_halo
                    ) or self._bfs_first_step(
                        mem, cur, lambda p: p in mem.down_stairs, avoid_coords=dangerous_coords
                    )
                    if res and (not self.all_depths_audit or mem.turns_spent < self.max_turns_per_level):
                        return self._step_command(mem, cur, res[0])
                if self.all_depths_audit:
                    return f"WIZ_JUMP {depth + 1}"

        # 8. Walk over to nearby visible floor items (exercises pickup + uncovers stacks;
        # on deeper levels focus on consumables/gold/jewelry so we don't detour into danger for junk)
        pack_count = sum(1 for i in st.get("inventory", []) if not i[2] and not (i[3] & ITEM_FLAG_QUIVER))
        if depth > 0 and pack_count < 18 and hp_ratio >= 0.72:
            max_item_dist = 6 if depth <= 5 else 4
            useful_deep_tvals = {19, 20, 21, 22, 24, 25, 26, 28, 35}
            item_targets = {
                (int(e[1]), int(e[2]))
                for e in floor_items
                if (int(e[1]), int(e[2])) not in mem.failed_pickups
                and (int(e[1]), int(e[2])) not in mem.visited_item_tiles
                and max(abs(int(e[1]) - px), abs(int(e[2]) - py)) <= max_item_dist
                and (depth <= 5 or int(e[5]) in useful_deep_tvals)
            }
            if item_targets:
                res = self._bfs_first_step(
                    mem, cur, lambda p: p in item_targets, avoid_coords=dangerous_halo | monster_coords
                )
                if res:
                    if res[0] == res[1]:
                        mem.visited_item_tiles.add(res[1])
                    return self._step_command(mem, cur, res[0])

        # 9. Detect oscillation or prolonged stagnation and break out via down stairs (or teleport if truly wedged).
        # Never prematurely bounce UP stairs while unexplored frontier still exists!
        oscillating = (
            len(mem.recent_positions) >= 12
            and len(set(mem.recent_positions)) <= 3
        )
        stagnant = mem.stagnant_turns >= 65
        if (oscillating or stagnant) and depth > 0:
            if self.all_depths_audit and depth < self.target_depth:
                return f"WIZ_JUMP {depth + 1}"
            if mem.down_stairs and depth < self.target_depth:
                if cur in mem.down_stairs:
                    return "GO_DOWN"
                res = self._bfs_first_step(mem, cur, lambda p: p in mem.down_stairs, avoid_coords=dangerous_coords)
                if res:
                    return self._step_command(mem, cur, res[0])
            if mem.stagnant_turns >= 75:
                turn_now = int(st.get("turn", 0))
                for item in st.get("inventory", []):
                    idx, _lbl, eq, flags, _qty, _cat, _var, _sp, _slot, name = item
                    cand = f"READ {idx}"
                    if not eq and (flags & ITEM_FLAG_SCROLL) and any(w in name.lower() for w in ("teleportation", "phase door", "deep descent")) and self._can_try(cand, turn_now):
                        return cand
            if mem.stagnant_turns >= 120 and mem.up_stairs:
                if cur in mem.up_stairs:
                    self.levels.pop(depth, None)
                    return "GO_UP"
                res = self._bfs_first_step(mem, cur, lambda p: p in mem.up_stairs, avoid_coords=dangerous_coords)
                if res:
                    return self._step_command(mem, cur, res[0])

        # 10. Frontier exploration: nearest walkable tile adjacent to UNKNOWN terrain
        avoid = monster_coords if depth == 0 else dangerous_halo

        def _is_frontier(p: tuple[int, int]) -> bool:
            if p in mem.visited:
                return False
            t = mem.terrain.get(p, TERRAIN_UNKNOWN)
            if t not in WALKABLE_TERRAINS:
                return False
            return any(
                mem.terrain.get((p[0] + dx, p[1] + dy), TERRAIN_UNKNOWN) == TERRAIN_UNKNOWN
                for dx, dy in DIR_INFO
            )

        res = self._bfs_first_step(mem, cur, _is_frontier, avoid_coords=avoid, allow_doors=True)
        if res:
            return self._step_command(mem, cur, res[0])

        # 11. Any unvisited known walkable tile (e.g., corners of big rooms or town streets)
        res = self._bfs_first_step(
            mem,
            cur,
            lambda p: p not in mem.visited and mem.terrain.get(p) in WALKABLE_TERRAINS,
            avoid_coords=avoid,
            allow_doors=True,
        )
        if res:
            return self._step_command(mem, cur, res[0])

        # 12. Closed doors we haven't opened yet
        res = self._bfs_first_step(
            mem,
            cur,
            lambda p: mem.terrain.get(p) == TERRAIN_DOOR_CLOSED and mem.door_attempts[p] < 24,
            avoid_coords=avoid,
            allow_doors=True,
        )
        if res:
            return self._step_command(mem, cur, res[0])

        # 13. Tunnel through rubble if blocked in
        res = self._bfs_first_step(
            mem,
            cur,
            lambda p: mem.terrain.get(p) == TERRAIN_RUBBLE and mem.rubble_attempts[p] < 30,
            avoid_coords=avoid,
            allow_doors=True,
            allow_rubble=True,
        )
        if res:
            return self._step_command(mem, cur, res[0])

        # 14. Level frontier exhausted -> descend if down stairs are known (or WIZ_JUMP in all-depths audit)!
        if depth < self.target_depth:
            if mem.down_stairs and (not self.all_depths_audit or depth < 99):
                if cur in mem.down_stairs:
                    return "GO_DOWN"
                res = self._bfs_first_step(mem, cur, lambda p: p in mem.down_stairs, avoid_coords=set())
                if res:
                    return self._step_command(mem, cur, res[0])
            if self.all_depths_audit:
                return f"WIZ_JUMP {depth + 1}"

        # 15. If on target depth and frontier exhausted, we're done!
        if depth >= self.target_depth:
            self.target_depth_explored = True
            return None

        # 16. Stuck in an isolated room with no reachable stairs: read Phase Door/Teleport/Deep Descent or bounce up-stairs!
        turn = int(st.get("turn", 0))
        for item in st.get("inventory", []):
            idx, _lbl, eq, flags, _qty, _cat, _var, _sp, _slot, name = item
            cand = f"READ {idx}"
            if not eq and (flags & ITEM_FLAG_SCROLL) and any(w in name.lower() for w in ("teleportation", "phase door", "deep descent")) and self._can_try(cand, turn):
                return cand
        for item in st.get("inventory", []):
            idx, _lbl, eq, flags, _qty, cat, _var, _sp, _slot, name = item
            cand = f"USE {idx}"
            if not eq and cat == 22 and (flags & ITEM_FLAG_USABLE) and "teleport" in name.lower() and "(0 charges)" not in name.lower() and self._can_try(cand, turn):
                return cand

        if mem.up_stairs and depth > 0 and mem.wall_hug_attempts >= 4:
            if cur in mem.up_stairs:
                # Reset this depth's map so regenerated level is freshly mapped
                self.levels.pop(depth, None)
                return "GO_UP"
            res = self._bfs_first_step(mem, cur, lambda p: p in mem.up_stairs, avoid_coords=set())
            if res:
                return self._step_command(mem, cur, res[0])

        # 17. Truly trapped in an isolated pocket: dig through doors/rubble/veins (or granite ONLY with a digger!)
        mem.wall_hug_attempts += 1
        if mem.wall_hug_attempts >= 6:
            has_digger = any(i[2] and int(i[5]) == 6 for i in st.get("inventory", []))
            diggable = (TERRAIN_DOOR_CLOSED, TERRAIN_RUBBLE, TERRAIN_VEIN, TERRAIN_WALL) if has_digger else (TERRAIN_DOOR_CLOSED, TERRAIN_RUBBLE, TERRAIN_VEIN)
            wall_cands = []
            for dx, dy in DIR_INFO:
                nx, ny = px + dx, py + dy
                t = mem.terrain.get((nx, ny), TERRAIN_UNKNOWN)
                if t in diggable:
                    pri = 0 if t == TERRAIN_DOOR_CLOSED else (1 if t == TERRAIN_RUBBLE else (2 if t == TERRAIN_VEIN else 3))
                    dist_center = abs(nx - 66) + abs(ny - 22)
                    wall_cands.append((pri, dist_center, dx, dy))
            if wall_cands:
                wall_cands.sort()
                _pri, _dc, dx, dy = wall_cands[0]
                return DIR_INFO[(dx, dy)][1]  # ALTER (bash/tunnel)
            # If blocked only by a stationary/dangerous monster preventing exit, approach it to force breakthrough!
            if monsters and mem.stagnant_turns >= 80:
                nearest_m = min(monsters, key=lambda m: max(abs(int(m[1]) - px), abs(int(m[2]) - py)))
                mx, my = int(nearest_m[1]), int(nearest_m[2])
                res = self._bfs_first_step(
                    mem, cur, lambda p: max(abs(p[0] - mx), abs(p[1] - my)) <= 1, avoid_coords=set()
                )
                if res:
                    return self._step_command(mem, cur, res[0])

        # Passive secret-door search fallback: step near walls
        for dx, dy in DIR_INFO:
            cand = (px + dx, py + dy)
            if mem.terrain.get(cand) in WALKABLE_TERRAINS and cand not in monster_coords:
                if cand != (mem.recent_positions[-2] if len(mem.recent_positions) >= 2 else None):
                    return self._step_command(mem, cur, cand)
        return "WAIT"

    def run(self) -> dict[str, Any]:
        t_start = time.monotonic()
        st = self.client.recv_state()
        self.cur_state = st
        self._audit_state(st)

        if st.get("birth"):
            st = self._do_birth(st)

        last_depth = int(st.get("depth", 0))
        last_game_turn = int(st.get("turn", 0))
        zero_turn_streak = 0
        while self.total_commands < self.max_total_commands:
            if st.get("birth"):
                st = self._do_birth(st, suffix=f"_{self.deaths_count + 1}")
                last_depth = int(st.get("depth", 0))
                last_game_turn = int(st.get("turn", 0))
                zero_turn_streak = 0
                continue

            depth = int(st["depth"])
            pstats = st["player_stats"]
            is_dead = bool(pstats[6])

            if is_dead:
                self.deaths_count += 1
                msgs = [m[1] for m in st.get("messages", [])]
                death_rec = {
                    "death_number": self.deaths_count,
                    "depth": depth,
                    "turn": int(st["turn"]),
                    "level": int(pstats[2]),
                    "messages": msgs[-4:],
                }
                self.gameplay.deaths.append(death_rec)
                self._log(f"[BOT] Died #{self.deaths_count} on DL{depth} turn={st['turn']}: {msgs[-2:]}")

                if self.deaths_count > self.max_deaths:
                    self.gameplay._add_finding(
                        key="GAME:bot_exceeded_max_deaths",
                        severity="MEDIUM",
                        domain="GAMEPLAY",
                        code="PLAYTEST_MAX_DEATHS_REACHED",
                        title=f"Playtest bot exceeded max deaths ({self.max_deaths}) at DL{depth}",
                        details=f"Latest death messages: {msgs[-3:]}",
                        depth=depth,
                        turn=int(st["turn"]),
                    )
                    break

                # Exercise post-death recovery: if --checkpoint-resume is enabled and we have a clean
                # Angband SAVE checkpoint, restore the real savefile and LOAD it to continue deep exploration!
                self._archive_levels()
                loaded_ckpt = False
                if self.checkpoint_resume and self.save_dir is not None and self.checkpoints:
                    for ck_depth in sorted(self.checkpoints.keys(), reverse=True):
                        ck_hero, ck_files, ck_retries = self.checkpoints[ck_depth]
                        # If we just died on the same floor we saved on, prefer the checkpoint 1 floor above
                        # (standing on STAIRS_DOWN) so descending generates a fresh dungeon layout!
                        if ck_depth == depth and (ck_depth - 1) in self.checkpoints:
                            self.checkpoints.pop(ck_depth, None)
                            continue
                        if ck_retries >= 3:
                            self.checkpoints.pop(ck_depth, None)
                            continue
                        self.checkpoints[ck_depth] = (ck_hero, ck_files, ck_retries + 1)
                        self.save_dir.mkdir(parents=True, exist_ok=True)
                        for fname, raw_bytes in ck_files.items():
                            (self.save_dir / fname).write_bytes(raw_bytes)
                        self._log(
                            f"[BOT] Reloading real Angband SAVE checkpoint '{ck_hero}' at DL{ck_depth} "
                            f"(retry #{ck_retries + 1}) via LOAD"
                        )
                        st = self._send(f"LOAD {ck_hero}")
                        if not st.get("birth") and not bool(st["player_stats"][6]):
                            # Advance 1..3 safe turns after reload so descending rolls a fresh dungeon layout
                            for _ in range(min(4, ck_retries + 1)):
                                if st.get("birth") or bool(st["player_stats"][6]):
                                    break
                                if any(e[3] == ENTITY_MONSTER for e in st.get("entities", [])):
                                    break
                                st = self._send("WAIT")
                            self.levels.clear()
                            last_depth = int(st.get("depth", 0))
                            last_game_turn = int(st.get("turn", 0))
                            zero_turn_streak = 0
                            # Mark current depth already saved so reloading doesn't overwrite our clean checkpoint
                            mem_ck = self._get_level_mem(last_depth, last_game_turn)
                            mem_ck.saved_once = True
                            mem_ck.saved_on_stairs = True
                            loaded_ckpt = True
                        break
                if loaded_ckpt:
                    continue

                st = self._send("NEW_CHAR")
                self.levels.clear()
                self.checkpoints.clear()
                self.bought_items_in_town = 0
                self.max_depth_this_life = 0
                self.recalls_done = 0
                continue

            if depth > self.max_depth_this_life:
                self.max_depth_this_life = depth

            if depth != last_depth:
                self._log(
                    f"[BOT] Depth transition DL{last_depth} -> DL{depth} "
                    f"(turn={st['turn']}, Lv={pstats[2]}, HP={pstats[0]}/{pstats[1]}, Gold={pstats[3]})"
                )
                # Fresh Angband level is generated whenever you change depth
                self.levels.pop(depth, None)
                if depth == 0 and last_depth > 0:
                    self.bought_items_in_town = 0
                last_depth = depth

            mem = self._update_memory(st)
            mem.turns_spent += 1

            cur_game_turn = int(st.get("turn", 0))
            if cur_game_turn == last_game_turn and depth == last_depth:
                zero_turn_streak += 1
            else:
                zero_turn_streak = 0
                last_game_turn = cur_game_turn

            cmd = self._choose_action(st, mem)
            if cmd is not None and zero_turn_streak >= 10:
                px_now, py_now = int(st["player"][0]), int(st["player"][1])
                fallback_cmd = "WAIT"
                if mem.terrain.get((px_now, py_now)) == TERRAIN_SHOP or cmd == "WAIT":
                    for dx, dy in DIR_INFO:
                        adj = (px_now + dx, py_now + dy)
                        if mem.terrain.get(adj) in WALKABLE_TERRAINS and mem.terrain.get(adj) != TERRAIN_SHOP:
                            fallback_cmd = DIR_INFO[(dx, dy)][0]
                            break
                self._log(
                    f"[BOT] Breaking 0-turn spin at DL{depth} T{cur_game_turn} "
                    f"(recent={list(self.cmd_history)[-6:]}) -> {fallback_cmd}"
                )
                cmd = fallback_cmd
                zero_turn_streak = 0
            if cmd is None:
                self._log(
                    f"[BOT] Target depth DL{self.target_depth} thoroughly explored "
                    f"({len(mem.visited)} tiles visited on DL{depth}). Playtest complete!"
                )
                break

            prev_depth_before = depth
            try:
                st = self._send(cmd)
            except (TimeoutError, socket.timeout, EOFError) as exc:
                self.gameplay._add_finding(
                    key=f"PROTO:host_hang_or_eof:{cmd.split()[0]}",
                    severity="CRITICAL",
                    domain="PROTOCOL",
                    code="HOST_TIMEOUT_OR_DISCONNECT",
                    title=f"Angband host hung or disconnected on command '{cmd}' ({type(exc).__name__})",
                    details=(
                        f"Command '{cmd}' at DL{depth} turn={st.get('turn')} failed with {exc}. "
                        f"Likely a blocking Angband terminal prompt (e.g. get_check/get_item/more) or host crash. "
                        f"Recent commands: {' -> '.join(list(self.cmd_history)[-8:])}"
                    ),
                    depth=depth,
                    turn=int(st.get("turn", 0)),
                    example=f"{cmd} (HP={st['player_stats'][0]}/{st['player_stats'][1]}, msgs={[m[1] for m in st.get('messages', [])][-2:]})",
                )
                self._log(f"[BOT] CRITICAL: {type(exc).__name__} on '{cmd}'! Recent: {list(self.cmd_history)[-6:]}")
                break

            # Snapshot the freshly written real Angband savefile after clean SAVE commands
            if (
                cmd == "SAVE"
                and self.checkpoint_resume
                and self.save_dir is not None
                and not st.get("birth")
                and not bool(st["player_stats"][6])
            ):
                cur_d = int(st.get("depth", 0))
                cur_hp = int(st["player_stats"][0])
                cur_mhp = max(1, int(st["player_stats"][1]))
                cur_hero = str(st["player_meta"][3])
                if cur_d >= 1 and cur_hp >= int(cur_mhp * 0.60) and cur_hero:
                    files = {
                        p.name: p.read_bytes()
                        for p in self.save_dir.iterdir()
                        if p.is_file()
                    }
                    if files:
                        prev_retries = self.checkpoints[cur_d][2] if cur_d in self.checkpoints else 0
                        self.checkpoints[cur_d] = (cur_hero, files, prev_retries)

            # Verify GO_DOWN actually descended when standing on STAIRS_DOWN
            if cmd == "GO_DOWN" and int(st.get("depth", 0)) == prev_depth_before and not bool(st["player_stats"][6]):
                self.gameplay._add_finding(
                    key=f"GAME:go_down_failed:dl{prev_depth_before}",
                    severity="HIGH",
                    domain="GAMEPLAY",
                    code="STAIRS_GO_DOWN_FAILED",
                    title=f"GO_DOWN on STAIRS_DOWN did not descend from DL{prev_depth_before}",
                    details=f"Messages: {[m[1] for m in st.get('messages', [])]}",
                    depth=prev_depth_before,
                    turn=int(st.get("turn", 0)),
                )

            # Log periodic progress
            if self.total_commands % 150 == 0:
                self._log(
                    f"[BOT] cmds={self.total_commands} DL={st['depth']} turn={st['turn']} "
                    f"Lv={st['player_stats'][2]} HP={st['player_stats'][0]}/{st['player_stats'][1]} "
                    f"visited={len(mem.visited)} creatures={len(self.visual.creatures_seen)} "
                    f"items={len(self.visual.items_seen)}"
                )

        # Final save on exit if alive
        if self.cur_state and not self.cur_state.get("birth") and not bool(self.cur_state["player_stats"][6]):
            try:
                self._send("SAVE")
            except Exception:
                pass

        self._archive_levels()
        self.levels.clear()
        elapsed_sec = time.monotonic() - t_start
        return {
            "completed_target_depth": self.max_depth_reached >= self.target_depth,
            "target_depth_explored": self.target_depth_explored,
            "target_depth": self.target_depth,
            "max_depth_reached": self.max_depth_reached,
            "total_commands": self.total_commands,
            "elapsed_seconds": round(elapsed_sec, 2),
            "deaths": self.deaths_count,
            "kills": self.gameplay.kills,
            "saves_confirmed": self.gameplay.saves_ok,
            "shops_visited": len(self.gameplay.shops_visited),
            "final_player": {
                "name": self.cur_state["player_meta"][3] if self.cur_state and not self.cur_state.get("birth") else "",
                "race": self.cur_state["player_meta"][4] if self.cur_state and not self.cur_state.get("birth") else "",
                "class": self.cur_state["player_meta"][5] if self.cur_state and not self.cur_state.get("birth") else "",
                "depth": int(self.cur_state["depth"]) if self.cur_state else 0,
                "turn": int(self.cur_state["turn"]) if self.cur_state else 0,
                "level": int(self.cur_state["player_stats"][2]) if self.cur_state and not self.cur_state.get("birth") else 0,
                "hp": f"{self.cur_state['player_stats'][0]}/{self.cur_state['player_stats'][1]}" if self.cur_state and not self.cur_state.get("birth") else "",
                "gold": int(self.cur_state["player_stats"][3]) if self.cur_state and not self.cur_state.get("birth") else 0,
            },
            "levels": [self.archived_levels[d] for d in sorted(self.archived_levels)],
        }


def audit_gamedata_early_levels(
    angband_cwd: Optional[pathlib.Path],
    visual: VisualCatalogAuditor,
    max_depth: int,
) -> dict[str, Any]:
    """Cross-check ALL Angband 4.2.6 monsters & objects with depth <= max_depth so
    zero DL 0..N default-graphics fallbacks slip past RNG."""
    out: dict[str, Any] = {
        "available": False,
        "max_depth": max_depth,
        "monsters_checked": 0,
        "monster_default_fallbacks": [],
        "monster_keyword_collisions": [],
        "objects_checked": 0,
        "object_default_fallbacks": [],
    }
    if angband_cwd is None:
        return out
    mon_file = angband_cwd / "lib" / "gamedata" / "monster.txt"
    obj_file = angband_cwd / "lib" / "gamedata" / "object.txt"
    if not mon_file.is_file():
        return out
    out["available"] = True

    cur_name: Optional[str] = None
    cur_depth: Optional[int] = None
    monsters: list[tuple[int, str]] = []
    for line in mon_file.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("name:"):
            if cur_name is not None and cur_depth is not None:
                monsters.append((cur_depth, cur_name))
            cur_name = line.split(":", 1)[1].strip()
            cur_depth = None
        elif line.startswith("depth:"):
            try:
                cur_depth = int(line.split(":", 1)[1].strip())
            except ValueError:
                cur_depth = None
    if cur_name is not None and cur_depth is not None:
        monsters.append((cur_depth, cur_name))

    human_roles = {"kaykit_rogue", "kaykit_rogue_hooded", "kaykit_mage", "kaykit_knight", "kaykit_barbarian"}
    for d, name in sorted(monsters):
        if d > max_depth:
            continue
        out["monsters_checked"] += 1
        rule, is_def, all_m = visual.resolve_creature(name)
        if is_def:
            out["monster_default_fallbacks"].append(
                {
                    "depth": d,
                    "name": name,
                    "fallback": f"Default_{visual.default_creature_id}",
                    "encountered_live": name in visual.creatures_seen,
                }
            )
        elif rule is not None and len(all_m) > 1 and rule.entry_id in human_roles:
            non_h = [m for m in all_m[1:] if m.entry_id not in human_roles]
            if non_h:
                out["monster_keyword_collisions"].append(
                    {
                        "depth": d,
                        "name": name,
                        "matched": f"{rule.entry_id} ('{rule.keyword}')",
                        "expected": f"{non_h[0].entry_id} ('{non_h[0].keyword}')",
                        "encountered_live": name in visual.creatures_seen,
                    }
                )

    if obj_file.is_file():
        tval_by_str = {
            "chest": 1, "shot": 2, "arrow": 3, "bolt": 4, "bow": 5, "digger": 6,
            "hafted": 7, "polearm": 8, "sword": 9, "boots": 10, "gloves": 11, "helm": 12,
            "crown": 13, "shield": 14, "cloak": 15, "soft armor": 16, "hard armor": 17,
            "dragon armor": 18, "light": 19, "amulet": 20, "ring": 21, "staff": 22,
            "wand": 23, "rod": 24, "scroll": 25, "potion": 26, "flask": 27, "food": 28,
            "mushroom": 29, "magic book": 30, "prayer book": 31, "nature book": 32,
            "shadow book": 33, "other book": 34, "gold": 35,
        }
        cur_o: dict[str, Any] = {}
        objs: list[dict[str, Any]] = []
        for line in obj_file.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("name:"):
                if cur_o.get("name"):
                    objs.append(cur_o)
                cur_o = {
                    "name": line.split(":", 1)[1].strip().replace("& ", "").replace("~", ""),
                    "tval": 0,
                    "depth": 999,
                }
            elif line.startswith("type:"):
                cur_o["tval"] = tval_by_str.get(line.split(":", 1)[1].strip(), 0)
            elif line.startswith("alloc:"):
                parts = line.split(":")
                if len(parts) >= 3:
                    try:
                        mn = int(parts[2].split(" to ")[0].strip())
                        cur_o["depth"] = min(cur_o["depth"], mn)
                    except ValueError:
                        pass
        if cur_o.get("name"):
            objs.append(cur_o)
        for o in objs:
            if o["depth"] > max_depth and o["tval"] != 35:
                continue
            out["objects_checked"] += 1
            rule, _tier = visual.resolve_item(o["name"], o["tval"], 0)
            if rule is None:
                out["object_default_fallbacks"].append(
                    {
                        "depth": o["depth"],
                        "name": o["name"],
                        "tval": TVAL_NAMES.get(o["tval"], str(o["tval"])),
                        "fallback": f"Default_Loot({visual.default_item_id})",
                    }
                )
    return out


# ---------------------------------------------------------------------------
# Report Generation (Markdown + JSON)
# ---------------------------------------------------------------------------

def build_report_data(
    run_summary: dict[str, Any],
    visual: VisualCatalogAuditor,
    gameplay: GameplayAuditor,
    findings: dict[str, AuditFinding],
    raw_asset_stats: dict[str, int],
    unreal_info: dict[str, Any],
    gamedata_audit: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    sorted_findings = sorted(
        findings.values(),
        key=lambda f: (SEVERITY_ORDER.get(f.severity, 99), f.domain, -f.occurrences, f.title),
    )
    lat = gameplay.latencies_ms
    lat_sorted = sorted(lat)
    p95 = lat_sorted[int(len(lat_sorted) * 0.95)] if lat_sorted else 0.0
    lat_summary = {
        "count": len(lat),
        "avg_ms": round(sum(lat) / len(lat), 2) if lat else 0.0,
        "p95_ms": round(p95, 2),
        "max_ms": round(max(lat), 2) if lat else 0.0,
    }
    sev_counts = collections.Counter(f.severity for f in sorted_findings)
    dom_counts = collections.Counter(f.domain for f in sorted_findings)

    creatures_out = [
        {
            "name": c["name"],
            "kind_id": c["kind_id"],
            "resolved_mesh": c["resolved_mesh"],
            "matched_keyword": c["matched_keyword"],
            "is_default": c["is_default"],
            "is_hyperreal": c.get("is_hyperreal", False),
            "depths": sorted(c["depths"]),
            "sightings": c["count"],
        }
        for c in sorted(visual.creatures_seen.values(), key=lambda x: (not x["is_default"], x["name"].lower()))
    ]
    items_out = [
        {
            "name": it["sample_name"],
            "tval": it["tval"],
            "tval_name": it["tval_name"],
            "sval": it["sval"],
            "resolved_mesh": it["resolved_mesh"],
            "match_tier": it["match_tier"],
            "is_default": it["is_default"],
            "sources": sorted(it["sources"]),
            "depths": sorted(it["depths"]),
            "sightings": it["count"],
        }
        for it in sorted(visual.items_seen.values(), key=lambda x: (not x["is_default"], x["tval"], x["sample_name"].lower()))
    ]

    return {
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "run_summary": run_summary,
        "latency": lat_summary,
        "command_counts": dict(gameplay.command_counts.most_common()),
        "deaths": gameplay.deaths,
        "raw_assets": raw_asset_stats,
        "unreal_runtime": unreal_info,
        "gamedata_audit": gamedata_audit or {"available": False},
        "finding_counts": {
            "total": len(sorted_findings),
            "by_severity": dict(sev_counts),
            "by_domain": dict(dom_counts),
        },
        "findings": [f.to_dict() for f in sorted_findings],
        "coverage": {
            "unique_creatures": len(creatures_out),
            "default_creatures": sum(1 for c in creatures_out if c["is_default"]),
            "unique_items": len(items_out),
            "default_items": sum(1 for it in items_out if it["is_default"]),
            "viewmodels": visual.viewmodels_seen,
            "creatures": creatures_out,
            "items": items_out,
        },
    }


def render_markdown_report(report: dict[str, Any]) -> str:
    rs = report["run_summary"]
    fc = report["finding_counts"]
    cov = report["coverage"]
    lat = report["latency"]
    fp = rs["final_player"]

    lines: list[str] = []
    lines.append("# Angband: First Person — Automated Playtest & Graphics Anomaly Report")
    lines.append("")
    lines.append(f"- **Generated (UTC):** `{report['generated_at']}`")
    if rs.get("runs_completed", 1) > 1:
        heroes_desc = ", ".join(
            f"`{r['final_player']['name']}` ({r['final_player']['race']} {r['final_player']['class']}, DL{r['max_depth_reached']}, Lv{r['final_player']['level']})"
            for r in rs.get("per_run", [])
            if r.get("final_player")
        )
        lines.append(f"- **Playthrough Runs ({rs['runs_completed']}):** {heroes_desc}")
    else:
        lines.append(
            f"- **Hero:** `{fp['name']}` ({fp['race']} {fp['class']}), Final Level `{fp['level']}`, "
            f"HP `{fp['hp']}`, Gold `{fp['gold']}`"
        )
    lines.append(
        f"- **Depths Reached:** `DL 0` -> **`DL {rs['max_depth_reached']}`** "
        f"(Target: `DL {rs['target_depth']}`, Explored Target Depth: `{rs['target_depth_explored']}`)"
    )
    lines.append(
        f"- **Run Stats:** `{rs['total_commands']}` commands in `{rs['elapsed_seconds']}s` | "
        f"`{rs['kills']}` monsters slain | `{rs['deaths']}` deaths | "
        f"`{rs['shops_visited']}` town shops visited | `{rs['saves_confirmed']}` saves verified"
    )
    lines.append(
        f"- **Host Latency:** avg `{lat['avg_ms']} ms`, p95 `{lat['p95_ms']} ms`, max `{lat['max_ms']} ms`"
    )
    raw_a = report.get("raw_assets", {})
    if raw_a.get("hyperreal_checked", 0) > 0:
        lines.append(
            f"- **Hyper-Real 2K GLBs:** `{raw_a['hyperreal_ok']}/{raw_a['hyperreal_checked']}` valid "
            f"(`{raw_a.get('hyperreal_textured', 0)}` PBR-textured, "
            f"`{raw_a.get('hyperreal_rigged', 0)}` skeletal-rigged, "
            f"`{raw_a.get('hyperreal_5anim_ok', 0)}` with all 5 anim clips)"
        )
    lines.append(
        f"- **Visual Coverage:** `{cov['unique_creatures']}` unique creatures "
        f"(`{cov['default_creatures']}` default-graphics fallbacks), "
        f"`{cov['unique_items']}` unique item kinds/stacks "
        f"(`{cov['default_items']}` default-graphics fallbacks)"
    )
    sev_str = ", ".join(
        f"{s}: **{fc['by_severity'].get(s, 0)}**" for s in ("CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO")
        if fc["by_severity"].get(s, 0) > 0
    )
    lines.append(f"- **Total Unique Findings:** **{fc['total']}** ({sev_str or 'None'})")
    lines.append("")

    # Per-level progression table
    lines.append("## 1. Level-by-Level Playthrough Summary")
    lines.append("")
    lines.append("| Depth | Turns | Tiles Visited | Known Tiles | Down Stairs | Monsters Seen | Items Seen | Hero Lv | End HP | Gold |")
    lines.append("|------:|------:|--------------:|------------:|------------:|--------------:|-----------:|--------:|-------:|-----:|")
    for lv in rs["levels"]:
        d_label = "DL 0 (Town)" if lv["depth"] == 0 else f"DL {lv['depth']} ({lv['depth']*50}ft)"
        lines.append(
            f"| {d_label} | {lv['turns_spent']} | {lv['tiles_visited']} | {lv['known_tiles']} | "
            f"{lv['down_stairs_found']} | {lv['unique_monsters']} | {lv['unique_items']} | "
            f"{lv['player_level_end']} | {lv['player_hp_end']} | {lv['player_gold_end']} |"
        )
    lines.append("")

    # Graphics & Default-Asset Anomalies
    gfx_findings = [f for f in report["findings"] if f["domain"] in ("GRAPHICS", "ASSET_INTEGRITY", "UNREAL_LOG")]
    lines.append(f"## 2. Graphics Anomalies & Default-Graphics Findings ({len(gfx_findings)})")
    lines.append("")
    if not gfx_findings:
        lines.append("No graphics anomalies or default-graphics fallbacks detected.")
        lines.append("")
    else:
        for sev in ("CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"):
            group = [f for f in gfx_findings if f["severity"] == sev]
            if not group:
                continue
            lines.append(f"### {sev} ({len(group)})")
            lines.append("")
            for f in group:
                depths_s = ", ".join(f"DL{d}" for d in f["depths"])
                ex_s = f" Examples: `{'; '.join(f['examples'][:3])}`." if f["examples"] else ""
                lines.append(
                    f"- **[{f['code']}] {f['title']}** *(seen {f['occurrences']}x across {depths_s})* — "
                    f"{f['details']}{ex_s}"
                )
            lines.append("")

    # Gameplay & Protocol Issues
    gp_findings = [f for f in report["findings"] if f["domain"] in ("GAMEPLAY", "PROTOCOL")]
    lines.append(f"## 3. Gameplay, Protocol & Stability Issues ({len(gp_findings)})")
    lines.append("")
    if not gp_findings:
        lines.append("No gameplay, protocol, or state-invariant issues detected across the run.")
        lines.append("")
    else:
        for f in gp_findings:
            depths_s = ", ".join(f"DL{d}" for d in f["depths"])
            ex_s = f" Examples: `{'; '.join(f['examples'][:3])}`." if f["examples"] else ""
            lines.append(
                f"- **[{f['severity']} / {f['code']}] {f['title']}** *(seen {f['occurrences']}x across {depths_s})* — "
                f"{f['details']}{ex_s}"
            )
        lines.append("")

    # Creature visual resolution table
    lines.append(f"## 4. Encountered Creatures Visual Resolution ({len(cov['creatures'])})")
    lines.append("")
    lines.append("| Monster | Kind ID | Depths | Resolved Mesh | Matched Keyword | Status |")
    lines.append("|---------|--------:|--------|---------------|-----------------|--------|")
    for c in cov["creatures"]:
        if c["is_default"]:
            status = "**DEFAULT FALLBACK**"
        elif c.get("is_hyperreal"):
            status = "Hyper-Real 2K"
        else:
            status = "OK"
        depths_s = ",".join(f"DL{d}" for d in c["depths"])
        lines.append(
            f"| {c['name']} | {c['kind_id']} | {depths_s} | `{c['resolved_mesh']}` | `{c['matched_keyword']}` | {status} |"
        )
    lines.append("")

    # Item visual resolution summary (default fallbacks first, plus compact table)
    default_items = [it for it in cov["items"] if it["is_default"]]
    lines.append(f"## 5. Encountered Items Visual Resolution ({len(cov['items'])} unique, {len(default_items)} default fallbacks)")
    lines.append("")
    if default_items:
        lines.append("### Default-Graphics Item Fallbacks")
        lines.append("")
        lines.append("| Item | TVAL | SVAL | Seen In | Depths | Resolved Visual |")
        lines.append("|------|------|-----:|---------|--------|-----------------|")
        for it in default_items:
            lines.append(
                f"| {it['name']} | `{it['tval_name']} ({it['tval']})` | {it['sval']} | "
                f"{','.join(it['sources'])} | {','.join(f'DL{d}' for d in it['depths'])} | `{it['resolved_mesh']}` |"
            )
        lines.append("")

    # Category summary
    by_tval: dict[str, dict[str, Any]] = {}
    for it in cov["items"]:
        k = f"{it['tval_name']} ({it['tval']})"
        slot = by_tval.setdefault(k, {"meshes": set(), "count": 0, "defaults": 0, "sample": it["name"]})
        slot["meshes"].add(it["resolved_mesh"])
        slot["count"] += 1
        if it["is_default"]:
            slot["defaults"] += 1
    lines.append("### Item Visual Coverage by Angband Category (TVAL)")
    lines.append("")
    lines.append("| Angband Category | Unique Items | Default Fallbacks | Resolved Meshes | Sample Item |")
    lines.append("|------------------|-------------:|------------------:|-----------------|-------------|")
    for tval_key, info in sorted(by_tval.items()):
        meshes_s = ", ".join(f"`{m}`" for m in sorted(info["meshes"]))
        lines.append(
            f"| `{tval_key}` | {info['count']} | {info['defaults']} | {meshes_s} | {info['sample']} |"
        )
    lines.append("")

    # Viewmodel coverage
    lines.append("## 6. First-Person ViewModel Coverage")
    lines.append("")
    if cov["viewmodels"]:
        lines.append("| ViewModel Archetype | Sightings | Sample Items |")
        lines.append("|---------------------|----------:|--------------|")
        for vm, info in sorted(cov["viewmodels"].items()):
            lines.append(f"| `{vm}` | {info['count']} | {', '.join(info['examples'][:3])} |")
    else:
        lines.append("No weapon or light viewmodels encountered.")
    lines.append("")

    # Static DL 0..N Angband gamedata cross-check (catches any unspawned RNG monsters/items)
    gd = report.get("gamedata_audit") or {}
    if gd.get("available"):
        lines.append(f"## 7. Full Angband 4.2.6 DL 0–{gd['max_depth']} Gamedata Visual Cross-Check")
        lines.append("")
        lines.append(
            f"Audited all `{gd['monsters_checked']}` monsters and `{gd['objects_checked']}` objects defined for "
            f"`DL 0..{gd['max_depth']}` in Angband 4.2.6 `lib/gamedata/` (including species that did not spawn in this RNG seed):"
        )
        lines.append("")
        m_defs = gd.get("monster_default_fallbacks", [])
        m_cols = gd.get("monster_keyword_collisions", [])
        o_defs = gd.get("object_default_fallbacks", [])
        if m_defs:
            lines.append(f"- **Default-Graphics Monster Fallbacks ({len(m_defs)}):**")
            for row in m_defs:
                seen_s = "encountered live" if row["encountered_live"] else "not spawned in this seed"
                lines.append(f"  - `DL{row['depth']}` **{row['name']}** -> `{row['fallback']}` *({seen_s})*")
        else:
            lines.append("- **Default-Graphics Monster Fallbacks:** None (0)")
        if m_cols:
            lines.append(f"- **Monster Keyword-Order Collisions ({len(m_cols)}):**")
            for row in m_cols:
                seen_s = "encountered live" if row["encountered_live"] else "not spawned in this seed"
                lines.append(
                    f"  - `DL{row['depth']}` **{row['name']}** -> matched `{row['matched']}` instead of `{row['expected']}` *({seen_s})*"
                )
        if o_defs:
            lines.append(f"- **Default-Graphics Object Fallbacks ({len(o_defs)}):**")
            for row in o_defs:
                lines.append(f"  - `DL{row['depth']}` **{row['name']}** (`{row['tval']}`) -> `{row['fallback']}`")
        else:
            lines.append("- **Default-Graphics Object Fallbacks:** None (0)")
        lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(
        description="Autonomous Angband: First Person playtest & graphics-anomaly audit agent."
    )
    parser.add_argument("--target-depth", type=int, default=6, help="Minimum dungeon level to reach & explore (default: 6)")
    parser.add_argument("--min-explore-tiles", type=int, default=75, help="Minimum tiles to explore per dungeon level (default: 75)")
    parser.add_argument("--max-turns-per-level", type=int, default=550, help="Max commands per level before descending (default: 550)")
    parser.add_argument("--max-commands", type=int, default=4500, help="Hard cap on total commands (default: 4500)")
    parser.add_argument("--max-deaths", type=int, default=3, help="Max death recoveries before stopping (default: 3)")
    parser.add_argument("--checkpoint-resume", action="store_true", help="Reload latest clean Angband SAVE checkpoint via LOAD on death for deep-level endurance audits")
    parser.add_argument("--all-depths", action="store_true", help="Single-run full-dungeon sweep visiting every level DL 0 through DL 100 using opt-in wizard audit commands")
    parser.add_argument("--runs", type=int, default=1, help="Number of full playthrough runs to aggregate (default: 1; >1 cycles Warrior/Ranger/Mage unless --race/--class specified)")
    parser.add_argument("--race", default=None, help="Hero race name (default: Dwarf for single run, or class-matched preset for --runs > 1)")
    parser.add_argument("--class", dest="hero_class", default=None, help="Hero class name (default: Warrior for single run, or Warrior/Ranger/Mage preset for --runs > 1)")
    parser.add_argument("--hero-name", default="TestBot", help="Hero name (default: TestBot)")
    parser.add_argument("--host", default="127.0.0.1", help="ABFP host address (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=47652, help="ABFP host port (default: 47652)")
    parser.add_argument("--attach", action="store_true", help="Attach to an already-running Angband host instead of launching one")
    parser.add_argument("--angband-bin", default=None, help="Path to patched angband binary")
    parser.add_argument("--angband-cwd", default=None, help="Working directory containing Angband ./lib")
    parser.add_argument("--auto-build", action="store_true", help="Auto-build standalone -mtest Angband 4.2.6 binary in a cache dir if no binary is found")
    parser.add_argument("--build-cache", default="/tmp/abfp-playtest-build", help="Cache directory for --auto-build")
    parser.add_argument("--unreal-project", default=None, help="Optional path to Unreal project (e.g. 'client 5.8') to cross-check Content & Saved/Logs")
    parser.add_argument("--unreal-log", default=None, help="Optional path to Unreal Saved/Logs/AngbandFirstPerson.log")
    parser.add_argument("--report-md", default="reports/playtest-report.md", help="Output Markdown report path")
    parser.add_argument("--report-json", default="reports/playtest-report.json", help="Output JSON report path")
    parser.add_argument("--verbose", action="store_true", help="Print live progress updates")
    args = parser.parse_args()
    if args.all_depths:
        if args.target_depth == 6:
            args.target_depth = 100
        if args.min_explore_tiles == 75:
            args.min_explore_tiles = 30
        if args.max_turns_per_level == 550:
            args.max_turns_per_level = 85
        if args.max_commands == 4500:
            args.max_commands = 14000

    repo_root = pathlib.Path(__file__).resolve().parent.parent
    findings: dict[str, AuditFinding] = {}
    visual = VisualCatalogAuditor(repo_root, findings)
    gameplay = GameplayAuditor(findings)

    raw_stats = visual.audit_raw_assets_integrity()

    # Resolve Angband binary once when not attaching
    ang_bin: Optional[pathlib.Path] = pathlib.Path(args.angband_bin) if args.angband_bin else None
    ang_cwd: Optional[pathlib.Path] = pathlib.Path(args.angband_cwd) if args.angband_cwd else None
    use_test_fe = True
    if not args.attach:
        if ang_bin is None:
            cached_test = pathlib.Path(args.build_cache) / "angband-test"
            cached_alt = pathlib.Path(args.build_cache) / "angband-bin"
            repo_gcu = repo_root / "build-angband" / "game" / "angband"
            if cached_test.is_file():
                ang_bin = cached_test
                ang_cwd = pathlib.Path(args.build_cache) / "engine" / "upstream" / "angband"
                use_test_fe = True
            elif cached_alt.is_file():
                ang_bin = cached_alt
                ang_cwd = pathlib.Path(args.build_cache) / "engine" / "upstream" / "angband"
                use_test_fe = True
            elif repo_gcu.is_file():
                ang_bin = repo_gcu
                ang_cwd = repo_root / "engine" / "upstream" / "angband"
                use_test_fe = False
            elif args.auto_build:
                print(f"[AGENT] Building standalone patched Angband 4.2.6 host in {args.build_cache}...", flush=True)
                ang_bin, ang_cwd = build_headless_test_binary(repo_root, pathlib.Path(args.build_cache))
                use_test_fe = True
            else:
                raise SystemExit(
                    "No patched Angband binary found. Pass --angband-bin <path>, --auto-build, "
                    "or --attach to connect to a running host."
                )
        else:
            if ang_cwd is None:
                for cand in (
                    ang_bin.parent.parent / "engine" / "upstream" / "angband",
                    ang_bin.parent / "engine" / "upstream" / "angband",
                    repo_root / "engine" / "upstream" / "angband",
                    ang_bin.parent,
                ):
                    if (cand / "lib").is_dir():
                        ang_cwd = cand
                        break
            use_test_fe = "gcu" not in ang_bin.parent.name and ang_bin.name != "angband"
        assert ang_bin is not None and ang_cwd is not None

    presets = [
        ("Dwarf", "Warrior"),
        ("Elf", "Ranger"),
        ("Dwarf", "Priest"),
        ("Half-Troll", "Paladin"),
        ("High-Elf", "Mage"),
    ]
    num_runs = 1 if args.attach else max(1, args.runs)
    per_run_summaries: list[dict[str, Any]] = []
    agg_levels: dict[int, dict[str, Any]] = {}

    for run_idx in range(num_runs):
        preset_race, preset_class = presets[run_idx % len(presets)]
        race_name = args.race or preset_race
        class_name = args.hero_class or preset_class
        hero_name = args.hero_name if num_runs == 1 else f"{args.hero_name}{run_idx + 1}"

        proc: Optional[subprocess.Popen[bytes]] = None
        pty_master: Optional[int] = None
        temp_user_dir: Optional[pathlib.Path] = None

        try:
            if not args.attach:
                assert ang_bin is not None and ang_cwd is not None
                temp_user_dir = pathlib.Path(tempfile.mkdtemp(prefix=f"abfp_playtest_r{run_idx + 1}_"))
                if args.verbose:
                    print(
                        f"\n[AGENT] === Run {run_idx + 1}/{num_runs}: {hero_name} ({race_name} {class_name}) ===",
                        flush=True,
                    )
                proc, pty_master = launch_angband_host(
                    ang_bin, ang_cwd, temp_user_dir, use_test_fe,
                    enable_wizard_audit=args.all_depths,
                )

            gameplay.prev_depth = None
            gameplay.prev_turn = None
            gameplay.player_blind = False
            client = ABFPClient(args.host, args.port)
            client.connect(proc=proc)
            try:
                bot = PlaytestBot(
                    client=client,
                    visual_auditor=visual,
                    gameplay_auditor=gameplay,
                    target_depth=args.target_depth,
                    min_explore_tiles=args.min_explore_tiles,
                    max_turns_per_level=args.max_turns_per_level,
                    max_total_commands=args.max_commands,
                    max_deaths=args.max_deaths,
                    preferred_race=race_name,
                    preferred_class=class_name,
                    hero_name=hero_name,
                    verbose=args.verbose,
                    host_proc=proc,
                    use_test_fe=use_test_fe,
                    save_dir=(temp_user_dir / "save") if temp_user_dir is not None else None,
                    checkpoint_resume=args.checkpoint_resume,
                    all_depths_audit=args.all_depths,
                )
                one = bot.run()
                one["run_index"] = run_idx + 1
                per_run_summaries.append(one)
                for lv in one["levels"]:
                    d = lv["depth"]
                    slot = agg_levels.setdefault(
                        d,
                        {
                            "depth": d,
                            "turns_spent": 0,
                            "tiles_visited": 0,
                            "known_tiles": 0,
                            "down_stairs_found": 0,
                            "shops_visited": 0,
                            "unique_monsters": 0,
                            "unique_items": 0,
                            "player_level_end": 1,
                            "player_hp_end": "",
                            "player_gold_end": 0,
                        },
                    )
                    slot["turns_spent"] += lv["turns_spent"]
                    slot["tiles_visited"] += lv["tiles_visited"]
                    slot["known_tiles"] += lv["known_tiles"]
                    slot["down_stairs_found"] += lv["down_stairs_found"]
                    slot["shops_visited"] += lv["shops_visited"]
                    slot["unique_monsters"] += lv["unique_monsters"]
                    slot["unique_items"] += lv["unique_items"]
                    slot["player_level_end"] = max(slot["player_level_end"], lv["player_level_end"])
                    slot["player_hp_end"] = lv["player_hp_end"]
                    slot["player_gold_end"] = max(slot["player_gold_end"], lv["player_gold_end"])
            finally:
                client.close()
        finally:
            if pty_master is not None:
                try:
                    os.close(pty_master)
                except OSError:
                    pass
            if proc is not None:
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()
            if temp_user_dir is not None:
                shutil.rmtree(temp_user_dir, ignore_errors=True)

    run_summary = {
        "runs_completed": len(per_run_summaries),
        "per_run": per_run_summaries,
        "completed_target_depth": any(r["completed_target_depth"] for r in per_run_summaries),
        "target_depth_explored": any(r["target_depth_explored"] for r in per_run_summaries),
        "target_depth": args.target_depth,
        "max_depth_reached": max((r["max_depth_reached"] for r in per_run_summaries), default=0),
        "total_commands": sum(r["total_commands"] for r in per_run_summaries),
        "elapsed_seconds": round(sum(r["elapsed_seconds"] for r in per_run_summaries), 2),
        "deaths": sum(r["deaths"] for r in per_run_summaries),
        "kills": gameplay.kills,
        "saves_confirmed": gameplay.saves_ok,
        "shops_visited": len(gameplay.shops_visited),
        "final_player": per_run_summaries[-1]["final_player"] if per_run_summaries else {},
        "levels": [agg_levels[d] for d in sorted(agg_levels)],
    }

    unreal_info = audit_unreal_runtime(
        pathlib.Path(args.unreal_project) if args.unreal_project else None,
        pathlib.Path(args.unreal_log) if args.unreal_log else None,
        findings,
    )

    gamedata_audit = audit_gamedata_early_levels(ang_cwd, visual, args.target_depth)
    report = build_report_data(run_summary, visual, gameplay, findings, raw_stats, unreal_info, gamedata_audit)
    md_text = render_markdown_report(report)

    md_path = pathlib.Path(args.report_md)
    if not md_path.is_absolute():
        md_path = repo_root / md_path
    json_path = pathlib.Path(args.report_json)
    if not json_path.is_absolute():
        json_path = repo_root / json_path

    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(md_text, encoding="utf-8")
    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    fc = report["finding_counts"]
    print(
        f"\n[AGENT] Playtest complete: reached DL {run_summary['max_depth_reached']}/{args.target_depth} "
        f"({run_summary['total_commands']} cmds, {run_summary['kills']} kills, {run_summary['deaths']} deaths)"
    )
    print(
        f"[AGENT] Findings: {fc['total']} total "
        f"(CRITICAL={fc['by_severity'].get('CRITICAL', 0)}, "
        f"HIGH={fc['by_severity'].get('HIGH', 0)}, "
        f"MEDIUM={fc['by_severity'].get('MEDIUM', 0)}, "
        f"LOW={fc['by_severity'].get('LOW', 0)}, "
        f"INFO={fc['by_severity'].get('INFO', 0)})"
    )
    print(f"[AGENT] Markdown report: {md_path}")
    print(f"[AGENT] JSON report:     {json_path}")

    return 0 if run_summary["max_depth_reached"] >= args.target_depth else 2


if __name__ == "__main__":
    raise SystemExit(main())
