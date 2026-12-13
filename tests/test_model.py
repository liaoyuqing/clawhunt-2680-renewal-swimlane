# -*- coding: utf-8 -*-
"""Structural invariants of the renewal model (single source of truth)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import renewal_model as M  # noqa: E402


def test_six_lanes_with_names():
    assert len(M.LANES) == 6
    assert len({lane["id"] for lane in M.LANES}) == 6
    assert all(lane["name"] for lane in M.LANES)


def test_steps_unique_and_contiguous():
    steps = sorted(node["step"] for node in M.NODES)
    assert steps == list(range(1, len(M.NODES) + 1))
    assert len({node["id"] for node in M.NODES}) == len(M.NODES)


def test_every_node_has_lane():
    lane_ids = {lane["id"] for lane in M.LANES}
    assert all(node["lane"] in lane_ids for node in M.NODES)


def test_edges_reference_existing_nodes():
    ids = {node["id"] for node in M.NODES}
    assert all(edge["src"] in ids and edge["dst"] in ids for edge in M.EDGES)
    assert all(edge["src"] != edge["dst"] for edge in M.EDGES)


def test_timer_events_cover_four_milestones():
    titles = " ".join(n["title"] for n in M.NODES if n["kind"] == "event")
    for day in ("T-90", "T-60", "T-30", "T-15"):
        assert day in titles


def test_escalations_are_two_levels_with_receiver():
    assert [e["level"] for e in M.ESCALATIONS] == ["一级", "二级"]
    lane_names = {lane["name"] for lane in M.LANES}
    assert [e["receiver"] for e in M.ESCALATIONS] == ["招商主管", "管理层"]
    assert all(e["receiver"] in lane_names for e in M.ESCALATIONS)
    assert "T-30" in M.ESCALATIONS[0]["when"]
    assert "T-15" in M.ESCALATIONS[1]["when"]


def test_states_are_seven_and_transitions_consistent():
    names = [s["name"] for s in M.STATES]
    assert names == ["待跟进", "沟通中", "方案已提交", "审批中", "已续约", "确认不续约", "已升级"]
    used = set()
    for t in M.TRANSITIONS:
        assert t["frm"] in names and t["to"] in names
        assert t["cond"]
        used.add(t["frm"])
        used.add(t["to"])
    assert used == set(names)


def test_no_renewal_branch_reaches_rent_subprocess():
    node = {n["id"]: n for n in M.NODES}
    no_renew = next(n for n in M.NODES if "是否续约" in n["title"])
    register = next(n for n in M.NODES if "登记不续约" in n["title"])
    rent = next(n for n in M.NODES if n["kind"] == "subprocess" and "退租" in n["title"])
    labels = {(e["src"], e["dst"]): e["label"] for e in M.EDGES}
    assert "不续约" in labels[(no_renew["id"], register["id"])]
    assert (register["id"], rent["id"]) in labels
    assert "退出" in node[rent["id"]]["title"]


def test_layout_fits_text_and_lanes():
    layout = M.build_layout()
    assert len(layout["lanes"]) == 6
    lanes = {lane["id"]: lane for lane in layout["lanes"]}
    for geo in layout["nodes"]:
        lane = lanes[geo["lane"]]
        assert lane["y"] - 0.5 <= geo["y"] <= lane["y"] + lane["h"]
        assert geo["y"] + geo["h"] <= lane["y"] + lane["h"] + 0.5
        assert geo["x"] >= lane["x"] and geo["x"] + geo["w"] <= lane["x"] + lane["w"]
        for line in geo["title_lines"]:
            assert M.text_width(line, M.TITLE_FS, True) <= geo["w"] - 10
        for line in geo["note_lines"]:
            assert M.text_width(line, M.NOTE_FS) <= geo["w"] - 8