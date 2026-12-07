# 知识蒸馏系统 · 全量运行记录（2026-12-03）

> 运行时间：2026-12-03 00:05–00:12
> 运行范围：ch01-prehistory，20 张卡、115 条引文、115 行证据
> 结论：**第 ①–⑥ 步全绿，可以结账；第 ⑦ 步不存在，无法运行。**

## 1 执行了什么

| 命令 | 目的 |
|---|---|
| `gate.py --units 04-knowledge/units --doc-id ch01-prehistory --selftest` | 七道门 + 五组反向自检 + 覆盖率 |
| `validate_ku.py 04-knowledge/units` | 卡片 schema 全量校验 |
| `validate_registry.py` | 类型／字段注册表自检 |
| `status.py` | 状态派生（只读） |
| `status.py <副本> --fix` | 状态写回幂等性验证（在临时副本上跑，不碰真卡） |
| `coverage.py --doc-id ch01-prehistory` | 段落／字数覆盖 |
| `discover_types.py` | 类型与谓词需求重发现 |
| 自写探针 | 关系行解析：有效边 vs 空谓词 vs 重复声明 |

## 2 七道门实测

| 门 | 结果 | 实测数 |
|---|---|---|
| 1 卡结构 | 通过 | 20 张：ERROR 0 / WARN 1 / INFO 31 |
| 2 类型边界 | 通过 | BND.INDUSTRY_QUESTION 3、BND.KIND_ONLY 1；无卡类型 archive/event/family/institution/publication |
| 3 问题裁决 | 通过 | 18 条：decided 12、merged 2、parked 4；decided 有依据、parked 有解冻条件 |
| 4 引文对原件 | 通过 | 20 张 / 115 条：ERROR 0 / WARN 0 |
| 5 证据表 | 通过 | 20 张 / 115 行：ERROR 0 / WARN 0 / INFO 0 |
| 6 状态派生 | 通过 | 有证据 277 · 已声明 60 · 未声明 0，合计 337；超声明 0 张 |
| 7 覆盖 | 通过 | 段落 24/38（63%）；字数 6264/8479（74%） |

唯一 WARN：`procedures/acheulean-industry` 的 `named_after → places/saint-acheul`，端点卡未建（待建卡队列）。

反向自检：引文 4/4、实例 11/11、边界 3/3、证据 17/17、裁决 8/8，全部通过。

另两项：
- `validate_ku.py`：20 个文件，ERROR 0 / WARN 0。
- `validate_registry.py`：10 类型 · 161 类型字段 · 56 公共字段 · 217 项已溯源；ERROR 0 / WARN 2（`family`、`archive` 无字段字典，属原契约缺口）。
- 状态写回幂等性：在副本上 `--fix` 后与真卡 `diff -rq` 零差异，说明 frontmatter 里的 `evidence_status` 与派生值已完全同步。

## 3 关系层实测：问题比记录的更具体

第 ⑦ 步没有导出脚本，也没有 `relations.json` / `graph.json` / `graph.html` 任何产物（`ls scripts | grep -E "rel|graph|export"` 为空）。所以本轮不是「导出发现有问题」，而是**导出从未存在**。为给第 ⑦ 步定输入，我直接探了关系行的真实形态：

| 指标 | 数 |
|---|---|
| 关系表行 | 20 |
| 空谓词／空目标行（占位行） | 8 |
| 有效边（含重复声明） | 24 |
| **有效唯一边**（按 主体+谓词+目标 去重） | **12** |
| 其中悬空端点 | 1（`places/saint-acheul`） |
| 有出边的卡 | 9 / 20 |
| 无出边的卡 | 11 / 20（含岩画批 6 张、daniel-wilson、louis-leakey 等） |

三个必须先定的口径，否则第 ⑦ 步一跑就错：

**（一）一条边被声明两次。** 每张卡既在 frontmatter `relations:` 里写结构化关系，又在「关系记录」表里写带语境的人读版本。24 行减去 12 条重复，才是 12 条唯一边。导出器必须按三元组去重，不能按行遍历。

