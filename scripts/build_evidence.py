#!/usr/bin/env python3
"""从卡片生成证据表骨架（9 列），把「填证据」变成「判 field 与 claim_scope」。

输出：04-knowledge/evidence/<type>/<slug>.yaml

为什么只生成骨架而不是填满：
  evidence_id / ku_id / source_id / source_span / original_quote / independence_group
  这 6 列都能从卡片与来源登记表机械得到，不需要判断。
  剩下 field 与 claim_scope 两列必须靠人读原文判——脚本给不了，给就是猜。

幂等：重跑不覆盖已填的 field / claim_scope；卡里新增引文则追加行，编号接续。
"""
from __future__ import annotations

import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ku_parse as K  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
UNITS = ROOT / "04-knowledge" / "units"
EVID = ROOT / "04-knowledge" / "evidence"
CONFIG = ROOT / "00-config" / "evidence-adaptation.yaml"

HEADER = """\
# 证据表 · {slug}
# 生成：scripts/build_evidence.py（evidence_id / source_id / source_span / original_quote 不要手改）
# 手填：field =「<字段组>/<项目>」，claim_scope = 五级之一
# 空 field 或空 claim_scope 视为未登记，check_evidence.py 报 E。
"""


def load_group(doc_id: str) -> str:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    cur = (cfg.get("current_batch") or {}).get(doc_id) or {}
    return str(cur.get("group") or f"book_{doc_id}")


def key_of(src_id: str, span: str, quote: str) -> str:
    return f"{src_id}|{K.normalize(span)}|{K.normalize(quote)}"


def existing_rows(path: Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    out = {}
    for row in data.get("evidence") or []:
        if not isinstance(row, dict):
            continue
        k = key_of(row.get("source_id") or "", row.get("source_span") or "",
                   row.get("original_quote") or "")
        out[k] = row
    return out


def next_seq(rows: dict[str, dict]) -> int:
    n = 0
    for row in rows.values():
        eid = str(row.get("evidence_id") or "")
        tail = eid.rsplit("-", 1)[-1]
        if tail.isdigit():
            n = max(n, int(tail))
    return n + 1


def load_fill(path: str | None) -> dict[str, dict[str, list[str]]]:
    """人工判读表：ku_id -> evidence_id -> [field, claim_scope]。"""
    if not path:
        return {}
    p = Path(path)
    if not p.is_absolute():
        p = ROOT / p
    data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    out: dict[str, dict[str, list[str]]] = {}
    for ku, rows in (data.get("fill") or {}).items():
        out[str(ku)] = {str(k): list(v) for k, v in (rows or {}).items()}
    return out


def build_card(card: Path, force: bool,
               fill: dict[str, dict[str, list[str]]] | None = None) -> tuple[Path, int, int]:
    """返回 (证据表路径, 新增行数, 保留行数)。"""
    fill = fill or {}
    c = K.parse(card)
    if not c.sources:
        raise SystemExit(f"{card.name}: 没有 sources，无法生成证据表")
    doc_ids = []
    for src in c.sources:
        ref = src.get("evidence_ref") or {}
        did = str(ref.get("doc_id") or "")
        if not did:
            raise SystemExit(f"{card.name}: 来源缺 evidence_ref.doc_id，先过 verify_quotes")
        doc_ids.append(did)
    if len(set(doc_ids)) > 1:
        raise SystemExit(f"{card.name}: 本章证据表要求单一 doc_id，实际 {sorted(set(doc_ids))}")

    doc_id = doc_ids[0]
    group = load_group(doc_id)
    rel = card.relative_to(UNITS).as_posix()
    out = EVID / card.parent.name / f"{card.stem}.yaml"
    out.parent.mkdir(parents=True, exist_ok=True)

    old = {} if force else existing_rows(out)
    seq = next_seq(old)
    rows, kept, added = [], 0, 0
    for q in c.quotes():
        span = str(q.get("source_span") or "")
        text = str(q.get("text") or "")
        k = key_of(doc_id, span, text)
        prev = old.get(k)
        if prev:
            eid = prev.get("evidence_id") or f"evd-{card.stem}-{seq:03d}"
            kept += 1
        else:
            eid = f"evd-{card.stem}-{seq:03d}"
            seq += 1
            added += 1
        # 已有值优先（重跑不覆盖人工填写）；其次用判读表；都没有就留空等门禁报 E
        f_field = str((prev or {}).get("field") or "")
        f_scope = str((prev or {}).get("claim_scope") or "")
        got = fill.get(rel, {}).get(eid)
        if got:
            if not f_field:
                f_field = str(got[0] or "")
            elif f_field != str(got[0] or ""):
                print(f"    ! 冲突 {eid}：证据表已填「{f_field}」，判读表写「{got[0]}」，保留证据表")
            if not f_scope:
                f_scope = str(got[1] or "")
            elif f_scope != str(got[1] or ""):
                print(f"    ! 冲突 {eid}：证据表已填「{f_scope}」，判读表写「{got[1]}」，保留证据表")
        elif fill.get(rel):
            print(f"    ? {eid} 不在判读表里（顺序可能漂移），field 留空")
        rows.append({
            "evidence_id": eid,
            "field": f_field,
            "source_id": doc_id,
            "source_span": span,
            "original_quote": text,
            "claim_scope": f_scope,
            "accessed_date": (prev or {}).get("accessed_date"),
        })

    body = {
        "schema_version": 1,
        "kind": "evidence-table",
        "ku_id": rel,
        "ku_type": c.type,
        "doc_id": doc_id,
        "independence_group": group,
        "evidence": rows,
    }
    text = HEADER.format(slug=card.stem) + yaml.safe_dump(
        body, allow_unicode=True, sort_keys=False, width=200)
    out.write_text(text, encoding="utf-8")
    return out, added, kept


def main() -> int:
    args = sys.argv[1:]
    force = "--force" in args
    fill_path = None
    if "--fill" in args:
        i = args.index("--fill")
        if i + 1 >= len(args):
            raise SystemExit("--fill 需要一个人工判读表路径")
        fill_path = args[i + 1]
    fill = load_fill(fill_path)
    cards = sorted(K.iter_cards(UNITS))
    if not cards:
        print("没有卡片")
        return 1
    ta = tk = 0
    for p in cards:
        out, added, kept = build_card(p, force, fill)
        ta += added
        tk += kept
        print(f"  {out.relative_to(ROOT).as_posix()}  +{added} 保留{kept}")
    print(f"\n共 {len(cards)} 张卡：新增 {ta} 行，保留已填 {tk} 行")
    print("下一步：python scripts/check_evidence.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
