# my-agent · 设计史知识蒸馏系统

把设计史的章节读成一张张可追溯的知识卡：卡片之间连关系，关系再聚成主题。

## 当前成果（2026-12-07 收口）

**《世界设计史》第 1–37 章已全部入库**：3792 张卡、14552 条引文、14552 行证据、14552 条判读；
字段覆盖 32909/34408（96%）；段落覆盖 4325/8374（52%）、字数覆盖 1215214/1952283（62%）。

**关系层**：154 条唯一边 / 142 条独立事实 / 12 对互反对 / 3 个悬空端点 / 151 条可见边 / 231 个节点 / 3661 行占位。
关系严守 H6（不许用借代充当结构边）：只登记原文直陈、有引文支撑、两端已建卡、谓词域合规的事实边；
章序承接与同节共现标为「非事实关系」，不为连通性造边，因此大量卡按声明边孤立属正确结果。

**可视化**：`06-graph/kg-map.html`（知识图谱 · 结构图，标章节出处与第一层级）、
`06-graph/kg-nebula.html`（力导图，点击发光、派生导航边单独配色）、
`06-graph/graph.html`（知识元关系图）；另有 `relation-report.md`、`relations.json`、`graph.json`。

**体检结论**：七门禁 + 五自检全部通过——卡结构 E0/W230（W 均为 proposed 子类 220、词表误报 7、预期悬空 3）、
引文 E0/W0、证据表 E0/W0、状态超声明 0；六项回归 rc 全 0，两图内联 JS `node --check` 通过。
逐项核对与判读标准为 `05-audit/cross-chapter-structure.md` §11–§13。

**隐私**：上架前已对 `02-sources/` 的 38 个文件做脱敏（微信号、本机路径 → `<redacted>`），
引文核对用的 `raw.md` 与 sha256 未改，脱敏后引文门禁仍 E0/W0。

---

以下为系统建设早期（第一步至第五步、第一章 21 张卡）的历史记录，保留作为过程账：

当前进度：**第一步（类型与字段）、第二步（具体知识元）、第三步第一轮（第一章「史前时代」）、第四步（边界审查）、第五步（证据层）均已完成**。库里现在有 **21 张真卡**，全部来自一章原文，**116 条引文**逐条对回了原件，并与 9 列证据表、116 条判读记录一一挂钩。第 14 张（阿舍利工业）是补建的：它一出现，勒瓦卢瓦技术那条悬空 `evolved_from` 与手斧那条跨层 `follows` 同时归位。第 15–20 张是岩画批：先裁决 Q10（遗址建 place、图像不建 work 卡），再建 1 张类别卡 + 5 张遗址卡，一次把本章的「洞穴和岩石绘画」读完。第 21 张（圣阿舍利）是补的悬空端点：关系层导出时它只有一条入边没有卡，原文对它有实质交代，于是建卡而没撤边。

证据层的两次账：第一次 **202 个字段里 126 个有证据（62%）**，12 张卡声明高于派生；把 58 个缺口逐一处置后 **173 个有证据（86%）**，29 个无证据但已按「编纂判断／未载」声明，超声明归零。补建阿舍利工业后为 **196/226（87%）**，30 个已声明，超声明 0。岩画批后为 **277/337（82%）**——分母多出 111 个字段，其中 60 个是遗址卡的「本章未载」，覆盖率下降是分母变大的结果，既有 14 张卡一张没退步。补圣阿舍利卡后为 **287/357（80%）**：该卡 20 个字段里 10 个有据、10 个「本章未载」，材料只有一句，覆盖率再降一点是如实记账。两轮的处置与判据见 `03-processing/reports/evidence-layer-2026-12-01.md`、`evidence-gapfill-2026-12-02.md`、`rockart-2026-12-02.md`。

---

## 1. 第一步做了什么（类型与字段）

| 事项 | 结果 |
|---|---|
| 从原始契约机械抽取类型与字段 | 10 个类型、161 个类型专有字段、56 个公共字段，逐条带 `文件+行号` 溯源 |
| 裁决原始契约的内部矛盾 | 公共字段拆成「可建卡 7 项」与「可升级验证 6 项」两级 |
| 补上设计史需要的类型 | 引入 `publication`（原 PNP 九类体系没有，INFO-KU 八类体系有） |
| 降级设计史用不上的类型 | `family` 降为条件类型，避免为凑类型硬造家族 |
| 给出领域子类词表 | 9 类共 50 余个子类，全部标记 `proposed`，等第三步章节验证 |
| 建可运行校验 | 注册表自检 + 卡片校验 + 建卡脚手架 |

**没有任何字段是我想出来的。** 每个字段都能指回 `D:/知识库` 里某份契约的某一行，`scripts/validate_registry.py` 就是用来证明这件事的——它会把"指错行"也当成错误。

## 2. 目录

