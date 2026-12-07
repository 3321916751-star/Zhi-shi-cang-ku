#!/usr/bin/env python3
"""export_relations.py — 第 ⑦ 步：把卡里的关系声明导出成图。

只做四件事：
  1. 去重：一条边在 frontmatter 与「关系记录」表各写一次，按 主体+谓词+目标 合成一条
  2. 跳过占位行：「（无）」「（暂无可连端点）」不是边，单列成清单
  3. 标记悬空：目标卡不存在时保留这条边，但记 object_built=false，不伪造节点内容
  4. 算互反对：同一对节点上相反方向的边，按数据自身识别（不预设逆谓词表）

不新增边、不改卡、不写回 04-knowledge。默认输出到 06-graph/。

用法：
    python scripts/export_relations.py                    # 导出到 06-graph/
    python scripts/export_relations.py --check            # 只比对，不写盘；有漂移则退出码 1
    python scripts/export_relations.py --out /tmp/g       # 换输出目录
"""
from __future__ import annotations

import argparse
import hashlib
import json
import posixpath
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ku_parse import parse  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
UNITS = ROOT / "04-knowledge" / "units"
BOUNDARY = ROOT / "00-config" / "boundary-rules.yaml"
SOURCES = ROOT / "02-sources" / "sources.yaml"
DEFAULT_OUT = ROOT / "06-graph"

PRED_RE = re.compile(r"`([a-z][a-z0-9_]*)`")
LINK_RE = re.compile(r"\[([^\]]*)\]\(([^)]+)\)")
SPAN_RE = re.compile(r"L(\d+)(?:\s*[–\-—~]\s*L?(\d+))?")
PLACEHOLDER_RE = re.compile(r"^[（(]\s*(无|暂无|—|/)")

# 占位行里的「为什么没有边」是内容，不是噪声：原样保留，供第 ⑧ 步判断孤点是否合理
TYPE_ORDER = ["work", "procedure", "person", "place", "term",
              "event", "institution", "publication", "archive", "family"]


# ---------- 读卡 ----------

def norm_target(card_dir: str, target: str, known: set[str] | None = None) -> str:
    """把卡内链接变成以 units 为根的 posix 路径（去掉 .md）。

    卡里两种写法混用：frontmatter 多为「以 units 为根」（procedures/x.md），
    表格链接名义上是「以本卡为基准」的相对路径。先按根相对试，命中就用；
    不命中再按卡目录拼。都不命中时保留根相对形式——悬空端点记成它本该在的位置。
    """
    t = target.split("#")[0].strip()
    if not t:
        return ""
    if t.endswith(".md"):
        t = t[:-3]
    if t.startswith("/"):
        return t.lstrip("/")
    root_rel = posixpath.normpath(t)
    if known is None or root_rel in known:
        return root_rel
    by_dir = posixpath.normpath(posixpath.join(card_dir, t))
    return by_dir if by_dir in known else root_rel


def load_registry() -> dict[str, dict]:
    """来源登记表：doc_id → {lines, title, raw_file}。

    行号越界检查要按「这条边的卡属于哪份原件」比对。多章同库后，
    只拿一份原件当尺子会把别的章的合法行号判成越界。
    """
    if not SOURCES.exists():
        return {}
    reg = yaml.safe_load(SOURCES.read_text(encoding="utf-8")) or {}
    out = {}
    for d in reg.get("documents") or []:
        did = str(d.get("doc_id") or "")
        if not did:
            continue
        out[did] = {
            "lines": int((d.get("counts") or {}).get("lines") or 0),
            "title": str(d.get("chapter_title") or did),
            "raw_file": str(d.get("raw_file") or ""),
            "chapter_no": str(d.get("chapter_no") or ""),
        }
    return out


def card_doc(card) -> str:
    """卡属于哪一章：取 sources 里第一个带 evidence_ref.doc_id 的来源。"""
    for s in card.sources:
        did = str((s.get("evidence_ref") or {}).get("doc_id") or "").strip()
        if did:
            return did
    return ""


def load_cards(units: Path) -> dict[str, dict]:
    cards = {}
    for p in sorted(units.rglob("*.md")):
        c = parse(p)
        rel = p.relative_to(units).as_posix()
        cid = rel[:-3] if rel.endswith(".md") else rel
        cards[cid] = {
            "id": cid,
            "path": rel,
            "card": c,
            "title": str(c.fm.get("title") or cid.split("/")[-1]),
            "type": str(c.fm.get("type") or "unknown"),
            "dir": posixpath.dirname(rel),
            "doc_id": card_doc(c),
        }
    return cards


def short_label(title: str) -> str:
    """标题里纯西文的括注（生卒年、英文名）去掉，图里只留中文名。

    只在括注内不含汉字时才剥，避免把「（旧石器时代）」这类中文限定误删。
    """
    m = re.search(r"[（(]([^（）()]*)[）)]\s*$", title)
    if m and not re.search(r"[\u4e00-\u9fff]", m.group(1)):
        return title[: m.start()].strip() or title
    return title


# ---------- 抽边 ----------

