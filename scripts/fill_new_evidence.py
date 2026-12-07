#!/usr/bin/env python3
"""把缺口清单里 add_quote 的判读写进证据表与判读台账。

与 build_evidence 的分工：
  build_evidence 只生成可机械得到的 6 列，field / claim_scope 留空等判读；
  本脚本把 evidence-gap.yaml 里人工判定的 field / claim_scope / also 落到那 6 列旁边。

匹配键是 (source_span, original_quote)，不是 evidence_id：
  编号会随卡片引文增删而漂移，句子与行号不会。用 id 对位，早晚错位。
"""
from __future__ import annotations

import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ku_parse as K  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
EVID = ROOT / "04-knowledge" / "evidence"
GAP = ROOT / "03-processing" / "ch01-prehistory" / "evidence-gap.yaml"
REVIEW = EVID / "_review.yml"


def main() -> int:
    items = yaml.safe_load(GAP.read_text(encoding="utf-8")).get("items") or []
    rev = yaml.safe_load(REVIEW.read_text(encoding="utf-8")) or {}
    reviews = rev.get("reviews") or {}

    filled = new_rev = 0
    for it in items:
        if str(it.get("action")) != "add_quote":
            continue
        ku = str(it["ku"])
        p = EVID / Path(ku).parent / f"{Path(ku).stem}.yaml"
        data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
        key = (K.normalize(str(it["span"])), K.normalize(str(it["quote"])))
        for row in data.get("evidence") or []:
            if (K.normalize(str(row.get("source_span"))),
                    K.normalize(str(row.get("original_quote")))) != key:
                continue
            eid = str(row.get("evidence_id") or "")
            if not row.get("field"):
                row["field"] = str(it["field"])
                filled += 1
            if not row.get("claim_scope"):
                row["claim_scope"] = str(it.get("claim_scope") or "")
            if eid not in reviews:
                claims = [str(it["field"])] + [str(x) for x in (it.get("also") or [])]
                reviews[eid] = {
                    "claim_ids": claims,
                    "stance": "supported",
                    "note": str(it.get("why") or "").strip(),
                }
                new_rev += 1
        p.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=200),
                     encoding="utf-8")

    rev["reviews"] = reviews
    REVIEW.write_text(
        "# 证据判读台账（第一章）\n# 由 03-processing 人工判读；本文件是证据证明力范围的唯一真源。\n"
        + yaml.safe_dump(rev, allow_unicode=True, sort_keys=False, width=200),
        encoding="utf-8")
    print(f"证据行填 field {filled} 条；新建判读 {new_rev} 条（累计 {len(reviews)} 条）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
