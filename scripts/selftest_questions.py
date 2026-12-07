#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""裁决门禁反向自检：注入篡改，必须被拒；真数据必须不误报。

测的是一件事：**这道门能不能抓出「忘了裁决」**。
门禁最怕的不是漏判，而是把「没标状态」当成「已处理」放过去——
那样 16 个问题会年年躺在配置里，看起来一个不少，其实一个没答。
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CFG = ["domain-adaptation", "instance-adaptation", "boundary-rules", "evidence-adaptation"]


def fresh(tmp: Path) -> Path:
    dst = tmp / "cfg"
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True)
    for f in CFG:
        shutil.copy2(ROOT / "00-config" / f"{f}.yaml", dst / f"{f}.yaml")
    return dst


def edit(cfg: Path, name: str, fn) -> None:
    p = cfg / f"{name}.yaml"
    d = yaml.safe_load(p.read_text(encoding="utf-8"))
    fn(d)
    p.write_text(yaml.safe_dump(d, allow_unicode=True, sort_keys=False, width=200),
                 encoding="utf-8")


def run(cfg: Path) -> list[str]:
    p = subprocess.run([sys.executable, "scripts/check_questions.py", "--config-dir", str(cfg)],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    return [ln for ln in (p.stdout or "").splitlines() if ln.startswith("E ")]


def main() -> int:
    tmp = Path(tempfile.mkdtemp())
    passed = failed = 0

    def expect(name: str, want: str, mutate) -> None:
        nonlocal passed, failed
        cfg = fresh(tmp)
        mutate(cfg)
        got = run(cfg)
        ok = any(want in g for g in got)
        print(f"  [{'PASS' if ok else 'FAIL'}] {name} → 期望 {want}，实得 {got or '无报错'}")
        passed += ok
        failed += (not ok)

    # 0 反例：真数据必须无报错
    cfg = fresh(tmp)
    got = run(cfg)
    ok = not got
    print(f"  [{'PASS' if ok else 'FAIL'}] 真数据 → 期望无报错，实得 {got or '无报错'}")
    passed += ok
    failed += (not ok)

    # 1 删掉 status
    expect("删掉 status", "Q.NO_STATUS",
           lambda c: edit(c, "domain-adaptation",
                          lambda d: d["open_questions"][0].pop("status")))

    # 2 status 写自造值
    expect("status 写自造值", "Q.BAD_STATUS",
           lambda c: edit(c, "evidence-adaptation",
                          lambda d: d["open_questions"][0].__setitem__("status", "maybe")))

    # 3 删掉 basis
    expect("删掉 basis", "Q.NO_BASIS",
           lambda c: edit(c, "boundary-rules",
                          lambda d: d["open_questions"][0].pop("basis")))

    # 4 parked 删掉 trigger（没有解冻条件 = 永远搁着）
    def kill_trigger(c):
        def f(d):
            for q in d["open_questions"]:
                if q.get("status") == "parked":
                    q.pop("trigger", None)
                    return
        edit(c, "domain-adaptation", f)
    expect("parked 缺解冻条件", "Q.PARKED_NO_TRIGGER", kill_trigger)

    # 5 merged_into 指向不存在的 id
    def bad_merge(c):
        def f(d):
            for q in d["open_questions"]:
                if q.get("merged_into"):
                    q["merged_into"] = "Q999"
                    return
        edit(c, "instance-adaptation", f)
    expect("merged 指向不存在的 id", "Q.MERGED_UNKNOWN", bad_merge)

    # 6 decided 却清空 decision
    def blank_decision(c):
        def f(d):
            for q in d["open_questions"]:
                if q.get("status") == "decided":
                    q["decision"] = ""
                    return
        edit(c, "instance-adaptation", f)
    expect("decided 却没写结论", "Q.NO_DECISION", blank_decision)

    # 7 同 id 跨文件重复
    def dup(c):
        def f(d):
            d["open_questions"].append({"id": "Q1", "question": "重复项", "status": "parked",
                                        "decision": "x", "basis": "x", "trigger": "x"})
        edit(c, "evidence-adaptation", f)
    expect("跨文件 id 重复", "Q.DUP_ID", dup)

    shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n反向自检：{passed}/{passed + failed} 通过")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
