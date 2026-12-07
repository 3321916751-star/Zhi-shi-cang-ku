# 知识元字段契约 · 设计史

> 本文件由 `scripts/build_registry.py` 生成于 2026-12-01 21:23，请勿手改。
> 机器可读版本：`01-domain/ku-types.yaml`；人工决策：`01-domain/domain-adaptation.yaml`。
> 领域状态：待章节校验（第三步）。当前仅完成类型与字段层适配。没有摄入任何来源，没有建任何卡片， 也没有对设计史的事实做任何断言。

## 0. 两条门槛

| 门槛 | 字段 | 含义 |
|---|---|---|
| 可建卡 buildable | `title`、`name_en`、`type`、`evidence_status`、`sources`、`created`、`updated` | 缺任一项不能成卡 |
| 可升级 verifiable | `confidence`、`consensus`、`source_count`、`last_verified`、`review_due`、`version` | 不阻塞建卡，`consensus` 升级前必须补齐 |

## 1. 类型清单

| 类型 | 中文 | 角色 | 字段数 | 固定目录 |
|---|---|---|---:|---|
| `person` | 人物 | core | 21 | `04-knowledge/units/persons/` |
| `family` | 家族 | conditional | — | `04-knowledge/units/families/` |
| `institution` | 机构与政治实体 | core | 19 | `04-knowledge/units/institutions/` |
| `place` | 地点及建筑空间 | core | 16 | `04-knowledge/units/places/` |
| `work` | 艺术作品与设计对象 | core | 22 | `04-knowledge/units/works/` |
| `publication` | 出版物 | core | 26 | `04-knowledge/units/publications/` |
| `archive` | 文献与档案 | core | — | `04-knowledge/units/archives/` |
| `term` | 概念与术语 | core | 21 | `04-knowledge/units/terms/` |
| `procedure` | 程序、机制与惯例 | core | 19 | `04-knowledge/units/procedures/` |
| `event` | 事件 | core | 17 | `04-knowledge/units/events/` |

## 2. 公共字段

### 2.1 建卡必需

| 字段 | 含义与填写要求 | 溯源 |
|---|---|---|
| `title` | 中文主标题及必要原文；有同名对象时保留消歧信息。 | L77 |
| `name_en` | 有依据的英文名；描述性翻译应注明，不从文件名猜。 | L78 |
| `type` | `person / institution / place / work / publication / term / procedure / event` 之一。<br>**适配注**：原契约此处列出 8 类取值；本系统适配后为 10 类，枚举以 enums.type 为准，此处描述保留原文不改。 | L79 |
| `evidence_status` | `unverified / source_backed / partially_verified / externally_verified / model_supported`。针对证据状况，不等于出版许可。 | L108 |
| `sources` | 本条实际绑定的来源列表；每条有可引用的身份和定位。 | L80 |
| `created` | 该记录创建日期；修订生产文件时不得重置原日期。 | L81 |
| `updated` | 此记录最近实质修订日期。 | L82 |

### 2.2 验证必需

| 字段 | 含义与填写要求 | 溯源 |
|---|---|---|
| `confidence` | 当前判断把握：`low / medium / high`；不能由长度或来源数量自动生成。 | L83 |
| `consensus` | 当前接收状态：`tentative / confirmed / disputed`；不能把模型写完当作人工确认。 | L84 |
| `source_count` | 去重后来源绑定记录数，须与 `sources` 一致；不是独立证据来源数量。 | L85 |
| `last_verified` | 最近一次实际核对日期；正文必须说明该次核对的范围。 | L86 |
| `review_due` | 计划复核日期，不表示到期前一切内容都正确。示范暂以一年为间隔，不制定全库统一周期。 | L87 |
| `version` | 记录版本；本包是独立示范稿，故从 1 起，不改变底本版本。 | L88 |

### 2.3 条件字段

