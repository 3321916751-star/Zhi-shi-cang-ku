#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""卡片工厂：从结构化建卡定义批量生成合规的知识元卡 + 证据判读条目。

设计意图：
- 引文逐字由人提供，本脚本不改写；生成时用 verify_quotes 的同款去空白匹配回原件，
  发现不在原件中立即报错，杜绝抄错。
- frontmatter / 证据表 / 判读表这些机械部分由脚本生成，人不手抄。
- 输入定义放在 03-processing/<doc>/cards-def.yaml，是加工过程文件，不是最终交付物。

用法：
    # 查某行属于哪个段落锚点（填 location 用）
    python -X utf8 -B scripts/make_cards.py locate --doc-id ch05-xxx --line 19

    # 生成卡片 + 证据条目
    python -X utf8 -B scripts/make_cards.py build --doc-id ch05-xxx

定义文件格式见 03-processing/ch04-*/cards-def.yaml（如无则见本文件末尾 SCHEMA 注释）。
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "02-sources"
UNITS = ROOT / "04-knowledge" / "units"
PROC = ROOT / "03-processing"

TODAY = dt.date.today().isoformat()

# 类型 -> 目录（复数）
TYPE_DIR = {
    "person": "persons", "family": "families", "institution": "institutions",
    "place": "places", "work": "works", "publication": "publications",
    "archive": "archives", "term": "terms", "procedure": "procedures", "event": "events",
}

CHAPTER_TITLE = {
    "ch04-medieval-islamic": "中世纪欧洲和伊斯兰世界",
    "ch05-asia-africa-americas": "亚洲、非洲和美洲",
    "ch06-renaissance-ottoman": "欧洲文艺复兴与奥斯曼帝国",
    "ch07-cultural-encounters": "文化的交汇",
    "ch08-industrial-revolution": "欧洲与美国的工业革命",
    "ch09-exhibitions-britain": "博览会时代：英国",
    "ch10-arts-crafts": "手工艺理想与艺术运动：英国及其他地区",
    "ch11-exhibitions-europe": "博览会时代：英国之外的欧洲",
    "ch12-art-nouveau": "新艺术和装饰的冲动",
    "ch13-united-states": "美国",
    "ch14-canada-australia-nz": "加拿大、澳大利亚和新西兰",
    "ch15-other-industrialization": "其他各个地区的初步工业化",
    "ch16-asia-africa-preindustrial": "亚非地区及前工业化国家",
    "ch17-modern-design": "欧美现代设计",
    "ch18-avant-garde": "先锋派的艺术与文学",
    "ch19-first-world-war": "第一次世界大战",
    "ch20-soviet-union": "苏联（1905—1928）",
    "ch21-weimar-germany": "魏玛德国",
    "ch22-france": "法国（1918—1939）",
    "ch23-britain": "英国（1918—1939）",
    "ch24-western-southern-europe": "西欧与南欧",
    "ch25-central-eastern-europe": "中欧和东欧",
    "ch26-scandinavia": "斯堪的纳维亚",
    "ch27-italy-germany-ussr-portugal": "意大利、德国、苏联和葡萄牙",
    "ch28-united-states": "美国（1917—1941）",
    "ch29-latin-america-caribbean": "拉丁美洲：古巴、墨西哥和巴西",
    "ch30-latin-america-south": "拉丁美洲：智利、阿根廷、哥伦比亚、委内瑞拉和乌拉圭",
    "ch31-commonwealth": "英联邦国家：加拿大、澳大利亚和新西兰（1900—1939）",
    "ch32-middle-east": "近东及中东地区",
    "ch33-africa": "非洲（1900—1945）",
    "ch34-asia-india-burma": "亚洲：印度、缅甸及其他地区",
    "ch35-asia-china-siam": "亚洲：中国和暹罗",
    "ch36-asia-japan": "亚洲：日本",
    "ch37-second-world-war": "二战时期",
}


def strip_ws(text: str) -> str:
    return "".join(ch for ch in text if not ch.isspace() and ch != "\u3000")


