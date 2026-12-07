#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""合并「原始契约抽取结果」与「领域适配决策」，生成类型注册表。

输入：01-domain/_contract-extract.json    （由 extract_contract.py 生成，含行号溯源）
      00-config/domain-adaptation.yaml    （人工判断，唯一可手改的决策文件）
输出：01-domain/ku-types.yaml             （机器可读注册表，勿手改）
      01-domain/ku-field-contract.md      （人读契约，勿手改）
      01-domain/adaptation-report.md      （适配报告，勿手改）

01-domain/ 可整体删除后重建；00-config/ 不可。

本脚本不做任何内容推断：字段描述、分组名、对象边界全部逐字取自原始契约，
领域判断全部来自 domain-adaptation.yaml。
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DOMAIN = ROOT / "01-domain"
CONFIG = ROOT / "00-config"
EXTRACT = DOMAIN / "_contract-extract.json"
ADAPT = CONFIG / "domain-adaptation.yaml"      # 手写文件，与生成物分开存放

REQ_REQUIRED = "required"
REQ_WHEN = "required_when"
REQ_OPTIONAL = "optional"


def load_inputs():
    if not EXTRACT.exists():
        raise SystemExit("缺少 _contract-extract.json，请先运行 scripts/extract_contract.py")
    extract = json.loads(EXTRACT.read_text(encoding="utf-8"))
    adapt = yaml.safe_load(ADAPT.read_text(encoding="utf-8"))
    return extract, adapt


def desc_map(rows: list[dict]) -> dict[str, dict]:
    """字段名 -> {desc, line}，用于给公共字段补中文说明。"""
    return {r["field"]: r for r in rows}


def build_common(extract: dict, adapt: dict) -> dict:
    c = extract["common"]
    info = {**desc_map(c["required"]), **desc_map(c["conditional"]), **desc_map(c["legacy"])}
    src = extract["source_files"][0]["path"]

    def pack(names: list[str], level: str) -> list[dict]:
        out = []
        for n in names:
            row = info.get(n)
            item = {
                "name": n,
                "desc": row["desc"] if row else "",
                "requirement": level,
                "provenance": {"file": src, "line": row["line"] if row else None},
            }
            if not row:
                item["provenance"]["note"] = "字段未在原契约公共字段表中找到，需复核"
            if n == "type":
                item["note"] = ("原契约此处列出 8 类取值；本系统适配后为 10 类，"
                                "枚举以 enums.type 为准，此处描述保留原文不改。")
            out.append(item)
        return out

    pnp = extract.get("pnp_common") or {"conditional": []}
    pnp_src = next((f["path"] for f in extract["source_files"]
                    if f["path"].endswith("00-通用规则与元数据.md")), "")
    known = {r["field"] for r in c["conditional"]}
    extra = []
    for r in pnp["conditional"]:
        if r["field"] in known:
            continue
        extra.append({
            "name": r["field"],
            "desc": r["desc"],
            "requirement": REQ_OPTIONAL,
            "provenance": {"file": pnp_src, "line": r["line"], "kind": "verbatim",
                           "note": "PNP §2.2 独有字段，INFO-KU §4.2 未收录"},
        })

    buildable = pack(adapt["required_common"]["buildable"]["fields"], REQ_REQUIRED)
    verifiable = pack(adapt["required_common"]["verifiable"]["fields"], REQ_REQUIRED)
    cond = pack([r["field"] for r in c["conditional"]], REQ_OPTIONAL) + extra
    # 同一字段可能同时被 §4.1 列为必需、被 §4.2 列为条件；按门槛优先，避免表内重复
    taken = {x["name"] for x in buildable + verifiable}
    deduped = {x["name"] for x in cond if x["name"] in taken}
    cond = [x for x in cond if x["name"] not in taken]

    return {
        "buildable": buildable,
        "verifiable": verifiable,
        "conditional": cond,
        "legacy_name_fields": pack([r["field"] for r in c["legacy"]], REQ_OPTIONAL),
        "nested_paths": [
            {
                "path": r["field"],
                "desc": r["desc"],
                "provenance": {"file": src, "line": r["line"]},
            }
            for r in c["nested"]
        ],
        "note": {
            "buildable": "缺任一项即不能成卡（PNP 最小字段）。",
            "verifiable": "不阻塞建卡；consensus 升级前必须补齐（INFO-KU §4.1）。",
            "legacy_name_fields": "旧字段，更名时必须保留字段值与证据，不得因新模板未列而删除。",
            "dedupe": ("同时出现在多张字段表中的字段，按门槛优先只保留一次："
                       + ("、".join(f"`{x}`" for x in sorted(deduped)) or "无")),
        },
    }