| 字段 | 含义与填写要求 | 溯源 |
|---|---|---|
| `sub_type` | 类型内部细分；必须符合对象本身，如数学家归 scholar、图书馆归 library。 | L94 |
| `tags` | 主题、时期等检索标签；标签共现不是正式关系。 | L95 |
| `disambiguation` | 同名、同题或不同版本间的身份区别。 | L96 |
| `doc_id` | 历史来源入口标识；多来源对象以 `sources` 逐项绑定为准，不能误挂别的书。 | L97 |
| `name_original` | 原语言名称；与英文转写、中文名区分。 | L98 |
| `language_original` | 原名语言，通常用语言代码。 | L99 |
| `script_original` | 原文书写系统，如 Cyrl；有必要时使用。 | L100 |
| `name_latinized` | 拉丁字母转写，注明采用的拼写。 | L101 |
| `name_ascii` | 确有检索／系统需要时的 ASCII 变体。 | L102 |
| `name_zh` | 中文规范名；历史上已确认的译名状态不能随意降级。 | L103 |
| `aliases` | 可用于检索的真实异名／译名；相邻概念和范围不同的名称不能无条件合并。 | L104 |
| `authority_sources` | 姓名或身份规范控制来源；提供来源和标识，不只写“权威”。 | L105 |
| `translation_status` | 译名状态；如 confirmed、provisional、disputed、machine_suggested。确认须有可追溯依据。 | L106 |
| `translation_note` | 转写、译名选择或异名处理的具体依据。 | L107 |
| `verification_level` | L1–L7 的验证入口标签。`consensus != tentative` 时必有；它不是事实正确率评分。 | L109 |
| `verification_methods` | 实际用过的方法，及其范围；网页阅读、书中核对、馆藏核对不能混写成同一种工作。 | L110 |
| `primary_domain` | 主要研究领域。 | L111 |
| `secondary_domains` | 其他有实质关联的研究领域。 | L112 |
| `primary_dimension` | 主分析维度。 | L113 |
| `secondary_dimensions` | 其他分析维度。 | L114 |
| `primary_theme` | 稳定主题代码，如 B.2；与 Topic 研究问题区分。 | L115 |
| `secondary_themes` | 其他稳定主题。 | L116 |
| `role_in_theme` | 在主题中承担的材料角色。 | L117 |
| `topic_memberships` | 多对多研究议题归属，每项说明为什么属于该问题。 | L118 |
| `hierarchy_scope_note` | 对象如何支撑层级研究问题；填写研究内容，不写批次操作流水账。 | L119 |
| `relations` | 已逐项判断类型、方向、端点和证据的关系断言。 | L120 |
| `weak_associations` | 仍有研究价值、尚未达到正式关系要求的联系。 | L121 |
| `related` | 历史导航兼容字段，不可当成正式关系事实源。 | L122 |
| `conflicts` | 历史兼容字段；现行争议详记工作包，并保留可追溯入口。 | L123 |
| `process_ref` | 必要过程定位　边界：连接既有阅读、对齐或裁决记录；不复制过程正文进卡 | L49 |

### 2.4 旧名字段（必须保留）

| 字段 | 含义与填写要求 | 溯源 |
|---|---|---|
| `name_original_language` | 与 `language_original` 对照，迁移后保持语言值。 | L131 |
| `name_confidence` | 名称判断把握及原确认依据；与整条内容置信度不同。 | L132 |
| `name_review_note` | 名称判断把握及原确认依据；与整条内容置信度不同。 | L132 |
| `title_translation_status` | 作品／出版物题名的译名状态、把握和依据，和人名确认分别保留。 | L133 |
| `title_translation_confidence` | 作品／出版物题名的译名状态、把握和依据，和人名确认分别保留。 | L133 |
| `title_translation_note` | 作品／出版物题名的译名状态、把握和依据，和人名确认分别保留。 | L133 |
| `term_original` | 术语原文和语言；可留作术语专有内容，与公共名称保持一致。 | L134 |
| `term_original_language` | 术语原文和语言；可留作术语专有内容，与公共名称保持一致。 | L134 |
| `term_zh` | 首选译名及有依据的变体。 | L135 |
| `term_zh_variants` | 首选译名及有依据的变体。 | L135 |
| `academic_translation_status` | 学术译名状态，不能用新名称字段覆盖掉原确认信息。 | L136 |
| `avoid_translations` | 应避免的误译及选择理由；对概念消歧有实质作用。 | L137 |
| `preferred_translation_note` | 应避免的误译及选择理由；对概念消歧有实质作用。 | L137 |

### 2.5 嵌套字段路径（sources / relations / topic_memberships）

