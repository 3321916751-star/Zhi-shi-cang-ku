#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""一次性：清理第5章定义里指向非原文实体的硬造关系边（H6），修正路径笔误。"""
from pathlib import Path
BASE = Path(__file__).resolve().parents[1] / "03-processing/ch05-asia-africa-americas"

# 硬造类目端点：不是原文里明确的直陈关系对象，删除该边（改占位行）
DROP_TARGETS = [
    "song-ceramics.md", "phoenician-ship.md", "european-horse-collar.md",
    "song-market-economy.md", "indian-craft.md", "african-craft.md",
    "mesoamerican-culture.md", "aramaic-script.md", "berber-script.md",
    "chinese-calligraphy.md", "tang-china-craft.md", "thule-culture.md",
]
# 路径笔误：旧 -> 新
FIX = {"../place/teotihuacan.md": "../places/teotihuacan.md",
       "../procedures/woodblock-printing.md": "../procedures/woodblock-printing-china.md"}

PLACEHOLDER = 'relations=[["（本章未记可与既有知识元相接的直陈关系）", "—", "S1：此处只有类名或推测性对照，非原文直陈对象，不造边（H6）"]]'

import re
for p in sorted(BASE.glob("cards-def*.py")):
    lines = p.read_text(encoding="utf-8").splitlines()
    out = []
    i = 0
    changed = 0
    while i < len(lines):
        ln = lines[i]
        if "relations=" in ln:
            # 收集整个 relations 表达式（可能跨行到闭合 ]）
            block = [ln]
            depth = ln.count("[") - ln.count("]")
            while depth > 0 and i + 1 < len(lines):
                i += 1
                block.append(lines[i])
                depth += lines[i].count("[") - lines[i].count("]")
            txt = "\n".join(block)
            if any(t in txt for t in DROP_TARGETS):
                indent = re.match(r"\s*", ln).group(0)
                out.append(indent + PLACEHOLDER)
                changed += 1
            else:
                for a, b in FIX.items():
                    txt = txt.replace(a, b)
                out.extend(txt.splitlines())
        else:
            out.append(ln)
        i += 1
    p.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"{p.name}: 清理 {changed} 条")
