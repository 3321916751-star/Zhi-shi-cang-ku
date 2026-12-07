#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从原始契约机械抽取知识元类型与字段。

设计原则：
  本脚本只做「解析」，不做「推断」。凡输出到 _contract-extract.json 的每一条
  字段、分组、边界描述，都必须能在原文件里找到对应行，并附带 文件 + 行号。
  任何在原文件中找不到的字段名，都不允许出现在这里。

输入（只读）：<KD_SOURCE_ROOT>/知识元分析/
  - INFO-KU/知识元内容与字段详细说明.md   -> 公共字段 + 8 类 snake_case 字段
  - PNP-KU/按类型/0[1-9]-*.md            -> 9 类中文分组、目录、对象边界、登记数

输出：01-domain/_contract-extract.json
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent          # my-agent/
DEFAULT_SRC = Path("D:/知识库")
INFO_KU = Path("知识元分析/INFO-KU/知识元内容与字段详细说明.md")
PNP_DIR = Path("知识元分析/PNP-KU/按类型")
PNP_COMMON = Path("知识元分析/PNP-KU/按类型/00-通用规则与元数据.md")

# 顶层字段行：| `field_name` | 说明 |
FIELD_ROW = re.compile(r"^\|\s*`([A-Za-z_][A-Za-z0-9_.]*(?:\[\])?[A-Za-z0-9_.\[\]]*)`\s*\|\s*(.+?)\s*\|\s*$")
# 三列表：| `field` | 值／用途 | 启用与边界 |
FIELD_ROW3 = re.compile(r"^\|\s*`([A-Za-z_][\w.]*)`\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|\s*$")
# 嵌套路径行：| `sources[].citation` | 说明 |
NESTED_ROW = re.compile(r"^\|\s*`([A-Za-z_][\w.\[\]]*)`\s*\|\s*(.+?)\s*\|\s*$")
HEAD_TYPE = re.compile(r"^###\s+6\.\d+\s+(.+?)（(\w+)）")
PNP_TYPE = re.compile(r"^#\s+(\S+?)\s+`(\w+)`")