```text
my-agent/
├─ AGENTS.md                       Agent 行为契约（建卡时必须遵守）
├─ 00-config/                      ★ 手写区，只有这里的文件可以改
│  ├─ domain-adaptation.yaml       类型层决策（第一步）
│  ├─ instance-adaptation.yaml     实例层决策（第二步）
│  ├─ boundary-rules.yaml          类型边界规则：混淆对、层级对、谓词定义域（第四步）
│  └─ evidence-adaptation.yaml     证据层决策：9 列、claim_scope 五级、独立性组、状态派生（第五步）
├─ 01-domain/                      类型层生成物，可整体删除重建
│  ├─ ku-types.yaml                类型注册表（机器读）
│  ├─ ku-field-contract.md         人读字段契约
│  ├─ adaptation-report.md         适配报告（差异、缺口、待验证项）
│  └─ _contract-extract.json       原始契约抽取结果（中间件，带行号）
├─ 02-instance/                    实例层生成物，可整体删除重建
│  ├─ instance-schema.yaml         一张卡怎么算成立（机器读）
│  ├─ instance-contract.md         同一份规则的人读版
│  ├─ instance-map.yaml            26 张真实卡的逐卡判定
│  ├─ adaptation-matrix.md         适配矩阵与判定分布
│  ├─ entity-backlog.md            悬空端点的建卡队列（按入度）
│  └─ observed-relations.yaml      实测谓词与登记表的漂移
├─ 02-sources/                     原件与来源登记（只增不改）
│  ├─ sources.yaml                 来源登记表：doc_id / 副本 / sha256 / 身份状态
│  └─ ch01-prehistory/
│     ├─ raw.md                    原件副本（哈希锁定，改过即拒）
│     ├─ segments.yaml             分段、句子、图版、结构异常
│     └─ candidates.yaml           机器召回的候选实体（72 个）
├─ 03-processing/                  章节处理工作包（过程，不是知识）
│  └─ ch01-prehistory/
│     ├─ decisions.yaml            ★ 手写：准入裁决（建卡 / 缓建 / 排除 + 四问）
│     ├─ coverage.md               覆盖报告：哪些段落已进卡、哪些还没
│     └─ process/log.md            工作记录，卡片的 process_ref 指到这里
├─ 04-knowledge/
│  ├─ units/                        知识库：按类型分目录的真卡
│  └─ evidence/                     证据层（第五步）
│     ├─ _review.yml                判读台账：evidence_id → claim_ids / stance
│     └─ <type>/<slug>.yaml         9 列证据表，一张卡一份
├─ 05-audit/                       第四步：边界审查与类型发现（生成物）
│  ├─ boundary-audit.md            逐卡越界判定与修法
│  ├─ boundary-audit.json          同一判定的机器版（可复核）
│  ├─ type-discovery.md            类型需求：空类型四分类、盲区证据
│  └─ type-demand.yaml             同一统计的机器版
├─ 06-graph/                       第七步：关系层导出（生成物，删了重跑即可）
│  ├─ relations.json               边的权威清单：主体/谓词/目标/证据/声明处/互反标记
│  ├─ graph.json                   拓扑：节点 + 边 + 悬空队列 + 占位行
│  ├─ graph.html                   单文件可视化（无外部依赖，固定种子排版）
│  ├─ relation-report.md           人读账：口径、全边表、互反对、悬空、一致性
│  ├─ dangling-queue.yml           悬空端点队列：入度、谓词、来源卡、行号、待办命令
│  └─ kg-map.html                  知识图谱总览：类型分组 + 23 条真边 + 点击看详情
└─ scripts/
   ├─ extract_contract.py          从 D:/知识库 抽取（只读）
   ├─ build_registry.py            抽取结果 + 决策 → 类型注册表
   ├─ validate_registry.py         证明注册表没有凭空字段
   ├─ build_instance_contract.py   实例决策 + 注册表 + 边界规则 → 实例契约
   ├─ ku_parse.py                  解析一张卡（frontmatter / 骨架 / 表 / 关系）
   ├─ check_instance.py            实例门禁：一张卡能不能进库（含关系两端类型）
   ├─ adapt_instances.py           批量适配真实卡 + 待建卡队列
   ├─ selftest_instance.py         门禁反向自检（篡改必须被拒）
   ├─ validate_ku.py               早期骨架校验（第一步版本）
   ├─ new_card.py                  按类型生成空卡骨架
   ├─ ingest_chapter.py            摄入一章：登记来源、留副本、切成带行号的锚点
   ├─ scan_candidates.py           机械召回候选实体（只认词形，不判类型）
   ├─ verify_quotes.py             引文对回原件（第三步新增门禁，含 --selftest）
   ├─ coverage.py                  章节覆盖率：段落 / 候选 / 卡片 三张账
   ├─ audit_boundary.py            边界审计：类型归属、子类、层级、他类分组
   ├─ discover_types.py            类型发现：空类型分类、识别器盲区、词形分歧
   ├─ selftest_boundary.py         边界自检：9 个正例 + 3 个反例
   ├─ build_evidence.py            从卡片生成 9 列证据表骨架（第五步）
   ├─ check_evidence.py            证据门禁：字段回卡、引文回原件、判读台账合法
   ├─ status.py                    状态派生：逐字段算，整卡取最低
   ├─ apply_gapfill.py             按缺口清单补引文 / 扩 claim_ids / 登记编纂判断（--check 先验）
   ├─ fill_new_evidence.py         新证据行的 field 与 claim_scope 落表
   ├─ selftest_evidence.py         证据门禁反向自检（17 个注入篡改）
   ├─ check_questions.py           开放问题裁决门禁（7 条规则，第六步新增）
   ├─ selftest_questions.py        裁决门禁反向自检（8 项注入篡改）
   ├─ export_relations.py          关系层导出：去重 / 跳过占位行 / 标悬空 / 认互反（第七步）
   ├─ selftest_relations.py        关系导出自检（11 项：去重、占位、悬空、未登记谓词、互反、稳定性）
   ├─ scaffold_pending.py          悬空端点 → 待建卡骨架；--promote 过门禁才入库（6 项自检）
   ├─ build_kg_view.py             知识图谱总览页：按 type 分五列 + 叠真边 + 详情面板（--check 查漂移）
   └─ gate.py                      一章收尾：七道门一条命令跑完
```