| 路径 | 内容 | 溯源 |
|---|---|---|
| `sources[].citation` | 作者／编者、标题、出版项等可引用书目信息。 | L147 |
| `sources[].location` | 章节、页码、图号、具体段落或网页分节。 | L148 |
| `sources[].url` | 具体来源页面；链接尚在不等于当次已成功访问。 | L149 |
| `sources[].evidence_ref.doc_id` | 真实来源目录标识；没有摄入目录的外部页面不编造 doc_id。 | L150 |
| `sources[].evidence_ref.source_file` | 真实存在的原文文件。 | L151 |
| `sources[].evidence_ref.chapter_id` | 对应章节标识。 | L152 |
| `sources[].evidence_ref.chunk_id` | 有真实切块记录才填。 | L153 |
| `sources[].evidence_ref.source_file_status` | 精确原文尚未定位时记录 `needs_precise_source_file` 等实际状态；不填写假路径。 | L155 |
| `relations[].relation_type` | 当前受控词表中的谓词，必须符合端点类别和方向。 | L165 |
| `relations[].target` | 实际存在的目标文件；本包在输出目录，故使用可解析的相对路径。 | L166 |
| `relations[].target_type` | 目标的真实对象类型。 | L167 |
| `relations[].note` | 用自然语言解释关系的具体含义。 | L168 |
| `relations[].evidence` | 支持该关系的内容，而非仅重复关系名字。 | L169 |
| `relations[].evidence_ref` | 本地原文定位或外部 URL；指向能支持关系的证据。 | L170 |
| `relations[].claim_id` | 确有对应 Claim 时的标识；不能虚构来满足格式。 | L171 |
| `relations[].confidence` | 本条关系的把握，不机械继承整条 KU 分数。 | L172 |
| `relations[].relation_source` | explicit、inferred_by_model、inferred_by_rule、migrated_from_related 等真实产生方式；explicit 本身不等于来源原文直说。 | L173 |
| `relations[].review_status` | evidence_backed_relation、needs_evidence、weak_inference、conflict 等实际状态。 | L174 |
| `relations[].bidirectional_required` | 依关系契约是否需要逆向投影。 | L175 |
| `relations[].inverse_relation_type` | 词表规定的逆向谓词，不靠英文直觉临时造词。 | L176 |
| `weak_associations[].target` | 比较或背景联系的对象。 | L177 |
| `weak_associations[].reason` | 联系有什么研究价值。 | L178 |
| `weak_associations[].confidence` | 对该候选联系的把握。 | L179 |
| `weak_associations[].evidence_gap` | 与正式关系相比缺什么证据或方向判断。 | L180 |

## 3. 各类型专有字段

### 3.1 人物 `person`

**对象边界：** 具体人物；亲缘、师承、职务和称号分别表达

**适配说明：** 设计师、工匠、企业家、理论家、教育家是设计史的主叙述单位； 原契约 person 字段组已覆盖身份、师承、履历与作品清单。

**正文分组（原契约）：** 姓名 / 称号与头衔 / 基本信息 / 身份 / 亲缘 / 家族归属 / 教育与师承 / 职业与生平履历 / 作品 / 评价与研究

| 字段 | 含义 | 要求 | 溯源 |
|---|---|---|---|
| `name_original` | 原文全名及对应语言变体；公共元数据与正文不得互相矛盾。 | 可选 | L221 |
| `aliases` | 已有依据的同一对象异名，不把不同对象混成别名。 | 可选 | L222 |
| `birth_death` | 生卒日期及历法／精度，缺一端时保留已知部分。 | 可选 | L223 |
| `birthplace` | 出生地，分开历史行政归属与今地名。 | 可选 | L224 |
| `deathplace` | 去世地点及历史／现代定位。 | 可选 | L225 |
| `nationality` | 国籍、政治归属、文化背景分别说明，避免用现代国家直接替换历史身份。 | 可选 | L226 |
| `occupation` | 有依据的职业、职务与研究身份。 | 条件必填（该人物在设计史叙述中以职业身份出现） | L227 |
| `period` | 所处历史时期；不能替代精确生卒或任职年表。 | 可选 | L228 |
| `domain` | 专业或应用领域；与库的层级 domain 编码区分。 | 可选 | L229 |
| `education` | 求学、毕业、学位及对应年代，不把硕士与博士混写。 | 可选 | L230 |
| `associated_institutions` | 就学、任职等关联机构，说明具体关系。 | 可选 | L231 |
| `contribution_scope` | 本人的贡献范围及与后世应用的区别。 | 必填 | L232 |
| `major_contributions` | 分项写研究、创作或实践贡献，并绑定来源。 | 可选 | L233 |
| `representative_works` | 代表性作品／研究成果及其身份；有条目时提供链接。 | 可选 | L234 |
| `key_publications` | 著作和论文的书目、年份、标识；书目核对不等于全文核读。 | 可选 | L235 |
| `education_and_associations` | 师承、受教、合作与学术影响；不能默认都是正式博士指导。 | 可选 | L236 |
| `awards` | 奖项、授予对象、授予机构与年份；不明确的项目不补造。 | 可选 | L237 |
| `influenced_by` | 受到的影响、研究背景及来源归属；关系强度与证据相称。 | 可选 | L238 |
| `influences` | 后续影响与接收史，区分直接影响、相似性和后人评价。 | 可选 | L239 |
| `family` | 与生平有关的家庭信息，保持人物之间的贡献归属。 | 可选 | L240 |
| `research_boundary` | 实质性对象边界，例如数学基础与后世可视化作品的区别。 | 可选 | L241 |

> 补充：补充条件字段：`key_works` 与 `representative_works` 对照保留；`key_publications` 专列出版物。师承、奖项、家庭、合作、教育等有可靠信息时均可扩展，不因短模板未列而删去。

> 领域子类（**proposed**，未经来源验证）：`designer`、`craftsman`、`entrepreneur`、`educator`、`critic`、`patron`、`engineer`、`scholar`

### 3.2 家族 `family`

