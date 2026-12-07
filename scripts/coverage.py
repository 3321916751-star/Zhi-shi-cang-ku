#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""章节覆盖率：哪些段落已经进了卡，哪些还没有；候选是否都有裁决。

不看"写了多少字"，只看两件事：
1. 原件（segments.yaml）的每一段，有没有被某张卡的引文覆盖到；
2. candidates.yaml 的每个候选，在 decisions.yaml 里有没有处置。

输出 03-processing/<doc_id>/coverage.md 与 coverage.yaml。

用法：
    python -X utf8 -B scripts/coverage.py --doc-id ch01-prehistory
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ku_parse as K  # noqa: E402
from verify_quotes import Doc, load_registry  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "02-sources"
UNITS = ROOT / "04-knowledge" / "units"


def quote_ranges(doc: Doc, units: Path) -> list[tuple[int, int, str]]:
    """所有卡里引用该 doc 的引文，返回 (起始行, 结束行, 卡片 slug)。"""
    out = []
    for p in K.iter_cards(units):
        card = K.parse(p)
        if card.lineage != "pnp":
            continue
        for src in card.sources:
            if str((src.get("evidence_ref") or {}).get("doc_id") or "") != doc.doc_id:
                continue
            for q in src.get("original_quotes") or []:
                text = str((q or {}).get("text") or "") if isinstance(q, dict) else str(q)
                for a, b in doc.locate(text):
                    out.append((a, b, card.slug))
    return out