def collect(units: Path, predicates: dict) -> dict:
    cards = load_cards(units)
    known = set(cards)
    edges: dict[tuple, dict] = {}
    placeholders = []
    fm_only = 0
    table_only = 0

    def add(subject: str, predicate: str, target_raw: str, channel: str, **extra):
        nonlocal fm_only, table_only
        obj = norm_target(cards[subject]["dir"], target_raw, known)
        key = (subject, predicate, obj)
        obj_label = extra.pop("object_label", "")
        if key not in edges:
            edges[key] = {
                "id": "rel-" + hashlib.sha1("|".join(key).encode()).hexdigest()[:8],
                "subject": subject,
                "predicate": predicate,
                "object": obj,
                "subject_label": short_label(cards[subject]["title"]),
                "object_label": obj_label or obj.split("/")[-1],
                "subject_type": cards[subject]["type"],
                "object_type": cards[obj]["type"] if obj in cards else None,
                "object_built": obj in cards,
                "predicate_registered": predicate in predicates,
                "doc_id": cards[subject]["doc_id"],
                "evidence": {"source_span": [], "note": ""},
                "declared_in": [],
            }
        e = edges[key]
        if obj_label and e["object_label"] == obj.split("/")[-1]:
            e["object_label"] = obj_label
        e["declared_in"].append({"channel": channel,
                                 "file": cards[subject]["path"], **extra})
        return e

    for cid, meta in cards.items():
        card = meta["card"]
        for r in card.fm_relations:
            p = str(r.get("relation_type") or "")
            t = str(r.get("target") or "")
            if not p or not t:
                continue
            fm_only += 1
            e = add(cid, p, t, "frontmatter", role=str(r.get("role") or ""))
            ref = r.get("evidence_ref") or {}
            span = str(ref.get("source_span") or "")
            for m in SPAN_RE.finditer(span):
                tok = f"L{m.group(1)}" + (f"–L{m.group(2)}" if m.group(2) else "")
                if tok not in e["evidence"]["source_span"]:
                    e["evidence"]["source_span"].append(tok)

        for sec in card.sections:
            if "关系" not in sec.title:
                continue
            for t in sec.tables:
                pi = t.col("关系", "方向")
                ti = t.col("关联", "目标", "知识元")
                ei = t.col("语境", "依据", "证据")
                if pi is None or ti is None:
                    continue
                for i, row in enumerate(t.rows):
                    line = t.line + 1 + i
                    pcell = row[pi] if pi < len(row) else ""
                    tcell = row[ti] if ti < len(row) else ""
                    ecell = row[ei] if ei is not None and ei < len(row) else ""
                    pm = PRED_RE.search(pcell)
                    lm = LINK_RE.search(tcell)
                    if not pm or not lm:
                        placeholders.append({
                            "file": meta["path"], "line": line,
                            "predicate_cell": pcell.strip(),
                            "target_cell": tcell.strip(),
                            "note": ecell.strip(),
                            "reason": "占位行：无谓词或无链接目标",
                        })
                        continue
                    table_only += 1
                    arrow = "→" if pcell.strip().startswith("→") else (
                        "←" if pcell.strip().startswith("←") else "")
                    e = add(cid, pm.group(1), lm.group(2), "table",
                            line=line, heading=pcell.strip(), direction=arrow,
                            object_label=lm.group(1).strip())
                    e["evidence"]["note"] = ecell.strip()
                    for m in SPAN_RE.finditer(ecell):
                        tok = f"L{m.group(1)}" + (f"–L{m.group(2)}" if m.group(2) else "")
                        if tok not in e["evidence"]["source_span"]:
                            e["evidence"]["source_span"].append(tok)

    # 互反对：数据自身识别，不预设逆谓词表
    index = {(e["subject"], e["predicate"], e["object"]): e for e in edges.values()}
    for e in edges.values():
        e["reciprocal"] = None
        for other in edges.values():
            if other is e:
                continue
            if other["subject"] == e["object"] and other["object"] == e["subject"]:
                e["reciprocal"] = {"id": other["id"], "predicate": other["predicate"]}

    # 悬空端点的入度，给建卡队列排序用
    dangling = {}
    for e in edges.values():
        if not e["object_built"]:
            d = dangling.setdefault(e["object"], {"id": e["object"],
                                                  "label": e["object_label"],
                                                  "doc_id": e["doc_id"],
                                                  "in_degree": 0,
                                                  "predicates": [], "from": [], "spans": []})
            d["in_degree"] += 1
            if e["subject"] not in d["from"]:
                d["from"].append(e["subject"])
            if e["predicate"] not in d["predicates"]:
                d["predicates"].append(e["predicate"])
            for s in e["evidence"]["source_span"]:
                if s not in d["spans"]:
                    d["spans"].append(s)

    registry = load_registry()
    src_lines = {did: r["lines"] for did, r in registry.items() if r["lines"]}
    bad_span = []
    for e in edges.values():
        limit = src_lines.get(e["doc_id"] or "", 0)
        if not limit:
            continue
        for tok in e["evidence"]["source_span"]:
            n = int(re.match(r"L(\d+)", tok).group(1))
            if n > limit:
                bad_span.append({"edge": e["id"], "span": tok, "doc_id": e["doc_id"],
                                 "limit": limit})

    rels = sorted(edges.values(), key=lambda x: (x["subject"], x["predicate"], x["object"]))
    pair_ids = set()
    pairs = []
    for e in rels:
        if e["reciprocal"] and e["id"] not in pair_ids:
            pair_ids.update({e["id"], e["reciprocal"]["id"]})
            pairs.append({
                "a": e["id"], "b": e["reciprocal"]["id"],
                "a_key": f'{e["subject"]} --{e["predicate"]}--> {e["object"]}',
                "b_key": f'{e["object"]} --{e["reciprocal"]["predicate"]}--> {e["subject"]}',
                "a_predicate": e["predicate"],
                "b_predicate": e["reciprocal"]["predicate"],
            })

    # 箭头方向：只作可读性标记，但同名谓词两向都出现就说明写法没统一
    arrows: dict[str, set] = {}
    for e in edges.values():
        for d in e["declared_in"]:
            if d.get("direction"):
                arrows.setdefault(e["predicate"], set()).add(d["direction"])
    arrow_conflict = sorted(p for p, s in arrows.items() if len(s) > 1)

    return {
        "cards": cards, "relations": rels, "placeholders": placeholders,
        "arrow_conflict": arrow_conflict,
        "dangling": sorted(dangling.values(), key=lambda x: (-x["in_degree"], x["id"])),
        "pairs": pairs, "bad_span": bad_span, "source_lines": src_lines,
        "registry": registry,
        "counts": {"fm_declared": fm_only, "table_declared": table_only},
    }


# ---------- 组图 ----------

