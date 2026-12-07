"""边界审计的反向自检：注入越界，断言必被抓。

做法：把真实卡片复制到临时目录，逐个做定点篡改，跑 audit_boundary 的同一套判定。
每个用例断言「必须出现某个校验码」；原卡必须 0 ERROR。

为什么要反向自检：一个只在正确输入上通过的检查器，等于没有检查器。
第四步的规则全是新写的，没有历史数据兜底，只能靠造错来证明它真的会报错。

用法：python scripts/selftest_boundary.py [-v]
"""

from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_boundary as AB  # noqa: E402
import ku_parse as K  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
UNITS = ROOT / "04-knowledge" / "units"
DIRS = ["persons", "places", "works", "procedures", "terms", "publications",
        "institutions", "events", "archives", "families"]


def add_relation(text: str, block: str) -> str:
    """往 frontmatter 里加一条关系。"""
    if "\nrelations:" in text:
        return text.replace("\nrelations:\n", "\nrelations:\n" + block, 1)
    head, sep, tail = text.partition("\n---\n")
    return head + "\nrelations:\n" + block + sep + tail


def set_field(text: str, key: str, value: str) -> str:
    """替换 frontmatter 里的单行字段（只替换第一次出现）。"""
    lines = text.splitlines()
    for i, ln in enumerate(lines):
        if ln.startswith(f"{key}:"):
            lines[i] = f"{key}: {value}"
            return "\n".join(lines) + ("\n" if text.endswith("\n") else "")
    head, sep, tail = text.partition("\n---\n")
    return head + f"\n{key}: {value}" + sep + tail


def case_dir(tmp: Path) -> Path:
    """1 目录与类型不符：work 卡放进 persons/。"""
    src = UNITS / "works" / "holmgaard-bow.md"
    dst = tmp / "persons" / "holmgaard-bow.md"
    shutil.copy(src, dst)
    return dst


def case_subtype(tmp: Path) -> Path:
    """2 子类跨类：procedure 卡用了 work 的 furniture。"""
    src = UNITS / "procedures" / "oldowan-industry.md"
    dst = tmp / "procedures" / "oldowan-industry.md"
    dst.write_text(set_field(src.read_text(encoding="utf-8"), "sub_type", "furniture"),
                   encoding="utf-8")
    return dst


def case_domain(tmp: Path) -> Path:
    """3 定义域越界：procedure 卡声称被人「创作」。"""
    src = UNITS / "procedures" / "levallois-technique.md"
    t = src.read_text(encoding="utf-8")
    t = t.replace("relation_type: evolved_from", "relation_type: created_by")
    dst = tmp / "procedures" / "levallois-technique.md"
    dst.write_text(t, encoding="utf-8")
    return dst


def case_range(tmp: Path) -> Path:
    """4 值域越界：作品「由…收藏」指向一处地点（只能是机构）。"""
    src = UNITS / "works" / "holmgaard-bow.md"
    t = add_relation(src.read_text(encoding="utf-8"),
                     "- relation_type: held_by\n  target: places/olduvai-gorge.md\n"
                     "  role: 测试用\n")
    dst = tmp / "works" / "holmgaard-bow.md"
    dst.write_text(t, encoding="utf-8")
    return dst


def case_level_strict(tmp: Path) -> Path:
    """5 构成关系跨层：器物是技术传统的一部分。"""
    src = UNITS / "works" / "holmgaard-bow.md"
    t = add_relation(src.read_text(encoding="utf-8"),
                     "- relation_type: part_of\n  target: procedures/oldowan-industry.md\n"
                     "  role: 测试用\n")
    dst = tmp / "works" / "holmgaard-bow.md"
    dst.write_text(t, encoding="utf-8")
    return dst


def case_level_warn(tmp: Path) -> Path:
    """6 编年跨层：器物「晚于」一套技术传统（应只降级为 W，不判 E）。"""
    src = UNITS / "works" / "holmgaard-bow.md"
    t = add_relation(src.read_text(encoding="utf-8"),
                     "- relation_type: follows\n  target: procedures/oldowan-industry.md\n"
                     "  role: 测试用\n")
    dst = tmp / "works" / "holmgaard-bow.md"
    dst.write_text(t, encoding="utf-8")
    return dst


def case_group(tmp: Path) -> Path:
    """7 用了他类专属分组：work 卡写「空间沿革」（place 专属）。"""
    src = UNITS / "works" / "holmgaard-bow.md"
    t = src.read_text(encoding="utf-8") + "\n### 空间沿革\n\n| 项目 | 内容 | 依据 |\n|---|---|---|\n| 测试 | 测试 | S1 |\n"
    dst = tmp / "works" / "holmgaard-bow.md"
    dst.write_text(t, encoding="utf-8")
    return dst