def build_types(extract: dict, adapt: dict) -> dict:
    order = adapt["type_plan"]["order"]
    roles = adapt["type_plan"]["roles"]
    emphasis = adapt.get("field_emphasis") or {}
    subs = (adapt.get("sub_types") or {}).get("status", "proposed")
    sub_lists = adapt.get("sub_types") or {}

    all_types = dict(extract["types"])
    for code, t in (extract.get("info_only_types") or {}).items():
        if code in order and code not in all_types:
            all_types[code] = {
                "zh": t["zh"],
                "code": code,
                "directory": "",
                "boundary": "",
                "registered": None,
                "groups": [],
                "fields": t["fields"],
                "field_status": "verbatim",
                "field_note": t.get("field_note", ""),
                "lead": t.get("lead", ""),
                "sources": [t.get("source", "")],
            }

    out = {}
    for code in order:
        t = all_types.get(code)
        if not t:
            raise SystemExit(f"适配决策声明的类型「{code}」在原始契约中不存在，拒绝生成")
        role = roles.get(code, {}).get("role", "conditional")

        fmap = {e["field"]: e for e in emphasis.get(code, []) if e.get("field")}
        fields = []
        for f in t["fields"]:
            e = fmap.pop(f["field"], None)
            req = REQ_OPTIONAL
            when = ""
            reason = ""
            if e:
                if e.get("when") == "always":
                    req = REQ_REQUIRED
                else:
                    req = REQ_WHEN
                    when = e.get("when", "")
                reason = e.get("reason", "")
            fields.append(
                {
                    "name": f["field"],
                    "desc": f["desc"],
                    "requirement": req,
                    **({"when": when} if when else {}),
                    **({"reason": reason} if reason else {}),
                    "provenance": {
                        "file": t.get("sources", [""])[-1] or t.get("sources", [""])[0],
                        "line": f["line"],
                        "kind": "verbatim",
                    },
                }
            )
        if fmap:
            raise SystemExit(
                f"适配决策为 {code} 提升的字段不在原契约字段表中：{', '.join(fmap)}。"
                "不允许凭判断新增字段，请先确认该字段确实存在于原始契约。"
            )

        boundary = t.get("boundary") or t.get("info_lead") or t.get("lead") or ""
        item = {
            "zh": t["zh"],
            "en": code,
            "role": role,
            "role_reason": roles.get(code, {}).get("reason", "").strip(),
            "directory": t.get("directory") or "",
            "boundary": boundary,
            "boundary_basis": ("PNP 对象边界（逐字）" if t.get("boundary")
                               else ("INFO-KU §6 引导段（逐字）" if boundary else "")),
            "source_registered": t.get("registered"),
            "field_status": t.get("field_status", "missing"),
            "fields": fields,
        }
        ov = (adapt["type_plan"].get("directory_overrides") or {}).get(code)
        if ov:
            item["directory"] = ov["directory"]
            item["directory_basis"] = ov["basis"].strip()

        if not fields:
            item["field_gap"] = "原契约未提供该类 snake_case 字段字典，仅按正文分组建卡"
        if t.get("field_note"):
            item["field_note"] = t["field_note"]
        if t.get("groups"):
            item["groups"] = [
                {"name": g["name"], "items": g["items"], "provenance": {"line": g["line"]}}
                for g in t["groups"]
            ]
        if code in sub_lists and isinstance(sub_lists[code], list):
            item["sub_types"] = {"status": subs, "list": sub_lists[code],
                                 "note": "领域词汇假设，未经来源验证，第三步按章节增删"}
        out[code] = item
    return out