def build_graph(res: dict) -> dict:
    cards, rels = res["cards"], res["relations"]
    used = {}
    for e in rels:
        for side, built in (("subject", True), ("object", e["object_built"])):
            nid = e[side]
            n = used.setdefault(nid, {"id": nid, "built": built, "out": 0, "in": 0})
            n["out" if side == "subject" else "in"] += 1
    label_from_edge = {}
    for e in rels:
        if not e["object_built"] and e["object_label"]:
            label_from_edge.setdefault(e["object"], e["object_label"])
    nodes = []
    for nid, n in used.items():
        meta = cards.get(nid)
        nodes.append({
            "id": nid,
            "label": (short_label(meta["title"]) if meta
                      else label_from_edge.get(nid) or nid.split("/")[-1]),
            "type": meta["type"] if meta else None,
            "built": n["built"],
            "out_degree": n["out"],
            "in_degree": n["in"],
        })
    nodes.sort(key=lambda x: (x["type"] or "zz", x["id"]))
    preds = {}
    for e in rels:
        preds[e["predicate"]] = preds.get(e["predicate"], 0) + 1
    return {
        "meta": {
            "source": "04-knowledge/units",
            "cards": len(cards),
            "nodes": len(nodes),
            "edges": len(rels),
            "independent_facts": len(rels) - len(res["pairs"]),
            "reciprocal_pairs": len(res["pairs"]),
            "dangling_targets": len(res["dangling"]),
            "placeholder_rows": len(res["placeholders"]),
            "cards_without_out_edges": len(cards) - len({e["subject"] for e in rels}),
            "predicate_arrow_conflicts": res["arrow_conflict"],
        },
        "nodes": nodes,
        "edges": [{
            "id": e["id"], "source": e["subject"], "target": e["object"],
            "predicate": e["predicate"],
            "dangling": not e["object_built"],
            "reciprocal": (e["reciprocal"] or {}).get("id"),
        } for e in rels],
        "dangling": res["dangling"],
        "placeholder_rows": res["placeholders"],
        "predicates": [{"predicate": k, "count": v} for k, v in
                       sorted(preds.items(), key=lambda x: (-x[1], x[0]))],
    }


def queue_text(res: dict, doc_id: str = "ch01-prehistory") -> str:
    """悬空端点落成队列文件：给 scaffold_pending.py 用，也给人看。

    多章同库后，doc_id 逐个取「声明这条边的卡」所属的章节，不再全图一个默认值——
    骨架要落到提出这条边的那一章的 pending 目录里。
    """
    rows = []
    for d in res["dangling"]:
        d, slug = d, None
        parts = d["id"].split("/")
        slug = parts[-1]
        d = dict(d)
        did = d.get("doc_id") or doc_id
        d["scaffold"] = f"03-processing/{did}/pending/{parts[-2]}/{slug}.md"
        d["command"] = f"python scripts/scaffold_pending.py --promote {d['id']}"
        rows.append(d)
    docs = sorted({r.get("doc_id") or doc_id for r in rows}) or [doc_id]
    payload = {
        "generated_by": "scripts/export_relations.py",
        "do_not_edit": "脚本生成。改卡后重跑导出即可；本文件只用来说明「边有、卡未建」。",
        "doc_id": docs[0] if len(docs) == 1 else docs,
        "dangling": rows,
    }
    return yaml.safe_dump(payload, allow_unicode=True, sort_keys=False)


def dump(path: Path, payload) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


# ---------- 人读账 ----------