依赖：Python ≥ 3.10、PyYAML。原始契约默认在 `D:/知识库`，可用参数覆盖。

## 3. 怎么用

```bash
# 类型层（改了 00-config/domain-adaptation.yaml 之后跑；01-domain/ 可整体删掉重来）
rm -rf 01-domain
python scripts/extract_contract.py
python scripts/build_registry.py
python scripts/validate_registry.py        # 必须 ERROR 0

# 实例层（改了 00-config/instance-adaptation.yaml 之后跑）
python scripts/build_instance_contract.py
python scripts/adapt_instances.py          # 批量适配真实卡，出矩阵与队列
python scripts/selftest_instance.py        # 门禁自检，必须 11/11

# 单卡：判定 / 建骨架
python scripts/check_instance.py 04-knowledge/units/works/thonet-chair-214.md
python scripts/check_instance.py D:/知识库/知识元分析/PNP-KU/知识元 --summary
python scripts/new_card.py --type work --slug thonet-chair-214 --title "索耐特14号椅" --name-en "Thonet Chair No.14"

# 章节（第三步：一章一条流水线，前四步机械、第五步人工、后两步机械）
python scripts/ingest_chapter.py --raw "<章节.md>" --doc-id ch01-prehistory   # 登记 + 切分锚点
python scripts/scan_candidates.py --doc-id ch01-prehistory                    # 召回候选
#   手工写 03-processing/<doc>/decisions.yaml（准入四问 + 建/缓/排）
python scripts/gate.py --doc-id ch01-prehistory --selftest                    # 七道门 + 五个自检，一条命令
#   等价于分开跑：
#   python scripts/check_instance.py 04-knowledge/units        # 门禁一：卡结构（含关系两端类型）
#   python scripts/audit_boundary.py 04-knowledge/units        # 门禁二：类型边界
#   python scripts/verify_quotes.py                            # 门禁三：引文对原件
#   python scripts/verify_quotes.py --selftest                 # 引文自检 4/4
#   python scripts/selftest_instance.py                        # 实例自检 11/11
#   python scripts/selftest_boundary.py                        # 边界自检 9+3
#   python scripts/coverage.py --doc-id ch01-prehistory         # 覆盖率与缺口

# 第五步：证据层（改了卡或补引文之后必跑）
python scripts/build_evidence.py --fill 03-processing/ch01-prehistory/evidence-fill.yaml
python scripts/check_evidence.py                               # 9 列 / 回卡 / 回原件 / 判读合法
python scripts/status.py                                       # 逐字段派生；--fix 才写回
python scripts/selftest_evidence.py                            # 17 项注入篡改，必须全拒

# 第五步之二：缺口处置（status 报出无证据字段之后）
#   ① 写 03-processing/<doc>/evidence-gap.yaml：每个字段判 add_quote / extend / editorial / absent
python scripts/apply_gapfill.py --check                        # 先验：字段存在、引文逐字、处置合法
python scripts/apply_gapfill.py --apply                        # 追加引文 / 扩 claim_ids / 登记编纂判断
python scripts/build_evidence.py --fill 03-processing/ch01-prehistory/evidence-fill.yaml
python scripts/fill_new_evidence.py                            # 新行的 field 与 claim_scope 落表
python scripts/check_evidence.py && python scripts/status.py

# 第四步：边界审查与类型发现
python scripts/audit_boundary.py --summary                     # 逐卡看越界
python scripts/audit_boundary.py --json > 05-audit/boundary-audit.json
python scripts/discover_types.py --doc-id ch01-prehistory      # 空类型四分类 + 盲区证据

# 第七步：关系层导出（改过任何卡的关系都要重跑）
python scripts/export_relations.py                             # 写 06-graph/ 四个产物
python scripts/export_relations.py --check                     # 只比对：产物落后于卡则退出码 1
python scripts/selftest_relations.py                           # 11 项反向自检，必须全过
python scripts/scaffold_pending.py                             # 悬空端点 → 待建卡骨架（导出时也会自动跑）
python scripts/scaffold_pending.py --promote places/saint-acheul  # 填完过门禁才允许入库

# 第七步之二：知识图谱总览（给不看 JSON 的人看的那张图）
python scripts/build_kg_view.py                                # 写 06-graph/kg-map.html
python scripts/build_kg_view.py --check                        # 产物落后于卡则退出码 1
```