def build_registry() -> dict:
    extract, adapt = load_inputs()
    types = build_types(extract, adapt)
    common = build_common(extract, adapt)

    return {
        "schema_version": "1.0",
        "contract_kind": "knowledge-unit-type-registry",
        "generated_by": "scripts/build_registry.py",
        "generated_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "do_not_edit": "本文件由脚本生成，请修改 domain-adaptation.yaml 后重新生成",
        "domain": {
            "name": adapt["domain"]["name"],
            "code": adapt["domain"]["code"],
            "status": adapt["status"],
            "note": adapt["domain"]["note"].strip(),
        },
        "source_contracts": extract["source_files"],
        "enums": {
            "type": list(types),
            "evidence_status": {
                "values": ["unverified", "source_backed", "partially_verified",
                           "externally_verified", "model_supported"],
                "basis": "KNOWLEDGE-UNIT §2.2 受控值",
            },
            "consensus": {"values": ["tentative", "disputed", "confirmed"],
                          "basis": "KNOWLEDGE-UNIT §2.2"},
            "confidence": {"values": ["low", "medium", "high"], "basis": "KNOWLEDGE-UNIT §2.2"},
            "verification_level": {"values": [f"L{i}" for i in range(1, 8)],
                                   "basis": "KNOWLEDGE-UNIT §5.4 验证入口"},
        },
        "common": common,
        "types": types,
        "hard_constraints": adapt["hard_constraints"],
        "open_questions": adapt["open_questions"],
        "counts": {
            "types": len(types),
            "core_types": sum(1 for t in types.values() if t["role"] == "core"),
            "conditional_types": sum(1 for t in types.values() if t["role"] == "conditional"),
            "type_fields": sum(len(t["fields"]) for t in types.values()),
            "required_fields": sum(1 for t in types.values() for f in t["fields"]
                                   if f["requirement"] == REQ_REQUIRED),
            "required_when_fields": sum(1 for t in types.values() for f in t["fields"]
                                        if f["requirement"] == REQ_WHEN),
            "types_without_fields": [c for c, t in types.items() if not t["fields"]],
        },
    }


