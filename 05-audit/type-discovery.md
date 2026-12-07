# 类型发现：本章材料反推出的类型需求

> 生成：`scripts/discover_types.py --doc-id ch04-medieval-islamic`　2026-12-04 18:46　来源：`02-sources/ch04-medieval-islamic`
> 只统计与归类，不做判断。数字可在 candidates.yaml / decisions.yaml / segments.yaml 复核。

## 1 类型使用总表

| 类型 | 角色 | 实卡 | 候选召回 | 建卡 | 缓建 | 排除 | 状态 |
|---|---|---:|---:|---:|---:|---:|---|
| `person` 人物 | core | 25 | 25 | 14 | 0 | 0 | active · 有实卡 |
| `family` 家族 | conditional | 0 | 0 | 0 | 0 | 0 | unused · 本章材料未触及 |
| `institution` 机构与政治实体 | core | 0 | 0 | 0 | 0 | 0 | blind · 原文出现「作坊、公司、协会、大学、学院」，候选表未召回 |
| `place` 地点及建筑空间 | core | 12 | 13 | 4 | 0 | 0 | active · 有实卡 |
| `work` 艺术作品与设计对象 | core | 45 | 4 | 28 | 0 | 0 | active · 有实卡 |
| `publication` 出版物 | core | 4 | 25 | 4 | 0 | 0 | active · 有实卡 |
| `archive` 文献与档案 | core | 0 | 0 | 0 | 0 | 0 | unused · 本章材料未触及 |
| `term` 概念与术语 | core | 60 | 48 | 39 | 0 | 0 | active · 有实卡 |
| `procedure` 程序、机制与惯例 | core | 19 | 24 | 10 | 0 | 0 | active · 有实卡 |
| `event` 事件 | core | 0 | 0 | 0 | 0 | 0 | blind · 原文有事件，名词词形召不回 |

## 2 空类型分四类，处置不同

### **识别器盲区**——原文有这类对象，词形规则召不回

- `institution` 机构与政治实体：原文出现「作坊、公司、协会、大学、学院」，候选表未召回
- `event` 事件：原文有事件，名词词形召不回

### **本章不需要**——材料里没有这类对象，不是缺口，不必补

- `family` 家族：本章材料未触及
- `archive` 文献与档案：本章材料未触及

## 3 盲区证据

空类型不都是缺口，但也不都该放过。判据是：原文里有没有这类对象的**词**，而候选表里一条都没召回。有词无候选，是召回规则的问题；无词，才是本章不需要。

### `institution` 机构与政治实体

| 信号词 | 段落 | 行 | 原文片段 |
|---|---|---|---|
| 大学 | `c04.s12.p01` | L229 | 对于研究中世纪欧洲，小林恩·怀特（Lynn White Jr.）的《中世纪科技和社会变革》（Medieval Technology and Social Change）是一篇标准文 |
| 学院 | `c04.s04.p04` | L103 | Morris) 和沃尔特·格罗皮乌斯 (Walter Gropius) 等带来灵感。作为德国包豪斯的第一位代表人物，格罗皮乌斯在学院宣言中把教堂视作匠人间为了崇高的目标合作的典范。 |
| 公司 | `c04.s06.p01` | L145 | 中世纪城镇延续了罗马时代的做法，用公共标志来辨别旅馆或手工艺人工坊，实际上这种做法在该时期得到了进一步的发展。除了简单地用工具或产品来代表某一买卖行为，有时人们也会用夸张的语句或者 |
| 作坊 | `c04.s03.p19` | L53 | 虽然中世纪经济主要以农业为主，传统手工生产阻碍创新的出现，但是消费文化继续发展，制造业活动也依然进行。这些活动表明，相比于希腊和罗马文化，中世纪文化对省力设备的兴趣更浓。这在弗兰德 |
| 协会 | `c04.s06.p01` | L145 | 中世纪城镇延续了罗马时代的做法，用公共标志来辨别旅馆或手工艺人工坊，实际上这种做法在该时期得到了进一步的发展。除了简单地用工具或产品来代表某一买卖行为，有时人们也会用夸张的语句或者 |

### `event` 事件

整章 7 段同时含年份与动作动词。事件不是名词，是「时间 + 动词」结构，按名词词形永远召不回。

