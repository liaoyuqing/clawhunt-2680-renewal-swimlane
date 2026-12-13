# -*- coding: utf-8 -*-
"""Build the Excel workbook and CSV mirrors from renewal_model."""
import csv
import json
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import renewal_model as M  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
CHECK_DIR = DOCS / "checks"

KIND_LABEL = {"step": "步骤", "decision": "排他网关", "event": "定时事件",
              "subprocess": "子流程", "end": "结束"}
LANE_NAME = {lane["id"]: lane["name"] for lane in M.LANES}

HEAD_FILL = PatternFill("solid", fgColor="DCE6F5")
HEAD_FONT = Font(bold=True, size=11, color="1F2A44")
THIN = Side(style="thin", color="B9C4D4")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def node_rows():
    rows = []
    for node in M.NODES:
        rows.append([node["step"], node["id"], KIND_LABEL[node["kind"]],
                     LANE_NAME[node["lane"]], node["title"], node["role"],
                     node["stage"], node["inp"], node["act"], node["out"],
                     node["state"], node["trigger"], node["ac"]])
    rows.sort(key=lambda r: r[0])
    return rows


SHEETS = [
    ("01-步骤说明表", ["步骤号", "节点ID", "节点类型", "所属泳道", "步骤名称", "责任岗位",
                       "阶段", "输入", "动作规则", "输出", "状态变化", "触发方式", "对应AC"], node_rows),
    ("02-状态枚举表", ["序号", "状态名", "业务含义", "进入条件", "可流转至", "责任岗位", "是否终态"],
     lambda: [[s["no"], s["name"], s["meaning"], s["enter"], s["next"], s["role"], s["terminal"]]
              for s in M.STATES]),
    ("03-状态流转表", ["编号", "源状态", "目标状态", "触发条件", "执行角色"],
     lambda: [[t["no"], t["frm"], t["to"], t["cond"], t["actor"]] for t in M.TRANSITIONS]),
    ("04-提醒规则表", ["编号", "事件", "触发时间", "触发条件", "接收岗位", "触达渠道", "提醒内容",
                       "幂等与去重", "后续动作", "关联步骤"],
     lambda: [[r["id"], r["event"], r["when"], r["cond"], r["receiver"], r["channel"],
               r["content"], r["dedupe"], r["next"], r["step"]] for r in M.REMINDERS]),
    ("05-升级规则表", ["编号", "级别", "触发时点", "触发条件", "接收岗位", "处置动作", "时限(SLA)",
                       "抄送与通知", "状态变化", "关联步骤", "对应AC"],
     lambda: [[e["id"], e["level"], e["when"], e["cond"], e["receiver"], e["action"],
               e["sla"], e["notify"], e["state"], e["step"], e["ac"]] for e in M.ESCALATIONS]),
]


def write_sheet(ws, header, rows):
    ws.append(header)
    for row in rows:
        ws.append(row)
    for col in range(1, len(header) + 1):
        cell = ws.cell(row=1, column=col)
        cell.fill = HEAD_FILL
        cell.font = HEAD_FONT
        cell.border = BORDER
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    widths = []
    for col in range(1, len(header) + 1):
        widest = 0
        for row in range(2, ws.max_row + 1):
            value = ws.cell(row=row, column=col).value
            text = "" if value is None else str(value)
            width = sum(2.1 if ord(ch) > 0x2E80 else 1.05 for ch in text)
            widest = max(widest, min(width, 56))
        widths.append(max(9, min(widest + 2, 58)))
    for idx, width in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(idx)].width = width
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row, max_col=len(header)):
        for cell in row:
            cell.border = BORDER
            cell.alignment = Alignment(vertical="top", wrap_text=True)
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


def main():
    DOCS.mkdir(parents=True, exist_ok=True)
    CHECK_DIR.mkdir(parents=True, exist_ok=True)
    wb = Workbook()
    wb.remove(wb.active)
    stats = {"lanes": len(M.LANES), "steps": len(M.NODES), "edges": len(M.EDGES),
             "events": sum(1 for n in M.NODES if n["kind"] == "event"),
             "states": len(M.STATES), "transitions": len(M.TRANSITIONS),
             "reminders": len(M.REMINDERS), "escalations": len(M.ESCALATIONS),
             "sheets": {}}
    for name, header, builder in SHEETS:
        rows = builder()
        ws = wb.create_sheet(name)
        write_sheet(ws, header, rows)
        with (DOCS / (name + ".csv")).open("w", encoding="utf-8-sig", newline="") as fh:
            writer = csv.writer(fh)
            writer.writerow(header)
            writer.writerows(rows)
        stats["sheets"][name] = len(rows)
    overview = wb.create_sheet("00-概览", 0)
    overview_rows = [
        ["指标", "数值", "说明"],
        ["泳道数", stats["lanes"], "会员企业 / 会员经理 / 招商主管 / 财务 / 管理层 / 会员空间平台"],
        ["步骤节点数", stats["steps"], "含 13 个步骤、3 个排他网关、4 个定时事件、2 个子流程、1 个结束节点"],
        ["连线数", stats["edges"], "实线主流程 + 虚线定时触发与升级"],
        ["定时事件数", stats["events"], "T-90 / T-60 / T-30 / T-15"],
        ["状态枚举数", stats["states"], "见 02-状态枚举表"],
        ["状态流转数", stats["transitions"], "见 03-状态流转表"],
        ["提醒规则数", stats["reminders"], "见 04-提醒规则表"],
        ["升级规则数", stats["escalations"], "见 05-升级规则表（一级 / 二级）"],
    ]
    write_sheet(overview, overview_rows[0], overview_rows[1:])
    xlsx = DOCS / "renewal-process-tables.xlsx"
    wb.save(xlsx)
    stats["xlsx"] = {"path": str(xlsx.relative_to(ROOT)).replace("\\", "/"), "bytes": xlsx.stat().st_size}
    (CHECK_DIR / "tables-stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("tables built:", json.dumps(stats, ensure_ascii=False))


if __name__ == "__main__":
    main()