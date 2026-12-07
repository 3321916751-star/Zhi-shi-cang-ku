# 第五步：证据层补齐报告

> 日期：2026-12-01
> 依据：`D:/知识库/知识蒸馏系统搭建手册.md` §6.1–6.5；`00-config/evidence-adaptation.yaml`
> 判据：脚本可跑、账可复算、篡改必被拒。**不写字数，只写能复核的数。**

---

## 1 一句话

证据层从「零」补到「可运行」：46 条引文全部登记成 9 列证据行，46 条判读记录逐条回卡校验，
状态由脚本算出而非手写。第一次核算的结果是 **202 个字段里 126 个有证据（62%）**，
余下 58 个没有证据、18 个是「本章未载」类声明——12 张卡因此从 `source_backed` 掉到 `unverified`。

这是这一步唯一诚实的结论：**卡里三分之一的字段，写得出，证不出。**

---

## 2 新增了什么

| 文件 | 性质 | 作用 |
|---|---|---|
| `00-config/evidence-adaptation.yaml` | 手写决策 | 9 列规则、claim_scope 五级、独立性六组、claim 粒度、状态派生、无证据字段政策、4 条判读先例 |
| `04-knowledge/evidence/<type>/<slug>.yaml` | 生成物 | 13 份证据表，46 行 |
| `04-knowledge/evidence/_review.yml` | 手写判读 | 46 条证据的 claim_ids 与 stance |
| `03-processing/ch01-prehistory/evidence-fill.yaml` | 手写判读 | 46 条「引文 → 主支持字段 + claim_scope」及 4 条争议理由 |
| `scripts/build_evidence.py` | 机械 | 从卡片生成证据骨架，`--fill` 写入判读，重跑不覆盖人工值 |
| `scripts/check_evidence.py` | 门禁 | 9 列 / 字段回卡 / 引文回原件 / 判读台账合法 |
| `scripts/status.py` | 派生 | 逐字段算状态，整卡取最低，`--fix` 才写回 |
| `scripts/selftest_evidence.py` | 反向自检 | 11 个注入篡改，全部必须被拒 |

`gate.py` 从四道门加到六道：卡结构 → 边界 → 引文 → **证据** → **状态** → 覆盖。

---

## 3 两处落地决定（都写进契约，附理由）

### 3.1 `field` 用卡上的中文路径，不改写 snake_case

手册只写了「field」三个字，没规定形态。取 `基本信息/年代` 这种「字段组/项目」双段路径，原因：

- 卡上真实存在这两个字符串，脚本能回卡核对，查不到即 E；
- 若改成 `date_range` 之类，就得凭空造一套「中文项目 → 英文键」映射，那是我编的对应关系；
- 顺带解决了一个隐患：字段名一旦漂移（卡改了项目名），证据行会立刻报错，不会静默失效。

### 3.2 `ku_id` 与 `independence_group` 在表头声明一次

一个证据文件只服务一张卡、一个来源组，逐行重复 46 次只会制造抄写错误。
门禁在读取时继承，缺了才算缺列。这一点第一次实现时做错了——把继承当成缺列，导致 46 行全被判缺列并跳过后面的引文比对；已修，并留了自检覆盖。

---

## 4 为什么必须有判读台账

第一版只按「证据行的 field」算覆盖，结果是 **44/202（22%）**。这不是因为卡错了，而是因为一条原文句子往往同时支持五六个字段：

> 「在苏格兰，考古学家丹尼尔·威尔逊（1816—1892年）以三时代系统为依据，在丹麦国家博物馆模仿了托姆森的古器排列方式」

一句话同时给出姓名、生卒、地域、身份、依据、行为。若每个字段复制一行证据，evidence 数量会翻五倍——看起来证据很足，实际只有一句。

所以范围写进 `_review.yml` 的 `claim_ids`，行数保持等于真实句数。覆盖率随即从 22% 升到 62%，**没有新增任何一条引文**。

这条设计也留了后门：`claim_ids` 若乱写，覆盖率会虚增。所以门禁对每个 claim_id 回卡核对，写一个卡上没有的字段即 E；自检里专门注入了这一种篡改。

---

## 5 账

| 卡 | 有证据字段 / 总字段 | 派生状态 | 无证据字段数 |
|---|---|---:|---:|
| persons/christian-jurgensen-thomsen | 10/14 | unverified | 4 |
| persons/daniel-wilson | 10/13 | unverified | 2 |
| persons/louis-leakey | 7/9 | unverified | 1 |
| places/olduvai-gorge | 8/13 | **source_backed** | 0 |
| procedures/aurignacian-industry | 10/18 | unverified | 8 |
| procedures/levallois-technique | 8/13 | unverified | 3 |
| procedures/oldowan-industry | 11/20 | unverified | 8 |
| terms/composite-tool | 12/17 | unverified | 4 |
| terms/three-age-system | 8/18 | unverified | 9 |
| works/acheulean-handaxe | 9/19 | unverified | 8 |
| works/holmgaard-bow | 14/16 | unverified | 1 |
| works/jomon-pottery | 10/16 | unverified | 6 |
| works/langdale-polished-axe | 9/16 | unverified | 4 |