**对象边界：** 有据家族／支系；不以同姓或受雇推定成员

**适配说明：** 仅在「设计世家」「家族企业」「代际传承」这类语境下建卡。 降级理由：原契约对家族卡有明确约束——同姓不证明同族、联姻不合并两家族， 为类型完整性而硬造家族卡正好违反该约束。

**正文分组（原契约）：** 名称 / 基本信息 / 起源与支系 / 成员 / 联姻 / 称号与继承 / 赞助活动 / 财产与收藏 / 家族沿革 / 评价与研究

> ⚠ 原契约未提供该类 snake_case 字段字典，仅按正文分组建卡

### 3.3 机构与政治实体 `institution`

**对象边界：** 组织及政治实体；不同于同名建筑和城市

**适配说明：** 设计学校、公司、工厂、博物馆、行业协会、政府机构是设计史的制度层； 原契约把机构与政治实体合为一类，可覆盖国立机构与国营厂。

**正文分组（原契约）：** 名称 / 基本信息 / 地点 / 创设与组织 / 负责人 / 成员 / 活动与变更 / 赞助与收藏 / 评价与研究

| 字段 | 含义 | 要求 | 溯源 |
|---|---|---|---|
| `official_name` | 机构正式名称及其语言，不凭中文简称创造新机构。 | 可选 | L251 |
| `name_zh` | 中文名及真实译名变体，与名称确认记录相对应。 | 可选 | L252 |
| `institution_type` | 实际组织性质，如大学图书馆；不是根据馆藏对象推断类别。 | 必填 | L253 |
| `parent_institution` | 上级／隶属机构，有来源时记录组织关系。 | 可选 | L254 |
| `location` | 对象所在或事件发生地点；分清机构、地址、建筑及历史地名。 | 可选 | L255 |
| `active_period` | 机构存续、开放或活动时期，说明日期的具体含义。 | 可选 | L256 |
| `founding_year` | 成立年或已知开放年，不能在两者之间无说明替换。 | 可选 | L257 |
| `functions` | 实际职责和服务，不只列“重要机构”。 | 可选 | L258 |
| `collections` | 馆藏或收藏领域；全藏与个例分开。 | 可选 | L259 |
| `representative_holdings` | 具体馆藏对象及版本、年代、馆藏号。 | 可选 | L260 |
| `catalogue_identifiers` | 可定位具体实物或记录的馆藏号。 | 可选 | L261 |
| `publishing_roles` | 机构出版的刊物或出版职责，与所藏出版物不同。 | 可选 | L262 |
| `access_conditions` | 阅读、预约、申请等访问条件，标注核对日期。 | 可选 | L263 |
| `digital_access` | 数字资源与访问方式，不以局部数字化推断全部可用。 | 可选 | L264 |
| `associated_persons` | 相关人物及关系理由；馆藏作者不自动成为机构成员。 | 可选 | L265 |
| `associated_works` | 有来源的具体作品联系，说明馆藏、参与、表现或使用等关系。 | 可选 | L266 |
| `preservation_role` | 保存、编目、修复、传播等具体作用。 | 可选 | L267 |
| `geographic_boundary` | 机构身份与空间地址的区别。 | 可选 | L268 |
| `academic_significance` | 对具体研究问题的价值，写出原因和证据归属。 | 可选 | L269 |

> 补充：补充条件字段：`associated_publications` 记机构有关出版物；`period_active` 与 `active_period` 对照；地址坐标与组织身份分开，`location_coords` 旧值若实际是城市名，不冒充经纬度。

> 领域子类（**proposed**，未经来源验证）：`school`、`company`、`factory`、`museum`、`association`、`government_body`、`workshop`

### 3.4 地点及建筑空间 `place`

**对象边界：** 地理与建筑空间；不与政治行动主体或内部作品合并

**适配说明：** 城市、厂区、展场、建筑与室内空间；原契约已有 building 子类， 可容纳「建筑作为设计对象」而不必新开类型。

**正文分组（原契约）：** 名称 / 基本信息 / 分期归属 / 历史角色 / 空间沿革 / 相关活动 / 评价与研究