def case_title(tmp: Path) -> Path:
    """8 名称词形更像他类：把地点卡改判成 work。"""
    src = UNITS / "places" / "olduvai-gorge.md"
    t = src.read_text(encoding="utf-8")
    t = set_field(t, "type", "work")
    t = set_field(t, "sub_type", "tool")
    dst = tmp / "works" / "olduvai-gorge.md"
    dst.write_text(t, encoding="utf-8")
    return dst


def case_kind_item(tmp: Path) -> Path:
    """9 器型与单件混卡：器型卡填了真实收藏号。"""
    src = UNITS / "works" / "langdale-polished-axe.md"
    t = src.read_text(encoding="utf-8")
    t = t.replace("| 收藏 | 本章未记收藏机构与编号；图1.04 版权署 Portable Antiquities Scheme, Foreman | S1 |",
                  "| 收藏 | TEST-MUSEUM，编号 TEST-0001（自检用假数据） | S1 |")
    dst = tmp / "works" / "langdale-polished-axe.md"
    dst.write_text(t, encoding="utf-8")
    return dst


CASES = [
    ("目录与类型不符", case_dir, "BND.DIR_MISMATCH", "E"),
    ("子类跨类", case_subtype, "BND.SUBTYPE_FOREIGN", "E"),
    ("关系定义域越界", case_domain, "BND.REL_DOMAIN", "E"),
    ("关系值域越界", case_range, "BND.REL_RANGE", "E"),
    ("构成关系跨层", case_level_strict, "BND.REL_LEVEL", "E"),
    ("编年关系跨层", case_level_warn, "BND.REL_LEVEL_WARN", "W"),
    ("他类专属分组", case_group, "BND.GROUP_FOREIGN", "W"),
    ("名称词形冲突", case_title, "BND.TITLE_SIGNAL", "W"),
    ("器型单件混卡", case_kind_item, "BND.KIND_ITEM_MIX", "W"),
]

# 反例：这些情形**不该**被判越界。检测器会误报时，误报比漏报更伤人——
# 它会逼人删掉诚实的空缺说明。所以反例与正例同等重要。
NEGATIVE = [
    ("类型编号不是收藏号", "works/acheulean-handaxe.md", "BND.KIND_ITEM_MIX"),
    ("版权署名不是收藏记录", "works/jomon-pottery.md", "BND.KIND_ITEM_MIX"),
    ("「本章未记」不是单件证据", "works/langdale-polished-axe.md", "BND.KIND_ITEM_MIX"),
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args()

    ctx = AB.Ctx()
    real = sorted(UNITS.rglob("*.md"))
    _, by_name = AB.existing_types(real)

    # 基线：未篡改的真卡不得报 E
    base_e = 0
    for p in real:
        base_e += sum(1 for f in AB.audit_card(K.parse(p), ctx, by_name) if f.level == "E")
    print(f"基线：{len(real)} 张真卡，ERROR {base_e}")
    ok = base_e == 0

    tmp = Path(tempfile.mkdtemp(prefix="bnd-selftest-"))
    try:
        for d in DIRS:
            (tmp / d).mkdir(parents=True, exist_ok=True)
        passed = 0
        for name, fn, want, level in CASES:
            path = fn(tmp)
            card = K.parse(path)
            findings = AB.audit_card(card, ctx, by_name)
            got = {(f.code, f.level) for f in findings}
            hit = (want, level) in got
            passed += hit
            mark = "PASS" if hit else "FAIL"
            print(f"  {mark}  {name:12s} → 期望 {want}/{level}"
                  + ("" if hit else f"　实际 {sorted(c for c, _ in got)}"))
            if args.verbose or not hit:
                for f in findings:
                    print(f"          {f.level} {f.code}  {f.message}")
        print(f"\n用例 {passed}/{len(CASES)} 通过")
        ok = ok and passed == len(CASES)

        # 反例：真卡原样，不应被判越界
        neg_pass = 0
        for name, rel, code in NEGATIVE:
            card = K.parse(ROOT / "04-knowledge" / "units" / rel)
            codes = {f.code for f in AB.audit_card(card, ctx, by_name)}
            hit = code not in codes
            neg_pass += hit
            print(f"  {'PASS' if hit else 'FAIL'}  {name:14s} → 不应报 {code}"
                  + ("" if hit else "　实际误报"))
        print(f"反例 {neg_pass}/{len(NEGATIVE)} 通过")
        ok = ok and neg_pass == len(NEGATIVE)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print("自检结果：" + ("全部通过" if ok else "存在未覆盖的越界"))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
