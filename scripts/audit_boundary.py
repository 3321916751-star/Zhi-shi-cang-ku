"""边界审计：判一张卡是否越出所属类型，判关系两端类型是否成立。

只读，不改任何文件。判定依据全部来自：
  01-domain/ku-types.yaml        类型、子类词表、分组、目录
  00-config/boundary-rules.yaml  混淆对、层级对、谓词定义域
  02-instance/instance-schema.yaml  已合并的谓词表（作为兜底）

用法：
  python scripts/audit_boundary.py                      # 审计 04-knowledge/units
  python scripts/audit_boundary.py <目录或文件> [...]
  python scripts/audit_boundary.py --json
  python scripts/audit_boundary.py --summary
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ku_parse as K  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "01-domain" / "ku-types.yaml"
RULES = ROOT / "00-config" / "boundary-rules.yaml"
SCHEMA = ROOT / "02-instance" / "instance-schema.yaml"
UNITS = ROOT / "04-knowledge" / "units"


@dataclass
class Finding:
    code: str
    level: str
    message: str
    line: int = 0


class Ctx:
    def __init__(self) -> None:
        self.reg = yaml.safe_load(REGISTRY.read_text(encoding="utf-8"))
        self.rules = yaml.safe_load(RULES.read_text(encoding="utf-8"))
        self.schema = yaml.safe_load(SCHEMA.read_text(encoding="utf-8"))

        self.types: dict[str, dict] = self.reg["types"]
        # 目录名 -> 类型
        self.dir_type = {}
        for name, t in self.types.items():
            d = (t.get("directory") or "").rstrip("/")
            if d:
                self.dir_type[Path(d).name] = name
        # 子类 -> 所属类型集合
        self.sub_owner: dict[str, set[str]] = defaultdict(set)
        for name, t in self.types.items():
            for s in (t.get("sub_types") or {}).get("list") or []:
                self.sub_owner[s].add(name)
        # 分组 -> 拥有它的类型集合（用于判「他类专属分组」）
        self.group_owner: dict[str, set[str]] = defaultdict(set)
        for name, t in self.types.items():
            for g in (t.get("groups") or []):
                self.group_owner[self._norm_group(g["name"] if isinstance(g, dict) else g)].add(name)
        # 谓词：schema 打底，boundary-rules 覆盖
        self.preds: dict[str, dict] = dict(self.schema.get("predicates") or {})
        for name, b in (self.rules.get("predicate_bounds") or {}).items():
            merged = {**self.preds.get(name, {}), **b}
            merged.setdefault("name", name)
            self.preds[name] = merged
        # 词形信号：signal -> (更像的类型, 当前类型)
        self.signal_hint: list[tuple[str, str, str]] = []
        for tname, t in (self.rules.get("types") or {}).items():
            for pair in t.get("pairs") or []:
                for sig in pair.get("signal") or []:
                    self.signal_hint.append((sig, tname, pair["peer"]))
        self.levels = {"E": 0, "W": 0, "I": 0}

    @staticmethod
    def _norm_group(s: str) -> str:
        return (s or "").strip().replace(" ", "")

    def level_of(self, code: str) -> str:
        checks = (self.schema.get("checks") or {})
        if code in checks:
            return checks[code]["level"]
        return "W"


def existing_types(paths: list[Path]) -> tuple[set[str], dict[str, str]]:
    """现有卡片的类型集合，以及 文件名 -> 类型。"""
    types, by_name = set(), {}
    for p in paths:
        c = K.parse(p)
        types.add(c.type)
        by_name[p.name] = c.type
        by_name[p.stem] = c.type
    return types, by_name


NEGATED = re.compile(r"(未记|未载|未查|未详|不详|未见|没有|不存|缺|待查|待补)[^。；\n]{0,6}$")


CREDIT = re.compile(r"(版权|©|Photo|摄影|图片|致谢)")


def _is_item_value(word: str, field: str, val: str) -> bool:
    """一条字段值是否构成「单件证据」。

    「类型编号 | Mode 2」不是收藏号；「收藏 | 图1.05 版权署 British Museum」是图版权利，不是收藏记录。
    这两类误判会逼人删掉诚实的信息，比漏判更糟。
    """
    if re.match(r"^(本章未|本章无|未|无|不详|缺)", val):
        return False
    if CREDIT.search(val):
        return False
    if word in ("编号", "收藏号", "登记号"):
        if "类型" in field or "型制" in field:
            return False
        if not re.search(r"\d", val):
            return False
    return True


def item_evidence(card: K.Card, words: list[str]) -> list[str]:
    """单件证据只认字段表里的正面填写。

    不去正文里扫关键词：绿岩斧卡在关系说明里写了「会把原料来源写成现藏地」，
    那是关于关系的讨论，不是收藏信息。字段表里「收藏 | 本章未记……」才是可判的位置。
    """
    hits: list[str] = []
    for t in card.tables:
        fi, vi = t.col("项目", "字段"), t.col("内容", "值")
        if fi is None or vi is None:
            continue
        for row in t.rows:
            field = row[fi].strip() if fi < len(row) else ""
            val = row[vi].strip() if vi < len(row) else ""
            if not val:
                continue
            for w in words:
                if w in field and w not in hits and _is_item_value(w, field, val):
                    hits.append(w)
    return hits


def positive_hits(body: str, words: list[str]) -> list[str]:
    """正文里「正面出现」的词。

    必须能读否定句：绿岩斧卡写「本章未记收藏机构与编号」，
    关键词照样命中「收藏」「编号」，但那是诚实的空缺说明，不是单件证据。
    """
    hits = []
    for w in words:
        for m in re.finditer(re.escape(w), body):
            if NEGATED.search(body[max(0, m.start() - 14): m.start()]):
                continue
            hits.append(w)
            break
    return hits


def infer_target_type(target: str, ctx: Ctx, by_name: dict[str, str]) -> str:
    """推断关系端点类型：先看已建卡，再看路径首段目录。推不出返回空串。"""
    if not target:
        return ""
    name = Path(target).name
    if name in by_name:
        return by_name[name]
    if Path(name).stem in by_name:
        return by_name[Path(name).stem]
    parts = Path(target).parts
    for seg in parts[:-1]:
        if seg in ctx.dir_type:
            return ctx.dir_type[seg]
    return ""


def audit_card(card: K.Card, ctx: Ctx, by_name: dict[str, str]) -> list[Finding]:
    out: list[Finding] = []
    tname = card.type

    def add(code: str, msg: str, line: int = 0) -> None:
        out.append(Finding(code, ctx.level_of(code), msg, line))

    # ---- 1. 类型与目录 ----
    if tname not in ctx.types:
        add("META.TYPE", f"type=`{tname}` 不是注册类型，无法判边界")
        return out
    want_dir = Path((ctx.types[tname].get("directory") or "").rstrip("/")).name
    got_dir = card.path.parent.name
    if want_dir and got_dir != want_dir:
        add("BND.DIR_MISMATCH",
            f"卡在 `{got_dir}/`，但类型 `{tname}` 登记在 `{want_dir}/`")

    # ---- 2. 子类 ----
    sub = str(card.fm.get("sub_type") or "").strip()
    allowed = set((ctx.types[tname].get("sub_types") or {}).get("list") or [])
    if sub:
        if sub in allowed:
            pass
        elif sub in ctx.sub_owner:
            owners = "、".join(sorted(ctx.sub_owner[sub]))
            add("BND.SUBTYPE_FOREIGN",
                f"sub_type=`{sub}` 属于 {owners}，不属于 {tname}——子类跨类通常意味着卡本身放错了类型")
        else:
            add("META.SUBTYPE_UNKNOWN", f"sub_type=`{sub}` 不在 {tname} 的子类词表内")

    # ---- 3. 他类专属分组混入 ----
    own_groups = {ctx._norm_group(g["name"] if isinstance(g, dict) else g)
                  for g in (ctx.types[tname].get("groups") or [])}
    for sec in card.sections:
        g = ctx._norm_group(sec.title)
        owners = ctx.group_owner.get(g)
        if not owners or tname in owners:
            continue
        if g in own_groups:
            continue
        # 只报「只属于某一个类型」的分组，共享分组不算
        if len(owners) == 1:
            add("BND.GROUP_FOREIGN",
                f"用了 {next(iter(owners))} 专属分组「{sec.title}」，本卡类型是 {tname}",
                sec.line)

    # ---- 4. 标题词形与类型冲突 ----
    title = str(card.fm.get("title") or "")
    en = str(card.fm.get("name_en") or "")
    for sig, suggests, peer_of in ctx.signal_hint:
        if peer_of != tname or sig not in title + " " + en:
            continue
        add("BND.TITLE_SIGNAL",
            f"名称含「{sig}」，按边界判据更像 `{suggests}` 而不是 `{tname}`；需一句判别说明")

    # ---- 5. 层级对：器型 vs 单件 ----
    lp = {x["id"]: x for x in (ctx.rules.get("level_pairs") or [])}
    if tname == "work":
        kind = lp.get("WORK_KIND_ITEM", {})
        kind_sig = [s for s in kind.get("kind_signals", []) if s in title + en]
        item_sig = item_evidence(card, kind.get("item_signals", []))
        if kind_sig and item_sig:
            add("BND.KIND_ITEM_MIX",
                f"名称含器型词（{'、'.join(kind_sig)}），正文又含单件证据（{'、'.join(item_sig[:3])}）——"
                "器型与单件不得同卡")
        elif kind_sig:
            add("BND.KIND_ONLY",
                f"名称含器型词（{'、'.join(kind_sig)}），正文无单件证据，实为器型卡；"
                "实例须另建卡并用 instance_of 指回")
    if tname == "procedure":
        trig = lp.get("PROCEDURE_AS_INDUSTRY", {}).get("trigger", "")
        if any(k in title for k in ("文化", "工业", "时期")):
            add("BND.INDUSTRY_QUESTION",
                "名称含「文化／工业／时期」，须按 level_pairs.PROCEDURE_AS_INDUSTRY 确认："
                "来源是否把它定义为「某类制造」。是则 procedure 成立，只作器物流行标签则不成立")

    # ---- 6. 关系两端类型 ----
    pairs = []
    for r in card.fm_relations:
        if r.get("relation_type") and r.get("target"):
            pairs.append((r["relation_type"], str(r["target"]), "frontmatter"))
    for r in card.relation_rows():
        if r["predicate"] and r["target"]:
            pairs.append((r["predicate"], r["target"], "table"))
    seen = set()
    for pred, target, origin in pairs:
        if (pred, Path(target).name) in seen:
            continue
        seen.add((pred, Path(target).name))
        spec = ctx.preds.get(pred)
        if not spec:
            continue  # 未登记谓词由门禁的 REL.PRED_UNKNOWN 负责
        dom = spec.get("domain") or []
        rng = spec.get("range") or []
        if not dom or not rng:
            add("BND.PRED_UNBOUNDED", f"谓词 `{pred}` 没有定义域/值域，无法判越界")
            continue
        if tname not in dom:
            add("BND.REL_DOMAIN",
                f"`{pred}` 的主体只能是 {'／'.join(dom)}，本卡是 {tname}")
        tt = infer_target_type(target, ctx, by_name)
        if not tt:
            add("BND.REL_RANGE_UNKNOWN",
                f"`{pred}` 的目标 `{Path(target).name}` 无卡且路径推不出类型，值域未校验")
            continue
        if tt not in rng:
            add("BND.REL_RANGE",
                f"`{pred}` 的目标只能是 {'／'.join(rng)}，`{Path(target).name}` 是 {tt}")
        lv = spec.get("same_level")
        if lv and tt != tname:
            if lv in (True, "strict"):
                add("BND.REL_LEVEL",
                    f"`{pred}` 要求两端同层，实际是 {tname} → {tt}——构成关系的层级错配")
            else:
                add("BND.REL_LEVEL_WARN",
                    f"`{pred}` 两端不同层（{tname} → {tt}）：编年可以跨层，但须说明是在给哪一端断代；"
                    "若两端同层可用（器物对器物、工业对工业），不得跨层")

    # ---- 7. 反向关系缺失（提示） ----
    for pred, target, _ in pairs:
        spec = ctx.preds.get(pred) or {}
        inv = spec.get("inverse")
        if not inv:
            continue
        tp = card.path.parent / target
        if not tp.exists():
            continue
        try:
            tc = K.parse(tp)
        except Exception:
            continue
        back = {r.get("relation_type") for r in tc.fm_relations} | \
               {r["predicate"] for r in tc.relation_rows()}
        if inv not in back:
            add("BND.INVERSE_MISSING",
                f"`{pred}` → `{Path(target).name}` 存在，但对方没有 `{inv}`")

    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("targets", nargs="*")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--summary", action="store_true")
    args = ap.parse_args()

    ctx = Ctx()
    paths: list[Path] = []
    for t in (args.targets or [str(UNITS)]):
        paths += [p.resolve() for p in K.iter_cards(t)]
    paths = sorted(set(paths))
    if not paths:
        raise SystemExit("没有找到卡片")

    used, by_name = existing_types(paths)
    results, tot = [], Counter()
    for p in paths:
        card = K.parse(p)
        fs = audit_card(card, ctx, by_name)
        for f in fs:
            tot[(f.code, f.level)] += 1
        results.append({"slug": card.slug, "type": card.type,
                        "path": str(p.relative_to(ROOT)).replace("\\", "/"),
                        "findings": [f.__dict__ for f in fs]})

    # 空类型：只有在本批卡里确实没有时才提，且不重复到每张卡
    empty = sorted(set(ctx.types) - used)
    payload = {
        "cards": results,
        "totals": {"cards": len(paths),
                   "E": sum(v for (c, l), v in tot.items() if l == "E"),
                   "W": sum(v for (c, l), v in tot.items() if l == "W"),
                   "I": sum(v for (c, l), v in tot.items() if l == "I")},
        "by_code": {f"{c}": v for (c, l), v in sorted(tot.items())},
        "empty_types": empty,
        "types_used": sorted(used),
    }

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=1))
        return 0 if payload["totals"]["E"] == 0 else 1

    if args.summary:
        print(f"卡 {len(paths)} 张　ERROR {payload['totals']['E']}　"
              f"WARN {payload['totals']['W']}　INFO {payload['totals']['I']}")
        print("按校验码：")
        for code, n in sorted(tot.items(), key=lambda x: (-x[1], x[0][0])):
            print(f"  {code[0]:22s} {code[1]}  {n}")
        if empty:
            print("无卡类型：" + "、".join(empty))
        return 0 if payload["totals"]["E"] == 0 else 1

    for r in results:
        if not r["findings"]:
            continue
        print(f"\n[{r['type']}] {r['path']}")
        for f in r["findings"]:
            loc = f" L{f['line']}" if f["line"] else ""
            print(f"  {f['level']} {f['code']}{loc}  {f['message']}")
    print(f"\n合计：卡 {len(paths)}　ERROR {payload['totals']['E']}　"
          f"WARN {payload['totals']['W']}　INFO {payload['totals']['I']}")
    if empty:
        print("无卡类型（本章未触发）：" + "、".join(empty))
    return 0 if payload["totals"]["E"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