| 字段 | 含义 | 要求 | 溯源 |
|---|---|---|---|
| `modern_name` | 现用地名及范围，不覆盖历史名称。 | 可选 | L279 |
| `historical_names` | 历史称谓及各自年代／范围；不同区域不能当成完全同义词。 | 可选 | L280 |
| `place_type` | 城市、区域、遗址等地理对象性质。 | 必填 | L281 |
| `country` | 适用年代的国家归属；跨国或历史变更应说明。 | 可选 | L282 |
| `coordinates` | 坐标或空间数据定位；区域与线路不强行变成单点。 | 可选 | L283 |
| `spatial_scope` | 该条采用的地理范围与定义来源。 | 可选 | L284 |
| `administrative_context` | 行政或统计分类体系及其时期。 | 可选 | L285 |
| `subregions` | 子区域及划分依据，不将不同体系的分区拼接。 | 可选 | L286 |
| `historical_context` | 与对象有关的历史环境和使用情境；来源概括与研究分析分清。 | 可选 | L287 |
| `period_active` | 旧字段：机构可表示存续期；地域应说明它是否仅指研究重点时期。 | 可选 | L288 |
| `related_events` | 具体相关事件与联系理由，不因同地发生就自动建立强关系。 | 可选 | L289 |
| `associated_persons` | 相关人物及关系理由；馆藏作者不自动成为机构成员。 | 可选 | L290 |
| `associated_works` | 有来源的具体作品联系，说明馆藏、参与、表现或使用等关系。 | 可选 | L291 |
| `data_context` | 地理对象在具体数据、普查或图形中的统计口径。 | 可选 | L292 |
| `map_boundary` | 历史图示覆盖范围与其他区域定义的差别。 | 可选 | L293 |
| `academic_significance` | 对具体研究问题的价值，写出原因和证据归属。 | 可选 | L294 |

> 补充：补充条件字段：`location_coords` 原来常混用地名和坐标，须按实际含义拆开；`associated_cases` 保留原联系并对照具体 event/work，不恢复已废弃的 case 类型。地域不因含图书馆或博物馆就变成 institution。

> 领域子类（**proposed**，未经来源验证）：`city`、`building`、`factory_site`、`exhibition_venue`、`district`、`site`

### 3.5 艺术作品与设计对象 `work`

**对象边界：** 独立艺术／设计对象；区分原作、复制、草图、方案及构件

**适配说明：** 设计史的主要对象类型。原契约 work 的标题即「艺术作品与设计对象」， 已含材料媒介、尺寸、形制、编码、实例边界等设计史必需字段。

**正文分组（原契约）：** 题名 / 基本信息 / 尺寸 / 创作者 / 委托与赞助 / 创作过程 / 版本与存世 / 所有权与流传 / 保管与存放 / 评价与研究

| 字段 | 含义 | 要求 | 溯源 |
|---|---|---|---|
| `title_original` | 作品／出版物原题名及已知题名变体。 | 可选 | L304 |
| `aliases` | 已有依据的同一对象异名，不把不同对象混成别名。 | 可选 | L305 |
| `creator` | 创作人、设计者、绘制者等按职责分列。 | 必填 | L306 |
| `commissioner` | 委托、批准、资助等职责，避免与创作者混淆。 | 可选 | L307 |
| `date` | 日期及事件性质，如创作、完成、发射、发表；多实例分别记录。 | 可选 | L308 |
| `year` | 年份概要；与 date、publication_year 的具体含义保持一致。 | 可选 | L309 |
| `material_medium` | 材料与媒介，注明适用实例；对应新版 medium。 | 必填 | L310 |
| `dimensions` | 尺寸、单位及次序，不把局部尺寸推广到整个系列。 | 可选 | L311 |
| `mass` | 物质量及单位，适用于可核对的实体。 | 可选 | L312 |
| `format` | 形制、版式或载体组织方式。 | 可选 | L313 |
| `collection` | 收藏／保存身份；原件、版本、复制品分开。 | 可选 | L314 |
| `current_location` | 当前所在或已知保存状态，不能冒充实时追踪数据。 | 可选 | L315 |
| `image_assets` | 真实图像文件／可引用图像链接及版本；没有本地资产时不造路径。 | 可选 | L316 |
| `visual_features` | 画面构成、图例、符号与布局等可观察特征。 | 可选 | L317 |
| `encoding` | 数据或信息如何映射为位置、大小、颜色、形状等。 | 可选 | L318 |
| `depicted_subject` | 图形直接表现的内容，与用途和倡导目标区分。 | 可选 | L319 |
| `intended_audience` | 预期读者及来源；预期理解与实测理解不同。 | 可选 | L320 |
| `cultural_context` | 创作、传播和理解所处的文化条件。 | 可选 | L321 |
| `design_analysis` | 对构图、编码和阅读机制的分析，写明分析归属。 | 可选 | L322 |
| `academic_significance` | 对具体研究问题的价值，写出原因和证据归属。 | 可选 | L323 |
| `critiques` | 具名批评或明确标为分析的问题，不把所有批评写成定论。 | 可选 | L324 |
| `instance_boundary` | 单件、系列、版本、复制品之间的边界。 | 条件必填（存在系列、型号、版本、复制品并存） | L325 |

> 补充：补充条件字段：新版 `medium` 与旧 `material_medium` 同义对照；`year` 与 `date` 记录不同粒度时应一致。作品图像如已存在，`image_assets` 应保留路径、图注、版本与来源，不能因新模板没写而移除。

