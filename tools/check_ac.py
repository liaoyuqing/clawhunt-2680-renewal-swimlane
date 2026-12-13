# -*- coding: utf-8 -*-
"""Artifact-level acceptance checks for ticket 2680 (stdlib only).

Parses the delivered drawio/SVG/PNG/PDF, the CSV mirrors and the XLSX
workbook and prints one PASS/FAIL line per numeric criterion.  Exit code 0
only when every check passes.  Results are written to docs/checks/.
"""
import csv
import json
import re
import struct
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
DIAGRAM = ROOT / "diagram"
CHECKS = DOCS / "checks"

RESULTS = []


def check(cid, ac, requirement, metric, actual, passed):
    RESULTS.append({"id": cid, "ac": ac, "requirement": requirement, "metric": metric,
                    "actual": actual, "pass": bool(passed)})
    flag = "PASS" if passed else "FAIL"
    print("[%s] %s %s | %s | actual=%s" % (flag, cid, ac, metric, actual))


def read_csv(name):
    with (DOCS / name).open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def parse_drawio():
    tree = ET.parse(DIAGRAM / "renewal-swimlane.drawio")
    model = tree.getroot().find(".//mxGraphModel")
    cells = tree.getroot().findall(".//mxCell")
    lanes, nodes, edges = [], [], []
    for cell in cells:
        style = cell.get("style") or ""
        if style.startswith("swimlane"):
            lanes.append(cell)
        elif cell.get("edge") == "1":
            edges.append(cell)
        elif cell.get("vertex") == "1" and cell.get("stepNo"):
            nodes.append(cell)
    return model, cells, lanes, nodes, edges


def title_of(cell):
    value = cell.get("value") or ""
    return re.split(r"<br\s*/?>", value)[0].strip()


def png_size(path):
    data = path.read_bytes()[:24]
    return struct.unpack(">II", data[16:24])


def pdf_pages(path):
    data = path.read_bytes()
    return len(re.findall(rb"/Type\s*/Page[^s]", data))


def xlsx_sheets(path):
    with zipfile.ZipFile(path) as zf:
        names = zf.namelist()
        wb = zf.read("xl/workbook.xml").decode("utf-8")
    return names, re.findall(r"[<]sheet[^>]*name=\"([^\"]+)\"", wb)


