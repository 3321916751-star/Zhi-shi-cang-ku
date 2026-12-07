---
# 待建卡骨架 · 由 scripts/scaffold_pending.py 生成，不是卡。
# 骨架上带着「待填」时不得 promote；填完并过门禁后才可入库。
title: 拜占斯
name_en: 待填
type: person
sub_type: 待填
evidence_status: pending
pending: true
blocked_by: 关系 `named_after` 指向本卡（来自 places/byzantium），卡未建，边悬空
sources:
- citation: 设计史（书名与版本待确认），第3章「古典时期和早期拜占庭」；MinerU 章节导出，doc_id=ch03-classical-byzantine
  location: 第3章「拜占庭」；c03.s07.p01；L166
  sentence_summary: 待填（这段原文支撑了什么断言）
  original_quotes:
  - source_span: L166
    text: 作为罗马帝国的延伸，只有拜占庭达到了能同希腊和罗马相匹敌的发展水平。
  - source_span: L166
    text: 据史料记载，公元前667年，希腊殖民者发现了后来作为拜占庭帝国首都的城市，他们以希腊国王“拜占斯”（Byzas）之名为其命名。
  - source_span: L166
    text: 由于占据欧洲及亚洲间有利地理位置，拜占斯起初是一个贸易城市。
  - source_span: L166
    text: 其绝佳的地理位置吸引了罗马康斯坦丁（Constantine）大帝，康斯坦丁于330年在这里重建皇宫。
  - source_span: L166
    text: 337年，康斯坦丁大帝去世后，这座城市更名为君士坦丁堡。
  - source_span: L166
    text: 它延续了千年之久，直到1453年奥斯曼土耳其对其发动进攻。
  evidence_ref:
    doc_id: ch03-classical-byzantine
    source_file: 02-sources/ch03-classical-byzantine/raw.md
    source_span: L166
created: '2026-12-04'
updated: '2026-12-04'
process_ref: 待填
---

## 待填清单

- [ ] `sub_type`：person 的子类型，按 `02-instance/instance-schema.yaml` 取值
- [ ] `sentence_summary`：这段原文到底支撑了哪一句断言
- [ ] `process_ref`：填完后在 `03-processing/<doc>/process/log.md` 加 `### byzas` 一节，指到这里
- [ ] 正文各字段组：只写原文能撑住的内容，撑不住的写「本章未载」，不许拿常识补
- [ ] 关系：本卡是因哪条边被建的，反方向要不要也写一条（互反对成对出现才走得通）

## 内容

### 描述

待填。

### 名称

| 项目 | 内容 | 依据 |
|---|---|---|
| 中文名 | 拜占斯 | S1 |
| 英文名 | 待填 | S1 |
| 原文写法 | 待填 | S1 |

### 基本信息

| 项目 | 内容 | 依据 |
|---|---|---|
| 所在 | 待填 | S1 |

## 关系与证据

### 关系记录

| 方向与关系 | 关联知识元 | 语境与证据 |
|---|---|---|
| 待填（本卡被建起来的那条边，反向写一条） | 待填 | L166 |