def report(res: dict, g: dict) -> str:
    m = g["meta"]
    reg = res.get("registry") or {}
    docs = {}
    for e in res["relations"]:
        did = e.get("doc_id") or ""
        docs[did] = docs.get(did, 0) + 1
    L = []
    A = L.append
    A("# 知识元关系层导出（第 ⑦ 步）")
    A("")
    A("> 生成：`scripts/export_relations.py`　输入：`04-knowledge/units`"
      f"（{m['cards']} 张卡）")
    if docs:
        A("> 章节：" + "、".join(
            f"`{did}`（{reg.get(did, {}).get('title', '?')}，{n} 条边）"
            for did, n in sorted(docs.items(), key=lambda x: -x[1])))
    A("> 本文件由脚本生成，不要手改；改卡后重跑即可。")
    A("")
    A("## 1 口径")
    A("")
    A("| 项 | 规则 |")
    A("|---|---|")
    A("| 去重键 | `主体 + 谓词 + 目标`。一条边在 frontmatter 和关系表各声明一次，合为一条，两处来源都记在 `declared_in` |")
    A("| 占位行 | 谓词列无 `` `predicate` `` 或目标列无链接的行，不算边，单列第 5 节 |")
    A("| 悬空 | 目标卡不存在时**保留边**，`object_built=false`，不伪造节点内容 |")
    A("| 互反对 | 不预设逆谓词表；同一对节点上方向相反的两条边，按数据自身识别，不折叠 |")
    A("")
    A("## 2 总量")
    A("")
    A("| 指标 | 数 |")
    A("|---|---:|")
    A(f"| 卡 | {m['cards']} |")
    A(f"| 出现关系的卡 | {len({e['subject'] for e in res['relations']})} |")
    A(f"| 无出边的卡 | {m['cards_without_out_edges']} |")
    A(f"| 声明次数（frontmatter / 表） | {res['counts']['fm_declared']} / {res['counts']['table_declared']} |")
    A(f"| **唯一边** | **{m['edges']}** |")
    A(f"| 互反对 | {m['reciprocal_pairs']}（占 {m['reciprocal_pairs'] * 2} 条边） |")
    A(f"| **独立关系事实** | **{m['independent_facts']}** |")
    A(f"| 图中节点 | {m['nodes']} |")
    A(f"| 悬空目标 | {m['dangling_targets']} |")
    A(f"| 占位行 | {m['placeholder_rows']} |")
    A("")
    A("`独立关系事实 = 唯一边 − 互反对`：一对互为逆向的边说的是同一件事，只有一处内容。")
    A("")
    A("## 3 全部边")
    A("")
    A("| # | 主体 | 谓词 | 目标 | 目标已建 | 证据 | 声明处 |")
    A("|---:|---|---|---|---|---|---|")
    for i, e in enumerate(res["relations"], 1):
        span = "、".join(e["evidence"]["source_span"]) or "—"
        where = "+".join(sorted({d["channel"] for d in e["declared_in"]}))
        mark = "是" if e["object_built"] else "**否**"
        A(f"| {i} | {e['subject_label']} | `{e['predicate']}` | "
          f"{e['object_label']} | {mark} | {span} | {where} |")
    A("")
    A("## 4 互反对")
    A("")
    if res["pairs"]:
        A("| 边 A（正向） | 边 B（反向） | 两条边的谓词 |")
        A("|---|---|---|")
        for p in res["pairs"]:
            A(f"| `{p['a_key']}` | `{p['b_key']}` | "
              f"`{p['a_predicate']}` / `{p['b_predicate']}` |")
    else:
        A("无。")
    A("")
    A("识别方式是从数据里找「A→p→B 且 B→q→A」，不是查逆谓词表——36 个谓词里没有一个登记了")
    A("`inverse_of`，硬编码一张表等于编造。这里只**标记**，不折叠；折叠成无向边是第 ⑧ 步的选择。")
    A("")
    A("## 5 占位行")
    A("")
    if res["placeholders"]:
        A("| 卡 | 行 | 谓词列 | 卡里给的理由 |")
        A("|---|---:|---|---|")
        for p in res["placeholders"]:
            note = p.get("note") or "—"
            A(f"| {p['file']} | {p['line']} | {p['predicate_cell']} | {note} |")
        A("")
        A("这些行是「本卡无关系」的显式声明，不是待补的洞。导出器把它们单列，")
        A("既不丢（读者知道那里有交代），也不当成边（否则图上会多出 8 条空谓词的幽灵边）。")
    else:
        A("无。")
    A("")
    A("## 6 悬空与建卡队列")
    A("")
    if res["dangling"]:
        A("| 目标 | 入度 | 谓词 | 来自 |")
        A("|---|---:|---|---|")
        for d in res["dangling"]:
            A(f"| {d['id']} | {d['in_degree']} | "
              f"{'、'.join('`' + p + '`' for p in d['predicates'])} | "
              f"{'、'.join(d['from'])} |")
        A("")
        A("这些边在图里画成虚线空心节点：边是真的（卡里写了、原文有依据），卡是缺的。")
        A("选择是建卡还是撤回边，是内容裁决，不由导出器决定。")
    else:
        A("无。")
    A("")
    A("## 7 一致性检查")
    A("")
    A(f"- 谓词是否都已登记：{sum(1 for e in res['relations'] if not e['predicate_registered'])} 条未登记")
    A(f"- 证据行号是否越界（按各章原件行数比对）：{len(res['bad_span'])} 条越界")
    A(f"- 目标卡不存在的边：{m['dangling_targets']} 条（已在第 6 节列出）")
    A(f"- 一条边只被声明一次（未走双通道）的："
      f"{sum(1 for e in res['relations'] if len(e['declared_in']) < 2)} 条")
    if res["arrow_conflict"]:
        A(f"- 箭头方向不统一的谓词：{'、'.join('`' + p + '`' for p in res['arrow_conflict'])}"
          "（方向只是给人看的，不参与导出；但同谓词两向并存说明写法该统一）")
    else:
        A("- 箭头方向：同名谓词方向一致")
    A("")
    A("## 8 产物")
    A("")
    A("| 文件 | 用途 |")
    A("|---|---|")
    A("| `06-graph/relations.json` | 边的权威清单（含声明处、证据、互反标记） |")
    A("| `06-graph/graph.json` | 拓扑：节点 + 边 + 悬空 + 占位行 |")
    A("| `06-graph/graph.html` | 单文件可视化，无外部依赖 |")
    A("| `06-graph/relation-report.md` | 本文件 |")
    A("")
    return "\n".join(L)


# ---------- HTML ----------

def html(g: dict) -> str:
    data = json.dumps(g, ensure_ascii=False)
    return r"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>知识元关系图</title>
