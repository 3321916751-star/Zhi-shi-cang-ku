#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""摄入一章原文：登记来源、留不可变副本、切成可引用的锚点。

只做机械活，不做语义判断：
- 二级标题 → 节（s01, s02…）
- 空行分块 → 段（c01.s01.p01）
- 句末标点 → 句（c01.s01.p01.s01）
- 图注（图1.0x：…）、图片引用、版权行 → 图版记录
- 段落末字不是终止标点 → 标 suspect_truncation（OCR 断栏/串行的机械信号）

输出：
  02-sources/<doc_id>/raw.md          原件副本（不可变：哈希不一致直接拒写）
  02-sources/<doc_id>/segments.yaml   分段、图版、异常
  02-sources/sources.yaml             来源登记表（按 doc_id 合并）

用法：
    python -X utf8 -B scripts/ingest_chapter.py \
        --raw "E:/.../MinerU_markdown_xxx.md" --doc-id ch01-prehistory
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import re
import shutil
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "02-sources"

HEAD = re.compile(r"^##\s+(.+?)\s*$")
FIG_CAP = re.compile(r"^图\s*(\d+)\.(\d+)\s*[：:]\s*(.*)$")
FIG_CAP_LOOSE = re.compile(r"^图\s*(\d+)\.(\d+)\s+(.*)$")
IMG = re.compile(r"^!\[\]\(([^)]+)\)")
CREDIT = re.compile(r"^版权信息\s*[：:]\s*(.*)$")
CHAPTER = re.compile(r"^#*\s*第\s*(\d+)\s*章\s*(.+?)\s*$")
END_PUNCT = "。！？…”」』）:：；!?.\"'"
SENT_END = re.compile(r"(?<=[。！？!?])")


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def prefix_of(doc_id: str) -> str:
    m = re.search(r"(\d+)", doc_id)
    return f"c{int(m.group(1)):02d}" if m else "c00"


def split_sentences(text: str) -> list[str]:
    parts = [s for s in SENT_END.split(text) if s.strip()]
    return parts or [text]