| 段落 | 行 | 动词 | 原文片段 |
|---|---|---|---|
| `c04.s03.p10` | L32 | 出版、提出 | 15世纪出版了一些早期关于枪支结构的手册，值得一提的是康拉德·凯泽（Konrad Keyser）的《战争防御工事》（Bellifortis），它涵盖了广阔的军事技术内容，其中叙述了 |
| `c04.s03.p16` | L44 | 建立 | 行会条例甚至会精确到一英寸布条上纺织线的数量，而其中大部分强调的是工资及工作环境，但也关注行会成员的个人行为包括向什么慈善机构捐赠、怎样着装及如何履行公民职责等。行会体系直到13世 |
| `c04.s03.p31` | L89 | 发表 | 除了早期技术在新型工业过程中的应用，中世纪的另一特点便是科技创新的出现，即能够在尚不存在的科技基础上预见新发明。虽然早期社会在某些程度上也曾出现过类似的创新人物，例如拜占庭时期的菲 |
| `c04.s05.p05` | L131 | 出版 | 15 世纪早期法国贝里公爵（Duc du Berry）开办的书写室便是一个很好的例子。贝里公爵招募了来自荷兰林堡家（Limbourgs）的三兄弟在其书写室工作。1412 至 141 |
| `c04.s08.p06` | L163 | 建立 | 阿拉伯书法拥有悠久的历史，成百上千的字体因其名称或范例而被熟知。最初的字体被称为库法体（Kufic，因库法城得名，位于现今伊拉克地区），其行笔刚劲有力、棱角突出，并作为建筑碑文字体 |
| `c04.s10.p08` | L219 | 出版 | 相较同类型的另一本较晚出的书《精巧机械装置知识》（Book of Knowledge of Ingenious Mechanical Devices）于1206年出版，作者艾尔·加 |
| `c04.s12.p01` | L229 | 发表 | 对于研究中世纪欧洲，小林恩·怀特（Lynn White Jr.）的《中世纪科技和社会变革》（Medieval Technology and Social Change）是一篇标准文 |

## 4 被排除的物种，仍是句子里的主体

本章未出现物种词。

## 5 词形建议与人工裁决的分歧

候选被词形规则判成一个类型，人工裁成另一个。每种分歧都指向一条过宽或过窄的召回规则——要改的是 `scan_candidates.py` 的词表。

| 候选 | 词形建议 | 实际裁决 | 处置 | 触发信号 |
|---|---|---|---|---|
| 城镇内手工业 | procedure | term | build |  |
| 《祈祷书》 | publication | term | build |  |
| 《凯尔经》 | publication | work | build |  |
| 《贝里公爵的豪华时祷书》 | publication | work | build |  |
| 法兰克国王查理曼大帝 | term | person | build |  |
| 艾尔·加扎利 | work | person | build |  |
| 萨迪克 | term | person | build |  |

共 7 处。

## 6 子类使用率

| 类型 | 子类总数 | 已用 | 用到的子类 |
|---|---:|---:|---|
| `person` | 8 | 6 | designer、scholar、engineer、patron、critic、craftsman |
| `family` | 2 | 0 | — |
| `institution` | 7 | 0 | — |
| `place` | 6 | 3 | site、city、district |
| `work` | 14 | 10 | tool、weapon、vessel、furniture、graphic、metalwork、product、ceramics、glass、vehicle |
| `publication` | 6 | 2 | manual、monograph |
| `archive` | 6 | 0 | — |
| `term` | 6 | 6 | craft_terminology、style、technique、periodization、material、professional_title |
| `procedure` | 5 | 2 | craft_process、manufacturing |
| `event` | 6 | 0 | — |

子类空着不等于缺子类。第一章只用到 work 的 tool/weapon/vessel 与 term 的 periodization/craft_terminology，其余要等对应材料出现再验证，不能因为「表里有」就建卡凑数。

## 7 待裁决

- **Q13** 考古学「工业／文化」是 procedure 的子类，还是独立类型？
- **Q22** bears／attested_at 是终态，还是等图像层建卡后改回 instance_of／has_instance？
- **Q20** 同一句原文能否同时作为两张卡（如器物卡与其所属工业卡）的证据？
- **Q14** 建筑作为设计对象时进 work 还是 place？本章无建筑，但第二章起必有。
- **Q15** 器型与单件是否分轴？若分，instance_of 的 range 该指向器型而非 term。
- **Q16** 物种作为行为主体，收为 term 还是新增 taxon？
