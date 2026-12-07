#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""引文对照原件校验：卡片里的每一句「原文引文」必须能在登记原件里找到。

这是第三步新增的门禁。第二步只能查"引文是不是摘要改写的"，
查不了"引文是不是真的存在"——因为那时手里没有原件。现在有了。

判定：
- 引文在原件中找不到            → QUOTE.NOT_IN_SOURCE（E，最严重：等于编造）
- 省略式引文有片段找不到        → QUOTE.SEGMENT_MISSING（E）
- 声明的行号与实际出现行不重叠  → QUOTE.SPAN_MISMATCH（W）
- 声明的段落锚点不在分段表里    → EVID.SEGMENT_UNKNOWN（W）
- evidence_ref.doc_id 未登记    → EVID.SOURCE_UNKNOWN（E）
- citation 里没有 doc_id        → CITATION.NO_DOC（W，回查不到原件）

用法：
    python -X utf8 -B scripts/verify_quotes.py                 # 校验 04-knowledge/units
    python -X utf8 -B scripts/verify_quotes.py <文件或目录>
    python -X utf8 -B scripts/verify_quotes.py --selftest      # 造伪引文，验证本条门禁有效
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ku_parse as K  # noqa: E402
import yaml  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "02-sources"
UNITS = ROOT / "04-knowledge" / "units"
ELLIPSIS = "……"
SEG_PAT = None


def load_registry() -> dict:
    p = SRC / "sources.yaml"
    if not p.exists():
        return {}
    reg = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    return {d["doc_id"]: d for d in (reg.get("documents") or [])}


def strip_ws(text: str) -> str:
    return "".join(ch for ch in text if not ch.isspace() and ch != "\u3000")


class Doc:
    """一份原件，带"字符 → 行号"索引，用于把引文定位回行。"""

    def __init__(self, entry: dict):
        self.entry = entry
        self.doc_id = entry["doc_id"]
        raw = (ROOT / entry["raw_file"]).read_text(encoding="utf-8")
        self.raw = raw
        self.text = ""
        self.line_of: list[int] = []
        for i, line in enumerate(raw.splitlines(), 1):
            for ch in line:
                if ch.isspace() or ch == "\u3000":
                    continue
                self.text += ch
                self.line_of.append(i)
        seg_file = (ROOT / entry["raw_file"]).parent / "segments.yaml"
        self.segments = []
        if seg_file.exists():
            self.segments = (yaml.safe_load(seg_file.read_text(encoding="utf-8"))
                             or {}).get("segments") or []

    def locate(self, quote: str) -> list[tuple[int, int]]:
        """返回引文在原件中的 (起始行, 结束行) 列表；空列表即找不到。"""
        out: list[tuple[int, int]] = []
        parts = [p for p in strip_ws(quote).split(ELLIPSIS) if p]
        if not parts:
            return out
        pos = 0
        first = last = 0
        for k, part in enumerate(parts):
            i = self.text.find(part, pos)
            if i < 0:
                return []
            if k == 0:
                first = self.line_of[i]
            last = self.line_of[i + len(part) - 1]
            pos = i + len(part)
        out.append((first, last))
        return out

    def seg_exists(self, seg_id: str) -> bool:
        return any(s["id"] == seg_id for s in self.segments)


def parse_lines(span: str) -> list[int]:
    import re
    return [int(x) for x in re.findall(r"L(\d+)", span or "")]