def parse(raw_path: Path, doc_id: str) -> dict:
    lines = raw_path.read_text(encoding="utf-8").splitlines()
    pre = prefix_of(doc_id)

    chapter_no, chapter_title = "", ""
    for ln in lines:
        m = CHAPTER.match(ln.strip())
        if m:
            chapter_no, chapter_title = m.group(1), m.group(2).strip()
            break

    # ---- 第一遍：图版要素的位置 ----
    captions = [(i + 1, m.group(1) + "." + m.group(2), m.group(3).strip())
                for i, ln in enumerate(lines)
                for m in [FIG_CAP.match(ln.strip()) or FIG_CAP_LOOSE.match(ln.strip())] if m]
    images = [(i + 1, m.group(1)) for i, ln in enumerate(lines) for m in [IMG.match(ln.strip())] if m]
    credits = [(i + 1, m.group(1).strip()) for i, ln in enumerate(lines) for m in [CREDIT.match(ln.strip())] if m]

    # 版式实测：题注在图之后、版权行在题注之后（图1.01–1.05 全部如此）。
    # 所以按方向优先配对，不用最近邻——最近邻会让 图1.01 抢走 图1.02 的图。
    def nearest_before(pool: list[tuple[int, str]], line_no: int, used: set, window: int):
        cand = [x for x in pool if x[0] < line_no and x[0] not in used and line_no - x[0] <= window]
        return max(cand, default=None, key=lambda x: x[0])

    def nearest_after(pool: list[tuple[int, str]], line_no: int, used: set, window: int):
        cand = [x for x in pool if x[0] > line_no and x[0] not in used and x[0] - line_no <= window]
        return min(cand, default=None, key=lambda x: x[0])

    figures, used_img, used_credit = [], set(), set()
    for line_no, num, cap in captions:
        img = nearest_before(images, line_no, used_img, 6) or nearest_after(images, line_no, used_img, 2)
        img_path = ""
        if img:
            used_img.add(img[0])
            img_path = img[1]
        cr = (nearest_after(credits, line_no, used_credit, 6)
              or nearest_before(credits, line_no, used_credit, 3))
        credit = ""
        if cr:
            used_credit.add(cr[0])
            credit = cr[1]
        figures.append({
            "id": f"图{num}",
            "caption": cap,
            "image": img_path,
            "credit": credit,
            "line": line_no,
        })

    # ---- 第二遍：切节与段 ----
    sections: list[dict] = []
    segments: list[dict] = []
    cur = {"id": "", "title": "", "line": 0}
    buf: list[tuple[int, str]] = []
    skipped_img = [x for x in images if x[0] not in used_img]
    orphan_credit = [x for x in credits if x[0] not in used_credit]

    def flush() -> None:
        nonlocal buf
        if not buf:
            return
        text = "".join(t.strip() for _, t in buf).strip()
        start = buf[0][0]
        buf = []
        if not text:
            return
        sid = cur["id"] or "s00"
        n = sum(1 for s in segments if s["section_id"] == sid) + 1
        seg_id = f"{pre}.{sid}.p{n:02d}"
        tail = text.rstrip()
        # 中文段落下限 12 字即可判：L120 只有 22 字，用 40 字阈值会漏掉真正的断栏
        truncated = len(tail) >= 12 and tail[-1] not in END_PUNCT
        sents = split_sentences(text)
        segments.append({
            "id": seg_id,
            "section_id": sid,
            "section": cur["title"] or "（章前）",
            "line": start,
            "text": text,
            "chars": len(text),
            "truncated": truncated,
            "sentences": [{"id": f"{seg_id}.s{k:02d}", "text": s} for k, s in enumerate(sents, 1)],
        })

    for i, ln in enumerate(lines, 1):
        s = ln.strip()
        m = HEAD.match(s)
        if m:
            flush()
            title = m.group(1).lstrip("· ").strip()
            cur = {"id": f"s{len(sections) + 1:02d}", "title": title, "line": i}
            sections.append({**cur, "paragraphs": 0})
            continue
        if not s:
            flush()
            continue
        if IMG.match(s) or FIG_CAP.match(s) or FIG_CAP_LOOSE.match(s) or CREDIT.match(s):
            flush()
            continue
        if CHAPTER.match(s):
            flush()
            continue
        buf.append((i, s))
    flush()

    for sec in sections:
        sec["paragraphs"] = sum(1 for x in segments if x["section_id"] == sec["id"])

    # ---- 异常（机械可判的部分）----
    anomalies = []
    for seg in segments:
        if seg["truncated"]:
            anomalies.append({
                "kind": "suspect_truncation",
                "segment": seg["id"],
                "line": seg["line"],
                "evidence": seg["text"][-30:],
                "action": "该段末字不是终止标点，疑 OCR 断栏或串行；不得整段当证据引用，引文只能取其中完整句",
            })
    for sec in sections:
        if sec["paragraphs"] == 0:
            anomalies.append({"kind": "empty_section", "segment": sec["id"], "line": sec["line"],
                              "evidence": sec["title"], "action": "该节无正文段，只有标题"})
    for ln, p in skipped_img:
        anomalies.append({"kind": "image_without_caption", "segment": "", "line": ln,
                          "evidence": p, "action": "图片没有配对题注，无法作为图版证据"})
    for ln, c in orphan_credit:
        anomalies.append({"kind": "credit_without_caption", "segment": "", "line": ln,
                          "evidence": c, "action": "版权行没有配对题注，仅作来源署名录存"})

    return {
        "doc_id": doc_id,
        "chapter_no": chapter_no,
        "chapter_title": chapter_title,
        "prefix": pre,
        "sections": sections,
        "segments": segments,
        "figures": figures,
        "anomalies": anomalies,
        "counts": {
            "lines": len(lines),
            "chars": sum(len(x) for x in lines),
            "sections": len(sections),
            "paragraphs": len(segments),
            "sentences": sum(len(x["sentences"]) for x in segments),
            "figures": len(figures),
            "anomalies": len(anomalies),
        },
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True, help="MinerU 导出的章节 markdown")
    ap.add_argument("--doc-id", required=True, help="稳定标识，如 ch01-prehistory")
    ap.add_argument("--book-title", default="", help="书名（未确认就留空，登记表会标 unverified）")
    ap.add_argument("--note", default="", help="来源身份说明")
    args = ap.parse_args()

    raw = Path(args.raw)
    if not raw.is_file():
        raise SystemExit(f"找不到原文：{raw}")

    out_dir = SRC_DIR / args.doc_id
    out_dir.mkdir(parents=True, exist_ok=True)
    keep = out_dir / "raw.md"
    digest = sha256(raw)
    if keep.exists():
        if sha256(keep) != digest:
            raise SystemExit(
                f"{keep} 已存在且哈希不同——原件被改过。"
                "不允许覆盖（同一 doc_id 必须对应同一份原文）；请换 doc_id 或人工处理。")
        action = "unchanged"
    else:
        shutil.copyfile(raw, keep)
        action = "copied"

    data = parse(keep, args.doc_id)
    data["raw_file"] = str(keep.relative_to(ROOT)).replace("\\", "/")
    data["sha256"] = digest
    data["origin_path"] = str(raw).replace("\\", "/")
    data["ingested"] = dt.date.today().isoformat()

    (out_dir / "segments.yaml").write_text(
        yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=110),
        encoding="utf-8")

    # ---- 来源登记表 ----
    reg_path = SRC_DIR / "sources.yaml"
    reg = yaml.safe_load(reg_path.read_text(encoding="utf-8")) if reg_path.exists() else {}
    reg = reg if isinstance(reg, dict) else {}
    docs = [d for d in (reg.get("documents") or []) if d.get("doc_id") != args.doc_id]
    docs.append({
        "doc_id": args.doc_id,
        "kind": "chapter",
        "chapter_no": data["chapter_no"],
        "chapter_title": data["chapter_title"],
        "book": {
            "title": args.book_title or None,
            "status": "verified" if args.book_title else "unverified",
            "note": args.note or "文件内无书名页、版权页与印刷页码；书名与版本须人工确认后才能写成书目",
        },
        "raw_file": data["raw_file"],
        "origin_path": data["origin_path"],
        "sha256": digest,
        "counts": data["counts"],
        "received": dt.date.today().isoformat(),
        "cite_template": (
            "《{book}》第{no}章「{title}」（章节 Markdown 导出，doc_id={doc_id}）；"
            "location 用段落锚点与行号，印刷页待补"
        ),
    })
    docs.sort(key=lambda d: d["doc_id"])
    reg = {
        "schema_version": 1,
        "kind": "source-registry",
        "note": "本表只登记来源身份与副本位置；引文核对由 verify_quotes.py 按 raw_file 机械比对。",
        "documents": docs,
    }
    reg_path.write_text(yaml.safe_dump(reg, allow_unicode=True, sort_keys=False, width=110),
                        encoding="utf-8")

    c = data["counts"]
    print(f"原件 {action}：{data['raw_file']}  sha256={digest[:16]}…")
    print(f"章节：第{data['chapter_no']}章 {data['chapter_title']}")
    print(f"节 {c['sections']} · 段 {c['paragraphs']} · 句 {c['sentences']} · 图 {c['figures']} · 异常 {c['anomalies']}")
    for a in data["anomalies"][:12]:
        print(f"  [{a['kind']}] L{a['line']} {a['segment']}  {a['evidence'][:40]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
