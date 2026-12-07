#!/usr/bin/env python3
"""selftest_relations.py — 关系导出的反向自检。

不是「跑一遍看有没有崩」，而是造五张假卡，每张埋一个已知的坑，
看导出器能不能按约定处置。任何一项不符即失败。

    1  双通道声明  同一条边在 frontmatter 与表里各写一次 → 只出 1 条，declared_in 有 2 项
    2  占位行      「（无）|—|…」 → 不出边，进 placeholders
    3  悬空目标    链接指向不存在的卡 → 保留边，object_built=false，进 dangling
    4  未登记谓词  用词表外谓词 → predicate_registered=false，边仍保留
    5  互反对      A→p→B 且 B→q→A → 识别 1 对，独立事实 = 边数 − 1

用法：python scripts/selftest_relations.py
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import export_relations as X  # noqa: E402

CARD = """---
title: {title}
type: {type}
{extra}---

## 内容

占位正文。

## 关系与证据

### 关系记录

| 方向与关系 | 关联知识元 | 语境与证据 |
|---|---|---|
{rows}
"""


def card(title: str, type_: str, rows: str = "| （无） | — | 此卡无关系 |",
         rel: str = "") -> str:
    extra = f"relations:\n{rel}" if rel else ""
    return CARD.format(title=title, type=type_, extra=extra, rows=rows)


def write(root: Path, rel: str, text: str) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


CASES: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    CASES.append((name, ok, detail))


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        # 1 双通道：甲 与 乙 各声明一次同一条边
        write(root, "terms/a.md", card(
            "甲", "term",
            rows="| → 晚于（`follows`） | [乙](terms/b.md) | S1，L10：甲乙先后 |",
            rel="- relation_type: follows\n  target: terms/b.md\n"))
        write(root, "terms/b.md", card("乙", "term"))
        # 3 悬空 + 4 未登记谓词：丙 指向不存在的「丁」，谓词用词表外的 made_up
        write(root, "terms/c.md", card(
            "丙", "term",
            rows="| → 自造（`made_up`） | [丁](terms/d.md) | S1，L20：丙丁不相干 |"))
        # 5 互反对：戊 ⇄ 己
        write(root, "terms/e.md", card(
            "戊", "term",
            rows="| → 属于（`part_of`） | [己](terms/f.md) | S1，L30 |",
            rel="- relation_type: part_of\n  target: terms/f.md\n"))
        write(root, "terms/f.md", card(
            "己", "term",
            rows="| ← 含（`has_part`） | [戊](terms/e.md) | S1，L30 |",
            rel="- relation_type: has_part\n  target: terms/e.md\n"))
        # 2 占位行：庚 只有占位行
        write(root, "terms/g.md", card("庚", "term"))

        preds = {"follows": {"domain": ["term"], "range": ["term"]},
                 "part_of": {}, "has_part": {}}
        res = X.collect(root, preds)
        g = X.build_graph(res)
        rels = {(e["subject"], e["predicate"], e["object"]): e for e in res["relations"]}

        # 1 去重
        e = rels.get(("terms/a", "follows", "terms/b"))
        check("双通道声明合成一条边", e is not None and len(res["relations"]) == 4,
              f"边数={len(res['relations'])}，期望 4（a→b、c→d、e→f、f→e）")
        check("两处声明都记在 declared_in",
              bool(e) and len(e["declared_in"]) == 2,
              f"declared_in={len(e['declared_in']) if e else '无'}")

        # 2 占位行
        ph = [p for p in res["placeholders"] if p["file"] == "terms/g.md"]
        check("占位行不算边且单列", len(ph) == 1
              and not any(k[0] == "terms/g" for k in rels),
              f"占位行={len(res['placeholders'])}")

        # 3 悬空
        d = rels.get(("terms/c", "made_up", "terms/d"))
        check("悬空目标保留边但不建节点", bool(d) and d["object_built"] is False,
              f"object_built={d['object_built'] if d else '无边'}")
        check("悬空目标进队列", [x["id"] for x in res["dangling"]] == ["terms/d"],
              f"dangling={[x['id'] for x in res['dangling']]}")

        # 4 未登记谓词
        check("词表外谓词标记但不删边",
              bool(d) and d["predicate_registered"] is False,
              f"registered={d['predicate_registered'] if d else '无边'}")
        check("词表内谓词标记为已登记",
              rels[("terms/a", "follows", "terms/b")]["predicate_registered"] is True)

        # 5 互反对
        pair = res["pairs"]
        check("互反对识别为一对", len(pair) == 1, f"pairs={len(pair)}")
        check("独立事实 = 边数 − 互反对",
              g["meta"]["independent_facts"] == g["meta"]["edges"] - 1,
              f"{g['meta']['independent_facts']} vs {g['meta']['edges']}-1")
        check("互反标记双向可查",
              all(e2.get("reciprocal") for e2 in
                  (rels[("terms/e", "part_of", "terms/f")],
                   rels[("terms/f", "has_part", "terms/e")])))

        # 6 稳定性：同一输入两次导出，id 不变
        res2 = X.collect(root, preds)
        ids1 = sorted(e["id"] for e in res["relations"])
        ids2 = sorted(e["id"] for e in res2["relations"])
        check("重复导出 id 稳定", ids1 == ids2)

    ok = sum(1 for _, o, _ in CASES if o)
    for name, o, detail in CASES:
        print(f"  [{'PASS' if o else 'FAIL'}] {name}" + (f"　{detail}" if not o else ""))
    print(f"关系导出自检：{ok}/{len(CASES)} 通过")
    return 0 if ok == len(CASES) else 1


if __name__ == "__main__":
    sys.exit(main())