`new_card.py` 生成的骨架**一定通不过校验**（里面全是「待填」），这是故意的：空壳卡不许进库。

## 4. 类型清单

| 类型 | 中文 | 角色 | 字段数 |
|---|---|---|---:|
| `person` | 人物 | 核心 | 21 |
| `family` | 家族 | 条件 | — |
| `institution` | 机构与政治实体 | 核心 | 19 |
| `place` | 地点及建筑空间 | 核心 | 16 |
| `work` | 艺术作品与设计对象 | 核心 | 22 |
| `publication` | 出版物 | 核心 | 26 |
| `archive` | 文献与档案 | 核心 | — |
| `term` | 概念与术语 | 核心 | 21 |
| `procedure` | 程序、机制与惯例 | 核心 | 19 |
| `event` | 事件 | 核心 | 17 |

## 5. 和 D:/知识库 的关系

继承了什么：

- 类型骨架、中文分组、对象边界 → 取自 PNP-KU 九类体系（更贴近操作）
- snake_case 字段名与填写要求 → 取自 INFO-KU 字段字典（唯一有机器可读字段名的地方）
- 正文三部分骨架（元数据 / 内容 / 关系与证据）→ 取自 PNP 现行模板
- 五条硬约束（不许新增字段、无证据不赋值、引文不许冒充、路径不许造假、流水账不许入库）→ 原契约明文

改了什么、为什么：

1. **类型从 9 类变 10 类**。原 PNP 体系没有 `publication`，而设计史离不开期刊、图录、厂商样本册、年鉴。
2. **`family` 从核心降为条件**。原契约自己写着"同姓不证明同族、联姻不合并两家族"，为类型完整性硬造家族卡正好违反它。
3. **公共字段门槛拆两级**。INFO-KU 说 12 项全都必需，PNP 说最小 7 项且 `last_verified` 只在实际验证后填。不拆开就会为了填验证日期而编日期。
4. **`type` 字段描述保留原文不改**。原文写的是 8 类取值，本系统 10 类，差异在契约里明确标注，不偷偷覆盖原话。

## 6. 实例层：一张卡怎样才算成立

类型层管"有哪些类型"，实例层管"这张卡能不能进库"。规则写在 `02-instance/instance-contract.md`，判定由 `check_instance.py` 执行，共 38 个校验码。

**五条硬规则**

1. **顶层键白名单 11 个**（7 必填 + `sub_type`/`tags`/`process_ref`/`relations` 4 可选），多一个即 ERROR。
   `sub_type` 与 `tags` 是类型层保留的扩展口子，放行但要按登记词表与形状检查——禁的不是这两个键，而是把 Topic/Theme 结构搬进卡内。
2. **来源三段必填**：`citation` / `location` / `sentence_summary`；全卡至少一条原文引文，单条 ≥ 15 字符。
3. **引文不许等于摘要**——两者归一化后相似度 ≥ 0.95 即判冒充（H3）。
4. **状态只由脚本算上限**：声明高于上限报 ERROR，低于上限只提示。原契约按"逐条陈述取最低值"，低声明合法。
5. **关系端点不存在 ⇒ 进待建卡队列**，不是错误，但必须登记。

**三个当场裁决**

| 争点 | 裁决 | 依据 |
|---|---|---|
| PNP 血统（9 键）vs INFO-KU v2（20+ 键） | 取 PNP，v2 卡拒收 | v2 的 `topic_memberships` 等键与 H1 冲突，且把主题结构写进单卡会让结构随卡漂移 |
| 关系记在正文表还是 frontmatter | 正文表为准，镜像只能是子集 | 13 篇有表、8 篇有镜像，数量互不相等（02 号卡 11 vs 67，11 号卡 26 vs 387） |
| `archive` 里的书要不要改 `publication` | 只提候选，不自动改 | 11 号卡《赞助人与画家》命中出版社/版次信号；改类型连带改字段与必填，须人工裁决 |

**实测结果（18 篇 PNP 卡 + 8 份 INFO-KU 卡）**