def candidate_triage(decisions: dict) -> tuple[dict[str, str], list[str]]:
    """候选名 → 处置；以及未被任何裁决覆盖的候选。"""
    action: dict[str, str] = {}
    for d in decisions.get("decisions") or []:
        names = d.get("names") or ([d["name"]] if d.get("name") else [])
        names = list(names) + list(d.get("aliases") or [])
        for n in names:
            action[n] = d["action"]
    return action, []


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--doc-id", required=True)
    ap.add_argument("--units", default=str(UNITS))
    args = ap.parse_args()

    base = SRC / args.doc_id
    seg = yaml.safe_load((base / "segments.yaml").read_text(encoding="utf-8"))
    cand = yaml.safe_load((base / "candidates.yaml").read_text(encoding="utf-8"))
    dec = yaml.safe_load((ROOT / "03-processing" / args.doc_id / "decisions.yaml").read_text(encoding="utf-8"))

    doc = Doc(load_registry()[args.doc_id])
    ranges = quote_ranges(doc, Path(args.units))

    segs = seg["segments"]
    spans = []
    for i, s in enumerate(segs):
        end = segs[i + 1]["line"] - 1 if i + 1 < len(segs) else s["line"] + s["text"].count("\n") + 40
        spans.append((s, end))

    hit = collections.Counter()
    for s, end in spans:
        for a, b, slug in ranges:
            if a <= end and b >= s["line"]:
                hit[s["id"]] += 1

    per_section = []
    for sec in seg["sections"]:
        mine = [s for s, _ in spans if s["section_id"] == sec["id"]]
        if not mine:
            per_section.append({"id": sec["id"], "title": sec["title"], "paragraphs": 0,
                                "quoted": 0, "chars": 0, "quoted_chars": 0})
            continue
        per_section.append({
            "id": sec["id"], "title": sec["title"],
            "paragraphs": len(mine),
            "quoted": sum(1 for s in mine if hit[s["id"]]),
            "chars": sum(s["chars"] for s in mine),
            "quoted_chars": sum(s["chars"] for s in mine if hit[s["id"]]),
        })

    uncovered = [{"id": s["id"], "section": s["section"], "line": s["line"],
                  "chars": s["chars"], "head": s["text"][:46]} for s, _ in spans if not hit[s["id"]]]

    action, _ = candidate_triage(dec)
    names = [c["name"] for c in cand["candidates"]]
    undecided = [n for n in names if n not in action]
    tri = collections.Counter(action.get(n, "未裁决") for n in names)

    cards = [K.parse(p) for p in K.iter_cards(Path(args.units))]
    cards = [c for c in cards if any(str((s.get("evidence_ref") or {}).get("doc_id") or "") == args.doc_id
                                    for s in c.sources)]
    by_type = collections.Counter(c.type for c in cards)

    total_par = len(segs)
    total_hit = sum(1 for s in segs if hit[s["id"]])
    payload = {
        "doc_id": args.doc_id,
        "generated_by": "scripts/coverage.py",
        "generated_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "paragraphs": total_par,
        "paragraphs_quoted": total_hit,
        "chars": sum(s["chars"] for s in segs),
        "chars_quoted": sum(s["chars"] for s in segs if hit[s["id"]]),
        "cards": len(cards),
        "cards_by_type": dict(by_type),
        "sections": per_section,
        "uncovered": uncovered,
        "candidates": {"total": len(names), "triage": dict(tri), "undecided": undecided},
    }
    out_dir = ROOT / "03-processing" / args.doc_id
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "coverage.yaml").write_text(
        yaml.safe_dump(payload, allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")

    L = []
    a = L.append
    a(f"# {args.doc_id} 覆盖报告")
    a("")
    a(f"> 生成：scripts/coverage.py · {payload['generated_at']}")
    a(f"> 原件：{seg['chapter_title']}（{seg['counts']['lines']} 行 / {total_par} 段 / {seg['counts']['sentences']} 句 / {seg['counts']['figures']} 图）")
    a("")
    a("## 1 总量")
    a("")
    a("| 指标 | 数 |")
    a("|---|---|")
    a(f"| 段落 | {total_par} |")
    a(f"| 被引文覆盖的段落 | {total_hit}（{total_hit / max(total_par, 1):.0%}） |")
    a(f"| 字数 | {payload['chars']} |")
    a(f"| 被覆盖字数 | {payload['chars_quoted']}（{payload['chars_quoted'] / max(payload['chars'], 1):.0%}） |")
    a(f"| 卡片 | {len(cards)}（" + "、".join(f"{k} {v}" for k, v in by_type.most_common()) + "） |")
    a("")
    a("## 2 各节覆盖")
    a("")
    a("| 节 | 段 | 已覆盖段 | 字数 | 已覆盖字数 |")
    a("|---|---:|---:|---:|---:|")
    for s in per_section:
        a(f"| {s['id']} {s['title']} | {s['paragraphs']} | {s['quoted']} | {s['chars']} | {s['quoted_chars']} |")
    a("")
    a("## 3 尚未建卡的段落（下一步的原料）")
    a("")
    if uncovered:
        a("| 段 | 行 | 字数 | 起头 |")
        a("|---|---:|---:|---|")
        for u in uncovered:
            a(f"| `{u['id']}` | {u['line']} | {u['chars']} | {u['head']}… |")
    else:
        a("无——每一段都被至少一张卡的引文覆盖。")
    a("")
    a("## 4 候选处置")
    a("")
    a("| 处置 | 数 |")
    a("|---|---|")
    for k, v in tri.most_common():
        a(f"| {k} | {v} |")
    a("")
    if undecided:
        a(f"未裁决 {len(undecided)} 个：" + "、".join(undecided))
    else:
        a("全部候选都有处置。")
    a("")
    (ROOT / "03-processing" / args.doc_id / "coverage.md").write_text("\n".join(L), encoding="utf-8")

    print(f"段落 {total_par} 中被引文覆盖 {total_hit}（{total_hit / max(total_par, 1):.0%}）")
    print(f"字数 {payload['chars']} 中被覆盖 {payload['chars_quoted']}")
    print(f"卡片 {len(cards)}：" + "、".join(f"{k}{v}" for k, v in by_type.most_common()))
    print(f"候选 {len(names)}：" + "、".join(f"{k}{v}" for k, v in tri.most_common()))
    if undecided:
        print(f"未裁决 {len(undecided)}：{'、'.join(undecided[:12])}")
    print(f"未覆盖段落 {len(uncovered)} → 03-processing/{args.doc_id}/coverage.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
