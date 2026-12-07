#!/usr/bin/env python3
"""按证据缺口处置表（evidence-gap.yaml）补引文、登记编纂判断。

分两步，不合并：
  --check   只校验：58 个字段是否都被处置、引文是否逐字命中原文、字段名是否真实存在
  --apply   写入：新引文追加到卡片、扩展 _review 的 claim_ids、登记 editorial_fields

为什么先 check 再 apply：
  引文一字之差就是编造。check 把「写得对不对」与「写进去」分开，
  这样出错时改的是清单（人工判断），不是卡（真源）。

只追加，不重排：新引文接在 cards 的 original_quotes 末尾，
已有 evidence_id 由 build_evidence 按 (span, quote) 匹配保留，不会因插入位置而错位。
"""
from __future__ import annotations

import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ku_parse as K  # noqa: E402
import status as ST  # noqa: E402
from verify_quotes import strip_ws  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
UNITS = ROOT / "04-knowledge" / "units"
EVID = ROOT / "04-knowledge" / "evidence"
CONFIG = ROOT / "00-config" / "evidence-adaptation.yaml"
GAP = ROOT / "03-processing" / "ch01-prehistory" / "evidence-gap.yaml"
RAW = ROOT / "02-sources" / "ch01-prehistory" / "raw.md"


def load_gap() -> list[dict]:
    d = yaml.safe_load(GAP.read_text(encoding="utf-8")) or {}
    return list(d.get("items") or [])


def raw_lines() -> list[str]:
    return RAW.read_text(encoding="utf-8").splitlines()


def quote_ok(quote: str, span: str, lines: list[str]) -> tuple[bool, str]:
    """引文是否逐字出现在声明行内。去空白比对，但不忽略任何实字。"""
    q = strip_ws(quote)
    if not q:
        return False, "引文为空"
    nums = [int(x) for x in __import__("re").findall(r"L(\d+)", span)]
    if not nums:
        return False, f"span=`{span}` 里没有行号"
    for n in nums:
        if 1 <= n <= len(lines) and q in strip_ws(lines[n - 1]):
            return True, ""
    # 报告最接近的一行，便于定位抄错的位置
    best, best_score = None, 0
    for n in nums:
        if not (1 <= n <= len(lines)):
            continue
        line = strip_ws(lines[n - 1])
        head = q[:12]
        if head and head in line:
            return False, f"L{n} 含开头「{head}」但整句不匹配（可能抄错中段或标点）"
        # 取最长公共前缀长度做近似度
        for k in range(min(len(q), len(line)), 0, -1):
            if q[:k] in line:
                best, best_score = n, k
                break
    if best:
        return False, f"L{best} 只匹配前 {best_score} 字：……{q[max(0,best_score-6):best_score]}｜{q[best_score:best_score+8]}……"
    return False, "声明的行内找不到该句"


