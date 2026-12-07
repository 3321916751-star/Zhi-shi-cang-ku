"""具体知识元门禁：判定一张卡能不能进库。

用法：
    python scripts/check_instance.py <文件或目录> [--root DIR] [--json] [--strict]

判定分三级：E（不可入库）/ W（可疑，须解释）/ I（提示）。
每个判定码都必须在 00-config/instance-adaptation.yaml 的 checks 表里登记过，
未登记的码直接报错退出——防止门禁和契约悄悄分叉。
"""
from __future__ import annotations

import argparse
import difflib
import fnmatch
import json
import re
import sys
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ku_parse as K  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = ROOT / "02-instance" / "instance-schema.yaml"
REGISTRY = ROOT / "01-domain" / "ku-types.yaml"


@lru_cache(maxsize=1)
def dir_type() -> dict[str, str]:
    """目录名 -> 类型。用于在端点无卡时按路径推断目标类型。"""
    reg = yaml.safe_load(REGISTRY.read_text(encoding="utf-8"))
    out = {}
    for name, t in reg["types"].items():
        d = Path((t.get("directory") or "").rstrip("/")).name
        if d:
            out[d] = name
    return out


def type_of_path(p: Path) -> str:
    return dir_type().get(p.parent.name, "")
LEVELS = ["unverified", "source_backed", "partially_verified", "externally_verified"]
FOREIGN_PATH = re.compile(r"[A-Za-z]:[\\/]+(?:Users|Documents and Settings)[\\/]+([^\\/\s\"'）)]+)")
GEN_BUCKET = re.compile(r"^[\u4e00-\u9fa5A-Za-z]{1,6}字段$")


@dataclass
class Finding:
    code: str
    level: str
    message: str
    line: int = 0

    def as_dict(self) -> dict:
        return {"code": self.code, "level": self.level, "message": self.message, "line": self.line}


@dataclass
class Context:
    schema: dict
    index: dict[str, Path] = field(default_factory=dict)

    @property
    def checks(self) -> dict:
        return self.schema["checks"]

    def level_of(self, code: str) -> str:
        if code not in self.checks:
            raise SystemExit(
                f"门禁用了未登记的校验码 `{code}`。"
                f"先在 00-config/instance-adaptation.yaml 的 checks 表登记，再重跑。")
        return self.checks[code]["level"]

    def target_type(self, card: K.Card, target: str) -> str:
        """关系端点的类型：先看卡在不在，再看路径目录，推不出返回空串。"""
        if not target:
            return ""
        p = card.path.parent / target
        try:
            if p.exists():
                return type_of_path(p)
        except OSError:
            pass
        name = Path(target).name
        if name in self.index:
            return type_of_path(self.index[name])
        for seg in Path(target).parts[:-1]:
            if seg in dir_type():
                return dir_type()[seg]
        return ""


def norm_group(s: str) -> str:
    return re.sub(r"(字段|与|和|、|\s|及)", "", s)


def group_match(title: str, group: str) -> bool:
    a, b = norm_group(title), norm_group(group)
    if not a or not b:
        return False
    return a in b or b in a


def domain_class(domain: str, classes: dict) -> str:
    if not domain:
        return ""
    for cls, patterns in classes.items():
        for pat in patterns:
            if pat.startswith("*."):
                suffix = pat[1:]
                if domain.endswith(suffix) or f".{suffix.lstrip('.')}" in domain:
                    return cls
            elif fnmatch.fnmatch(domain, pat):
                return cls
    return ""