def render_contract(reg: dict) -> str:
    L: list[str] = []
    a = L.append
    d = reg["domain"]
    a(f"# 知识元字段契约 · {d['name']}")
    a("")
    a(f"> 本文件由 `scripts/build_registry.py` 生成于 {reg['generated_at']}，请勿手改。")
    a(f"> 机器可读版本：`01-domain/ku-types.yaml`；人工决策：`01-domain/domain-adaptation.yaml`。")
    a(f"> 领域状态：{d['status']}。{d['note']}")
    a("")
    a("## 0. 两条门槛")
    a("")
    a("| 门槛 | 字段 | 含义 |")
    a("|---|---|---|")
    a("| 可建卡 buildable | " + "、".join(f"`{x['name']}`" for x in reg["common"]["buildable"]) + " | 缺任一项不能成卡 |")
    a("| 可升级 verifiable | " + "、".join(f"`{x['name']}`" for x in reg["common"]["verifiable"]) + " | 不阻塞建卡，`consensus` 升级前必须补齐 |")
    a("")
    a("## 1. 类型清单")
    a("")
    a("| 类型 | 中文 | 角色 | 字段数 | 固定目录 |")
    a("|---|---|---|---:|---|")
    for code, t in reg["types"].items():
        a(f"| `{code}` | {t['zh']} | {t['role']} | {len(t['fields']) or '—'} | {('`'+t['directory']+'`') if t['directory'] else '—'} |")
    a("")
    a("## 2. 公共字段")
    a("")
    for key, title in (("buildable", "2.1 建卡必需"), ("verifiable", "2.2 验证必需"),
                       ("conditional", "2.3 条件字段"), ("legacy_name_fields", "2.4 旧名字段（必须保留）")):
        rows = reg["common"][key]
        a(f"### {title}")
        a("")
        a("| 字段 | 含义与填写要求 | 溯源 |")
        a("|---|---|---|")
        for r in rows:
            p = r["provenance"]
            desc = r["desc"] or "（原契约未给说明）"
            if r.get("note"):
                desc += f"<br>**适配注**：{r['note']}"
            a(f"| `{r['name']}` | {desc} | L{p['line']} |")
        a("")
    a("### 2.5 嵌套字段路径（sources / relations / topic_memberships）")
    a("")
    a("| 路径 | 内容 | 溯源 |")
    a("|---|---|---|")
    for r in reg["common"]["nested_paths"]:
        a(f"| `{r['path']}` | {r['desc']} | L{r['provenance']['line']} |")
    a("")

    a("## 3. 各类型专有字段")
    a("")
    for code, t in reg["types"].items():
        a(f"### 3.{list(reg['types']).index(code)+1} {t['zh']} `{code}`")
        a("")
        if t["boundary"]:
            a(f"**对象边界：** {t['boundary']}")
            a("")
        if t.get("role_reason"):
            a(f"**适配说明：** {t['role_reason']}")
            a("")
        if t.get("groups"):
            a("**正文分组（原契约）：** " + " / ".join(g["name"] for g in t["groups"]))
            a("")
        if not t["fields"]:
            a(f"> ⚠ {t.get('field_gap','')}")
            a("")
            continue
        a("| 字段 | 含义 | 要求 | 溯源 |")
        a("|---|---|---|---|")
        for f in t["fields"]:
            req = {"required": "必填", "required_when": f"条件必填（{f.get('when','')}）",
                   "optional": "可选"}[f["requirement"]]
            a(f"| `{f['name']}` | {f['desc']} | {req} | L{f['provenance']['line']} |")
        a("")
        if t.get("field_note"):
            a(f"> 补充：{t['field_note']}")
            a("")
        if t.get("sub_types"):
            a(f"> 领域子类（**{t['sub_types']['status']}**，未经来源验证）：" +
              "、".join(f"`{s}`" for s in t["sub_types"]["list"]))
            a("")

    a("## 4. 硬约束")
    a("")
    a("| 编号 | 规则 | 依据 | 执行 |")
    a("|---|---|---|---|")
    for h in reg["hard_constraints"]:
        a(f"| {h['id']} | {h['rule']} | {h['basis']} | {h['enforcement']} |")
    a("")
    a("## 5. 待第三步章节回答")
    a("")
    for q in reg["open_questions"]:
        a(f"- **{q['id']}** {q['question']}（取决于：{q['blocked_by']}）")
    a("")
    return "\n".join(L)


