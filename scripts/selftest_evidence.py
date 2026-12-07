#!/usr/bin/env python3
"""证据层反向自检：注入篡改，必须被拒。

只证明「门禁能跑」不算证明，要证明「改坏了一定会红」。
7 个反例（各自独立注入到临时副本），1 个正例（真数据不得误报）。
"""
from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_evidence as CE  # noqa: E402
import status as ST  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CARD = "works/acheulean-handaxe.md"
EV_REL = "works/acheulean-handaxe.yaml"


def fresh(tmp: Path) -> tuple[Path, Path]:
    """只复制基准卡所需的最小数据面。

    这不是抽样放松：所有反例都针对这张卡注入，判读台账也是同一份全库台账。
    复制 923 张卡只会让每轮多解析一遍无关文件，掩盖不了任何错误。
    """
    dst = tmp / "04-knowledge"
    if dst.exists():
        shutil.rmtree(dst)
    for base, rel in (("units", Path(CARD)),
                      ("evidence", Path(EV_REL)),
                      ("evidence", Path("_review.yml"))):
        src = ROOT / "04-knowledge" / base / rel
        target = dst / base / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, target)
    return dst / "units", dst / "evidence"


def fresh_cfg(tmp: Path) -> Path:
    """临时契约副本：改它，不动真契约。

    编纂登记按卡定位；最小数据面里只有基准卡，所以其他卡的登记项
    会被误判为 ORPHAN。这里同步裁到基准卡，正例才能反映真实数据。
    """
    dst = tmp / "evidence-adaptation.yaml"
    data = yaml.safe_load((ROOT / "00-config" / "evidence-adaptation.yaml").read_text(encoding="utf-8")) or {}
    data["editorial_fields"] = {
        k: v for k, v in (data.get("editorial_fields") or {}).items()
        if str(k).partition("#")[0] == CARD
    }
    dst.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=200), encoding="utf-8")
    return dst


def edit_cfg(cfg: Path, fn) -> None:
    data = yaml.safe_load(cfg.read_text(encoding="utf-8"))
    fn(data)
    cfg.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=200),
                   encoding="utf-8")


def run(units: Path, evid: Path) -> tuple[list[dict], dict]:
    CE.UNITS, CE.EVID = units, evid
    # 基准卡属第一章；限定 doc_id 可避免每次自检把全库证据表重扫一遍。
    return CE.check("ch01-prehistory")


def codes(rows: list[dict], ku: str) -> list[str]:
    for r in rows:
        if r["ku_id"] == ku:
            return [f["code"] for f in r["findings"]]
    return []


def edit_evidence(evid: Path, fn) -> None:
    p = evid / EV_REL
    data = yaml.safe_load(p.read_text(encoding="utf-8"))
    fn(data);
    p.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=200),
                 encoding="utf-8")


