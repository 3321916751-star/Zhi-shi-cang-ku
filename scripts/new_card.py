#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按注册表生成一张空知识元卡的骨架。

只生成**结构**，不写任何内容：所有内容位置留「（待填）」，因此生成的卡
一定通不过 validate_ku.py——这是故意的，避免空壳卡混进知识库。

正文分组取自注册表中该类的中文分组（PNP 原文），字段表列为空。

用法：
    python scripts/new_card.py --type work --slug thonet-bentwood-chair --title "索耐特曲木椅"
    python scripts/new_card.py --type institution --slug bauhaus --title "包豪斯" --name-en Bauhaus --dry-run
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "01-domain/ku-types.yaml"
DEFAULT_GROUPS = ["名称", "基本信息", "详细条目", "本章相关内容"]   # 共用正文骨架
PENDING = "（待填）"


def build_card(reg: dict, args) -> tuple[Path, str]:
    t = reg["types"].get(args.type)
    if t is None:
        raise SystemExit(f"未知类型 `{args.type}`，可选：{'、'.join(reg['types'])}")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", args.slug):
        raise SystemExit(f"slug 必须是小写字母/数字/连字符：{args.slug}")

    directory = t.get("directory") or f"04-knowledge/units/{args.type}s/"
    path = ROOT / directory / f"{args.slug}.md"
    today = dt.date.today().isoformat()

    fm = {
        "title": f"{args.title}（{args.name_en}）" if args.name_en else args.title,
        "name_en": args.name_en or PENDING,
        "type": args.type,
        "evidence_status": "unverified",
        "sources": [
            {
                "citation": PENDING,
                "location": PENDING,
                "sentence_summary": PENDING,
            }
        ],
        "created": today,
        "updated": today,
    }
    # 不预置 sub_type：留「（待填）」会被门禁判为未登记子类，反而制造噪音。
    # 需要标注时按正文「子类提示」的词表自行加，并写明判断依据。

    L = ["---", yaml.safe_dump(fm, allow_unicode=True, sort_keys=False, width=100).strip(), "---", ""]
    L += ["## 内容", "", "### 描述", "",
          f"**中文：** {PENDING}", "", f"**English:** {PENDING}", ""]

    groups = [g["name"] for g in t.get("groups", [])] or DEFAULT_GROUPS
    for g in groups:
        L += [f"### {g}", "", "| 项目 | 内容 | 依据 |", "|---|---|---|",
              f"| {PENDING} | {PENDING} | S1 |", ""]

    if t.get("sub_types"):
        subs = (t["sub_types"] or {}).get("list") or []
        if subs:
            L += ["### 子类提示", "",
                  "> 该类型的子类词表尚未经来源验证（proposed）。确需标注时在 frontmatter 加 "
                  "`sub_type:`，取值限于：" + "、".join(f"`{x}`" for x in subs) + "。", ""]

    if t["fields"]:
        L += ["### 字段自查清单", "",
              "> 下列字段来自原契约，建卡时逐项确认；不适用写「不适用」并说明原因，不要留空。", ""]
        for f in t["fields"]:
            req = {"required": "必填", "required_when": f"条件必填·{f.get('when','')}",
                   "optional": "可选"}[f["requirement"]]
            L.append(f"- [ ] `{f['name']}`（{req}）— {f['desc']}")
        L.append("")

    L += ["## 关系与证据", "", "### 身份与外部链接", "",
          "| 项目 | 内容 | 依据 |", "|---|---|---|",
          f"| {PENDING} | {PENDING} | S1 |", "",
          "### 关系记录", "", "| 方向与关系 | 关联知识元 | 语境与证据 |", "|---|---|---|",
          f"| {PENDING}（`{PENDING}`） | {PENDING} | S1，{PENDING} |", ""]

    return path, "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("--type", required=True)
    ap.add_argument("--slug", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--name-en", default="")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    reg = yaml.safe_load(REGISTRY.read_text(encoding="utf-8"))
    path, text = build_card(reg, args)

    if args.dry_run:
        print(text)
        return 0
    if path.exists():
        raise SystemExit(f"目标已存在，拒绝覆盖：{path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    print(f"已生成骨架：{path.relative_to(ROOT)}")
    print("接下来：填 sources 与正文 → 运行 python scripts/check_instance.py <该文件>")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
