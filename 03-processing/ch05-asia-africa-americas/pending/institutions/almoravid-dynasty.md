---
# 待建卡骨架 · 由 scripts/scaffold_pending.py 生成，不是卡。
# 骨架上带着「待填」时不得 promote；填完并过门禁后才可入库。
title: almoravid-dynasty
name_en: 待填
type: institution
sub_type: 待填
evidence_status: pending
pending: true
blocked_by: 关系 `disputed_with` 指向本卡（来自 institutions/ghana-empire），卡未建，边悬空
sources:
- citation: 设计史（书名与版本待确认），第05章「亚洲、非洲和美洲」；MinerU 章节导出，doc_id=ch05-asia-africa-americas
  location: 第05章「非洲」；c05.s08.p09；L192
  sentence_summary: 待填（这段原文支撑了什么断言）
  original_quotes:
  - source_span: L?
    text: 待填（回原件抄逐字引文）
  evidence_ref:
    doc_id: ch05-asia-africa-americas
    source_file: 02-sources/ch05-asia-africa-americas/raw.md
    source_span: L?
created: '2026-12-05'
updated: '2026-12-05'
process_ref: 待填
---

## 待填清单

- [ ] `sub_type`：institution 的子类型，按 `02-instance/instance-schema.yaml` 取值
- [ ] `sentence_summary`：这段原文到底支撑了哪一句断言
- [ ] `process_ref`：填完后在 `03-processing/<doc>/process/log.md` 加 `### almoravid-dynasty` 一节，指到这里
- [ ] 正文各字段组：只写原文能撑住的内容，撑不住的写「本章未载」，不许拿常识补
- [ ] 关系：本卡是因哪条边被建的，反方向要不要也写一条（互反对成对出现才走得通）

## 内容

### 描述

待填。

### 名称

| 项目 | 内容 | 依据 |
|---|---|---|
| 中文名 | almoravid-dynasty | S1 |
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
| 待填（本卡被建起来的那条边，反向写一条） | 待填 | L? |
