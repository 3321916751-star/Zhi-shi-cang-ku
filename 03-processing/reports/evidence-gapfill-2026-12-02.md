# 第五步之二：证据缺口补齐报告

> 日期：2026-12-02
> 依据：`00-config/evidence-adaptation.yaml` §7（三条路）、§7.1（编纂判断登记）
> 判据：脚本可跑、账可复算、篡改必被拒。**每个数都能用一条命令复现。**

---

## 1 一句话

58 个「写得出、证不出」的字段，按成因分成三种、走三条路处置完：
**26 条回原文补句、18 条扩证明力范围、8 条登记为编纂判断、3 条标为未载**。
证据覆盖从 126/202（62%）升到 **173/202（86%）**，无证据且未声明者归零，13 张卡的声明与派生全部一致。

补引文一条没编：26 条全部逐字命中原文，被 `verify_quotes.py` 与 `apply_gapfill.py --check` 各拦一次。
反过来，有 2 处是**卡片记错了**，改的是卡，不是引文。

---

## 2 缺口的三种成因，混为一谈就会去造证据

第一次核算报出 58 个字段时，最自然的反应是「全部补引文」。但逐条看下去，成因完全不同：

| 成因 | 判别 | 处置 | 条数 |
|---|---|---|---:|
| 原文有句，只是没摘 | 能在原文里定位到逐字句 | `add_quote`：摘句、过引文门禁、加证据行 | 26 |
| 同一句已引过，只是没挂这个字段 | 卡内已有该句，`claim_ids` 未含此字段 | `extend`：`claim_ids` 加一项，不新增行 | 18 |
| 原文不会有这句话 | 是编者归纳或限度声明 | `editorial` / `absent`：登记，写明理由 | 8 + 3 |

26 + 18 + 8 + 3 = 55 条清单，覆盖 58 个字段（3 条 `also` 让一条引文挂两个字段）。
逐条判定带行号、逐字句与理由，留在 `03-processing/ch01-prehistory/evidence-gap.yaml`。

**第三类为什么必须单独存在。** 「威尔逊与托姆森的分工」这种字段，原文不会写「两人如何分工」——
它只分别记两人做了什么，分工是编者看出来的。要求它提供证据，能交出的唯一东西就是一条被曲解的引文。
「奥瑞纳前接莫斯特」也一样：原文分别记 Mode 3 与 Mode 4，从没说「前接」，那是按 Mode 序号排出来的。

这类字段不登记，就会被当成「原文有句未摘」一起逼着补证据。**逼人造证据的制度，比缺证据更坏。**

---

## 3 逐卡处置

| 卡 | 处置条数 | add_quote | extend | editorial | absent |
|---|---:|---:|---:|---:|---:|
| `persons/christian-jurgensen-thomsen.md` | 4 | 1 | 0 | 2 | 1 |
| `persons/daniel-wilson.md` | 2 | 0 | 2 | 0 | 0 |
| `persons/louis-leakey.md` | 1 | 1 | 0 | 0 | 0 |
| `procedures/aurignacian-industry.md` | 8 | 2 | 4 | 2 | 0 |
| `procedures/levallois-technique.md` | 3 | 0 | 1 | 2 | 0 |
| `procedures/oldowan-industry.md` | 7 | 5 | 2 | 0 | 0 |
| `terms/composite-tool.md` | 4 | 0 | 1 | 2 | 1 |
| `terms/three-age-system.md` | 9 | 5 | 4 | 0 | 0 |
| `works/acheulean-handaxe.md` | 7 | 7 | 0 | 0 | 0 |
| `works/holmgaard-bow.md` | 1 | 1 | 0 | 0 | 0 |
| `works/jomon-pottery.md` | 5 | 4 | 0 | 0 | 1 |
| `works/langdale-polished-axe.md` | 4 | 0 | 4 | 0 | 0 |
| **合计** | **55** | **26** | **18** | **8** | **3** |

补齐后逐卡核算：

| 卡 | 字段 | 有证据 | 无证据已声明 | 引文/证据行 | 派生 | 声明 |
|---|---:|---:|---:|---:|---|---|
| `christian-jurgensen-thomsen` | 14 | 11 | 3 | 4 | source_backed | source_backed |
| `daniel-wilson` | 13 | 12 | 1 | 2 | source_backed | source_backed |
| `louis-leakey` | 9 | 8 | 1 | 2 | source_backed | source_backed |
| `olduvai-gorge` | 13 | 8 | 5 | 2 | source_backed | source_backed |
| `aurignacian-industry` | 18 | 16 | 2 | 7 | source_backed | source_backed |
| `levallois-technique` | 13 | 9 | 4 | 3 | source_backed | source_backed |
| `oldowan-industry` | 20 | 19 | 1 | 9 | source_backed | source_backed |
| `composite-tool` | 17 | 13 | 4 | 5 | source_backed | source_backed |
| `three-age-system` | 18 | 17 | 1 | 9 | source_backed | source_backed |
| `acheulean-handaxe` | 19 | 17 | 2 | 12 | source_backed | source_backed |
| `holmgaard-bow` | 16 | 15 | 1 | 4 | source_backed | source_backed |
| `jomon-pottery` | 16 | 15 | 1 | 9 | source_backed | source_backed |
| `langdale-polished-axe` | 16 | 13 | 3 | 4 | source_backed | source_backed |
| **合计** | **202** | **173** | **29** | **72** | — | — |