def ceiling(card: K.Card, ctx: Context) -> tuple[str, dict]:
    """结构上最多能到哪一级。不是"已核验"，只是"结构允许"。"""
    srcs = card.sources
    stats = {"groups": 0, "groups_with_quote": 0, "authority_groups": 0}
    if not srcs:
        return "unverified", stats
    groups: dict[str, dict] = {}
    for s in srcs:
        sig = K.source_signature(s)
        g = groups.setdefault(sig, {"quote": False, "domain": "", "count": 0})
        g["count"] += 1
        if s.get("original_quotes"):
            g["quote"] = True
        g["domain"] = g["domain"] or K.domain_of(s)
    stats["groups"] = len(groups)
    qualified = [g for g in groups.values() if g["quote"]]
    stats["groups_with_quote"] = len(qualified)
    classes = ctx.schema["source_object"]["domain_classes"]
    stats["authority_groups"] = sum(
        1 for g in qualified if domain_class(g["domain"], classes) == "authority")
    if not card.quotes() or not qualified:
        return "unverified", stats
    if len(qualified) == 1:
        return "source_backed", stats
    if stats["authority_groups"]:
        return "externally_verified", stats
    return "partially_verified", stats


def resolve_target(target: str, card: K.Card, ctx: Context) -> bool:
    if not target:
        return False
    p = (card.path.parent / target)
    try:
        if p.resolve().exists():
            return True
    except OSError:
        pass
    name = Path(target).name
    return name in ctx.index