合计：字段 126/202 有证据；无证据 58；「本章未载」类声明 18；**只有奥杜韦峡谷一张卡经得起逐字段核算**。

---

## 6 58 个无证据字段怎么处理

不补假证据。按三类判定，每一类动作不同：

| 类型 | 判据 | 动作 |
|---|---|---|
| **A 原文有句、未摘** | 回原文该卡所属段落，能找到逐字支持该字段的句子 | 摘为新引文 → `verify_quotes` → 加证据行 → 重跑 status |
| **B 编纂判断** | 字段内容是写卡时的归纳、通译、异写说明、分工判断，来源不会这么写 | 标 `not_a_factual_claim`；不计入事实覆盖，但也不冒充证据 |
| **C 来源未直陈** | 卡片自己已标「推测」「由上一条推得」 | 保持 unverified，等外部来源；不许用邻近引文顶替 |

初步扫过一遍，三个典型：

- `works/acheulean-handaxe` 的「基本信息/材质」「创作过程/取材」「评价与研究/用途」——原文 L42–46 同段有对应句子，属 A 类，最该先补；
- `works/acheulean-handaxe` 的「评价与研究/择偶说」——卡片写着「由上一条推得」，属 C 类，**永远不会有原文证据**，只能保持 unverified；
- `terms/three-age-system` 的「评价与研究/本书立场」——是写卡人对本书态度的归纳，属 B 类。

A 类是下一批的主要工作量：58 个字段里估计有 30 余个能靠回原文摘句解决。

---

## 7 状态门为什么是红的

`status.py` 返回非零，`gate.py` 判「状态派生」未过。原因只有一个：**12 张卡的 `evidence_status: source_backed` 高于核算结果**。

只有两条路，没有第三条：

1. **补证据**（推荐）：把 A 类字段的引文补上，状态自然回到 `source_backed`；
2. **降级**（`python scripts/status.py --fix`）：承认这些字段证不出，卡改为 `unverified`，等有证据再升。

不建议第三条：为了让门变绿而把字段内容删掉、或把内容改写成能对上引文的样子。那是把证据层做成装饰。

**注意**：本章全部 13 张卡来自同一本书、同一个 `independence_group`，所以即使全部补完证据，上限仍是 `source_backed`。`partially_verified` 需要第二个独立性组——本章不存在，不追。

---

## 8 自检

`python scripts/selftest_evidence.py` → **11/11**

| # | 注入的篡改 | 结果 |
|---|---|---|
| 0 | 真数据原样（反例，不得误报） | ERROR 0 ✓ |
| 1 | 引文改一字 | `EVID.QUOTE_NOT_IN_CARD` + `NOT_IN_SOURCE` |
| 2 | field 换成卡上没有的 | `EVID.FIELD_UNKNOWN` |
| 3 | claim_scope 越界 | `EVID.SCOPE_INVALID` |
| 4 | source_id 指向别处 | `EVID.SOURCE_MISMATCH` |
| 5 | evidence_id 重号 | `EVID.ID_DUP` |
| 6 | 删掉一行证据 | `EVID.UNCOVERED_QUOTE` |
| 7 | 证据清空 | 派生掉到 `unverified` |
| 8 | claim_ids 写卡上不存在的字段 | `EVID.REVIEW_UNKNOWN_CLAIM` |
| 9 | stance 写 `proven` | `EVID.REVIEW_STANCE_INVALID` |
| 10 | 删掉一条判读记录 | `EVID.REVIEW_MISSING` |

第 8 条最关键：它堵的是「靠写宽 claim_ids 把覆盖率刷上去」。

---

## 9 待裁决（已进契约 open_questions）

| 编号 | 问题 | 当前默认 |
|---|---|---|
| Q17 | 一个字段行内含两个互不支持的断言时，是否必须拆成 `.2` | 暂不强制，按 partial 计 |
| Q18 | 「本章未记载 X」能否以「全章无此内容」作证据行 | 不允许，留 unverified |
| Q19 | 图注与正文描述是否算同一证据 | 算同一来源不同位置，不构成第二来源 |

---

## 10 下一步

1. 补 A 类引文（约 30 余个字段），每补一条都要过 `verify_quotes` 与 `check_evidence`；
2. 补完重跑 `status.py`，看 12 张卡能否回到 `source_backed`；
3. 仍证不出的字段按 B / C 分类标记，不要再试图「想办法让它有证据」；
4. 证据层稳定后，才轮到 `graph.py`（关系去重导出）与 `structure/`（知识发现）——现在只有 9 条边、13 个 KU，做那两层只会产出空图。
