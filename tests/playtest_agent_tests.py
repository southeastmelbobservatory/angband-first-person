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

    # 1. Fixed creatures resolve to their true bespoke meshes with zero collisions/defaults
    vis.audit_creature("cave spider", 50, depth=2, turn=100)
    assert vis.creatures_seen["cave spider"]["resolved_mesh"] == "cc0_spider"

    vis.audit_creature("rattlesnake", 111, depth=6, turn=105)
    assert vis.creatures_seen["rattlesnake"]["is_default"] is False
    assert vis.creatures_seen["rattlesnake"]["resolved_mesh"] == "abfp_cobra"

    vis.audit_creature("small kobold", 30, depth=1, turn=108)
    assert vis.creatures_seen["small kobold"]["resolved_mesh"] == "abfp_kobold"
    vis.audit_creature("kobold archer", 79, depth=4, turn=110)
    assert vis.creatures_seen["kobold archer"]["resolved_mesh"] == "abfp_kobold_archer"
    vis.audit_creature("kobold shaman", 69, depth=3, turn=115)
    assert vis.creatures_seen["kobold shaman"]["resolved_mesh"] == "abfp_kobold_shaman"
    vis.audit_creature("orc shaman", 120, depth=9, turn=116)
    assert vis.creatures_seen["orc shaman"]["resolved_mesh"] == "abfp_kobold_shaman"
    vis.audit_creature("uruk", 150, depth=16, turn=117)
    assert vis.creatures_seen["uruk"]["resolved_mesh"] == "abfp_uruk_captain"
    vis.audit_creature("apprentice", 42, depth=2, turn=118)
    assert vis.creatures_seen["apprentice"]["resolved_mesh"] == "abfp_apprentice"
    vis.audit_creature("priest", 95, depth=12, turn=119)
    assert vis.creatures_seen["priest"]["resolved_mesh"] == "abfp_priest"
    vis.audit_creature("sorcerer", 220, depth=40, turn=120)
    assert vis.creatures_seen["sorcerer"]["resolved_mesh"] == "abfp_sorcerer"
    # Phase 1 + Phase 8 sculpted PBR procedural creatures & collision-free Blacklock mage
    sculpted_checks = [
        ("green naga", "abfp_naga"),
        ("moaning spirit", "abfp_spirit"),
        ("air spirit", "abfp_spirit"),
        ("green glutton ghost", "abfp_spirit"),
        ("cave lizard", "cc0_reptile_croc"),
        ("giant white rat", "cc0_giant_rat"),
        ("giant white mouse", "cc0_mouse"),
        ("fruit bat", "cc0_vampire_bat"),
        ("crow", "cc0_raven"),
        ("giant gold dragon fly", "cc0_hornet"),
        ("killer stag beetle", "abfp_louse_beetle"),
        ("minotaur", "cc0_auroch"),
        ("old forest tree", "cc0_forest_monster"),
        ("blacklock mage", "kaykit_mage"),
    ]
    for cname, expected_mesh in sculpted_checks:
        vis.audit_creature(cname, 100, depth=8, turn=121)
        assert vis.creatures_seen[cname]["resolved_mesh"] == expected_mesh, f"{cname} -> {vis.creatures_seen[cname]}"
    assert not any(f.code == "CREATURE_KEYWORD_COLLISION" for f in findings.values())

    # Flying / ethereal species now match bFloatingSpecies
    for flyer in ("crow", "poltergeist", "white harpy", "moaning spirit", "green glutton ghost"):
        vis.audit_creature(flyer, 52, depth=3, turn=118)
    assert not any(f.code == "FLYING_CREATURE_NOT_HOVERING" for f in findings.values())

    # ViewModel archetypes include WHIP and FLAIL
    vis.audit_item("a Whip (1d3) (+0,+0)", 30, 7, 1, "inventory", depth=2, turn=122)
    vis.audit_item("a Morning Star (2d6) (+0,+0)", 31, 7, 2, "inventory", depth=2, turn=122)
    assert "WHIP" in vis.viewmodels_seen
    assert "FLAIL" in vis.viewmodels_seen

    # 2. Unknown exotic creature still triggers HIGH DEFAULT_CREATURE_FALLBACK
    vis.audit_creature("clockwork platypus", 999, depth=3, turn=120)
    assert vis.creatures_seen["clockwork platypus"]["is_default"] is True
    assert "GFX:default_creature:clockwork platypus" in findings
    assert findings["GFX:default_creature:clockwork platypus"].severity == "HIGH"

    # 3. Fixed item subtypes resolve to their dedicated bespoke GLB meshes
    subtype_checks = [
        ("a Sling (x2) (+0,+0)", 5, "abfp_sling"),
        ("a Light Crossbow (x3) (+0,+0)", 5, "abfp_crossbow"),
        ("40 Bolts (1d5) (+0,+0)", 4, "abfp_bolts"),
        ("a Whip (1d3) (+0,+0)", 7, "abfp_whip"),
        ("a Flail (2d6) (+0,+0)", 7, "abfp_flail"),
        ("a Robe [2,+0]", 16, "abfp_robe"),
        ("500 gold pieces worth of garnets", 35, "abfp_gems"),
        ("a Pint of Fine Wine", 28, "abfp_bottle_drink"),
        ("a Flask of Whisky", 28, "abfp_bottle_drink"),
        ("a Slime Mold", 28, "abfp_slime_mold"),
    ]
    for name, tval, expected_mesh in subtype_checks:
        rule, _tier = vis.resolve_item(name, tval, 0)
        assert rule is not None and rule.entry_id == expected_mesh, f"{name} -> {rule}"
        vis.audit_item(name, 10, tval, 0, "floor", depth=2, turn=60)
    assert not any(f.code == "COARSE_ITEM_VISUAL_PROXY" for f in findings.values())

    # 4. Torch turn-counter normalization
    vis.audit_item("a Wooden Torch (with 2500 turns of light)", 20, 19, 1, "inventory", depth=1, turn=10)
    vis.audit_item("a Wooden Torch (with 2499 turns of light)", 20, 19, 1, "inventory", depth=1, turn=11)
    torch_keys = [k for k in vis.items_seen if k[0] == 19 and "Torch" in k[1]]
    assert len(torch_keys) == 1, f"Expected normalized torch dedup, got {torch_keys}"

    # 5. Unmatched item with category_id=0 triggers both ZERO_CATEGORY and DEFAULT_ITEM_FALLBACK
    vis.audit_item("an unknown item", 0, 0, 0, "floor", depth=1, turn=50)
    assert any(f.code == "UNIDENTIFIED_ZERO_CATEGORY_ITEM" for f in findings.values())
    assert any(f.code == "DEFAULT_ITEM_FALLBACK" for f in findings.values())

    # 6. Wiring checks confirm all fixed terrain/projectile/stack/viewmodel features are active
    assert vis.has_town_vein_variants
    assert vis.has_custom_shop_facade
    assert vis.has_custom_broken_door
    assert vis.has_custom_torch_flame
    assert vis.has_custom_arrow_projectile
    assert vis.has_custom_spell_projectile
    assert vis.has_stack_item_spread
    assert vis.has_ranged_viewmodels

    # Simulate regression (disabling flags) to verify detectors still catch regressions
    vis.has_custom_shop_facade = False
    vis.has_stack_item_spread = False
    vis.has_custom_arrow_projectile = False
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

    # Lantern of Shadows (<-4> light) and ABFP_STATUS_BLIND must not trigger false ZERO_VISIBLE_CELLS
    shadow_findings = {}
    gp2 = agent.GameplayAuditor(shadow_findings)
    shadow_state = {
        "depth": 5,
        "turn": 200,
        "player": [10, 10],
        "player_stats": [50, 50, 6, 100, 10, 10, 0, 100, 200, 14, 0, 90],
        "player_meta": [0, 0, 0, "Hero", "Dwarf", "Paladin"],
        "player_status": [0, 0, 500, 125, 16, 12, 15, 13, 17],
        "inventory": [
            [0, "f", 1, 0, 1, 19, 2, 0, "light", "a Lantern (7499 turns) <+1, -4> {??}"],
        ],
        "cells": [
            [10, 10, agent.TERRAIN_FLOOR, 0, 0, 0, 0],
        ],
        "entities": [],
        "messages": [],
        "events": [],
    }
    gp2.audit_snapshot(shadow_state, "MOVE_EAST", None)
    assert not any(f.code == "ZERO_VISIBLE_CELLS" for f in shadow_findings.values())

    # Authoritative ABFP_STATUS_BLIND (bit 2) with lit normal torch must not trigger ZERO_VISIBLE_CELLS
    blind_state = dict(shadow_state)
    blind_state["turn"] = 201
    blind_state["player_status"] = [1 << 2, 0, 500, 125, 16, 12, 15, 13, 17]
    blind_state["inventory"] = [
        [0, "f", 1, 0, 1, 19, 1, 0, "light", "a Wooden Torch (4000 turns)"],
    ]
    gp2.audit_snapshot(blind_state, "WAIT", None)
    assert not any(f.code == "ZERO_VISIBLE_CELLS" for f in shadow_findings.values())


