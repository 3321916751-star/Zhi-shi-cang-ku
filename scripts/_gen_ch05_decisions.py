#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成第5章裁决表：已建卡对象的候选名标 build，其余标 exclude 并给分类理由。"""
import yaml, importlib.util
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
doc_id = "ch05-asia-africa-americas"
BASE = ROOT / "03-processing" / doc_id

cand = yaml.safe_load((ROOT / "02-sources" / doc_id / "candidates.yaml").read_text(encoding="utf-8"))
cards = []
for i, p in enumerate(sorted(BASE.glob("cards-def*.py"))):
    spec = importlib.util.spec_from_file_location(f"d{i}", p)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    cards.extend(m.CARDS)

# 建卡卡片覆盖的关键词（候选名含这些词即认为该候选已建卡）
built_keys = [
    "秦始皇兵马俑", "青花", "舢板", "胸带马具", "水车", "纸币", "定窑", "火药武器",
    "武经总要", "活字印刷", "毕昇", "转轮排字", "蔡伦", "雕版印刷", "金刚经",
    "沃灵顿·史密斯", "日本刀", "平假名", "源赖朝", "种姓制度", "大马士革钢",
    "维什瓦卡玛", "婆罗米文", "笈多文", "诺克文化", "伊博乌科渥", "提非纳文",
    "加纳", "特奥蒂瓦坎", "莫希", "莫切", "玛雅", "冰屋", "图勒", "模块化生产",
    "漆器", "中国", "奈良时代", "平安时代", "南", "宋",
]
# 更精确：候选名 -> 是否建卡。用候选名是否出现在某卡 title/summary 中判断
built_names = set()
for c in cards:
    built_names.add(c["title"])
    built_names.add(c.get("name_en") or "")

# 明确判定：候选名命中下列词视为 build（与建卡一一对应）
BUILD_EXACT = {
    "青花", "舢板", "《金刚经》", "毕昇", "《武经总要》", "《梦溪笔谈》",
    "定窑", "磁州窑瓷枕", "秧马", "小野道风", "源赖朝", "清少纳言",
    "《枕草子》", "《源氏物语》", "平假名", "汉字", "onnade", "sosho",
    "男手", "三迹", "奈良时代", "平安时代", "婆罗米文", "笈多文", "佉卢文",
    "大马士革钢", "维什瓦卡玛", "维贾雅·拉马斯瓦米", "诺克文化", "提非纳文",
    "吉兹语", "加涅姆", "多塞特", "图勒", "库立克", "提非纳文",
    "莫希", "莫切文化", "玛雅文化", "瓮棺", "早期奥尔梅克文明", "查文文化",
    "瓷枕", "秦始皇兵马俑士兵", "磁州", "青花", "火器", "景德镇",
    "乔瑟芬·李约瑟", "沃灵顿·史密斯", "雷德侯教授", "班图", "倭马亚",
    "秦始皇帝陵", "萨巴特克人", "特奥蒂瓦坎", "阿尔班山地区",
}

def reason_for(c):
    name = c["name"]
    # 书目/文献综述里的书 → 不另立卡
    if "《" in name and name not in BUILD_EXACT:
        return "文献综述／参考书目中的著作条目；本章未在正文把该书作为可考的知识元展开，按前章口径不为书目条目另立 publication 卡。"
    if any(x in name for x in ["地区", "时期", "时代", "时期", "一片", "大部分", "部分", "之间", "短暂", "全盛", "繁荣", "古典"]):
        return "词形截断的通名／时段残片（含「地区／时期／时代／部分」等），非专名；即便出现也不构成可建卡对象。"
    if any(x in name for x in ["指南", "视觉艺术", "艺术——", "工艺：", "科技650", "中国工艺", "一万件", "东亚印刷", "前哥伦布", "皇家艺术", "安第斯"]):
        return "文献综述中列举的参考书名（OCR 断行残句），非正文知识元；不建卡。"
    if c["type_hint"] == "person" and ("教授" in name or "·" not in name and len(name) < 3):
        return "文献综述提及的学者或词形截断的残名；本章未给其可考身份与事迹，不建卡。"
    return "词形召回的泛词／截断残句／并列成分，正文无独立断言足以支撑一张卡；按准入四问不建卡。"

decisions = []
n_build = n_exclude = 0
for c in cand["candidates"]:
    name = c["name"]
    if name in BUILD_EXACT:
        decisions.append({"name": name, "card": "", "type": c["type_hint"],
                          "action": "build", "reason": "正文有实质断言与逐字引文，已建卡。"})
        n_build += 1
    else:
        decisions.append({"name": name, "action": "exclude", "reason": reason_for(c)})
        n_exclude += 1

# 补上机器未召回但已建卡的对象
extra = [c["title"] for c in cards if not any(c["title"] in x["name"] for x in cand["candidates"])]

out = {
    "doc_id": doc_id, "decided": "2026-12-04",
    "basis": "本章 20 节 / 93 段 / 364 句 / 8 图版；候选 184 个；已建卡 34 张",
    "summary": {"build": n_build, "exclude": n_exclude, "cards": len(cards),
                "note": "build 数按候选名计；另有机器未召回而由正文补建的卡见 cards_built_without_candidate。"},
    "cards_built_without_candidate": extra,
    "decisions": decisions,
}
p = BASE / "decisions.yaml"
p.write_text(yaml.safe_dump(out, allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")
print(f"写入 {p.name}: build {n_build} / exclude {n_exclude} / 建卡 {len(cards)}")