def render_report(reg: dict, extract: dict) -> str:
    c = reg["counts"]
    L: list[str] = []
    a = L.append
    a("# 类型适配报告")
    a("")
    a(f"生成时间：{reg['generated_at']}　领域：{reg['domain']['name']}（{reg['domain']['status']}）")
    a("")
    a("## 1. 抽取到了什么")
    a("")
    a("| 项目 | 数量 | 说明 |")
    a("|---|---:|---|")
    a(f"| 原始契约文件 | {len(extract['source_files'])} | INFO-KU 字段说明 1 + PNP 通用规则 1 + PNP 按类型 9 |")
    a(f"| 类型（PNP 骨架） | {extract['counts']['pnp_types']} | 全部有中文分组与对象边界 |")
    a(f"| 类型（INFO-KU 独有） | {len(extract['info_only_types'])} | {', '.join(extract['info_only_types']) or '无'} |")
    a(f"| 公共必需字段 | {extract['counts']['common_required']} | INFO-KU §4.1 |")
    a(f"| 公共条件字段 | {extract['counts']['common_conditional']} | INFO-KU §4.2 |")
    a(f"| 旧名字段 | {extract['counts']['common_legacy']} | INFO-KU §4.3，须保留不得删 |")
    a(f"| 嵌套字段路径 | {extract['counts']['nested_paths']} | INFO-KU §5 |")
    a(f"| 类型专有字段（逐字） | {extract['counts']['type_fields_verbatim']} | 8 类有 snake_case 字典 |")
    a("")
    a("## 2. 类型取舍")
    a("")
    a("| 类型 | 中文 | 原始体系 | 本系统 | 理由 |")
    a("|---|---|---|---|---|")
    pnp = set(extract["types"])
    for code, t in reg["types"].items():
        origin = "PNP 九类" if code in pnp else "INFO-KU 八类"
        a(f"| `{code}` | {t['zh']} | {origin} | {t['role']} | {t['role_reason'].split('。')[0]}。 |")
    a("")
    a("## 3. 生成后的规模")
    a("")
    a(f"- 类型 {c['types']} 个：核心 {c['core_types']}，条件 {c['conditional_types']}")
    a(f"- 类型专有字段 {c['type_fields']} 条，其中必填 {c['required_fields']}、条件必填 {c['required_when_fields']}、其余可选")
    if c["types_without_fields"]:
        a(f"- **字段缺口**：{', '.join(c['types_without_fields'])} 在原契约中没有 snake_case 字段字典，"
          "暂只用中文分组建卡；补充字段名属于替原契约立规，本系统不做，留待确认")
    a("")
    a("## 4. 与原始契约的差异（必须知道的三处）")
    a("")
    a("| # | 差异 | 处理 |")
    a("|---|---|---|")
    a("| 1 | 三套体系的类型数不同：手册 15 类、PNP 9 类、INFO-KU 8 类 | 以 PNP 九类为骨架，显式引入 publication 补足设计史需要 |")
    a("| 2 | 公共字段门槛两套说法：INFO-KU 12 项 vs PNP 7 项 | 拆成 buildable / verifiable 两级，见 C1 |")
    a("| 3 | family、archive 无字段字典 | 不代拟字段名，仅用分组；见 C3 |")
    a("")
    a("## 5. 未经来源验证的内容（使用时必须声明）")
    a("")
    a("1. 全部 `sub_types` 子类词表均为假设，状态 `proposed`。")
    a("2. 设计史领域内的必填提升（`field_emphasis`）是建模判断，不是来源结论。")
    a("3. 本系统目前没有任何来源、任何卡片、任何事实；第三步章节进入后才会产生第一批真实内容。")
    a("")
    a("## 6. 下一步")
    a("")
    a("1. 第三步提供设计史章节 → 逐章登记来源（`sources[].citation` + `location` 必须可定位）。")
    a("2. 每建一张卡跑 `scripts/validate_ku.py`，ERROR 不清零不得入库。")
    a("3. 章节消化完一遍后回答 `open_questions` Q1–Q4，再回头增删 `sub_types`。")
    a("")
    return "\n".join(L)


def ensure_dirs(reg: dict) -> list[str]:
    """按注册表的固定目录建出空知识库骨架，方便第三步直接建卡。"""
    made = []
    for code, t in reg["types"].items():
        d = t.get("directory")
        if not d:
            continue
        p = ROOT / d
        if not p.exists():
            p.mkdir(parents=True, exist_ok=True)
            made.append(d)
        keep = p / ".gitkeep"
        if not keep.exists() and not any(p.glob("*.md")):
            keep.write_text("", encoding="utf-8")
    return made


def main() -> int:
    extract, _ = load_inputs()
    reg = build_registry()
    DOMAIN.mkdir(parents=True, exist_ok=True)

    (DOMAIN / "ku-types.yaml").write_text(
        yaml.safe_dump(reg, allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")
    (DOMAIN / "ku-field-contract.md").write_text(render_contract(reg), encoding="utf-8")
    (DOMAIN / "adaptation-report.md").write_text(render_report(reg, extract), encoding="utf-8")

    c = reg["counts"]
    made = ensure_dirs(reg)
    print("已生成：")
    for f in ("ku-types.yaml", "ku-field-contract.md", "adaptation-report.md"):
        print(f"  01-domain/{f}")
    if made:
        print(f"已建目录 {len(made)} 个：" + "、".join(made))
    print(f"类型 {c['types']}（核心 {c['core_types']} / 条件 {c['conditional_types']}）"
          f" · 类型字段 {c['type_fields']}（必填 {c['required_fields']} / 条件必填 {c['required_when_fields']}）")
    if c["types_without_fields"]:
        print(f"字段缺口：{', '.join(c['types_without_fields'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
