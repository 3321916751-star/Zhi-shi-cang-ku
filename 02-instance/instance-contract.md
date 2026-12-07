# 具体知识元 · 实例契约

> 生成物，勿手改。来源：`00-config/instance-adaptation.yaml` + `01-domain/ku-types.yaml`。
> 生成时间：2026-12-03 01:07　校验码 52 条　谓词 97 个　类型 10 个

类型层回答「有哪些类型、每类有哪些字段」；本契约回答「**一张具体的卡怎样才算成立**」。

---

## 1 血统

接受 **pnp**，拒收 **info-ku**。

- 理由：D:/知识库 的 18 篇 PNP 卡用 9 个顶层键；INFO-KU 那 8 份示范卡用 20 个以上 （tags、primary_domain、primary_theme、topic_memberships、hierarchy_scope_note…）。 后者与 H1「任何类型不得新增元数据字段」直接冲突；且把 Topic/Theme/Domain 写进卡内，会让主题结构随单卡漂移，与"结构由语义涌现、不预设"相悖。
- 代价：放弃 v2 的 tags / domain 检索便利。若第三步确需主题归属， 写入卡外的结构文件并只留 slug 引用，不在卡内新增键。

实测依据：
- 18 篇 PNP 卡顶层键实测：title/name_en/type/evidence_status/sources/created/updated/process_ref/relations
- 8 份 INFO-KU 卡顶层键实测：含 tags/topic_memberships/primary_theme 等 12 个 PNP 没有的键

## 2 顶层键白名单

| 类别 | 键 |
|---|---|
| 必填 | `title` · `name_en` · `type` · `evidence_status` · `sources` · `created` · `updated` |
| 可选 | `process_ref` · `relations` · `sub_type` · `tags` |

多一个即 `META.UNKNOWN_KEY` ERROR；少一个即 `META.REQUIRED` ERROR。
以下键属于另一血统，出现即判 `LINEAGE.OTHER`：
`topic_memberships` `primary_theme` `primary_domain` `hierarchy_scope_note` `role_in_theme` `name_zh` `language_original` `translation_status`

**扩展口子**：`sub_type` 与 `tags` 是类型层保留的合法入口，不算新增字段。
`sub_type` 必须落在下表词表内（不在则 `META.SUBTYPE_UNKNOWN`）；`tags` 只能是简短的字符串列表。
被禁止的不是这两个键，而是把 Topic / Theme / Dimension 结构搬进卡内——那会让知识发现层的结构随单卡漂移。

| 类型 | 子类词表（全部 proposed，未经验证） |
|---|---|
| `person` | `designer`、`craftsman`、`entrepreneur`、`educator`、`critic`、`patron`、`engineer`、`scholar` |
| `family` | `dynasty`、`family_firm` |
| `institution` | `school`、`company`、`factory`、`museum`、`association`、`government_body`、`workshop` |
| `place` | `city`、`building`、`factory_site`、`exhibition_venue`、`district`、`site` |
| `work` | `furniture`、`graphic`、`typeface`、`product`、`interior`、`textile`、`ceramics`、`metalwork`、`glass`、`vehicle`、`exhibition_design`、`tool`、`weapon`、`vessel` |
| `publication` | `periodical`、`monograph`、`catalogue`、`trade_catalogue`、`annual`、`manual` |
| `archive` | `drawing`、`manuscript`、`correspondence`、`contract`、`photograph`、`sample_book` |
| `term` | `style`、`technique`、`material`、`craft_terminology`、`professional_title`、`periodization` |
| `procedure` | `craft_process`、`manufacturing`、`commissioning`、`pedagogy`、`printing` |
| `event` | `exhibition`、`competition`、`founding`、`reform`、`strike`、`commission` |

## 3 正文骨架

```text
---
title / name_en / type / evidence_status / sources / created / updated
[process_ref]  [relations]
---

## 内容

### 描述            ← 中文段 + English 段，句末标 (S1–S3)

### <类型字段组>     ← 三列表格：项目 | 内容 | 依据

## 关系与证据

### 关系记录         ← 三列表格：方向与关系 | 关联知识元 | 语境与证据
```

