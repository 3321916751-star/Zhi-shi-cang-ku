#!/usr/bin/env python3
"""证据门禁：9 列是否成立、引文是否真的在卡里、在原件里、字段是否存在。

与 verify_quotes.py 的分工：
  verify_quotes  查「卡里引文是否存在于原件」
  check_evidence 查「证据行是否配得上这张卡」——字段、来源、引文三者必须对得上

ERROR 才算不通过；WARN 要能逐条解释。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ku_parse as K  # noqa: E402
from verify_quotes import Doc, load_registry, strip_ws  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
UNITS = ROOT / "04-knowledge" / "units"
EVID = ROOT / "04-knowledge" / "evidence"
CONFIG = ROOT / "00-config" / "evidence-adaptation.yaml"

COLUMNS = ["evidence_id", "ku_id", "field", "source_id", "source_span",
           "original_quote", "claim_scope", "independence_group", "accessed_date"]

LEVEL = {
    "EVID.COLUMNS": "E",
    "EVID.ID_FORMAT": "E",
    "EVID.ID_DUP": "E",
    "EVID.KU_MISSING": "E",
    "EVID.KU_MISMATCH": "E",
    "EVID.FIELD_UNKNOWN": "E",
    "EVID.SOURCE_MISMATCH": "E",
    "EVID.QUOTE_NOT_IN_CARD": "E",
    "EVID.QUOTE_NOT_IN_SOURCE": "E",
    "EVID.SCOPE_INVALID": "E",
    "EVID.GROUP_INVALID": "E",
    "EVID.SPAN_MISMATCH": "W",
    "EVID.UNCOVERED_QUOTE": "W",
    "EVID.ACCESSED_MISSING": "W",
    "EVID.NO_TABLE": "W",
    "EVID.REVIEW_MISSING": "W",
    "EVID.REVIEW_ORPHAN": "W",
    "EVID.REVIEW_UNKNOWN_CLAIM": "E",
    "EVID.REVIEW_STANCE_INVALID": "E",
    "EVID.REVIEW_DUP": "E",
    "EVID.EDITORIAL_KIND": "E",
    "EVID.EDITORIAL_NO_REASON": "E",
    "EVID.EDITORIAL_UNKNOWN_FIELD": "E",
    "EVID.EDITORIAL_CLAIMED": "E",
    "EVID.EDITORIAL_ORPHAN": "E",
}

STANCES = {"supported", "partial", "unsupported", "unverifiable", "not_a_factual_claim"}


def load_review() -> dict[str, dict]:
    p = EVID / "_review.yml"
    if not p.exists():
        return {}
    data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    return {str(k): (v or {}) for k, v in (data.get("reviews") or {}).items()}


def load_cfg() -> dict:
    return yaml.safe_load(CONFIG.read_text(encoding="utf-8"))


def card_fields(card: K.Card) -> set[str]:
    """卡上真实存在的「字段组/项目」集合。"""
    out: set[str] = set()
    for sec in card.sections:
        if sec.level != 3 or "关系" in sec.title:
            continue
        for t in sec.tables:
            for row in t.rows:
                if not row or not row[0] or row[0] == "项目":
                    continue
                out.add(f"{sec.title}/{row[0]}")
    return out


def card_quote_keys(card: K.Card) -> set[tuple[str, str]]:
    keys = set()
    for q in card.quotes():
        keys.add((K.normalize(str(q.get("source_span") or "")),
                  K.normalize(str(q.get("text") or ""))))
    return keys


def check(doc_id: str | None = None) -> tuple[list[dict], dict]:
    cfg = load_cfg()
    registry = load_registry()
    scopes = set(cfg["claim_scope_levels"].keys())
    groups = set(cfg["independence_groups"].keys())
    groups |= {"book_" + d for d in registry}
    cards: dict[str, K.Card] = {}
    for p in K.iter_cards(UNITS):
        c = K.parse(p)
        if c.lineage != "pnp":
            continue
        cards[p.relative_to(UNITS).as_posix()] = c

    rows: list[dict] = []
    seen_ids: dict[str, str] = {}
    covered: dict[str, set[tuple[str, str]]] = {k: set() for k in cards}
    touched = [k for k in cards if doc_id is None or cards[k].sources and
               str((cards[k].sources[0].get("evidence_ref") or {}).get("doc_id")) == doc_id]

    # 原件索引按字符建表，代价不低。只为本轮真正要查的卡建 Doc，
    # 否则反向自检查一张卡也要把十九章原文全读一遍。
    needed = {str((cards[k].sources[0].get("evidence_ref") or {}).get("doc_id") or "")
              for k in touched if cards[k].sources}
    docs = {k: Doc(v) for k, v in registry.items() if k in needed}

    # 判读台账全库共用一份，只读一次。放在卡循环里会让每卡重解析整份台账，
    # 台账随章节增长后门禁耗时按卡数线性放大（165 卡时单次检查从毫秒级涨到 45 秒）。
    reviews = load_review()

    for ku in sorted(touched):
        card = cards[ku]
        ev_path = EVID / Path(ku).parent / f"{Path(ku).stem}.yaml"
        found: list[dict] = []

        def add(code: str, msg: str) -> None:
            found.append({"code": code, "message": msg})

        if not ev_path.exists():
            try:
                _shown = ev_path.relative_to(ROOT).as_posix()
            except ValueError:
                _shown = f"04-knowledge/evidence/{Path(ku).parent}/{Path(ku).stem}.yaml"
            add("EVID.NO_TABLE", f"缺证据表 {_shown}")
            rows.append({"ku_id": ku, "findings": found})
            continue

        data = yaml.safe_load(ev_path.read_text(encoding="utf-8")) or {}
        if str(data.get("ku_id") or "") != ku:
            add("EVID.KU_MISMATCH", f"证据表 ku_id=`{data.get('ku_id')}` 与文件位置 `{ku}` 不一致")
        doc_ids = {str((s.get("evidence_ref") or {}).get("doc_id") or "") for s in card.sources}
        fields = card_fields(card)
        qkeys = card_quote_keys(card)
        doc = docs.get(next(iter(doc_ids), ""))
        seqs: list[int] = []

        items = data.get("evidence") or []
        if not items:
            add("EVID.COLUMNS", "证据表为空：这张卡没有任何证据行")
        for i, r in enumerate(items, 1):
            if not isinstance(r, dict):
                add("EVID.COLUMNS", f"第 {i} 条不是映射")
                continue
            # ku_id 与 independence_group 允许在表头声明一次、行级继承：
            # 一个文件只服务一张卡、一个来源组，逐行重复 46 次只会制造抄写错误。
            r = dict(r)
            for k in ("ku_id", "independence_group"):
                if not r.get(k) and data.get(k):
                    r[k] = data[k]
            missing = [c for c in COLUMNS if c not in r]
            extra = [c for c in r if c not in COLUMNS]
            if missing:
                add("EVID.COLUMNS", f"第 {i} 条缺列：{missing}")
            if extra:
                add("EVID.COLUMNS", f"第 {i} 条多列：{extra}")
            if missing:
                continue

            eid = str(r["evidence_id"] or "")
            m = re.fullmatch(r"evd-([a-z0-9-]+)-(\d{3})", eid)
            if not m:
                add("EVID.ID_FORMAT", f"第 {i} 条 evidence_id=`{eid}` 不符合 evd-<slug>-<NNN>")
            else:
                seqs.append(int(m.group(2)))
                if m.group(1) != Path(ku).stem:
                    add("EVID.ID_FORMAT", f"{eid} 的 slug 与卡名 `{Path(ku).stem}` 不一致")
            if eid in seen_ids:
                add("EVID.ID_DUP", f"{eid} 与 {seen_ids[eid]} 重号")
            seen_ids[eid] = ku

            f = str(r["field"] or "")
            if not f:
                add("EVID.FIELD_UNKNOWN", f"{eid} 的 field 为空：未登记支持哪个字段")
            elif f not in fields:
                add("EVID.FIELD_UNKNOWN", f"{eid} 的 field=`{f}` 在卡上找不到（组或项目名不符）")

            sid = str(r["source_id"] or "")
            if sid not in doc_ids:
                add("EVID.SOURCE_MISMATCH", f"{eid} 的 source_id=`{sid}` 不等于卡 sources 的 doc_id {sorted(doc_ids)}")

            quote = str(r["original_quote"] or "")
            span = str(r["source_span"] or "")
            if not strip_ws(quote):
                add("EVID.QUOTE_NOT_IN_CARD", f"{eid} 的 original_quote 为空")
            else:
                if (K.normalize(span), K.normalize(quote)) not in qkeys:
                    add("EVID.QUOTE_NOT_IN_CARD",
                        f"{eid} 的引文与 span 在卡里没有对应项：证据表不许自造引文")
                covered[ku].add((K.normalize(span), K.normalize(quote)))
                if doc is not None:
                    hits = doc.locate(quote)
                    if not hits:
                        add("EVID.QUOTE_NOT_IN_SOURCE", f"{eid} 引文在原件中找不到")
                    else:
                        start, end = hits[0]
                        nums = [int(x) for x in re.findall(r"L(\d+)", span)]
                        if nums and not any(start - 2 <= c <= end + 2 for c in nums):
                            add("EVID.SPAN_MISMATCH",
                                f"{eid} 声明 L{nums[0]}，实际出现在 L{start}")

            scope = str(r["claim_scope"] or "")
            if scope not in scopes:
                add("EVID.SCOPE_INVALID", f"{eid} 的 claim_scope=`{scope}` 不在五级之内")
            grp = str(r["independence_group"] or "")
            if grp not in groups:
                add("EVID.GROUP_INVALID", f"{eid} 的 independence_group=`{grp}` 未登记")

        if seqs and seqs != list(range(1, len(seqs) + 1)):
            add("EVID.SPAN_MISMATCH", f"evidence_id 编号不连续：{seqs}")

        # 判读台账：claim_ids 是证明力范围，写宽了就能虚增覆盖率，所以逐个回卡核对
        for r in items:
            if not isinstance(r, dict):
                continue
            eid = str(r.get("evidence_id") or "")
            rv = reviews.get(eid)
            if not rv:
                add("EVID.REVIEW_MISSING", f"{eid} 没有任何判读记录（_review.yml 缺条目）")
                continue
            stance = str(rv.get("stance") or "")
            if stance not in STANCES:
                add("EVID.REVIEW_STANCE_INVALID", f"{eid} 的 stance=`{stance}` 不在五级之内")
            claims = rv.get("claim_ids") or []
            if not claims:
                add("EVID.REVIEW_MISSING", f"{eid} 的 claim_ids 为空：没写它支持哪些字段")
            for c in claims:
                if str(c) not in fields:
                    add("EVID.REVIEW_UNKNOWN_CLAIM",
                        f"{eid} 的 claim_ids 含卡上不存在的字段 `{c}`（覆盖率不许这样虚增）")
            for k in ("claim_ids", "stance"):
                if k not in rv:
                    add("EVID.REVIEW_MISSING", f"{eid} 的判读记录缺 `{k}`")

        # 编纂判断登记（契约 §7.1）：登记不是豁免。三条都要能核——
        # 字段真实存在、kind 合法、有理由；且它不能同时又出现在证据里（那就是既当事实又当编纂）。
        claimed_fields = {str(r.get("field") or "") for r in items if isinstance(r, dict)}
        for r in items:
            if not isinstance(r, dict):
                continue
            rv_ = reviews.get(str(r.get("evidence_id") or "")) or {}
            for c in (rv_.get("claim_ids") or []):
                claimed_fields.add(str(c))
        for key, spec in (cfg.get("editorial_fields") or {}).items():
            ku_part, _, fpart = str(key).partition("#")
            if ku_part != ku:
                continue
            if not fpart or fpart not in fields:
                add("EVID.EDITORIAL_UNKNOWN_FIELD",
                    f"编纂登记 `{key}` 的字段在卡上不存在（组或项目名不符）")
            kind = str((spec or {}).get("kind") or "")
            if kind not in ("editorial_judgment", "declared_absent"):
                add("EVID.EDITORIAL_KIND",
                    f"编纂登记 `{key}` 的 kind=`{kind}` 不在 editorial_judgment / declared_absent 之内")
            if not str((spec or {}).get("reason") or "").strip():
                add("EVID.EDITORIAL_NO_REASON", f"编纂登记 `{key}` 没写 reason：无理由的豁免等于免检")
            if fpart in claimed_fields:
                add("EVID.EDITORIAL_CLAIMED",
                    f"`{fpart}` 既登记为编纂判断、又被证据行宣称支持——两者只能取一个")

        # 卡里有引文却没登记证据行：只警告，不判 E（先加账，不动账本）
        for span, quote in qkeys - covered[ku]:
            add("EVID.UNCOVERED_QUOTE", f"卡内引文未登记证据行（span={span[:12]}）")

        rows.append({"ku_id": ku, "findings": found})

    # 登记了却指向不存在的卡：这条最容易悄悄逃过检查，所以单独扫一遍
    for key in (cfg.get("editorial_fields") or {}):
        ku_part = str(key).partition("#")[0]
        if ku_part not in cards:
            rows.append({"ku_id": str(key),
                         "findings": [{"code": "EVID.EDITORIAL_ORPHAN",
                                       "message": f"编纂登记的卡 `{ku_part}` 不存在"}]})

    totals = {"E": 0, "W": 0, "I": 0}
    for row in rows:
        c = {"E": 0, "W": 0, "I": 0}
        for f in row["findings"]:
            lv = LEVEL.get(f["code"], "W")
            f["level"] = lv
            c[lv] += 1
            totals[lv] += 1
        row.update(c)
    return rows, totals


def main() -> int:
    doc_id = None
    if "--doc-id" in sys.argv:
        doc_id = sys.argv[sys.argv.index("--doc-id") + 1]
    rows, totals = check(doc_id)
    print("证据门禁：9 列 / 字段回卡 / 引文回原件 / 分类值合法\n")
    for row in rows:
        flag = "FAIL" if row["E"] else ("WARN" if row["W"] else "PASS")
        print(f"  [{flag}] {row['ku_id']:<44} E{row['E']} W{row['W']} I{row['I']}")
        for f in row["findings"]:
            if f["level"] == "E":
                print(f"         × {f['code']}: {f['message']}")
        for f in row["findings"]:
            if f["level"] == "W":
                print(f"         ! {f['code']}: {f['message']}")
    print(f"\n合计 {len(rows)} 张：ERROR {totals['E']} / WARN {totals['W']} / INFO {totals['I']}")
    return 1 if totals["E"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