def check(card: K.Card, ctx: Context) -> tuple[list[Finding], dict]:
    out: list[Finding] = []
    s = ctx.schema
    meta: dict = {"slug": card.slug, "type": card.type, "lineage": card.lineage}

    def add(code: str, msg: str, line: int = 0) -> None:
        out.append(Finding(code, ctx.level_of(code), msg, line))

    if card.lineage == "info-ku":
        offending = "、".join(f"`{k}`" for k in sorted(set(card.fm) & K.INFO_KU_KEYS))
        add("LINEAGE.OTHER",
            f"属于 INFO-KU v2 血统（含 {offending}），本契约不接收；"
            "如需入本库，须按 PNP 骨架重建，不得两套并跑")
        return out, meta

    if card.fm_error:
        add("META.NO_FRONTMATTER", card.fm_error)
        return out, meta

    # ---- 元数据 ----
    req_keys = set(s["types"]["required"]) | {"title", "name_en"}
    allowed = req_keys | set(s["top_level_keys"]["optional"])
    for k in sorted(set(card.fm) - allowed):
        add("META.UNKNOWN_KEY", f"顶层键 `{k}` 不在白名单（H1：不得新增元数据字段）")
    for k in sorted(req_keys - set(card.fm)):
        add("META.REQUIRED", f"缺必填键 `{k}`")
    if card.type not in s["types"]["enum"]:
        add("META.TYPE", f"type=`{card.type}` 不在注册表枚举内")
    status = str(card.fm.get("evidence_status") or "").strip()
    if status not in s.get("status_values", LEVELS + ["model_supported"]):
        add("META.STATUS_VALUE", f"evidence_status=`{status}` 不在受控值内")
    meta["status_declared"] = status

    # sub_type / tags 是类型层保留的扩展口子：放行，但要按登记词表与形状检查
    sub = str(card.fm.get("sub_type") or "").strip()
    if sub:
        allowed = (s["types"].get("sub_types") or {}).get(card.type) or []
        if sub not in allowed:
            add("META.SUBTYPE_UNKNOWN",
                f"sub_type=`{sub}` 不在 {card.type} 登记的子类词表内"
                f"（{'、'.join(allowed) if allowed else '该类型未登记子类'}）")
    tags = card.fm.get("tags")
    if tags is not None:
        bad = []
        if not isinstance(tags, list) or not all(isinstance(t, str) for t in tags):
            bad.append("不是字符串列表")
        else:
            if any(len(t) > 24 for t in tags):
                bad.append("有元素超过 24 字符")
            if len(set(tags)) != len(tags):
                bad.append("有重复")
            if len(tags) > 12:
                bad.append(f"共 {len(tags)} 个，偏多")
        if bad:
            add("META.TAGS_SHAPE", "tags 形状不合规：" + "；".join(bad))

    # ---- 骨架 ----
    l2 = [x.title for x in card.sections if x.level == 2]
    if not any("内容" in t for t in l2):
        add("STRUCT.NO_CONTENT", "缺「## 内容」一节")
    if not any("关系与证据" in t or "关系" in t for t in l2):
        add("STRUCT.NO_EVIDENCE", "缺「## 关系与证据」一节")
    desc = card.section("描述")
    if desc is None:
        add("STRUCT.NO_DESCRIPTION", "内容节下没有「描述」子节")
    else:
        has_en = bool(re.search(r"(English|EN)[:：]", desc.body))
        if not has_en:
            add("LANG.NO_EN", "描述缺英文段")

    # ---- 来源 ----
    srcs = card.sources
    if not srcs:
        add("SRC.NONE", "sources 为空——无来源不建卡")
    for i, src in enumerate(srcs, 1):
        if not str(src.get("citation") or "").strip():
            add("SRC.NO_CITATION", f"来源 S{i} 缺 citation")
        if not str(src.get("location") or "").strip():
            add("SRC.NO_LOCATION", f"来源 S{i} 缺 location（页码/行号/档号）")
        if not str(src.get("sentence_summary") or "").strip():
            add("SRC.NO_SUMMARY", f"来源 S{i} 缺 sentence_summary")
        for q in src.get("original_quotes") or []:
            text = q.get("text") if isinstance(q, dict) else str(q)
            text = str(text or "")
            if len(text.strip()) < s["source_object"]["quote_requirement"]["min_chars"]:
                add("SRC.QUOTE_EMPTY", f"来源 S{i} 的引文为空或过短（{len(text.strip())} 字符）")
            summ = str(src.get("sentence_summary") or "")
            if text.strip() and summ:
                a, b = K.normalize(text), K.normalize(summ)
                if a and b and (a == b or (min(len(a), len(b)) >= 30
                                           and difflib.SequenceMatcher(None, a, b).ratio() >= 0.95)):
                    add("SRC.MIMIC",
                        f"来源 S{i} 的引文与句意摘要几乎相同，属摘要冒充引文（H3）")

    quotes = card.quotes()
    if srcs and not quotes:
        add("SRC.NO_QUOTE_ANY", "全卡没有任何原文引文——只可能是 unverified")

    sigs: dict[str, int] = {}
    for src in srcs:
        sigs[K.source_signature(src)] = sigs.get(K.source_signature(src), 0) + 1
    dup = {k: v for k, v in sigs.items() if v > 1}
    if dup:
        add("SRC.DUP_CITATION",
            f"{len(dup)} 条 citation 被重复登记（最多重复 {max(dup.values())} 次），"
            "独立来源数应按去重后计算")

    if quotes and not any(src.get("evidence_ref") for src in srcs):
        add("SRC.NO_EVIDENCE_REF", "全卡有引文但无 evidence_ref，无法回查文件与行号")

    refs = K.referenced_s_numbers(card.body)
    if refs and len(srcs) and max(refs) > len(srcs):
        add("EVID.DANGLING_S", f"正文引用 S{max(refs)}，但只有 {len(srcs)} 条来源")

    # ---- 字段表（只看「## 内容」下的节；关系表的列要求不同）----
    content_secs = [x for x in card.sections
                    if x.level == 3
                    and "描述" not in x.title
                    and (par := card.parent_of(x)) is not None
                    and "内容" in par.title]
    for sec in content_secs:
        for t in sec.tables:
            if t.col("依据", "来源", "出处") is None:
                add("FIELD.NO_BASIS_COL", f"「{sec.title}」的字段表缺「依据」列", t.line)
                continue
            empty = [r for r in t.rows if not t.get(r, "依据", "来源", "出处")]
            if empty:
                add("EVID.BASIS_EMPTY",
                    f"「{sec.title}」有 {len(empty)}/{len(t.rows)} 行「依据」为空，等于无来源断言", t.line)

    groups = s["types"]["groups"].get(card.type) or []
    heads = [x.title for x in content_secs if not GENERIC_OK(x.title)]
    if groups and heads:
        matched = [h for h in heads if any(group_match(h, g) for g in groups)]
        covered = [g for g in groups if any(group_match(h, g) for h in heads)]
        meta["group_coverage"] = f"{len(covered)}/{len(groups)}"
        meta["headings_matched"] = f"{len(matched)}/{len(heads)}"
        if not matched:
            add("FIELD.GROUP_UNKNOWN",
                "字段组全部不在契约分组内（自创分组）：" + "、".join(heads))
        elif len(matched) / len(heads) < 0.5:
            add("FIELD.GROUP_UNKNOWN",
                f"字段组只有 {len(matched)}/{len(heads)} 落在契约分组内："
                + "、".join(h for h in heads if h not in matched))
        missing = [g for g in groups if g not in covered]
        if missing and matched:
            add("FIELD.GROUP_MISSING", "契约分组未出现：" + "、".join(missing))

    # ---- 关系 ----
    preds = s["predicates"]
    aliases = s["predicate_aliases"]
    rels: list[dict] = []
    for r in card.fm_relations:
        p = str(r.get("relation_type") or "")
        target = str(r.get("target") or "")
        rels.append({"predicate": p, "target": target, "origin": "frontmatter", "row": None})
    rows = card.relation_rows()
    for r in rows:
        rels.append({"predicate": r["predicate"], "target": r["target"],
                     "origin": "table", "row": r["raw"], "section": r["section"]})

    unknown, alias_hit, proposed, dangling, no_ev = set(), set(), set(), [], 0
    seen_bnd = set()
    for rel in rels:
        p = rel["predicate"]
        if not p:
            continue
        if p in aliases:
            alias_hit.add(f"{p}→{aliases[p]}")
        elif p not in preds:
            unknown.add(p)
        elif preds[p].get("status") == "proposed":
            proposed.add(p)
        if not resolve_target(rel["target"], card, ctx):
            dangling.append(rel["target"] or "(空)")
        if rel["origin"] == "table" and rel["row"]:
            joined = " ".join(rel["row"]).strip()
            if len(joined) < 20:
                no_ev += 1
        # ---- 边界：关系两端类型（规则见 00-config/boundary-rules.yaml）----
        spec = preds.get(p) or {}
        key = (p, Path(rel["target"]).name)
        if spec and key not in seen_bnd:
            seen_bnd.add(key)
            dom, rng = spec.get("domain") or [], spec.get("range") or []
            if dom and card.type not in dom:
                add("BND.REL_DOMAIN",
                    f"`{p}` 的主体只能是 {'／'.join(dom)}，本卡是 {card.type}")
            tt = ctx.target_type(card, rel["target"])
            if tt:
                if rng and tt not in rng:
                    add("BND.REL_RANGE",
                        f"`{p}` 的目标只能是 {'／'.join(rng)}，`{Path(rel['target']).name}` 是 {tt}")
                lv = spec.get("same_level")
                if lv and tt != card.type:
                    if lv in (True, "strict"):
                        add("BND.REL_LEVEL",
                            f"`{p}` 要求两端同层，实际 {card.type} → {tt}")
                    else:
                        add("BND.REL_LEVEL_WARN",
                            f"`{p}` 两端不同层（{card.type} → {tt}），须说明在给哪一端断代")
    if unknown:
        add("REL.PRED_UNKNOWN", "未登记的谓词：" + "、".join(sorted(unknown)))
    if alias_hit:
        add("REL.PRED_ALIAS", "用了别名谓词，应改主名：" + "、".join(sorted(alias_hit)))
    if proposed:
        add("REL.PRED_PROPOSED", "使用待确认谓词（第三步章节校验后再定）：" + "、".join(sorted(proposed)))
    if dangling:
        meta["dangling_targets"] = sorted(set(dangling))
        add("REL.TARGET_MISSING",
            f"{len(set(dangling))} 个关系端点没有对应卡片，进入待建卡队列")
    if no_ev:
        add("REL.NO_EVIDENCE", f"{no_ev} 条关系行的语境与证据列过短")
    if not rels:
        add("REL.NONE", "全卡没有任何关系——孤立卡无法进入知识发现层")
    fm_targets = {Path(r["target"]).name for r in card.fm_relations if r["target"]}
    tbl_targets = {Path(r["target"]).name for r in rows if r["target"]}
    extra = fm_targets - tbl_targets
    if rows and extra:
        add("REL.FM_NOT_IN_TABLE",
            f"frontmatter 镜像有 {len(extra)} 个端点不在关系表中（镜像只能是表的子集）")

    # ---- 过程痕迹与路径 ----
    noise = K.has_process_noise(card.body)
    if noise:
        add("PROC.NOISE", "正文残留工作流水账用语：" + "、".join(noise))
    if not str(card.fm.get("process_ref") or "").strip():
        add("PROC.REF_MISSING", "缺 process_ref，无法回溯工作记录")
    for m in FOREIGN_PATH.finditer(card.text):
        if m.group(1).lower() not in ("lenovo",):
            add("PATH.FOREIGN_ABS", f"出现他人机器绝对路径：{m.group(0)}")

    # ---- 状态 ----
    ceil, stats = ceiling(card, ctx)
    meta.update(stats)
    meta["status_ceiling"] = ceil
    if status and status != "model_supported" and status in LEVELS and ceil in LEVELS:
        if LEVELS.index(status) > LEVELS.index(ceil):
            add("META.STATUS_OVERCLAIM",
                f"声明 {status} 高于结构上限 {ceil}"
                f"（{stats['groups_with_quote']} 个有引文的独立来源组、"
                f"{stats['authority_groups']} 个权威域）")
        elif LEVELS.index(status) < LEVELS.index(ceil):
            add("META.STATUS_UNDERCLAIM",
                f"声明 {status} 低于结构上限 {ceil}，逐条陈述均达上限时可升级（脚本不代判）")
    return out, meta