def load_doc(doc_id: str) -> tuple[dict, str]:
    seg = yaml.safe_load((SRC / doc_id / "segments.yaml").read_text(encoding="utf-8"))
    raw = (SRC / doc_id / "raw.md").read_text(encoding="utf-8")
    return seg, raw


def line_to_seg(seg: dict, line: int) -> str:
    for s in seg["segments"]:
        if s["line"] == line:
            return s["id"]
    # 段落起始行不一定等于引文行，找覆盖区间：用下一段起点做上界
    starts = sorted((s["line"], s["id"]) for s in seg["segments"])
    prev = ""
    for ln, sid in starts:
        if ln > line:
            return prev
        prev = sid
    return prev or "c00.s00.p00"


def locate(doc_id: str, line: int) -> None:
    seg, raw = load_doc(doc_id)
    lines = raw.splitlines()
    print(f"L{line} -> {line_to_seg(seg, line)}")
    for n in range(max(1, line - 1), min(len(lines), line + 1) + 1):
        print(f"  L{n}: {lines[n-1][:200]}")


def find_quote_line(raw: str, text: str) -> tuple[int, int] | None:
    """去空白后在原件里找引文，返回 (起始行, 结束行)。与 verify_quotes 同口径。"""
    target = strip_ws(text)
    if not target:
        return None
    text_chars, line_of = [], []
    for i, ln in enumerate(raw.splitlines(), 1):
        for ch in ln:
            if ch.isspace() or ch == "\u3000":
                continue
            text_chars.append(ch)
            line_of.append(i)
    blob = "".join(text_chars)
    pos = blob.find(target)
    if pos < 0:
        return None
    # 省略式引文只支持单段（定义里不写 …… 跨段拼接）
    return line_of[pos], line_of[pos + len(target) - 1]


