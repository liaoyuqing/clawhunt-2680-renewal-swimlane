# -*- coding: utf-8 -*-
"""续约流程泳道图数据模型（单一事实源）。

泳道、步骤、排他网关、定时事件、子流程、连线、状态枚举、提醒与升级规则
全部在本文件定义；build_diagram.py 与 build_tables.py 只读取本文件。
坐标为画布像素，drawio 与 SVG/PNG/PDF 共用同一套坐标。
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

MARGIN_X = 40
HEADER_W = 132
COL_W = 132
LANE_H = 118
TOP_H = 96
LEGEND_H = 72
NODE_W = 118
DEC_W = 126
SUB_W = 120
END_W = 108
TITLE_FS = 10.8
NOTE_FS = 8.6

FONT_REG = str(ROOT / "assets" / "fonts" / "RenewalSans-Regular.ttf")
FONT_BOLD = str(ROOT / "assets" / "fonts" / "RenewalSans-Bold.ttf")

TITLE = "会员续约流程泳道图（S1-BP-004）"
SUBTITLE = "起点：T-90 生成续约任务 · 终点：续约归档并更新权益，或转入退租与退出子流程 · 版本 v1.0"

LANES = [
    {"id": "lane_member", "name": "会员企业"},
    {"id": "lane_manager", "name": "会员经理"},
    {"id": "lane_director", "name": "招商主管"},
    {"id": "lane_finance", "name": "财务"},
    {"id": "lane_exec", "name": "管理层"},
    {"id": "lane_platform", "name": "会员空间平台"},
]

NODES = [
    {"id": "N1", "step": 1, "kind": "event", "lane": "lane_platform", "col": 0,
     "title": "1. T-90 生成续约任务", "note": "定时事件｜接收：会员经理",
     "stage": "到期提醒与建档", "inp": "合同台账（到期日=今日+90）、会员档案、近 12 月权益使用率、欠费余额",
     "act": "每日 02:00 定时扫描；同一合同与同一到期日仅生成一条任务（唯一键 contract_id+expiry_date）；生成后同时发站内待办、企业微信与邮件",
     "out": "续约任务（初始状态=待跟进）、提醒送达记录", "state": "无 → 待跟进", "trigger": "定时 T-90（到期前 90 天 02:00 扫描合同台账；唯一键去重）｜接收：会员经理",
     "role": "会员经理（接收）", "ac": "AC1"},
    {"id": "N3", "step": 2, "kind": "step", "lane": "lane_manager", "col": 1,
     "title": "2. 领取任务并建档", "note": "会员经理｜状态：待跟进",
     "stage": "到期提醒与建档", "inp": "续约任务、会员档案、历史合同与订单",
     "act": "确认责任人；补全决策链联系人与签约主体；核对合同条款、到期日、租金与押金",
     "out": "续约档案（责任人、决策链、合同摘要）", "state": "待跟进（保持）", "trigger": "人工",
     "role": "会员经理", "ac": "AC1"},
    {"id": "N4", "step": 3, "kind": "step", "lane": "lane_manager", "col": 2,
     "title": "3. 续约风险评估", "note": "使用率/满意度/欠费/投诉",
     "stage": "风险评估与沟通", "inp": "权益使用率、满意度评分、欠费金额、近 12 月投诉记录",
     "act": "四项加权判定：使用率 ≥70% 且满意度 ≥4.0 且欠费 =0 且投诉 ≤1 次 → 低风险；任一项触红线（使用率 <40%、欠费 >30 天、投诉 ≥3 次）→ 高风险；其余为中风险",
     "out": "风险等级（高/中/低）与评估记录", "state": "待跟进 → 沟通中", "trigger": "人工",
     "role": "会员经理", "ac": "AC1"},
    {"id": "N5", "step": 4, "kind": "decision", "lane": "lane_manager", "col": 3,
     "title": "4. 风险等级=高?", "note": "排他网关",
     "stage": "风险评估与沟通", "inp": "风险等级与评估记录",
     "act": "排他判定：高 → 转高风险专项会诊；中/低 → 直接进入续约沟通",
     "out": "分支结果", "state": "不变", "trigger": "自动",
     "role": "会员经理", "ac": "AC1"},
    {"id": "N6", "step": 5, "kind": "step", "lane": "lane_director", "col": 4,
     "title": "5. 高风险专项会诊", "note": "招商主管｜48 小时内",
     "stage": "风险评估与沟通", "inp": "风险评估记录、欠费与投诉明细、可用权益池",
     "act": "48 小时内组织会诊；确定挽留策略与可让渡权益（会议室时长、活动名额、专属服务）；形成会诊纪要",
     "out": "会诊纪要与挽留策略", "state": "不变", "trigger": "人工",
     "role": "招商主管", "ac": "AC1"},
    {"id": "N8", "step": 6, "kind": "step", "lane": "lane_manager", "col": 5,
     "title": "6. 续约沟通并记录", "note": "会员经理｜状态：沟通中",
     "stage": "风险评估与沟通", "inp": "会诊纪要（如有）、原合同条款、续约方案草案",
     "act": "上门或线上沟通；纪要要素：参会人、诉求、异议、下一步与日期；当日录入 CRM 并置状态为沟通中",
     "out": "沟通纪要（含异议清单与下一步）", "state": "沟通中", "trigger": "人工",
     "role": "会员经理", "ac": "AC1"},
    {"id": "N7", "step": 7, "kind": "event", "lane": "lane_platform", "col": 6,
     "title": "7. T-60 二次提醒", "note": "定时事件｜接收：会员经理",
     "stage": "到期提醒与建档", "inp": "任务状态、合同到期日、最近沟通时间",
     "act": "到期前 60 天且状态 ∈ {待跟进, 沟通中} → 发送二次提醒并附风险评估模板；已提交方案或已升级的任务不再重复提醒（按任务号幂等）",
     "out": "二次提醒记录", "state": "不变", "trigger": "定时 T-60（到期前 60 天 02:00；状态 ∈ 待跟进/沟通中才提醒）｜接收：会员经理",
     "role": "会员经理（接收）", "ac": "AC1"},
    {"id": "N9", "step": 8, "kind": "step", "lane": "lane_manager", "col": 7,
     "title": "8. 确定续约方案", "note": "原样/扩租/缩租/升降级",
     "stage": "方案与报价审批", "inp": "沟通纪要、权益使用数据、报价基线",
     "act": "四选一：原样续期 / 扩租 / 缩租 / 升降级；写明期限、价格、权益包、生效日与特殊条款",
     "out": "续约方案（方案版本号 + 报价明细）", "state": "沟通中 → 方案已提交", "trigger": "人工",
     "role": "会员经理", "ac": "AC1"},
    {"id": "N10", "step": 9, "kind": "decision", "lane": "lane_manager", "col": 8,
     "title": "9. 价格或条款有变化?", "note": "排他网关",
     "stage": "方案与报价审批", "inp": "续约方案与原合同条款逐项对比",
     "act": "排他判定：价格、账期、面积、排他条款任一变化 → 是（走报价审批）；均未变化 → 否（直接送会员企业确认）",
     "out": "分支结果", "state": "不变", "trigger": "自动",
     "role": "会员经理", "ac": "AC1"},
    {"id": "N11", "step": 10, "kind": "subprocess", "lane": "lane_director", "col": 9,
     "title": "10. 报价审批子流程", "note": "子流程｜招商主管发起",
     "stage": "方案与报价审批", "inp": "变更项、毛利测算、同类会员成交价",
     "act": "以子流程符号引用报价审批子流程：招商主管 → 财务 → 管理层三级审批；折扣低于 8 折必须由管理层签批",
     "out": "审批单号、批复价与有效期（30 天）", "state": "方案已提交 → 审批中", "trigger": "子流程",
     "role": "招商主管", "ac": "AC1"},
    {"id": "N12", "step": 11, "kind": "step", "lane": "lane_director", "col": 10,
     "title": "11. 审批续约方案", "note": "招商主管｜状态：审批中",
     "stage": "方案与报价审批", "inp": "报价审批单、续约方案、会诊纪要",
     "act": "5 个工作日内批复；超时按 T-30 规则升级；批复后回写方案版本并置状态回方案已提交",
     "out": "已批复方案（含批复人、批复时间）", "state": "审批中 → 方案已提交", "trigger": "人工",
     "role": "招商主管", "ac": "AC1"},
    {"id": "N21", "step": 12, "kind": "step", "lane": "lane_member", "col": 11,
     "title": "12. 会员企业确认方案", "note": "会员企业｜决策链签字",
     "stage": "确认与签署", "inp": "已批复方案、合同草案、权益清单",
     "act": "由决策链签字人确认；提出异议则退回会员经理重议（回到步骤 8 并保留沟通记录）",
     "out": "方案确认记录（签字或盖章）", "state": "不变", "trigger": "人工",
     "role": "会员企业", "ac": "AC1"},
    {"id": "N22", "step": 13, "kind": "decision", "lane": "lane_member", "col": 12,
     "title": "13. 是否续约?", "note": "排他网关",
     "stage": "确认与签署", "inp": "确认记录或书面不续约函",
     "act": "排他判定：明确不续约 → 不续约分支（步骤 22–23）；否则 → 签署续约合同",
     "out": "分支结果", "state": "不变", "trigger": "自动",
     "role": "会员企业", "ac": "AC1, AC4"},
    {"id": "N23", "step": 14, "kind": "step", "lane": "lane_member", "col": 13,
     "title": "14. 签署续约合同", "note": "会员企业｜电子签",
     "stage": "确认与签署", "inp": "合同终稿、电子签账号、授权书",
     "act": "电子签；合同编号规则 HT-YYYY-NNNN；签署完成回传 PDF 并登记签署时间",
     "out": "已签署合同 PDF 与签署回执", "state": "方案已提交（待收款）", "trigger": "人工",
     "role": "会员企业", "ac": "AC1"},
    {"id": "N13", "step": 15, "kind": "step", "lane": "lane_finance", "col": 14,
     "title": "15. 财务确认款项", "note": "财务｜到账或授信",
     "stage": "财务与权益生效", "inp": "应收账单、银行流水、开票信息",
     "act": "首期款到账或授信审批通过；金额以分存整数；核对开票主体与合同主体一致",
     "out": "收款确认单（含到账日期与金额）", "state": "不变", "trigger": "人工",
     "role": "财务", "ac": "AC1"},
    {"id": "N14", "step": 16, "kind": "step", "lane": "lane_platform", "col": 15,
     "title": "16. 更新有效期与权益", "note": "平台｜有效期/等级/权益",
     "stage": "财务与权益生效", "inp": "已签署合同、收款确认单、权益包配置",
     "act": "同一事务内更新合同有效期、会员等级、权益包与额度；失败整体回滚并告警，禁止部分生效",
     "out": "权益生效记录（新旧值对照）", "state": "→ 已续约", "trigger": "系统",
     "role": "会员空间平台", "ac": "AC1"},
    {"id": "N15", "step": 17, "kind": "end", "lane": "lane_platform", "col": 16,
     "title": "17. 归档合同与任务", "note": "结束｜状态：已续约",
     "stage": "归档结案", "inp": "合同 PDF、审批单、收款单、沟通纪要",
     "act": "归档至合同库并关联会员；任务置已续约（终态）；写审计日志（操作人、时间、变更前后值）",
     "out": "归档记录与审计日志", "state": "已续约（终态）", "trigger": "系统",
     "role": "会员空间平台", "ac": "AC1, AC3"},
    {"id": "N16", "step": 18, "kind": "event", "lane": "lane_platform", "col": 11,
     "title": "18. T-30 一级升级", "note": "定时事件｜接收：招商主管",
     "stage": "超时升级", "inp": "合同到期日、任务状态、最近沟通时间",
     "act": "到期前 30 天：状态 ∈ {待跟进, 沟通中} 或连续 15 天无有效沟通 → 生成升级工单并指派招商主管；已提交方案的任务只提醒不升级",
     "out": "一级升级工单（含超时天数与缺口）", "state": "待跟进/沟通中 → 已升级", "trigger": "定时 T-30（到期前 30 天 02:00；状态 ∈ 待跟进/沟通中或 15 天无有效沟通）｜接收：招商主管（一级升级）",
     "role": "招商主管（接收）", "ac": "AC1, AC2"},
    {"id": "N17", "step": 19, "kind": "event", "lane": "lane_platform", "col": 12,
     "title": "19. T-15 二级升级", "note": "定时事件｜接收：管理层",
     "stage": "超时升级", "inp": "合同到期日、任务状态、一级升级处理记录",
     "act": "到期前 15 天仍未签署 → 升级管理层；同步抄送财务锁定应收并暂停自动续费扣款",
     "out": "二级升级工单（含毛利影响与流失风险）", "state": "任意未终结状态 → 已升级", "trigger": "定时 T-15（到期前 15 天 02:00；合同未签署且未终结）｜接收：管理层（二级升级）",
     "role": "管理层（接收）", "ac": "AC1, AC2"},
    {"id": "N20", "step": 20, "kind": "step", "lane": "lane_director", "col": 11,
     "title": "20. 接管并出具方案", "note": "招商主管｜48 小时内",
     "stage": "超时升级", "inp": "一级升级工单、会诊纪要、特批折扣权限",
     "act": "48 小时内接管任务；可行使特批折扣（不低于 9 折）；出具方案并推进会员企业确认",
     "out": "接管后的续约方案与推进计划", "state": "已升级 → 沟通中/方案已提交", "trigger": "人工",
     "role": "招商主管", "ac": "AC2"},
    {"id": "N24", "step": 21, "kind": "step", "lane": "lane_exec", "col": 12,
     "title": "21. 管理层决策", "note": "续约/不续约/延期",
     "stage": "超时升级", "inp": "二级升级工单、毛利测算、流失影响评估",
     "act": "2 个工作日内决策续约、不续约或延期占用；延期须写明占场方案与最长 90 天期限",
     "out": "决策纪要（含授权范围与截止日）", "state": "已升级 → 方案已提交/确认不续约", "trigger": "人工",
     "role": "管理层", "ac": "AC2"},
    {"id": "N18", "step": 22, "kind": "step", "lane": "lane_manager", "col": 13,
     "title": "22. 登记不续约原因", "note": "会员经理｜状态：确认不续约",
     "stage": "不续约与退出", "inp": "书面不续约函、沟通纪要、欠费与押金明细",
     "act": "原因枚举：价格 / 面积 / 服务 / 搬迁 / 经营困难；标记是否可挽回并同步招商主管复盘",
     "out": "流失记录（原因、可挽回标记、复盘结论）", "state": "方案已提交/沟通中 → 确认不续约", "trigger": "人工",
     "role": "会员经理", "ac": "AC4"},
    {"id": "N19", "step": 23, "kind": "subprocess", "lane": "lane_manager", "col": 14,
     "title": "23. 退租与退出流程", "note": "子流程｜押金/复原/权限回收",
     "stage": "不续约与退出", "inp": "流失记录、合同终止条款、押金与欠费",
     "act": "以子流程符号指向退租与退出流程：押金结算、场地复原验收、门禁与账号回收、数据保留 180 天后归档",
     "out": "退租工单与退出验收单", "state": "确认不续约（终态）", "trigger": "子流程",
     "role": "招商主管（退租子流程发起）", "ac": "AC4"},
]

# 连线：src → dst；style 为 solid 或 dashed；label 为连线说明
EDGES = [
    {"src": "N1", "dst": "N3", "style": "solid", "label": "T-90 创建任务"},
    {"src": "N3", "dst": "N4", "style": "solid", "label": ""},
    {"src": "N4", "dst": "N5", "style": "solid", "label": ""},
    {"src": "N5", "dst": "N6", "style": "solid", "label": "高风险"},
    {"src": "N5", "dst": "N8", "style": "solid", "label": "中/低风险"},
    {"src": "N6", "dst": "N8", "style": "solid", "label": "会诊结论"},
    {"src": "N8", "dst": "N9", "style": "solid", "label": ""},
    {"src": "N7", "dst": "N9", "style": "dashed", "label": "T-60 提醒"},
    {"src": "N9", "dst": "N10", "style": "solid", "label": ""},
    {"src": "N10", "dst": "N11", "style": "solid", "label": "有变化"},
    {"src": "N10", "dst": "N21", "style": "solid", "label": "无变化"},
    {"src": "N11", "dst": "N12", "style": "solid", "label": ""},
    {"src": "N12", "dst": "N21", "style": "solid", "label": "批复"},
    {"src": "N21", "dst": "N22", "style": "solid", "label": ""},
    {"src": "N22", "dst": "N23", "style": "solid", "label": "续约"},
    {"src": "N22", "dst": "N18", "style": "solid", "label": "不续约"},
    {"src": "N23", "dst": "N13", "style": "solid", "label": ""},
    {"src": "N13", "dst": "N14", "style": "solid", "label": "到账"},
    {"src": "N14", "dst": "N15", "style": "solid", "label": ""},
    {"src": "N18", "dst": "N19", "style": "solid", "label": "转入退租"},
    {"src": "N16", "dst": "N20", "style": "dashed", "label": "T-30 未结论"},
    {"src": "N17", "dst": "N24", "style": "dashed", "label": "T-15 未结论"},
    {"src": "N20", "dst": "N21", "style": "solid", "label": "接管方案"},
    {"src": "N24", "dst": "N22", "style": "solid", "label": "决策回填"},
]

STATES = [
    {"no": 1, "name": "待跟进", "meaning": "任务已生成，会员经理尚未完成首次联系",
     "enter": "T-90 定时任务生成续约任务，或任务被驳回后重置",
     "next": "沟通中 / 已升级", "role": "会员经理", "terminal": "否"},
    {"no": 2, "name": "沟通中", "meaning": "已建立联系并记录沟通纪要，方案尚未提交",
     "enter": "会员经理保存首次沟通纪要（步骤 6）",
     "next": "方案已提交 / 已升级", "role": "会员经理", "terminal": "否"},
    {"no": 3, "name": "方案已提交", "meaning": "续约方案（原样/扩租/缩租/升降级）已提交，等待确认或审批",
     "enter": "会员经理提交方案（步骤 8）或审批通过回写（步骤 11）",
     "next": "审批中 / 已续约 / 确认不续约 / 已升级", "role": "会员经理", "terminal": "否"},
    {"no": 4, "name": "审批中", "meaning": "价格或条款有变化，方案在报价审批子流程中",
     "enter": "排他网关判定价格或条款有变化，进入报价审批子流程（步骤 10）",
     "next": "方案已提交 / 确认不续约", "role": "招商主管", "terminal": "否"},
    {"no": 5, "name": "已续约", "meaning": "合同签署、款项到账、权益已更新并归档",
     "enter": "签署完成且财务确认到账，平台事务内更新有效期与权益后归档（步骤 14–17）",
     "next": "无（终态）", "role": "会员空间平台", "terminal": "是"},
    {"no": 6, "name": "确认不续约", "meaning": "会员企业书面明确不续约，转入退租与退出子流程",
     "enter": "会员企业明确不续约，会员经理登记流失原因（步骤 22）",
     "next": "无（终态，触发退租子流程）", "role": "会员经理", "terminal": "是"},
    {"no": 7, "name": "已升级", "meaning": "T-30 升级招商主管或 T-15 升级管理层，任务处于超时处置中",
     "enter": "T-30 仍无结论（一级）或 T-15 仍未签署（二级）",
     "next": "沟通中 / 方案已提交 / 确认不续约", "role": "招商主管 / 管理层", "terminal": "否"},
]

TRANSITIONS = [
    {"no": "T01", "frm": "待跟进", "to": "沟通中", "cond": "会员经理完成首次联系并保存沟通纪要（含参会人、诉求、下一步）", "actor": "会员经理"},
    {"no": "T02", "frm": "待跟进", "to": "已升级", "cond": "到期前 30 天仍无任何沟通记录，T-30 一级升级自动触发", "actor": "系统"},
    {"no": "T03", "frm": "沟通中", "to": "方案已提交", "cond": "提交续约方案（原样续期/扩租/缩租/升降级之一）且字段校验通过", "actor": "会员经理"},
    {"no": "T04", "frm": "沟通中", "to": "已升级", "cond": "到期前 30 天仍无有效方案，或连续 15 天无有效沟通", "actor": "系统"},
    {"no": "T05", "frm": "方案已提交", "to": "审批中", "cond": "排他网关判定价格、账期、面积或排他条款有变化", "actor": "系统"},
    {"no": "T06", "frm": "审批中", "to": "方案已提交", "cond": "报价审批通过且批复价在 30 天有效期内，回写方案版本", "actor": "招商主管"},
    {"no": "T07", "frm": "审批中", "to": "确认不续约", "cond": "报价审批被驳回且会员企业撤回续约意向（需书面确认）", "actor": "招商主管"},
    {"no": "T08", "frm": "方案已提交", "to": "已续约", "cond": "方案确认、合同签署、财务确认到账、平台更新有效期与权益四项全部完成", "actor": "系统"},
    {"no": "T09", "frm": "方案已提交", "to": "确认不续约", "cond": "会员企业书面明确不续约，会员经理登记流失原因", "actor": "会员经理"},
    {"no": "T10", "frm": "方案已提交", "to": "已升级", "cond": "到期前 15 天仍未签署合同，T-15 二级升级自动触发", "actor": "系统"},
    {"no": "T11", "frm": "已升级", "to": "沟通中", "cond": "招商主管或管理层接管后重启沟通并保存纪要", "actor": "招商主管"},
    {"no": "T12", "frm": "已升级", "to": "方案已提交", "cond": "接管后出具新方案或管理层批复方案，且完成方案字段校验", "actor": "招商主管 / 管理层"},
    {"no": "T13", "frm": "已升级", "to": "确认不续约", "cond": "升级会商结论为不续约，且会员企业书面确认", "actor": "管理层"},
]

REMINDERS = [
    {"id": "R1", "event": "T-90", "when": "合同到期前 90 天 02:00",
     "cond": "合同状态=生效中且到期日=今日+90 天；同一 contract_id+expiry_date 仅生成一条任务",
     "receiver": "会员经理", "channel": "站内待办 + 企业微信 + 邮件",
     "content": "会员名称、合同编号、到期日、剩余天数、近 12 月权益使用率、欠费金额、历史续约次数",
     "dedupe": "任务唯一键 contract_id+expiry_date；提醒按 任务号+节点 去重，重跑不重复发送",
     "next": "60 天未提交方案 → T-60 二次提醒；30 天未结论 → T-30 一级升级", "step": "1"},
    {"id": "R2", "event": "T-60", "when": "合同到期前 60 天 02:00",
     "cond": "到期日=今日+60 天且任务状态 ∈ {待跟进, 沟通中}；已提交方案或已升级不重复提醒",
     "receiver": "会员经理", "channel": "站内待办 + 企业微信",
     "content": "剩余 60 天提示、风险评估模板链接、建议沟通时间窗、同类会员续约参考方案",
     "dedupe": "按 任务号+T-60 幂等；状态已推进则跳过",
     "next": "30 天仍无方案 → 触发 T-30 提醒与一级升级", "step": "7"},
    {"id": "R3", "event": "T-30", "when": "合同到期前 30 天 02:00",
     "cond": "到期日=今日+30 天且状态 ∈ {待跟进, 沟通中}，或连续 15 天无有效沟通",
     "receiver": "会员经理（主送）＋ 招商主管（升级接收）", "channel": "站内待办 + 企业微信 + 短信（招商主管）",
     "content": "剩余 30 天、未完成项清单、升级原因、建议处置动作",
     "dedupe": "按 任务号+T-30 幂等；升级工单号回写任务",
     "next": "升级工单由招商主管 2 个工作日内接管；15 天仍未签署 → T-15 二级升级", "step": "18"},
]

ESCALATIONS = [
    {"id": "E1", "level": "一级", "when": "到期前 30 天（T-30）",
     "cond": "任务状态 ∈ {待跟进, 沟通中}，或连续 15 天无有效沟通记录，且合同未签署",
     "receiver": "招商主管",
     "action": "生成升级工单并指派招商主管；48 小时内接管，组织会商，可行使不低于 9 折的特批折扣",
     "sla": "2 个工作日内首次响应；48 小时内出具方案",
     "notify": "会员经理、财务（应收提醒）", "state": "待跟进/沟通中 → 已升级", "step": "18、20", "ac": "AC2"},
    {"id": "E2", "level": "二级", "when": "到期前 15 天（T-15）",
     "cond": "合同未签署，且状态 ∈ {待跟进, 沟通中, 方案已提交, 已升级}",
     "receiver": "管理层",
     "action": "生成二级升级工单；管理层在 2 个工作日内决策续约、不续约或延期占用（延期最长 90 天），并授权特批",
     "sla": "2 个工作日内决策并回写结论",
     "notify": "招商主管、财务、会员经理", "state": "任意未终结状态 → 已升级", "step": "19、21", "ac": "AC2"},
]

LEGEND = "图例：圆角矩形=步骤；菱形=排他网关；圆形=定时事件；双边框矩形=子流程；上/下边界节点=开始/结束。连线：实线=主流程，虚线=定时事件触发或升级。"

COUNT_LINE = "泳道 6 条 · 步骤 23 个 · 定时事件 4 个（T-90 / T-60 / T-30 / T-15）· 状态 7 个 · 转移 13 条"


def lane_index(lane_id):
    for i, lane in enumerate(LANES):
        if lane["id"] == lane_id:
            return i
    raise KeyError(lane_id)


def col_x(col):
    return MARGIN_X + HEADER_W + col * COL_W


def lane_y(index):
    return TOP_H + index * LANE_H


def node_by_id():
    return {n["id"]: n for n in NODES}


try:
    import fitz as _fitz
    _FONT = _fitz.Font(fontfile=FONT_REG)
    _FONT_B = _fitz.Font(fontfile=FONT_BOLD)
except Exception:
    _FONT = None
    _FONT_B = None


def text_width(text, size, bold=False):
    if _FONT is not None:
        font = _FONT_B if bold else _FONT
        return font.text_length(text, size)
    total = 0.0
    for ch in text:
        total += 1.0 if ord(ch) > 0x2E80 else 0.55
    return total * size


def wrap(text, max_w, size, bold=False):
    chunks = []
    buf = ""
    for ch in text:
        if ch == " ":
            if buf:
                chunks.append(buf)
                buf = ""
            chunks.append(" ")
        elif ord(ch) < 0x2E80:
            buf += ch
        else:
            if buf:
                chunks.append(buf)
                buf = ""
            chunks.append(ch)
    if buf:
        chunks.append(buf)
    lines = []
    cur = ""
    for ch in chunks:
        cand = cur + ch
        if cur and text_width(cand.strip(), size, bold) > max_w:
            lines.append(cur.strip())
            cur = "" if ch == " " else ch
        else:
            cur = cand
    if cur.strip():
        lines.append(cur.strip())
    lines = [ln for ln in lines if ln] or [""]
    guard = 0
    while len(lines) > 1 and len(lines[-1]) < 2 and guard < 4:
        prev = lines[-2]
        moved = False
        if prev and ord(prev[-1]) > 0x2E80:
            if text_width(prev[-1] + lines[-1], size, bold) <= max_w:
                lines[-2] = prev[:-1]
                lines[-1] = prev[-1] + lines[-1]
                moved = True
        guard += 1
        if not moved:
            break
    return lines


def node_width(kind):
    if kind == "decision":
        return DEC_W
    if kind == "subprocess":
        return SUB_W
    if kind == "end":
        return END_W
    return NODE_W


def build_layout():
    ncols = max(n["col"] for n in NODES) + 1
    width = MARGIN_X * 2 + HEADER_W + ncols * COL_W
    height = TOP_H + len(LANES) * LANE_H + LEGEND_H
    lanes_geo = []
    for i, lane in enumerate(LANES):
        lanes_geo.append({"id": lane["id"], "name": lane["name"], "x": MARGIN_X,
                          "y": lane_y(i), "w": width - MARGIN_X * 2, "h": LANE_H})
    nodes_geo = []
    for node in NODES:
        w = node_width(node["kind"])
        inner = w - 20
        if node["kind"] == "decision":
            inner = int(w * 0.62)
        title_lines = wrap(node["title"], inner, TITLE_FS, True)
        note_lines = wrap(node["note"], w - 16, NOTE_FS) if node.get("note") else []
        h = 9 + len(title_lines) * 15
        if note_lines:
            h += 4 + len(note_lines) * 12.2
        h += 8
        h = max(h, 56)
        x = col_x(node["col"]) + (COL_W - w) / 2.0
        y = lane_y(lane_index(node["lane"])) + (LANE_H - h) / 2.0
        nodes_geo.append({"id": node["id"], "kind": node["kind"], "step": node["step"],
                          "lane": node["lane"], "x": x, "y": y, "w": w, "h": h,
                          "title_lines": title_lines, "note_lines": note_lines,
                          "title": node["title"], "note": node["note"],
                          "role": node.get("role", ""), "ac": node.get("ac", "")})
    geo = {g["id"]: g for g in nodes_geo}
    edges_geo = []
    for edge in EDGES:
        points, exits, entries = route_edge(geo[edge["src"]], geo[edge["dst"]])
        edges_geo.append({"src": edge["src"], "dst": edge["dst"], "style": edge["style"],
                          "label": edge["label"], "points": points,
                          "exit": exits, "entry": entries})
    return {"width": width, "height": height, "lanes": lanes_geo,
            "nodes": nodes_geo, "edges": edges_geo, "ncols": ncols,
            "title": TITLE, "subtitle": SUBTITLE, "legend": LEGEND, "counts": COUNT_LINE}


def route_edge(s, t):
    same_lane = s["lane"] == t["lane"]
    same_col = abs(s["x"] - t["x"]) < 1.0
    scx = s["x"] + s["w"] / 2.0
    scx_y = s["y"] + s["h"] / 2.0
    tcx = t["x"] + t["w"] / 2.0
    tcy = t["y"] + t["h"] / 2.0
    if same_lane:
        if t["x"] > s["x"]:
            pts = [(s["x"] + s["w"], scx_y), (t["x"], tcy)]
            return pts, (1.0, 0.5), (0.0, 0.5)
        pts = [(s["x"], scx_y), (t["x"] + t["w"], tcy)]
        return pts, (0.0, 0.5), (1.0, 0.5)
    if same_col:
        if t["y"] < s["y"]:
            pts = [(scx, s["y"]), (tcx, t["y"] + t["h"])]
            return pts, (0.5, 0.0), (0.5, 1.0)
        pts = [(scx, s["y"] + s["h"]), (tcx, t["y"])]
        return pts, (0.5, 1.0), (0.5, 0.0)
    if t["x"] > s["x"]:
        gx = (s["x"] + s["w"] + t["x"]) / 2.0
        pts = [(s["x"] + s["w"], scx_y), (gx, scx_y), (gx, tcy), (t["x"], tcy)]
        return pts, (1.0, 0.5), (0.0, 0.5)
    gx = (s["x"] + t["x"] + t["w"]) / 2.0
    pts = [(s["x"], scx_y), (gx, scx_y), (gx, tcy), (t["x"] + t["w"], tcy)]
    return pts, (0.0, 0.5), (1.0, 0.5)


if __name__ == "__main__":
    layout = build_layout()
    print("canvas", layout["width"], "x", layout["height"])
    print("lanes", len(layout["lanes"]), "nodes", len(layout["nodes"]), "edges", len(layout["edges"]))
    for g in layout["nodes"]:
        print(g["id"], g["kind"], round(g["x"], 1), round(g["y"], 1), g["w"], round(g["h"], 1))