> 领域子类（**proposed**，未经来源验证）：`furniture`、`graphic`、`typeface`、`product`、`interior`、`textile`、`ceramics`、`metalwork`、`glass`、`vehicle`、`exhibition_design`、`tool`、`weapon`、`vessel`

### 3.6 出版物 `publication`

**对象边界：** 核心是书目身份与内容：出版责任、版本、论述／图版、方法与接收。书目越完整越好，但不以 ISBN 代替内容。

**适配说明：** 设计史高度依赖印刷品：专业期刊、展览图录、厂商样本册、年鉴。 该类来自 INFO-KU §6.5（八类体系），PNP 九类体系中未登记，故需显式引入。

| 字段 | 含义 | 要求 | 溯源 |
|---|---|---|---|
| `publication_type` | 单书、系列、论文、报告等出版身份。 | 必填 | L335 |
| `title_original` | 作品／出版物原题名及已知题名变体。 | 可选 | L336 |
| `author` | 作者或机构责任者，不把主持者一律写成唯一作者。 | 可选 | L337 |
| `editor` | 编者／主持者的具体职责及证据措辞。 | 可选 | L338 |
| `publisher` | 出版机构；与编制机关、印刷者分别判断。 | 可选 | L339 |
| `publication_place` | 出版地，绑定具体版本。 | 可选 | L340 |
| `publication_year` | 作品出版年份、系列时段及版次差异。 | 可选 | L341 |
| `edition` | 版次、系列层与单卷层的身份区别。 | 可选 | L342 |
| `language` | 出版物语言，不等于知识元撰写语言。 | 可选 | L343 |
| `volume_issue` | 卷、期、年度等著录信息。 | 可选 | L344 |
| `pages` | 页码／图版数及其单位；系列不强行给单一页数。 | 可选 | L345 |
| `doi` | 已确认的数字对象标识，区分原版与后来的数字出版版本。 | 可选 | L346 |
| `isbn` | 对应书籍版本的 ISBN；历史原版与现代重印分开。 | 可选 | L347 |
| `worldcat` | 对应 OCLC／WorldCat 书目记录，未查到不生成号码。 | 可选 | L348 |
| `archive_url` | 具体馆藏／数字档案链接；另说明当前访问与历史著录状态。 | 可选 | L349 |
| `contents` | 内容结构、章节或所含图版，有实质介绍。 | 可选 | L350 |
| `core_arguments` | 作者明确提出的论点；图集不必强行虚构一个总论点。 | 可选 | L351 |
| `methodology` | 研究、编制或图形表达方法；说明是作者自述还是读者分析。 | 可选 | L352 |
| `key_concepts_introduced` | 来源可证明的概念贡献；相关术语不等于首次提出。 | 可选 | L353 |
| `impact` | 接收、传播与研究影响，保留具名证言及时间。 | 可选 | L354 |
| `citation_count` | 指定平台、日期和查询口径下的引用数；可选，不能替代学术判断。 | 可选 | L355 |
| `related_ku` | 出版物涉及的知识元及关系理由，保留可追踪链接。 | 可选 | L356 |
| `chicago_citation` | Chicago 引用串；以实际核对到的出版项为限。 | 可选 | L357 |
| `apa_citation` | APA 引用串；不凭格式补造缺少的作者或出版机构。 | 可选 | L358 |
| `bibliographic_boundary` | 系列、卷册、统计年、版年、馆藏覆盖期的区别。 | 条件必填（期刊／系列／年鉴） | L359 |
| `chapter_contributor` | 二级文献中具体章节作者的贡献，不充当被研究出版物的作者。 | 可选 | L360 |

> 补充：补充条件字段：`journal` 适用于论文所属期刊，本系列不适用；`year` 对照 `publication_year`；`doi / isbn / worldcat` 只填确有标识。没有标识不妨碍完整介绍出版物内容和影响。

> 领域子类（**proposed**，未经来源验证）：`periodical`、`monograph`、`catalogue`、`trade_catalogue`、`annual`、`manual`

### 3.7 文献与档案 `archive`

**对象边界：** 档案及学术文献；区分原件、抄本、版本、刊录及转引

**适配说明：** 设计手稿、工程图纸、委托合同、通信、照片等一手材料； 原契约强调原件／抄本／刊录／转引须分层，正是设计史档案使用的要害。

**正文分组（原契约）：** 题名 / 基本信息 / 责任者 / 通信对象 / 成文 / 版本 / 出版 / 保管 / 刊录与转引 / 相关研究

> ⚠ 原契约未提供该类 snake_case 字段字典，仅按正文分组建卡

### 3.8 概念与术语 `term`

**对象边界：** 概念、词义和用法；不同于具体实例或一次事件

**适配说明：** 风格、技法、材料、职业称谓等概念层。原契约要求区分「定义」与 「单件实例特征」，可防止把某个个案提升为通用定义。

**正文分组（原契约）：** 名称 / 基本信息 / 释义 / 历史用法 / 概念辨析 / 来源实例 / 评价与研究

