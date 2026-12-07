#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""生成知识图谱总览页 06-graph/kg-map.html（单文件，无外部依赖）。

与 export_relations.py 的分工：
- 那边管「边」：去重、占位行、悬空、互反，产出 relations.json 等；
- 这边管「看」：语料（全书）→ 章 → 节 → 知识元，按章分栏、栏内按节分段。

章节出处只在章节点标注一层：节段与卡片不再重复标出处，节只用分段带表达层级。
四层里只有最下面那层是事实载体：
- 「语料／章／节」由每张卡的 evidence_ref.doc_id 与 source_span 中的段号得来，纯导航；
- 卡片类型退为配色图例，不再充当层级节点；
- 只有知识元之间的实线才是关系事实，计数另算，不与归属混。

布局不在浏览器里随机跑：坐标、换行、包围盒都在本文件算好写进 HTML，
同样的卡跑两次字节一致，--check 才有意义。
"""
from __future__ import annotations

import json
import random
import re
import sys
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))

import yaml  # noqa: E402

import ku_parse as K  # noqa: E402
import status as ST  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
UNITS = ROOT / "04-knowledge/units"
REL = ROOT / "06-graph/relations.json"
OUT = ROOT / "06-graph/kg-map.html"

TYPE_LABEL = {
    "place": "遗址与地点",
    "work": "器物与作品",
    "procedure": "工业与技术",
    "person": "人物",
    "term": "概念与术语",
    "publication": "文献",
}
# 章栏内卡片的排序：同节按类型分组，便于在章内快速扫到同类；
# 类型本身不再是布局列，只决定点的颜色。
TYPE_ORDER = ["place", "term", "procedure", "work", "publication", "person"]

# 与 kg-nebula.html 同一套类型色：两页切来切去，颜色不能换一套
TYPE_COLOR = {
    "place": "#57d6c4",
    "work": "#ffb454",
    "procedure": "#a78bfa",
    "term": "#5aa9ff",
    "publication": "#ff7ab2",
    "person": "#7ee787",
}

# ---------- 版面常量（逻辑坐标，画布按容器等比缩放） ----------
W, H = 1200, 604
COL_X = {"place": 112, "term": 312, "procedure": 512, "work": 712,
         "publication": 912, "person": 1112}
PILL_Y = 116
PILL_W, PILL_H = 124, 30
ROW0 = 204          # 第一行知识元圆心
ROW_GAP = 58
# 同一列里每行的横向偏移：只是让它别排成一根电线杆，值写死，不用随机
ROW_DX = [16, -12, 6, -18, 20, -4, 10]
LABEL_DX = 13       # 圆点到标签左缘
LABEL_MAXW = 132
LABEL_FS = 11.5
LINE_H = 14
DOT_R = 7

ROOT_PILL_FALLBACK = "世界设计史"

# 章栏布局：横向分章，栏内按节分段；类型只决定点的颜色
CHAP_Y = 112
CHAP_W_GAP = 18
CHAP_H = 32
SECTION_GAP = 24
ROW_GAP_CHAP = 46
SEG_RE = re.compile(r"c\d+\.s(\d+)\.p\d+")


def doc_registry() -> dict[str, dict]:
    """来源登记表：doc_id → 章号与章题。根节点标签与面板里的逐章计数都取它。"""
    p = ROOT / "02-sources" / "sources.yaml"
    if not p.exists():
        return {}
    reg = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    out = {}
    for d in reg.get("documents") or []:
        did = str(d.get("doc_id") or "")
        if did:
            out[did] = {"no": str(d.get("chapter_no") or ""),
                        "title": str(d.get("chapter_title") or did)}
    return out


def section_registry() -> dict[str, dict[str, str]]:
    """doc_id → {s01: 节题}。节题只用于出处标注，不新建知识元。"""
    out: dict[str, dict[str, str]] = {}
    for f in sorted((ROOT / "02-sources").glob("*/segments.yaml")):
        d = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        out[f.parent.name] = {str(s["id"]): str(s.get("title") or "")
                              for s in (d.get("sections") or [])}
    return out


def origin_of(card) -> dict:
    """从 sources[].evidence_ref 取章与节；多出处取引文最多的一章为主。"""
    by_doc: dict[str, int] = {}
    by_sec: dict[tuple[str, str], int] = {}
    for s in card.sources or []:
        er = s.get("evidence_ref") or {}
        did = str(er.get("doc_id") or "")
        if not did:
            continue
        n = max(1, len(s.get("original_quotes") or []))
        by_doc[did] = by_doc.get(did, 0) + n
        for m in SEG_RE.finditer(str(er.get("source_span") or "")):
            key = (did, f"s{int(m.group(1)):02d}")
            by_sec[key] = by_sec.get(key, 0) + n
    if not by_doc:
        return {"doc_id": "", "section": "", "label": "出处未载", "sections": []}
    main = sorted(by_doc.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
    secs = [sec for (did, sec), _ in sorted(
        by_sec.items(), key=lambda kv: (kv[0][0] != main, -kv[1], kv[0][1]))
        if did == main]
    return {"doc_id": main, "section": secs[0] if secs else "",
            "label": "",  # 章号与节题在 layout 里按章表填入
            "sections": secs}


def card_doc_id(card) -> str:
    for s in card.sources:
        did = str((s.get("evidence_ref") or {}).get("doc_id") or "").strip()
        if did:
            return did
    return ""


def short_label(title: str) -> str:
    """图里只留中文名：去掉末尾的括注（英文名、方位补注）。"""
    s = re.sub(r"[（(][^（）()]*[）)]\s*$", "", title).strip()
    return s or title


def char_w(ch: str) -> float:
    """估算字宽：中文全角按 1 em，西文数字按 0.54 em。够用来算换行与包围盒。"""
    return LABEL_FS if ord(ch) >= 0x2E80 else LABEL_FS * 0.54


def wrap_label(s: str, maxw: float = LABEL_MAXW, maxlines: int = 2) -> list[str]:
    """按估算宽度折行，最多两行，截断补省略号。换行在 Python 里定，浏览器只照着画。"""
    lines: list[str] = []
    cur, acc = "", 0.0
    for ch in s:
        c = char_w(ch)
        if cur and acc + c > maxw:
            lines.append(cur)
            cur, acc = "", 0.0
            if len(lines) == maxlines:
                lines[-1] = lines[-1][:-1] + "…"
                return lines
        cur += ch
        acc += c
    if cur:
        lines.append(cur)
    return lines


def gloss_map() -> dict[str, str]:
    """从卡里的关系表抽谓词的中文读法，不另造。

    关系表首列形如「→ 晚于（`follows`）」。同一个谓词在多张卡里出现时取第一次，
    若后出现的不一致，只在 stderr 提一句，不改数据。
    """
    out: dict[str, str] = {}
    for p in sorted(UNITS.rglob("*.md")):
        card = K.parse(p)
        for row in card.relation_rows():
            pred = row.get("predicate")
            if not pred or pred in out:
                continue
            cell = (row["raw"][0] or "").strip()
            cell = re.sub(r"^[→←↔\-\s]+", "", cell)
            cell = re.sub(r"[（(]\s*`[^`]+`\s*[）)]\s*$", "", cell).strip()
            if cell:
                out[pred] = cell
    return out


def order_columns(cards: dict[str, dict], edges: list[dict]) -> dict[str, list[dict]]:
    """列内排序：按邻居所在行的重心迭代，减少跨列边打结。

    初版用「度数降序」排，结果 岩画（10 度）坐镇术语列顶端，五个遗址全排在它下方，
    十条互反边从下半页往上扫成一束。重心法把遗址按各自邻居的行序排开，
    互反边就摊成一条从左上到右下的斜带。6 轮足够收敛，且完全确定。
    """
    cols = {t: [c for c in cards.values() if c["type"] == t] for t in TYPE_ORDER}
    for t in TYPE_ORDER:
        cols[t].sort(key=lambda c: (-(c["in"] + c["out"]), c["label"]))

    for _ in range(6):
        for t in TYPE_ORDER:
            def bary(c: dict) -> float:
                rows = []
                seen = set()
                for e in edges:
                    other = e["t"] if e["s"] == c["id"] else (e["s"] if e["t"] == c["id"] else None)
                    if other is None or other in seen or other not in cards:
                        continue
                    seen.add(other)
                    ot = cards[other]["type"]
                    if ot == t:
                        continue
                    rows.append(next(i for i, x in enumerate(cols[ot]) if x["id"] == other))
                return sum(rows) / len(rows) if rows else 99.0   # 没邻居的沉底

            cols[t].sort(key=lambda c: (round(bary(c), 4), c["label"]))
    return cols


def layout(cards: dict[str, dict], edges: list[dict], docs: list[str],
           reg: dict[str, dict], secs: dict[str, dict[str, str]]) -> dict:
    """书 → 章 → 节 → 卡片：横向分章，栏内按节分段；类型只作配色。"""
    n = len(docs)
    col_w = 252
    total = n * col_w + (n - 1) * CHAP_W_GAP
    x0 = (W - total) / 2
    chap: dict[str, dict] = {}
    for i, did in enumerate(docs):
        no = str(reg.get(did, {}).get("no") or "")
        title = short_label(str(reg.get(did, {}).get("title") or did))
        count = sum(1 for c in cards.values() if c.get("doc_id") == did)
        cx = x0 + col_w / 2 + i * (col_w + CHAP_W_GAP)
        cw = col_w - 14
        chap[did] = {
            "id": "ch:" + did, "doc_id": did, "no": no, "title": title,
            "label": f"第{no}章 {title}" if no else title,
            "count": count,
            "x": cx, "y": CHAP_Y, "w": cw, "h": CHAP_H,
            # 章栏底板与从属引线：让「章包住卡」在图上可见，而不是靠对齐猜
            "x0": cx - cw / 2, "x1": cx + cw / 2,
            "spine": cx - cw / 2 + 12,
            "segs": [], "y1": CHAP_Y + CHAP_H / 2 + SECTION_GAP,
        }

    pos: dict[str, dict] = {}
    bottoms: list[float] = []
    for did in docs:
        cx = chap[did]["x"]
        bottom = CHAP_Y + CHAP_H / 2 + SECTION_GAP
        members = [c for c in cards.values() if c.get("doc_id") == did]
        groups: dict[str, list[dict]] = {}
        for c in members:
            groups.setdefault((c.get("origin") or {}).get("section") or "", []).append(c)

        def skey(k: str):
            m = re.match(r"s(\d+)", k)
            return (0, int(m.group(1))) if m else (1, 0)

        for sec in sorted(groups, key=skey):
            # 节只作栏内分段带，不再写节标题：章节出处只在章节点标注一次
            bottom += SECTION_GAP
            seg_y0 = bottom - 6
            group = sorted(groups[sec], key=lambda c: (
                TYPE_ORDER.index(c["type"]) if c["type"] in TYPE_ORDER else 99,
                c["label"]))
            for i, c in enumerate(group):
                c["lines"] = wrap_label(c["label"])
                c["x"] = cx + ROW_DX[i % len(ROW_DX)]
                c["y"] = bottom
                o = c.setdefault("origin", {})
                o["section_title"] = secs.get(did, {}).get(o.get("section") or "", "")
                o["label"] = (f'第{chap[did]["no"]}章 · {o.get("section") or "未细分"}'
                              if chap[did]["no"] else (o.get("section") or "未细分"))
                pos[c["id"]] = c
                bottom += ROW_GAP_CHAP
            seg_y1 = (bottom - ROW_GAP_CHAP + 16) if group else seg_y0 + 8
            chap[did]["segs"].append({"y0": seg_y0, "y1": seg_y1})
            chap[did]["y1"] = max(chap[did]["y1"], seg_y1 + 6)
            bottom += SECTION_GAP
        bottoms.append(bottom)

    xs0 = [d["x"] - d["w"] / 2 for d in chap.values()]
    xs1 = [d["x"] + d["w"] / 2 for d in chap.values()]
    for c in pos.values():
        wmax = max((sum(char_w(ch) for ch in ln) for ln in c["lines"]), default=0)
        xs0.append(c["x"] - DOT_R)
        xs1.append(c["x"] + LABEL_DX + wmax)

    ids = sorted(pos)
    for i, a in enumerate(ids):
        for bid in ids[i + 1:]:
            b = pos[bid]
            if abs(pos[a]["x"] - b["x"]) < 60 and abs(pos[a]["y"] - b["y"]) < 32:
                raise SystemExit(f"布局重叠（同章）：{a} / {bid}")

    return {
        "pos": pos,
        "chapters": [chap[d] for d in docs],
        "bbox": {"x0": min(xs0) - 16, "y0": 12,
                 "x1": max(xs1) + 16, "y1": max(bottoms) + 14},
    }


def build() -> dict:
    rel = json.loads(REL.read_text(encoding="utf-8"))
    rels = rel["relations"]
    gloss = gloss_map()
    secs = section_registry()

    cards: dict[str, dict] = {}
    # 判读台账与编纂声明全库共用，只读一次；923 张卡逐张重读会让生成慢到不可用。
    reviews = ST.load_reviews()
    editorial = ST.load_editorial()
    for p in sorted(UNITS.rglob("*.md")):
        cid = p.relative_to(UNITS).as_posix()[:-3]
        card = K.parse(p)
        st = ST.derive_card(p.relative_to(UNITS).as_posix(), reviews, editorial)
        cards[cid] = {
            "id": cid,
            "label": short_label(str(card.fm.get("title", cid))),
            "title": str(card.fm.get("title", cid)),
            "type": card.type,
            "sub_type": str(card.fm.get("sub_type", "") or ""),
            "doc_id": card_doc_id(card),
            "origin": origin_of(card),
            "fields": st["covered_fields"],
            "total": st["total_fields"],
            "unsupported": len(st["unsupported"]),
            "quotes": len(card.quotes()),
            "in": 0,
            "out": 0,
        }

    edges = []
    for e in rels:
        s, t = e["subject"], e["object"]
        if s not in cards or t not in cards:
            continue
        cards[s]["out"] += 1
        cards[t]["in"] += 1
        rec = e.get("reciprocal") or {}
        edges.append({
            "id": e["id"],
            "s": s,
            "t": t,
            "p": e["predicate"],
            "gloss": gloss.get(e["predicate"], e["predicate"]),
            "recip": rec.get("id", "") if isinstance(rec, dict) else "",
        })

    for c in cards.values():
        c["iso"] = (c["in"] + c["out"]) == 0

    reg = doc_registry()
    by_doc: dict[str, int] = {}
    for c in cards.values():
        did = c.get("doc_id") or ""
        by_doc[did] = by_doc.get(did, 0) + 1
    # 章号是数字，不能按字符串排：否则会变成 1,10,11…19,2…9。
    def chapter_no(d: str) -> int:
        try:
            return int(reg.get(d, {}).get("no"))
        except (TypeError, ValueError):
            return 999

    docs = sorted(by_doc, key=lambda d: (chapter_no(d), d))
    lay = layout(cards, edges, docs, reg, secs)

    # 派生导航边（纯展示，非事实关系）：只用于让全章在视觉上连通，
    # 不进 edges / facts / isolated，也不改任何卡、证据、关系数据。
    nav: list[dict] = []
    # ① 章序承接：相邻章的章节点串成一条线
    for a, b in zip(docs, docs[1:]):
        nav.append({"s": "ch:" + a, "t": "ch:" + b, "k": "seq"})
    # ② 同节共现：同章同节的卡按布局位置（上到下、左到右）连成一条链，
    #    不是两两全连接——否则一张节几十张卡会炸成上千条线。
    ngrp: dict[tuple[str, str], list[dict]] = {}
    for c in lay["pos"].values():
        key = (c.get("doc_id") or "", (c.get("origin") or {}).get("section") or "")
        ngrp.setdefault(key, []).append(c)
    for (did, sec), mem in ngrp.items():
        mem = sorted(mem, key=lambda c: (c["y"], c["x"]))
        for a, b in zip(mem, mem[1:]):
            nav.append({"s": a["id"], "t": b["id"], "k": "co", "doc": did, "sec": sec})

    types = []
    for i, t in enumerate(TYPE_ORDER):
        mem = [c for c in cards.values() if c["type"] == t]
        types.append({
            "id": "type:" + t,
            "key": t,
            "label": TYPE_LABEL.get(t, t),
            "count": len(mem),
            "color": TYPE_COLOR.get(t, "#9fb0cd"),
            "fields": sum(m["fields"] for m in mem),
            "total": sum(m["total"] for m in mem),
            "x": COL_X[t],
            "y": PILL_Y,
            "w": PILL_W,
            "h": PILL_H,
        })

    pairs = len({e["recip"] for e in edges if e["recip"]}) // 2

    if len(docs) == 1:
        d0 = docs[0]
        root_label = (f"第{reg[d0]['no']}章 · {reg[d0]['title']}"
                      if d0 in reg else d0)
    else:
        nos = [reg[d]["no"] for d in docs if d in reg and reg[d]["no"]]
        span = f"第{nos[0]}–{nos[-1]}章" if len(nos) > 1 else f"{len(docs)} 章"
        root_label = f"世界设计史 · {span}"

    payload = {
        "doc": root_label,
        "docs": [{"id": d, "no": reg.get(d, {}).get("no", ""),
                  "title": reg.get(d, {}).get("title", d),
                  "count": by_doc[d]} for d in docs],
        "canvas": {"w": W, "h": H},
        "bbox": lay["bbox"],
        "root": {"x": W / 2,
                 "y": 40, "w": 156, "h": 30, "label": root_label},
        "chapters": lay["chapters"],
        "types": types,
        "nodes": [c for c in lay["pos"].values()],
        "edges": edges,
        "nav": nav,
        "stats": {
            "cards": len(cards),
            "types": len(types),
            "edges": len(edges),
            "nav": len(nav),
            "nav_seq": sum(1 for e in nav if e["k"] == "seq"),
            "nav_co": sum(1 for e in nav if e["k"] == "co"),
            "facts": int(rel["meta"]["independent_facts"]),
            "pairs": pairs,
            "isolated": sum(1 for c in cards.values() if c["iso"]),
            "fields": sum(c["fields"] for c in cards.values()),
            "total": sum(c["total"] for c in cards.values()),
            "quotes": sum(c["quotes"] for c in cards.values()),
        },
    }
    return payload


def star_field(size: int = 520, n: int = 240, seed: int = 7127) -> str:
    """一层可平铺的星点，给深色画布垫底。

    种子写死：同样的卡跑两次字节一致，--check 才有意义。星点只装在 CSS 背景里，
    不进 SVG 坐标系，所以不参与布局，也不占节点预算。
    """
    rnd = random.Random(seed)
    dots = []
    for _ in range(n):
        x, y = rnd.uniform(0, size), rnd.uniform(0, size)
        r = rnd.choice([0.6, 0.8, 1.0, 1.3])
        a = rnd.uniform(0.07, 0.28)
        dots.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="#cfe0ff" opacity="{a:.2f}"/>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}">'
           + "".join(dots) + "</svg>")
    return "data:image/svg+xml," + quote(svg, safe="")


def render(p: dict) -> str:
    data = json.dumps(p, ensure_ascii=False, separators=(",", ":"))
    s = p["stats"]
    return (HTML.replace("__DATA__", data)
                .replace("__STATS__", json.dumps(s, ensure_ascii=False))
                .replace("__STARS__", star_field())
                .replace("__DOC__", p["doc"]))


HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>知识图谱 · __DOC__</title>
<style>
  :root{
    --ink:#e9eefb; --ink2:#9baccb; --ink3:#5f7091; --line:#1c2a44;
    --bg:#04060d; --bg2:rgba(255,255,255,.04); --canvas:#05070f;
    --pill:#1b2a44; --pill-d:#233754; --root:#233754;
    --dot:#5aa9ff; --edge:#ffce8a; --recip:#ffce8a; --sel:#ffce8a;
    --navseq:#57d6c4; --navco:#8b7fd4;   /* 派生导航：青=章序承接，紫=同节共现，均非事实 */
    --grid:rgba(130,165,220,.09);
    --panel:rgba(11,17,31,.82); --hair:rgba(90,125,180,.30);
  }
  *{box-sizing:border-box}
  html,body{height:100%}
  body{margin:0;background:var(--bg);color:var(--ink);
    font:14px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC",
    "Hiragino Sans GB","Microsoft YaHei",sans-serif;
    display:flex;flex-direction:column;height:100vh;overflow:hidden;
    -webkit-font-smoothing:antialiased}
  /* 与力导图同源的冷色辉光底，不是纯黑 */
  body::before{content:"";position:fixed;inset:0;z-index:0;pointer-events:none;
    background:
      radial-gradient(54% 48% at 46% 44%, rgba(74,110,220,.18), transparent 70%),
      radial-gradient(40% 38% at 22% 32%, rgba(130,86,200,.12), transparent 74%),
      radial-gradient(46% 42% at 76% 66%, rgba(46,150,175,.09), transparent 74%)}
  header,.toolbar,.legend,main,.strip{position:relative;z-index:1}

  header{padding:20px 28px 12px;flex:none;display:flex;align-items:flex-start;gap:18px}
  .hd{flex:1;min-width:0}
  h1{margin:0 0 6px;font-size:17px;font-weight:600;letter-spacing:.12em}
  .views{display:inline-flex;flex:none;padding:2px;border:1px solid #22314c;
    border-radius:15px;background:rgba(10,16,30,.8)}
  .vw{padding:4px 12px;border-radius:13px;font-size:12px;color:var(--ink3);
    text-decoration:none;white-space:nowrap;transition:color .15s,background .15s}
  .vw:hover{color:#fff}
  .vw.on{color:#fff;font-weight:500;cursor:default;background:rgba(120,158,214,.20);
    box-shadow:inset 0 0 0 1px rgba(150,190,245,.45)}
  .sub{color:var(--ink3);font-size:11.5px;display:flex;flex-wrap:wrap;
    gap:0 10px;align-items:baseline}
  .sub .sep{color:#2b3c56}
  .sub b{color:var(--ink2);font-weight:600}

  .toolbar{display:flex;align-items:center;gap:8px;padding:2px 28px 14px;flex:none;
    flex-wrap:wrap}
  .search{position:relative;margin-right:10px;color:var(--ink3)}
  .search input{width:300px;padding:6px 12px 6px 32px;border:1px solid #22314c;
    border-radius:15px;font-size:12.5px;color:var(--ink);outline:none;
    background:rgba(10,16,30,.8)}
  .search input::placeholder{color:#4d5f7e}
  .search input:focus{border-color:#3a5b8c;box-shadow:0 0 0 3px rgba(58,91,140,.18)}
  .search svg{position:absolute;left:11px;top:8px;width:14px;height:14px;opacity:.55}
  .chk{display:inline-flex;align-items:center;gap:6px;font-size:12.5px;color:var(--ink2);
    cursor:pointer;user-select:none;white-space:nowrap;padding:0 6px}
  .chk input{accent-color:#5aa9ff;cursor:pointer;width:14px;height:14px}
  .btn{margin-left:auto;padding:6px 14px;border:1px solid #22314c;
    background:rgba(10,16,30,.8);border-radius:15px;font-size:12.5px;color:var(--ink2);
    cursor:pointer;transition:.15s}
  .btn:hover{border-color:#3a5b8c;color:#fff}

  .legend{display:flex;align-items:center;gap:18px;padding:0 28px 11px;flex:none;
    color:var(--ink3);font-size:11.5px;flex-wrap:wrap;border-bottom:1px solid var(--line)}
  .lg{display:inline-flex;align-items:center;gap:6px}
  .lg i{display:inline-block;width:24px;height:0;border-top:1.4px solid var(--edge)}
  .lg i.dash{border-top:1.3px dashed rgba(120,160,220,.45)}
  .lg i.hair{border-top:1px solid rgba(90,125,180,.35)}
  .lg i.pair{border-top:1.3px dashed var(--recip)}
  .lg i.navseq{border-top:1.5px dashed var(--navseq)}
  .lg i.navco{border-top:1px dotted var(--navco)}
  .lg i.dot{width:8px;height:8px;border-radius:50%;background:#8fa6c8;border:none}
  .lg i.hollow{width:8px;height:8px;border-radius:50%;
    background:rgba(143,166,200,.38);border:1.3px solid #8fa6c8;box-sizing:border-box}
  .hint{margin-left:auto;color:#46587a;font-size:11.5px}

  /* 常驻层级钥匙： pan/zoom 时也能读懂四层，不给卡片加出处标注 */
  .rankkey{position:absolute;left:16px;top:16px;z-index:5;pointer-events:none;
    border:1px solid rgba(90,130,190,.16);border-radius:12px;
    background:rgba(8,13,24,.78);backdrop-filter:blur(8px);
    padding:9px 12px;color:var(--ink3);font-size:11px;line-height:1.75}
  .rankkey b{display:block;color:var(--ink2);font-size:10.5px;letter-spacing:.12em;
    font-weight:600;margin-bottom:3px}
  .rankkey span{display:flex;align-items:center;gap:7px}
  .rankkey i{width:9px;height:9px;display:inline-block;flex:none;
    border:1px solid rgba(120,160,220,.42);border-radius:3px}
  .rankkey i.r1{background:rgba(35,55,84,.95);border-radius:6px}
  .rankkey i.r2{background:rgba(20,31,50,.95);border-radius:7px}
  .rankkey i.r3{background:rgba(255,255,255,.025);border-style:dashed}
  .rankkey i.r4{width:7px;height:7px;border-radius:50%;background:#5aa9ff;border:none}

  /* 章导航：十九章横向铺得很宽，给一个永远可见的跳转条 */
  .chapnav{position:absolute;left:50%;transform:translateX(-50%);top:16px;z-index:6;
    display:flex;gap:4px;flex-wrap:wrap;justify-content:center;
    max-width:min(760px, calc(100% - 420px));
    padding:5px 7px;border:1px solid rgba(90,130,190,.16);border-radius:11px;
    background:rgba(8,13,24,.78);backdrop-filter:blur(8px)}
  .chapnav button{min-width:22px;height:22px;padding:0 5px;cursor:pointer;
    border:1px solid rgba(90,130,190,.18);border-radius:6px;
    background:rgba(255,255,255,.025);color:var(--ink3);font-size:11px;line-height:20px}
  .chapnav button:hover{border-color:rgba(120,170,255,.45);color:#dbeaff}
  .chapnav button.on{background:rgba(90,169,255,.20);border-color:rgba(90,169,255,.55);color:#dbeaff}
  .chapnav button.all{color:#8ea6c9;font-size:10.5px;padding:0 8px}
  @media (max-width:1080px){ .rankkey{display:none} .chapnav{max-width:calc(100% - 32px)} }

  main{flex:1;display:flex;min-height:0;position:relative}
  .stage{flex:1;position:relative;min-width:0;background-color:transparent;
    background-image:url("__STARS__"),
      radial-gradient(52% 46% at 48% 44%, rgba(74,110,220,.20), transparent 70%),
      radial-gradient(38% 36% at 22% 32%, rgba(130,86,200,.13), transparent 74%);
    background-size:520px 520px,auto,auto;
    background-repeat:repeat,no-repeat,no-repeat}
  svg#g{width:100%;height:100%;display:block;cursor:grab}
  svg#g.dragging{cursor:grabbing}

  .node{cursor:pointer}
  .node text{pointer-events:none}
  .dim{opacity:.3 !important}
  .fade{transition:opacity .15s}
  .pill-t{font-size:12px;fill:#e9eefb;font-weight:500;letter-spacing:.2px}
  .chap-t{font-size:12.5px;fill:#e9eefb;font-weight:600;letter-spacing:.2px}
  .lab{font-size:11.5px;fill:#b9c8e2}
  .lab.on{fill:#eaf1ff;font-weight:500}
  .node:hover .lab{fill:#eaf1ff}
  .node.hit circle{stroke:#fff !important;stroke-width:2 !important}
  @keyframes ping{0%{transform:scale(1);opacity:.85}
    100%{transform:scale(3.6);opacity:0}}
  circle.ping,rect.ping{transform-box:fill-box;transform-origin:center;
    animation:ping 1.2s ease-out 2}
  /* 极轻的呼吸：力导图那边也是活的，静态图放一起会显得是截图 */
  @keyframes breathe{0%,100%{opacity:.26}50%{opacity:.44}}
  circle.halo{animation:breathe 6.5s ease-in-out infinite}
  @media (prefers-reduced-motion:reduce){ circle.halo{animation:none} }

  /* 面板浮在画布上，和力导图一样：图能铺满整块画布，而不是被侧栏挤到左半边 */
  aside{position:absolute;right:16px;top:16px;bottom:16px;width:302px;z-index:6;
    border:1px solid rgba(90,130,190,.16);border-radius:16px;
    background:rgba(11,17,31,.82);backdrop-filter:blur(14px);
    box-shadow:0 18px 60px rgba(0,0,0,.45);
    display:flex;flex-direction:column;min-height:0;overflow:hidden}
  .phead{padding:18px 18px 13px;border-bottom:1px solid var(--line)}
  .phead h2{margin:0;font-size:17px;font-weight:600;letter-spacing:.2px;
    line-height:1.35;word-break:break-word}
  .phead .kicker{font-size:11.5px;color:var(--ink3);margin-top:4px}
  .pbody{padding:14px 18px 24px;overflow:auto;font-size:12.5px;color:var(--ink2);
    line-height:1.7;scrollbar-width:thin;scrollbar-color:#22314c transparent}
  .pbody::-webkit-scrollbar{width:5px}
  .pbody::-webkit-scrollbar-thumb{background:#22314c;border-radius:3px}
  .pbody::-webkit-scrollbar-track{background:transparent}
  .pbody p{margin:0 0 11px}
  .pbody code{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:11px;
    background:rgba(255,255,255,.07);padding:1px 4px;border-radius:3px;color:#b9c7e0}
  .grid{display:grid;grid-template-columns:1fr 1fr;gap:8px 10px;margin:2px 0 12px}
  .cell{background:rgba(255,255,255,.04);border:1px solid var(--line);
    border-radius:7px;padding:8px 10px}
  .cell b{display:block;font-size:17px;color:var(--ink);font-weight:600;line-height:1.2}
  .cell span{font-size:11px;color:var(--ink3)}
  .bar{height:4px;background:rgba(255,255,255,.08);border-radius:2px;overflow:hidden;
    margin:0 0 14px}
  .bar i{display:block;height:100%;background:#5aa9ff;border-radius:2px}
  h4{margin:16px 0 7px;font-size:11.5px;font-weight:600;color:var(--ink3);
    letter-spacing:.5px}
  .rel{display:flex;gap:6px;padding:6px 0;border-bottom:1px solid rgba(255,255,255,.05);
    align-items:baseline;flex-wrap:wrap}
  .rel:last-child{border-bottom:none}
  .rel .p{color:var(--ink3);font-size:11px;white-space:nowrap}
  .rel .pr{color:var(--edge);font-size:11px;white-space:nowrap;
    font-family:ui-monospace,SFMono-Regular,Menlo,monospace}
  .rel a{color:var(--ink);text-decoration:none;cursor:pointer;font-size:12.5px}
  .rel a:hover{color:#8fc4ff;text-decoration:underline}
  .rel .dir{color:#3d4f6b;font-size:11px}
  .note{background:rgba(255,255,255,.03);border:1px solid var(--line);
    border-left:2px solid rgba(120,160,220,.35);
    border-radius:0 6px 6px 0;padding:10px 12px;color:var(--ink3);font-size:11.5px;
    line-height:1.7}
  .mline{display:flex;align-items:baseline;gap:7px;padding:5px 0;color:var(--ink);
    cursor:pointer;font-size:12.5px;border-bottom:1px solid rgba(255,255,255,.05)}
  .mline:last-child{border-bottom:none}
  .mline:hover{color:#8fc4ff}
  .mline em{font-style:normal;color:#46587a;font-size:10.5px;margin-left:auto}

  .strip{flex:none;border-top:1px solid var(--line);padding:12px 28px 15px;
    background:rgba(5,8,15,.72);backdrop-filter:blur(10px)}
  .strip h3{margin:0 0 9px;font-size:12.5px;font-weight:600;color:var(--ink2)}
  .strip h3 em{font-style:normal;color:var(--ink3);font-weight:400}
  .chips{display:flex;gap:8px;flex-wrap:wrap;max-height:70px;overflow:auto}
  .chip{border:1px solid #22314c;background:rgba(10,16,30,.72);border-radius:16px;
    padding:4px 11px;font-size:12px;color:var(--ink2);cursor:pointer;
    display:inline-flex;align-items:center;gap:7px;transition:.15s}
  .chip:hover{border-color:#33507c;color:#fff}
  .chip i{width:7px;height:7px;border-radius:50%;display:inline-block;
    background:var(--c,#8fa6c8)}
  .chip em{font-style:normal;color:#46587a;font-size:10px;margin-left:2px}
  .empty{color:var(--ink3);font-size:12px}
  .tlegend{display:inline-flex;align-items:center;gap:10px;flex-wrap:wrap}
  .tlegend .tl{display:inline-flex;align-items:center;gap:5px;cursor:pointer;
    color:var(--ink3);font-size:11.5px}
  .tlegend .tl:hover{color:#fff}
  .tlegend .tl i{width:7px;height:7px;border-radius:50%;display:inline-block}
  .tlegend .tl.on{color:#eaf1ff}
  /* 与力导图同一条断点：窄屏收起浮动面板，画布让给图 */
  @media (max-width:1080px){ aside{display:none} .search input{width:210px} }
</style>
</head>
<body>
<header>
  <div class="hd">
    <h1>知识图谱 · __DOC__</h1>
    <div class="sub" id="statline"></div>
  </div>
  <nav class="views" id="views">
    <a class="vw on" data-view="map" href="kg-map.html">结构图</a>
    <a class="vw" data-view="nebula" href="kg-nebula.html">力导图</a>
  </nav>
</header>

<div class="toolbar">
  <label class="search">
    <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6">
      <circle cx="7" cy="7" r="4.4"/><path d="M10.4 10.4 14 14"/></svg>
    <input id="q" type="search" placeholder="搜索知识元、类型或谓词" autocomplete="off">
  </label>
  <label class="chk"><input type="checkbox" id="ckRel" checked>正式关系</label>
  <label class="chk"><input type="checkbox" id="ckNav" checked>派生导航</label>
  <label class="chk"><input type="checkbox" id="ckTop" checked>语料层级</label>
  <label class="chk"><input type="checkbox" id="ckIso" checked>暂无关系</label>
  <button class="btn" id="reset">重置视图</button>
</div>

<div class="legend">
  <span class="lg"><i></i>正式关系 <b id="lgRel">-</b> 条</span>
  <span class="lg"><i class="navseq"></i>章序承接 <b id="lgNavSeq">-</b></span>
  <span class="lg"><i class="navco"></i>同节共现 <b id="lgNavCo">-</b></span>
  <span class="lg" style="color:#7d6fc0">以上两项为<b style="color:#a99be0;font-weight:600">派生导航 · 非事实关系</b>，不进关系层</span>
  <span class="lg"><i class="hair"></i>层级骨架（书 → 章 → 节 → 知识元；节只分段，不标出处）</span>
  <span class="lg" id="typeLegend"></span>
  <span class="lg"><i class="pair"></i>互反对（两侧各一条）</span>
  <span class="lg"><i class="dot"></i>已挂关系</span>
  <span class="lg"><i class="hollow"></i>暂无关系边</span>
  <span class="hint">拖动节点可移动，滚轮缩放，点击节点看详情</span>
</div>

<main>
  <div class="stage">
    <div class="rankkey">
      <b>层级</b>
      <span><i class="r1"></i>语料（书）</span>
      <span><i class="r2"></i>章</span>
      <span><i class="r3"></i>节（分段）</span>
      <span><i class="r4"></i>知识元</span>
    </div>
    <div class="chapnav" id="chapnav"></div>
    <svg id="g" xmlns="http://www.w3.org/2000/svg"></svg>
  </div>
  <aside>
    <div class="phead"><h2 id="ptitle">选择一个节点</h2><div class="kicker" id="psub"></div></div>
    <div class="pbody" id="pbody"></div>
  </aside>
</main>

<div class="strip">
  <h3>尚未挂载关系事实的知识元 <em id="isoCount"></em></h3>
  <div class="chips" id="chips"></div>
</div>

<script>
const G = __DATA__;
const S = __STATS__;
const NS = "http://www.w3.org/2000/svg";
const svg = document.getElementById("g");
const DOT_R = 7;          // 与 Python 侧 DOT_R 一致

// ---------- 图层 ----------
const gZoom = document.createElementNS(NS, "g");
svg.appendChild(gZoom);
const gMem = document.createElementNS(NS, "g");     // 章栏底板 / 节分段带 / 从属引线
const gTop = document.createElementNS(NS, "g");     // 层级骨架：书 → 章
const gNav = document.createElementNS(NS, "g");     // 派生导航：章序承接 / 同节共现（非事实）
const gRel = document.createElementNS(NS, "g");     // 正式关系
const gNode = document.createElementNS(NS, "g");
gZoom.append(gMem, gTop, gNav, gRel, gNode);        // 导航压在骨架之上、正式关系之下，节点最上

function mk(tag, attrs) {
  const el = document.createElementNS(NS, tag);
  for (const k in attrs) el.setAttribute(k, attrs[k]);
  return el;
}

const defs = mk("defs", {});
defs.innerHTML = `
  <marker id="ar" viewBox="0 0 10 10" refX="9.4" refY="5" markerWidth="5.5" markerHeight="5.5"
    orient="auto-start-reverse"><path d="M0,1 L9,5 L0,9 z" fill="#ffce8a"/></marker>
  <marker id="arw" viewBox="0 0 10 10" refX="9.4" refY="5" markerWidth="5.5" markerHeight="5.5"
    orient="auto-start-reverse"><path d="M0,1 L9,5 L0,9 z" fill="rgba(255,206,138,.55)"/></marker>
  <marker id="arnav" viewBox="0 0 10 10" refX="9.4" refY="5" markerWidth="4.5" markerHeight="4.5"
    orient="auto"><path d="M0,1 L9,5 L0,9 z" fill="#57d6c4" opacity=".7"/></marker>`;
svg.insertBefore(defs, gZoom);

// ---------- 视图变换 ----------
let vt = { k: 1, x: 0, y: 0 };
const applyVT = () => gZoom.setAttribute("transform", `translate(${vt.x},${vt.y}) scale(${vt.k})`);

function fitView() {
  const box = svg.getBoundingClientRect();
  if (!box.width) return;
  // 用真实包围盒（含文字实际宽度），估算值只作兜底：
  // 按估算适配时右缘会空出近百像素，5 列挤在左半边。
  let b = G.bbox;
  try {
    const bb = gZoom.getBBox();
    if (bb.width > 40 && bb.height > 40) b = { x0: bb.x, y0: bb.y, x1: bb.x + bb.width, y1: bb.y + bb.height };
  } catch (e) {}
  const pw = box.width > 1080 ? 330 : 0;      // 右侧浮动面板让出的宽度
  const availW = Math.max(360, box.width - pw - 40);
  // 总览优先让十九章都进画面；细节靠章导航放大进入，不再靠缩放猜章号。
  const k = availW / (b.x1 - b.x0);
  vt.k = Math.max(.12, Math.min(1.55, k));
  vt.x = (box.width - pw) / 2 - ((b.x0 + b.x1) / 2) * vt.k;
  vt.y = Math.max(12, 18 - b.y0 * vt.k);      // 顶部对齐：根节点与章行必须在首屏
  applyVT();
}

// 章导航：按章号排序，点一下就把该章放到可读尺度。
const chapnav = document.getElementById("chapnav");
const chapOrder = G.chapters.slice().sort(
  (a, b) => (Number(a.no) || 999) - (Number(b.no) || 999));
const btnAll = document.createElement("button");
btnAll.type = "button";
btnAll.className = "all";
btnAll.textContent = "全览";
btnAll.title = "回到十九章总览";
btnAll.addEventListener("click", fitView);
chapnav.appendChild(btnAll);
chapOrder.forEach(c => {
  const b = document.createElement("button");
  b.type = "button";
  b.textContent = c.no || "?";
  b.title = `第${c.no}章 ${c.title} · ${c.count} 卡`;
  b.dataset.ch = c.doc_id;
  b.addEventListener("click", () => {
    const box = svg.getBoundingClientRect();
    const pw = box.width > 1080 ? 330 : 0;
    vt.k = .82;
    vt.x = (box.width - pw) / 2 - c.x * vt.k;
    vt.y = 72 - (c.y - c.h / 2 - 8) * vt.k;
    applyVT();
    chapnav.querySelectorAll("button[data-ch]").forEach(el =>
      el.classList.toggle("on", el.dataset.ch === c.doc_id));
  });
  chapnav.appendChild(b);
});

// ---------- 状态 ----------
let sel = null, query = "", hitFirst = null;
const ckRel = document.getElementById("ckRel");
const ckNav = document.getElementById("ckNav");
const ckTop = document.getElementById("ckTop");
const ckIso = document.getElementById("ckIso");

const byId = {};
G.nodes.forEach(n => byId[n.id] = n);
G.types.forEach(t => byId[t.id] = t);
G.chapters.forEach(c => byId[c.id] = c);
G.root.id = "root";
byId.root = G.root;
const TC = {};
G.types.forEach(t => TC[t.key] = t.color);   // 与力导图共享的类型色
const cardColor = n => TC[n.type] || "#8fa6c8";

// ---------- 与力导图互切：把「我正在看什么」写进链接 ----------
const PAGE = "map";
function focusParam() {
  if (!sel) return "";
  if (sel === "root") return "root";
  if (sel.indexOf("ch:") === 0) return sel;
  if (sel.indexOf("type:") === 0) return "";   // 类型只是配色图例，走 type 参数
  return sel;
}
function viewsHref(target) {
  const p = new URLSearchParams();
  const f = focusParam();
  if (f) p.set("focus", f);
  if (query) p.set("q", query);
  if (sel && sel.indexOf("type:") === 0) p.set("type", sel.slice(5));
  const qs = p.toString();
  return (target === "nebula" ? "kg-nebula.html" : "kg-map.html") + (qs ? "?" + qs : "");
}
function syncViews() {
  document.querySelectorAll("[data-view]").forEach(a => {
    if (a.dataset.view === PAGE) return;
    const h = viewsHref(a.dataset.view);
    if (a.getAttribute("href") !== h) a.setAttribute("href", h);
  });
}

// 边怎么弯：同列走侧弯；跨三列以上走类型块下方的横向通道（y≈min-46），
// 不横切中间列的标签；相邻列轻拱。互反对两侧各偏一点，读成一对，不是两条重合线。
function ctrl(a, b, e, d) {
  const p = { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
  const dir = e.recip ? (e.id < e.recip ? 1 : -1) : 0;
  if (Math.abs(b.x - a.x) < 46) { p.x += dir * 26; return p; }
  if (Math.abs(b.x - a.x) > 380) { p.y = Math.min(a.y, b.y) - 46; p.x += dir * 6; return p; }
  p.y -= Math.min(40, 10 + d * .08);
  p.x += dir * 9;
  return p;
}

// ---------- 绘制 ----------
function render() {
  gTop.innerHTML = ""; gMem.innerHTML = ""; gNav.innerHTML = "";
  gRel.innerHTML = ""; gNode.innerHTML = "";

  const shown = G.nodes.filter(n => !(n.iso && !ckIso.checked));
  const pos = {}; shown.forEach(n => pos[n.id] = n);

  // ① 层级骨架：书 → 章走总线式树形，章栏 / 节带 / 从属引线随后画在 gMem。
  //    这些全是派生导航，不是关系事实；关系仍只走 gRel。
  if (ckTop.checked) {
    const xs = G.chapters.map(c => c.x);
    const busY = G.root.y + G.root.h / 2 + 18;
    const hair = "rgba(120,160,220,.42)";
    gTop.appendChild(mk("line", {
      x1: G.root.x, y1: G.root.y + G.root.h / 2,
      x2: G.root.x, y2: busY, stroke: hair, "stroke-width": 1.1
    }));
    gTop.appendChild(mk("line", {
      x1: Math.min(...xs), y1: busY,
      x2: Math.max(...xs), y2: busY, stroke: hair, "stroke-width": 1.1
    }));
    G.chapters.forEach(c => {
      gTop.appendChild(mk("line", {
        x1: c.x, y1: busY, x2: c.x, y2: c.y - c.h / 2,
        stroke: hair, "stroke-width": 1
      }));
      gTop.appendChild(mk("circle", {
        cx: c.x, cy: busY, r: 1.8, fill: "rgba(120,160,220,.55)"
      }));
    });
    const rankText = (x, y, label) => {
      const t = mk("text", { x, y, "font-size": 9.5, fill: "#4f6486",
        "text-anchor": "middle", "letter-spacing": ".08em" });
      t.textContent = label;
      gTop.appendChild(t);
    };
    rankText(G.root.x, G.root.y - 13, "语料层");
    rankText(Math.min(...xs) + 26, busY - 6, "章层");

    // 章栏底板 + 节分段带 + 章→卡的细引线：把「章包住节、节包住卡」画出来。
    // 节标题和卡片出处仍不写，符合只标章节点的约定。
    G.chapters.forEach(c => {
      const top = c.y - c.h / 2 - 8;
      gMem.appendChild(mk("rect", {
        x: c.x0, y: top, width: c.w, height: c.y1 - top, rx: 16,
        fill: "rgba(90,125,180,.028)", stroke: "rgba(90,125,180,.11)"
      }));
      (c.segs || []).forEach((sg, i) => gMem.appendChild(mk("rect", {
        x: c.x0 + 7, y: sg.y0, width: c.w - 14,
        height: Math.max(8, sg.y1 - sg.y0), rx: 9,
        fill: i % 2 ? "rgba(255,255,255,.012)" : "rgba(255,255,255,.026)",
        stroke: "rgba(90,125,180,.07)"
      })));
      gMem.appendChild(mk("line", {
        x1: c.spine, y1: c.y + c.h / 2 + 8,
        x2: c.spine, y2: c.y1 - 10,
        stroke: "rgba(90,125,180,.20)", "stroke-width": 1
      }));
      shown.filter(n => n.doc_id === c.doc_id).forEach(n => gMem.appendChild(mk("line", {
        x1: c.spine, y1: n.y, x2: n.x - DOT_R - 2, y2: n.y,
        stroke: "rgba(90,125,180,.14)", "stroke-width": 1
      })));
    });
  }

  // ①b 派生导航（非事实）：章序承接 / 同节共现。只做视觉连通，样式与正式关系明显不同。
  if (ckNav.checked) {
    const chapById = {};
    G.chapters.forEach(c => chapById[c.id] = c);
    (G.nav || []).forEach(e => {
      if (e.k === "seq") {
        // 章序承接：章节点之间那一行，从左章右缘连到右章左缘，带一个朝右的小箭头
        const a = chapById[e.s], b = chapById[e.t];
        if (!a || !b) return;
        const y = (a.y + b.y) / 2;
        gNav.appendChild(mk("line", {
          x1: a.x + a.w / 2 + 1, y1: y,
          x2: b.x - b.w / 2 - 3, y2: y,
          stroke: "#57d6c4", "stroke-width": 1.5,
          "stroke-dasharray": "7 5", opacity: .62,
          "marker-end": "url(#arnav)"
        }));
        return;
      }
      // 同节共现：同节卡竖直短链，轻微右弓，不和章到卡的从属引线（水平）重合
      const a = pos[e.s], b = pos[e.t];
      if (!a || !b) return;
      const cx = (a.x + b.x) / 2 + 6;
      const cy = (a.y + b.y) / 2;
      const ua = Math.hypot(cx - a.x, cy - a.y) || 1;
      const ub = Math.hypot(cx - b.x, cy - b.y) || 1;
      const sx = a.x + (cx - a.x) / ua * (DOT_R + 1);
      const sy = a.y + (cy - a.y) / ua * (DOT_R + 1);
      const ex = b.x + (cx - b.x) / ub * (DOT_R + 1);
      const ey = b.y + (cy - b.y) / ub * (DOT_R + 1);
      gNav.appendChild(mk("path", {
        d: `M${sx},${sy} Q${cx},${cy} ${ex},${ey}`,
        fill: "none", stroke: "#8b7fd4",
        "stroke-width": 1, "stroke-dasharray": "2 3", opacity: .42
      }));
    });
  }

  // ② 正式关系：只有这一层是事实
  const tip = mk("text", { "font-size": 10.5, fill: "#ffce8a", "text-anchor": "middle",
    stroke: "#05070f", "stroke-width": 3.5, "paint-order": "stroke", visibility: "hidden",
    "font-family": "ui-monospace,SFMono-Regular,Menlo,monospace" });
  const relEls = [];
  if (ckRel.checked) {
    G.edges.forEach(e => {
      const a = pos[e.s], b = pos[e.t];
      if (!a || !b) return;
      const dx = b.x - a.x, dy = b.y - a.y, d = Math.hypot(dx, dy) || 1;
      const c = ctrl(a, b, e, d);
      let cx = c.x, cy = c.y;
      const ua = Math.hypot(cx - a.x, cy - a.y) || 1;
      const ub = Math.hypot(cx - b.x, cy - b.y) || 1;
      const sx = a.x + (cx - a.x) / ua * (DOT_R + 2);
      const sy = a.y + (cy - a.y) / ua * (DOT_R + 2);
      const ex = b.x + (cx - b.x) / ub * (DOT_R + 6);
      const ey = b.y + (cy - b.y) / ub * (DOT_R + 6);
      const path = mk("path", {
        d: `M${sx},${sy} Q${cx},${cy} ${ex},${ey}`,
        fill: "none", stroke: "#ffce8a",
        "stroke-width": e.recip ? 1.0 : 1.25,
        "stroke-dasharray": e.recip ? "5 4" : "none",
        "marker-end": e.recip ? "url(#arw)" : "url(#ar)",
        opacity: e.recip ? .45 : .82
      });
      gRel.appendChild(path);
      const hit = mk("path", {
        d: `M${sx},${sy} Q${cx},${cy} ${ex},${ey}`, fill: "none",
        stroke: "transparent", "stroke-width": 12, "pointer-events": "stroke"
      });
      hit.addEventListener("mouseenter", () => {
        tip.setAttribute("x", sx * .25 + cx * .5 + ex * .25);
        tip.setAttribute("y", sy * .25 + cy * .5 + ey * .25 - 4);
        tip.textContent = e.p;
        tip.setAttribute("visibility", "visible");
      });
      hit.addEventListener("mouseleave", () => tip.setAttribute("visibility", "hidden"));
      gRel.appendChild(hit);
      relEls.push({ e, path });
    });
  }
  if (ckRel.checked) gRel.appendChild(tip);

  // ③ 顶层语料块
  const r = G.root;
  const gr = mk("g", { class: "node fade", "data-id": "root" });
  gr.appendChild(mk("rect", { x: r.x - r.w / 2, y: r.y - r.h / 2, width: r.w,
    height: r.h, rx: 7, fill: "rgba(26,40,64,.92)",
    stroke: "rgba(150,190,245,.28)", "stroke-width": 1 }));
  const rt = mk("text", { x: r.x, y: r.y + 4.4, "text-anchor": "middle", class: "pill-t" });
  rt.textContent = r.label;
  gr.appendChild(rt);
  gr.addEventListener("click", ev => { ev.stopPropagation(); select("root"); });
  gNode.appendChild(gr);

  // ④ 章节点：书 → 章 → 卡，取代原来的类型列
  G.chapters.forEach(c => {
    const g = mk("g", { class: "node fade", "data-id": c.id });
    const on = sel === c.id;
    g.appendChild(mk("rect", {
      x: c.x - c.w / 2, y: c.y - c.h / 2, width: c.w, height: c.h, rx: 15,
      fill: on ? "rgba(42,63,95,.95)" : "rgba(20,31,50,.88)",
      stroke: on ? "rgba(255,206,138,.55)" : "rgba(110,150,210,.24)",
      "stroke-width": on ? 1.3 : 1
    }));
    const ct = mk("text", { x: c.x, y: c.y + 4.4, "text-anchor": "middle", class: "chap-t" });
    ct.textContent = `${c.label} · ${c.count}`;
    g.appendChild(ct);
    g.addEventListener("click", ev => { ev.stopPropagation(); select(c.id); });
    gNode.appendChild(g);
  });

  // ⑤ 知识元：类型色点 + 题名（出处只在章节点标注，卡片不再重复）
  shown.forEach(n => {
    const g = mk("g", { class: "node fade", "data-id": n.id });
    const on = sel === n.id;
    const c = cardColor(n);
    if (!n.iso) {
      g.appendChild(mk("circle", { cx: n.x, cy: n.y, r: DOT_R + 9, fill: c, opacity: .10 }));
      g.appendChild(mk("circle", { class: "halo", cx: n.x, cy: n.y, r: DOT_R + 3.4,
        fill: c, opacity: .34 }));
    }
    g.appendChild(mk("circle", {
      cx: n.x, cy: n.y, r: DOT_R + (on ? .8 : 0),
      fill: c, "fill-opacity": n.iso ? .38 : 1,
      stroke: n.iso ? c : "none", "stroke-width": n.iso ? 1.4 : 0
    }));
    if (!n.iso) g.appendChild(mk("circle", {
      cx: n.x, cy: n.y, r: 2.6, fill: "#fff", opacity: .82 }));
    if (on) {
      g.appendChild(mk("circle", { cx: n.x, cy: n.y, r: DOT_R + 6,
        fill: "none", stroke: "#ffce8a", "stroke-width": 1.5 }));
      g.appendChild(mk("circle", { cx: n.x, cy: n.y, r: DOT_R + 10,
        fill: "none", stroke: "rgba(255,206,138,.22)", "stroke-width": 1 }));
    }
    const lh = 14, top = n.y - (n.lines.length - 1) * lh / 2 + 4;
    n.lines.forEach((ln, i) => {
      const t = mk("text", { x: n.x + 13, y: top + i * lh, class: "lab" + (on ? " on" : ""),
        stroke: "#05070f", "stroke-width": 3, "paint-order": "stroke" });
      t.textContent = ln;
      g.appendChild(t);
    });
    g.addEventListener("click", ev => { ev.stopPropagation(); select(n.id); });
    enableDrag(g, n);
    gNode.appendChild(g);
  });

  // ⑥ 高亮：章或类型只影响卡片，关系焦点仍按邻边算
  const scope = sel && sel.indexOf("ch:") === 0 ? sel.slice(3) : "";
  const tscope = sel && sel.indexOf("type:") === 0 ? sel.slice(5) : "";
  const focus = sel && !scope && !tscope && sel !== "root" ? sel : "";
  if (scope || tscope) {
    relEls.forEach(({ path }) => path.setAttribute("opacity", .10));
    const keep = new Set(shown.filter(n => scope ? n.doc_id === scope : n.type === tscope)
      .map(n => n.id));
    Array.from(gNode.children).forEach(g => {
      const id = g.dataset.id;
      if (id && id !== "root" && !(scope && id === "ch:" + scope) && !keep.has(id))
        g.classList.add("dim");
    });
  }
  if (focus) {
    const nb = new Set([focus]);
    G.edges.forEach(e => {
      if (e.s === focus) nb.add(e.t);
      if (e.t === focus) nb.add(e.s);
    });
    relEls.forEach(({ e, path }) => {
      if (e.s !== focus && e.t !== focus) { path.setAttribute("opacity", .10); return; }
      path.setAttribute("opacity", .95);
      path.setAttribute("stroke-width", 1.9);
    });
    if (nb.size > 1) {
      Array.from(gNode.children).forEach(g => {
        const id = g.dataset.id;
        if (!nb.has(id) && id !== "root" && !id.startsWith("ch:")) g.classList.add("dim");
      });
    }
  }
  if (query) {
    const q = query.toLowerCase();
    const hit = id => {
      const n = byId[id];
      if (!n) return false;
      const o = n.origin || {};
      return ((n.label || "") + " " + (n.type || "") + " " + (n.sub_type || "") +
        " " + (o.label || "") + " " + (o.section_title || "")).toLowerCase().includes(q);
    };
    hitFirst = null;
    Array.from(gNode.children).forEach(g => {
      if (!hit(g.dataset.id)) { g.classList.add("dim"); return; }
      g.classList.add("hit");
      if (!hitFirst && g.dataset.id && g.dataset.id !== "root" &&
          g.dataset.id.indexOf("ch:") !== 0) hitFirst = g.dataset.id;
    });
  } else {
    hitFirst = null;
  }
}

// ---------- 拖动 ----------
function toSvg(e) {
  const p = svg.createSVGPoint();
  p.x = e.clientX; p.y = e.clientY;
  return p.matrixTransform(svg.getScreenCTM().inverse());
}
function enableDrag(g, n) {
  g.addEventListener("pointerdown", ev => {
    if (ev.button !== 0) return;
    ev.stopPropagation();
    g.setPointerCapture(ev.pointerId);
    const move = e2 => {
      const p = toSvg(e2);
      n.x = (p.x - vt.x) / vt.k;
      n.y = (p.y - vt.y) / vt.k;
      render();
    };
    const up = () => {
      g.removeEventListener("pointermove", move);
      g.removeEventListener("pointerup", up);
    };
    g.addEventListener("pointermove", move);
    g.addEventListener("pointerup", up);
  });
}

// ---------- 平移 / 缩放 ----------
svg.addEventListener("wheel", ev => {
  ev.preventDefault();
  const p = toSvg(ev);
  const k2 = Math.max(.4, Math.min(3.2, vt.k * (ev.deltaY < 0 ? 1.1 : .91)));
  vt.x = p.x - (p.x - vt.x) * (k2 / vt.k);
  vt.y = p.y - (p.y - vt.y) * (k2 / vt.k);
  vt.k = k2;
  applyVT();
}, { passive: false });

let pan = null;
svg.addEventListener("pointerdown", ev => {
  if (ev.button !== 0) return;
  const t = gRel.querySelector("text"); if (t) t.setAttribute("visibility", "hidden");
  pan = { x: ev.clientX, y: ev.clientY, vx: vt.x, vy: vt.y };
  svg.classList.add("dragging");
});
svg.addEventListener("pointermove", ev => {
  if (!pan) return;
  vt.x = pan.vx + (ev.clientX - pan.x);
  vt.y = pan.vy + (ev.clientY - pan.y);
  applyVT();
});
svg.addEventListener("pointerup", () => { pan = null; svg.classList.remove("dragging"); });
svg.addEventListener("pointerleave", () => { pan = null; svg.classList.remove("dragging"); });
svg.addEventListener("click", () => select(null));

// ---------- 右侧面板 ----------
const ptitle = document.getElementById("ptitle");
const psub = document.getElementById("psub");
const pbody = document.getElementById("pbody");
const pct = (a, b) => b ? Math.round(a / b * 100) : 0;

function select(id) {
  sel = id;
  render();
  syncViews();
  if (!id) return home();
  if (id === "root") return rootPanel();
  const t = G.types.find(t => t.id === id);
  if (t) return typePanel(t);
  const c = G.chapters.find(c => c.id === id);
  if (c) return chapterPanel(c);
  const n = byId[id];
  if (n) nodePanel(n);
}

function home() {
  ptitle.textContent = "选择一个节点";
  psub.textContent = `共 ${S.cards} 个知识元 · ${G.chapters.length} 章 · ${S.edges} 条关系`;
  pbody.innerHTML = `
    <p>按<b>语料</b> → <b>章</b> → <b>节</b> → <b>知识元</b>看：章节点上标注章号与章题，
    章栏底板、节分段带与章到卡的细引线把层级画出来；节标题与卡片出处仍不重复标注。
    类型只决定点的颜色，不是一层。</p>
    <p>浅灰细线是<b>语料层级</b>，由 <code>evidence_ref.doc_id</code> 与
    <code>source_span</code> 的段号派生，只用于导航，不是关系事实，不进关系层计数。</p>
    <p><b style="color:#57d6c4">青色虚线</b>是章序承接（相邻章依次相连），
    <b style="color:#a99be0">紫色点线</b>是同节共现（同节卡片连成链）。两者都是<b>派生导航 · 非事实关系</b>，
    只为让全章在视觉上连通，可在工具条关闭；${S.nav_seq} + ${S.nav_co} 条均不进关系层、不进证据。</p>
    <div class="note">关系层只有 ${S.edges} 条边、${S.facts} 条独立事实、
    ${S.pairs} 对互反对。${S.isolated} 个知识元目前没有关系边，列在画布下方。</div>
    <p style="margin-top:12px">字段 ${S.fields}/${S.total} 有证据，引文 ${S.quotes} 条可逐条对回原件。</p>`;
}

function rootPanel() {
  ptitle.textContent = G.doc;
  psub.textContent = `doc_id = ${G.docs.map(d => d.id).join(" + ")}`;
  pbody.innerHTML = `
    <div class="grid">
      <div class="cell"><b>${S.cards}</b><span>知识元</span></div>
      <div class="cell"><b>${G.chapters.length}</b><span>章</span></div>
      <div class="cell"><b>${S.quotes}</b><span>条引文</span></div>
      <div class="cell"><b>${S.edges}</b><span>条关系边</span></div>
    </div>
    <div class="bar"><i style="width:${pct(S.fields, S.total)}%"></i></div>
    <h4>章节构成</h4>
    ${G.chapters.map(c => `<a class="mline" data-go="${c.id}">${c.label}
      <em>${c.count}</em></a>`).join("")}
    <h4>类型配色</h4>
    ${G.types.map(t => `<span class="mline"><i style="display:inline-block;width:7px;height:7px;
      border-radius:50%;background:${t.color}"></i>${t.label}<em>${t.count}</em></span>`).join("")}
    <div class="note" style="margin-top:12px">章与节从每张卡的
    <code>evidence_ref.doc_id</code> 与 <code>source_span</code> 归并而来：
    同章同源，只表示「出自同一份语料」，不是一条关系。类型只作配色，
    不占层级，也不进关系层计数。</div>`;
  bindGo();
}

function chapterPanel(c) {
  ptitle.textContent = c.label;
  psub.textContent = `doc_id = ${c.doc_id} · ${c.count} 个知识元`;
  const mem = G.nodes.filter(n => n.doc_id === c.doc_id);
  const groups = new Map();
  mem.forEach(n => {
    const k = (n.origin || {}).section || "未细分";
    if (!groups.has(k)) groups.set(k, []);
    groups.get(k).push(n);
  });
  const body = [...groups.entries()].map(([k, arr]) => {
    const title = (arr[0].origin || {}).section_title || "";
    return `<h4>${k}${title ? " " + title : ""}</h4>` + arr.map(n =>
      `<a class="mline" data-go="${n.id}">${n.label}
        <em>${(n.origin || {}).label || ""}</em></a>`).join("");
  }).join("");
  pbody.innerHTML = `
    <div class="grid">
      <div class="cell"><b>${c.count}</b><span>知识元</span></div>
      <div class="cell"><b>${groups.size}</b><span>节 / 出处段</span></div>
    </div>
    ${body}
    <div class="note" style="margin-top:12px">这里的章与节是从引文出处派生的归属，
    不是知识元之间的关系；同一张卡若跨节，只在主出处下归一次。</div>`;
  bindGo();
}

function typePanel(t) {
  ptitle.textContent = t.label;
  psub.textContent = `type = ${t.key} · ${t.count} 个知识元`;
  const mem = G.nodes.filter(n => n.type === t.key)
    .sort((a, b) => (b.in + b.out) - (a.in + a.out) || a.label.localeCompare(b.label, "zh"));
  pbody.innerHTML = `
    <div class="grid">
      <div class="cell"><b>${t.count}</b><span>知识元</span></div>
      <div class="cell"><b>${pct(t.fields, t.total)}%</b><span>字段覆盖率</span></div>
    </div>
    <div class="bar"><i style="width:${pct(t.fields, t.total)}%"></i></div>
    <h4>成员</h4>
    ${mem.map(n => `<a class="mline" data-go="${n.id}">${n.label}
      <em>${n.in + n.out ? n.in + n.out + " 边" : "孤立"} · ${(n.origin || {}).label || ""}</em></a>`).join("")}`;
  bindGo();
}

function nodePanel(n) {
  ptitle.textContent = n.label;
  psub.textContent = `${n.type}${n.sub_type ? " / " + n.sub_type : ""} · ${n.id}`;
  const org = n.origin || {};
  // 互反对是同一条事实的两种说法：面板里只列一次，优先留「从本节点出发」的那条
  const groups = new Map();
  G.edges.filter(e => e.s === n.id || e.t === n.id).forEach(e => {
    const rp = e.recip ? ((G.edges.find(x => x.id === e.recip) || {}).p || "") : "";
    const key = [e.s, e.t].sort().join("|") + "#" + [e.p, rp].sort().join("/");
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(e);
  });
  const rels = [...groups.values()].map(g => g.find(x => x.s === n.id) || g[0]);
  // 方向要读得通：入边不能直接套正向谓词的中文读法
  // （「阿舍利工业 ← 属于 ← 手斧」会被读成「阿舍利工业属于手斧」）。
  // 有互反谓词就用互反的读法反过来说；没有就把对方放在左边，保持「甲—谓词→乙」。
  const rows = rels.map(e => {
    const out = e.s === n.id;
    const other = out ? e.t : e.s;
    const o = byId[other];
    const olab = o ? o.label : other;
    if (out) {
      return `<div class="rel"><span class="p">此卡</span>
        <span class="dir">—</span><span class="pr">${e.p}</span><span class="dir">→</span>
        <a data-go="${other}">${olab}</a></div>`;
    }
    const rev = e.recip ? G.edges.find(x => x.id === e.recip) : null;
    if (rev) {
      return `<div class="rel"><span class="p">此卡</span>
        <span class="dir">—</span><span class="pr">${rev.p}</span><span class="dir">→</span>
        <a data-go="${other}">${olab}</a></div>`;
    }
    return `<div class="rel"><a data-go="${other}">${olab}</a>
      <span class="dir">—</span><span class="pr">${e.p}</span><span class="dir">→</span>
      <span class="p">此卡</span></div>`;
  }).join("");
  pbody.innerHTML = `
    <div class="grid">
      <div class="cell"><b>${n.fields}/${n.total}</b><span>字段有证据</span></div>
      <div class="cell"><b>${n.quotes}</b><span>条引文</span></div>
      <div class="cell"><b>${n.out}</b><span>出边</span></div>
      <div class="cell"><b>${n.in}</b><span>入边</span></div>
    </div>
    <div class="bar"><i style="width:${pct(n.fields, n.total)}%"></i></div>
    <div class="note">出处：${org.label || "未载"}${org.section_title ? " · " + org.section_title : ""}
      ${org.sections && org.sections.length > 1 ? "（另涉 " + org.sections.slice(1).join("、") + "）" : ""}</div>
    <h4>关系（${rels.length}）</h4>
    ${rows || `<div class="note">此卡没有任何关系边。它在库里是真的孤岛：类型归属只决定它画在哪一列，
      不是一条关系。</div>`}
    ${n.unsupported ? `<h4>已声明未载</h4><div class="note">${n.unsupported} 个字段本章未载或无证据，
      均已按证据契约声明，未留空值。</div>` : ""}`;
  bindGo();
}

function bindGo() {
  pbody.querySelectorAll("[data-go]").forEach(a => {
    a.addEventListener("click", () => { select(a.dataset.go); center(a.dataset.go); });
  });
}

function center(id) {
  if (id && id.indexOf("type:") === 0) return;   // 配色图例没有固定坐标
  const n = byId[id];
  if (!n) return;
  const box = svg.getBoundingClientRect();
  const pw = box.width > 1080 ? 330 : 0;
  vt.x = (box.width - pw) / 2 - n.x * vt.k;
  vt.y = box.height / 2 - n.y * vt.k;
  applyVT();
}

// 结构图是固定版式，全景本身就是信息；不裁视野，只让目标点闪两下
function ping(id) {
  const g = Array.from(gNode.children).find(el => el.dataset.id === id);
  const c = g && (g.querySelector("circle") || g.querySelector("rect"));
  if (c) { c.classList.remove("ping"); void c.getBoundingClientRect(); c.classList.add("ping"); }
}

// ---------- 底部：无关系边的知识元 ----------
const iso = G.nodes.filter(n => n.iso);
document.getElementById("isoCount").textContent = `（${iso.length}）`;
document.getElementById("chips").innerHTML = iso.map(n =>
  `<span class="chip" data-go="${n.id}"><i style="--c:${cardColor(n)}"></i>${n.label}<em>${(n.origin || {}).label || ""}</em></span>`).join("")
  || `<span class="empty">没有。所有知识元都至少挂了一条关系。</span>`;
document.querySelectorAll(".chip").forEach(c => {
  c.addEventListener("click", () => { select(c.dataset.go); center(c.dataset.go); });
});

// ---------- 顶部统计 ----------
(function () {
  const parts = [
    `<b>${S.cards}</b> 个知识元`,
    `<b>${S.types}</b> 类`,
    `<b>${S.edges}</b> 条正式关系（<b>${S.facts}</b> 条独立事实 · <b>${S.pairs}</b> 对互反对）`,
    `<b>${S.quotes}</b> 条引文`,
    `字段 <b>${S.fields}/${S.total}</b> 有证据`,
    `<b>${S.isolated}</b> 个暂无关系`
  ];
  document.getElementById("statline").innerHTML =
    parts.join('<span class="sep">·</span>');
})();

// ---------- 交互 ----------
["ckRel", "ckNav", "ckTop", "ckIso"].forEach(id => {
  document.getElementById(id).addEventListener("change", render);
});
document.getElementById("reset").addEventListener("click", () => {
  sel = null; query = ""; document.getElementById("q").value = "";
  document.querySelectorAll(".chk input").forEach(c => c.checked = true);
  render(); fitView(); home(); syncViews();
});
document.getElementById("q").addEventListener("input", e => {
  query = e.target.value.trim();
  render(); syncViews();
});
document.getElementById("q").addEventListener("keydown", e => {
  if (e.key === "Enter" && hitFirst) { select(hitFirst); center(hitFirst); }
});
window.addEventListener("resize", () => { if (!pan && !sel) fitView(); });

document.getElementById("lgRel").textContent = S.edges;
document.getElementById("lgNavSeq").textContent = S.nav_seq;
document.getElementById("lgNavCo").textContent = S.nav_co;
(function () {
  const box = document.getElementById("typeLegend");
  box.innerHTML = G.types.map(t =>
    `<span class="tl" data-t="${t.key}"><i style="background:${t.color}"></i>${t.label} ${t.count}</span>`).join("");
  box.querySelectorAll(".tl").forEach(a => a.addEventListener("click", () => {
    select("type:" + a.dataset.t);
  }));
})();
applyVT();
home();
render();
fitView();

// 从力导图带过来的状态：同一个对象仍然被选中，视角跟着落到它身上
(function restore() {
  const sp = new URLSearchParams(location.search);
  query = (sp.get("q") || "").trim();
  if (query) document.getElementById("q").value = query;
  let f = sp.get("focus") || "";
  if (f === "book:root") f = "root";
  const t = sp.get("type") || "";
  if (f && byId[f]) { select(f); ping(f); }
  else if (t && byId["type:" + t]) { select("type:" + t); }
  else if (query) { render(); if (hitFirst) center(hitFirst); }
  syncViews();
})();
</script>
</body>
</html>
"""


def main() -> None:
    p = build()
    html = render(p)
    s = p["stats"]
    if "--check" in sys.argv:
        cur = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
        if cur == html:
            print(f"{OUT.relative_to(ROOT)} 与卡一致（{s['cards']} 卡 / {s['edges']} 边）")
            return
        print(f"{OUT.relative_to(ROOT)} 已过期，重跑 python scripts/build_kg_view.py")
        raise SystemExit(1)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    print(f"写入 {OUT.relative_to(ROOT)}  "
          f"（{len(p['chapters'])} 章 / {s['cards']} 卡 / {s['types']} 类 / "
          f"{s['edges']} 边 / {s['isolated']} 孤立）")


if __name__ == "__main__":
    main()