def read(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8").splitlines()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def section_end(lines: list[str], start: int) -> int:
    """返回从 start 之后第一个同级或更高级标题的行号。"""
    for i in range(start + 1, len(lines)):
        if lines[i].startswith("### ") or lines[i].startswith("## "):
            return i
    return len(lines)


def find(lines: list[str], prefix: str) -> int:
    for i, line in enumerate(lines):
        if line.startswith(prefix):
            return i
    return -1


def parse_fields(lines: list[str], start: int, end: int, pattern=FIELD_ROW) -> list[dict]:
    """抽 section 内的字段表格行，保留行号（1 基）。"""
    out = []
    for i in range(start, end):
        m = pattern.match(lines[i])
        if not m:
            continue
        field, desc = m.group(1).strip(), m.group(2).strip()
        out.append({"field": field, "desc": desc, "line": i + 1})
    return out


def parse_common(lines: list[str]) -> dict:
    """§4.1 必需 / §4.2 条件 / §4.3 旧名 / §5 嵌套路径。"""
    result: dict[str, list[dict]] = {"required": [], "conditional": [], "legacy": [], "nested": []}

    for key, prefix in (("required", "### 4.1"), ("conditional", "### 4.2")):
        s = find(lines, prefix)
        if s < 0:
            raise SystemExit(f"原文件中找不到章节：{prefix}")
        result[key] = parse_fields(lines, s + 1, section_end(lines, s))

    # §4.3 存在「`a`、`b` | 说明」这种一行多字段的写法，需逐格取出所有反引号字段
    s = find(lines, "### 4.3")
    if s < 0:
        raise SystemExit("原文件中找不到章节：### 4.3")
    for i in range(s + 1, section_end(lines, s)):
        row = re.match(r"^\|\s*(.+?)\s*\|\s*(.+?)\s*\|\s*$", lines[i])
        if not row or set(row.group(1)) <= set("-: "):
            continue
        for field in re.findall(r"`([A-Za-z_][\w.]*)`", row.group(1)):
            result["legacy"].append({"field": field, "desc": row.group(2).strip(), "line": i + 1})

    # §5 嵌套字段（sources[] / relations[] / topic_memberships[] ...）
    s = find(lines, "## 5. 嵌套字段")
    e = find(lines, "## 6. ")
    if s > 0 and e > s:
        for item in parse_fields(lines, s, e, NESTED_ROW):
            if "[]" in item["field"]:
                result["nested"].append(item)
    return result


def parse_info_types(lines: list[str]) -> dict[str, dict]:
    """§6.1–6.8：每类的 snake_case 字段与补充条件字段说明。"""
    types: dict[str, dict] = {}
    heads = [(i, HEAD_TYPE.match(lines[i])) for i in range(len(lines))]
    heads = [(i, m) for i, m in heads if m]
    for idx, (line_no, m) in enumerate(heads):
        zh, code = m.group(1).strip(), m.group(2).strip()
        end = section_end(lines, line_no)
        fields = parse_fields(lines, line_no + 1, end)
        # 「补充条件字段：...」段落里提到的字段，单独记录，不并入主表
        note = ""
        for i in range(line_no + 1, end):
            if lines[i].startswith("补充条件字段"):
                note = lines[i].strip()
                break
        # 标题与表格之间的引导段（原契约对该类型核心的概述），可作对象边界
        lead = []
        for i in range(line_no + 1, end):
            if lines[i].startswith("|"):
                break
            if lines[i].strip():
                lead.append(lines[i].strip())
        types[code] = {
            "zh": zh,
            "fields": fields,
            "lead": " ".join(lead),
            "lead_line": line_no + 1,
            "field_note": note,
            "field_note_line": next((i + 1 for i in range(line_no + 1, end)
                                     if lines[i].startswith("补充条件字段")), None),
            "source": str(INFO_KU).replace("\\", "/"),
        }
    return types


def parse_pnp(path: Path) -> dict:
    """按类型文档：中文分组、固定目录、对象边界、登记数。"""
    lines = read(path)
    m = PNP_TYPE.match(lines[0])
    if not m:
        raise SystemExit(f"无法识别类型标题：{path.name} -> {lines[0]}")
    zh, code = m.group(1), m.group(2)

    meta = {"directory": None, "boundary": None, "registered": None, "meta_line": None}
    s = find(lines, "## 对象边界与目录")
    if s >= 0:
        meta["meta_line"] = s + 1
        for i in range(s + 1, section_end(lines, s)):
            cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
            if len(cells) < 2:
                continue
            k, v = cells[0], cells[1]
            if k == "固定目录":
                meta["directory"] = v.strip("`")
            elif k == "对象边界":
                meta["boundary"] = v
            elif k == "登记数":
                meta["registered"] = int(v.replace(",", ""))

    groups = []
    s = find(lines, "## 写作字段")
    if s >= 0:
        for i in range(s + 1, section_end(lines, s)):
            row = re.match(r"^\|\s*([^|]+?)\s*\|\s*(.+?)\s*\|\s*$", lines[i])
            if not row:
                continue
            name = row.group(1).strip()
            if name in ("分组", "---") or set(name) <= set("-: "):
                continue
            groups.append({"name": name, "items": row.group(2).strip(), "line": i + 1})

    return {"zh": zh, "code": code, "groups": groups, "source": str(path.relative_to(path.parents[2])).replace("\\", "/"), **meta}


def parse_pnp_common(path: Path) -> dict:
    """PNP §2.1 最小字段 + §2.2 按实际情况启用的字段。

    INFO-KU §4.2 未收录的字段（如 process_ref）在这里补上，
    否则真实卡片会被误判为「未知字段」。
    """
    lines = read(path)
    out: dict[str, list[dict]] = {"minimal": [], "conditional": []}
    s = find(lines, "### 2.1")
    if s >= 0:
        out["minimal"] = parse_fields(lines, s + 1, section_end(lines, s))
    s = find(lines, "### 2.2")
    if s >= 0:
        for i in range(s + 1, section_end(lines, s)):
            m = FIELD_ROW3.match(lines[i])
            if not m:
                continue
            out["conditional"].append(
                {"field": m.group(1), "desc": f"{m.group(2)}　边界：{m.group(3)}", "line": i + 1}
            )
    return out


def main() -> int:
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_SRC
    info_path = src / INFO_KU
    if not info_path.exists():
        raise SystemExit(f"找不到原始契约：{info_path}")

    info_lines = read(info_path)
    common = parse_common(info_lines)
    info_types = parse_info_types(info_lines)

    pnp_types = {}
    for p in sorted((src / PNP_DIR).glob("0[1-9]-*.md")):
        t = parse_pnp(p)
        pnp_types[t["code"]] = t

    pnp_common_path = src / PNP_COMMON
    pnp_common = parse_pnp_common(pnp_common_path) if pnp_common_path.exists() else {
        "minimal": [], "conditional": []}

    # 合并：以 PNP 九类为骨架，INFO-KU 补 snake_case 字段
    types: dict[str, dict] = {}
    for code, p in pnp_types.items():
        info = info_types.get(code, {})
        types[code] = {
            "zh": p["zh"],
            "code": code,
            "directory": p["directory"],
            "boundary": p["boundary"],
            "registered": p["registered"],
            "groups": p["groups"],
            "fields": info.get("fields", []),
            "field_status": "verbatim" if info.get("fields") else "missing",
            "field_note": info.get("field_note", ""),
            "info_lead": info.get("lead", ""),
            "info_lead_line": info.get("lead_line"),
            "sources": [p["source"], info.get("source", "")] if info else [p["source"]],
        }

    # 只存在于 INFO-KU 的类型（如 publication），单独记录，供适配时决定是否引入
    extra = {c: v for c, v in info_types.items() if c not in types}

    out = {
        "schema": "contract-extract/1",
        "source_root": str(src).replace("\\", "/"),
        "source_files": [
            {"path": str(INFO_KU).replace("\\", "/"), "sha256": sha256(info_path), "lines": len(info_lines)},
            *[
                {
                    "path": str(p.relative_to(src)).replace("\\", "/"),
                    "sha256": sha256(p),
                    "lines": len(read(p)),
                }
                for p in ([pnp_common_path] if pnp_common_path.exists() else [])
                + sorted((src / PNP_DIR).glob("0[1-9]-*.md"))
            ],
        ],
        "common": common,
        "pnp_common": pnp_common,
        "types": types,
        "info_only_types": extra,
        "counts": {
            "pnp_types": len(types),
            "info_types": len(info_types),
            "common_required": len(common["required"]),
            "common_conditional": len(common["conditional"]),
            "common_legacy": len(common["legacy"]),
            "nested_paths": len(common["nested"]),
            "type_fields_verbatim": sum(len(t["fields"]) for t in types.values()),
            "types_without_field_contract": [c for c, t in types.items() if not t["fields"]],
        },
    }

    dest = ROOT / "01-domain/_contract-extract.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    c = out["counts"]
    print(f"已抽取 -> {dest.relative_to(ROOT)}")
    print(f"  类型骨架 {c['pnp_types']} 类（INFO-KU 另有 {len(extra)} 类未在 PNP 中：{', '.join(extra) or '无'}）")
    print(f"  公共字段：必需 {c['common_required']} · 条件 {c['common_conditional']} · 旧名 {c['common_legacy']} · 嵌套 {c['nested_paths']}")
    print(f"  PNP 通用附带：最小字段 {len(pnp_common['minimal'])} · 条件字段 {len(pnp_common['conditional'])}")
    print(f"  类型字段（逐字）{c['type_fields_verbatim']} 条")
    if c["types_without_field_contract"]:
        print(f"  [!] 无 snake_case 字段契约：{', '.join(c['types_without_field_contract'])}（适配时须另行处理）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