| 字段 | 含义 | 要求 | 溯源 |
|---|---|---|---|
| `term_original` | 原文术语，不以文件名替代原文考证。 | 可选 | L370 |
| `term_original_language` | 原文术语语言。 | 可选 | L371 |
| `term_zh` | 中文术语及其适用范围，避免过宽译名抹去技术区别。 | 可选 | L372 |
| `academic_translation_status` | 学术译名的现有状态；与定义的证据状态分开。 | 可选 | L373 |
| `definition` | 定义和必要特征，不能只用单件例子代替概念。 | 必填 | L374 |
| `scope_note` | 适用范围、排除项和边界情况。 | 可选 | L375 |
| `domain` | 专业或应用领域；与库的层级 domain 编码区分。 | 可选 | L376 |
| `characteristics` | 常见特征；与定义所必需的条件区分。 | 可选 | L377 |
| `proposed_by` | 有证据的提出者；未确定不等于不存在。 | 可选 | L378 |
| `proposed_period` | 术语形成或使用时期，不能把最早已见例子当成确定发明年。 | 可选 | L379 |
| `broader_terms` | 上位概念及分类依据。 | 可选 | L380 |
| `narrower_terms` | 下位概念；分析性细分与正式建档术语区分。 | 可选 | L381 |
| `related_terms` | 邻近概念与关联性质。 | 可选 | L382 |
| `distinctions` | 与容易混淆的概念／对象有何区别。 | 条件必填（与近邻术语易混） | L383 |
| `examples` | 有来源的实例；实例特征不全部提升为通用定义。 | 可选 | L384 |
| `applications` | 使用场景与用途，分清历史使用和可能应用。 | 可选 | L385 |
| `theoretical_lineage` | 概念历史联系与待证谱系，避免无证据线性继承链。 | 可选 | L386 |
| `critiques` | 具名批评或明确标为分析的问题，不把所有批评写成定论。 | 可选 | L387 |
| `historical_context` | 与对象有关的历史环境和使用情境；来源概括与研究分析分清。 | 可选 | L388 |
| `reading_method` | 实质阅读提示，如先辨单位、边界和图例。 | 可选 | L389 |
| `source_interpretation` | 来源作者的具体解释及其归属，保留有价值的学术视角。 | 可选 | L390 |

> 补充：补充条件字段：`term_zh_variants / avoid_translations / preferred_translation_note` 保存译名变体、误译和依据。概念沿革、争议、比较与适用边界可以成段撰写，不限于一句 definition。

> 领域子类（**proposed**，未经来源验证）：`style`、`technique`、`material`、`craft_terminology`、`professional_title`、`periodization`

### 3.9 程序、机制与惯例 `procedure`

**对象边界：** 一般程序、机制或惯例；不从单一个案制造通则

**适配说明：** 工艺、制造流程、委托与付款惯例、教学法。原契约要求写清 operating_mechanism（输入如何变输出），这是工艺类知识的核心。

**正文分组（原契约）：** 名称 / 基本信息 / 参与角色 / 步骤 / 规则与例外 / 历史变化 / 实施案例 / 评价与研究

| 字段 | 含义 | 要求 | 溯源 |
|---|---|---|---|
| `action_name` | 方法的动作对象及目标，回答要做什么。 | 可选 | L400 |
| `name_en` | 方法的英文名称，与公共元数据一致。 | 可选 | L401 |
| `term_zh` | 中文术语及其适用范围，避免过宽译名抹去技术区别。 | 可选 | L402 |
| `period_developed` | 发展、成熟、流行的时期，分别判断。 | 可选 | L403 |
| `developed_by` | 实践者、提出者或发展者，只有证据充分才认定唯一发明者。 | 可选 | L404 |
| `inputs` | 执行方法所需材料、信息或前提。 | 可选 | L405 |
| `materials_used` | 材料和工具及其适用年代／实例。 | 可选 | L406 |
| `process_steps` | 有序步骤，写出动作及结果；不将单件图注直接伪造成通用工艺。 | 必填 | L407 |
| `step_attribution` | 区分历史作者规定的程序与基于来源整理的方法分解。 | 可选 | L408 |
| `outputs` | 方法产出的实体、数据、图形或其他结果。 | 可选 | L409 |
| `operating_mechanism` | 输入经操作如何产生结果；这是 procedure 的核心知识。 | 必填 | L410 |
| `constraints` | 使用条件、局限与参数范围，不编造统一数值。 | 可选 | L411 |
| `quality_checks` | 与方法本身相关的检查，如试印效果；不是知识库门禁操作。 | 可选 | L412 |
| `roles` | 设计、制作、出版等参与角色及分工。 | 可选 | L413 |
| `example_works` | 方法应用的实例作品；作品与方法相区分。 | 可选 | L414 |
| `predecessor_procedures` | 有证据的前身工艺；只有比较依据时明确为邻近方法比较。 | 可选 | L415 |
| `successor_procedures` | 有证据的后续／替代工艺，保留地区、时期和用途限定。 | 可选 | L416 |
| `historical_context` | 与对象有关的历史环境和使用情境；来源概括与研究分析分清。 | 可选 | L417 |
| `significance` | 方法带来的具体能力及历史作用。 | 可选 | L418 |

