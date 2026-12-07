"""生成实例层契约：instance-schema.yaml（机器）+ instance-contract.md（人读）。

输入：00-config/instance-adaptation.yaml（手写决策）
      00-config/boundary-rules.yaml（手写边界规则，提供谓词定义域/值域）
      01-domain/ku-types.yaml（类型层注册表，提供必填与分组）
输出：02-instance/instance-schema.yaml
      02-instance/instance-contract.md

只做装配与渲染，不新增任何判断。所有规则都能指回决策文件的某一条。
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "00-config" / "instance-adaptation.yaml"
BOUNDARY = ROOT / "00-config" / "boundary-rules.yaml"
REGISTRY = ROOT / "01-domain" / "ku-types.yaml"
OUT = ROOT / "02-instance"

SEV_LABEL = {"E": "ERROR", "W": "WARN", "I": "INFO"}


def load_yaml(p: Path) -> dict:
    with p.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def build_schema(conf: dict, reg: dict) -> dict:
    preds: dict[str, dict] = {}
    # observed / proposed / proposed_from_chapter1 / proposed_from_chapterN …
    # 任何以 proposed 开头的键都并入，状态一律当 proposed；不写死章节名。
    for key, items in conf["relation_predicates"].items():
        if not isinstance(items, list) or not (key == "observed" or key.startswith("proposed")):
            continue
        for item in items:
            if key == "observed":
                preds[item["name"]] = {**item, "status": item.get("status", "observed")}
                continue
            preds[item["name"]] = {**item, "status": "proposed"}
            inv = item.get("inverse")
            if inv and inv not in preds:
                preds[inv] = {
                    "name": inv,
                    "zh": f"{item['zh']}（反向）",
                    "inverse": item["name"],
                    "status": "proposed",
                    "domain": item.get("range", []),
                    "range": item.get("domain", []),
                }
    # 反向谓词：显式登记过的保留原状态；没登记的补一条 derived_inverse，
    # 使"只有正向、写成反向"的卡不至于被判成未登记谓词。
    for name in list(preds.values()):
        inv = name.get("inverse")
        if inv and inv not in preds:
            preds[inv] = {
                "name": inv,
                "zh": f"{name.get('zh', '')}（反向）",
                "inverse": name["name"],
                "status": "derived_inverse",
                "domain": name.get("range", []),
                "range": name.get("domain", []),
            }
    # ---- 边界：把 boundary-rules.yaml 的定义域/值域并入谓词 ----
    # 原契约只有部分谓词带 domain/range，缺的那些等于没有边界。
    # 规则文件是手写的唯一源，这里只做合并，不做判断。
    bounds = (load_yaml(BOUNDARY).get("predicate_bounds") or {})
    for name, spec in preds.items():
        b = bounds.get(name)
        if b:
            spec.update(b)
            spec["bounds_from"] = "00-config/boundary-rules.yaml"
    # 反向谓词继承正向的两端（对调），未显式登记的也要有边界
    for name, spec in list(preds.items()):
        inv = spec.get("inverse")
        if not inv or inv not in preds:
            continue
        if preds[inv].get("domain") and preds[inv].get("range"):
            continue
        if not spec.get("domain") or not spec.get("range"):
            continue
        preds[inv]["domain"] = list(spec.get("range") or [])
        preds[inv]["range"] = list(spec.get("domain") or [])
        if spec.get("same_level"):
            preds[inv]["same_level"] = spec["same_level"]
        preds[inv]["bounds_from"] = spec.get("bounds_from", "")
    unbounded = sorted(n for n, s in preds.items()
                       if not s.get("domain") or not s.get("range"))

    return {
        "schema_version": conf["schema_version"],
        "kind": "instance-contract",
        "generated_by": "scripts/build_instance_contract.py",
        "generated_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "do_not_edit": "本文件由脚本生成。要改规则，改 00-config/instance-adaptation.yaml 后重跑。",
        "lineage": conf["lineage"],
        "top_level_keys": conf["top_level_keys"],
        "skeleton": conf["skeleton"],
        "relation_source": conf["relation_source"],
        "type_routing": conf["type_routing"],
        "source_object": conf["source_object"],
        "status_ceiling": conf["status_ceiling"],
        "predicates": preds,
        "predicate_bounds": {
            "source": "00-config/boundary-rules.yaml",
            "bounded": len(preds) - len(unbounded),
            "unbounded": unbounded,
        },
        "predicate_aliases": conf["relation_predicates"]["aliases"],
        "checks": conf["checks"],
        "open_questions": conf["open_questions"],
        "types": {
            "enum": reg["enums"]["type"],
            "required": [x["name"] for x in reg["common"]["buildable"]],
            "groups": {k: [g["name"] for g in (v.get("groups") or [])]
                       for k, v in reg["types"].items()},
            "field_counts": {k: len(v.get("fields") or []) for k, v in reg["types"].items()},
            "role": {k: v["role"] for k, v in reg["types"].items()},
            "sub_types": {k: ((v.get("sub_types") or {}).get("list") or [])
                          for k, v in reg["types"].items()},
        },
        "counts": {
            "checks": len(conf["checks"]),
            "predicates": len(preds),
            "alias": len(conf["relation_predicates"]["aliases"]),
            "types": len(reg["types"]),
            "required_keys": len(reg["common"]["buildable"]),
        },
    }


def render(schema: dict) -> str:
    s = schema
    L: list[str] = []
    a = L.append

    a("# 具体知识元 · 实例契约")
    a("")
    a("> 生成物，勿手改。来源：`00-config/instance-adaptation.yaml` + `01-domain/ku-types.yaml`。")
    a(f"> 生成时间：{s['generated_at']}　校验码 {s['counts']['checks']} 条　谓词 {s['counts']['predicates']} 个　类型 {s['counts']['types']} 个")
    a("")
    a("类型层回答「有哪些类型、每类有哪些字段」；本契约回答「**一张具体的卡怎样才算成立**」。")
    a("")
    a("---")
    a("")
    a("## 1 血统")
    a("")
    a(f"接受 **{s['lineage']['accepted']}**，拒收 **{s['lineage']['rejected']}**。")
    a("")
    a(f"- 理由：{s['lineage']['reason'].strip()}")
    a(f"- 代价：{s['lineage']['cost'].strip()}")
    a("")
    a("实测依据：")
    for e in s["lineage"]["evidence"]:
        a(f"- {e}")
    a("")
    a("## 2 顶层键白名单")
    a("")
    a("| 类别 | 键 |")
    a("|---|---|")
    a("| 必填 | " + " · ".join(f"`{k}`" for k in s["types"]["required"]) + " |")
    a("| 可选 | " + " · ".join(f"`{k}`" for k in s["top_level_keys"]["optional"]) + " |")
    a("")
    a("多一个即 `META.UNKNOWN_KEY` ERROR；少一个即 `META.REQUIRED` ERROR。")
    a("以下键属于另一血统，出现即判 `LINEAGE.OTHER`：")
    a("`" + "` `".join(s["top_level_keys"]["forbidden_examples"]) + "`")
    a("")
    a("**扩展口子**：`sub_type` 与 `tags` 是类型层保留的合法入口，不算新增字段。")
    a("`sub_type` 必须落在下表词表内（不在则 `META.SUBTYPE_UNKNOWN`）；`tags` 只能是简短的字符串列表。")
    a("被禁止的不是这两个键，而是把 Topic / Theme / Dimension 结构搬进卡内——"
      "那会让知识发现层的结构随单卡漂移。")
    a("")
    a("| 类型 | 子类词表（全部 proposed，未经验证） |")
    a("|---|---|")
    for t, lst in (s["types"].get("sub_types") or {}).items():
        a(f"| `{t}` | " + ("、".join(f"`{x}`" for x in lst) if lst else "—") + " |")
    a("")
    a("## 3 正文骨架")
    a("")
    a("```text")
    a("---")
    a("title / name_en / type / evidence_status / sources / created / updated")
    a("[process_ref]  [relations]")
    a("---")
    a("")
    a("## 内容")
    a("")
    a("### 描述            ← 中文段 + English 段，句末标 (S1–S3)")
    a("")
    a("### <类型字段组>     ← 三列表格：项目 | 内容 | 依据")
    a("")
    a("## 关系与证据")
    a("")
    a("### 关系记录         ← 三列表格：方向与关系 | 关联知识元 | 语境与证据")
    a("```")
    a("")
    a("字段表「依据」列不得为空：空着等于这一行没有来源，属编造嫌疑（`EVID.BASIS_EMPTY`）。")
    a("")
    a("## 4 来源对象")
    a("")
    a("| 子键 | 要求 | 说明 |")
    a("|---|---|---|")
    a("| `citation` | 必填 | 可定位的责任者 + 题名 + 版本/出处 |")
    a("| `location` | 必填 | 页码 / 行号 / 档号；只写「见原书」不算 |")
    a("| `sentence_summary` | 必填 | 这条来源支撑了什么断言 |")
    a("| `evidence_ref` | 建议 | `doc_id` / `source_file` / `source_span`，用于回查 |")
    a("| `original_quotes` | 全卡至少一条 | 单条 ≥ "
      f"{s['source_object']['quote_requirement']['min_chars']} 字符，且必须是原文 |")
    a("")
    a("引文与摘要几乎相同 → `SRC.MIMIC` ERROR（H3：不得把句意摘要反译成引文）。")
    a("")
    a("### 独立性")
    a("")
    a(f"- 分组键：{s['source_object']['independence']['key']}")
    a(f"- 规则：{s['source_object']['independence']['rule']}")
    a(f"- 实测陷阱：{s['source_object']['independence']['observed_trap'].strip()}")
    a("")
    a("| 域名类别 | 可支撑 | 域名 |")
    a("|---|---|---|")
    for cls, label in (("authority", "外部核验"), ("repository", "仅指向，不算著录"), ("open_reference", "不可作终局依据")):
        a(f"| `{cls}` | {label} | " + " · ".join(s["source_object"]["domain_classes"].get(cls, [])) + " |")
    a("")
    a("## 5 状态怎么算")
    a("")
    a("| 情形 | 结构上限 |")
    a("|---|---|")
    for k, v in s["status_ceiling"]["rule"].items():
        a(f"| {k} | `{v}` |")
    a("")
    a("声明高于上限 → `META.STATUS_OVERCLAIM` ERROR；低于上限 → `META.STATUS_UNDERCLAIM` INFO。")
    a("原契约按「逐条陈述取最低值」定状态，低声明合法，脚本不自动升级。")
    a("")
    a("## 6 类型路由")
    a("")
    for d in s["type_routing"]["detectors"]:
        a(f"**{d['id']}　`{d['from']}` → `{d['to']}`**（动作：{d['action']}，命中阈值 {d['min_signals']}/{len(d['signals'])}）")
        a("")
        a("| 信号 | 判据 |")
        a("|---|---|")
        for sig in d["signals"]:
            if sig.get("pattern"):
                cell = "`" + sig["pattern"] + "`"
            else:
                cell = f"frontmatter 存在字段 `{sig.get('field')}`"
            a(f"| `{sig['id']}` | {cell} |")
        a("")
        a(d["note"].strip())
        a("")
    a("边界规则：" + s["type_routing"]["boundary_rule"].strip())
    a("")
    a("## 7 关系谓词")
    a("")
    a(f"登记 {s['counts']['predicates']} 个（含反向与拟增）。别名 {s['counts']['alias']} 组，出现即 WARN。")
    pb = s.get("predicate_bounds") or {}
    if pb:
        a("")
        a(f"两端类型约束全部来自 `00-config/boundary-rules.yaml`：已约束 {pb['bounded']} 个，"
          f"缺约束 {len(pb['unbounded'])} 个。原契约只给了部分谓词定义域，缺的那些等于没有边界。")
        if pb["unbounded"]:
            a("仍未约束：" + "、".join(f"`{x}`" for x in pb["unbounded"]))
    a("")
    a("| 谓词 | 中文 | 反向 | 定义域 → 值域 | 同层 | 状态 |")
    a("|---|---|---|---|---|---|")
    for name, p in s["predicates"].items():
        dom = ",".join(p.get("domain") or []) or "—"
        rng = ",".join(p.get("range") or []) or "—"
        lv = p.get("same_level")
        lv = "严格" if lv in (True, "strict") else ("降级" if lv == "warn" else "—")
        a(f"| `{name}` | {p.get('zh', '')} | `{p.get('inverse', '—')}` | {dom} → {rng} | {lv} | {p['status']} |")
    a("")
    a("别名替换表：")
    a("")
    for k, v in s["predicate_aliases"].items():
        a(f"- `{k}` → `{v}`")
    a("")
    a("## 8 校验码")
    a("")
    a("| 码 | 级别 | 含义 |")
    a("|---|---|---|")
    for code, meta in s["checks"].items():
        a(f"| `{code}` | {SEV_LABEL.get(meta['level'], meta['level'])} | {meta['meaning']} |")
    a("")
    a("## 9 待章节回答")
    a("")
    for q in s["open_questions"]:
        a(f"- **{q['id']}** {q['question']}")
        a(f"  - 当前：{q.get('current', '—')}")
        if q.get("need"):
            a(f"  - 待定：{q['need']}")
    a("")
    return "\n".join(L) + "\n"


def main() -> int:
    conf, reg = load_yaml(CONFIG), load_yaml(REGISTRY)
    schema = build_schema(conf, reg)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "instance-schema.yaml").write_text(
        yaml.safe_dump(schema, allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")
    (OUT / "instance-contract.md").write_text(render(schema), encoding="utf-8")
    c = schema["counts"]
    print("实例契约已生成：")
    print(f"  02-instance/instance-schema.yaml   校验码 {c['checks']} · 谓词 {c['predicates']} · 类型 {c['types']}")
    print(f"  02-instance/instance-contract.md   必填键 {c['required_keys']} · 别名 {c['alias']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