- PNP 卡 **18/18 无 ERROR**，可入库；8 份 INFO-KU 卡因血统不符全部拒收
- 74 条 WARN 集中在三处：**10 篇字段表缺「依据」列**（36 张表）、**11 篇重复登记同一 citation**、**13 篇关系端点悬空**
- **497 个关系端点没有对应卡片**，按入度排出队列：publication 268、work 95、person 89——这是第三步建卡的优先级表
- `01` 号卡 8 条来源归一后只有 **2 个独立来源**，是"同一本书的不同页码不算第二来源"的活标本
- 门禁反向自检 **11/11**：删来源、摘要冒充引文、编造端点、超声明状态等 11 种篡改全部被拒

## 7. 第三步：把一章读成卡（第一章「史前时代」）

这一步新增的不是"写作"，而是**锚点**：原文要能被引用到句、被校验到行，否则"不编造"仍然只是一句承诺。

### 7.1 流水线的七段

| 段 | 脚本 | 机械 / 人工 | 产物 |
|---|---|---|---|
| 1 登记来源 | `ingest_chapter.py` | 机械 | `02-sources/sources.yaml` + 副本 + sha256 |
| 2 切分锚点 | 同上 | 机械 | `segments.yaml`：7 节 / 38 段 / 159 句 / `c01.s04.p02` 式地址 |
| 3 召回候选 | `scan_candidates.py` | 机械（只认词形） | `candidates.yaml`：72 个，带"靠什么信号认出来的" |
| 4 准入裁决 | — | **人工** | `decisions.yaml`：四问 + 建/缓/排 + 理由 |
| 5 建卡 | — | **人工** | `04-knowledge/units/**` |
| 6 引文核验 | `verify_quotes.py` | 机械 | 116 条引文逐条对回原件 |
| 7 覆盖结账 | `coverage.py` | 机械 | `coverage.md`：39% 段落已进卡，23 段待处理 |

第 3 段刻意不给类型：词形能给"这里有个名字"，给不了"它是不是知识元"。类型判断留在第 4 段，且必须写理由。

### 7.2 新门禁：引文必须存在于原件

第二步只能查"引文是不是摘要改写的"，查不了"引文是否真的存在"。现在手上有原件，就能查：

```
[FAIL] composite-tool.md  × QUOTE.NOT_IN_SOURCE：「一些小石块被树脂…」在原件中找不到
```

这条报错来自我自己：原文是"这些小石块"，我敲成了"一些小石块"。一字之差，人工复核很可能放过；`verify_quotes.py` 不放。反向自检也做了——改一字、整句伪造、省略式夹伪片段、挪行号，四种篡改 4/4 被拒。

### 7.3 第一章跑出来的账

| 项 | 数 |
|---|---|
| 类型分布 | work 4、person 3、procedure 4、term 2、place 1 |
| 候选处置 | 建卡 13、缓建 29、排除 30（共 72，无一悬空） |
| 段落覆盖 | 38 段中 15 段（39%）；字数覆盖 50% |
| 门禁 | 卡结构 ERROR 0 / WARN 2；边界 ERROR 0 / WARN 1；引文 ERROR 0；自检 4/4 |

**排除也是有理由的**：4 本参考文献不建卡（它们是"本书怎么写"，不是"设计史对象"）；"能人"不建卡（物种不是器物）；Mode 1–5 不建卡（是已建条目的编号别名，建了就是一物五卡）。

### 7.4 这章反推回前两步的三处修订

| 修订 | 触发证据 |
|---|---|
| `work` 加 `tool` / `weapon` / `vessel`，`person` 加 `scholar`，`place` 加 `site`，`term` 加 `periodization` | 原词表没有石器、弓、陶罐、考古学家、遗址、分期体系的位置，建卡时无处可放 |
| 新增 10 个谓词（`discovered_by`、`named_after`、`precedes`/`follows`、`instance_of`、`formulated_by` 及反向） | 每一条都是建卡时"无词可用"才加的：考古发现≠创作，命名≠位于，Mode 序列≠派生，器物属于类型≠部件属于整体，体系被"提出"≠被"创作" |
| 全部标 `proposed`，等第二三章复核 | 一章只能证明"有人用这些槽位"，证明不了"划分正确" |

### 7.5 两处宁可留空也不填的地方

- **兰代尔绿岩斧不给关系**。原文只给原料地（兰代尔派克）与"工场产品"身份；用 `located_at` 连过去，就是把"原料来源"写成"现藏地"。宁可让它挂一条 `REL.NONE` 提示，也不造这条边。
- **托姆森按原文名登记**。原文写"克里斯蒂安斯泰恩森·托姆森（Jurgensen Thomsen）"，与通译"Christian Jürgensen Thomsen"不同。改写等于用模型记忆替换来源，所以照抄原文，另设"异写说明"栏，差异待核原书。

## 8. 第四步：类型边界审查与发现

类型层定义"有哪些类型"，实例层定义"一张卡怎么成立"，但**前两步都没回答：这张卡放对类型了吗**。14 张卡靠人读能挑出错，但那不是系统。

### 8.1 把「不同于 X」变成可判定的东西

原契约每类只有一句边界，且多是否定式，无法执行。改写为三种结构：

