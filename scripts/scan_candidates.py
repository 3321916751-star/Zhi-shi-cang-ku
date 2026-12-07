#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从已摄入的分段里机械抽取候选实体。

只做词形识别：给"这里出现了一个可能值得建卡的名字"，并说明是靠什么信号认出来的。
**不判准入、不判类型**——类型是人的判断，写在 decisions.yaml；
本脚本给的 type_hint 只是"按词形猜"，一律标 by: signal，可以被推翻。

用法：
    python -X utf8 -B scripts/scan_candidates.py --doc-id ch01-prehistory
输出：
    02-sources/<doc_id>/candidates.yaml
"""
from __future__ import annotations

import argparse
import collections
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "02-sources"

# 中文名（含 ·）后接括号英文名，英文名后可带生卒年
PERSON = re.compile(
    r"([\u4e00-\u9fa5·]{2,14})[（(]\s*([A-Z][A-Za-z.\-'’ ]{2,40}?)\s*"
    r"(?:,\s*(\d{3,4})\s*[—–\-]\s*(\d{3,4})\s*年?)?\s*[)）]")
BOOK = re.compile(r"《([^》]{2,40})》")
MODE = re.compile(r"Mode\s*(\d)")
CULTURE = re.compile(r"([\u4e00-\u9fa5]{2,6})(文化|工业|技术|体系|时代|时期)")
PLACE = re.compile(r"([\u4e00-\u9fa5]{2,8})(峡谷|洞穴|高原|地区|遗址|邦|州|岛|河流|沙漠|山脉)")
QUOTED = re.compile(r"[“「]([^”」\n]{2,12})[”」]")
LATIN = re.compile(r"\b(Oldowan|Acheulean|Levallois|Mousterian|Aurignacian|Jomon|"
                   r"Holmgaard|Homo habilis|Homo sapiens)\b")

# 太泛，建卡无意义；出现也不当候选
STOP = {
    "设计", "人类", "工具", "图像", "语言", "历史", "文明", "史前", "史前史", "文化",
    "技术", "时代", "时期", "体系", "社会", "生活", "方式", "过程", "形式", "意义",
    "材料", "制作", "制造", "使用", "发展", "出现", "认为", "学者", "考古学家",
    "石器时代", "旧石器时代", "中石器时代", "新石器时代", "青铜时代", "铁器时代",
    "第一个", "一种", "这些", "其他", "许多", "所有",
    # 通名残片：括号前的虚词被切掉后剩下的光杆后缀
    "洞穴", "工业", "地区", "时期", "时代", "文化", "技术", "体系", "遗址", "峡谷",
    "他地区", "段时期", "一时期", "些洞穴", "Modes",
}

SUFFIX_TYPE = {
    "文化": "procedure", "工业": "procedure", "技术": "procedure",
    "体系": "term", "时代": "term", "时期": "term",
}

# 同一串名字常被多条规则同时命中（「哥姆洞穴（Font-de-Gaume）」既是括号英文名也是地名）。
# 冲突时按优先级取，不取先到先得——否则洞穴会被判成人。
HINT_RANK = {"work": 5, "place": 4, "procedure": 3, "term": 2, "publication": 2, "person": 1}
# 虚词与动词性前缀。括号前那一串常是"…称为""…便证实""…可能随着"，
# 按这些词切开取最后一段，才剩下真正的专名。
PARTICLE = re.compile(
    r"(?:可能|证实|称为|叫做|制造|使用|发现|出现|产生|脱离|找到|不同|经过|考虑到|"
    r"考古学家|学者|研究者|亦即|以及|"
    r"[亦即称为的和与或在是这那该了被将以其于对所为从把并及至由向据都更很最比任何用着状个具种些有此他项])")


def clean(name: str) -> str:
    name = name.strip().strip("，。、；：")
    name = re.sub(r"^[和与及或、的了]", "", name)
    name = re.sub(r"的$", "", name)
    # 括号前 14 字全被吃进名字时（「亦即莫斯特」「制造被考古学家称为奥杜韦文化」），
    # 按虚词切掉前缀，取最后一段。切分只为压词形噪声，最终名称以 decisions.yaml 为准。
    # 书名号内的名字不做切分：《赞助人与画家》会被「与」劈开。
    if not name.startswith("《"):
        parts = [p for p in PARTICLE.split(name) if p]
        if parts:
            name = parts[-1]
    return name.strip()


def add(bucket: dict, name: str, en: str, hint: str, by: str, seg: dict, sent: str) -> None:
    name = clean(name)
    if not name or name in STOP or len(name) < 2:
        return
    key = name
    item = bucket.setdefault(key, {
        "name": name,
        "name_en": "",
        "names_in_text": [],
        "type_hint": "",
        "hint_by": [],
        "segments": [],
        "lines": [],
        "sample_sentence": "",
        "mentions": 0,
        "status": "candidate",
    })
    if en and not item["name_en"]:
        item["name_en"] = en
    for v in (name, en):
        if v and v not in item["names_in_text"]:
            item["names_in_text"].append(v)
    if not item["type_hint"] or HINT_RANK.get(hint, 0) > HINT_RANK.get(item["type_hint"], 0):
        item["type_hint"] = hint
    if by not in item["hint_by"]:
        item["hint_by"].append(by)
    if seg["id"] not in item["segments"]:
        item["segments"].append(seg["id"])
    if seg["line"] not in item["lines"]:
        item["lines"].append(seg["line"])
    if not item["sample_sentence"] and sent:
        item["sample_sentence"] = sent[:80]
    item["mentions"] += 1


def merge_latin(items: list[dict]) -> list[dict]:
    """把只有拉丁名的候选并进带中文名的条目（Oldowan → 奥杜韦文化）。

    不合并实体，只合并指向同一个名字的条目：中文名条目已经承载了同一个专名。
    """
    by_en = {}
    for it in items:
        if it["name_en"] and re.search(r"[\u4e00-\u9fa5]", it["name"]):
            for v in it["names_in_text"]:
                by_en.setdefault(v.lower(), it)

    merged, dropped = [], set()
    for it in items:
        if re.search(r"[\u4e00-\u9fa5]", it["name"]):
            merged.append(it)
            continue
        host = by_en.get(it["name"].lower())
        if host is None:
            merged.append(it)
            continue
        dropped.add(it["name"])
        host["mentions"] += it["mentions"]
        for v in it["names_in_text"]:
            if v not in host["names_in_text"]:
                host["names_in_text"].append(v)
        for s in it["segments"]:
            if s not in host["segments"]:
                host["segments"].append(s)
        for ln in it["lines"]:
            if ln not in host["lines"]:
                host["lines"].append(ln)
        if it["hint_by"][0] not in host["hint_by"]:
            host["hint_by"].append(it["hint_by"][0])
    return merged


def scan(data: dict) -> dict:
    bucket: dict[str, dict] = {}
    for seg in data["segments"]:
        text = seg["text"]
        first = seg["sentences"][0]["text"] if seg["sentences"] else ""

        for m in PERSON.finditer(text):
            zh, en, b, d = m.group(1), m.group(2), m.group(3), m.group(4)
            # 括号英文名不等于人名：「莫斯特（Mousterian）」「哥姆洞穴（Font-de-Gaume）」也长这样。
            # 只有带生卒年、西文两段大写、或中文名带间隔号时才按人名召回。
            is_person = bool(b or d) or "·" in zh or bool(re.match(r"[A-Z][a-z]+[ \-][A-Z]", en))
            by = "中文名+括号英文名" + (f"+生卒年{b}—{d}" if b else "")
            add(bucket, zh, en, "person" if is_person else "term", by, seg, first)

        for m in BOOK.finditer(text):
            add(bucket, "《" + m.group(1) + "》", "", "publication", "书名号", seg, first)

        for m in MODE.finditer(text):
            add(bucket, f"Mode {m.group(1)}", "", "procedure", "Mode 编号", seg, first)

        for m in CULTURE.finditer(text):
            full = m.group(1) + m.group(2)
            if full in STOP:
                continue
            add(bucket, full, "", SUFFIX_TYPE.get(m.group(2), "term"),
                f"词尾「{m.group(2)}」", seg, first)

        for m in PLACE.finditer(text):
            add(bucket, m.group(1) + m.group(2), "", "place", f"地名后缀「{m.group(2)}」", seg, first)

        for m in QUOTED.finditer(text):
            add(bucket, m.group(1), "", "term", "引号内术语", seg, first)

        for m in LATIN.finditer(text):
            add(bucket, m.group(1), m.group(1), "term", "拉丁字母专名（无中文对照）", seg, first)

    # 图版：题注里的器物名单独成候选，并在 name 前标图号，便于回溯
    for fig in data["figures"]:
        head = re.split(r"[，,。；;]", fig["caption"])[0].strip()
        head = re.sub(r"^[^，,]*出土的", "", head)
        item = bucket.setdefault(head, {
            "name": head, "name_en": "", "names_in_text": [head],
            "type_hint": "work", "hint_by": [f"图版{fig['id']}"],
            "segments": [], "lines": [fig["line"]], "sample_sentence": fig["caption"][:80],
            "mentions": 1, "status": "candidate",
        })
        item.setdefault("figures", [])
        if fig["id"] not in item["figures"]:
            item["figures"].append(fig["id"])

    items = merge_latin(list(bucket.values()))
    items = sorted(items, key=lambda x: (-x["mentions"], x["name"]))
    for it in items:
        it.setdefault("figures", [])
    return {
        "doc_id": data["doc_id"],
        "generated_by": "scripts/scan_candidates.py",
        "rule": "词形信号只用于召回；type_hint 不构成类型判断，见 decisions.yaml",
        "counts": {"candidates": len(items)},
        "candidates": items,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--doc-id", required=True)
    args = ap.parse_args()

    path = SRC_DIR / args.doc_id / "segments.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    out = scan(data)
    (SRC_DIR / args.doc_id / "candidates.yaml").write_text(
        yaml.safe_dump(out, allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")

    print(f"候选 {out['counts']['candidates']} 个：")
    by_type = collections.Counter(c["type_hint"] for c in out["candidates"])
    print("  词形提示分布：" + " / ".join(f"{k or '未定'} {v}" for k, v in by_type.most_common()))
    for c in out["candidates"][:22]:
        print(f"  {c['mentions']:2d}× {c['name'][:18]:20s} {c['type_hint']:10s} {','.join(c['hint_by'])[:40]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
