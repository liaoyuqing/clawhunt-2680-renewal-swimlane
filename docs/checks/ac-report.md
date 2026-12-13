# AC 校验实测报告（自动生成）

共 28 项判据，通过 28 项，结果：PASS

| 编号 | AC | 判据（数值） | 实测 | 结果 |
| --- | --- | --- | --- | --- |
| C1.1 | AC1 | drawio swimlane 顶点数 >= 6 | 6 | PASS |
| C1.2 | AC1 | 带 stepNo 的节点数 >= 14 | 23 | PASS |
| C1.3T-90 | AC1 | 定时事件标题含 T-90 | True | PASS |
| C1.3T-60 | AC1 | 定时事件标题含 T-60 | True | PASS |
| C1.3T-30 | AC1 | 定时事件标题含 T-30 | True | PASS |
| C1.4 | AC1 | 带 laneName 属性的节点数 == 节点总数 | 23/23 | PASS |
| C1.5 | AC1 | swimlane 名称非空数 == 泳道数 | 6/6 | PASS |
| C2.1 | AC2 | 升级规则行数 == 2 | 2 | PASS |
| C2.2 | AC2 | T-30 与 T-15 各一行 | ['到期前 30 天（T-30）', '到期前 15 天（T-15）'] | PASS |
| C2.3 | AC2 | 每级接收岗位非空且为泳道岗位 | ['招商主管', '管理层'] | PASS |
| C2.4 | AC2 | 定时事件标题含 T-30 与 T-15 | ['18. T-30 一级升级', '19. T-15 二级升级'] | PASS |
| C2.5 | AC2 | kind=event 且 receiver 非空的节点数 == 定时事件数 | 4/4 | PASS |
| C3.1 | AC3 | 状态行数 == 7 | 7 | PASS |
| C3.2 | AC3 | 含义/进入条件非空的状态数 | 7 | PASS |
| C3.3 | AC3 | 流转行数 >= 7 且每行触发条件非空 | 13 rows, 13 cond | PASS |
| C3.4 | AC3 | 被流转覆盖的状态数 / 7 | 7/7 | PASS |
| C3.5 | AC3 | 源/目标状态均属于枚举 | [] | PASS |
| C4.1 | AC4 | kind=subprocess 且标题含退租 | ['10. 报价审批子流程', '23. 退租与退出流程'] | PASS |
| C4.2 | AC4 | 子流程节点 style 含 double/backgroundOutline | True | PASS |
| C4.3 | AC4 | 是否续约? -> 登记不续约原因 连线存在 | ('N22', 'N18') | PASS |
| C4.4 | AC4 | 不续约连线标签 | ['不续约'] | PASS |
| C4.5 | AC4 | 登记不续约原因 -> 退租与退出流程 连线存在 | [('N18', 'N19', '转入退租')] | PASS |
| C4.6 | AC4 | 子流程标题含退出 | ['10. 报价审批子流程', '23. 退租与退出流程'] | PASS |
| C5.1 | AC1 | PNG 宽高比 == drawio 画布宽高比 | 3192x1138 vs 2456x876 | PASS |
| C5.2 | 完整性 | PDF 页数 == 1 | 1 | PASS |
| C5.3 | AC3 | sheet 数 == 6 | 6 | PASS |
| C5.4 | AC1 | mxGraphModel 存在 | True | PASS |
| C5.5 | AC4 | SVG 字节数 > 5000 | 21589 | PASS |
