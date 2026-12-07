#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""开放问题裁决门禁：每条 open_question 必须被裁决，且裁决得说全。

为什么需要它：
    16 个问题此前散在 4 个配置文件里，一个 status 都没有。半年后再看，
    没人知道哪条已经定了、哪条在等证据、哪条是当时图省事搁下的。
    状态不是给人看的备注，是「下次遇到同类情形该照哪条办」的唯一索引。

校验规则：
    Q.NO_STATUS         缺 status
    Q.BAD_STATUS        status 不在 decided / parked / merged
    Q.NO_DECISION       decided 却没写 decision
    Q.NO_BASIS          没有 basis（凭什么这么定）
    Q.PARKED_NO_TRIGGER parked 却没写 trigger（没有解冻条件 = 永远搁着）
    Q.MERGED_UNKNOWN    merged_into 指向不存在的 id
    Q.DUP_ID            跨文件 id 重复

用法：
    python scripts/check_questions.py [--summary] [--config-dir 00-config]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
FILES = ["domain-adaptation", "instance-adaptation", "boundary-rules", "evidence-adaptation"]
OK = {"decided", "parked", "merged"}


def load(cfg: Path | None = None) -> list[dict]:
    out = []
    base = cfg if cfg is not None else ROOT / "00-config"
    for f in FILES:
        p = base / f"{f}.yaml"
        if not p.exists():
            continue
        d = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
        for q in (d.get("open_questions") or []):
            if isinstance(q, dict):
                out.append({"file": f, **q})
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--summary", action="store_true")
    ap.add_argument("--config-dir", default="")
    a = ap.parse_args()
    qs = load(Path(a.config_dir) if a.config_dir else None)
    errs: list[tuple[str, str]] = []
    seen: dict[str, str] = {}

    for q in qs:
        qid = str(q.get("id") or "?")
        src = q["file"]
        if qid in seen:
            errs.append(("Q.DUP_ID", f"{qid} 在 {seen[qid]} 与 {src} 重复"))
        seen[qid] = src

        st = str(q.get("status") or "")
        if not st:
            errs.append(("Q.NO_STATUS", f"{src}#{qid} 未标状态"))
            continue
        if st not in OK:
            errs.append(("Q.BAD_STATUS", f"{src}#{qid} status={st}"))
            continue
        if st == "decided" and not str(q.get("decision") or "").strip():
            errs.append(("Q.NO_DECISION", f"{src}#{qid} 标了 decided 却没写 decision"))
        if not str(q.get("basis") or "").strip():
            errs.append(("Q.NO_BASIS", f"{src}#{qid} 缺 basis"))
        if st == "parked" and not str(q.get("trigger") or "").strip():
            errs.append(("Q.PARKED_NO_TRIGGER", f"{src}#{qid} 搁置但没写 trigger"))
        if st == "merged":
            tgt = str(q.get("merged_into") or "")
            if not tgt:
                errs.append(("Q.MERGED_UNKNOWN", f"{src}#{qid} merged 但没写 merged_into"))

    # merged_into 指向必须存在
    ids = {str(q.get("id")) for q in qs}
    for q in qs:
        tgt = str(q.get("merged_into") or "")
        if tgt and tgt not in ids:
            errs.append(("Q.MERGED_UNKNOWN", f"{q['file']}#{q.get('id')} 指向不存在的 {tgt}"))

    if a.summary:
        from collections import Counter
        c = Counter(str(q.get("status") or "(空)") for q in qs)
        print("开放问题 " + str(len(qs)) + " 条：" +
              "、".join(f"{k} {v}" for k, v in sorted(c.items())))
        if errs:
            print(f"裁决不完整 {len(errs)} 处")
            for code, msg in errs:
                print(f"  E {code}  {msg}")
            return 1
        print("全部已裁决，且 decided 有依据、parked 有解冻条件")
        return 0

    for code, msg in errs:
        print(f"E {code}  {msg}")
    print(f"\n合计 {len(qs)} 条，问题 {len(errs)} 处")
    return 1 if errs else 0


if __name__ == "__main__":
    raise SystemExit(main())
