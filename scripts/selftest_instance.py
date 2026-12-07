"""门禁反向自检：往真实卡上做定点篡改，门禁必须拒绝。

这不是在造知识，是给门禁做压力测试：
每个用例都把一张真卡改坏一处（删来源、摘要冒充引文、编关系端点、超声明状态……），
断言 check_instance 给出的判定码里包含预期的那一条。

原卡未改动，所有篡改只发生在临时目录。
"""
from __future__ import annotations

import re
import sys
import tempfile
from pathlib import Path

import check_instance as C
import ku_parse as K

CARD_DIR = Path("D:/知识库/知识元分析/PNP-KU/知识元")
EVENT = CARD_DIR / "17-event-guercino-iconography-query-1665.md"
EVENT1 = CARD_DIR / "18-event-cardinal-antonio-medieval-joust-piazza-navona-1634.md"


def inject_after(text: str, anchor: str, payload: str) -> str:
    if anchor not in text:
        raise AssertionError(f"锚点不存在，用例失效：{anchor}")
    return text.replace(anchor, anchor + payload, 1)


def sub_once(text: str, old: str, new: str) -> str:
    if old not in text:
        raise AssertionError(f"待替换片段不存在，用例失效：{old[:40]}")
    return text.replace(old, new, 1)


# ---- 用例：(名字, 基准卡, 篡改函数, 期望判定码) ----
def case_unknown_key(t: str) -> str:
    return inject_after(t, "type: event\n", "owner_field: 某人加的字段\n")


def case_mimic(t: str) -> str:
    fake = (
        "- citation: \"Fake Source, 2026.\"\n"
        "  location: \"p. 1\"\n"
        "  sentence_summary: \"圭尔奇诺在1665年追问圣母衣色与会规载体。\"\n"
        "  original_quotes:\n"
        "  - source_span: \"p. 1\"\n"
        "    text: \"圭尔奇诺在1665年追问圣母衣色与会规载体。\"\n"
    )
    return inject_after(t, "sources:\n", fake)


def case_dangling_s(t: str) -> str:
    return sub_once(t, "（S1–S3）", "（S1–S9）")


def case_target_missing(t: str) -> str:
    rel = (
        "  - {\"relation_type\":\"has_participant\",\"target\":\"persons/ghost-nobody.md\","
        "\"note\":\"虚构端点\",\"review_status\":\"proposed\"}\n"
    )
    return inject_after(t, "relations:\n", rel)


def case_foreign_path(t: str) -> str:
    return inject_after(t, "## 内容\n", "\n留档位置：C:/Users/zhangsan/Documents/ku/17.md\n")


def case_alias(t: str) -> str:
    rel = (
        "  - {\"relation_type\":\"influenced\",\"target\":\"persons/guercino.md\","
        "\"note\":\"别名谓词\",\"review_status\":\"proposed\"}\n"
    )
    return inject_after(t, "relations:\n", rel)


def case_basis_empty(t: str) -> str:
    return re.sub(r"(\| 时间 \| [^|]*\|) [^|]*\|", r"\1  |", t, count=1)


def case_overclaim(t: str) -> str:
    return sub_once(t, "evidence_status: source_backed", "evidence_status: externally_verified")


def case_no_source(t: str) -> str:
    return re.sub(r"sources:\n(?:.*\n)*?process_ref:", "sources: []\nprocess_ref:", t, count=1)


def case_lineage(t: str) -> str:
    return inject_after(t, "type: event\n", "topic_memberships: []\n")


def case_quote_short(t: str) -> str:
    fake = (
        "- citation: \"Tiny Quote, 2026.\"\n"
        "  location: \"p. 2\"\n"
        "  sentence_summary: \"极短引文测试。\"\n"
        "  original_quotes:\n"
        "  - source_span: \"p. 2\"\n"
        "    text: \"ab\"\n"
    )
    return inject_after(t, "sources:\n", fake)


CASES = [
    ("加一个白名单外的顶层键", EVENT, case_unknown_key, "META.UNKNOWN_KEY"),
    ("把句意摘要塞进 original_quotes", EVENT, case_mimic, "SRC.MIMIC"),
    ("正文引用 S9 但只有 5 条来源", EVENT, case_dangling_s, "EVID.DANGLING_S"),
    ("关系指向不存在的端点", EVENT, case_target_missing, "REL.TARGET_MISSING"),
    ("写入他人机器绝对路径", EVENT, case_foreign_path, "PATH.FOREIGN_ABS"),
    ("用别名谓词 influenced", EVENT, case_alias, "REL.PRED_ALIAS"),
    ("字段表某行删掉依据", EVENT, case_basis_empty, "EVID.BASIS_EMPTY"),
    ("单来源卡声明 externally_verified", EVENT1, case_overclaim, "META.STATUS_OVERCLAIM"),
    ("清空 sources", EVENT1, case_no_source, "SRC.NONE"),
    ("塞入 topic_memberships 改血统", EVENT1, case_lineage, "LINEAGE.OTHER"),
    ("引文只有两个字符", EVENT1, case_quote_short, "SRC.QUOTE_EMPTY"),
]


def run_one(schema: dict, tmp: Path, name: str, base: Path, mutate, expect: str) -> tuple[bool, str]:
    text = base.read_text(encoding="utf-8")
    try:
        mutated = mutate(text)
    except AssertionError as e:
        return False, f"用例失效：{e}"
    if mutated == text:
        return False, "用例失效：篡改未生效"
    p = tmp / f"case-{abs(hash(name)) % 10000}.md"
    p.write_text(mutated, encoding="utf-8")
    card = K.parse(p)
    ctx = C.Context(schema=schema, index={x.name: x for x in CARD_DIR.glob("*.md")})
    findings, _ = C.check(card, ctx)
    codes = {f.code for f in findings}
    if expect not in codes:
        return False, f"未检出 {expect}（实际：{sorted(codes) or '无'}）"
    return True, expect


def main() -> int:
    if not EVENT.exists():
        print(f"找不到基准卡：{EVENT}")
        return 2
    schema = C.load_schema()
    # 每个期望码都必须已登记
    for _, _, _, code in CASES:
        if code not in schema["checks"]:
            print(f"期望码 `{code}` 未在 checks 表登记")
            return 2

    ctx0 = C.Context(schema=schema, index={x.name: x for x in CARD_DIR.glob("*.md")})
    base_fail = []
    for base in (EVENT, EVENT1):
        f, _ = C.check(K.parse(base), ctx0)
        errs = [x for x in f if x.level == "E"]
        if errs:
            base_fail.append((base.name, [x.message for x in errs]))

    ok, bad = 0, []
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        for name, base, mutate, expect in CASES:
            good, detail = run_one(schema, tmp, name, base, mutate, expect)
            if good:
                ok += 1
                print(f"  PASS  {name:28s} → {expect}")
            else:
                bad.append((name, detail))
                print(f"  FAIL  {name:28s} → {detail}")

    print()
    if base_fail:
        for n, msgs in base_fail:
            print(f"基准卡本身有 ERROR，自检无意义：{n} {msgs}")
        return 1
    print(f"反向自检：{ok}/{len(CASES)} 通过；基准卡 {EVENT.name} / {EVENT1.name} 均无 ERROR")
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())