202 = 173 + 29 + 0，三类互斥。

---

## 4 两处改的是卡，不是引文

补证据最容易走偏的一步，是「让卡片去迁就引文」。这次有两处正相反：

**手斧「择偶说」。** 卡片原写「由上一条推得：大的石手斧显示男性具备力量与技巧」，把原文的推测降格成了自己的推论。
但原文 L46 明写「这种理论支持了另一种推测，即手斧可能是男性用来寻找另一半的展示品，因为大的石手斧显示了男性拥有足够的力量和技巧来传宗接代」——
这是来源直陈的「另一种推测」，不是我的推得。已改为「原文直陈为『另一种推测』」，并把该句补为引文。

**绳文陶罐「收藏」。** 卡片原写「图1.05 版权署 The Trustees of the British Museum」。
**图片版权不是藏品归属**：说明这张照片由大英博物馆提供，不等于陶罐藏于该馆。
已改为「本章未记收藏机构与入藏编号；图1.05 版权署…（图片版权，非藏品归属）」，按未载登记。

这两处都不是格式问题，是把「我以为」写成了「原文说」。证据层的价值就在这：它不只能查出缺证据，也能查出**证据被误读**。

---

## 5 新机制：编纂判断登记（契约 §7.1）

`00-config/evidence-adaptation.yaml` 新增 `editorial_fields`，两种 kind：

| kind | 含义 | 本次登记 |
|---|---|---:|
| `editorial_judgment` | 编者归纳（身份定位、设计史意义、工序补齐） | 8 |
| `declared_absent` | 否定式记载（本章未记、未讨论） | 3 |

登记不是豁免，是换一种记账：不计入覆盖率、不参与整卡降级，但必须满足三条——
字段真实存在、kind 合法、写了理由；且**不许同时又出现在证据里**（既当事实证、又当编纂免检，就是两头占）。

`status.py` 读它，`check_evidence.py` 核它，`selftest_evidence.py` 反测它。

### 5.1 六项专项自检

| 注入 | 实得 |
|---|---|
| 登记卡上不存在的字段 | `EVID.EDITORIAL_UNKNOWN_FIELD` |
| kind 不是两类之一 | `EVID.EDITORIAL_KIND` |
| 不写理由 | `EVID.EDITORIAL_NO_REASON` |
| 有证据的字段登记成编纂判断 | `EVID.EDITORIAL_CLAIMED` |
| 登记指向不存在的卡 | `EVID.EDITORIAL_ORPHAN` |
| **删掉证据后登记，卡应回升** | `unverified → source_backed` |

最后一条是正例，也是这套机制存在的理由：**登记了却不生效，等于白记一本账**。
自检总数 11 → **17**，全部通过。

---

## 6 两次核算的对比

| 项 | 第一次（12-01） | 第二次（12-02） |
|---|---|---|
| 引文 / 证据行 / 判读记录 | 46 / 46 / 46 | **72 / 72 / 72** |
| 有证据字段 | 126（62%） | **173（86%）** |
| 无证据但已声明 | 18 | **29** |
| 无证据且未声明 | 40 | **0** |
| 声明高于派生的卡 | 12 | **0** |
| 六道门 | 五绿一红 | **全绿** |

第一次的账曾经算不平：`173 + 30 ≠ 202`。原因是有的字段既被证据支持、内容里又带一句「本章未记」，被算了两遍。
改成三类互斥（有证据 / 无证据已声明 / 无证据未声明）之后，`173 + 29 + 0 = 202`，才算平。

---

## 7 遗留（不掩盖）

1. **状态上限仍锁在 `source_backed`。** 全章 13 卡同属一个独立性组（同一本书），按手册单源封顶规则，
   无论证据多完整都到不了 `partially_verified`。要动它，缺的不是脚本，是第二来源。
2. **未载声明里有 20 个是正则识别的，不是人工逐条核的。** 词表是「未载／未记／未给／未说明／本章未／不详／资料未载」，
   命中不等于该字段确实只在讲「没有」。这 20 条建议随下章摄入时人工过一遍。
3. **Q17–Q19 仍未裁决**：一字段两断言是否必须拆、否定式字段能否以「全章无此内容」作证、图注是否算独立证据。
   当前都用默认值（不拆、不允许、不算独立）。
4. **书名与版本仍缺。** 所有 `citation` 标 `unverified`，`book.title: null`。证据再全，书目这一格仍是空的。
5. **`publication` 类型仍为空。** 本章提及 5 种参考书（Honour & Fleming、Ponting、Roberts、Stokstad 等），
   但都只出现在文献综述里，缺书目字段，建不了卡。

---

## 8 这套流程能直接搬到下一章

```text
① python scripts/status.py                     # 报出无证据字段
② 写 03-processing/<doc>/evidence-gap.yaml      # 逐字段判 add_quote / extend / editorial / absent
③ python scripts/apply_gapfill.py --check       # 先验：字段存在、引文逐字、处置合法
④ python scripts/apply_gapfill.py --apply       # 追加引文 / 扩 claim_ids / 登记编纂判断
⑤ python scripts/build_evidence.py --fill ...   # 重建证据表
⑥ python scripts/fill_new_evidence.py           # 新行 field 与 claim_scope 落表
⑦ python scripts/gate.py --doc-id <doc> --selftest
```

第 ③ 步不可省。它把「写得对不对」与「写进去」分开：引文错一个字，改的是清单，不是卡片。
