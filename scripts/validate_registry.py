#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""注册表自检：证明 ku-types.yaml 里没有一个字段是凭空来的。

核心检查：注册表中每个字段的 provenance(file, line) 必须能在
_contract-extract.json 里指到同名同行的那个字段。指不到 = 未溯源 = ERROR。

用法：
    python scripts/validate_registry.py            # 人读报告
    python scripts/validate_registry.py --json     # 机器可读
退出码：0 通过（允许 WARN），1 有 ERROR。
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DOMAIN = ROOT / "01-domain"

E, W = "ERROR", "WARN"


def build_line_index(extract: dict) -> dict[str, dict[int, set[str]]]:
    """(来源文件 -> {行号: {字段名...}})。一行可能定义多个字段（§4.3 的「`a`、`b`」）。"""
    idx: dict[str, dict[int, set[str]]] = defaultdict(lambda: defaultdict(set))
    info = extract["source_files"][0]["path"]
    pnp00 = next((f["path"] for f in extract["source_files"]
                  if f["path"].endswith("00-通用规则与元数据.md")), None)

    for key in ("required", "conditional", "legacy"):
        for r in extract["common"][key]:
            idx[info][r["line"]].add(r["field"])
    for coll in (extract["types"], extract.get("info_only_types") or {}):
        for t in coll.values():
            for f in t["fields"]:
                idx[info][f["line"]].add(f["field"])
    if pnp00:
        for r in extract["pnp_common"]["minimal"] + extract["pnp_common"]["conditional"]:
            idx[pnp00][r["line"]].add(r["field"])
    return idx


def check_prov(item_name: str, prov: dict, idx: dict) -> list[tuple[str, str]]:
    out = []
    if not prov:
        return [(E, f"`{item_name}` 缺少 provenance")]
    f, line = prov.get("file"), prov.get("line")
    if not f:
        out.append((E, f"`{item_name}` provenance 缺 file"))
    if not isinstance(line, int):
        out.append((E, f"`{item_name}` provenance 缺行号"))
        return out
    actual = idx.get(f, {}).get(line)
    if not actual:
        out.append((E, f"`{item_name}` 溯源到 {f}:L{line}，但该行没有字段定义"))
    elif item_name not in actual:
        out.append((E, f"`{item_name}` 溯源到 {f}:L{line}，该行实际是 "
                       f"{'、'.join('`' + a + '`' for a in sorted(actual))}"))
    return out


