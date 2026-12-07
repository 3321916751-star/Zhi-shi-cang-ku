# 手册对照核对：哪一步没有完成

> 核对对象：`D:/知识库/知识蒸馏系统搭建手册.md`（下称「手册」）
> 被核对对象：本工程 `my-agent/`
> 核对日期：2026-12-01
> 判据：文件是否存在（`ls`）、内容是否出现（`grep` 命中数）、脚本是否能跑。**不凭印象判完成。**

> **状态更新（2026-12-02）**：本文「第 4 步证据未做」及第 6 节的建议 1–3 已于当日完成
> （9 列证据表、判读台账、状态派生、11→17 项自检，覆盖 173→196/226 字段）。
> 最新运行核查与剩余步骤见 `system-run-2026-12-02.md`，以该文为准。

---

## 0 一句话结论

手册的七步搭建里，**前三步（分类、字段、关系）已落地，第四步「证据」整层未建**；
其后的判读、状态派生、派生重建、知识发现、呈现，因为没有证据层，全部连带未做。
流程九层中，**④⑤⑥⑧⑨ 五层为空**。

不是「做得不好」，是「链条在这里断了」：卡片里的 `evidence_status: source_backed` 目前是**手写的声明**，
不是由证据算出来的结果——这违反手册 P5「证据状态是派生的，不是填的」。

---

## 1 搭建七步

| 步 | 手册要求 | 工程实际 | 判据 | 结论 |
|---|---|---|---|---|
| 1 分类 | 15 类 + 子类 + 角色 + 准入四问 | 10 类（PNP 九类 + publication），子类 50 余个全标 `proposed`，准入四问落在 `decisions.yaml` | `01-domain/ku-types.yaml`；`grep -c "status: proposed"` | **部分**：类型可用，子类未锁定；`family`/`archive` 无字段字典 |
| 2 字段 | 元数据 14 项 + 内容五节 + 各类字段组 | 161 类型专有字段 + 56 公共字段，拆「可建卡 7 / 可升级 6」，顶层键白名单 11 个 | `01-domain/ku-field-contract.md`、`02-instance/instance-schema.yaml`（38 校验码） | **完成** |
| 3 关系 | 谓词表 + domain/range + 关系区写法 | 93 谓词全部补 domain/range（原 30 个为空）；实测 41 个在用；13 卡 9 条真边 | `02-instance/observed-relations.yaml`、`00-config/boundary-rules.yaml` | **部分**：词表达标，缺去重导出与逐边判读 |
| 4 证据 | 9 列证据表 + `claim_scope` + 独立性组 + 状态派生 | **`evidence_id` 0 命中、`claim_scope` 0 命中、`independence_group` 0 命中、`04-knowledge/evidence/` 不存在** | `grep -rl` 三个关键词均返回空 | **未做** |
| 5 工作流 | 五个语义任务（阅读提炼/补足/验证/发现/呈现） | 只跑通「阅读提炼」一条：ingest → scan → decisions → 建卡 → verify → coverage | `03-processing/ch01-prehistory/process/log.md` | **部分**：1/5 |
| 6 发现 | KU→Topic→Theme→Dimension→Domain | `04-knowledge/structure/` 不存在；`discover_types.py` 做的是**类型**发现，不是知识结构发现 | `ls 04-knowledge/structure` → 缺失 | **未做**（且存在命名混淆，见 §4） |
| 7 门禁 | 脚本检查 + 语义审阅 + 放行顺序 | 四道机械门（卡结构/边界/引文/覆盖）+ 三个反向自检，`gate.py` 一条命令；**无语义判读门禁** | `python scripts/gate.py` → 全部通过 | **部分**：机械达标，语义门禁缺 |

---

## 2 流程九层（手册 §3.2）

| 层 | 应有产物 | 实际 | 结论 |
|---|---|---|---|
| ① 来源 | `registry` + 副本 + 哈希 | `02-sources/sources.yaml`（sha256 锁定）、`raw.md` | ✅ 完成 |
| ② 转写 | 覆盖检查 + 收尾检查 | **无 `verify_fullmd.py`，无 `content_list_v2.json`**；MinerU 直出 md 直接当原件 | ❌ 未做 |
| ③ 提炼 | 消歧 → 角色 → 类型 → 准入 → 建卡 | 72 候选 → `decisions.yaml`（建 13 / 缓 22 / 排 37）→ 13 卡 | ✅ 完成（首轮） |
| ④ 证据 | 9 列证据表 | `04-knowledge/evidence/` 不存在 | ❌ 未做 |
| ⑤ 判读 | `_review.yml` / `_claim_reviews.jsonl` / `_support_bundles.yml` | 三个文件均不存在 | ❌ 未做 |
| ⑥ 状态 | `status.py` 先报告后 `--fix` | **`status.py` 不存在**；卡上状态手填，`check_instance.py` 只校验「不超上限」 | ❌ 未做（部分替代） |
| ⑦ 关系 | `graph.py` 去重 → `relations.json` / `graph.html` + `_relation_reviews.jsonl` 放行 | 有边、有 domain/range 校验、有边界审计；**无去重导出、无逐边放行台账** | ⚠️ 部分 |
| ⑧ 结构 | `structure/` 五层涌现 | 目录不存在 | ❌ 未做 |
| ⑨ 呈现 | `_index.json` / `graph.html` / `06-ui-preview` | 三者均不存在 | ❌ 未做 |