| 原契约 | 改写成 | 判据举例 |
|---|---|---|
| term「不同于具体实例或一次事件」 | 混淆对 | 概念不能被收藏；能被编号的进 work |
| work「区分原作、复制、草图、方案及构件」 | 层级对 | 名称含"工场产品"而正文有收藏号 → 器型与单件混卡 |
| place「不与政治行动主体或内部作品合并」 | 混淆对 | 能迁址而主体不变的是机构 |
| 关系层（原文只有部分谓词有 domain） | 两端约束 | 95 个谓词全部补上定义域/值域，原来 30 个是空的 |

**空的定义域等于没有边界。** 这是第四步最实在的一处修补。

### 8.2 审出来的五张越界

| 卡 | 问题 | 修法 |
|---|---|---|
| 威尔逊 | 人 `based_on` 体系 | 撤边。取材的是他的 1851 年专著，不是他本人 |
| 利基 | 人 `discoverer_of` 技术传统 | 撤边。被发现的是"第一批工具"，不是"做法" |
| 奥杜韦文化 | 技术传统 `discovered_by` 人 | 撤边，同上一条的反向 |
| 勒瓦卢瓦 | 技术用 `derived_from` | 新增 `evolved_from`；`derived_from` 只覆盖作品衍生 |
| 阿舍利手斧 | 器物 `follows` 技术传统 | 留 W。编年跨层是借代，判 E 会逼人删掉有原文支持的边 |

另有一张误报（绿岩斧）：卡片写"本章未记收藏机构与编号"，检测器把"收藏"当单件证据——**它读不懂否定句**。修的是检测器，不是卡。

### 8.3 规则自己错了三处

| 改动 | 为什么 |
|---|---|
| 编年跨层 strict → warn；构成仍 strict | 跨层编年是常见借代；判 E 等于用规则删证据 |
| 新增 `evolved_from` / `evolves_into` | 技术谱系套 `derived_from` 会把技术与器物混成一个谓词 |
| `has_subject` 放宽到 domain[work,event] / range[+work] | PNP 17 号事件卡用它指"所涉对象"。**参考语料与规则冲突时，以语料为准** |

### 8.4 发现：空类型不是一种东西

`type-discovery.md` 把 5 个空类型分成四类，处置完全不同：

| 状态 | 类型 | 意思 |
|---|---|---|
| 需要但建不了 | publication（5 个书名候选） | 缺书名页，建了就是空壳 |
| 识别器盲区 | event、institution | 原文有词，候选表零召回 |
| 本章不需要 | family、archive | 材料里确实没有这类对象 |
| 有卡 | 其余 5 类 | — |

**事件的盲区是结构性的**：它由「年份 + 动作动词」表达（整章 7 段），按名词词形永远召不回。机构的盲区靠边界规则的词形信号反查才发现——L81 写着"丹麦国家博物馆"，候选表里一条都没有。

### 8.5 一个反直觉的结论

利基与威尔逊两张人物卡在审查后**被迫孤立**：它们的正确端点分别是"1930 年代发现事件"（event）与"1851 年专著"（publication），正好是本章两个建不出来的空类型。

**孤立的卡是类型缺口的体感。** 拿借代边把端点接上，缺口就被盖住了——图谱看起来完整，实际每一条都指向错误的东西。

### 8.6 自检

`selftest_boundary.py`：9 个注入越界全部被拒（改目录、跨类子类、定义域、值域、构成跨层、编年跨层、他类分组、词形冲突、器型混卡），另加 **3 个反例**——真卡原样不得被判越界。误报比漏报更伤人，它会逼人删掉诚实的信息。

## 9. 第五步：证据层

前四步能证明「卡里的话有出处」，但证明不了「卡里每句话都有出处」。证据层补的就是这一环：
把每条引文落成 9 列证据行，再逐字段核算状态。

| 列 | 本工程取值 |
|---|---|
| `evidence_id` | `evd-<slug>-<NNN>`，按卡内引文顺序，重跑不重编号 |
| `ku_id` | `works/acheulean-handaxe.md`（相对 units 的路径） |
| `field` | `基本信息/年代` —— **卡上真实存在的「字段组/项目」字符串**，回卡核对 |
| `source_id` | 精确等于卡 `sources[].doc_id` |
| `source_span` | `L42` / `L40–46`，与卡内引文同值 |
| `original_quote` | 逐字复制，必须同时存在于卡与原件 |
| `claim_scope` | 五级之一；「某某认为」必须是 `interpretive_claim` |
| `independence_group` | `book_ch01-prehistory`（全章一个组） |
| `accessed_date` | 原书来源填 `null`，不编访问日期 |

**一条证据支持多个字段，不复制成多行。** 范围写在 `04-knowledge/evidence/_review.yml` 的 `claim_ids`：
若按「一字段一行」记账，威尔逊那张卡的一句话要复制六次——证据数看着翻倍，实际只有一句。
按 claim_ids 记，覆盖率从 22% 升到 62%，引文一条没多；缺口补齐后到 86%，凭的是回原文摘句，不是加宽范围。

