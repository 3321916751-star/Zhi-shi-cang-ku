#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""生成 06-graph/kg-nebula.html —— 交互式力导图（单文件，无外部依赖）。

与 build_kg_view.py 的分工：
- kg-map.html 是「结构图」：列、行、包围盒都在 Python 里算死，字节可复现，适合核对；
- 本文件是「探索图」：数据仍在 Python 侧一次性取准（卡片、证据行、关系边），
  布局交给浏览器里的力模拟——只有这样才能拖动、缩放、点选。

数据口径（不新造任何事实，数量以运行时统计为准）：
- 节点分层：世界设计史（根）→ 章 → 节 → 知识卡 → 证据行；
  章／节由 sources.yaml 与 segments.yaml 得来，只作导航；证据行来自 04-knowledge/evidence。
- 金线：relations.json 里经裁决的关系边，只有这些线算事实；
- 蓝线：根→章→节→卡→证据行的归属线，纯导航；
- 卡片颜色按类型分，类型是配色图例，不是中间层级。
- 静态优先：打开时不发光；只有点选节点后，选中项与关系邻居才点亮，其余退暗。

用法：
    python scripts/build_kg_nebula.py            # 生成
    python scripts/build_kg_nebula.py --check    # 校验是否与磁盘一致
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import yaml  # noqa: E402

import ku_parse as K  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
UNITS = ROOT / "04-knowledge/units"
EVID = ROOT / "04-knowledge/evidence"
REL = ROOT / "06-graph/relations.json"
OUT = ROOT / "06-graph/kg-nebula.html"
SOURCES = ROOT / "02-sources/sources.yaml"

TYPE_LABEL = {
    "place": "遗址与地点",
    "work": "器物与作品",
    "procedure": "工业与技术",
    "term": "概念与术语",
    "publication": "文献",
    "person": "人物",
}
TYPE_COLOR = {
    "place": "#57d6c4",
    "work": "#ffb454",
    "procedure": "#a78bfa",
    "term": "#5aa9ff",
    "publication": "#ff7ab2",
    "person": "#7ee787",
}


def short_label(title: str) -> str:
    s = re.sub(r"[（(][^（）()]*[）)]\s*$", "", title).strip()
    return s or title


def doc_registry() -> dict[str, dict]:
    reg = yaml.safe_load(SOURCES.read_text(encoding="utf-8")) or {}
    out = {}
    for d in reg.get("documents") or []:
        did = str(d.get("doc_id") or "")
        if did:
            out[did] = {"no": str(d.get("chapter_no") or ""),
                        "title": str(d.get("chapter_title") or did)}
    return out


def predicate_zh() -> dict[str, str]:
    p = ROOT / "00-config/instance-adaptation.yaml"
    if not p.exists():
        return {}
    d = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    rp = d.get("relation_predicates") or {}
    out: dict[str, str] = {}
    for val in rp.values():
        if not isinstance(val, list):
            continue
        for x in val:
            if isinstance(x, dict) and x.get("name"):
                out.setdefault(str(x["name"]), str(x.get("zh") or x["name"]))
    return out


def sections_of(doc_id: str) -> list[dict]:
    p = ROOT / "02-sources" / doc_id / "segments.yaml"
    if not p.exists():
        return []
    d = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    segs = d.get("segments") or []
    out = []
    for s in d.get("sections") or []:
        sid = str(s.get("id"))
        lines = [int(x.get("line") or 0) for x in segs if x.get("section_id") == sid]
        out.append({"id": sid, "title": str(s.get("title") or sid),
                    "line": int(s.get("line") or 0),
                    "lo": min(lines) if lines else int(s.get("line") or 0),
                    "hi": max(lines) if lines else 10 ** 9})
    return out


def evidence_rows(ku_id: str) -> list[dict]:
    p = EVID / (ku_id + ".yaml")
    if not p.exists():
        return []
    d = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    rows = []
    for r in d.get("evidence") or []:
        rows.append({
            "id": str(r.get("evidence_id") or ""),
            "field": str(r.get("field") or ""),
            "span": str(r.get("source_span") or ""),
            "quote": str(r.get("original_quote") or ""),
            "scope": str(r.get("claim_scope") or ""),
        })
    return rows


def pick_section(text: str, secs: list[dict]) -> str:
    """从 location / source_span 里认节号；认不出再按 L 行号落节。"""
    hits = re.findall(r"c0?\d\.(s\d+)", text)
    if hits:
        counts = {}
        for h in hits:
            counts[h] = counts.get(h, 0) + 1
        best = max(counts, key=lambda k: (counts[k], -int(k[1:])))
        if any(s["id"] == best for s in secs):
            return best
    nums = [int(x) for x in re.findall(r"L(\d+)", text)]
    if nums and secs:
        ln = max(nums)
        for s in secs:
            if s["lo"] <= ln <= s["hi"]:
                return s["id"]
        # 落在最后一节之后：归到最后一节
        return secs[-1]["id"]
    return ""


def build() -> dict:
    docs = doc_registry()
    rel = json.loads(REL.read_text(encoding="utf-8")) if REL.exists() else {}
    rels = rel.get("relations") or []

    sections = {did: sections_of(did) for did in docs}
    nodes: list[dict] = []
    edges: list[dict] = []
    type_count: dict[str, int] = {}

    nodes.append({"id": "book:root", "kind": "root", "label": "世界设计史", "doc": "", "r": 9})
    for did, meta in docs.items():
        nodes.append({
            "id": f"ch:{did}", "kind": "chapter", "label": f"第{meta['no']}章 {meta['title']}",
            "doc": did, "r": 24,
        })
        edges.append({"s": "book:root", "t": f"ch:{did}", "k": "struct", "dist": 460})
        for s in sections.get(did) or []:
            nodes.append({
                "id": f"sec:{did}:{s['id']}", "kind": "section",
                "label": f"节 {meta['no']}.{int(s['id'][1:])} {s['title']}", "short": s["title"],
                "doc": did, "r": 7,
            })
            edges.append({"s": f"ch:{did}", "t": f"sec:{did}:{s['id']}", "k": "struct", "dist": 62})

    cards: list[dict] = []
    for p in K.iter_cards(UNITS):
        c = K.parse(p)
        fm = c.fm or {}
        ku_id = str(p.relative_to(UNITS).with_suffix("")).replace("\\", "/")
        doc = ""
        loc_parts = []
        for s in c.sources:
            did = str((s.get("evidence_ref") or {}).get("doc_id") or "").strip()
            doc = doc or did
            loc_parts.append(str(s.get("location") or ""))
            loc_parts.append(str((s.get("evidence_ref") or {}).get("source_span") or ""))
        sec = pick_section(" ".join(loc_parts), sections.get(doc) or [])
        rows = evidence_rows(ku_id)
        node = {
            "id": ku_id,
            "kind": "card",
            "label": short_label(str(fm.get("title") or c.slug)),
            "title": str(fm.get("title") or c.slug),
            "name_en": str(fm.get("name_en") or ""),
            "type": str(fm.get("type") or ""),
            "sub": str(fm.get("sub_type") or ""),
            "status": str(fm.get("evidence_status") or ""),
            "doc": doc,
            "sec": sec,
            "quotes": len(c.quotes()),
            "rows": len(rows),
            "fields": len({r["field"] for r in rows if r["field"]}),
            "path": f"04-knowledge/units/{ku_id}.md",
            "r": 5,
        }
        cards.append(node)
        type_count[node["type"]] = type_count.get(node["type"], 0) + 1
        parent = f"sec:{doc}:{sec}" if sec else f"ch:{doc}"
        edges.append({"s": parent, "t": ku_id, "k": "struct", "dist": 34})
        for r in rows:
            dust_id = f"ev:{r['id']}"
            nodes.append({
                "id": dust_id, "kind": "dust", "label": "", "doc": doc,
                "card": ku_id, "field": r["field"], "span": r["span"],
                "quote": r["quote"][:120], "r": 1.15,
            })
            edges.append({"s": ku_id, "t": dust_id, "k": "dust", "dist": 32})

    card_ids = {c["id"] for c in cards}
    zh = predicate_zh()
    rel_edges = []
    for r in rels:
        s, t = str(r.get("subject") or ""), str(r.get("object") or "")
        if s in card_ids and t in card_ids:
            rel_edges.append({
                "s": s, "t": t, "k": "rel",
                "p": str(r.get("predicate") or ""),
                "gloss": str(r.get("gloss") or zh.get(str(r.get("predicate") or ""), "")
                             or r.get("predicate") or ""),
                "recip": bool(r.get("reciprocal") or r.get("recip")),
                "dist": 120,
            })
    edges.extend(rel_edges)
    nodes.extend(cards)

    # 派生导航边（纯展示，非事实关系）：章序承接 + 同节共现。
    # 只用于让各章在视觉上连通，不进 edges / stats.edges，不改任何卡、证据、关系数据。
    nav_edges = []
    chap_ids = [f"ch:{k}" for k in docs]
    for a, b in zip(chap_ids, chap_ids[1:]):
        nav_edges.append({"s": a, "t": b, "k": "seq"})
    by_sec: dict[tuple[str, str], list[str]] = {}
    for c in cards:
        by_sec.setdefault((c["doc"], c["sec"]), []).append(c["id"])
    for key, mem in by_sec.items():
        if len(mem) > 1:
            mem = sorted(mem)
            for a, b in zip(mem, mem[1:]):
                nav_edges.append({"s": a, "t": b, "k": "co"})

    data = {
        "title": "世界设计史 · 力导图",
        "sub": f"第 1–{len(docs)} 章",
        "nodes": nodes,
        "edges": edges,
        "nav": nav_edges,
        "types": [
            {"id": k, "label": TYPE_LABEL.get(k, k), "color": TYPE_COLOR.get(k, "#9fb0cd"),
             "count": type_count.get(k, 0)}
            for k in TYPE_LABEL if type_count.get(k, 0)
        ],
        "stats": {
            "cards": len(cards),
            "sections": sum(len(v) for v in sections.values()),
            "dust": sum(1 for n in nodes if n["kind"] == "dust"),
            "edges": len(rel_edges),
            "nav": len(nav_edges),
            "nav_seq": sum(1 for e in nav_edges if e["k"] == "seq"),
            "nav_co": sum(1 for e in nav_edges if e["k"] == "co"),
            "quotes": sum(c["quotes"] for c in cards),
        },
        "chapters": [{"id": f"ch:{k}", "label": f"第{v['no']}章 {v['title']}",
                      "count": sum(1 for c in cards if c["doc"] == k)} for k, v in docs.items()],
    }
    return data


HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<style>
  :root{
    --bg0:#04060d; --bg1:#0a1020;
    --ink:#e9eefb; --ink2:#9baccb; --ink3:#5f7091;
    --gold:#ffce8a; --line:#1c2a44;
    --panel:rgba(11,17,31,.82); --panel2:rgba(255,255,255,.05);
  }
  *{box-sizing:border-box}
  html,body{height:100%;margin:0;background:var(--bg0);color:var(--ink);
    font:13px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC",
    "Hiragino Sans GB","Microsoft YaHei",sans-serif;overflow:hidden;
    -webkit-font-smoothing:antialiased}
  #cv{position:fixed;inset:0;width:100%;height:100%;display:block;cursor:grab}
  #cv.dragging{cursor:grabbing}
  header{position:fixed;left:0;right:0;top:0;z-index:5;padding:18px 22px 10px;
    display:flex;justify-content:space-between;align-items:flex-start;gap:20px;
    pointer-events:none;background:linear-gradient(180deg,rgba(4,6,13,.86),rgba(4,6,13,0))}
  header>*{pointer-events:auto}
  h1{margin:0;font-size:18px;font-weight:600;letter-spacing:.16em;
    background:linear-gradient(92deg,#fff6e6 0%,#ffd9a0 38%,#9fc4ff 100%);
    -webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
  h1 span{color:var(--ink3);font-weight:400;letter-spacing:.06em;font-size:12px;margin-left:10px;
    -webkit-text-fill-color:var(--ink3)}
  .sub{margin-top:5px;font-size:11.5px;color:var(--ink3);letter-spacing:.04em}
  .sub b{color:var(--ink2);font-weight:600}
  .views{display:inline-flex;align-items:center;padding:2px;border-radius:15px;
    border:1px solid #22314c;background:rgba(10,16,30,.8)}
  .vw{display:block;height:26px;line-height:26px;padding:0 11px;border-radius:13px;
    font-size:11.5px;color:var(--ink3);text-decoration:none;white-space:nowrap;
    transition:color .15s,background .15s}
  .vw:hover{color:#fff}
  .vw.on{color:#fff;background:rgba(120,158,214,.20);cursor:default;
    box-shadow:inset 0 0 0 1px rgba(150,190,245,.45)}
  .tools{display:flex;gap:8px;align-items:center}
  .tools input{width:168px;height:30px;border-radius:15px;border:1px solid #22314c;
    background:rgba(10,16,30,.8);color:var(--ink);padding:0 13px;font:12px/1 inherit;outline:none}
  .tools input:focus{border-color:#3a5b8c;box-shadow:0 0 0 3px rgba(58,91,140,.18)}
  .tools button{height:30px;padding:0 12px;border-radius:15px;border:1px solid #22314c;
    background:rgba(10,16,30,.8);color:var(--ink2);font:12px/1 inherit;cursor:pointer;
    transition:.15s}
  .tools button:hover{color:#fff;border-color:#3a5b8c}
  #chips{position:fixed;left:22px;top:84px;z-index:4;display:flex;flex-wrap:wrap;
    gap:7px;max-width:calc(100% - 380px)}
  .chip{display:inline-flex;align-items:center;gap:6px;height:25px;padding:0 10px;
    border-radius:13px;border:1px solid #1d2a42;background:rgba(9,14,26,.72);
    color:var(--ink2);font-size:11.5px;cursor:pointer;user-select:none;
    backdrop-filter:blur(6px);transition:.15s}
  .chip i{width:7px;height:7px;border-radius:50%;background:var(--c);display:block}
  .chip em{font-style:normal;color:var(--ink3);font-size:10.5px}
  .chip:hover{border-color:#33507c;color:#fff}
  .chip.off{opacity:.35}
  .chip.tog{color:var(--ink3)}
  .chip.tog.on{color:var(--gold);border-color:#4a3a22;background:rgba(60,44,16,.35)}
  #legend{position:fixed;left:22px;bottom:22px;z-index:4;color:var(--ink3);
    font-size:11px;line-height:1.75;pointer-events:none}
  #legend .hd{color:#7d8dab;font-size:10px;letter-spacing:.16em;margin-bottom:3px}
  #legend .row{display:flex;align-items:center;gap:7px}
  #legend .row em{font-style:normal;color:#54678a;font-size:10px;margin-left:auto;padding-left:12px}
  #legend .k{width:16px;height:2px;border-radius:1px;display:block;background:#2b4a7a}
  #legend .k.gold{background:var(--gold);height:1.5px}
  #legend .k.dust{background:rgba(150,180,230,.5);height:1px}
  #legend .k.navseq{background:#57d6c4;height:1.5px}
  #legend .k.navco{background:#8b7fd4;height:1px}
  #legend .dot{width:6px;height:6px;border-radius:50%;background:#7aa7ff;display:block}
  /* 层级标记：根空心环、章金环、节蓝环、卡实心、证据细点 */
  #legend .lv{width:10px;height:10px;border-radius:50%;display:block;flex:none;position:relative}
  #legend .lv.root{border:1px solid rgba(200,215,245,.6);background:transparent}
  #legend .lv.ch{border:1.3px solid rgba(255,218,160,.85);background:rgba(255,226,180,.14)}
  #legend .lv.sec{border:1px solid rgba(150,190,240,.75);background:rgba(150,190,240,.35)}
  #legend .lv.card{background:#7aa7ff;border:1px solid rgba(220,235,255,.65)}
  #legend .lv.dust{width:5px;height:5px;margin:2.5px;background:rgba(150,180,230,.6)}
  #hint{position:fixed;right:330px;bottom:22px;z-index:4;color:#46587a;font-size:11px;
    letter-spacing:.03em;text-align:right;pointer-events:none}
  aside{position:fixed;right:18px;top:84px;bottom:18px;width:292px;z-index:6;
    background:var(--panel);border:1px solid rgba(90,130,190,.16);border-radius:16px;
    backdrop-filter:blur(14px);box-shadow:0 18px 60px rgba(0,0,0,.45);
    padding:16px 16px 14px;overflow:auto;scrollbar-width:thin}
  aside::-webkit-scrollbar{width:5px}
  aside::-webkit-scrollbar-thumb{background:#22314c;border-radius:3px}
  .ov h2{margin:0 0 2px;font-size:13px;font-weight:600;letter-spacing:.08em}
  .ov .cap{color:var(--ink3);font-size:11px;margin-bottom:14px}
  .grid{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:14px}
  .stat{background:var(--panel2);border-radius:10px;padding:9px 10px}
  .stat b{display:block;font-size:17px;font-weight:600;letter-spacing:.02em;
    font-variant-numeric:tabular-nums;
    background:linear-gradient(180deg,#f4f8ff,#a9c4ee);
    -webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
  .stat span{color:var(--ink3);font-size:10.5px}
  .note{color:#7d8dab;font-size:11px;line-height:1.75;border-top:1px solid #1a273d;
    padding-top:12px;margin-top:2px}
  .note b{color:#a9b9d6;font-weight:600}
  .note .gold{color:var(--gold)}
  .sec{margin:16px 0 8px;color:var(--ink3);font-size:10.5px;letter-spacing:.14em}
  .pitem{display:flex;align-items:center;gap:8px;padding:6px 0;color:var(--ink2);
    font-size:12px;border-bottom:1px solid rgba(255,255,255,.04)}
  .pitem i{width:7px;height:7px;border-radius:50%;flex:none}
  .pitem em{margin-left:auto;font-style:normal;color:var(--ink3);font-size:10.5px}
  .ttl{margin:2px 0 4px;font-size:16px;font-weight:600;line-height:1.45}
  .en{color:var(--ink3);font-size:11px;margin-bottom:10px}
  .badge{display:inline-flex;align-items:center;gap:6px;height:21px;padding:0 9px;
    border-radius:11px;background:rgba(255,255,255,.06);font-size:10.5px;color:var(--ink2)}
  .badge i{width:6px;height:6px;border-radius:50%}
  .kv{display:flex;justify-content:space-between;gap:10px;padding:5px 0;
    border-bottom:1px solid rgba(255,255,255,.045);font-size:11.5px}
  .kv span{color:var(--ink3)}
  .kv b{font-weight:500;color:var(--ink2);text-align:right}
  .rel{display:block;padding:7px 0;border-bottom:1px solid rgba(255,255,255,.045);
    color:var(--ink2);font-size:11.5px;cursor:pointer;line-height:1.5}
  .rel:hover{color:#fff}
  .rel b{color:var(--gold);font-weight:500}
  .rel .arrow{color:var(--ink3);font-size:10px;margin:0 4px}
  .ev{padding:7px 0;border-bottom:1px solid rgba(255,255,255,.04);font-size:11px;
    color:#8fa0bf;line-height:1.55}
  .ev b{display:block;color:#b9c7e0;font-weight:500;font-size:10.5px;margin-bottom:2px}
  .ev span{color:#5f7091;font-size:10px}
  .path{margin-top:12px;font-size:10px;color:#4d5f7e;word-break:break-all;
    display:flex;gap:8px;align-items:flex-start}
  .path button{flex:none;border:1px solid #24344f;background:transparent;color:#7d8dab;
    border-radius:6px;font-size:10px;padding:2px 6px;cursor:pointer}
  .empty{color:var(--ink3);font-size:11px;padding:6px 0}
  #tip{position:fixed;z-index:9;pointer-events:none;opacity:0;transition:opacity .12s;
    background:rgba(8,12,22,.94);border:1px solid #26374f;border-radius:8px;
    padding:6px 9px;font-size:11.5px;color:#dbe6f8;transform:translate(12px,-50%);
    box-shadow:0 8px 24px rgba(0,0,0,.5);white-space:nowrap}
  #tip i{display:inline-block;width:6px;height:6px;border-radius:50%;margin-right:6px}
  @media (max-width:1080px){
    aside{display:none} #hint{right:22px} #chips{max-width:calc(100% - 44px)}
  }
</style>
</head>
<body>
<canvas id="cv"></canvas>

<header>
  <div>
    <h1>__TITLE__<span>__SUB__</span></h1>
    <div class="sub" id="sub"></div>
  </div>
  <div class="tools">
    <nav class="views" id="views">
      <a class="vw" data-view="map" href="kg-map.html">结构图</a>
      <a class="vw on" data-view="nebula" href="kg-nebula.html">力导图</a>
    </nav>
    <input id="q" placeholder="搜索卡片 / 按 Enter" autocomplete="off">
    <button id="fit">重置视角</button>
    <button id="reheat">重新排布</button>
  </div>
</header>

<div id="chips"></div>

<div id="legend">
  <div class="hd">层级 · 世界设计史 → 章 → 节 → 卡 → 证据行</div>
  <div class="row"><span class="lv root"></span>世界设计史（根）<em>1</em></div>
  <div class="row"><span class="lv ch"></span>章<em>__CH__</em></div>
  <div class="row"><span class="lv sec"></span>节<em>__SEC__</em></div>
  <div class="row"><span class="lv card"></span>知识卡（大小 = 引文数）<em>__CARD__</em></div>
  <div class="row"><span class="lv dust"></span>证据行<em>__DUST__</em></div>
  <div class="hd" style="margin-top:6px">线</div>
  <div class="row"><span class="k gold"></span>关系边 · 两端建卡的事实<em>__EDGE__</em></div>
  <div class="row"><span class="k"></span>归属边 · 书→章→节→卡，逐级变淡</div>
  <div class="hd" style="margin-top:6px;color:#7d6fc0">派生导航 · 非事实关系</div>
  <div class="row"><span class="k navseq"></span>章序承接 · 逐章相连<em>__NAVSEQ__</em></div>
  <div class="row"><span class="k navco"></span>同节共现 · 默认隐藏<em>__NAVCO__</em></div>
  <div class="row"><span class="k dust"></span>证据行 · 默认隐藏，点选可见</div>
</div>

<div id="hint">拖动节点固定 · 滚轮缩放 · 空白处拖动平移 · 双击节点聚焦</div>

<aside id="panel"></aside>
<div id="tip"></div>

<script>
const DATA = __DATA__;
const TYPE = {};
DATA.types.forEach(t => TYPE[t.id] = t);

const cv = document.getElementById('cv');
const ctx = cv.getContext('2d');
const panel = document.getElementById('panel');
const tip = document.getElementById('tip');

let W = 0, H = 0, DPR = 1;
let bg = document.createElement('canvas');
let view = {cx: 0, cy: 0, k: 1};
let hover = null, selected = null, dragging = null, panning = null;
let userGesture = false;   // 用户一动视口，就不再自动跟焦
let typeOn = new Set(DATA.types.map(t => t.id));
// 默认只显示层级骨架 + 事实关系 + 章序承接；同节共现与证据尘埃噪声大，按需开。
let show = {rel: true, seq: true, co: false, struct: true, dust: false, labels: true};
let matches = new Set();
let time0 = performance.now();

/* ---------- 随机（固定种子，保证每次打开形态一致） ---------- */
function mulberry32(a){
  return function(){
    a |= 0; a = a + 0x6D2B79F5 | 0;
    let t = Math.imul(a ^ a >>> 15, 1 | a);
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
}
const rnd = mulberry32(20261204);

/* ---------- 建节点 ---------- */
const nodes = [], byId = new Map();
for(const d of DATA.nodes){
  let r = d.r || 4;
  if(d.kind === 'card') r = 3.6 + Math.sqrt(d.quotes || 1) * 1.15;
  const n = {
    id: d.id, kind: d.kind, label: d.label || '', title: d.title || d.label || '',
    type: d.type || '', sub: d.sub || '', status: d.status || '',
    doc: d.doc || '', sec: d.sec || '', quotes: d.quotes || 0,
    rows: d.rows || 0, fields: d.fields || 0, path: d.path || '',
    name_en: d.name_en || '', card: d.card || '', field: d.field || '',
    span: d.span || '', quote: d.quote || '',
    r, x: 0, y: 0, ax: 0, ay: 0, vx: 0, vy: 0, fx: null, fy: null,
    vis: true, phase: rnd() * Math.PI * 2,
    secKey: d.kind === 'section' ? d.id.split(':').pop() : ''
  };
  nodes.push(n); byId.set(n.id, n);
}
const cards = nodes.filter(n => n.kind === 'card');
const links = [];
for(const e of DATA.edges){
  const s = byId.get(e.s), t = byId.get(e.t);
  if(!s || !t) continue;
  links.push({s, t, k: e.k, p: e.p || '', gloss: e.gloss || '', recip: !!e.recip,
              dist: e.dist || 80, on: true});
}
/* 派生导航边单独成表：不进 links（物理与关系统计都只认 links），只叠加绘制 */
const navLinks = [];
for(const e of (DATA.nav || [])){
  const s = byId.get(e.s), t = byId.get(e.t);
  if(s && t) navLinks.push({s, t, k: e.k});
}
const secCount = new Map();
for(const n of cards){
  const k = (n.doc || '') + '|' + (n.sec || '');
  secCount.set(k, (secCount.get(k) || 0) + 1);
}
const adj = new Map();
nodes.forEach(n => adj.set(n.id, new Set()));
for(const e of links) if(e.k === 'rel'){ adj.get(e.s.id).add(e.t.id); adj.get(e.t.id).add(e.s.id); }

/* 质量：章最重、节次之，尘埃最轻 */
const MASS = {root: 12, chapter: 7, section: 2.2, card: 1, dust: 0.22};
const CHARGE = {root: 6, chapter: 3, section: 0.9, card: 0.42, dust: 0.05};

/* ---------- 初始布局：书在中心 → 19 章成环 → 每章节／卡成簇（花瓣式） ----------
   旧的星云盘把章全挤在半径 46 的小圈，节随机撒满整盘，看不出任何层级。
   现在章按章号均匀落在环上，节与卡只在本章的花瓣内展开：一眼能看出谁属于哪章。 */
const R_CH = 460;                       // 章环半径
(function seed(){
  const root = byId.get('book:root');
  if(root){ root.x = root.ax = 0; root.y = root.ay = 0; }
  const chapters = nodes.filter(n => n.kind === 'chapter');
  const chAng = new Map();
  chapters.forEach((c, i) => {
    const a = -Math.PI / 2 + i / chapters.length * Math.PI * 2;  // 从正上方起顺时针按章号排
    chAng.set(c.id, a);
    c.ax = Math.cos(a) * R_CH; c.ay = Math.sin(a) * R_CH;
    c.x = c.ax; c.y = c.ay;
  });
  // 节：在本章方向的一小片扇区里，用黄金角螺旋铺成紧凑星团（节最多的一章有 72 节）
  const secsByDoc = new Map();
  for(const s of nodes) if(s.kind === 'section'){
    const arr = secsByDoc.get(s.doc) || []; arr.push(s); secsByDoc.set(s.doc, arr);
  }
  for(const [doc, arr] of secsByDoc){
    const a0 = chAng.get('ch:' + doc) || 0;
    const cx = Math.cos(a0) * R_CH, cy = Math.sin(a0) * R_CH;
    arr.forEach((s, j) => {
      const t = (j + 0.5) / arr.length;
      const rad = 30 + Math.sqrt(t) * 58;
      const a = a0 + j * 2.399963;               // 黄金角，避免节连成一条线
      s.ax = cx + Math.cos(a) * rad; s.ay = cy + Math.sin(a) * rad;
      s.x = s.ax; s.y = s.ay;
    });
  }
  // 卡：围绕所属节展开
  for(const c of cards){
    const p = byId.get(c.sec ? 'sec:' + c.doc + ':' + c.sec : 'ch:' + c.doc);
    const a = rnd() * Math.PI * 2, rad = 12 + rnd() * 34;
    c.ax = (p ? p.ax : 0) + Math.cos(a) * rad;
    c.ay = (p ? p.ay : 0) + Math.sin(a) * rad;
    c.x = c.ax + (rnd() - 0.5) * 8; c.y = c.ay + (rnd() - 0.5) * 8;
  }
  // 证据行：围绕所属卡，默认隐藏，只在开关打开时显示
  for(const n of nodes){
    if(n.kind !== 'dust') continue;
    const p = byId.get(n.card);
    const a = rnd() * Math.PI * 2, rad = 5 + rnd() * 16;
    n.ax = (p ? p.ax : 0) + Math.cos(a) * rad;
    n.ay = (p ? p.ay : 0) + Math.sin(a) * rad;
    n.x = n.ax; n.y = n.ay;
  }
})();

/* ---------- 力模拟 ---------- */
const sim = {alpha: 1, decay: 0.0085, running: true};
const CELL = 62;

function neighborsOf(n){
  if(!n) return new Set();
  const s = new Set([n.id]);
  for(const e of links) if(e.k === 'rel'){
    if(e.s === n) s.add(e.t.id);
    if(e.t === n) s.add(e.s.id);
  }
  return s;
}
let focusSet = null;

function step(){
  const a = sim.alpha;
  // 1) 斥力：网格近似（只算 3×3 邻格，节点间距远大于格子时作用可忽略）
  const grid = new Map();
  for(const n of nodes){
    if(!n.vis) continue;
    const key = Math.floor(n.x / CELL) + ',' + Math.floor(n.y / CELL);
    let arr = grid.get(key); if(!arr){ arr = []; grid.set(key, arr); }
    arr.push(n);
  }
  for(const n of nodes){
    if(!n.vis) continue;
    const gx = Math.floor(n.x / CELL), gy = Math.floor(n.y / CELL);
    for(let ix = -1; ix <= 1; ix++) for(let iy = -1; iy <= 1; iy++){
      const arr = grid.get((gx + ix) + ',' + (gy + iy));
      if(!arr) continue;
      for(const m of arr){
        if(m === n) continue;
        let dx = m.x - n.x, dy = m.y - n.y;
        let d2 = dx * dx + dy * dy;
        if(d2 > 300 * 300) continue;
        if(d2 < 4) { dx = (rnd() - .5); dy = (rnd() - .5); d2 = 4; }
        const d = Math.sqrt(d2);
        const q = CHARGE[n.kind] * CHARGE[m.kind];
        const f = Math.min(2.6, 4200 * q / Math.max(d2, 30)) * a;
        n.vx -= dx / d * f; n.vy -= dy / d * f;
      }
    }
  }
  // 2) 弹簧
  for(const e of links){
    if(!e.on || !e.s.vis || !e.t.vis) continue;
    const s = e.s, t = e.t;
    let dx = t.x - s.x, dy = t.y - s.y;
    let d = Math.sqrt(dx * dx + dy * dy) || 0.001;
    const stiff = e.k === 'rel' ? 0.010 : (e.k === 'dust' ? 0.045 : 0.030);
    const f = (d - e.dist) / d * stiff * a;
    const ms = MASS[s.kind], mt = MASS[t.kind], tot = ms + mt;
    s.vx += dx * f * (mt / tot); s.vy += dy * f * (mt / tot);
    t.vx -= dx * f * (ms / tot); t.vy -= dy * f * (ms / tot);
  }
  // 3) 锚点：让节点留在旋臂上，但允许拖动与关系边拉扯
  for(const n of nodes){
    if(!n.vis) continue;
    // 章／节锚点加强，才能让花瓣结构在斥力下不被冲散；尘埃最松，随卡走。
    const g = n.kind === 'root' ? 0.22 : n.kind === 'chapter' ? 0.42 :
              n.kind === 'section' ? 0.13 : n.kind === 'card' ? 0.080 : 0.080;
    n.vx += (n.ax - n.x) * g * a;
    n.vy += (n.ay - n.y) * g * a;
  }
  // 4) 积分 + 碰撞（只对实体节点）
  for(const n of nodes){
    if(!n.vis) continue;
    if(n.fx !== null){ n.x = n.fx; n.y = n.fy; n.vx = n.vy = 0; continue; }
    n.vx *= 0.86; n.vy *= 0.86;
    n.x += n.vx; n.y += n.vy;
  }
  const solid = nodes.filter(n => n.vis && n.kind !== 'dust');
  for(let i = 0; i < solid.length; i++){
    const p = solid[i];
    for(let j = i + 1; j < solid.length; j++){
      const q = solid[j];
      let dx = q.x - p.x, dy = q.y - p.y;
      const min = p.r + q.r + (p.kind === 'section' || q.kind === 'section' ? 12 : 5);
      let d2 = dx * dx + dy * dy;
      if(d2 > min * min || d2 === 0) continue;
      const d = Math.sqrt(d2), push = (min - d) / d * 0.5;
      dx *= push; dy *= push;
      if(p.fx === null){ p.x -= dx; p.y -= dy; }
      if(q.fx === null){ q.x += dx; q.y += dy; }
    }
  }
}

function reheat(v = 0.55){
  sim.alpha = Math.max(sim.alpha, v);
  sim.running = true;
}
// 章环半径大、节点多，预热要足够长才能让花瓣收敛；每步只算 3×3 邻格斥力，开销可控。
for(let i = 0; i < 420; i++){ step(); sim.alpha *= 0.991; }
sim.alpha = 0; sim.running = false;

/* ---------- 视口 ---------- */
function resize(){
  DPR = Math.min(2, window.devicePixelRatio || 1);
  W = window.innerWidth; H = window.innerHeight;
  cv.width = W * DPR; cv.height = H * DPR;
  bg.width = W * DPR; bg.height = H * DPR;
  ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
  paintBg();
  if(!resize._done){ fit(); resize._done = true; }
}
function paintBg(){
  const b = bg.getContext('2d');
  b.setTransform(DPR, 0, 0, DPR, 0, 0);
  b.clearRect(0, 0, W, H);
  const g = b.createLinearGradient(0, 0, W * .35, H);
  g.addColorStop(0, '#070a16'); g.addColorStop(.5, '#0a0f20'); g.addColorStop(1, '#04060f');
  b.fillStyle = g; b.fillRect(0, 0, W, H);
  const clouds = [
    [W * .5,  H * .5,  Math.max(W, H) * .56, 'rgba(80,112,212,.13)'],
    [W * .32, H * .38, Math.max(W, H) * .34, 'rgba(126,86,196,.075)'],
    [W * .70, H * .64, Math.max(W, H) * .36, 'rgba(40,150,170,.055)'],
    [W * .5,  H * .5,  Math.max(W, H) * .26, 'rgba(255,206,138,.05)']
  ];
  for(const [x, y, r, c] of clouds){
    const rg = b.createRadialGradient(x, y, 0, x, y, r);
    rg.addColorStop(0, c); rg.addColorStop(1, 'rgba(0,0,0,0)');
    b.fillStyle = rg; b.fillRect(0, 0, W, H);
  }
  const r2 = mulberry32(7717);
  for(let i = 0; i < 1000; i++){
    const x = r2() * W, y = r2() * H;
    const s = r2() < .96 ? 0.35 + r2() * 0.5 : 0.9 + r2() * 0.7;
    const al = 0.05 + r2() * 0.26;
    b.fillStyle = 'rgba(198,220,255,' + al.toFixed(3) + ')';
    b.beginPath(); b.arc(x, y, s, 0, 6.2832); b.fill();
  }
  // 少量带光芒的亮星，给深空一点焦点
  for(let i = 0; i < 14; i++){
    const x = r2() * W, y = r2() * H, s = 1.0 + r2() * 0.9;
    const rg = b.createRadialGradient(x, y, 0, x, y, s * 5);
    rg.addColorStop(0, 'rgba(220,235,255,.5)'); rg.addColorStop(1, 'rgba(220,235,255,0)');
    b.fillStyle = rg; b.beginPath(); b.arc(x, y, s * 5, 0, 6.2832); b.fill();
    b.strokeStyle = 'rgba(220,235,255,.26)'; b.lineWidth = 0.6;
    b.beginPath(); b.moveTo(x - s * 3, y); b.lineTo(x + s * 3, y);
    b.moveTo(x, y - s * 3); b.lineTo(x, y + s * 3); b.stroke();
  }
}
function fit(animate){
  const pts = nodes.filter(n => n.vis && n.kind !== 'dust');
  if(!pts.length) return;
  let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
  for(const n of pts){
    x0 = Math.min(x0, n.x - n.r); x1 = Math.max(x1, n.x + n.r);
    y0 = Math.min(y0, n.y - n.r); y1 = Math.max(y1, n.y + n.r);
  }
  const pad = 76;
  const panelW = W > 1080 ? 330 : 0;
  const availW = Math.max(320, W - panelW - pad);
  const k = Math.min(availW / (x1 - x0), (H - pad * 2) / (y1 - y0));
  view.k = Math.max(0.26, Math.min(2.1, k));
  view.cx = (x0 + x1) / 2 + panelW / (2 * view.k);
  view.cy = (y0 + y1) / 2;
}
function toWorld(px, py){
  return {x: view.cx + (px - W / 2) / view.k, y: view.cy + (py - H / 2) / view.k};
}
function toScreen(x, y){
  return {x: (x - view.cx) * view.k + W / 2, y: (y - view.cy) * view.k + H / 2};
}

/* ---------- 命中 ---------- */
function hit(px, py){
  const w = toWorld(px, py);
  let best = null, bd = 1e9;
  for(const n of nodes){
    if(!n.vis || n.kind === 'dust') continue;
    const dx = w.x - n.x, dy = w.y - n.y;
    const d2 = dx * dx + dy * dy;
    const rr = Math.max(n.r + 8 / view.k, 12 / view.k);
    if(d2 < rr * rr && d2 < bd){ bd = d2; best = n; }
  }
  return best;
}

/* ---------- 绘制 ---------- */
const sprites = new Map();
function glow(color, R){
  const key = color + '|' + Math.round(R);
  if(sprites.has(key)) return sprites.get(key);
  const size = Math.ceil(R * 2);
  const c = document.createElement('canvas');
  c.width = c.height = size * DPR;
  const g = c.getContext('2d');
  g.scale(DPR, DPR);
  const rg = g.createRadialGradient(R, R, 0, R, R, R);
  rg.addColorStop(0, color);
  rg.addColorStop(0.18, color);
  rg.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = rg; g.beginPath(); g.arc(R, R, R, 0, 6.2832); g.fill();
  const obj = {c, R};
  sprites.set(key, obj);
  return obj;
}
function hexA(hex, a){
  const v = hex.replace('#', '');
  const n = parseInt(v.length === 3 ? v.split('').map(x => x + x).join('') : v, 16);
  return 'rgba(' + ((n >> 16) & 255) + ',' + ((n >> 8) & 255) + ',' + (n & 255) + ',' + a + ')';
}
function cardColor(n){
  const t = TYPE[n.type];
  return t ? t.color : '#8fa6c8';
}

function draw(){
  ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
  ctx.clearRect(0, 0, W, H);
  ctx.drawImage(bg, 0, 0, W, H);

  ctx.save();
  ctx.translate(W / 2, H / 2);
  ctx.scale(view.k, view.k);
  ctx.translate(-view.cx, -view.cy);

  const focus = focusSet;
  // 默认静态：只有点选节点后才点亮它和它的关系邻居。
  // hover 只出标签，不发光——免得光标扫过整张图到处闪。
  const lit = !!selected;
  const now = (performance.now() - time0) / 1000;

  // ---- 边 ----
  ctx.lineCap = 'round';
  for(const e of links){
    if(!e.on || !e.s.vis || !e.t.vis) continue;
    let alpha = 0, width = 0.8, dash = [];
    if(e.k === 'struct' && show.struct){
      // 归属边按层级分三档：根→章最亮，章→节虚线，节→卡最淡，逐级往下。
      const tier = e.s.kind + '>' + e.t.kind;
      if(tier === 'root>chapter'){ alpha = 0.44; width = 1.3; }
      else if(tier === 'chapter>section'){ alpha = 0.30; width = 1.0; dash = [5 / view.k, 4 / view.k]; }
      else { alpha = 0.18; width = 0.75; }
    }
    if(e.k === 'dust' && show.dust){
      alpha = 0.09; width = 0.45; dash = [2 / view.k, 3 / view.k];
    }
    if(e.k === 'rel' && show.rel){ alpha = 0.5; width = 1.15; }
    if(!alpha) continue;
    if(focus) alpha = (focus.has(e.s.id) || focus.has(e.t.id)) ? Math.min(1, alpha * 2.4) : alpha * 0.18;
    ctx.beginPath();
    ctx.moveTo(e.s.x, e.s.y);
    ctx.lineTo(e.t.x, e.t.y);
    if(e.k === 'rel'){
      // 柔光底衬：让事实关系在一片冷色归属线里更醒目，但仍保持克制。
      ctx.strokeStyle = 'rgba(255,190,110,' + (alpha * 0.14).toFixed(3) + ')';
      ctx.lineWidth = (width + 3.2) / view.k;
      ctx.setLineDash([]);
      ctx.stroke();
      ctx.strokeStyle = 'rgba(255,206,138,' + alpha.toFixed(3) + ')';
      ctx.lineWidth = width / view.k;
      if(e.recip) dash = [4 / view.k, 3 / view.k];
      ctx.setLineDash(dash);
      ctx.stroke();
      ctx.setLineDash([]);
    } else {
      if(e.k === 'dust'){
        ctx.strokeStyle = 'rgba(140,175,230,' + alpha.toFixed(3) + ')';
      } else if(e.t.kind === 'card'){
        ctx.strokeStyle = hexA(cardColor(e.t), alpha * 0.9);
      } else if(e.s.kind === 'root'){
        ctx.strokeStyle = 'rgba(200,215,245,' + alpha.toFixed(3) + ')';
      } else {
        ctx.strokeStyle = 'rgba(90,135,205,' + alpha.toFixed(3) + ')';
      }
      ctx.lineWidth = width / view.k;
      ctx.setLineDash(dash);
      ctx.stroke();
      ctx.setLineDash([]);
    }
  }

  // ---- 派生导航边（非事实）：章序承接 / 同节共现，只叠加绘制，不参与物理 ----
  for(const e of navLinks){
    if(!e.s.vis || !e.t.vis) continue;
    const seq = e.k === 'seq';
    if(seq ? !show.seq : !show.co) continue;
    let a = seq ? 0.5 : 0.2;
    if(focus) a = (focus.has(e.s.id) || focus.has(e.t.id)) ? Math.min(1, a * 2.2) : a * 0.16;
    ctx.beginPath();
    ctx.moveTo(e.s.x, e.s.y);
    ctx.lineTo(e.t.x, e.t.y);
    ctx.strokeStyle = seq
      ? 'rgba(87,214,196,' + a.toFixed(3) + ')'
      : 'rgba(139,127,212,' + a.toFixed(3) + ')';
    ctx.lineWidth = (seq ? 1.2 : 0.8) / view.k;
    ctx.setLineDash(seq ? [6 / view.k, 5 / view.k] : [2 / view.k, 3 / view.k]);
    ctx.stroke();
    ctx.setLineDash([]);
  }

  // ---- 尘埃 ----
  // 默认收起；开关打开则全显，否则点选后只让焦点卡的证据显形。
  if(show.dust || lit){
    ctx.globalCompositeOperation = (show.dust && lit) ? 'lighter' : 'source-over';
    for(const n of nodes){
      if(n.kind !== 'dust' || !n.vis) continue;
      const p = byId.get(n.card);
      const inFocus = lit && focus && p && focus.has(p.id);
      if(!show.dust && !inFocus) continue;
      const a = lit ? (inFocus ? 0.95 : 0.05) : 0.34;
      const sz = Math.max(0.9, 1.05 / view.k);
      const c = p ? cardColor(p) : '#9ebef0';
      if(inFocus){
        ctx.fillStyle = hexA(c, a * 0.22);
        ctx.beginPath(); ctx.arc(n.x, n.y, sz * 2.1, 0, 6.2832); ctx.fill();
      }
      ctx.fillStyle = hexA(c, a);
      ctx.beginPath(); ctx.arc(n.x, n.y, sz, 0, 6.2832); ctx.fill();
    }
    ctx.globalCompositeOperation = 'source-over';
  }

  // ---- 节 ----
  for(const n of nodes){
    if(n.kind !== 'section' || !n.vis) continue;
    const dim = focus && !focus.has(n.id);
    if(lit && !dim){
      const gas = glow('rgba(84,130,200,.22)', 168);
      ctx.globalCompositeOperation = 'lighter';
      ctx.globalAlpha = 0.07;
      ctx.drawImage(gas.c, n.x - gas.R, n.y - gas.R, gas.R * 2, gas.R * 2);
      ctx.globalCompositeOperation = 'source-over';
      const g = glow('rgba(96,140,205,.55)', 26);
      ctx.globalAlpha = 0.9;
      ctx.drawImage(g.c, n.x - g.R, n.y - g.R, g.R * 2, g.R * 2);
    }
    ctx.globalAlpha = 1;
    ctx.beginPath();
    ctx.arc(n.x, n.y, n.r, 0, 6.2832);
    ctx.fillStyle = (lit && dim) ? 'rgba(150,190,240,.28)' : 'rgba(150,190,240,.85)';
    ctx.fill();
    ctx.strokeStyle = (lit && dim) ? 'rgba(190,215,255,.22)' : 'rgba(190,215,255,.6)';
    ctx.lineWidth = 0.9 / view.k;
    ctx.stroke();
  }

  // ---- 全书根：静态中心恒星，弱光晕不随点选变化 ----
  for(const n of nodes){
    if(n.kind !== 'root' || !n.vis) continue;
    const halo = glow('rgba(180,205,255,.30)', 46);
    ctx.globalCompositeOperation = 'lighter';
    ctx.globalAlpha = 0.5;
    ctx.drawImage(halo.c, n.x - halo.R, n.y - halo.R, halo.R * 2, halo.R * 2);
    ctx.globalAlpha = 1;
    ctx.globalCompositeOperation = 'source-over';
    ctx.beginPath();
    ctx.arc(n.x, n.y, n.r, 0, 6.2832);
    ctx.strokeStyle = 'rgba(210,225,255,.5)';
    ctx.lineWidth = 0.9 / view.k;
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(n.x, n.y, 2.1, 0, 6.2832);
    ctx.fillStyle = 'rgba(235,244,255,.95)';
    ctx.fill();
  }

  // ---- 章 ----
  for(const n of nodes){
    if(n.kind !== 'chapter' || !n.vis) continue;
    const dim = focus && !focus.has(n.id);
    if(lit && !dim){
      const gas = glow('rgba(255,208,150,.18)', 230);
      ctx.globalCompositeOperation = 'lighter';
      ctx.globalAlpha = 0.06;
      ctx.drawImage(gas.c, n.x - gas.R, n.y - gas.R, gas.R * 2, gas.R * 2);
      const breathe = 1 + Math.sin(now * 0.5 + n.phase) * 0.08;
      const g = glow('rgba(255,214,150,.42)', 104);
      ctx.globalAlpha = 0.85 * breathe;
      ctx.drawImage(g.c, n.x - g.R * breathe, n.y - g.R * breathe, g.R * 2 * breathe, g.R * 2 * breathe);
      ctx.globalAlpha = 1;
      ctx.globalCompositeOperation = 'source-over';
    }
    // 静态微光：章是环上的恒星，未点选时也有一圈克制的暖色底光。
    if(!lit || dim){
      const halo = glow('rgba(255,205,140,.14)', 52);
      ctx.globalCompositeOperation = 'lighter';
      ctx.globalAlpha = dim ? 0.25 : 0.5;
      ctx.drawImage(halo.c, n.x - halo.R, n.y - halo.R, halo.R * 2, halo.R * 2);
      ctx.globalAlpha = 1;
      ctx.globalCompositeOperation = 'source-over';
    }
    ctx.beginPath();
    ctx.arc(n.x, n.y, n.r, 0, 6.2832);
    ctx.fillStyle = (lit && dim) ? 'rgba(255,226,180,.06)' : 'rgba(255,226,180,.14)';
    ctx.fill();
    ctx.strokeStyle = (lit && dim) ? 'rgba(255,218,160,.28)' : 'rgba(255,218,160,.7)';
    ctx.lineWidth = 1.3 / view.k;
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(n.x, n.y, 3.2, 0, 6.2832);
    ctx.fillStyle = (lit && dim) ? 'rgba(255,238,205,.35)' : 'rgba(255,238,205,.95)';
    ctx.fill();
  }

  // ---- 星云气：默认不画，点选后只给聚焦的卡加一层淡雾 ----
  if(lit){
    ctx.globalCompositeOperation = 'lighter';
    for(const n of nodes){
      if(n.kind !== 'card' || !n.vis || (focus && !focus.has(n.id))) continue;
      const c = cardColor(n);
      const haze = glow(hexA(c, 0.30), 82);
      ctx.globalAlpha = n.quotes >= 8 ? 0.14 : 0.095;
      ctx.drawImage(haze.c, n.x - haze.R, n.y - haze.R, haze.R * 2, haze.R * 2);
      ctx.globalAlpha = 1;
    }
    ctx.globalCompositeOperation = 'source-over';
  }

  // ---- 卡片 ----
  for(const n of nodes){
    if(n.kind !== 'card' || !n.vis) continue;
    const c = cardColor(n);
    const dim = focus && !focus.has(n.id);
    if(lit && !dim){
      const pulse = 1 + Math.sin(now * 0.7 + n.phase) * 0.10;
      const R = n.r * 3.4;
      const g = glow(hexA(c, 0.42), R);
      ctx.globalCompositeOperation = 'lighter';
      ctx.globalAlpha = 0.62 * pulse;
      ctx.drawImage(g.c, n.x - R, n.y - R, R * 2, R * 2);
      ctx.globalAlpha = 1;
      ctx.globalCompositeOperation = 'source-over';
    } else {
      // 静态微光：很小、很淡，只给静止画面层次感，不构成「发光」。
      const R = n.r * 2.3;
      const g = glow(hexA(c, 0.16), R);
      ctx.globalCompositeOperation = 'lighter';
      ctx.globalAlpha = dim ? 0.12 : 0.28;
      ctx.drawImage(g.c, n.x - R, n.y - R, R * 2, R * 2);
      ctx.globalAlpha = 1;
      ctx.globalCompositeOperation = 'source-over';
    }
    ctx.beginPath();
    ctx.arc(n.x, n.y, n.r, 0, 6.2832);
    ctx.fillStyle = dim ? hexA(c, 0.16) : c;
    ctx.fill();
    ctx.beginPath();
    ctx.arc(n.x, n.y, Math.max(1, n.r * 0.34), 0, 6.2832);
    ctx.fillStyle = 'rgba(255,255,255,' + (dim ? 0.15 : 0.75) + ')';
    ctx.fill();
  }

  // ---- 选中 / 搜索 / 钉住标记 ----
  for(const n of nodes){
    if(!n.vis) continue;
    if(n === selected || matches.has(n.id)){
      ctx.beginPath();
      ctx.arc(n.x, n.y, n.r + 7 / view.k, 0, 6.2832);
      ctx.strokeStyle = n === selected ? 'rgba(255,206,138,.9)' : 'rgba(255,255,255,.7)';
      ctx.lineWidth = 1.2 / view.k;
      ctx.stroke();
    }
    if(n.fx !== null && n.kind === 'card'){
      ctx.beginPath();
      ctx.arc(n.x, n.y, n.r + 3 / view.k, 0, 6.2832);
      ctx.strokeStyle = 'rgba(150,190,240,.5)';
      ctx.lineWidth = 0.9 / view.k;
      ctx.stroke();
    }
  }
  if(selected){
    const n = selected;
    const t = (performance.now() / 1000) % 6 / 6;
    ctx.beginPath();
    ctx.arc(n.x, n.y, n.r + 12 / view.k + t * 16 / view.k, 0, 6.2832);
    ctx.strokeStyle = 'rgba(255,206,138,' + (0.35 * (1 - t)) + ')';
    ctx.lineWidth = 1 / view.k;
    ctx.stroke();
  }

  ctx.restore();
  drawLabels();
}

/* ---------- 文字（屏幕坐标，避让已有标签） ---------- */
function textW(str, fs){
  let w = 0;
  for(const ch of str) w += ch.charCodeAt(0) >= 0x2E80 ? fs : fs * 0.55;
  return w;
}
function drawLabels(){
  if(!show.labels) return;
  const placed = [];
  const k = view.k;
  ctx.textBaseline = 'middle';
  ctx.shadowColor = 'rgba(0,0,0,.9)';
  ctx.shadowBlur = 4;
  const put = (n, text, fs, color, dx, dy, align) => {
    const p = toScreen(n.x, n.y);
    let x = p.x + dx, y = p.y + dy;
    const w = textW(text, fs);
    if(align === 'center') x -= w / 2;
    const rect = [x - 3, y - fs * 0.75, x + w + 3, y + fs * 0.75];
    if(n !== hover && n !== selected){
      for(const r of placed){
        if(rect[0] < r[2] && rect[2] > r[0] && rect[1] < r[3] && rect[3] > r[1]) return false;
      }
    }
    placed.push(rect);
    ctx.font = fs + 'px -apple-system,"PingFang SC","Microsoft YaHei",sans-serif';
    ctx.fillStyle = color;
    ctx.textAlign = align || 'left';
    ctx.fillText(text, x, y);
    ctx.textAlign = 'left';
    return true;
  };
  const faint = focusSet;
  for(const n of nodes){
    if(!n.vis) continue;
    if(n.kind === 'root'){
      put(n, n.label, 11.5, (faint && !faint.has(n.id)) ? 'rgba(200,215,245,.28)' : 'rgba(214,228,252,.8)',
          0, -n.r * k - 13, 'center');
    }
    if(n.kind === 'chapter'){
      put(n, n.label, 13, (faint && !faint.has(n.id)) ? 'rgba(255,226,180,.3)' : 'rgba(255,235,205,.95)', 0, n.r * k + 15, 'center');
    }
  }
  if(k > 0.78){
    for(const n of nodes){
      if(n.kind !== 'section' || !n.vis) continue;
      if(!secCount.get(n.doc + '|' + n.secKey)) continue;
      put(n, n.label, 10, (faint && !faint.has(n.id)) ? 'rgba(150,185,235,.2)' : 'rgba(158,196,244,.62)',
          n.r * k + 7, 0);
    }
  }
  const list = cards.filter(n => n.vis).slice().sort((a, b) => b.quotes - a.quotes);
  let budget = 24;
  for(const n of list){
    if(budget <= 0 && n !== hover && n !== selected) break;
    if(k <= 0.85 && n !== hover && n !== selected) continue;
    const dim = faint && !faint.has(n.id);
    const label = n.label.length > 14 ? n.label.slice(0, 13) + '…' : n.label;
    if(put(n, label, 10.5, dim ? 'rgba(220,232,250,.25)' : 'rgba(226,237,253,.88)', n.r * k + 6, 0)) budget--;
  }
  ctx.shadowBlur = 0;
}

/* ---------- 侧栏 ---------- */
function esc(s){ return String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c])); }

function overview(){
  const st = DATA.stats;
  panel.innerHTML =
    '<div class="ov">' +
      '<h2>力导图</h2>' +
      '<div class="cap">' + esc(DATA.sub) + ' · 力导布局</div>' +
      '<div class="grid">' +
        '<div class="stat"><b>' + st.cards + '</b><span>知识卡</span></div>' +
        '<div class="stat"><b>' + st.edges + '</b><span>关系边</span></div>' +
        '<div class="stat"><b>' + st.dust + '</b><span>证据行</span></div>' +
        '<div class="stat"><b>' + st.quotes + '</b><span>引文</span></div>' +
      '</div>' +
      '<div class="sec">类型</div>' +
      DATA.types.map(t => '<div class="pitem"><i style="background:' + t.color + '"></i>' +
        esc(t.label) + '<em>' + t.count + '</em></div>').join('') +
      '<div class="sec">读这张图</div>' +
      '<div class="note">' +
        '<b>读层级</b>：书在正中，19 章按章号排成一圈，每章的节与卡只在本章的花瓣里展开。<br>' +
        '归属边按 <b>书 → 章 → 节 → 卡</b> 逐级变淡，根→章最亮。<br>' +
        '<b class="gold">金线</b>是 __EDGE__ 条经裁决的关系事实，只有它们算「边」；' +
        '青色虚线把 19 章串成环，属派生导航、非事实。<br>' +
        '为保持画面清爽，__NAVCO__ 条同节共现线和 __DUST__ 行证据尘埃<b>默认隐藏</b>，' +
        '需要时用上方开关打开；点选卡片后它的证据会自动亮起。<br><br>' +
        '打开时全图静态、不发光；<b>点选节点后</b>，选中项与它的关系邻居才发光，' +
        '其余节点退到暗色。<br>' +
        '拖动一颗星会把它钉住；双击聚焦；点空白处恢复全景。' +
      '</div>' +
    '</div>';
}
function nodePanel(n){
  const t = TYPE[n.type] || {label: n.type, color: '#8fa6c8'};
  const secNode = n.sec ? byId.get('sec:' + n.doc + ':' + n.sec) : null;
  const chNode = byId.get('ch:' + n.doc);
  const rels = links.filter(e => e.k === 'rel' && (e.s === n || e.t === n));
  const evs = nodes.filter(x => x.kind === 'dust' && x.card === n.id).slice(0, 6);
  const ttl = n.title || n.label;
  let h = '<div>';
  h += '<div class="badge"><i style="background:' + t.color + '"></i>' + esc(t.label) +
       (n.sub ? ' · ' + esc(n.sub) : '') + '</div>';
  h += '<div class="ttl">' + esc(ttl) + '</div>';
  if(n.name_en) h += '<div class="en">' + esc(n.name_en) + '</div>';
  h += '<div class="kv"><span>章节</span><b>' + esc(chNode ? chNode.label : '—') + '</b></div>';
  h += '<div class="kv"><span>小节</span><b>' + esc(secNode ? secNode.label : '—') + '</b></div>';
  h += '<div class="kv"><span>引文 / 证据行</span><b>' + n.quotes + ' / ' + n.rows + '</b></div>';
  h += '<div class="kv"><span>证据状态</span><b>' + esc(n.status || '—') + '</b></div>';

  h += '<div class="sec">关系（' + rels.length + '）</div>';
  if(!rels.length){
    h += '<div class="empty">本章未记可与既有知识元相接的关系</div>';
  } else {
    for(const e of rels){
      const other = e.s === n ? e.t : e.s;
      const arrow = e.s === n ? '→' : '←';
      h += '<a class="rel" data-go="' + esc(other.id) + '">' +
           '<b>' + esc(e.gloss || e.p) + '</b><span class="arrow">' + arrow + '</span>' +
           esc(other.label.length > 16 ? other.label.slice(0, 15) + '…' : other.label) + '</a>';
    }
  }
  h += '<div class="sec">证据行（' + n.rows + '）</div>';
  if(!evs.length){
    h += '<div class="empty">无证据行</div>';
  } else {
    for(const d of evs){
      h += '<div class="ev"><b>' + esc(d.field || '未分字段') + '</b>' + esc(d.quote) +
           '<span> ' + esc(d.span) + '</span></div>';
    }
    if(n.rows > evs.length) h += '<div class="empty">另有 ' + (n.rows - evs.length) + ' 行，见证据表</div>';
  }
  h += '<div class="path">' + esc(n.path) + '<button id="cp">复制路径</button></div>';
  h += '</div>';
  panel.innerHTML = h;
  const cp = document.getElementById('cp');
  if(cp) cp.onclick = () => {
    navigator.clipboard && navigator.clipboard.writeText(n.path);
    cp.textContent = '已复制';
  };
  panel.querySelectorAll('[data-go]').forEach(el => {
    el.onclick = () => {
      const t2 = byId.get(el.getAttribute('data-go'));
      if(t2){ reveal(t2); selected = t2; focusSet = neighborsOf(t2); nodePanel(t2); }
    };
  });
}

/* ---------- 控件 ---------- */
const chipsEl = document.getElementById('chips');
function buildChips(){
  const parts = [];
  parts.push('<div class="chip" data-all="1">全部</div>');
  for(const t of DATA.types){
    parts.push('<div class="chip" data-type="' + t.id + '"><i style="--c:' + t.color +
      ';background:' + t.color + '"></i>' + esc(t.label) + '<em>' + t.count + '</em></div>');
  }
  const toggles = [
    ['rel', '关系边'], ['seq', '章序承接'], ['co', '同节共现'],
    ['struct', '归属边'], ['dust', '证据尘埃'], ['labels', '标签']
  ];
  for(const [k, label] of toggles){
    parts.push('<div class="chip tog' + (show[k] ? ' on' : '') +
      '" data-tog="' + k + '">' + label + '</div>');
  }
  chipsEl.innerHTML = parts.join('');
  chipsEl.querySelectorAll('[data-type]').forEach(el => {
    el.onclick = () => {
      const id = el.getAttribute('data-type');
      if(typeOn.has(id)){ typeOn.delete(id); el.classList.add('off'); }
      else { typeOn.add(id); el.classList.remove('off'); }
      applyFilter();
    };
  });
  chipsEl.querySelector('[data-all]').onclick = () => {
    typeOn = new Set(DATA.types.map(t => t.id));
    chipsEl.querySelectorAll('[data-type]').forEach(el => el.classList.remove('off'));
    applyFilter();
  };
  chipsEl.querySelectorAll('[data-tog]').forEach(el => {
    el.onclick = () => {
      const k = el.getAttribute('data-tog');
      show[k] = !show[k];
      el.classList.toggle('on', show[k]);
    };
  });
}
function applyFilter(){
  for(const n of nodes){
    if(n.kind !== 'card'){ n.vis = true; continue; }
    n.vis = typeOn.has(n.type);
  }
  for(const n of nodes) if(n.kind === 'dust'){
    const p = byId.get(n.card); n.vis = !!p && p.vis;
  }
  for(const e of links){
    if(e.k === 'dust') e.on = true;
  }
  focusSet = selected ? neighborsOf(selected) : (hover ? neighborsOf(hover) : null);
}

document.getElementById('fit').onclick = () => fit();
document.getElementById('reheat').onclick = () => {
  for(const n of nodes){ n.fx = n.fy = null; }
  reheat(0.8);
};
const qEl = document.getElementById('q');
qEl.addEventListener('input', () => {
  const s = qEl.value.trim().toLowerCase();
  matches.clear();
  if(!s) return;
  for(const n of cards){
    if((n.label + ' ' + n.title + ' ' + n.name_en).toLowerCase().includes(s)) matches.add(n.id);
  }
});
/* ---------- 与结构图互切：把「我正在看什么」写进链接 ---------- */
const PAGE = 'nebula';
function focusParam(){
  if(!selected) return '';
  if(selected.kind === 'card') return selected.id;
  if(selected.kind === 'dust') return selected.card || '';
  // 结构图按「世界设计史 → 章 → 节 → 卡」四层排；章 / 节 / 根都落到它的根节点
  return 'root';
}
function viewsHref(target){
  const p = [];
  const f = focusParam();
  if(f) p.push('focus=' + encodeURIComponent(f));
  const qv = qEl.value.trim();
  if(qv) p.push('q=' + encodeURIComponent(qv));
  return (target === 'map' ? 'kg-map.html' : 'kg-nebula.html') + (p.length ? '?' + p.join('&') : '');
}
let lastHref = '';
function syncViews(){
  const h = viewsHref('map');
  if(h === lastHref) return;
  lastHref = h;
  document.querySelectorAll('[data-view]').forEach(a => {
    if(a.dataset.view === PAGE) return;
    a.setAttribute('href', h);
  });
}

/* 布局还在收敛，定位要跟着节点走几步；用户一动视口就撒手 */
function follow(n, k){
  if(!n) return;
  let left = 8;
  const tick = () => {
    if(left-- <= 0 || selected !== n || userGesture) return;
    centerOn(n, k);
    setTimeout(tick, 500);
  };
  centerOn(n, k);
  setTimeout(tick, 500);
}
function boxOf(list){
  let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
  for(const n of list){
    x0 = Math.min(x0, n.x - n.r); x1 = Math.max(x1, n.x + n.r);
    y0 = Math.min(y0, n.y - n.r); y1 = Math.max(y1, n.y + n.r);
  }
  return {x0, y0, x1, y1};
}
function frameList(list){
  if(!list.length) return;
  const b = boxOf(list), pad = 130, panelW = W > 1080 ? 330 : 0;
  const availW = Math.max(280, W - panelW - pad);
  const k = Math.min(availW / Math.max(90, b.x1 - b.x0), (H - pad) / Math.max(90, b.y1 - b.y0));
  view.k = Math.max(0.28, Math.min(1.6, k));
  view.cx = (b.x0 + b.x1) / 2 + panelW / (2 * view.k);
  view.cy = (b.y0 + b.y1) / 2;
}
let boxTrack = null;   // 布局收敛到底后再框一次，避免停在半路

function restoreFromLink(){
  const sp = new URLSearchParams(location.search);
  const qv = sp.get('q') || '';
  if(qv){
    qEl.value = qv;
    qEl.dispatchEvent(new Event('input'));
  }
  const f = sp.get('focus') || '';
  let target = f === 'root' ? byId.get('book:root') : byId.get(f);
  if(target && target.kind === 'dust') target = byId.get(target.card);
  if(target && target.kind === 'card'){
    reveal(target);
    selected = target; focusSet = neighborsOf(target);
    nodePanel(target);
    follow(target, 1.5);
    return;
  }
  if(target){ selected = null; focusSet = null; overview(); fit(); return; }
  // 结构图点的是「类型」：把那类卡片圈出来，并把视野框到它们身上
  const t = sp.get('type') || '';
  if(t){
    const mem = cards.filter(n => n.type === t);
    if(mem.length){
      for(const n of mem) matches.add(n.id);
      frameList(mem);
      boxTrack = mem;
      let left = 4;
      const tick = () => {
        if(left-- <= 0 || userGesture) return;
        frameList(mem);
        setTimeout(tick, 600);
      };
      setTimeout(tick, 600);
    }
  }
}

function reveal(n){
  if(n && n.kind === 'card' && !typeOn.has(n.type)){
    typeOn.add(n.type);
    const el = chipsEl.querySelector('[data-type="' + n.type + '"]');
    if(el) el.classList.remove('off');
    applyFilter();
  }
}
function centerOn(n, k){
  view.k = Math.max(view.k, k || 1.3);
  const pw = W > 1080 ? 330 : 0;
  view.cx = n.x + pw / (2 * view.k);
  view.cy = n.y;
}
qEl.addEventListener('keydown', e => {
  if(e.key !== 'Enter') return;
  const first = cards.find(n => matches.has(n.id));
  if(first){
    reveal(first);
    selected = first; focusSet = neighborsOf(first);
    centerOn(first, 1.35);
    nodePanel(first);
  }
});
qEl.addEventListener('keydown', e => { if(e.key === 'Escape'){ qEl.value = ''; matches.clear(); qEl.blur(); } });

/* ---------- 交互 ---------- */
cv.addEventListener('pointerdown', e => {
  userGesture = true;
  const n = hit(e.clientX, e.clientY);
  if(cv.setPointerCapture) cv.setPointerCapture(e.pointerId);
  if(n){
    dragging = {n, moved: false, sx: e.clientX, sy: e.clientY, pinned: false,
                wasPinned: n.fx !== null};
  } else {
    panning = {x: e.clientX, y: e.clientY, cx: view.cx, cy: view.cy};
    cv.classList.add('dragging');
  }
});
cv.addEventListener('pointermove', e => {
  if(dragging){
    const d = dragging;
    if(Math.abs(e.clientX - d.sx) + Math.abs(e.clientY - d.sy) > 2) d.moved = true;
    if(!d.moved) return;
    const w = toWorld(e.clientX, e.clientY);
    d.n.fx = w.x; d.n.fy = w.y; d.pinned = true;
    reheat(0.25);
    return;
  }
  if(panning){
    view.cx = panning.cx - (e.clientX - panning.x) / view.k;
    view.cy = panning.cy - (e.clientY - panning.y) / view.k;
    return;
  }
  const n = hit(e.clientX, e.clientY);
  if(n !== hover){
    hover = n;
    focusSet = selected ? neighborsOf(selected) : (n ? neighborsOf(n) : null);
    cv.style.cursor = n ? 'pointer' : 'grab';
  }
  if(n && n.kind !== 'dust'){
    const t = TYPE[n.type];
    tip.innerHTML = (t ? '<i style="background:' + t.color + '"></i>' : '') +
      esc(n.title || n.label) + (n.kind === 'card' ? ' <span style="color:#66799a">' + n.rows + ' 行证据</span>' : '');
    tip.style.left = e.clientX + 'px';
    tip.style.top = e.clientY + 'px';
    tip.style.opacity = 1;
  } else {
    tip.style.opacity = 0;
  }
});
cv.addEventListener('pointerup', e => {
  if(dragging){
    const d = dragging;
    if(!d.moved){
      selected = d.n; focusSet = neighborsOf(d.n);
      if(d.n.kind === 'card') nodePanel(d.n);
      else if(d.n.kind === 'section'){
        panel.innerHTML = '<div class="ov"><h2>' + esc(d.n.label) + '</h2>' +
          '<div class="cap">小节 · ' + nodes.filter(x => x.kind === 'card' && x.doc === d.n.doc && x.sec === d.n.secKey).length +
          ' 张卡</div><div class="note">这一节是导航星团，双击卡片看详情。</div></div>';
      } else {
        selected = null; overview();
      }
    }
    if(!d.pinned && !d.moved && !d.wasPinned){ d.n.fx = null; d.n.fy = null; }
    dragging = null;
    if(d.pinned) reheat(0.1);
  }
  if(panning){ panning = null; cv.classList.remove('dragging'); }
});
cv.addEventListener('dblclick', e => {
  const n = hit(e.clientX, e.clientY);
  if(n){
    reveal(n); selected = n; focusSet = neighborsOf(n);
    centerOn(n, 1.5);
    if(n.kind === 'card') nodePanel(n);
  } else {
    selected = null; focusSet = null; overview(); fit();
  }
});
cv.addEventListener('wheel', e => {
  e.preventDefault();
  userGesture = true;
  const factor = Math.exp(-e.deltaY * 0.0016);
  const wk = Math.min(3.2, Math.max(0.16, view.k * factor));
  const before = toWorld(e.clientX, e.clientY);
  view.k = wk;
  const after = toWorld(e.clientX, e.clientY);
  view.cx += before.x - after.x;
  view.cy += before.y - after.y;
}, {passive: false});

window.addEventListener('keydown', e => {
  if(e.key === 'Escape'){
    selected = null; focusSet = null; overview();
  }
});

/* ---------- 主循环 ---------- */
function frame(){
  if(sim.running){
    step();
    sim.alpha *= 0.985;
    if(sim.alpha < 0.004){
      sim.alpha = 0; sim.running = false;
      // 收敛到底：把切换过来时聚焦的对象摆正，收起半途的偏移
      if(!userGesture){
        if(selected) centerOn(selected, view.k);
        else if(boxTrack) frameList(boxTrack);
      }
      boxTrack = null;
    }
  }
  draw();
  syncViews();
  requestAnimationFrame(frame);
}

window.addEventListener('resize', () => { resize(); });
resize();
buildChips();
overview();
document.getElementById('sub').innerHTML =
  DATA.sub + ' · <b>' + DATA.stats.cards + '</b> 张卡 · <b>' + DATA.stats.edges +
  '</b> 条关系边 · <b>' + DATA.stats.dust + '</b> 行证据 · <b>' + DATA.stats.quotes + '</b> 条引文';
requestAnimationFrame(frame);
restoreFromLink();
</script>
</body>
</html>
"""


def render() -> str:
    data = build()
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    html = (HTML
            .replace("__TITLE__", data["title"])
            .replace("__SUB__", data["sub"])
            .replace("__CH__", str(len(data["chapters"])))
            .replace("__SEC__", str(data["stats"]["sections"]))
            .replace("__CARD__", str(data["stats"]["cards"]))
            .replace("__DUST__", str(data["stats"]["dust"]))
            .replace("__EDGE__", str(data["stats"]["edges"]))
            .replace("__NAVSEQ__", str(data["stats"]["nav_seq"]))
            .replace("__NAVCO__", str(data["stats"]["nav_co"]))
            .replace("__DATA__", payload))
    return html


def main() -> int:
    html = render()
    if "--check" in sys.argv:
        old = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
        if old == html:
            print(f"[OK] {OUT.name} 与生成脚本一致（{len(html)} 字符）")
            return 0
        print(f"[DIFF] {OUT.name} 与脚本产出不一致：磁盘 {len(old)} 字符，脚本 {len(html)} 字符")
        return 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html, encoding="utf-8", newline="\n")
    print(f"[OK] 写出 {OUT.relative_to(ROOT)}（{len(html) / 1024:.0f} KB）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