def GENERIC_OK(title: str) -> bool:
    """「事件字段」这类通用桶不算自创分组：作者没按契约分组名写，但不构成错误。"""
    return bool(GEN_BUCKET.match(title.strip()))


def summarize(findings: list[Finding]) -> dict:
    c = {"E": 0, "W": 0, "I": 0}
    for f in findings:
        c[f.level] = c.get(f.level, 0) + 1
    return c


def load_schema() -> dict:
    with SCHEMA.open(encoding="utf-8") as f:
        schema = yaml.safe_load(f)
    schema["status_values"] = ["unverified", "source_backed", "partially_verified",
                               "externally_verified", "model_supported"]
    return schema


def build_index(root: Path | None) -> dict[str, Path]:
    if root is None or not root.exists():
        return {}
    return {p.name: p for p in root.rglob("*.md") if p.is_file()}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("target")
    ap.add_argument("--root", default="", help="端点索引根目录；默认用 target 自身")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true", help="WARN 也当失败")
    ap.add_argument("--summary", action="store_true", help="只打汇总")
    args = ap.parse_args()

    schema = load_schema()
    tgt = Path(args.target)
    idx_root = Path(args.root) if args.root else (tgt if tgt.is_dir() else tgt.parent)
    ctx = Context(schema=schema, index=build_index(idx_root))

    rows, totals = [], {"E": 0, "W": 0, "I": 0}
    for p in K.iter_cards(tgt):
        card = K.parse(p)
        findings, meta = check(card, ctx)
        sc = summarize(findings)
        for k in totals:
            totals[k] += sc[k]
        rows.append({"path": str(p), **meta, "counts": sc,
                     "findings": [f.as_dict() for f in findings]})

    if args.json:
        print(json.dumps({"totals": totals, "cards": rows}, ensure_ascii=False, indent=2))
    else:
        for r in rows:
            c = r["counts"]
            flag = "FAIL" if c["E"] else ("WARN" if c["W"] else "PASS")
            if args.summary and flag == "PASS":
                continue
            print(f"[{flag}] {Path(r['path']).name}  E{c['E']} W{c['W']} I{c['I']}")
            for f in r["findings"]:
                if f["level"] == "I" and args.summary:
                    continue
                mark = {"E": "×", "W": "!", "I": "-"}[f["level"]]
                print(f"   {mark} {f['code']}: {f['message']}")
        print(f"\n合计 {len(rows)} 张：ERROR {totals['E']} / WARN {totals['W']} / INFO {totals['I']}")

    bad = totals["E"] or (args.strict and totals["W"])
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
