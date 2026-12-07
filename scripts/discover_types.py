"""类型发现：从材料反推类型层缺什么。

不判卡片对错（那是 audit_boundary 的事），只回答三个问题：
  1. 每个类型在本章有多少需求、多少实卡？空着的类型属于「本章不需要」还是「需要但建不了」？
  2. 有哪些对象在原文里出现、却没有被候选抽取召回？——这暴露识别器的盲区，不是材料的问题。
  3. 词形建议与人工裁决在哪些地方不一致？——要改的是召回规则。

盲区检测有两条路子，都不靠猜：
  - 事件：由「年份 + 动作动词」表达，名词词形永远召不回（EVENT_VERB × YEAR）
  - 其他类型：用 boundary-rules.yaml 里登记的混淆对词形信号反查（如 博物馆/学院 → institution）

输出：05-audit/type-demand.yaml（机器）、05-audit/type-discovery.md（人读）
用法：python scripts/discover_types.py [--doc-id ch01-prehistory]
"""

from __future__ import annotations

import argparse
import collections
import datetime as dt
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "01-domain" / "ku-types.yaml"
RULES = ROOT / "00-config" / "boundary-rules.yaml"
UNITS = ROOT / "04-knowledge" / "units"
SOURCES = ROOT / "02-sources"
PROCESSING = ROOT / "03-processing"
OUT = ROOT / "05-audit"

EVENT_VERB = re.compile(r"(发现|发表|出版|总结|发掘|提出|创立|建立|命名)")
YEAR = re.compile(r"(\d{3,4}\s*年|公元前\s*\d+\s*年|\d{1,2}\s*世纪初)")
TAXON = re.compile(r"(能人|智人|直立人|直立猿人|尼安德特人|穴居人|原始人)")


def load_yaml(p: Path) -> dict:
    with p.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def dir_type_map() -> dict[str, str]:
    """目录名 -> 类型（persons -> person）。卡按目录放，统计必须走这个映射。"""
    reg = load_yaml(REGISTRY)
    return {Path((v.get("directory") or "").rstrip("/")).name: k
            for k, v in reg["types"].items() if v.get("directory")}


def signal_map() -> dict[str, list[str]]:
    """类型 -> 词形信号。信号写在别的类型的混淆对里（person 的 peer=institution 那条），
    语义是「出现这些词，更像 institution 而不是 person」，所以按 peer 归组。"""
    rules = load_yaml(RULES)
    out: dict[str, list[str]] = collections.defaultdict(list)
    for t in (rules.get("types") or {}).values():
        for pair in t.get("pairs") or []:
            for s in pair.get("signal") or []:
                if s not in out[pair["peer"]]:
                    out[pair["peer"]].append(s)
    return out


def collect(doc_id: str) -> dict:
    reg = load_yaml(REGISTRY)
    dir_type = dir_type_map()

    cards = collections.Counter()
    card_names = collections.defaultdict(list)
    if UNITS.exists():
        for p in sorted(UNITS.rglob("*.md")):
            t = dir_type.get(p.parent.name)
            if not t:
                continue  # 目录不在注册表里，属边界审计的事，这里不猜
            cards[t] += 1
            card_names[t].append(p.name)

    decisions: list[dict] = []
    for p in sorted(PROCESSING.glob("*/decisions.yaml")):
        d = load_yaml(p)
        for item in d.get("decisions") or []:
            item = dict(item)
            item["_doc"] = d.get("doc_id", p.parent.name)
            decisions.append(item)

    cpath = SOURCES / doc_id / "candidates.yaml"
    cands = load_yaml(cpath).get("candidates") or [] if cpath.exists() else []
    spath = SOURCES / doc_id / "segments.yaml"
    segs = load_yaml(spath).get("segments") or [] if spath.exists() else []

    return {"types": reg["types"], "cards": cards, "card_names": card_names,
            "decisions": decisions, "candidates": cands, "segments": segs}