---

## 3 实操清单第 0–10 步

| 步 | 内容 | 结论 | 证据 |
|---|---|---|---|
| 0 | 环境（Python + PyYAML，根目录跑） | ✅ | `gate.py` 可跑 |
| 1 | 登记来源 | ✅ | `sources.yaml`，sha256 已锁 |
| 2 | 转写检查 `verify_fullmd.py` | ❌ | 脚本缺失；`counts.anomalies: 6` 记了但未逐条处置 |
| 3 | 阅读提炼 + 分类账 | ✅ | `decisions.yaml` 72 个候选全部有处置 |
| 4 | 登记证据 9 列 | ❌ | 0 命中 |
| 5 | 语义判读三件套 | ❌ | 0 文件 |
| 6 | 状态派生 `status.py` | ❌ | 脚本缺失，状态为手填 |
| 7 | 重建派生 `index` / `graph` / `structure_build` | ❌ | 三个脚本全缺，三个产物全缺 |
| 8 | 检查（unittest + check_pipeline + semantic_review） | ⚠️ | 有 `gate.py` 与 3 个 `selftest_*.py`；**`scripts/test_*.py` 数量为 0** |
| 9 | 知识发现（攒 20 KU） | ❌ | 13 KU 未到阈值，且结构层脚本与目录都没有 |
| 10 | 审阅与补足 | ❌ | 无补足记录，无 `origin: external` 痕迹 |

---

## 4 三处「看着做了、其实没做」的地方

### 4.1 状态是声明的，不是派生的

13 张卡全部写着 `evidence_status: source_backed`。
`check_instance.py:402-408` 只做两件事：声明**高于**结构上限报 E，**低于**上限报提示，并明写「脚本不代判」。

手册 P5 与 §6.4 要求逐陈述 → 证据 → 字段 → 整卡取最低。现在缺了最前面的「逐陈述」和「证据」两级，
所以这个 `source_backed` 的真实含义是「作者认为它被来源支持」，而不是「证据链核算出来它被支持」。
**这是当前最实质的偏离。**

### 4.2 `discover_types.py` 不是知识发现

手册第九章的「发现」是 KU → Topic → Theme → Dimension → Domain，产物在 `structure/`。
`discover_types.py` 做的是**类型层缺口**（空类型四分类、识别器盲区），产物在 `05-audit/type-discovery.md`。
两者名字都带「发现」，物完全不同。手册第 6 步与第 9 步**均未开始**。

### 4.3 `claim_scope` 的语义有，字段没有

`AGENTS.md` 第四节「证据四问」第 4 问写着「到哪里为止——支持『时间』未必支持『因果』」。
这正是 `claim_scope` 要装的东西，但整库没有这个字段，这类判断只能散落在散文里，无法机械核对。

---

## 5 已确认达标、不必回补的偏离

以下与手册不同，但是**有意替换**，不算未完成：

| 手册 | 本工程 | 替换理由 |
|---|---|---|
| `01-rules/` 25 个 md | `00-config/` 3 个 yaml | 手册是规则文档集；本工程把「手写决策」与「生成契约」分离，改规则只改 3 个文件，其余可整目录重建 |
| 15 类 | 10 类 | 取自 PNP 九类 + `publication`；设计史用不上家族/文明/政治主体等颗粒度，硬凑会造空卡 |
| `04-processing/catalog/` | `03-processing/<doc>/decisions.yaml` | 功能等价：逐对象 admit/defer/exclude + 四问 + 理由 |

---

## 6 依赖顺序：该先补哪一步

证据层是唯一的地基，其余四层都挂在它下面：

```
④ 证据 9 列  ──→ ⑤ 判读三件套 ──→ ⑥ status 派生 ──→ ⑦ 关系放行/图谱 ──→ ⑧ 结构涌现 ──→ ⑨ 呈现
   （断点在这）
```

建议顺序：

1. **先建 9 列证据表**（`04-knowledge/evidence/<type>/<slug>.md`），字段直接从现有卡片迁移：
   `original_quotes[].source_span` → `source_span`，`doc_id` → `source_id`，`sentence_summary` → 对应的 `field`。
   这一批 13 卡 × 51 条引文，`evidence_id` 按 `evd-<slug>-<NNN>` 生成。
2. **补 `claim_scope`**。本章全是原书直接陈述，绝大多数应为 `basic_fact` / `source_claim`；
   凡属「某某认为」的评价句（如手斧象征说）必须是 `interpretive_claim`。
3. **再上 `status.py`**：逐陈述算状态，与手填值比对，差异为 0 才算把 P5 补回来。
   注意本章只有 1 个来源、1 个独立性组，**任何卡都不可能超过 `source_backed`**——这是正确结果，不是缺陷。
4. 之后才谈 `graph.py` 去重导出与 `structure/` 涌现。

`⑦` 与 `⑧` 现在做没有意义：边只有 9 条，KU 只有 13 个（阈值 20），做了也是空图。

---

## 7 与手册正面冲突、必须由人裁决的一条

手册 §6.2 规定「单源一律封顶 `source_backed`」。本章 13 张卡全部单源——
即无论证据层补得多完整，这一章的状态上限就被锁死在 `source_backed`，
`partially_verified` 必须等第二个独立性组进来（另一本书、权威档或独立网页）。

**这不是待修问题，是待确认的口径**：如果期望本章出现 `partially_verified`，那么缺的不是脚本，是第二来源。
