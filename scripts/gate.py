#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""一章收尾的六道门，一条命令跑完。

  1. 卡结构   check_instance.py    一张卡能不能进库（含关系两端类型）
  2. 边界     audit_boundary.py    类型归属、子类、层级、他类分组（第四步新增）
  3. 裁决     check_questions.py   每个开放问题都有结论，parked 要有解冻条件（第六步新增）
  4. 引文     verify_quotes.py     每条引文能不能在原件里找到
  5. 证据     check_evidence.py    9 列证据表：字段回卡、引文回原件、判读台账合法（第五步新增）
  6. 状态     status.py            逐字段算状态，声明高于派生即失败（第五步新增）
  7. 覆盖     coverage.py          哪些段落还没进卡、候选是否都有处置

任何一道 ERROR 非零即整体失败。用法：
    python -X utf8 -B scripts/gate.py                       # 默认校验 04-knowledge/units
    python -X utf8 -B scripts/gate.py --doc-id ch01-prehistory
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable


def run(args: list[str]) -> tuple[int, str]:
    p = subprocess.run([PY, "-X", "utf8", "-B", *args], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8")
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def tail(text: str, n: int = 3) -> str:
    lines = [x for x in text.strip().splitlines() if x.strip()]
    return "\n".join(lines[-n:])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--units", default="04-knowledge/units")
    ap.add_argument("--doc-id", default="", help="给了就跑覆盖率")
    ap.add_argument("--selftest", action="store_true", help="连门禁自检一起跑")
    args = ap.parse_args()

    stages = [
        ("卡结构", ["scripts/check_instance.py", args.units, "--summary"]),
        ("类型边界", ["scripts/audit_boundary.py", args.units, "--summary"]),
        ("问题裁决", ["scripts/check_questions.py", "--summary"]),
        ("引文对原件", ["scripts/verify_quotes.py", args.units]),
        ("证据表", ["scripts/check_evidence.py"] + (["--doc-id", args.doc_id] if args.doc_id else [])),
        ("状态派生", ["scripts/status.py"]),
    ]
    if args.selftest:
        stages.append(("引文门禁自检", ["scripts/verify_quotes.py", "--selftest"]))
        stages.append(("实例门禁自检", ["scripts/selftest_instance.py"]))
        stages.append(("边界审计自检", ["scripts/selftest_boundary.py"]))
        stages.append(("证据门禁自检", ["scripts/selftest_evidence.py"]))
        stages.append(("裁决门禁自检", ["scripts/selftest_questions.py"]))
    if args.doc_id:
        stages.append(("覆盖", ["scripts/coverage.py", "--doc-id", args.doc_id]))

    bad = 0
    for name, cmd in stages:
        code, out = run(cmd)
        ok = code == 0
        bad += 0 if ok else 1
        print(f"[{'通过' if ok else '失败'}] {name}")
        print("        " + tail(out).replace("\n", "\n        "))
    print()
    print("结论：" + ("全部通过，本章可以结账" if not bad else f"{bad} 道门未过，不得结账"))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
