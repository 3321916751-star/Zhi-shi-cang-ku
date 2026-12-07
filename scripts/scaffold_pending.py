#!/usr/bin/env python3
"""scaffold_pending.py — 把悬空端点变成「待建卡骨架」，并在通过门禁后才允许入库。

为什么不是「自动建卡」：`AGENTS.md` 明令空壳卡不得进库，`new_card.py` 生成的骨架
故意通不过校验。悬空端点若直接建成卡，等于用一张空卡把账做平——悬空消失了，知识没增加。
所以这里分两步：

  1. 骨架（自动，每次导出后跑）：落到 03-processing/<doc>/pending/<type>/<slug>.md，
     只预填能确证的东西——类型（按链接目录）、来源、行号、逐字引文、卡内自带的命名理由。
     其余一律写「待填」，且带 `pending: true`，永不进 04-knowledge。
  2. 入库（手动，一条命令）：`--promote <id>` 先查还有没有「待填」，再跑
     check_instance + verify_quotes，全过才复制进 units；任何一步不过就拒绝并保留原件。

这样「重跑自动建」指的是骨架自动长出来，不是卡自动成立。

用法：
    python scripts/scaffold_pending.py                 # 按 06-graph/dangling-queue.yml 生成骨架
    python scripts/scaffold_pending.py --dry           # 只列将要做的事
    python scripts/scaffold_pending.py --promote places/saint-acheul
    python scripts/scaffold_pending.py --selftest      # 4 项反向自检
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
UNITS = ROOT / "04-knowledge" / "units"
QUEUE = ROOT / "06-graph" / "dangling-queue.yml"
PENDING = ROOT / "03-processing" / "ch01-prehistory" / "pending"
RAW = ROOT / "02-sources" / "ch01-prehistory" / "raw.md"

DIR_TYPE = {"works": "work", "procedures": "procedure", "persons": "person",
            "places": "place", "terms": "term", "events": "event",
            "institutions": "institution", "publications": "publication",
            "archives": "archive", "families": "family"}

TEMPLATE = """---
# 待建卡骨架 · 由 scripts/scaffold_pending.py 生成，不是卡。
# 骨架上带着「待填」时不得 promote；填完并过门禁后才可入库。
title: {title}
name_en: 待填
type: {type}
sub_type: 待填
evidence_status: pending
pending: true
blocked_by: {blocked_by}
sources:
- citation: {citation}
  location: {location}
  sentence_summary: 待填（这段原文支撑了什么断言）
  original_quotes:
{quotes}
  evidence_ref:
    doc_id: {doc_id}
    source_file: {source_file}
    source_span: {span}
created: '{today}'
updated: '{today}'
process_ref: 待填
---

## 待填清单

- [ ] `sub_type`：{type} 的子类型，按 `02-instance/instance-schema.yaml` 取值
- [ ] `sentence_summary`：这段原文到底支撑了哪一句断言
- [ ] `process_ref`：填完后在 `03-processing/<doc>/process/log.md` 加 `### {slug}` 一节，指到这里
- [ ] 正文各字段组：只写原文能撑住的内容，撑不住的写「本章未载」，不许拿常识补
- [ ] 关系：本卡是因哪条边被建的，反方向要不要也写一条（互反对成对出现才走得通）

## 内容

### 描述

待填。

### 名称