### 9.1 第一次核算：账是红的

| 项 | 数 |
|---|---|
| 引文 / 证据行 / 判读记录 | 46 / 46 / 46 |
| 字段 | 202 |
| 有证据的字段 | 126（62%） |
| 无证据字段 | 58 |
| 经得起逐字段核算的卡 | 1（奥杜韦峡谷） |
| 声明高于派生的卡 | 12 |

这不是「某一步做得糙」，而是这一步的意义：**它第一次把「写得出、证不出」的字段摆到台面上。**

### 9.2 缺口处置：58 个字段走三条路，不是一条

当时有人会说「补证据就行了」。但 58 个缺口的成因并不相同，混为一谈就会去造证据：

| 处置 | 条数 | 适用 | 判据 |
|---|---:|---|---|
| `add_quote` 回原文补句 | 26 | 原文有句，只是没摘 | 句子必须在声明行内逐字命中 |
| `extend` 扩证明力范围 | 18 | 同一句已引过，只是没挂这个字段 | `claim_ids` 加一项，不新增证据行 |
| `editorial` 编纂判断 | 8 | 编者归纳（身份定位、设计史意义、工序补齐） | 原文不会有句；必须写理由 |
| `absent` 否定式记载 | 3 | 本章未记、未讨论 | 字段内容本身即「没有」 |

26 + 18 + 8 + 3 = 55 条清单，覆盖 58 个字段（3 条 `also` 一条引文挂两个字段）。

注意「3」是**新登记**的未载字段数，不是未载字段总数。`status.py` 另有一套否定式检测
（字段内容写着「未载／未记／未给／未说明」），实测命中 20 个，与登记的 3 个去重（重叠 1）后共 **22** 个。
人工登记与机械识别汇进同一本账，不各记各的。
全部判定逐条留在 `03-processing/ch01-prehistory/evidence-gap.yaml`，每条带行号、逐字句与理由。

**为什么必须分出第三类。** 「威尔逊与托姆森的分工」这种字段，原文不会写「两人如何分工」——它只会分别记两人做了什么，分工是编者看出来的。
要求它给证据，唯一能交出的就是一条被曲解的引文。`editorial_fields`（契约 §7.1）就是给这类字段的第三本账：
不计入覆盖率、不参与降级、必须写理由、字段名必须真实存在，且**不能同时又出现在证据里**（那就是既当事实又当编纂）。

### 9.3 第二次核算：绿了

| 项 | 第一次 | 第二次 |
|---|---|---|
| 引文 / 证据行 / 判读记录 | 46 / 46 / 46 | **72 / 72 / 72** |
| 有证据字段 | 126（62%） | **173（86%）**（补建第 14 卡后 196/226，87%） |
| 无证据但已声明 | 18 | **29** |
| 无证据且未声明 | 40 | **0** |
| 声明高于派生的卡 | 12 | **0** |

三类互斥相加才等于字段总数（补建卡前 202，补建后 226）：196 有证据 + 30 无证据但已声明 + 0 无证据未声明。
第一次的账曾经出现 `173+30≠202` 的假象——有的字段既被证据支持、内容里又带一句「本章未记」，被算了两遍。口径分开才算得平。

补的 26 条引文全部**回原文摘句**，不是改写卡片去迁就引文。有两处是反过来的：卡片记错了，改的是卡。

- 手斧「择偶说」原写「由上一条推得」，但原文 L46 直陈「手斧可能是男性用来寻找另一半的展示品」——卡片误记为推论，已改为「原文直陈为另一种推测」。
- 绳文陶罐「收藏」原写「图1.05 版权署 The British Museum」，把**图片版权**当成了**藏品归属**。已改为「本章未记收藏机构与编号」，版权行降为附注。

### 9.4 自检：17 项，其中 6 项专测编纂判断

`selftest_evidence.py` 注入 17 种篡改，全部被拒。前 11 项针对证据表与判读台账（引文改一字、field 不存在、claim_scope 越界、source_id 错、重号、删行、证据清空、claim_ids 写假字段、stance 越界、判读缺失、真数据不误报）。

后 6 项专测 §7.1 这个新入口——它是唯一能让字段不降级的地方，所以最该被反测：

| 注入 | 应报 |
|---|---|
| 登记卡上不存在的字段 | `EDITORIAL_UNKNOWN_FIELD` |
| kind 不是两类之一 | `EDITORIAL_KIND` |
| 不写理由 | `EDITORIAL_NO_REASON` |
| 有证据的字段登记成编纂判断 | `EDITORIAL_CLAIMED` |
| 登记指向不存在的卡 | `EDITORIAL_ORPHAN` |
| **删掉证据后登记，卡应回升** | 正例：`unverified → source_backed` |

最后一条是机制存在的理由。它不成立，整个 §7.1 就是空转：登记了却不生效，等于白记一本账。