字段表「依据」列不得为空：空着等于这一行没有来源，属编造嫌疑（`EVID.BASIS_EMPTY`）。

## 4 来源对象

| 子键 | 要求 | 说明 |
|---|---|---|
| `citation` | 必填 | 可定位的责任者 + 题名 + 版本/出处 |
| `location` | 必填 | 页码 / 行号 / 档号；只写「见原书」不算 |
| `sentence_summary` | 必填 | 这条来源支撑了什么断言 |
| `evidence_ref` | 建议 | `doc_id` / `source_file` / `source_span`，用于回查 |
| `original_quotes` | 全卡至少一条 | 单条 ≥ 15 字符，且必须是原文 |

引文与摘要几乎相同 → `SRC.MIMIC` ERROR（H3：不得把句意摘要反译成引文）。

### 独立性

- 分组键：归一化 citation（去标点空白、截前 120 字符）
- 规则：同一 citation 多次登记只算一个独立组；同一来源的不同页码不算第二来源
- 实测陷阱：01 号卡 8 条来源、7 段引文，归一后只有 2 个独立来源（Haskell 1980、Hope 2002）， 其余是同一本书的不同章节与页码。

| 域名类别 | 可支撑 | 域名 |
|---|---|---|
| `authority` | 外部核验 | *.gov · *.gov.* · *.edu · *.ac.* · worldcat.org · viaf.org · getty.edu · si.edu · metmuseum.org · britishmuseum.org · catalogo.fondazionezeri.unibo.it |
| `repository` | 仅指向，不算著录 | archive.org · gallica.bnf.fr · books.google.com |
| `open_reference` | 不可作终局依据 | wikipedia.org · *.wikipedia.org · *.fandom.com |

## 5 状态怎么算

| 情形 | 结构上限 |
|---|---|
| no_source | `unverified` |
| no_quote_anywhere | `unverified` |
| one_group | `source_backed` |
| two_plus_groups | `partially_verified` |
| two_plus_groups_with_authority | `externally_verified` |

声明高于上限 → `META.STATUS_OVERCLAIM` ERROR；低于上限 → `META.STATUS_UNDERCLAIM` INFO。
原契约按「逐条陈述取最低值」定状态，低声明合法，脚本不自动升级。

## 6 类型路由

**R1　`archive` → `publication`**（动作：propose，命中阈值 2/5）

| 信号 | 判据 |
|---|---|
| `isbn` | `97[89][-\s]?[0-9][-\s0-9]{8,}[0-9Xx]` |
| `publisher_word` | `(出版社|Press|Verlag|Éditions|Editions|University Press|Publishing)` |
| `edition_word` | `(\bed\.|edition|reprinted|版\b|第[一二三四五六七八九十0-9]+版)` |
| `periodical` | `(\bvol\.|\bno\.|\bpp\.\(?\s*(19|20)\d{2}|ISSN)` |
| `isbn_field` | frontmatter 存在字段 `isbn` |

原 PNP 体系把书、图录、期刊放在 archive 下；本系统第一步已引入 publication。 出版物若仍记 archive，会让 publication 类型永远空置，并把"已刊出版物"与 "未刊档案"混为一类——这两类在证据独立性上完全不同。

边界规则：已刊行、有出版者与版次的出版物流通物 → publication； 未刊书信、账册、合同原件、登记簿、机构文书 → archive； 已刊史料汇编（书信集、文献集）→ 倾向 publication，但因含原始文本， 需在 publication 卡内用 contents 说明所含档案，不得因刊行而抹去档案属性。

## 7 关系谓词

登记 97 个（含反向与拟增）。别名 4 组，出现即 WARN。

两端类型约束全部来自 `00-config/boundary-rules.yaml`：已约束 97 个，缺约束 0 个。原契约只给了部分谓词定义域，缺的那些等于没有边界。

