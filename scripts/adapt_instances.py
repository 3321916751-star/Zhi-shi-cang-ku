"""批量适配具体知识元：跑门禁、判类型路由、算待建卡队列。

输入：若干卡片目录（只读，不修改原件）
输出：02-instance/instance-map.yaml        每张卡的机器适配结果
      02-instance/adaptation-matrix.md     人读矩阵与汇总
      02-instance/entity-backlog.md        悬空端点按入度排序的建卡队列
      02-instance/observed-relations.yaml  实测谓词与登记表的漂移检查
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import re
from pathlib import Path

import yaml

import check_instance as C
import ku_parse as K

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "02-instance"
SEV = {"E": "ERROR", "W": "WARN", "I": "INFO"}
TYPE_BY_DIR = {
    "person": "person", "persons": "person", "people": "person",
    "family": "family", "families": "family",
    "institution": "institution", "institutions": "institution",
    "place": "place", "places": "place",
    "work": "work", "works": "work",
    "publication": "publication", "publications": "publication",
    "archive": "archive", "archives": "archive",
    "term": "term", "terms": "term",
    "procedure": "procedure", "procedures": "procedure",
    "event": "event", "events": "event",
}


def routing_signals(card: K.Card, detector: dict) -> list[str]:
    """只在"著录该对象自身"的范围内找证据：frontmatter 的题名 + 名称/出版/版本类小节。"""
    scope = [str(card.fm.get("title") or ""), str(card.fm.get("name_en") or "")]
    for sec in card.sections:
        if any(k in sec.title for k in ("题名", "名称", "出版", "版本", "著录")):
            scope.append(sec.body[:4000])
    blob = "\n".join(scope)
    hits = []
    for sig in detector["signals"]:
        if sig.get("field"):
            if card.fm.get(sig["field"]) not in (None, "", [], {}):
                hits.append(sig["id"])
        elif re.search(sig["pattern"], blob, re.I):
            hits.append(sig["id"])
    return hits


def inbound_index(cards: list[K.Card], schema: dict
                  ) -> tuple[collections.Counter, dict[str, str], dict[str, collections.Counter]]:
    """返回 (按文件名计的入度, 文件名 -> 完整端点, 文件名 -> 类型票数)。

    入度按文件名合并（persons/x.md 与 ../persons/x.md 是同一张卡）。
    类型有两票来源：路径目录名（权重 2）、关系谓词的值域（权重 1）。
    谓词值域可用，是因为登记表里每个谓词都写了 domain/range。
    """
    preds = schema["predicates"]
    c: collections.Counter = collections.Counter()
    full: dict[str, str] = {}
    votes: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)

    def touch(target: str, predicate: str) -> None:
        if not target:
            return
        name = Path(target).name
        c[name] += 1
        full.setdefault(name, target)
        by_dir = infer_type(target)
        if by_dir != "未定":
            votes[name][by_dir] += 2
        p = preds.get(predicate) or {}
        for t in p.get("range") or []:
            if t in TYPE_BY_DIR.values():
                votes[name][t] += 1

    for card in cards:
        for r in card.fm_relations:
            touch(str(r.get("target") or ""), str(r.get("relation_type") or ""))
        for r in card.relation_rows():
            touch(r["target"], r["predicate"])
    return c, full, votes


def infer_type(name: str) -> str:
    for part in Path(name).parts[:-1][::-1]:
        if part.lower() in TYPE_BY_DIR:
            return TYPE_BY_DIR[part.lower()]
    return "未定"


def adapt(dirs: list[Path], schema: dict) -> dict:
    records, rejected, all_cards = [], [], []
    ctx_index = {}
    for d in dirs:
        for p in K.iter_cards(d):
            ctx_index[p.name] = p
    ctx = C.Context(schema=schema, index=ctx_index)

    for d in dirs:
        for p in K.iter_cards(d):
            card = K.parse(p)
            findings, meta = C.check(card, ctx)
            counts = C.summarize(findings)
            if card.lineage != "pnp":
                rejected.append({
                    "slug": card.slug, "path": str(p), "lineage": card.lineage,
                    "reason": "INFO-KU v2 血统：顶层键 " + "、".join(sorted(set(card.fm) - set(schema["types"]["required"]))[:6]),
                })
                continue
            all_cards.append(card)
            rec = {
                "slug": card.slug, "path": str(p),
                "type_declared": card.type,
                "type_routed": card.type,
                "routing_proposal": [],
                "routing_near_miss": [],
                "relations_table": len(card.relation_rows()),
                "relations_mirror": len(card.fm_relations),
                "sources": len(card.sources),
                "status_declared": meta.get("status_declared"),
                "status_ceiling": meta.get("status_ceiling"),
                "groups": meta.get("group_coverage", ""),
                "headings": meta.get("headings_matched", ""),
                "counts": counts,
                "findings": [f.as_dict() for f in findings],
            }
            for det in schema["type_routing"]["detectors"]:
                if card.type != det["from"]:
                    continue
                hits = routing_signals(card, det)
                if len(hits) >= det["min_signals"]:
                    rec["routing_proposal"].append({
                        "to": det["to"], "detector": det["id"],
                        "signals": hits, "action": det["action"],
                    })
                elif hits:
                    rec["routing_near_miss"].append({
                        "to": det["to"], "detector": det["id"],
                        "signals": hits, "need": det["min_signals"],
                    })
            records.append(rec)

    inb, full, votes = inbound_index(all_cards, schema)
    return {"cards": records, "rejected": rejected, "inbound": inb, "full": full,
            "votes": votes, "all": all_cards}


def observed_predicates(cards: list[K.Card]) -> collections.Counter:
    c = collections.Counter()
    for card in cards:
        for r in card.fm_relations:
            if r.get("relation_type"):
                c[str(r["relation_type"])] += 1
        for r in card.relation_rows():
            if r["predicate"]:
                c[r["predicate"]] += 1
    return c


def write_map(res: dict, schema: dict) -> None:
    payload = {
        "generated_by": "scripts/adapt_instances.py",
        "generated_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "do_not_edit": "脚本生成。原件未修改；这里只是判定，不是改写后的卡。",
        "contract": "02-instance/instance-schema.yaml",
        "cards": res["cards"],
        "rejected": res["rejected"],
    }
    (OUT / "instance-map.yaml").write_text(
        yaml.safe_dump(payload, allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")


def write_backlog(res: dict, schema: dict) -> None:
    inb = res["inbound"]
    full = res.get("full", {})
    votes = res.get("votes", {})

    def typ(name: str) -> str:
        v = votes.get(name)
        if v:
            return v.most_common(1)[0][0]
        return infer_type(full.get(name, name))

    present = {c.path.name for c in res["all"]}
    dangling = {k: v for k, v in inb.items() if k not in present}
    L = ["# 待建卡队列（悬空关系端点）", ""]
    L.append("> 脚本生成。按被引用次数排序：**被引用越多，越是别人论证的前提，越该先建**。")
    L.append(f"> 生成时间：{dt.datetime.now():%Y-%m-%d %H:%M}")
    L.append("")
    if not dangling:
        L.append("没有悬空端点。")
    else:
        L.append(f"共 {len(dangling)} 个端点没有对应卡片，合计被引用 {sum(dangling.values())} 次。")
        L.append("")
        L.append("| # | 端点 | 推断类型 | 被引用 | 引用者 |")
        L.append("|---:|---|---|---:|---|")
        order = sorted(dangling.items(), key=lambda kv: (-kv[1], kv[0]))
        for i, (name, n) in enumerate(order[:80], 1):
            who = []
            for card in res["all"]:
                tg = {Path(str(r.get("target") or "")).name for r in card.fm_relations}
                tg |= {Path(r["target"]).name for r in card.relation_rows() if r["target"]}
                if name in tg:
                    who.append(card.type + "/" + card.slug.split("-", 2)[-1][:24])
            L.append(f"| {i} | `{name}` | {typ(name)} | {n} | "
                     + "、".join(who[:3]) + " |")
        L.append("")
        by_type = collections.Counter(typ(n) for n in dangling)
        L.append("按推断类型：")
        L.append("")
        for t, n in by_type.most_common():
            L.append(f"- {t}：{n}")
        L.append("")
        L.append("> 推断类型来自两票：端点路径的目录名（权重 2）、关系谓词的值域（权重 1）。")
        L.append("> 只是排队用的近似值，建卡时仍按类型层判定。")
    (OUT / "entity-backlog.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def write_observed(res: dict, schema: dict) -> None:
    obs = observed_predicates(res["all"])
    registered = set(schema["predicates"])
    aliases = set(schema["predicate_aliases"])
    unreg = {k: v for k, v in obs.items() if k not in registered and k not in aliases}
    alias_used = {k: {"count": v, "should_be": schema["predicate_aliases"][k]}
                  for k, v in obs.items() if k in aliases}
    unused = sorted(p for p in registered if p not in obs)
    payload = {
        "generated_by": "scripts/adapt_instances.py",
        "generated_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "distinct": len(obs),
        "observed": dict(obs.most_common()),
        "unregistered": unreg,
        "alias_used": alias_used,
        "registered_but_unused": unused,
        "baseline_note": "登记表见 00-config/instance-adaptation.yaml relation_predicates",
    }
    (OUT / "observed-relations.yaml").write_text(
        yaml.safe_dump(payload, allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")


def write_matrix(res: dict, schema: dict, dirs: list[Path]) -> None:
    cards = res["cards"]
    L = ["# 具体知识元 · 适配矩阵", ""]
    L.append("> 脚本生成，勿手改。原件只读，未作任何改写。")
    L.append(f"> 生成时间：{dt.datetime.now():%Y-%m-%d %H:%M}　契约：`02-instance/instance-schema.yaml`")
    L.append("")
    tot = {"E": 0, "W": 0, "I": 0}
    for c in cards:
        for k in tot:
            tot[k] += c["counts"][k]
    passed = sum(1 for c in cards if not c["counts"]["E"])
    L.append("## 1 总览")
    L.append("")
    L.append(f"- 受检 PNP 卡：**{len(cards)}** 张，可入库（ERROR 0）：**{passed}** 张")
    L.append(f"- 拒收：**{len(res['rejected'])}** 份（另一血统）")
    L.append(f"- 判定合计：ERROR {tot['E']} / WARN {tot['W']} / INFO {tot['I']}")
    L.append("")
    L.append("## 2 逐卡")
    L.append("")
    L.append("| 卡 | 类型 | 关系 表/镜像 | 来源 | 状态 声明→上限 | 字段组 | E/W/I |")
    L.append("|---|---|---:|---:|---|---|---|")
    for c in cards:
        arrow = f"{c['status_declared']}→{c['status_ceiling']}"
        if c["status_declared"] == c["status_ceiling"]:
            arrow = f"{c['status_declared']}"
        L.append(f"| `{c['slug'][:44]}` | {c['type_declared']} | "
                 f"{c['relations_table']}/{c['relations_mirror']} | {c['sources']} | {arrow} | "
                 f"{c['groups']} | {c['counts']['E']}/{c['counts']['W']}/{c['counts']['I']} |")
    L.append("")
    L.append("「字段组」= 契约分组被覆盖的比例；「状态」= 声明值 → 结构上限（只差一级时略去）。")
    L.append("")

    # 校验码分布
    by_code = collections.defaultdict(set)
    for c in cards:
        for f in c["findings"]:
            by_code[f["code"]].add(c["slug"])
    L.append("## 3 判定分布")
    L.append("")
    L.append("| 码 | 级别 | 涉及卡数 | 含义 |")
    L.append("|---|---|---:|---|")
    for code, slugs in sorted(by_code.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        lvl = schema["checks"][code]["level"]
        L.append(f"| `{code}` | {SEV[lvl]} | {len(slugs)} | {schema['checks'][code]['meaning']} |")
    L.append("")

    # 类型路由
    L.append("## 4 类型路由候选")
    L.append("")
    props = [(c["slug"], p) for c in cards for p in c["routing_proposal"]]
    if not props:
        L.append("无候选。")
    else:
        L.append("| 卡 | 现类型 | 建议 | 命中信号 | 处理 |")
        L.append("|---|---|---|---|---|")
        for slug, p in props:
            L.append(f"| `{slug}` | {[c for c in cards if c['slug'] == slug][0]['type_declared']} | "
                     f"{p['to']} | " + "、".join(p["signals"]) + f" | {p['action']} |")
        L.append("")
        L.append("> 只提候选，不动卡。改类型会连带改字段组与必填项，须人工裁决后重建，")
        L.append("> 不在脚本里自动换（自动换等于替人作判断）。")
    near = [(c["slug"], c["type_declared"], p) for c in cards for p in c.get("routing_near_miss", [])]
    if near:
        L.append("")
        L.append("**未达阈值但命中部分信号**（边界案例，值得人工看一眼）：")
        L.append("")
        L.append("| 卡 | 现类型 | 候选 | 命中 | 阈值 |")
        L.append("|---|---|---|---|---:|")
        for slug, t, p in near:
            L.append(f"| `{slug}` | {t} | {p['to']} | " + "、".join(p["signals"]) + f" | {p['need']} |")
    L.append("")

    # 拒收
    L.append("## 5 拒收清单")
    L.append("")
    if not res["rejected"]:
        L.append("无。")
    else:
        L.append("| 卡 | 血统 | 拒收原因 |")
        L.append("|---|---|---|")
        for r in res["rejected"]:
            L.append(f"| `{r['slug']}` | {r['lineage']} | {r['reason']} |")
        L.append("")
        L.append("> 这些卡引进了本契约禁止的顶层键（H1），与 PNP 卡不能并存于同一库。")
    L.append("")
    (OUT / "adaptation-matrix.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("dirs", nargs="*", default=[
        "D:/知识库/知识元分析/PNP-KU/知识元",
        "D:/知识库/知识元分析/INFO-KU/examples",
    ])
    args = ap.parse_args()
    schema = C.load_schema()
    dirs = [Path(d) for d in args.dirs if Path(d).exists()]
    missing = [d for d in args.dirs if not Path(d).exists()]
    for d in missing:
        print(f"跳过不存在的目录：{d}")

    res = adapt(dirs, schema)
    OUT.mkdir(parents=True, exist_ok=True)
    write_map(res, schema)
    write_matrix(res, schema, dirs)
    write_backlog(res, schema)
    write_observed(res, schema)

    tot = collections.Counter()
    for c in res["cards"]:
        tot.update(c["counts"])
    print("具体知识元适配完成：")
    print(f"  PNP 卡 {len(res['cards'])} 张（ERROR {tot['E']} / WARN {tot['W']} / INFO {tot['I']}）")
    print(f"  拒收 {len(res['rejected'])} 份（INFO-KU 血统）")
    print(f"  悬空端点 {len([k for k in res['inbound'] if k not in {c.path.name for c in res['all']}])} 个")
    print("  02-instance/instance-map.yaml")
    print("  02-instance/adaptation-matrix.md")
    print("  02-instance/entity-backlog.md")
    print("  02-instance/observed-relations.yaml")
    return 1 if tot["E"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