def test_markdown_report_rendering() -> None:
    findings = {}
    vis = agent.VisualCatalogAuditor(REPO_ROOT, findings)
    gp = agent.GameplayAuditor(findings)
    vis.audit_creature("clockwork platypus", 999, depth=6, turn=500)
    run_summary = {
        "runs_completed": 1,
        "per_run": [],
        "completed_target_depth": True,
        "target_depth_explored": True,
        "target_depth": 10,
        "max_depth_reached": 10,
        "total_commands": 100,
        "elapsed_seconds": 1.2,
        "deaths": 0,
        "kills": 5,
        "saves_confirmed": 2,
        "shops_visited": 3,
        "final_player": {
            "name": "TestHero", "race": "Dwarf", "class": "Warrior",
            "depth": 10, "turn": 500, "level": 9, "hp": "110/110", "gold": 1250,
        },
        "levels": [
            {
                "depth": 10, "turns_spent": 50, "tiles_visited": 80, "known_tiles": 900,
                "down_stairs_found": 1, "shops_visited": 0, "unique_monsters": 2,
                "unique_items": 3, "player_level_end": 9, "player_hp_end": "110/110",
                "player_gold_end": 1250,
            }
        ],
    }
    report = agent.build_report_data(
        run_summary, vis, gp, findings,
        {"checked": 0, "ok": 0, "missing": 0, "corrupt": 0},
        {"enabled": False},
    )
    md = agent.render_markdown_report(report)
    assert "DEFAULT_CREATURE_FALLBACK" in md
    assert "clockwork platypus" in md


if __name__ == "__main__":
    test_matches_word_keyword()
    test_visual_catalog_auditor()
    test_gameplay_auditor()
    test_markdown_report_rendering()
    print("playtest_agent_tests: all assertions passed")