## 10. 已知缺口（不掩盖）

| 缺口 | 现状 | 为什么不现在补 |
|---|---|---|
| 本书书名与版本未定 | `citation` 写作"设计史（书名与版本待确认）"，登记表标 `unverified` | 文件里没有书名页与版权页；据内容反推版本就是猜（Q12） |
| 印刷页码缺失 | `location` 用段落锚点 + 行号，页码留空 | MinerU 导出无页码；在拿到纸质版前不写页码级引注（Q11） |
| `family`、`archive` 无字段字典 | 原契约只给了中文分组 | 补一套 snake_case 等于我替原契约立规；第一章也用不到这两类 |
| 子类词表仍未验证 | 全部 `proposed`（已按第一章增 6 个） | 一章只说明槽位有人用，不说明划分正确 |
| 岩画批 6 张卡无关系 | **2026-12-03 已解**：补 `bears`／`attested_at` 后五处遗址各一条边 | 类别到遗址的关系，四个近邻谓词都表达不了（否决理由见 `predicate_bounds.bears`）；图像层仍未建卡，故 `instance_of` 不能用（Q22 parked） |
| 4 张卡无关系 | 兰代尔斧、绳文陶器、利基、威尔逊 | 前两张本章没有可挂端点；后两张的正确端点属 event / publication，本章建不出（见 8.5） |
| 器型与单件不分 | 4 张 work 卡只有候姆皋弓有单件证据 | 检测器只认显式器型词，认不出的靠人工；分轴方案见 Q15 |
| 一张卡带跨层编年边 | **2026-12-02 已解**：手斧改 `belongs_to` 阿舍利工业，工业层内走 `follows` | 保留了原文的「工业晚于工业」，没有硬套 `instance_of` |
| INFO-KU 八份示范稿结构不兼容 | 全部判 `LINEAGE.OTHER` 拒收 | 那套卡把 `topic_memberships`/`primary_theme` 写进元数据，与"结构不预设"冲突 |
| 关系表与镜像不同步（旧卡） | 13 篇有表、8 篇有镜像 | 已裁"表为准"，但旧卡不重写；新卡两处一致 |

## 11. 六步路线

1. **类型与字段适配** ← 已完成
2. **具体知识元适配**（实例契约 + 门禁 + 真实卡批量适配）← 已完成
3. **摄入章节 → 建卡 → 用真实材料反推类型与谓词** ← 第一章已完成（21 卡 / 116 引文）
4. **类型边界审查与发现** ← 已完成（5 张越界、3 处规则修正、9+3 自检）
5. **证据层** ← 已完成（9 列 / 判读台账 / 状态派生 / 17 项自检）；证据覆盖 287/357 字段（80%），余 70 个按「编纂判断／未载」声明，**无证据且未声明 0**
6. **补建工业卡 + 岩画批** ← 已完成（第 14 卡 `procedures/acheulean-industry`；第 15–20 卡为岩画批，Q10 已裁，段落覆盖 39%→63%）
   - 岩画批的实际做法与早期计划不同：早期计划按「阿杰尔高原 → 拉斯科 → 阿尔塔米拉」逐址建卡，Q10 裁决后改为「类别卡 1 张 + 有独立陈述的遗址 5 张」，名录式地名（拉斯科、阿尔塔米拉等）不建卡
   - s02（语言发端）、s03（迁徙理论）整节未覆盖，属"理论史"；建卡前先定这两节是否属本库收载范围
   - 每进一批卡，`audit_boundary.py` 与 `discover_types.py` 都要重跑——类型缺口只有在新材料里才显形

7. **关系层导出** ← 已完成（`06-graph/`：23 条唯一边、13 条独立关系事实、10 对互反对、0 个悬空端点、2 行占位行）
   - 去重口径：一条边在 frontmatter 与关系表各写一次，按「主体+谓词+目标」合成一条，两处来源都留在 `declared_in`
   - 占位行（`（无）` / `（暂无可连端点）`）单列成清单，既不当边也不丢——它们是「本卡无关系」的显式声明
   - 互反对不靠逆谓词表：38 个谓词没有一条登记 `inverse_of`，硬编码等于编造；改为从数据里找「A→p→B 且 B→q→A」，只标记不折叠
   - 谓词不够时补谓词，不借谓词：岩画批五处遗址与类别之间一句话都连不上，2026-12-03 补 `bears`／`attested_at`（`predicate_bounds` 记了四条否决理由），`instance_of` 因域不含 place 且「实例是图像不是遗址」而未动
   - 悬空端点不再手工兜底：导出时写 `dangling-queue.yml` 并自动生成**待建卡骨架**（只预填类型/来源/行号/逐字引文），骨架留在 `03-processing/`，`--promote` 过门禁才准进库

每章的收尾动作是固定的：`check_instance` → `audit_boundary` → `check_questions` → `verify_quotes` → `check_evidence` → `status` → `coverage` → `export_relations`，八张账都过才算读完一章。