def edit_review(evid: Path, fn) -> None:
    p = evid / "_review.yml"
    data = yaml.safe_load(p.read_text(encoding="utf-8"))
    fn(data)
    p.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=200),
                 encoding="utf-8")


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="evselftest-"))
    orig = (CE.UNITS, CE.EVID, CE.CONFIG, ST.UNITS, ST.EVID, ST.CONFIG)
    passed = failed = 0

    def expect(name: str, want: str, mutate) -> None:
        nonlocal passed, failed
        units, evid = fresh(tmp)
        CE.CONFIG = fresh_cfg(tmp)
        mutate(evid)
        rows, _ = run(units, evid)
        got = codes(rows, CARD)
        ok = want in got
        print(f"  [{'PASS' if ok else 'FAIL'}] {name} → 期望 {want}，实得 {got or '无报错'}")
        passed += ok
        failed += (not ok)

    def expect_cfg(name: str, want: str, mutate_cfg, mutate_evid=None) -> None:
        """契约篡改：编纂判断登记是唯一能让字段不降级的入口，所以它必须被反测。"""
        nonlocal passed, failed
        units, evid = fresh(tmp)
        cfg = fresh_cfg(tmp)
        CE.CONFIG = cfg
        if mutate_evid:
            mutate_evid(evid)
        mutate_cfg(cfg)
        rows, _ = run(units, evid)
        got = codes(rows, CARD)
        ok = want in got
        print(f"  [{'PASS' if ok else 'FAIL'}] {name} → 期望 {want}，实得 {got or '无报错'}")
        passed += ok
        failed += (not ok)

    try:
        # 0 正例：真数据不得误报
        units, evid = fresh(tmp)
        CE.CONFIG = fresh_cfg(tmp)
        rows, totals = run(units, evid)
        ok = totals["E"] == 0
        print(f"  [{'PASS' if ok else 'FAIL'}] 真数据原样 → 期望 ERROR 0，实得 {totals['E']}")
        passed += ok
        failed += (not ok)

        # 1 引文改一字
        def m1(e):
            def f(d):
                d["evidence"][0]["original_quote"] = d["evidence"][0]["original_quote"][:-1] + "改"
            edit_evidence(e, f)
        expect("引文改一字", "EVID.QUOTE_NOT_IN_CARD", m1)

        # 2 字段名换成卡上没有的
        def m2(e):
            def f(d):
                d["evidence"][1]["field"] = "基本信息/不存在的字段"
            edit_evidence(e, f)
        expect("field 不是卡上的字段", "EVID.FIELD_UNKNOWN", m2)

        # 3 claim_scope 越界
        def m3(e):
            def f(d):
                d["evidence"][2]["claim_scope"] = "totally_true"
            edit_evidence(e, f)
        expect("claim_scope 不在五级", "EVID.SCOPE_INVALID", m3)

        # 4 source_id 指向别处
        def m4(e):
            def f(d):
                d["evidence"][3]["source_id"] = "ch99-fake"
            edit_evidence(e, f)
        expect("source_id 与卡不符", "EVID.SOURCE_MISMATCH", m4)

        # 5 evidence_id 重号
        def m5(e):
            def f(d):
                d["evidence"][4]["evidence_id"] = d["evidence"][0]["evidence_id"]
            edit_evidence(e, f)
        expect("evidence_id 重号", "EVID.ID_DUP", m5)

        # 6 整行删掉（卡里引文无证据行）
        def m6(e):
            def f(d):
                d["evidence"].pop()
            edit_evidence(e, f)
        expect("删掉一行证据", "EVID.UNCOVERED_QUOTE", m6)

        # 7 状态：把证据全删，派生必须掉到 unverified
        def m7(e):
            def f(d):
                d["evidence"] = []
            edit_evidence(e, f)
        units, evid = fresh(tmp)
        m7(evid)
        ST.UNITS, ST.EVID, ST.CONFIG = units, evid, fresh_cfg(tmp)
        res = ST.derive_card(CARD)
        ok = res["derived"] == "unverified"
        print(f"  [{'PASS' if ok else 'FAIL'}] 证据清空 → 派生应为 unverified，实得 {res['derived']}")
        passed += ok
        failed += (not ok)

        # 8 判读台账把 claim_ids 写到卡上没有的字段（虚增覆盖率的典型手法）
        def m8(e):
            def f(d):
                d["reviews"]["evd-acheulean-handaxe-001"]["claim_ids"].append("基本信息/凭空捏造的字段")
            edit_review(e, f)
        expect("claim_ids 写了卡上不存在的字段", "EVID.REVIEW_UNKNOWN_CLAIM", m8)

        # 9 stance 越界
        def m9(e):
            def f(d):
                d["reviews"]["evd-acheulean-handaxe-002"]["stance"] = "proven"
            edit_review(e, f)
        expect("stance 不在五级", "EVID.REVIEW_STANCE_INVALID", m9)

        # 10 删掉一条判读记录
        def m10(e):
            def f(d):
                d["reviews"].pop("evd-acheulean-handaxe-003")
            edit_review(e, f)
        expect("判读记录缺失", "EVID.REVIEW_MISSING", m10)

        # ---- 11-15 编纂判断登记：唯一能让字段不降级的入口，必须逐条反测 ----
        K_ = "works/acheulean-handaxe.md"

        def c11(c):
            def f(d):
                d["editorial_fields"][f"{K_}#基本信息/不存在的字段"] = {
                    "kind": "editorial_judgment", "reason": "测试"}
            edit_cfg(c, f)
        expect_cfg("编纂登记指向卡上不存在的字段", "EVID.EDITORIAL_UNKNOWN_FIELD", c11)

        def c12(c):
            def f(d):
                d["editorial_fields"][f"{K_}#评价与研究/择偶说"] = {
                    "kind": "随便写的", "reason": "测试"}
            edit_cfg(c, f)
        expect_cfg("编纂登记的 kind 不是两类之一", "EVID.EDITORIAL_KIND", c12)

        def c13(c):
            def f(d):
                d["editorial_fields"][f"{K_}#评价与研究/择偶说"] = {
                    "kind": "declared_absent", "reason": ""}
            edit_cfg(c, f)
        expect_cfg("编纂登记不写理由", "EVID.EDITORIAL_NO_REASON", c13)

        def c14(c):
            def f(d):
                d["editorial_fields"][f"{K_}#评价与研究/择偶说"] = {
                    "kind": "editorial_judgment", "reason": "测试：字段其实有证据"}
            edit_cfg(c, f)
        expect_cfg("有证据的字段被登记成编纂判断", "EVID.EDITORIAL_CLAIMED", c14)

        # 15 登记指向不存在的卡：报错挂在那个 key 上，不在某张卡上，所以单独判
        units, evid = fresh(tmp)
        cfg = fresh_cfg(tmp)
        CE.CONFIG = cfg
        def c15(c):
            def f(d):
                d["editorial_fields"]["works/根本没有这张卡.md#基本信息/年代"] = {
                    "kind": "editorial_judgment", "reason": "测试"}
            edit_cfg(c, f)
        c15(cfg)
        rows, _ = run(units, evid)
        all_codes = [f["code"] for r in rows for f in r["findings"]]
        ok = "EVID.EDITORIAL_ORPHAN" in all_codes
        print(f"  [{'PASS' if ok else 'FAIL'}] 编纂登记指向不存在的卡 → 期望 EVID.EDITORIAL_ORPHAN，"
              f"实得 {all_codes or '无报错'}")
        passed += ok
        failed += (not ok)

        # 16 正例（这条是编纂机制存在的理由）：
        #    删掉某字段唯一的证据行，卡应掉到 unverified；把它登记为编纂判断后应回升，
        #    且该字段从「无证据字段」清单里消失。若这一步不成立，整个 §7.1 就是空转。
        units, evid = fresh(tmp)
        cfg = fresh_cfg(tmp)
        def kill(d):
            d["evidence"] = [r for r in d["evidence"]
                             if r.get("field") != "评价与研究/择偶说"]
        edit_evidence(evid, kill)
        ST.UNITS, ST.EVID, ST.CONFIG = units, evid, cfg
        before = ST.derive_card(CARD)
        def reg(c):
            def f(d):
                d["editorial_fields"][f"{K_}#评价与研究/择偶说"] = {
                    "kind": "editorial_judgment", "reason": "测试：编纂归纳，无来源句"}
            edit_cfg(c, f)
        reg(cfg)
        after = ST.derive_card(CARD)
        ok = (before["derived"] == "unverified"
              and after["derived"] == "source_backed"
              and "评价与研究/择偶说" not in after["unsupported"])
        print(f"  [{'PASS' if ok else 'FAIL'}] 登记编纂判断后卡回升 → 期望 unverified→source_backed 且字段移出缺口，"
              f"实得 {before['derived']}→{after['derived']}")
        passed += ok
        failed += (not ok)
    finally:
        CE.UNITS, CE.EVID, CE.CONFIG, ST.UNITS, ST.EVID, ST.CONFIG = orig
        shutil.rmtree(tmp, ignore_errors=True)

    print(f"\n自检 {passed}/{passed + failed} 通过")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