| 项目 | 内容 | 依据 |
|---|---|---|
| 中文名 | {title} | S1 |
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
| 待填（本卡被建起来的那条边，反向写一条） | 待填 | {span} |
"""


def load_queue(path: Path = QUEUE) -> list[dict]:
    if not path.exists():
        return []
    d = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return d.get("dangling") or []


def slug_of(target: str) -> tuple[str, str]:
    """places/saint-acheul → ("places", "saint-acheul")。"""
    parts = target.split("/")
    slug = parts[-1]
    d = parts[-2] if len(parts) > 1 else ""
    return d, slug


def quotes_from_subject(subject: str, span: str) -> list[str]:
    """从「指向悬空端点的那张卡」里取同 span 的逐字引文——已过门禁的句子，不另造。"""
    p = UNITS / f"{subject}.md"
    if not p.exists():
        return []
    fm = yaml.safe_load(re.match(r"---\n(.*?)\n---", p.read_text(encoding="utf-8"), re.S).group(1))
    out = []
    for src in fm.get("sources") or []:
        for q in src.get("original_quotes") or []:
            if isinstance(q, dict) and str(q.get("source_span") or "") == span:
                out.append(str(q.get("text") or ""))
    return out


def pending_dir(entry: dict) -> Path:
    """骨架落到「提出这条边的那一章」的 pending 目录里。

    多章同库后不能再用 ch01 的固定路径：dangling-queue.yml 每条都带 doc_id，
    按它取目录；缺 doc_id 时才退回 ch01（第一章遗留队列没有这个键）。
    """
    did = str(entry.get("doc_id") or "ch01-prehistory")
    return ROOT / "03-processing" / did / "pending"


def build_one(entry: dict, dry: bool = False) -> dict:
    target = entry["id"]
    d, slug = slug_of(target)
    dest = pending_dir(entry) / d / f"{slug}.md"
    if dest.exists():
        return {"id": target, "action": "skip", "path": dest, "why": "骨架已存在"}
    if (UNITS / f"{target}.md").exists():
        return {"id": target, "action": "skip", "path": dest, "why": "卡已存在，无需骨架"}

    type_ = DIR_TYPE.get(d) or entry.get("type") or "待定"
    span = (entry.get("spans") or ["L?"])[0]
    subject = (entry.get("from") or [""])[0]
    card = UNITS / f"{subject}.md"
    citation, location, doc_id, src_file = "待填", "待填", "ch01-prehistory", \
        "02-sources/ch01-prehistory/raw.md"
    if card.exists():
        fm = yaml.safe_load(re.match(r"---\n(.*?)\n---",
                                     card.read_text(encoding="utf-8"), re.S).group(1))
        s0 = (fm.get("sources") or [{}])[0]
        citation = str(s0.get("citation") or "待填")
        location = str(s0.get("location") or "待填")
        ref = s0.get("evidence_ref") or {}
        doc_id = str(ref.get("doc_id") or doc_id)
        src_file = str(ref.get("source_file") or src_file)

    quotes = quotes_from_subject(subject, span)
    qblock = "\n".join(f"  - source_span: {span}\n    text: {q}" for q in quotes) or \
        f"  - source_span: {span}\n    text: 待填（回原件抄逐字引文）"

    preds = "、".join(f"`{p}`" for p in (entry.get("predicates") or []))
    text = TEMPLATE.format(
        title=entry.get("label") or slug, type=type_, slug=slug,
        blocked_by=f"关系 {preds} 指向本卡（来自 {subject}），卡未建，边悬空",
        citation=citation, location=location, quotes=qblock, span=span,
        doc_id=doc_id, source_file=src_file, today=_today())

    if not dry:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text, encoding="utf-8")
    return {"id": target, "action": "create", "path": dest, "quotes": len(quotes)}


def _today() -> str:
    import datetime
    return datetime.date.today().isoformat()


def build_all(queue: list[dict], dry: bool = False) -> list[dict]:
    return [build_one(e, dry) for e in queue]


def promote(target: str) -> int:
    d, slug = slug_of(target)
    src = PENDING / d / f"{slug}.md"
    if not src.exists():
        print(f"没有待建卡骨架：{src}")
        return 2
    text = src.read_text(encoding="utf-8")
    # 骨架顶部的注释本身含「待填」二字，不算未填项
    left = [ln.strip() for ln in text.splitlines()
            if "待填" in ln and not ln.lstrip().startswith("#")]
    if left:
        print(f"拒绝入库：骨架里还剩 {len(left)} 处「待填」")
        for ln in left[:5]:
            print("  -", ln[:70])
        return 1
    dest = UNITS / f"{target}.md"
    if dest.exists():
        print(f"拒绝入库：{dest} 已存在，先决定是合并还是删除骨架")
        return 1
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)
    ok = True
    for cmd in (["check_instance.py", str(dest)], ["verify_quotes.py", str(dest)]):
        r = subprocess.run([sys.executable, str(ROOT / "scripts" / cmd[0])] + cmd[1:],
                           capture_output=True, text=True)
        tail = (r.stdout or "").strip().splitlines()
        print("\n".join(tail[-4:]) if tail else "")
        if r.returncode != 0 or "ERROR 0" not in (r.stdout or ""):
            ok = False
            break
    if not ok:
        dest.unlink()
        print("入库失败，已撤回；骨架仍在 pending/ 下，改完再 promote。")
        return 1
    print(f"已入库：{dest}（骨架保留在 pending/，确认无误后可删）")
    return 0


# ---------- 自检 ----------

def selftest() -> int:
    import tempfile
    cases = []

    def ck(name, ok, detail=""):
        cases.append((name, ok, detail))

    with tempfile.TemporaryDirectory() as td:
        global PENDING, UNITS
        keep = (PENDING, UNITS)
        PENDING, UNITS = Path(td) / "pending", Path(td) / "units"
        UNITS.mkdir(parents=True)
        try:
            # 造一张「指向悬空端点」的来源卡，让引文抽取真走一遍
            (UNITS / "procedures").mkdir(parents=True, exist_ok=True)
            (UNITS / "procedures/acheulean-industry.md").write_text(
                "---\n"
                "title: 阿舍利工业\n"
                "type: procedure\n"
                "sources:\n"
                "- citation: 测试用来源\n"
                "  location: 第1章 L42\n"
                "  original_quotes:\n"
                "  - source_span: L42\n"
                "    text: 19世纪人们在那里发现了这些工具的样品。\n"
                "---\n\n## 内容\n",
                encoding="utf-8")
            entry = {"id": "places/nowhere", "label": "某地", "type": "place",
                     "predicates": ["named_after"], "spans": ["L42"],
                     "from": ["procedures/acheulean-industry"], "in_degree": 1}
            r1 = build_one(entry)
            ck("悬空目标生成骨架", r1["action"] == "create" and r1["path"].exists())
            body = r1["path"].read_text(encoding="utf-8")
            ck("骨架标 pending 且不进 units",
               "pending: true" in body and not (UNITS / "places/nowhere.md").exists())
            ck("骨架带逐字引文", "19世纪人们在那里发现了这些工具的样品" in body)
            ck("骨架带待填清单", "待填清单" in body)

            r2 = build_one(entry)
            ck("重跑不覆盖已有骨架", r2["action"] == "skip")

            (UNITS / "places").mkdir(parents=True, exist_ok=True)
            (UNITS / "places/nowhere.md").write_text("x", encoding="utf-8")
            r3 = build_one(entry)
            ck("卡已存在则不再造骨架", r3["action"] == "skip" and "已存在" in r3["why"])
        finally:
            PENDING, UNITS = keep
    ok = sum(1 for _, o, _ in cases if o)
    for name, o, detail in cases:
        print(f"  [{'PASS' if o else 'FAIL'}] {name}" + (f"　{detail}" if not o else ""))
    print(f"待建卡骨架自检：{ok}/{len(cases)} 通过")
    return 0 if ok == len(cases) else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--promote", metavar="ID")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if a.promote:
        return promote(a.promote)
    q = load_queue()
    if not q:
        print("悬空队列为空（06-graph/dangling-queue.yml 无 dangling），无需建骨架。")
        return 0
    rows = build_all(q, a.dry)
    for r in rows:
        print(f"  [{r['action']}] {r['id']} → {r['path']}"
              + (f"（引文 {r.get('quotes', 0)} 条）" if r["action"] == "create" else f"（{r['why']}）"))
    n = sum(1 for r in rows if r["action"] == "create")
    print(f"共 {len(rows)} 个悬空端点，新建骨架 {n} 张" + ("（dry run，未落盘）" if a.dry else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