**（二）8 行占位行。** `（无）` / `（暂无可连端点）` 这类行谓词列为 `—`，不匹配 `` `predicate` `` 反引号，解析出空谓词。门禁是安全的——`check_instance.py` 用 `if not p: continue` 跳过了（所以不报错），`audit_boundary.py` 用 `if r["predicate"] and r["target"]` 过滤了。但 `adapt_instances.py` 的 `relations_table: len(card.relation_rows())` 会把占位行算进去，导致「关系表行数」虚高。导出器若照抄这个计数，会产出 8 条幽灵边。

**（三）逆谓词成对出现。** `formulates` / `formulated_by`、`namesake_of` / `named_after` 两端各写一次，是同一件事。12 条唯一边里，去掉父子反面重复后，独立关系事实更少。图导出要决定：两端都画（有向图里成为两条反向边），还是按 `inverse_of` 折叠成一条无向边。

## 4 类型发现的剩余缺口

| 类型 | 状态 | 说明 |
|---|---|---|
| event | blind | 原文有事件（迁徙、工具替代），名词词形召不回 |
| institution | blind | 原文出现「博物馆」，候选表未召回 |
| publication | blocked | 5 个候选，已处置未建卡 |
| family / archive | unused | 本章材料未触及 |

候选 72：exclude 30、defer 29、build 13。**13 个 build 候选全部未建卡**，是压缩 KU 数量的主要余地。

未覆盖 14 段中，`s07.p04–p08` 五段是参考文献条目（不应建卡，属源层），真正的内容缺口是 9 段：`s01.p02/p03/p06`、`s02.p01/p03`、`s03.p01`、`s04.p01/p12`、`s07.p03`。

## 5 九步状态

| 步 | 名称 | 状态 |
|---|---|---|
| ① | 摄入（raw → segments） | 完成 · 38 段 / 159 句 / 5 图 |
| ② | 候选扫描与处置 | 完成 · 72 候选全部有处置 |
| ③ | 建卡 | 完成 · 20 KU |
| ④ | 证据层（9 列 + 判读台账） | 完成 · 115 行 / 115 判读 |
| ⑤ | 七道门 | 全部通过 |
| ⑥ | 状态派生 | 完成 · 277/337，幂等 |
| ⑦ | 关系层导出 | **未实现（无脚本、无产物）** |
| ⑧ | 结构层 | 阻塞于 ⑦ |
| ⑨ | 呈现层 | 阻塞于 ⑧ |

## 6 结论

链路在 ⑥ 之后断开，断点性质与上次（证据层缺失）不同：这次不是「做了但没做全」，而是**第 ⑦ 步从未写过一行代码**。门禁报「本章可以结账」是准确的——七道门只覆盖 ①–⑥，它不承诺 ⑦ 之后。

第 ⑦ 步开工前，需要先裁三件事（去重口径、占位行处置、逆谓词折叠），再加一件待建卡（`places/saint-acheul`，或明确判它不建卡并把 `named_after` 撤回）。这四件里前三是工程口径，第四件是内容裁决。

## 补记（同日 00:35）：第 ⑦ 步已补上

本记录写于第 ⑦ 步实现之前。随后补了 `scripts/export_relations.py` 与 `scripts/selftest_relations.py`，
本节口径已落地，产物在 `06-graph/`：

| 处置 | 做法 |
|---|---|
| 去重 | 按「主体+谓词+目标」合成一条，两处声明都记在 `declared_in`（12 次 frontmatter + 12 次表 → 12 条边） |
| 占位行 | 8 行单列成清单，不当边也不丢 |
| 逆谓词 | 不建表、不折叠；从数据里找「A→p→B 且 B→q→A」，标记 4 对，另算「独立关系事实 8」 |
| 悬空 | 保留边，`object_built=false`，图里画成虚线空心节点；建卡与否仍是内容裁决 |

实测：12 唯一边 / 8 独立事实 / 11 节点 / 1 悬空 / 8 占位行；未登记谓词 0、行号越界 0；
`selftest_relations.py` 11/11；`--check` 报「4 个产物均无漂移」；七道门复跑仍全绿。
