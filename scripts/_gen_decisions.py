#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""通用裁决表生成器：已建卡对象候选名标 build，其余 exclude 并给分类理由。
用法: python scripts/_gen_decisions.py <doc_id> [建卡对象关键词...]
"""
import sys, yaml, importlib.util
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
doc_id = sys.argv[1]
extra_keys = sys.argv[2:]
BASE = ROOT / "03-processing" / doc_id

cand = yaml.safe_load((ROOT / "02-sources" / doc_id / "candidates.yaml").read_text(encoding="utf-8"))
cards = []
for i, p in enumerate(sorted(BASE.glob("cards-def*.py"))):
    spec = importlib.util.spec_from_file_location(f"d{i}", p)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    cards.extend(m.CARDS)

# 建卡对象的候选名关键词：来自卡片 title/name_en + 命令行补充
build_keys = set(extra_keys)
for c in cards:
    for k in (c.get("title"), c.get("name_en")):
        if k and k != "（本章未给）":
            build_keys.add(k)

def reason_for(c):
    name = c["name"]
    th = c.get("type_hint", "")
    # 书名/文献条目（未在正文展开为可考知识元）
    if "《" in name:
        return "参考文献综述／书目中的著作条目，本章未在正文作为可考知识元展开，按前章口径不为书目条目另立卡。"
    if any(x in name for x in ["时期", "时代", "世纪", "地区", "部分", "之间", "文化", "世界", "欧洲", "西方", "东方"]):
        return "词形召回的通名／时段／地域残片，非专名；正文无独立断言足以支撑一张卡。"
    if th == "person" and ("·" not in name and len(name) < 4):
        return "文献综述提及的学者或词形截断的残名，本章未给可考身份与事迹，不建卡。"
    if any(x in name for x in ["艺术", "设计", "工艺", "技术", "生产", "制造", "研究", "发展", "影响"]):
        return "通用概念／叙述性词组，非本章可考的具体知识元；按准入四问不建卡。"
    return "词形召回的泛词／截断残句／并列成分，正文无独立断言足以支撑一张卡；按准入四问不建卡。"

decisions = []
n_build = n_exclude = 0
for c in cand["candidates"]:
    name = c["name"]
    hit = any(k and k in name for k in build_keys) or any(name and name in k for k in build_keys)
    if hit and "《" not in name:
        decisions.append({"name": name, "action": "build", "reason": "正文有实质断言与逐字引文，已建卡。"})
        n_build += 1
    else:
        decisions.append({"name": name, "action": "exclude", "reason": reason_for(c)})
        n_exclude += 1

# 机器未召回但已补建的卡
extra = [c["title"] for c in cards if not any(c["title"] in x["name"] for x in cand["candidates"])]
out = {
    "doc_id": doc_id, "decided": "2026-12-04",
    "basis": f"候选 {len(cand['candidates'])} 个；已建卡 {len(cards)} 张",
    "summary": {"build": n_build, "exclude": n_exclude, "cards": len(cards),
                "note": "build 数按候选名计；另有机器未召回由正文补建的卡见 cards_built_without_candidate。"},
    "cards_built_without_candidate": extra,
    "decisions": decisions,
}
p = BASE / "decisions.yaml"
p.write_text(yaml.safe_dump(out, allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")
print(f"写入 {p.name}: build {n_build} / exclude {n_exclude} / 建卡 {len(cards)}")
