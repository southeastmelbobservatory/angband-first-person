#!/usr/bin/env python3
"""Unit tests for tools/playtest-agent.py visual catalog mirror and auditors."""

import importlib.util
import pathlib
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
AGENT_PATH = REPO_ROOT / "tools" / "playtest-agent.py"

spec = importlib.util.spec_from_file_location("abfp_playtest_agent", str(AGENT_PATH))
assert spec is not None and spec.loader is not None
agent = importlib.util.module_from_spec(spec)
sys.modules["abfp_playtest_agent"] = agent
spec.loader.exec_module(agent)


def test_matches_word_keyword() -> None:
    assert agent.matches_word_keyword("giant white mouse", "mouse")
    assert agent.matches_word_keyword("white mice", "mice")
    assert agent.matches_word_keyword("small kobolds", "kobold")
    assert agent.matches_word_keyword("foxes", "fox")
    assert not agent.matches_word_keyword("manticore", "ant")
    assert not agent.matches_word_keyword("paladin", "lad")
    assert agent.matches_word_keyword("mangy-looking leper", "leper")
    assert agent.matches_word_keyword("grey mushroom patch", "mushroom patch")


def test_visual_catalog_auditor() -> None:
    findings = {}
    vis = agent.VisualCatalogAuditor(REPO_ROOT, findings)

    # 1. Known creature resolves without default fallback
    vis.audit_creature("cave spider", 50, depth=2, turn=100)
    assert vis.creatures_seen["cave spider"]["is_default"] is False
    assert vis.creatures_seen["cave spider"]["resolved_mesh"] == "cc0_spider"

    # 2. Unknown exotic creature triggers HIGH DEFAULT_CREATURE_FALLBACK
    vis.audit_creature("clockwork platypus", 999, depth=3, turn=120)
    assert vis.creatures_seen["clockwork platypus"]["is_default"] is True
    assert "GFX:default_creature:clockwork platypus" in findings
    assert findings["GFX:default_creature:clockwork platypus"].severity == "HIGH"

    # 3. Keyword collision: kobold archer resolves to kaykit_rogue instead of quaternius_orc
    vis.audit_creature("kobold archer", 79, depth=3, turn=130)
    assert "GFX:creature_kw_collision:kobold archer" in findings
    assert findings["GFX:creature_kw_collision:kobold archer"].code == "CREATURE_KEYWORD_COLLISION"

    # 4. Unmatched item with category_id=0 triggers both ZERO_CATEGORY and DEFAULT_ITEM_FALLBACK
    vis.audit_item("an unknown item", 0, 0, 0, "floor", depth=1, turn=50)
    assert any(f.code == "UNIDENTIFIED_ZERO_CATEGORY_ITEM" for f in findings.values())
    assert any(f.code == "DEFAULT_ITEM_FALLBACK" for f in findings.values())

    # 5. Sling proxy mismatch & torch turn-counter normalization
    vis.audit_item("a Sling (x2) (+0,+0)", 10, 5, 1, "floor", depth=2, turn=60)
    assert any(f.code == "COARSE_ITEM_VISUAL_PROXY" for f in findings.values())
    vis.audit_item("a Wooden Torch (with 2500 turns of light)", 20, 19, 1, "inventory", depth=1, turn=10)
    vis.audit_item("a Wooden Torch (with 2499 turns of light)", 20, 19, 1, "inventory", depth=1, turn=11)
    torch_keys = [k for k in vis.items_seen if k[0] == 19 and "Torch" in k[1]]
    assert len(torch_keys) == 1, f"Expected normalized torch dedup, got {torch_keys}"

    # 6. Stacked floor items & primitive projectile & shop cube
    cells = [[5, 5, agent.TERRAIN_SHOP, 1, 1, 0, 0]]
    entities = [
        ["1", 6, 6, agent.ENTITY_OBJECT, 1, 26, 1, 0, 0, 1, "a Clear Potion"],
        ["2", 6, 6, agent.ENTITY_OBJECT, 2, 25, 1, 0, 0, 1, "a Scroll"],
    ]
    events = [[4, 100, "1", "0", 5, 5, 8, 5, 0]]
    vis.audit_terrain_and_world(0, 100, cells, entities, events)
    assert "GFX:cube_shop_facade" in findings
    assert "GFX:stacked_floor_items_overlap" in findings
    assert "GFX:primitive_projectile:missile" in findings


def test_gameplay_auditor() -> None:
    findings = {}
    gp = agent.GameplayAuditor(findings)

    # Zero-HP ghost monster + cell occupancy desync + player on wall
    bad_state = {
        "depth": 2,
        "turn": 100,
        "player": [10, 10],
        "player_stats": [20, 20, 1, 100, 0, 0, 0, 0, 0, 10, 0, 80],
        "player_meta": [0, 0, 0, "Hero", "Dwarf", "Warrior"],
        "cells": [
            [10, 10, agent.TERRAIN_WALL, 1, 1, 0, 0],
            [11, 10, agent.TERRAIN_FLOOR, 1, 1, 0, 0],
        ],
        "entities": [
            ["100", 11, 10, agent.ENTITY_MONSTER, 5, 0, 0, 0, 10, 1, "ghost orc"],
        ],
        "messages": [[0, "Internal error in dungeon"]],
        "events": [],
    }
    gp.audit_snapshot(bad_state, "MOVE_EAST", None)
    codes = {f.code for f in findings.values()}
    assert "PLAYER_ON_IMPASSABLE_TILE" in codes
    assert "ZERO_HP_GHOST_MONSTER" in codes
    assert "CELL_MONSTER_OCCUPANCY_DESYNC" in codes
    assert "ANOMALOUS_ENGINE_MESSAGE" in codes


def test_markdown_report_rendering() -> None:
    findings = {}
    vis = agent.VisualCatalogAuditor(REPO_ROOT, findings)
    gp = agent.GameplayAuditor(findings)
    vis.audit_creature("rattlesnake", 111, depth=6, turn=500)
    vis.audit_creature("kobold archer", 79, depth=4, turn=400)
    run_summary = {
        "runs_completed": 1,
        "per_run": [],
        "completed_target_depth": True,
        "target_depth_explored": True,
        "target_depth": 6,
        "max_depth_reached": 6,
        "total_commands": 100,
        "elapsed_seconds": 1.2,
        "deaths": 0,
        "kills": 5,
        "saves_confirmed": 2,
        "shops_visited": 3,
        "final_player": {
            "name": "TestHero", "race": "Dwarf", "class": "Warrior",
            "depth": 6, "turn": 500, "level": 5, "hp": "50/50", "gold": 250,
        },
        "levels": [
            {
                "depth": 6, "turns_spent": 50, "tiles_visited": 80, "known_tiles": 900,
                "down_stairs_found": 1, "shops_visited": 0, "unique_monsters": 2,
                "unique_items": 3, "player_level_end": 5, "player_hp_end": "50/50",
                "player_gold_end": 250,
            }
        ],
    }
    report = agent.build_report_data(run_summary, vis, gp, findings, {"checked": 0, "ok": 0, "missing": 0, "corrupt": 0}, {"enabled": False})
    md = agent.render_markdown_report(report)
    assert "DEFAULT_CREATURE_FALLBACK" in md
    assert "CREATURE_KEYWORD_COLLISION" in md
    assert "rattlesnake" in md


if __name__ == "__main__":
    test_matches_word_keyword()
    test_visual_catalog_auditor()
    test_gameplay_auditor()
    test_markdown_report_rendering()
    print("playtest_agent_tests: all assertions passed")