| 谓词 | 中文 | 反向 | 定义域 → 值域 | 同层 | 状态 |
|---|---|---|---|---|---|
| `created_by` | 由…创作 | `creator_of` | work,publication → person,institution | — | observed |
| `creator_of` | 创作了 | `created_by` | person,institution → work,publication | — | observed |
| `commissioned_by` | 受…委托 | `commissioner_of` | work → person,institution | — | observed |
| `commissioner_of` | 委托了 | `commissioned_by` | person,institution → work | — | proposed_inverse |
| `located_at` | 位于 | `location_of` | work,institution,place → place | — | observed |
| `location_of` | 所在地包含 | `located_at` | place → work,institution,place | — | observed |
| `contains` | 包含 | `contained_in` | family,archive,institution,place → person,work,archive,place | — | observed |
| `supported_by` | 受…支持 | `supports` | person,institution,work,publication → person,institution | — | observed |
| `contributed_by` | 有…参与 | `contributed_to` | work,publication,event → person,institution | — | observed |
| `has_participant` | 参与者 | `participated_in` | event → person,institution | — | observed |
| `participated_in` | 参与了 | `has_participant` | person,institution → event | — | observed |
| `has_subject` | 题材为 | `subject_of` | work,event → person,term,event,place,work | — | observed |
| `subject_of` | 是…的题材 | `has_subject` | person,term,event,place,work → work,event | — | observed |
| `cites` | 引用 | `cited_by_alias` | publication,archive,work → publication,archive | — | observed |
| `published_by` | 由…出版 | `publisher_of` | publication,archive → institution | — | observed |
| `compiled_by` | 由…编纂 | `compiler_of` | publication,archive → person,institution | — | observed |
| `friend_of` | 与…为友 | `friend_of` | person → person | — | observed |
| `spouse_of` | 配偶 | `spouse_of` | person → person | — | observed |
| `trained_by` | 受…训练 | `trained` | person → person,institution | — | observed |
| `advised_by` | 受…指导 | `advised` | person → person | — | observed |
| `introduced_by` | 由…引见 | `introduced` | person → person | — | observed |
| `educated_at` | 就读于 | `educated` | person → institution | — | observed |
| `employed_by` | 受雇于 | `employed` | person → institution | — | observed |
| `member_of` | 成员 | `has_member` | person → institution,family | — | observed |
| `patronized_by` | 受…赞助 | `patron_of` | person,work → person,institution | — | observed |
| `acquired_by` | 由…获得 | `acquired` | work,archive → person,institution | — | observed |
| `owned_by` | 由…所有 | `owns` | work,archive → person,institution | — | observed |
| `held_by` | 由…藏 | `holder_of` | work,archive → institution | — | observed |
| `holder_of` | 藏有 | `held_by` | institution → work,archive | — | observed |
| `influenced_by` | 受…影响 | `influences` | person,work → person,work | — | observed |
| `supplied_by` | 由…供给 | `supplied` | work → person,institution | — | observed |
| `installed_at` | 安置于 | `installation_of` | work → place | — | observed |
| `site_of_manifestation` | 体现于 | `manifested_in` | place → work,procedure | — | observed |
| `scene_of` | 发生于 | `occurred_at` | place → event | — | observed |
| `disputed_with` | 与…争议 | `disputed_with` | institution,person → institution,person | — | observed |
| `privilege_granted_by` | 由…授予特权 | `granted_privilege_to` | institution,person → institution | — | observed |
| `uses_procedure` | 采用程序 | `used_by` | work,event,institution → procedure | — | observed |
| `derived_from` | 源自 | `source_of_derivation` | work,publication → work,publication | — | observed |
| `designed_by` | 由…设计 | `designer_of` | work,publication → person,institution | — | proposed |
| `designer_of` | 由…设计（反向） | `designed_by` | person,institution → work,publication | — | proposed |
| `manufactured_by` | 由…制造 | `manufacturer_of` | work → person,institution | — | proposed |
| `manufacturer_of` | 由…制造（反向） | `manufactured_by` | person,institution → work | — | proposed |
| `distributed_by` | 由…经销 | `distributor_of` | work,publication → institution,person | — | proposed |
| `distributor_of` | 由…经销（反向） | `distributed_by` | institution,person → work,publication | — | proposed |
| `published_in` | 刊载于 | `publishes` | work,archive → publication | — | proposed |
| `publishes` | 刊载于（反向） | `published_in` | institution,person → publication | — | proposed |
| `exhibited_at` | 展出于 | `exhibited` | work → place,institution | — | proposed |
| `exhibited` | 展出于（反向） | `exhibited_at` | place,institution → work | — | proposed |
| `documented_in` | 见于 | `documents` | work,person,place,event,procedure,term,institution → publication,archive | — | proposed |
| `documents` | 见于（反向） | `documented_in` | publication,archive → work,person,place,event,procedure,term,institution | — | proposed |
| `based_on` | 取材于 | `source_of` | work,term,publication,procedure → work,term,publication,procedure | — | proposed |
| `source_of` | 取材于（反向） | `based_on` | publication,archive → work,person,place,event,procedure,term | — | proposed |
| `part_of` | 属于 | `has_part` | work,place,institution,archive → work,place,institution,archive | 严格 | proposed |
| `has_part` | 属于（反向） | `part_of` | work,place,institution,archive → work,place,institution,archive | 严格 | proposed |
| `style_of` | 风格归属 | `styled_by` | work,person,institution → term | — | proposed |
| `styled_by` | 风格归属（反向） | `style_of` | term → work,person,institution | — | proposed |
| `restored_by` | 由…修复 | `restored` | work,place,archive → person,institution | — | proposed |
| `restored` | 由…修复（反向） | `restored_by` | person,institution → work,place,archive | — | proposed |
| `discovered_by` | 由…发现 | `discoverer_of` | place,work,archive → person,institution | — | proposed |
| `discoverer_of` | 发现了 | `discovered_by` | person,institution → place,work,archive | — | proposed |
| `named_after` | 得名于 | `namesake_of` | work,procedure,term,place,institution,event → place,person,work,term | — | proposed |
| `namesake_of` | 是…的命名来源 | `named_after` | place,person,work,term → work,procedure,term,place,institution,event | — | proposed |
| `precedes` | 早于 | `follows` | procedure,work,term,event → procedure,work,term,event | 降级 | proposed |
| `follows` | 晚于 | `precedes` | procedure,work,term,event → procedure,work,term,event | 降级 | proposed |
| `instance_of` | 属于（类） | `has_instance` | work,archive → work,term | — | proposed |
| `has_instance` | 实例 | `instance_of` | work,term → work,archive | — | proposed |
| `formulated_by` | 由…提出 | `formulates` | term,procedure → person,institution | — | proposed |
| `formulates` | 提出了 | `formulated_by` | person,institution → term,procedure | — | proposed |
| `evolved_from` | 由…演变而来 | `evolves_into` | procedure,term → procedure,term | — | proposed |
| `evolves_into` | 演变为 | `evolved_from` | procedure,term → procedure,term | — | proposed |
| `belongs_to` | 属于（工业／传统） | `includes` | work,procedure,term → procedure | — | proposed |
| `includes` | 含（器物） | `belongs_to` | procedure → work,procedure,term | — | proposed |
| `bears` | 出有（某类作品） | `attested_at` | place → term | — | proposed |
| `attested_at` | 见于 | `bears` | term → place | — | proposed |
| `contained_in` | 包含（反向） | `contains` | person,work,archive,place → family,archive,institution,place | — | derived_inverse |
| `supports` | 受…支持（反向） | `supported_by` | person,institution → person,institution,work,publication | — | derived_inverse |
| `contributed_to` | 有…参与（反向） | `contributed_by` | person,institution → work,publication,event | — | derived_inverse |
| `cited_by_alias` | 引用（反向） | `cites` | publication,archive → publication,archive,work | — | derived_inverse |
| `publisher_of` | 由…出版（反向） | `published_by` | institution → publication,archive | — | derived_inverse |
| `compiler_of` | 由…编纂（反向） | `compiled_by` | person,institution → publication,archive | — | derived_inverse |
| `trained` | 受…训练（反向） | `trained_by` | person,institution → person | — | derived_inverse |
| `advised` | 受…指导（反向） | `advised_by` | person → person | — | derived_inverse |
| `introduced` | 由…引见（反向） | `introduced_by` | person → person | — | derived_inverse |
| `educated` | 就读于（反向） | `educated_at` | institution → person | — | derived_inverse |
| `employed` | 受雇于（反向） | `employed_by` | institution → person | — | derived_inverse |
| `has_member` | 成员（反向） | `member_of` | institution,family → person | — | derived_inverse |
| `patron_of` | 受…赞助（反向） | `patronized_by` | person,institution → person,work | — | derived_inverse |
| `acquired` | 由…获得（反向） | `acquired_by` | person,institution → work,archive | — | derived_inverse |
| `owns` | 由…所有（反向） | `owned_by` | person,institution → work,archive | — | derived_inverse |
| `influences` | 受…影响（反向） | `influenced_by` | person,work → person,work | — | derived_inverse |
| `supplied` | 由…供给（反向） | `supplied_by` | person,institution → work | — | derived_inverse |
| `installation_of` | 安置于（反向） | `installed_at` | place → work | — | derived_inverse |
| `manifested_in` | 体现于（反向） | `site_of_manifestation` | work,procedure → place | — | derived_inverse |
| `occurred_at` | 发生于（反向） | `scene_of` | event → place | — | derived_inverse |
| `granted_privilege_to` | 由…授予特权（反向） | `privilege_granted_by` | institution → institution,person | — | derived_inverse |
| `used_by` | 采用程序（反向） | `uses_procedure` | procedure → work,event,institution | — | derived_inverse |
| `source_of_derivation` | 源自（反向） | `derived_from` | work,publication → work,publication | — | derived_inverse |