<style>
  :root{
    --ink:#1f2328; --ink2:#4b5563; --ink3:#8a939d; --line:#e6e9ed;
    --bg:#ffffff; --canvas:#fbfcfd; --grid:#e9edf1;
    --dot:#2f9d78; --edge:#96a1ac; --recip:#a9987e; --sel:#1f5c8f;
  }
  *{box-sizing:border-box}
  html,body{height:100%}
  body{margin:0;background:var(--bg);color:var(--ink);
    font:14px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC",
    "Hiragino Sans GB","Microsoft YaHei",sans-serif;
    display:flex;flex-direction:column;height:100vh;overflow:hidden}

  header{padding:20px 28px 12px;flex:none}
  h1{margin:0 0 7px;font-size:22px;font-weight:600;letter-spacing:.3px}
  .sub{color:var(--ink3);font-size:12.5px;display:flex;flex-wrap:wrap;
    gap:0 10px;align-items:baseline}
  .sub .sep{color:#d3d8de}
  .sub b{color:var(--ink2);font-weight:600}
  .sub code{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:11.5px;
    background:#f3f5f7;padding:1px 5px;border-radius:3px;color:#4b5563}

  .toolbar{display:flex;align-items:center;gap:8px;padding:2px 28px 14px;flex:none;
    flex-wrap:wrap}
  .search{position:relative;margin-right:10px}
  .search input{width:310px;padding:9px 12px 9px 32px;border:1px solid var(--line);
    border-radius:7px;font-size:13px;color:var(--ink);background:#fff;outline:none}
  .search input::placeholder{color:#a9b1ba}
  .search input:focus{border-color:#b6c6d6;box-shadow:0 0 0 3px rgba(51,96,140,.06)}
  .search svg{position:absolute;left:11px;top:11px;width:14px;height:14px;opacity:.4}
  .btn{margin-left:auto;padding:8px 15px;border:1px solid var(--line);background:#fff;
    border-radius:7px;font-size:13px;color:var(--ink2);cursor:pointer}
  .btn:hover{border-color:#c3ccd4;color:var(--ink)}

  .legend{display:flex;align-items:center;gap:18px;padding:0 28px 11px;flex:none;
    color:var(--ink3);font-size:11.5px;flex-wrap:wrap;border-bottom:1px solid var(--line)}
  .lg{display:inline-flex;align-items:center;gap:6px}
  .lg i{display:inline-block;width:24px;height:0;border-top:1.4px solid var(--edge)}
  .lg i.pair{border-top:1.4px solid var(--recip)}
  .lg i.dot{width:8px;height:8px;border-radius:50%;background:var(--dot);border:none}
  .lg i.hollow{width:8px;height:8px;border-radius:50%;background:#fff;
    border:1.3px dashed var(--recip);box-sizing:border-box}
  .hint{margin-left:auto;color:#b3bac2;font-size:11.5px}

  main{flex:1;display:flex;min-height:0}
  .stage{flex:1;position:relative;min-width:0;background:var(--canvas);
    background-image:radial-gradient(var(--grid) 1px, transparent 1px);
    background-size:22px 22px;background-position:-1px -1px}
  svg#svg{width:100%;height:100%;display:block;cursor:grab}
  svg#svg.dragging{cursor:grabbing}
  .node{cursor:pointer}
  .lab{font-size:11.5px;fill:#5d6a76}
  .dim{opacity:.12 !important}
  .fade{transition:opacity .15s}

  aside{width:330px;flex:none;border-left:1px solid var(--line);background:#fff;
    display:flex;flex-direction:column;min-height:0}
  .phead{padding:20px 20px 14px;border-bottom:1px solid var(--line)}
  .phead h2{margin:0;font-size:17px;font-weight:600;line-height:1.35;
    word-break:break-word}
  .phead .kicker{font-size:11.5px;color:var(--ink3);margin-top:4px}
  .pbody{padding:16px 20px 26px;overflow:auto;font-size:12.5px;color:var(--ink2);
    line-height:1.7}
  .pbody .rel{display:flex;gap:6px;padding:6px 0;border-bottom:1px dashed #eef0f3;
    align-items:baseline;flex-wrap:wrap}
  .pbody .rel:last-child{border-bottom:none}
  .rel .p{color:var(--ink3);font-size:11px;white-space:nowrap}
  .rel .pr{color:#8a7346;font-size:11px;
    font-family:ui-monospace,SFMono-Regular,Menlo,monospace}
  .rel .dir{color:#bcc3ca;font-size:11px}
  .pbody h4{margin:0 0 4px;font-size:11.5px;font-weight:600;color:var(--ink3);
    letter-spacing:.5px}
  .note{background:#fbfcfd;border:1px solid var(--line);border-left:2px solid #cfd6dd;
    border-radius:0 6px 6px 0;padding:10px 12px;color:var(--ink3);font-size:11.5px;
    line-height:1.7}
  @media (max-width:1080px){ aside{width:286px} .search input{width:210px}
    .toolbar .tip{display:none} }
</style></head><body>
<header>
  <h1>知识元关系图</h1>
  <div class="sub" id="statline"></div>
</header>

<div class="toolbar">
  <label class="search">
    <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6">
      <circle cx="7" cy="7" r="4.4"/><path d="M10.4 10.4 14 14"/></svg>
    <input id="q" type="search" placeholder="搜索知识元或谓词" autocomplete="off">
  </label>
  <span class="tip" style="font-size:12.5px;color:#8a939d">节点位置没有含义，只表示连线关系；拖动可微调</span>
  <button class="btn" id="reset">重置视图</button>
</div>

<div class="legend">
  <span class="lg"><i></i>声明方向（甲 —谓词→ 乙）</span>
  <span class="lg"><i class="pair"></i>互反对（两侧各一条）</span>
  <span class="lg"><i class="hollow"></i>悬空端点（边有、卡未建）</span>
  <span class="lg"><i class="dot"></i>知识元（点越大出入度越高）</span>
  <span class="hint">悬停看该节点的边，点击固定，滚轮缩放</span>
</div>

<main>
  <div class="stage"><svg id="svg" xmlns="http://www.w3.org/2000/svg"></svg></div>
  <aside>
    <div class="phead"><h2 id="ptitle">选择一个节点</h2><div class="kicker" id="psub"></div></div>
    <div class="pbody" id="pbody"></div>
  </aside>
</main>

<script>
const G = __DATA__;
const M = G.meta;
const NS = "http://www.w3.org/2000/svg";
const svg = document.getElementById("svg");
const W = 920, H = 620;

// 固定种子：同一份数据每次打开排版一致，截图可复现
let seed = 20261203;
const rnd = () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0;
  let t = Math.imul(seed ^ seed >>> 15, 1 | seed);
  t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
  return ((t ^ t >>> 14) >>> 0) / 4294967296; };

const nodes = G.nodes.map(n => ({...n,
  x: W/2 + (rnd()-.5)*260, y: H/2 + (rnd()-.5)*260, vx:0, vy:0,
  r: 5.5 + Math.min(7, (n.in_degree + n.out_degree) * 1.1),
  lines: wrap(shortLabel(n.label), 11)}));
const byId = Object.fromEntries(nodes.map(n => [n.id, n]));
const edges = G.edges.filter(e => byId[e.source] && byId[e.target]);

function shortLabel(s) {
  return s.replace(/[（(][^（）()]*[）)]\s*$/, "").trim() || s;
}
function wrap(s, n) {
  const out = [];
  for (let i = 0; i < s.length; i += n) out.push(s.slice(i, i + n));
  return out.slice(0, 2);
}

// 简单力导向：斥力 + 弹簧 + 向心，固定迭代次数，跑完即静态渲染
for (let it = 0; it < 700; it++) {
  const k = 1 - it / 700;
  for (let i = 0; i < nodes.length; i++) for (let j = i+1; j < nodes.length; j++) {
    const a = nodes[i], b = nodes[j];
    let dx = b.x-a.x, dy = b.y-a.y, d2 = dx*dx+dy*dy || .01;
    const f = 6200 / d2;
    const d = Math.sqrt(d2);
    a.vx -= f*dx/d; a.vy -= f*dy/d; b.vx += f*dx/d; b.vy += f*dy/d;
  }
  for (const e of edges) {
    const a = byId[e.source], b = byId[e.target];
    let dx = b.x-a.x, dy = b.y-a.y, d = Math.hypot(dx,dy) || .01;
    const f = (d - 165) * 0.012;
    a.vx += f*dx/d; a.vy += f*dy/d; b.vx -= f*dx/d; b.vy -= f*dy/d;
  }
  for (const n of nodes) {
    n.vx += (W/2 - n.x) * 0.0025; n.vy += (H/2 - n.y) * 0.0025;
    n.x += n.vx * k * 1.4; n.y += n.vy * k * 1.4;
    n.vx *= 0.86; n.vy *= 0.86;
    n.x = Math.max(70, Math.min(W-70, n.x));
    n.y = Math.max(46, Math.min(H-70, n.y));
  }
}
// 去重叠：标签挂在点下方，纵向要比横向留更多
for (let p = 0; p < 80; p++) for (let i = 0; i < nodes.length; i++)
  for (let j = i+1; j < nodes.length; j++) {
    const a = nodes[i], b = nodes[j];
    let dx = b.x-a.x, dy = b.y-a.y, d = Math.hypot(dx,dy) || .01;
    const min = a.r + b.r + 40;
    if (d < min) { const push = (min-d)/2; a.x -= push*dx/d; a.y -= push*dy/d;
                   b.x += push*dx/d; b.y += push*dy/d; }
  }

// 归一化：把整块搬进画布中央，避免挤在角落
(function norm() {
  const xs = nodes.map(n => n.x), ys = nodes.map(n => n.y);
  const x0 = Math.min(...xs), x1 = Math.max(...xs);
  const y0 = Math.min(...ys), y1 = Math.max(...ys);
  const w = Math.max(1, x1-x0), h = Math.max(1, y1-y0);
  const s = Math.min((W-260)/w, (H-190)/h, 1.6);
  const cx = (x0+x1)/2, cy = (y0+y1)/2;
  nodes.forEach(n => { n.x = W/2 + (n.x-cx)*s; n.y = H/2 + (n.y-cy)*s; });
})();

const mk = (t, a) => { const el = document.createElementNS(NS, t);
  for (const k in a) el.setAttribute(k, a[k]); return el; };
const defs = mk("defs", {});
defs.innerHTML = `
  <marker id="ar" viewBox="0 0 10 10" refX="9.4" refY="5" markerWidth="5.5" markerHeight="5.5"
    orient="auto-start-reverse"><path d="M0,1 L9,5 L0,9 z" fill="#96a1ac"/></marker>
  <marker id="arw" viewBox="0 0 10 10" refX="9.4" refY="5" markerWidth="5.5" markerHeight="5.5"
    orient="auto-start-reverse"><path d="M0,1 L9,5 L0,9 z" fill="#a9987e"/></marker>`;
svg.appendChild(defs);

const gZoom = mk("g", {}); svg.appendChild(gZoom);
const gEdge = mk("g", {}), gNode = mk("g", {});
gZoom.append(gEdge, gNode);

let vt = {k:1, x:0, y:0};
const applyVT = () => gZoom.setAttribute("transform",
  `translate(${vt.x},${vt.y}) scale(${vt.k})`);

// 边：互反对各向一侧弯，悬空端走暖色虚线
const edgeEls = edges.map(e => {
  const a = byId[e.source], b = byId[e.target];
  const dx = b.x-a.x, dy = b.y-a.y, d = Math.hypot(dx,dy) || 1;
  let cx = (a.x+b.x)/2, cy = (a.y+b.y)/2;
  if (e.reciprocal) {
    const off = (e.id < e.reciprocal ? 1 : -1) * 17;
    cx += -dy/d*off; cy += dx/d*off;
  }
  const ua = Math.hypot(cx-a.x, cy-a.y) || 1, ub = Math.hypot(cx-b.x, cy-b.y) || 1;
  const sx = a.x + (cx-a.x)/ua*(a.r+2), sy = a.y + (cy-a.y)/ua*(a.r+2);
  const ex = b.x + (cx-b.x)/ub*(b.r+7), ey = b.y + (cy-b.y)/ub*(b.r+7);
  const line = mk("path", {
    d: `M${sx},${sy} Q${cx},${cy} ${ex},${ey}`, fill: "none",
    stroke: e.dangling ? "#a9987e" : (e.reciprocal ? "#a9987e" : "#96a1ac"),
    "stroke-width": e.dangling ? 1.35 : 1.2,
    "stroke-dasharray": e.dangling ? "4 4" : "none",
    "marker-end": e.dangling ? "url(#arw)" : (e.reciprocal ? "url(#arw)" : "url(#ar)"),
    opacity: e.reciprocal ? .55 : .72
  });
  line.dataset.base = line.getAttribute("opacity");
  gEdge.appendChild(line);
  const hit = mk("path", {d: `M${sx},${sy} Q${cx},${cy} ${ex},${ey}`,
    fill:"none", stroke:"transparent", "stroke-width":11, "pointer-events":"stroke"});
  gEdge.appendChild(hit);
  const lx = (sx + 2*cx + ex)/4, ly = (sy + 2*cy + ey)/4;
  const mid = mk("text", {x: lx, y: ly - 4, "font-size":10.5, fill:"#5d6a76",
    "text-anchor":"middle", opacity:0, stroke:"#fff", "stroke-width":3.5,
    "paint-order":"stroke", "font-family":"ui-monospace,Menlo,monospace"});
  mid.textContent = e.predicate;
  gEdge.appendChild(mid);
  hit.addEventListener("mouseenter", () => { mid.setAttribute("opacity", 1); });
  hit.addEventListener("mouseleave", () => { mid.setAttribute("opacity", 0); });
  return {e, line, mid, hit};
});

const nodeEls = nodes.map(n => {
  const g = mk("g", {class:"node fade", "data-id":n.id});
  const c = mk("circle", {cx:n.x, cy:n.y, r:n.r,
    fill: n.built ? "#2f9d78" : "#fff", stroke: n.built ? "#2f9d78" : "#a9987e",
    "stroke-width": n.built ? 0 : 1.5, "stroke-dasharray": n.built ? "none" : "3 3"});
  g.appendChild(c);
  const top = n.y + n.r + 15;
  n.lines.forEach((ln, i) => {
    const t = mk("text", {x:n.x, y: top + i*14, "text-anchor":"middle", class:"lab",
      stroke:"#fbfcfd", "stroke-width":3, "paint-order":"stroke"});
    t.textContent = ln;
    g.appendChild(t);
  });
  g.addEventListener("mouseenter", () => { if (!pinned) focus(n); cur = n; });
  g.addEventListener("mouseleave", () => { if (!pinned) { focus(null); cur = null; } });
  g.addEventListener("click", ev => { ev.stopPropagation(); pin(n); });
  enableDrag(g, n);
  gNode.appendChild(g);
  return {n, c, g};
});

let pinned = null, cur = null;

function pin(n) {
  if (pinned === n) { pinned = null; focus(cur); return; }
  pinned = n; focus(n);
}

const ptitle = document.getElementById("ptitle");
const psub = document.getElementById("psub");
const pbody = document.getElementById("pbody");

function focus(n) {
  if (!n) {
    edgeEls.forEach(({line, mid}) => { line.setAttribute("opacity", line.dataset.base || .72);
      mid.setAttribute("opacity", 0); });
    nodeEls.forEach(({g}) => g.classList.remove("dim"));
    ptitle.textContent = "选择一个节点";
    psub.textContent = `${M.nodes} 个端点 · ${M.edges} 条边`;
    pbody.innerHTML = `<p>这张图只画关系：节点位置没有含义，边的方向遵循卡里的谓词方向。</p>
      <div class="note">互反对是同一事实的两种说法（甲—p→乙 与 乙—q→甲），两侧各画一条，
      不折叠。悬空端点用空心虚线点表示，目前 ${M.dangling_targets} 个。</div>
      <p>另有 ${M.cards - M.nodes} 张卡没有任何关系边，不在本图，可在知识图谱页底部看到。</p>`;
    return;
  }
  const mine = edgeEls.filter(({e}) => e.source === n.id || e.target === n.id);
  // 只高亮，不贴谓词：五条边同时贴会把五个 attested_at 叠在枢纽口，
  // 谓词改成悬停单条边才显示（命中区在每条边上加宽过）
  edgeEls.forEach(({e, line, mid}) => {
    const on = mine.some(m => m.e === e);
    line.setAttribute("opacity", on ? .95 : .10);
    line.setAttribute("stroke-width", on ? 1.8 : 1.2);
    mid.setAttribute("opacity", 0);
  });
  const nb = new Set([n.id]);
  mine.forEach(({e}) => { nb.add(e.source); nb.add(e.target); });
  nodeEls.forEach(({n:m, g}) => { if (!nb.has(m.id)) g.classList.add("dim"); });
  // 互反对是同一条事实的两侧：面板只列一次，优先留「从本节点出发」的那条
  const seen = new Set();
  const listed = [];
  mine.forEach(it => {
    const e = it.e;
    if (!e.reciprocal) { listed.push(it); return; }
    const key = [e.source, e.target].sort().join("|");
    if (seen.has(key)) return;
    seen.add(key);
    listed.push(mine.find(x => x.e.source === n.id &&
      [x.e.source, x.e.target].sort().join("|") === key) || it);
  });
  const rows = listed.map(({e}) => {
    const out = e.source === n.id;
    const other = out ? byId[e.target] : byId[e.source];
    const lab = other ? other.label : e.target;
    return out
      ? `<div class="rel"><span class="p">此卡</span><span class="dir">—</span>
         <span class="pr">${e.predicate}</span><span class="dir">→</span>
         <span>${lab}</span></div>`
      : `<div class="rel"><span>${lab}</span><span class="dir">—</span>
         <span class="pr">${e.predicate}</span><span class="dir">→</span>
         <span class="p">此卡</span></div>`;
  }).join("") || `<div class="note">此节点没有边。</div>`;
  ptitle.textContent = n.label;
  psub.textContent = `${n.type || "未建卡"} · ${n.id}`;
  pbody.innerHTML = `<h4>关系（${listed.length}）</h4>` + rows;
}

document.getElementById("statline").innerHTML = [
  `<b>${M.cards}</b> 张卡`,
  `<b>${M.nodes}</b> 个端点`,
  `<b>${M.edges}</b> 条唯一边（<b>${M.independent_facts}</b> 条独立事实 · <b>${M.reciprocal_pairs}</b> 对互反对）`,
  `<b>${M.dangling_targets}</b> 个悬空端点`,
  `<b>${M.placeholder_rows}</b> 行占位`
].join('<span class="sep">·</span>');

// 缩放 / 平移
function toSvg(e) {
  const p = svg.createSVGPoint(); p.x = e.clientX; p.y = e.clientY;
  return p.matrixTransform(svg.getScreenCTM().inverse());
}
svg.addEventListener("wheel", ev => {
  ev.preventDefault();
  const p = toSvg(ev);
  const k2 = Math.max(.4, Math.min(3.2, vt.k * (ev.deltaY < 0 ? 1.1 : .91)));
  vt.x = p.x - (p.x - vt.x) * (k2 / vt.k);
  vt.y = p.y - (p.y - vt.y) * (k2 / vt.k);
  vt.k = k2; applyVT();
}, {passive:false});

let pan = null;
svg.addEventListener("pointerdown", ev => {
  if (ev.button !== 0) return;
  pan = {x: ev.clientX, y: ev.clientY, vx: vt.x, vy: vt.y};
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
svg.addEventListener("click", () => { pinned = null; focus(null); });

function enableDrag(g, n) {
  g.addEventListener("pointerdown", ev => {
    if (ev.button !== 0) return;
    ev.stopPropagation();
    g.setPointerCapture(ev.pointerId);
    const move = e2 => {
      const p = toSvg(e2);
      n.x = (p.x - vt.x) / vt.k; n.y = (p.y - vt.y) / vt.k;
      applyVT();
      redraw();
    };
    const up = () => { g.removeEventListener("pointermove", move);
                       g.removeEventListener("pointerup", up); };
    g.addEventListener("pointermove", move);
    g.addEventListener("pointerup", up);
  });
}

// 拖动后重画边：位置变了，曲线也要跟着走
function redraw() {
  edgeEls.forEach(({e, line, mid, hit}) => {
    const a = byId[e.source], b = byId[e.target];
    const dx = b.x-a.x, dy = b.y-a.y, d = Math.hypot(dx,dy) || 1;
    let cx = (a.x+b.x)/2, cy = (a.y+b.y)/2;
    if (e.reciprocal) {
      const off = (e.id < e.reciprocal ? 1 : -1) * 17;
      cx += -dy/d*off; cy += dx/d*off;
    }
    const ua = Math.hypot(cx-a.x, cy-a.y) || 1, ub = Math.hypot(cx-b.x, cy-b.y) || 1;
    const sx = a.x + (cx-a.x)/ua*(a.r+2), sy = a.y + (cy-a.y)/ua*(a.r+2);
    const ex = b.x + (cx-b.x)/ub*(b.r+7), ey = b.y + (cy-b.y)/ub*(b.r+7);
    const dp = `M${sx},${sy} Q${cx},${cy} ${ex},${ey}`;
    line.setAttribute("d", dp);
    if (hit) hit.setAttribute("d", dp);
    mid.setAttribute("x", (sx + 2*cx + ex)/4);
    mid.setAttribute("y", (sy + 2*cy + ey)/4 - 4);
  });
  nodeEls.forEach(({n, g}) => {
    g.querySelector("circle").setAttribute("cx", n.x);
    g.querySelector("circle").setAttribute("cy", n.y);
    const top = n.y + n.r + 15;
    g.querySelectorAll("text").forEach((t, i) => {
      t.setAttribute("x", n.x); t.setAttribute("y", top + i*14);
    });
  });
}

function fitView() {
  const box = svg.getBoundingClientRect();
  if (!box.width) return;
  let b;
  try { b = gZoom.getBBox(); } catch (e) { b = null; }
  if (!b || b.width < 40) { applyVT(); return; }
  const k = Math.min((box.width - 40) / b.width, (box.height - 36) / b.height);
  vt.k = Math.max(.45, Math.min(1.5, k));
  vt.x = box.width / 2 - (b.x + b.width / 2) * vt.k;
  vt.y = box.height / 2 - (b.y + b.height / 2) * vt.k;
  applyVT();
}

document.getElementById("q").addEventListener("input", e => {
  const q = e.target.value.trim().toLowerCase();
  nodeEls.forEach(({n, g}) => {
    const hit = !q || (n.label + " " + (n.type || "")).toLowerCase().includes(q);
    if (!hit) g.classList.add("dim"); else g.classList.remove("dim");
  });
});
document.getElementById("reset").addEventListener("click", () => {
  document.getElementById("q").value = "";
  pinned = null; cur = null; focus(null); fitView();
});
window.addEventListener("resize", () => fitView());

focus(null);
fitView();
// 字体落定、侧栏宽度稳定后再校正一次，否则会偏出一截
window.addEventListener("load", fitView);
requestAnimationFrame(() => requestAnimationFrame(fitView));
</script></body></html>
""".replace("__DATA__", data)



# ---------- 主流程 ----------

def run(units: Path, boundary: Path) -> tuple[dict, dict]:
    rules = yaml.safe_load(boundary.read_text(encoding="utf-8"))
    res = collect(units, rules.get("predicate_bounds") or {})
    return res, build_graph(res)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--units", default=str(UNITS))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--check", action="store_true", help="不写盘，只比对")
    ap.add_argument("--no-scaffold", action="store_true",
                    help="不自动生成待建卡骨架（默认生成）")
    a = ap.parse_args()

    res, g = run(Path(a.units), BOUNDARY)
    out = Path(a.out)
    files = {
        "relations.json": json.dumps({"meta": g["meta"], "relations": res["relations"]},
                                     ensure_ascii=False, indent=2) + "\n",
        "graph.json": json.dumps(g, ensure_ascii=False, indent=2) + "\n",
        "graph.html": html(g),
        "relation-report.md": report(res, g),
        "dangling-queue.yml": queue_text(res),
    }

    if a.check:
        drift = []
        for name, text in files.items():
            p = out / name
            if not p.exists():
                drift.append(f"{name} 不存在")
            elif p.read_text(encoding="utf-8") != text:
                drift.append(f"{name} 与输入不一致")
        if drift:
            print("关系导出已过时：")
            for d in drift:
                print("  -", d)
            print("重跑：python scripts/export_relations.py")
            return 1
        print(f"关系导出与卡一致（{len(files)} 个产物均无漂移）")
        return 0

    out.mkdir(parents=True, exist_ok=True)
    for name, text in files.items():
        (out / name).write_text(text, encoding="utf-8")
    qpath = out / "dangling-queue.yml"

    if not a.no_scaffold and res["dangling"]:
        try:
            import scaffold_pending as SP
            rows = SP.build_all(SP.load_queue(qpath))
            made = [r for r in rows if r["action"] == "create"]
            if made:
                print(f"待建卡骨架：新建 {len(made)} 张 → " +
                      "、".join(str(r["path"].relative_to(ROOT)) for r in made))
            else:
                print(f"待建卡骨架：{len(rows)} 个悬空端点均已有骨架，未覆盖")
        except Exception as e:  # 骨架失败不该拖垮导出本身
            print(f"待建卡骨架：跳过（{type(e).__name__}: {e}）")

    m = g["meta"]
    print(f"卡 {m['cards']} · 唯一边 {m['edges']} · 独立事实 {m['independent_facts']} · "
          f"互反对 {m['reciprocal_pairs']} · 节点 {m['nodes']} · "
          f"悬空 {m['dangling_targets']} · 占位行 {m['placeholder_rows']}")
    print(f"未登记谓词 {sum(1 for e in res['relations'] if not e['predicate_registered'])} 条；"
          f"行号越界 {len(res['bad_span'])} 条")
    print("输出：", ", ".join(str(out / n) for n in files))
    return 0


if __name__ == "__main__":
    sys.exit(main())
