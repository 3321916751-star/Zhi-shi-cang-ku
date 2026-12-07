#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""建卡定义预检：校验 cards-def*.py 的引文 sq 越界与 field/claims 引用是否存在。

用法: python -X utf8 -B scripts/_validate_defs.py <doc_id>
在 make_cards.py build 之前跑，硬错误必须清零。
"""
import importlib.util
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
doc_id = sys.argv[1]
seg = yaml.safe_load((ROOT / "02-sources" / doc_id / "segments.yaml").read_text(encoding="utf-8"))
by_line = {s["line"]: s for s in seg["segments"]}
cards = []
for i, p in enumerate(sorted((ROOT / "03-processing" / doc_id).glob("cards-def*.py"))):
    spec = importlib.util.spec_from_file_location(f"d{i}", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    cards.extend(m.CARDS)

bad = 0
slugs = [c["slug"] for c in cards]
dup = {x for x in slugs if slugs.count(x) > 1}
if dup:
    print("DUP slug:", dup)
    bad += 1
for c in cards:
    valid = set(f"{g}/{r[0]}" for g, rows in c["fields"].items() for r in rows)
    for i, q in enumerate(c["quotes"], 1):
        f = q.get("field")
        if f and f not in valid:
            print(f"! {c['slug']} q{i} field 不存在: {f}")
            bad += 1
        for cl in (q.get("claims") or []):
            if cl and cl not in valid:
                print(f"! {c['slug']} q{i} claim 不存在: {cl}")
                bad += 1
        if "sq" not in q:
            continue
        ln, idx = q["sq"]
        s = by_line.get(ln)
        if not s:
            print(f"! {c['slug']} q{i} L{ln} 无此段起始行")
            bad += 1
        elif idx >= len(s["sentences"]):
            print(f"! {c['slug']} q{i} L{ln} s{idx} 越界(共{len(s['sentences'])})")
            bad += 1
        elif s["truncated"] and idx == len(s["sentences"]) - 1:
            print(f"~ {c['slug']} q{i} L{ln} s{idx} 截断末句(不可作证据): {s['sentences'][idx]['text'][:30]}")
            bad += 1
print(f"{doc_id}: {len(cards)} 卡，硬错误 {bad}")
raise SystemExit(1 if bad else 0)