def main() -> int:
    reg = yaml.safe_load((DOMAIN / "ku-types.yaml").read_text(encoding="utf-8"))
    extract = json.loads((DOMAIN / "_contract-extract.json").read_text(encoding="utf-8"))
    idx = build_line_index(extract)

    issues: list[tuple[str, str]] = []
    stats = {}

    # 1. 公共字段
    common = reg["common"]
    common_names = set()
    for key in ("buildable", "verifiable", "conditional", "legacy_name_fields"):
        for item in common[key]:
            common_names.add(item["name"])
            issues += check_prov(item["name"], item.get("provenance"), idx)
            if not item.get("desc") and item["name"] in ("buildable", "verifiable"):
                issues.append((W, f"公共字段 `{item['name']}` 无中文说明"))
    dup = [n for k in ("buildable", "verifiable", "conditional", "legacy_name_fields")
           for n in [x["name"] for x in common[k]]]
    for n in {x for x in dup if dup.count(x) > 1}:
        issues.append((W, f"公共字段 `{n}` 在多张表中重复出现"))

    # 2. 类型字段
    total_fields = 0
    for code, t in reg["types"].items():
        if t["role"] not in ("core", "conditional"):
            issues.append((E, f"类型 `{code}` 的 role 非法：{t['role']}"))
        if not t.get("role_reason"):
            issues.append((W, f"类型 `{code}` 未写适配理由"))
        if not t.get("boundary"):
            issues.append((W, f"类型 `{code}` 缺对象边界描述"))

        seen = set()
        for f in t["fields"]:
            total_fields += 1
            if f["name"] in seen:
                issues.append((E, f"类型 `{code}` 字段 `{f['name']}` 重复"))
            seen.add(f["name"])
            issues += check_prov(f["name"], f.get("provenance"), idx)

            req = f.get("requirement")
            if req not in ("required", "required_when", "optional"):
                issues.append((E, f"`{code}.{f['name']}` requirement 非法：{req}"))
            if req == "required_when" and not f.get("when"):
                issues.append((E, f"`{code}.{f['name']}` 标为条件必填但没有 when 条件"))
            if req == "required" and f.get("when"):
                issues.append((W, f"`{code}.{f['name']}` 标为必填却带 when，语义含糊"))
            if req in ("required", "required_when") and not f.get("reason"):
                issues.append((W, f"`{code}.{f['name']}` 提升为必填但未写理由"))

        if t["fields"] and t.get("field_status") != "verbatim":
            issues.append((E, f"类型 `{code}` 有字段但 field_status 不是 verbatim"))
        if not t["fields"]:
            issues.append((W, f"类型 `{code}` 无字段字典（原契约缺口，仅按分组建卡）"))
        if t.get("directory") and not t["directory"].startswith("04-knowledge/"):
            issues.append((W, f"类型 `{code}` 目录不合 04-knowledge/ 约定：{t['directory']}"))
        if not t.get("directory"):
            issues.append((W, f"类型 `{code}` 未指定固定目录"))

        subs = t.get("sub_types")
        if subs:
            if subs.get("status") != "proposed":
                issues.append((E, f"`{code}` 子类状态应为 proposed，实为 {subs.get('status')}"))
            if not isinstance(subs.get("list"), list) or not subs["list"]:
                issues.append((E, f"`{code}` 子类列表为空或不是列表"))
            for s in subs.get("list", []):
                if not isinstance(s, str) or not s.replace("_", "").isalnum() or s != s.lower():
                    issues.append((W, f"`{code}` 子类 `{s}` 命名不合 snake_case"))

    # 3. 枚举与类型集一致性
    if reg["enums"]["type"] != list(reg["types"]):
        issues.append((E, "enums.type 与 types 的顺序/内容不一致"))
    if set(reg["enums"]["type"]) != set(extract["types"]) | set(extract.get("info_only_types") or {}):
        issues.append((W, "enums.type 与原始契约覆盖的类型集合不完全一致（引入或剔除了类型，属预期）"))
    for name in ("evidence_status", "consensus", "confidence", "verification_level"):
        e = reg["enums"].get(name)
        if not e or not e.get("values"):
            issues.append((E, f"枚举 `{name}` 缺失"))
    if reg["enums"]["evidence_status"]["values"] != [
            "unverified", "source_backed", "partially_verified",
            "externally_verified", "model_supported"]:
        issues.append((E, "evidence_status 枚举与契约 §2.2 不一致"))

    # 4. 硬约束完整性
    for h in reg["hard_constraints"]:
        for k in ("id", "rule", "basis", "enforcement"):
            if not h.get(k):
                issues.append((E, f"硬约束 {h.get('id','?')} 缺 {k}"))

    # 5. 覆盖检查：原始契约的类型字段是否全部进入注册表
    covered = {f["name"] for t in reg["types"].values() for f in t["fields"]}
    for code, t in (extract.get("info_only_types") or {}).items():
        for f in t["fields"]:
            if code in reg["types"] and f["field"] not in covered:
                issues.append((E, f"原契约字段 `{code}.{f['field']}` 未进入注册表"))
    for code, t in extract["types"].items():
        for f in t["fields"]:
            if f["field"] not in {x["name"] for x in reg["types"][code]["fields"]}:
                issues.append((E, f"原契约字段 `{code}.{f['field']}` 未进入注册表"))

    # 6. 统计
    stats = {
        "types": len(reg["types"]),
        "type_fields": total_fields,
        "common_fields": len(common_names),
        "checked_provenance": total_fields + len(common_names),
        "errors": sum(1 for s, _ in issues if s == E),
        "warns": sum(1 for s, _ in issues if s == W),
    }

    if "--json" in sys.argv:
        print(json.dumps({"stats": stats, "issues": [{"level": s, "msg": m} for s, m in issues]},
                         ensure_ascii=False, indent=2))
    else:
        print("=== 注册表自检 ===")
        print(f"类型 {stats['types']} · 类型字段 {stats['type_fields']} · 公共字段 {stats['common_fields']}"
              f" · 已溯源 {stats['checked_provenance']} 项")
        for lvl in (E, W):
            group = [(s, m) for s, m in issues if s == lvl]
            if not group:
                continue
            print(f"\n[{lvl}] {len(group)} 项")
            for _, m in group:
                print(f"  - {m}")
        if not issues:
            print("\n全部通过：每个字段都能指回原始契约的具体行。")
        print(f"\n结果：ERROR {stats['errors']} · WARN {stats['warns']}")

    return 1 if stats["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