def names_of(item: dict) -> list[str]:
    out = item.get("names") or ([item["name"]] if item.get("name") else [])
    return [str(x) for x in out] + [str(x) for x in (item.get("aliases") or [])]


def analyse(data: dict) -> dict:
    types = data["types"]
    cards = data["cards"]
    segs = data["segments"]
    cands = {c["name"]: c for c in data["candidates"]}

    decided_names = {n for d in data["decisions"] for n in names_of(d)}
    sig = signal_map()

    per_type = {}
    for tname, spec in types.items():
        acts = collections.Counter()
        for d in data["decisions"]:
            if d.get("type") == tname:
                acts[d.get("action", "?")] += 1
        hinted = [c for c in data["candidates"] if c.get("type_hint") == tname]
        uncovered = [c["name"] for c in hinted if c["name"] not in decided_names]

        # 词形信号反查：原文有信号词，但候选表里一条都没召回
        sig_hits = []
        for w in sig.get(tname, []):
            for s in segs:
                if w in (s.get("text") or ""):
                    sig_hits.append({"word": w, "segment": s["id"],
                                     "line": s.get("line"),
                                     "text": s["text"][:90]})
                    break

        per_type[tname] = {
            "zh": spec["zh"], "role": spec.get("role"),
            "cards": cards.get(tname, 0),
            "card_files": data["card_names"].get(tname, []),
            "candidates_hinted": len(hinted),
            "candidate_mentions": sum(c.get("mentions", 0) for c in hinted),
            "candidates_uncovered": uncovered,
            "decided": dict(acts),
            "signal_hits": sig_hits,
        }

    # 事件：时间 + 动词
    event_hits = []
    for s in segs:
        text = s.get("text") or ""
        if YEAR.search(text) and EVENT_VERB.search(text):
            event_hits.append({"segment": s["id"], "line": s.get("line"),
                               "verbs": sorted(set(EVENT_VERB.findall(text))),
                               "text": text[:90]})

    # 物种：被排除，却作行为主体
    taxon_hits = [{"segment": s["id"], "line": s.get("line"),
                   "terms": sorted(set(TAXON.findall(s["text"]))), "text": s["text"][:90]}
                  for s in segs if TAXON.search(s.get("text") or "")]
    excluded_taxon = sorted({n for d in data["decisions"] if d.get("action") == "exclude"
                            for n in names_of(d) if TAXON.fullmatch(n)})

    # 词形建议 vs 裁决
    disagree = []
    for d in data["decisions"]:
        t = d.get("type")
        if not t:
            continue
        for n in names_of(d):
            c = cands.get(n)
            if c and c.get("type_hint") and c["type_hint"] != t:
                disagree.append({"name": n, "hinted": c["type_hint"], "decided": t,
                                 "action": d.get("action"), "by": c.get("by", "")})

    # 子类使用率
    dir_type = dir_type_map()
    sub_used = collections.Counter()
    for p in (UNITS.rglob("*.md") if UNITS.exists() else []):
        if p.parent.name not in dir_type:
            continue
        m = re.search(r"^sub_type:\s*(\S+)", p.read_text(encoding="utf-8"), re.M)
        if m:
            sub_used[m.group(1)] += 1

    return {"per_type": per_type, "event_hits": event_hits, "taxon_hits": taxon_hits,
            "excluded_taxon": excluded_taxon, "disagree": disagree, "sub_used": dict(sub_used)}


def classify(tname: str, rec: dict, res: dict) -> tuple[str, str]:
    """空类型不是一种东西。四种状态，处置完全不同。"""
    if rec["cards"] > 0:
        return "active", "有实卡"
    if rec["candidates_uncovered"]:
        return "undecided", "有候选召回但无处置"
    if rec["candidates_hinted"] > 0:
        return "blocked", f"有候选 {rec['candidates_hinted']} 个，已处置但未建卡"
    if rec["decided"].get("defer") or rec["decided"].get("exclude"):
        return "blocked", "有需求，证据不足或被排除"
    if tname == "event" and res["event_hits"]:
        return "blind", "原文有事件，名词词形召不回"
    if rec["signal_hits"]:
        words = "、".join(sorted({h["word"] for h in rec["signal_hits"]}))
        return "blind", f"原文出现「{words}」，候选表未召回"
    return "unused", "本章材料未触及"