> 领域子类（**proposed**，未经来源验证）：`craft_process`、`manufacturing`、`commissioning`、`pedagogy`、`printing`

### 3.10 事件 `event`

**对象边界：** 一次具体发生及其阶段；区分计划、尝试、取消与实际发生

**适配说明：** 展览、竞赛、建厂、教学改革、罢工等具体发生。 原契约区分「计划／尝试／取消／实际发生」，设计史常见这四态混写。

**正文分组（原契约）：** 名称 / 基本信息 / 参与者 / 背景与缘起 / 经过 / 结果与后续 / 相关对象 / 不同叙述与研究

| 字段 | 含义 | 要求 | 溯源 |
|---|---|---|---|
| `event_original` | 原事件名称或明确注明的描述性命名。 | 可选 | L428 |
| `date_range` | 事件起止、重要阶段及日期精度，不能随意扩展终点。 | 必填 | L429 |
| `location` | 对象所在或事件发生地点；分清机构、地址、建筑及历史地名。 | 可选 | L430 |
| `participants` | 参与人、组织、团队与其角色。 | 必填 | L431 |
| `participant_roles` | 各方做了什么，避免将所有结果归给单一人物。 | 可选 | L432 |
| `cause` | 来源支持的起因与背景；解释不自动等于因果识别。 | 可选 | L433 |
| `process` | 按时间或阶段展开实际发生的过程。 | 可选 | L434 |
| `key_dates` | 关键节点及对应发生项。 | 可选 | L435 |
| `inputs` | 执行方法所需材料、信息或前提。 | 可选 | L436 |
| `associated_works` | 有来源的具体作品联系，说明馆藏、参与、表现或使用等关系。 | 可选 | L437 |
| `associated_publications` | 与事件相关的报告、图书或文献及其角色。 | 可选 | L438 |
| `outputs` | 方法产出的实体、数据、图形或其他结果。 | 可选 | L439 |
| `result` | 已知结果和来源评价，区分即时结果与后续影响。 | 可选 | L440 |
| `outcome_boundary` | 本事件结果与其他地区、时期、行动的区别。 | 可选 | L441 |
| `source_basis` | 支撑时间、参与、过程、结果的不同证据。 | 可选 | L442 |
| `causation_boundary` | 时间先后、叙事解释与因果效应之间的证据区别。 | 可选 | L443 |
| `academic_significance` | 对具体研究问题的价值，写出原因和证据归属。 | 可选 | L444 |

> 领域子类（**proposed**，未经来源验证）：`exhibition`、`competition`、`founding`、`reform`、`strike`、`commission`

## 4. 硬约束

| 编号 | 规则 | 依据 | 执行 |
|---|---|---|---|
| H1 | 不得新增顶层元数据字段 | 原契约「任何类型不得新增元数据字段」 | validate_ku.py 对未知顶层字段报 ERROR |
| H2 | 无证据不赋值；未查清写「未查清／资料未载／不适用」，不得留空冒充已核 | INFO-KU §3「未知、未查、资料未载、不适用与待补要求分清」 | validate_ku.py 检出空值占位与占位符残留 |
| H3 | 引文不得用句意摘要冒充 | PNP §2.1 original_quotes.text 要求「不把句意摘要反译为引文」 | validate_ku.py 比对 original_quotes.text 与 sentence_summary |
| H4 | 证据路径必须指向本机可解析文件或真实 URL，不得沿用他人机器的绝对路径 | PNP §2.1「不得填不存在的假路径」 | validate_ku.py 检出 C:/Users/<他人>/ 形式路径 |
| H5 | 工作流水账不得写入知识字段 | INFO-KU §7「本次收窄／Batch 314 已复读／门禁通过应移到工作包」 | validate_ku.py 扫描过程痕迹用语 |

## 5. 待第三步章节回答

- **Q1** 「风格／流派」是否需要独立类型，还是 term + event + institution 组合足够？（取决于：第三步章节中是否出现以风格为叙述主体的段落）
- **Q2** 建筑与室内空间继续归 place.building，还是需要独立类型？（取决于：章节中建筑是被当作「设计物」还是「发生地点」）
- **Q3** family 与 archive 的真实槽位是什么？（取决于：章节中是否出现设计世家、手稿、图纸、合同类材料）
- **Q4** 是否需要「材料／工艺」独立类型以支撑物质文化研究？（取决于：章节对材料的论述密度）