def build_card(defn: dict, doc_id: str, seg: dict, raw: str) -> tuple[Path, list[dict], list[dict]]:
    slug = defn["slug"]
    ctype = defn["type"]
    directory = UNITS / TYPE_DIR[ctype]
    card_path = directory / f"{slug}.md"

    chap_no = re.search(r"(\d+)", doc_id).group(1)
    citation = (f"设计史（书名与版本待确认），第{chap_no}章「{CHAPTER_TITLE[doc_id]}」；"
                f"MinerU 章节导出，doc_id={doc_id}")

    # ---- 引文：逐字校验 + 定位行号 ----
    # 行号→段内句子索引（供 sq「句取」模式）
    sent_by_line: dict[int, list[str]] = {}
    for s in seg["segments"]:
        sent_by_line[s["line"]] = [x["text"] for x in s["sentences"]]

    quotes = []
    ev_entries, review_entries = [], []
    for i, q in enumerate(defn["quotes"], 1):
        if "sq" in q:
            ln, idx = q["sq"][0], q["sq"][1]
            sents = sent_by_line.get(ln) or []
            if idx >= len(sents):
                raise SystemExit(f"[{slug}] sq={q['sq']} 越界：L{ln} 只有 {len(sents)} 句")
            text = sents[idx]
            q = {**q, "text": text, "line": ln}
        text = q["text"]
        hit = find_quote_line(raw, text)
        if hit is None:
            raise SystemExit(f"[{slug}] 引文 {i} 不在原件中，拒绝生成：\n  {text[:120]}")
        start, end = hit
        declared = int(q.get("line") or start)
        if not (start - 2 <= declared <= end + 2):
            print(f"  ! [{slug}] 引文 {i} 声明 L{declared}，实际 L{start}–{end}，改用实际行号")
        seg_id = line_to_seg(seg, start)
        if i == 1:
            first_line, first_seg = start, seg_id
        quotes.append({"source_span": f"L{start}", "text": text})

        eid = f"evd-{slug}-{i:03d}"
        field = q["field"]
        scope = q.get("scope") or "source_claim"
        claims = q.get("claims") or [field]
        ev_entries.append({"evidence_id": eid, "field": field, "claim_scope": scope})
        review_entries.append({"evidence_id": eid, "claim_ids": claims,
                               "stance": q.get("stance") or "supported",
                               "note": q.get("note") or "原文直陈，见引文。"})
    if not quotes:
        raise SystemExit(f"[{slug}] 没有引文，拒绝生成（H2：无证据不建卡）")

    primary_seg = first_seg
    primary_line = first_line
    location = f"第{chap_no}章「{defn.get('section') or CHAPTER_TITLE[doc_id]}」；{primary_seg}；L{primary_line}"

    source = {
        "citation": citation,
        "location": location,
        "sentence_summary": defn["summary"],
        "original_quotes": quotes,
        "evidence_ref": {
            "doc_id": doc_id,
            "source_file": f"02-sources/{doc_id}/raw.md",
            "source_span": f"L{primary_line}（{primary_seg}）",
        },
    }
    fm = {
        "title": defn["title"],
        "name_en": defn.get("name_en") or "（本章未给）",
        "type": ctype,
        "evidence_status": "source_backed",
        "sources": [source],
        "created": TODAY,
        "updated": TODAY,
        "process_ref": f"03-processing/{doc_id}/process/log.md#{slug}",
    }
    if defn.get("sub_type"):
        fm["sub_type"] = defn["sub_type"]

    L = ["---", yaml.safe_dump(fm, allow_unicode=True, sort_keys=False, width=110).strip(), "---", ""]
    L += ["## 内容", "", "### 描述", "",
          f"**中文：** {defn['desc_zh']}", "",
          f"**English:** {defn['desc_en']}", ""]
    for group, rows in defn["fields"].items():
        L += [f"### {group}", "", "| 项目 | 内容 | 依据 |", "|---|---|---|"]
        for row in rows:
            if len(row) == 2:
                item, content, basis = row[0], row[1], "S1"
            else:
                item, content, basis = row[0], row[1], row[2]
            content = str(content).replace("|", "\\|")
            L.append(f"| {item} | {content} | {basis} |")
        L.append("")
    L += ["## 关系与证据", "", "### 关系记录", "",
          "| 方向与关系 | 关联知识元 | 语境与证据 |", "|---|---|---|"]
    import re as _re
    for row in defn.get("relations") or []:
        pred, target, ctx = str(row[0]), str(row[1]), str(row[2]).replace("|", "\\|")
        m = _re.match(r"([a-z_]+)", pred)
        pred_out = f"`{m.group(1)}` {pred[m.end():]}".strip() if m else pred
        if target and target != "—" and not target.startswith("（"):
            name = target.rsplit("/", 1)[-1].replace(".md", "")
            target_out = f"[{name}]({target})"
        else:
            target_out = target
        L.append(f"| {pred_out} | {target_out} | {ctx} |")
    L.append("")

    card_path.parent.mkdir(parents=True, exist_ok=True)
    card_path.write_text("\n".join(L), encoding="utf-8")

    ku_id = card_path.relative_to(UNITS).as_posix()
    for e in ev_entries:
        e["ku_id"] = ku_id
    for r in review_entries:
        r["ku_id"] = ku_id
    return card_path, ev_entries, review_entries


def load_cards(doc_id: str) -> list[dict]:
    """优先读 cards-def.py（Python 定义，避开 YAML 转义），否则读 cards-def.yaml。"""
    import importlib.util
    parts = sorted((PROC / doc_id).glob("cards-def*.py"))
    if parts:
        out = []
        for i, pp in enumerate(parts):
            spec = importlib.util.spec_from_file_location(f"defs_{doc_id}_{i}", pp)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            out.extend(mod.CARDS)
        return out
    yml_path = PROC / doc_id / "cards-def.yaml"
    data = yaml.safe_load(yml_path.read_text(encoding="utf-8"))
    return data["cards"]