def main() -> int:
    apply = "--apply" in sys.argv
    items = load_gap()
    lines = raw_lines()

    # 现状：哪些字段确实缺证据（只处置这些，防止把已有证据的字段误标成编纂）
    reviews = ST.load_reviews()
    editorial = ST.load_editorial()
    unsupported: dict[str, set[str]] = {}
    all_fields: dict[str, set[str]] = {}
    covered: dict[str, set[str]] = {}
    for p in sorted(K.iter_cards(UNITS)):
        rel = p.relative_to(UNITS).as_posix()
        r = ST.derive_card(rel, reviews, editorial)
        unsupported[rel] = set(r["unsupported"])
        all_fields[rel] = {f["field"] for f in r["fields"]}
        covered[rel] = {f["field"] for f in r["fields"] if f["evidence"]}

    errors: list[str] = []
    counted = 0
    for it in items:
        ku = str(it.get("ku") or "")
        field = str(it.get("field") or "")
        action = str(it.get("action") or "")
        counted += 1
        if ku not in all_fields:
            errors.append(f"卡不存在：{ku}")
            continue
        if field not in all_fields[ku]:
            errors.append(f"{ku} 上没有字段「{field}」（组或项目名不符）")
            continue
        # 只有 editorial / absent 需要「确实没被证据支持」这一条：
        # 它们是把字段从证据核算里摘出去，若字段本来有证据，那就是借登记逃降级。
        # add_quote / extend 本来就是去补证据的，补完之后自然「有证据」，不能据此拦。
        if action in ("editorial", "absent") and field in covered[ku]:
            errors.append(f"{ku} 的「{field}」已被证据支持，不该登记为编纂判断或未载")
        if action == "add_quote":
            ok, why = quote_ok(str(it.get("quote") or ""), str(it.get("span") or ""), lines)
            if not ok:
                errors.append(f"{ku} 「{field}」引文不通过：{why}")
            if not str(it.get("claim_scope") or ""):
                errors.append(f"{ku} 「{field}」add_quote 缺 claim_scope")
        elif action == "extend":
            if not str(it.get("via") or ""):
                errors.append(f"{ku} 「{field}」extend 缺 via（要挂到哪条已有证据）")
        elif action in ("editorial", "absent"):
            if not str(it.get("why") or "").strip():
                errors.append(f"{ku} 「{field}」登记编纂判断必须写 why")
            want = "declared_absent" if action == "absent" else "editorial_judgment"
            if str(it.get("kind") or "") != want:
                errors.append(f"{ku} 「{field}」action={action} 但 kind={it.get('kind')}")
        else:
            errors.append(f"{ku} 「{field}」action=`{action}` 不认识")

    # 反向：还有哪些缺证据字段没被处置
    handled = {(str(i.get("ku")), str(i.get("field"))) for i in items}
    # also 是「这条引文顺带支持的字段」，也算已处置——否则会被误报为漏项
    for i in items:
        for f in (i.get("also") or []):
            handled.add((str(i.get("ku")), str(f)))
    leftover = [(ku, f) for ku, fs in unsupported.items() for f in fs
                if (ku, f) not in handled]

    print(f"清单 {counted} 条；当前缺证据字段 {sum(len(v) for v in unsupported.values())} 个")
    by_action: dict[str, int] = {}
    for it in items:
        by_action[str(it.get("action"))] = by_action.get(str(it.get("action")), 0) + 1
    print("处置分布：" + "，".join(f"{k} {v}" for k, v in sorted(by_action.items())))
    if leftover:
        print(f"\n未处置的缺证据字段 {len(leftover)} 个：")
        for ku, f in leftover:
            print(f"  - {ku} :: {f}")
    if errors:
        print(f"\n不通过 {len(errors)} 条：")
        for e in errors:
            print(f"  × {e}")
    if errors or leftover:
        print("\n未写入任何文件")
        return 1
    print("\n清单自洽：字段存在、引文逐字命中、处置方式合法")

    if not apply:
        print("加 --apply 才写入")
        return 0

    # ---- 写入 ----
    # 1) 卡片追加新引文
    added: dict[str, int] = {}
    for it in items:
        if str(it.get("action")) != "add_quote":
            continue
        ku = str(it["ku"])
        p = UNITS / ku
        text = p.read_text(encoding="utf-8")
        quote = str(it["quote"])
        if strip_ws(quote) in strip_ws(text):
            continue  # 已经引过，不重复写
        line = f"  - source_span: {it['span']}\n    text: {quote}"
        # 插到该来源 original_quotes 的末项之后：定位最后一个 text 行的行尾
        marker = None
        idx = 0
        for m in __import__("re").finditer(r"(?m)^    text: .*$", text):
            marker, idx = m, m.end()
        if marker is None:
            raise SystemExit(f"{ku}: 找不到 original_quotes 的 text 行，无法追加")
        text = text[:idx] + "\n" + line + text[idx:]
        p.write_text(text, encoding="utf-8")
        added[ku] = added.get(ku, 0) + 1
    print(f"\n卡片追加引文 {sum(added.values())} 条：")
    for ku, n in sorted(added.items()):
        print(f"  +{n} {ku}")

    # 2) 扩展 _review 的 claim_ids
    rev_path = EVID / "_review.yml"
    rev = yaml.safe_load(rev_path.read_text(encoding="utf-8")) or {}
    rows = rev.get("reviews") or {}
    ext = 0
    for it in items:
        if str(it.get("action")) != "extend":
            continue
        eid = str(it["via"])
        field = str(it["field"])
        row = rows.get(eid)
        if not row:
            raise SystemExit(f"_review.yml 没有 {eid}")
        claims = list(row.get("claim_ids") or [])
        if field not in claims:
            claims.append(field)
            row["claim_ids"] = claims
            ext += 1
    if ext:
        rev["reviews"] = rows
        rev_path.write_text(
            "# 证据判读台账（第一章）\n# 由 03-processing 人工判读；本文件是证据证明力范围的唯一真源。\n"
            + yaml.safe_dump(rev, allow_unicode=True, sort_keys=False, width=200),
            encoding="utf-8")
    print(f"_review 扩展 claim_ids {ext} 处")

    # 3) 登记编纂判断
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8")) or {}
    ed = cfg.get("editorial_fields") or {}
    n_ed = 0
    for it in items:
        if str(it.get("action")) not in ("editorial", "absent"):
            continue
        key = f"{it['ku']}#{it['field']}"
        if key in ed:
            continue
        ed[key] = {"kind": str(it["kind"]), "reason": str(it["why"]).strip()}
        n_ed += 1
    if n_ed:
        cfg["editorial_fields"] = dict(sorted(ed.items()))
        CONFIG.write_text(
            yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False, width=200),
            encoding="utf-8")
    print(f"编纂判断登记 {n_ed} 条（累计 {len(ed)}）")
    print("\n下一步：python scripts/build_evidence.py --fill <fill> 再跑 check_evidence")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