def main():
    CHECKS.mkdir(parents=True, exist_ok=True)
    model, cells, lanes, nodes, edges = parse_drawio()
    by_id = {c.get("id"): c for c in cells}
    lane_names = [c.get("value") for c in lanes]
    titles = {c.get("id"): title_of(c) for c in nodes}
    events = [c for c in nodes if c.get("kind") == "event"]
    subprocesses = [c for c in nodes if c.get("kind") == "subprocess"]
    edge_pairs = [(e.get("source"), e.get("target"), e.get("value") or "") for e in edges]

    # ---- AC1: 泳道 >= 6, 步骤 >= 14, 含 90/60/30 天定时事件 ----
    check("C1.1", "AC1", "流程泳道图至少 6 条岗位泳道",
          "drawio swimlane 顶点数 >= 6", len(lanes), len(lanes) >= 6)
    check("C1.2", "AC1", "至少 14 个步骤节点",
          "带 stepNo 的节点数 >= 14", len(nodes), len(nodes) >= 14)
    event_titles = " ".join(titles.get(c.get("id"), "") for c in events)
    for day in ("T-90", "T-60", "T-30"):
        check("C1.3" + day, "AC1", "包含 90/60/30 天定时事件",
              "定时事件标题含 %s" % day, day in event_titles, day in event_titles)
    check("C1.4", "AC1", "每个步骤落在某条泳道内",
          "带 laneName 属性的节点数 == 节点总数",
          "%d/%d" % (sum(1 for c in nodes if c.get("laneName")), len(nodes)),
          all(c.get("laneName") for c in nodes))
    check("C1.5", "AC1", "每条泳道有岗位名称",
          "swimlane 名称非空数 == 泳道数", "%d/%d" % (sum(1 for n in lane_names if n), len(lane_names)),
          all(lane_names))

    # ---- AC2: 两级超时升级（30/15 天）+ 接收岗位 ----
    esc = read_csv("05-升级规则表.csv")
    levels = [row["级别"] for row in esc]
    check("C2.1", "AC2", "两级超时升级", "升级规则行数 == 2", len(esc), len(esc) == 2)
    check("C2.2", "AC2", "一级在到期前 30 天、二级在到期前 15 天触发",
          "T-30 与 T-15 各一行",
          [row["触发时点"] for row in esc],
          "T-30" in esc[0]["触发时点"] and "T-15" in esc[1]["触发时点"])
    receivers = [row["接收岗位"] for row in esc]
    check("C2.3", "AC2", "写明接收岗位", "每级接收岗位非空且为泳道岗位",
          receivers, all(r in lane_names for r in receivers))
    check("C2.4", "AC2", "升级事件在图中以定时事件呈现",
          "定时事件标题含 T-30 与 T-15",
          [titles.get(c.get("id")) for c in events if "T-30" in titles.get(c.get("id"), "") or "T-15" in titles.get(c.get("id"), "")],
          "T-30" in event_titles and "T-15" in event_titles)
    check("C2.5", "AC2", "升级接收岗位落到图中节点属性",
          "kind=event 且 receiver 非空的节点数 == 定时事件数",
          "%d/%d" % (sum(1 for c in events if c.get("receiver")), len(events)),
          all(c.get("receiver") for c in events))

    # ---- AC3: 7 个状态枚举 + 流转条件 ----
    states = read_csv("02-状态枚举表.csv")
    transitions = read_csv("03-状态流转表.csv")
    check("C3.1", "AC3", "状态枚举表 7 个状态", "状态行数 == 7", len(states), len(states) == 7)
    check("C3.2", "AC3", "每个状态有业务含义与进入条件",
          "含义/进入条件非空的状态数",
          sum(1 for s in states if s["业务含义"] and s["进入条件"]),
          all(s["业务含义"] and s["进入条件"] for s in states))
    check("C3.3", "AC3", "状态流转条件完整",
          "流转行数 >= 7 且每行触发条件非空", "%d rows, %d cond" % (len(transitions), sum(1 for t in transitions if t["触发条件"])),
          len(transitions) >= 7 and all(t["触发条件"] for t in transitions))
    names = [s["状态名"] for s in states]
    covered = set()
    for t in transitions:
        covered.add(t["源状态"])
        covered.add(t["目标状态"])
    check("C3.4", "AC3", "每个状态至少参与一条流转",
          "被流转覆盖的状态数 / 7", "%d/%d" % (len(covered), len(names)),
          covered == set(names))
    check("C3.5", "AC3", "流转条件只使用已定义状态",
          "源/目标状态均属于枚举",
          sorted(covered - set(names)),
          not (covered - set(names)))

    # ---- AC4: 不续约分支以子流程符号指向退租与退出流程 ----
    sub_titles = [titles.get(c.get("id"), "") for c in subprocesses]
    check("C4.1", "AC4", "退租与退出以子流程符号呈现",
          "kind=subprocess 且标题含退租",
          sub_titles, any("退租" in t for t in sub_titles))
    rent_id = next((c.get("id") for c in subprocesses if "退租" in titles.get(c.get("id"), "")), None)
    rent_style = by_id[rent_id].get("style", "") if rent_id else ""
    double_border = ("double=1" in rent_style) or ("backgroundOutline=1" in rent_style)
    check("C4.2", "AC4", "子流程符号为双边框矩形",
          "子流程节点 style 含 double/backgroundOutline", double_border, double_border)
    no_renew = next((c.get("id") for c in nodes if "是否续约" in titles.get(c.get("id"), "")), None)
    register = next((c.get("id") for c in nodes if "登记不续约" in titles.get(c.get("id"), "")), None)
    check("C4.3", "AC4", "不续约分支有独立判断与登记节点",
          "是否续约? -> 登记不续约原因 连线存在",
          (no_renew, register), bool(no_renew and register))
    to_register = [v for (s, t, v) in edge_pairs if s == no_renew and t == register]
    check("C4.4", "AC4", "不续约分支带条件标签", "不续约连线标签", to_register,
          any("不续约" in v for v in to_register))
    to_rent = [(s, t, v) for (s, t, v) in edge_pairs if s == register and t == rent_id]
    check("C4.5", "AC4", "登记后指向退租与退出流程子流程",
          "登记不续约原因 -> 退租与退出流程 连线存在", to_rent, bool(to_rent))
    check("C4.6", "AC4", "退租与退出流程在图中可见", "子流程标题含退出",
          sub_titles, any("退出" in t for t in sub_titles))

    # ---- 交付物完整性 ----
    png_w, png_h = png_size(DIAGRAM / "renewal-swimlane.png")
    page_w = int(model.get("pageWidth"))
    page_h = int(model.get("pageHeight"))
    check("C5.1", "AC1", "PNG 与 drawio 画布同比例",
          "PNG 宽高比 == drawio 画布宽高比", "%dx%d vs %dx%d" % (png_w, png_h, page_w, page_h),
          abs(png_w / png_h - page_w / page_h) < 0.01)
    check("C5.2", "完整性", "PDF 单页且可打开", "PDF 页数 == 1", pdf_pages(DIAGRAM / "renewal-swimlane.pdf"),
          pdf_pages(DIAGRAM / "renewal-swimlane.pdf") == 1)
    names_zip, sheets = xlsx_sheets(DOCS / "renewal-process-tables.xlsx")
    check("C5.3", "AC3", "工作簿含 6 张表（概览+5 明细）", "sheet 数 == 6", len(sheets), len(sheets) == 6)
    check("C5.4", "AC1", "drawio 文件为合法 XML 且含 mxGraphModel",
          "mxGraphModel 存在", bool(model), model is not None)
    check("C5.5", "AC4", "SVG 矢量图存在", "SVG 字节数 > 5000", (DIAGRAM / "renewal-swimlane.svg").stat().st_size,
          (DIAGRAM / "renewal-swimlane.svg").stat().st_size > 5000)

    passed = sum(1 for r in RESULTS if r["pass"])
    total = len(RESULTS)
    report = {"tool": "tools/check_ac.py", "passed": passed, "total": total,
              "ok": passed == total, "checks": RESULTS}
    (CHECKS / "ac-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["# AC 校验实测报告（自动生成）", "",
             "共 %d 项判据，通过 %d 项，结果：%s" % (total, passed, "PASS" if passed == total else "FAIL"), "",
             "| 编号 | AC | 判据（数值） | 实测 | 结果 |", "| --- | --- | --- | --- | --- |"]
    for r in RESULTS:
        lines.append("| %s | %s | %s | %s | %s |" % (r["id"], r["ac"], r["metric"].replace("|", "/"),
                                                    str(r["actual"]).replace("|", "/"), "PASS" if r["pass"] else "FAIL"))
    (CHECKS / "ac-report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("TOTAL %d/%d %s" % (passed, total, "PASS" if passed == total else "FAIL"))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())