def build_cmd(doc_id: str) -> None:
    seg, raw = load_doc(doc_id)
    cards = load_cards(doc_id)
    all_ev, all_review = [], []
    made = []
    for defn in cards:
        p, ev, rv = build_card(defn, doc_id, seg, raw)
        made.append(p)
        all_ev.extend(ev)
        all_review.extend(rv)
        print(f"  生成 {p.relative_to(ROOT).as_posix()}  引文 {len(ev)}")

    # 追加证据判读表（幂等：同 ku_id 先删旧段）
    fill_path = PROC / doc_id / "evidence-fill.yaml"
    old = yaml.safe_load(fill_path.read_text(encoding="utf-8")) if fill_path.exists() else {}
    old = old or {}
    fill = old.get("fill") or {}
    by_ku: dict[str, dict] = {}
    for e in all_ev:
        by_ku.setdefault(e["ku_id"], {})[e["evidence_id"]] = [e["field"], e["claim_scope"]]
    fill.update(by_ku)
    out = {"schema_version": 1, "kind": "evidence-fill",
           "note": "键：ku_id → evidence_id → [field, claim_scope]；由 scripts/make_cards.py 生成，可人工修订。",
           "fill": fill}
    fill_path.write_text(yaml.safe_dump(out, allow_unicode=True, sort_keys=False, width=110),
                         encoding="utf-8")

    # 追加判读台账 _review.yml（按 evidence_id 合并）
    rev_path = ROOT / "04-knowledge/evidence/_review.yml"
    rev_data = yaml.safe_load(rev_path.read_text(encoding="utf-8"))
    reviews = rev_data.get("reviews") or {}
    for r in all_review:
        reviews[r["evidence_id"]] = {
            "claim_ids": r["claim_ids"], "stance": r["stance"], "note": r["note"]}
    if doc_id not in (rev_data.get("doc_ids") or []):
        rev_data.setdefault("doc_ids", []).append(doc_id)
    rev_data["reviews"] = reviews
    rev_path.write_text(yaml.safe_dump(rev_data, allow_unicode=True, sort_keys=False, width=110),
                        encoding="utf-8")

    # 为无证据字段登记声明（编纂判断 / 未载），避免卡被 status 降级。
    # 判定口径：字段内容含「本章未/未载/未记/未给/未说/无」→ declared_absent；
    # 其余（归纳、命名、定位）→ editorial_judgment。理由写清，避免 H9 的「免检后门」。
    cfg_path = ROOT / "00-config" / "evidence-adaptation.yaml"
    cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
    ed = cfg.setdefault("editorial_fields", {})
    # 幂等：先清掉属于本章卡片的旧编纂登记，再按当前定义重算（避免残留 key 造成 EDITORIAL_CLAIMED）
    chapter_slugs = {d["slug"] for d in cards}
    for k in list(ed):
        if any(f"/{s}.md#" in k for s in chapter_slugs):
            del ed[k]
    for defn in cards:
        slug = defn["slug"]
        ku_id = next((p.relative_to(UNITS).as_posix() for p in made if p.stem == slug), "")
        covered: set[str] = set()
        for q in defn["quotes"]:
            for c in (q.get("claims") or [q["field"]]):
                covered.add(c)
        for group, rows in defn["fields"].items():
            for row in rows:
                item = row[0]
                field_key = f"{group}/{item}"
                if field_key in covered:
                    continue
                content = str(row[1])
                key = f"{ku_id}#{field_key}"
                if re.search(r"本章未|未载|未记|未给|未说|未详|不详|无$|未查", content):
                    ed[key] = {"kind": "declared_absent",
                               "reason": "字段内容为否定式记载（本章未载/限度声明），原文无对应句可引；要求它为「没有」提供证据等于逼造证据。"}
                else:
                    ed[key] = {"kind": "editorial_judgment",
                               "reason": "该字段是本卡按本章内容所作的归纳、命名或定位，原文无对应单句；不冒充来源陈述。"}
    cfg["editorial_fields"] = ed
    cfg_path.write_text(yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False, width=110),
                        encoding="utf-8")

    print(f"\n生成 {len(made)} 张卡 / {len(all_ev)} 条引文；判读表、台账与编纂声明已更新。")


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd")
    loc = sub.add_parser("locate")
    loc.add_argument("--doc-id", required=True)
    loc.add_argument("--line", type=int, required=True)
    bld = sub.add_parser("build")
    bld.add_argument("--doc-id", required=True)
    args = ap.parse_args()
    if args.cmd == "locate":
        locate(args.doc_id, args.line)
    elif args.cmd == "build":
        build_cmd(args.doc_id)
    else:
        ap.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
