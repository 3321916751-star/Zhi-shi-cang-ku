#!/usr/bin/env python3
"""状态派生：逐字段算，整卡取最低（手册 §6.4）。

    claim → evidence → field_status → card_status

这是证据层存在的理由：状态不再是作者手写的一句话，而是从证据表算出来的结果。
本脚本只读卡片与证据表，不改内容；--fix 才把派生结果写回 frontmatter。

一条硬规则：partial 按 unverified 计。只支持一半的引文，不能拿来说整句成立。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ku_parse as K  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
UNITS = ROOT / "04-knowledge" / "units"
EVID = ROOT / "04-knowledge" / "evidence"
CONFIG = ROOT / "00-config" / "evidence-adaptation.yaml"

ORDER = ["unverified", "source_backed", "partially_verified", "externally_verified"]

# 「本章未载」这类字段是资料限度的声明，不是待证的知识。要求它提供证据，
# 等于逼人给「没有」造一条证据——那是本系统最不该发生的事。
ABSENT = re.compile(r"未载|未给|未记|未提|未说明|未单独给出|本章未|不详|资料未载")


def worse(a: str, b: str) -> str:
    return a if ORDER.index(a) <= ORDER.index(b) else b


def field_rows(card: K.Card) -> list[tuple[str, str, str]]:
    """(field, 内容, 组名)。只取字段表，跳过关系表。"""
    out = []
    for sec in card.sections:
        if sec.level != 3 or "关系" in sec.title:
            continue
        for t in sec.tables:
            for row in t.rows:
                if not row or not row[0] or row[0] == "项目":
                    continue
                content = row[1] if len(row) > 1 else ""
                out.append((f"{sec.title}/{row[0]}", content, sec.title))
    return out


def load_evidence(ku: str) -> list[dict]:
    p = EVID / Path(ku).parent / f"{Path(ku).stem}.yaml"
    if not p.exists():
        return []
    data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    rows = []
    for r in data.get("evidence") or []:
        if isinstance(r, dict):
            r.setdefault("independence_group", data.get("independence_group"))
            rows.append(r)
    return rows


def load_reviews() -> dict[str, dict]:
    """证据行级判读：evidence_id -> {claim_ids, stance, note}。

    没有 _review.yml 时退化为「证据行只管自己的 field」，结果只会更严，不会更松。
    """
    p = EVID / "_review.yml"
    if not p.exists():
        return {}
    data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    return {str(k): (v or {}) for k, v in (data.get("reviews") or {}).items()}


def load_editorial() -> dict[str, dict]:
    """编纂判断字段：<ku>#<field> -> {kind, reason}（契约 §7.1）。

    这类字段原文不会有句，硬补引文只能靠曲解。登记它不是为了豁免，是换一种记账：
    不计入「有证据」，也不参与整卡降级。
    """
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8")) or {}
    out = {}
    for k, v in (cfg.get("editorial_fields") or {}).items():
        if isinstance(v, dict):
            out[str(k)] = {"kind": str(v.get("kind") or ""),
                           "reason": str(v.get("reason") or "")}
    return out


def derive_card(ku: str, reviews: dict[str, dict] | None = None,
                editorial: dict[str, dict] | None = None) -> dict:
    reviews = reviews if reviews is not None else load_reviews()
    editorial = editorial if editorial is not None else load_editorial()
    card = K.parse(UNITS / ku)
    ev = load_evidence(ku)

    # 一条证据支持哪些字段：优先看判读台账的 claim_ids，没有就只算它自己的 field。
    # 这是「一行证据支持五个字段」的落点——行数不虚增，覆盖范围却如实记下来。
    by_claim: dict[str, list[dict]] = {}
    for r in ev:
        eid = str(r.get("evidence_id") or "")
        rv = reviews.get(eid) or {}
        claims = rv.get("claim_ids") or ([r["field"]] if r.get("field") else [])
        for c in claims:
            by_claim.setdefault(str(c), []).append(
                {**r, "stance": str(rv.get("stance") or "supported")})

    fields, unsupported, absent, partial, editorials = [], [], [], [], []
    card_status = "source_backed"
    for field, content, _grp in field_rows(card):
        items = by_claim.get(field) or []
        ed = editorial.get(f"{ku}#{field}")
        is_absent = bool(ABSENT.search(content or ""))
        if ed:
            # 编纂判断 / 否定式记载：本来就不该有来源陈述。
            # 有证据反而是登记错了（该字段被当事实在证），交给 check_evidence.py 报 E。
            st = "editorial"
            (absent if ed["kind"] == "declared_absent" else editorials).append(field)
        elif is_absent:
            st = "source_backed"  # 资料限度声明不参与降级
            absent.append(field)
        elif not items:
            st = "unverified"
            unsupported.append(field)
        else:
            groups = {str(r.get("independence_group") or "") for r in items}
            bad_stance = [r for r in items
                          if r["stance"] in ("partial", "unsupported", "unverifiable")]
            if bad_stance:
                st = "unverified"
                partial.append(field)
            else:
                st = "partially_verified" if len(groups) >= 2 else "source_backed"
        fields.append({"field": field, "status": st, "evidence": len(items)})
        if st != "editorial":
            card_status = worse(card_status, st)

    declared = str(card.fm.get("evidence_status") or "")
    if unsupported:
        card_status = "unverified"
    delta = ""
    if declared and ORDER.index(declared) > ORDER.index(card_status):
        delta = "超声明"
    elif declared and ORDER.index(declared) < ORDER.index(card_status):
        delta = "可升级"

    return {
        "ku_id": ku,
        "type": card.type,
        "declared": declared,
        "derived": card_status,
        "delta": delta,
        "fields": fields,
        "unsupported": unsupported,
        "partial_supported": partial,
        "declared_absent": absent,
        "editorial": editorials,
        "evidence_rows": len(ev),
        "covered_fields": sum(1 for f in fields if f["evidence"]),
        "total_fields": len(fields),
    }


def main() -> int:
    as_json = "--json" in sys.argv
    fix = "--fix" in sys.argv
    reviews = load_reviews()
    editorial = load_editorial()
    results = [derive_card(p.relative_to(UNITS).as_posix(), reviews, editorial)
               for p in sorted(K.iter_cards(UNITS))]

    if as_json:
        print(json.dumps({"generated_by": "scripts/status.py", "cards": results},
                         ensure_ascii=False, indent=1))
        return 0

    print("状态派生：逐字段算，整卡取最低\n")
    tot_f = tot_cov = tot_decl = tot_uns = 0
    bad = 0
    for r in results:
        mark = {"超声明": "×", "可升级": "+", "": "="}[r["delta"]]
        print(f"  {mark} {r['ku_id']:<42} 声明 {r['declared'] or '—':<14} → 派生 {r['derived']}")
        # 「其余」按字段去重：未载/编纂 的标记数可能与「有证据」重叠
        # （一个字段既被证据支持，内容里又带一句「本章未记」），直接相加会超过字段总数。
        rest = r["total_fields"] - r["covered_fields"] - len(r["unsupported"])
        print(f"      字段 {r['covered_fields']}/{r['total_fields']} 有证据"
              f"（{r['evidence_rows']} 行）；其余 {rest} 条已声明"
              f"（未载标记 {len(r['declared_absent'])}、编纂 {len(r['editorial'])}）")
        if r["unsupported"]:
            bad += 1
            print(f"      无证据字段（{len(r['unsupported'])}）：" + "、".join(r["unsupported"]))
        tot_f += r["total_fields"]
        tot_cov += r["covered_fields"]
        tot_uns += len(r["unsupported"])
        # 三类互斥：有证据 / 无证据但已声明（编纂或未载）/ 无证据且未声明。
        # 分开算才不会出现「173+30≠202」这种看起来不自洽的账——
        # 有的字段既被证据支持，内容里又带一句「本章未记」，过去被算了两遍。
        tot_decl += r["total_fields"] - r["covered_fields"] - len(r["unsupported"])

    print(f"\n合计 {len(results)} 张：字段 {tot_cov}/{tot_f} 有证据（{tot_cov/max(tot_f,1):.0%}）")
    print(f"  有证据 {tot_cov} · 无证据但已声明（编纂判断／未载） {tot_decl} · "
          f"无证据且未声明 {tot_uns}　合计 {tot_cov + tot_decl + tot_uns}")
    over = [r for r in results if r["delta"] == "超声明"]
    print(f"超声明（声明高于派生）：{len(over)} 张；有无证据字段的卡：{bad} 张")

    if fix:
        print("\n--fix：把派生状态写回 frontmatter")
        for r in results:
            if not r["delta"]:
                continue
            p = UNITS / r["ku_id"]
            text = p.read_text(encoding="utf-8")
            new = re.sub(r"(?m)^evidence_status:.*$", f"evidence_status: {r['derived']}", text, count=1)
            if new != text:
                p.write_text(new, encoding="utf-8")
                print(f"  {r['ku_id']}: {r['declared']} → {r['derived']}")
    else:
        print("\n未改动任何卡片；确认无误会后可加 --fix 写回")
    return 1 if over else 0


if __name__ == "__main__":
    raise SystemExit(main())