别名替换表：

- `influenced` → `influenced_by`
- `authored_by` → `created_by`
- `author_of` → `creator_of`
- `cited_by` → `cites`

## 8 校验码

| 码 | 级别 | 含义 |
|---|---|---|
| `META.NO_FRONTMATTER` | ERROR | 没有可解析的 YAML frontmatter |
| `META.UNKNOWN_KEY` | ERROR | 顶层键不在白名单（违反 H1） |
| `META.REQUIRED` | ERROR | 缺类型层规定的必填顶层键 |
| `META.TYPE` | ERROR | type 不在注册表枚举内 |
| `META.STATUS_VALUE` | ERROR | evidence_status 不在受控值内 |
| `META.STATUS_OVERCLAIM` | ERROR | 声明状态高于结构上限 |
| `META.STATUS_UNDERCLAIM` | INFO | 声明低于结构上限，可能可升级 |
| `META.SUBTYPE_UNKNOWN` | WARN | sub_type 不在该类型登记的子类词表内 |
| `META.TAGS_SHAPE` | WARN | tags 不是字符串列表／元素过长／重复 |
| `STRUCT.NO_CONTENT` | ERROR | 缺「## 内容」一节 |
| `STRUCT.NO_EVIDENCE` | ERROR | 缺「## 关系与证据」一节 |
| `STRUCT.NO_DESCRIPTION` | WARN | 内容节下没有「描述」子节 |
| `LANG.NO_EN` | WARN | 描述缺英文段 |
| `SRC.NONE` | ERROR | sources 为空——无来源不建卡 |
| `SRC.NO_CITATION` | ERROR | 来源缺 citation |
| `SRC.NO_LOCATION` | ERROR | 来源缺 location（页码/行号/档号） |
| `SRC.NO_SUMMARY` | ERROR | 来源缺 sentence_summary，无法说明它支撑了什么 |
| `SRC.QUOTE_EMPTY` | ERROR | original_quotes 存在但 text 为空或过短 |
| `SRC.MIMIC` | ERROR | 引文与句意摘要几乎相同，属摘要冒充引文（H3） |
| `SRC.NO_QUOTE_ANY` | ERROR | 全卡没有任何原文引文 |
| `SRC.DUP_CITATION` | WARN | 同一条 citation 重复登记，可能虚增来源数 |
| `SRC.NO_EVIDENCE_REF` | INFO | 有引文但缺 evidence_ref，无法回查文件与行号 |
| `EVID.DANGLING_S` | ERROR | 正文引用了 S5 但只有 3 条来源 |
| `EVID.BASIS_EMPTY` | WARN | 字段表某行「依据」为空 |
| `FIELD.NO_BASIS_COL` | WARN | 字段表缺「依据」列 |
| `FIELD.GROUP_UNKNOWN` | INFO | 字段组标题多数不落在类型层分组内——契约分组是骨架，实际卡按内容组织，只作提示 |
| `FIELD.GROUP_MISSING` | INFO | 类型层登记的分组未在本卡出现 |
| `REL.PRED_UNKNOWN` | WARN | 关系谓词未登记 |
| `REL.PRED_ALIAS` | WARN | 使用了别名谓词，应改主名 |
| `REL.PRED_PROPOSED` | INFO | 使用了待第三步确认的拟增谓词 |
| `REL.TARGET_MISSING` | WARN | 关系端点没有对应卡片（进入待建卡队列） |
| `REL.NO_EVIDENCE` | WARN | 关系行没有证据列内容 |
| `REL.FM_NOT_IN_TABLE` | WARN | frontmatter 镜像出现表里没有的端点 |
| `REL.NONE` | INFO | 全卡没有任何关系 |
| `PROC.NOISE` | WARN | 正文残留工作流水账用语 |
| `PROC.REF_MISSING` | INFO | 缺 process_ref，无法回溯到工作记录 |
| `PATH.FOREIGN_ABS` | ERROR | 出现他人机器的绝对路径（H4） |
| `LINEAGE.OTHER` | ERROR | 血统不符（INFO-KU v2 卡），本契约不接收 |
| `BND.DIR_MISMATCH` | ERROR | 卡片所在目录与该类型登记目录不符 |
| `BND.SUBTYPE_FOREIGN` | ERROR | 子类属于另一类型，通常意味卡片放错了类型 |
| `BND.REL_DOMAIN` | ERROR | 关系主体类型不在谓词定义域内 |
| `BND.REL_RANGE` | ERROR | 关系目标类型不在谓词值域内 |
| `BND.REL_LEVEL` | ERROR | 构成类关系跨了层（如 part_of） |
| `BND.REL_LEVEL_WARN` | WARN | 编年关系跨了层，可能是借代，须说明给哪一端断代 |
| `BND.REL_RANGE_UNKNOWN` | INFO | 目标无卡且推不出类型，值域未校验 |
| `BND.GROUP_FOREIGN` | WARN | 使用了另一类型专属的分组 |
| `BND.TITLE_SIGNAL` | WARN | 名称词形按判据更像另一类型 |
| `BND.KIND_ITEM_MIX` | WARN | 器型与单件混在同一张 work 卡 |
| `BND.KIND_ONLY` | INFO | work 卡实为器型，实例须另建卡 |
| `BND.INDUSTRY_QUESTION` | INFO | procedure 名称含文化/工业，须按定义句确认 |
| `BND.INVERSE_MISSING` | INFO | 关系有反向谓词但对方未回指 |
| `BND.PRED_UNBOUNDED` | INFO | 谓词没有定义域/值域，越界无法判定 |

## 9 待章节回答

- **Q5** 主题归属（Topic/Theme/Domain）放卡内还是卡外？
  - 当前：卡外结构文件，卡内不新增键
  - 待定：章节建卡后看是否需要按主题反查；若需要，做卡外索引而不是改卡
- **Q6** 设计史的"风格/流派"建 term 卡还是只作标签？
  - 当前：倾向 term 卡 + style_of 谓词，理由是可核证据
- **Q7** 实物缺失时（仅存照片/图录）work 卡的 current_location 怎么填？
  - 当前：填"未查清／原件不存"，并用 documented_in 连到图录；不得留空
- **Q8** 建筑与室内是否仍归 place 的 building 子类？
  - 当前：继承第一步，不新增类型