LABEL = {
    "unused": "**本章不需要**——材料里没有这类对象，不是缺口，不必补",
    "blocked": "**需要但建不了**——有需求，缺证据或缺书目，补材料即可",
    "undecided": "**召回但未裁决**——候选还挂在表里，必须给出处置",
    "blind": "**识别器盲区**——原文有这类对象，词形规则召不回",
}


def render(data: dict, res: dict, doc_id: str) -> str:
    L: list[str] = []
    a = L.append
    a("# 类型发现：本章材料反推出的类型需求")
    a("")
    a(f"> 生成：`scripts/discover_types.py --doc-id {doc_id}`　"
      f"{dt.datetime.now().strftime('%Y-%m-%d %H:%M')}　来源：`02-sources/{doc_id}`")
    a("> 只统计与归类，不做判断。数字可在 candidates.yaml / decisions.yaml / segments.yaml 复核。")
    a("")

    a("## 1 类型使用总表")
    a("")
    a("| 类型 | 角色 | 实卡 | 候选召回 | 建卡 | 缓建 | 排除 | 状态 |")
    a("|---|---|---:|---:|---:|---:|---:|---|")
    status = {}
    for tname, rec in res["per_type"].items():
        st, why = classify(tname, rec, res)
        status[tname] = (st, why)
        d = rec["decided"]
        a(f"| `{tname}` {rec['zh']} | {rec['role']} | {rec['cards']} | "
          f"{rec['candidates_hinted']} | {d.get('build', 0)} | {d.get('defer', 0)} | "
          f"{d.get('exclude', 0)} | {st} · {why} |")
    a("")

    a("## 2 空类型分四类，处置不同")
    a("")
    groups = collections.defaultdict(list)
    for t, (st, why) in status.items():
        if st != "active":
            groups[st].append((t, why))
    for st in ("blocked", "blind", "undecided", "unused"):
        if not groups.get(st):
            continue
        a(f"### {LABEL[st]}")
        a("")
        for t, why in groups[st]:
            a(f"- `{t}` {res['per_type'][t]['zh']}：{why}")
        a("")

    blind = [(t, r) for t, r in res["per_type"].items() if status[t][0] == "blind"]
    a("## 3 盲区证据")
    a("")
    a("空类型不都是缺口，但也不都该放过。判据是：原文里有没有这类对象的**词**，"
      "而候选表里一条都没召回。有词无候选，是召回规则的问题；无词，才是本章不需要。")
    a("")
    for t, rec in blind:
        a(f"### `{t}` {rec['zh']}")
        a("")
        if t == "event":
            a(f"整章 {len(res['event_hits'])} 段同时含年份与动作动词。事件不是名词，"
              "是「时间 + 动词」结构，按名词词形永远召不回。")
            a("")
            a("| 段落 | 行 | 动词 | 原文片段 |")
            a("|---|---|---|---|")
            for h in res["event_hits"][:10]:
                a(f"| `{h['segment']}` | L{h['line']} | {'、'.join(h['verbs'])} | {h['text']} |")
            a("")
        else:
            a("| 信号词 | 段落 | 行 | 原文片段 |")
            a("|---|---|---|---|")
            for h in rec["signal_hits"][:10]:
                a(f"| {h['word']} | `{h['segment']}` | L{h['line']} | {h['text']} |")
            a("")

    a("## 4 被排除的物种，仍是句子里的主体")
    a("")
    if res["taxon_hits"]:
        a(f"物种词出现在 **{len(res['taxon_hits'])} 段**；已按裁决排除："
          + ("、".join(f"`{x}`" for x in res["excluded_taxon"]) or "（无）"))
        a("")
        a("| 段落 | 行 | 物种 | 原文片段 |")
        a("|---|---|---|---|")
        for h in res["taxon_hits"][:8]:
            a(f"| `{h['segment']}` | L{h['line']} | {'、'.join(h['terms'])} | {h['text']} |")
        a("")
        a("排除的理由成立（物种不是设计对象），代价是这些句子里的动作没有主体端点："
          "「谁制造了工具」查不到答案。要么接受代价、正文保留文字，要么给物种一个收载位置"
          "（见 `00-config/boundary-rules.yaml` 的 discovery.proposals.P3）。")
        a("")
    else:
        a("本章未出现物种词。")
        a("")

    a("## 5 词形建议与人工裁决的分歧")
    a("")
    if res["disagree"]:
        a("候选被词形规则判成一个类型，人工裁成另一个。每种分歧都指向一条过宽或过窄的召回规则——"
          "要改的是 `scan_candidates.py` 的词表。")
        a("")
        a("| 候选 | 词形建议 | 实际裁决 | 处置 | 触发信号 |")
        a("|---|---|---|---|---|")
        for d in res["disagree"][:20]:
            a(f"| {d['name']} | {d['hinted']} | {d['decided']} | {d['action']} | {d['by']} |")
        a("")
        a(f"共 {len(res['disagree'])} 处。")
        a("")
    else:
        a("无分歧。")
        a("")

    a("## 6 子类使用率")
    a("")
    a("| 类型 | 子类总数 | 已用 | 用到的子类 |")
    a("|---|---:|---:|---|")
    for tname, spec in data["types"].items():
        lst = (spec.get("sub_types") or {}).get("list") or []
        if not lst:
            continue
        used = [s for s in res["sub_used"] if s in lst]
        a(f"| `{tname}` | {len(lst)} | {len(used)} | {'、'.join(used) or '—'} |")
    a("")
    a("子类空着不等于缺子类。第一章只用到 work 的 tool/weapon/vessel 与 term 的 "
      "periodization/craft_terminology，其余要等对应材料出现再验证，不能因为「表里有」就建卡凑数。")
    a("")

    a("## 7 待裁决")
    a("")
    for q in load_yaml(RULES).get("open_questions") or []:
        a(f"- **{q['id']}** {q['question']}")
    a("")
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--doc-id", default="ch01-prehistory")
    args = ap.parse_args()

    data = collect(args.doc_id)
    res = analyse(data)
    OUT.mkdir(parents=True, exist_ok=True)

    payload = {
        "generated_by": "scripts/discover_types.py",
        "generated_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "doc_id": args.doc_id,
        "types": {t: {**rec, "status": classify(t, rec, res)[0]}
                  for t, rec in res["per_type"].items()},
        "findings": {
            "event_blind_spot": {"segments": len(res["event_hits"]),
                                 "sample": res["event_hits"][:8]},
            "taxon_as_actor": {"segments": len(res["taxon_hits"]),
                               "excluded": res["excluded_taxon"],
                               "sample": res["taxon_hits"][:8]},
            "hint_vs_decision": res["disagree"],
            "sub_type_usage": res["sub_used"],
        },
    }
    (OUT / "type-demand.yaml").write_text(
        yaml.safe_dump(payload, allow_unicode=True, sort_keys=False, width=110),
        encoding="utf-8")
    (OUT / "type-discovery.md").write_text(render(data, res, args.doc_id), encoding="utf-8")

    print(f"05-audit/type-demand.yaml     类型 {len(res['per_type'])} 个")
    print(f"05-audit/type-discovery.md    事件段 {len(res['event_hits'])} · "
          f"物种段 {len(res['taxon_hits'])} · 词形分歧 {len(res['disagree'])}")
    for t, rec in res["per_type"].items():
        st, why = classify(t, rec, res)
        if st != "active":
            print(f"  {t:12s} {st:10s} {why}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