def check_card(card: K.Card, docs: dict[str, Doc]) -> list[dict]:
    out: list[dict] = []

    def add(code: str, msg: str) -> None:
        out.append({"code": code, "message": msg})

    # process_ref 必须指到真实存在的锚点，否则「怎么来的」这条线索是断的
    ref = str(card.fm.get("process_ref") or "")
    if "#" in ref:
        path, _, anchor = ref.partition("#")
        log = ROOT / path
        if not log.exists():
            add("PROC.REF_DEAD", f"process_ref 指向 {path}，该文件不存在")
        elif anchor and f"### {anchor}" not in log.read_text(encoding="utf-8"):
            add("PROC.REF_DEAD", f"process_ref 的锚点 `#{anchor}` 在 {Path(path).name} 中找不到")

    import re
    for i, src in enumerate(card.sources, 1):
        ref = src.get("evidence_ref") or {}
        doc_id = str(ref.get("doc_id") or "")
        if not doc_id:
            add("EVID.SOURCE_UNKNOWN", f"来源 S{i} 没有 evidence_ref.doc_id，无法回查原件")
            continue
        doc = docs.get(doc_id)
        if doc is None:
            add("EVID.SOURCE_UNKNOWN", f"来源 S{i} 的 doc_id=`{doc_id}` 未在 02-sources/sources.yaml 登记")
            continue
        if doc_id not in str(src.get("citation") or ""):
            add("CITATION.NO_DOC", f"来源 S{i} 的 citation 里没有 doc_id，读者无法据此回查原件")
        span = str(ref.get("source_span") or "")
        for seg_id in re.findall(r"c\d{2}\.s\d{2}\.p\d{2}", span):
            if doc.segments and not doc.seg_exists(seg_id):
                add("EVID.SEGMENT_UNKNOWN", f"来源 S{i} 声明的段落锚点 `{seg_id}` 不在 {doc_id} 的分段表里")
        declared = parse_lines(span) or parse_lines(str(src.get("location") or ""))

        for j, q in enumerate(src.get("original_quotes") or [], 1):
            text = str((q or {}).get("text") or "") if isinstance(q, dict) else str(q)
            if not strip_ws(text):
                add("QUOTE.NOT_IN_SOURCE", f"来源 S{i} 第 {j} 段引文为空")
                continue
            hits = doc.locate(text)
            if not hits:
                add("QUOTE.NOT_IN_SOURCE",
                    f"来源 S{i} 第 {j} 段引文在 {doc_id} 原件中找不到："
                    f"「{text[:28]}{'…' if len(text) > 28 else ''}」")
                continue
            start, end = hits[0]
            q_span = parse_lines(str(q.get("source_span") or "")) if isinstance(q, dict) else []
            claim = q_span or declared
            if claim and not any(start - 2 <= c <= end + 2 for c in claim):
                add("QUOTE.SPAN_MISMATCH",
                    f"来源 S{i} 第 {j} 段引文声明 L{claim[0]}，实际出现在 L{start}"
                    f"{'' if start == end else f'–{end}'}")
    return out


def check(units: Path = UNITS) -> tuple[list[dict], dict]:
    docs = {k: Doc(v) for k, v in load_registry().items()}
    rows = []
    totals = {"E": 0, "W": 0, "I": 0}
    level = {"QUOTE.NOT_IN_SOURCE": "E", "EVID.SOURCE_UNKNOWN": "E",
             "QUOTE.SEGMENT_MISSING": "E", "QUOTE.SPAN_MISMATCH": "W",
             "EVID.SEGMENT_UNKNOWN": "W", "CITATION.NO_DOC": "W",
             "PROC.REF_DEAD": "W"}
    for p in K.iter_cards(units):
        card = K.parse(p)
        findings = check_card(card, docs) if card.lineage == "pnp" else []
        c = {"E": 0, "W": 0, "I": 0}
        for f in findings:
            f["level"] = level.get(f["code"], "W")
            c[f["level"]] += 1
            totals[f["level"]] += 1
        rows.append({"path": str(p), "slug": card.slug, "quotes": len(card.quotes()),
                     "counts": c, "findings": findings})
    return rows, totals


def selftest() -> int:
    """拿一张真卡做四种篡改，断言每一种都必须被抓到。"""
    docs = {k: Doc(v) for k, v in load_registry().items()}
    cards = [p for p in K.iter_cards(UNITS) if K.parse(p).quotes()]
    if not cards:
        print("没有可用的真卡做自检")
        return 1
    base = next(p for p in cards if "oldowan" in p.name)
    text = base.read_text(encoding="utf-8")
    first_quote = K.parse(base).quotes()[0]["text"]

    cases = [
        ("改一个字", text.replace(first_quote, first_quote[:-4] + "能人使用木质工具了")),
        ("整句伪造", text.replace(first_quote, "奥杜韦工具由直立人在五十万年前首次制造于东非")),
        ("省略式含伪片段", text.replace(first_quote, first_quote[:6] + "……编造的续文……" + first_quote[-6:])),
        ("行号挪位", text.replace("source_span: L38", "source_span: L120", 1)),
    ]
    ok, fail = 0, 0
    with tempfile.TemporaryDirectory() as td:
        for name, mutated in cases:
            p = Path(td) / base.name
            p.write_text(mutated, encoding="utf-8")
            f = check_card(K.parse(p), docs)
            hit = [x["code"] for x in f]
            good = bool(hit)
            ok += good
            fail += (not good)
            print(f"  {'拒绝' if good else '放进去了！'}  {name:10s} {hit}")
    print(f"\n自检：{ok}/{len(cases)} 种篡改被拒")
    return 0 if fail == 0 else 1


def main() -> int:
    args = sys.argv[1:]
    if "--selftest" in args:
        return selftest()
    target = Path(args[0]) if args and not args[0].startswith("-") else UNITS
    rows, totals = check(target)
    for r in rows:
        c = r["counts"]
        flag = "FAIL" if c["E"] else ("WARN" if c["W"] else "PASS")
        print(f"[{flag}] {Path(r['path']).name}  引文 {r['quotes']}  E{c['E']} W{c['W']}")
        for f in r["findings"]:
            print(f"   {'×' if f['level'] == 'E' else '!'} {f['code']}: {f['message']}")
    print(f"\n合计 {len(rows)} 张：ERROR {totals['E']} / WARN {totals['W']}")
    return 1 if totals["E"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
