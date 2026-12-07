#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""知识元卡片校验器。

按 01-domain/ku-types.yaml 检查一张 Markdown 知识元卡：
  硬门槛（buildable 字段）、类型枚举、证据完整性、以及「不许编造」的四条机械检查
  （摘要冒充引文 / 跨机路径 / 占位符残留 / 工作流水账混入知识字段）。

用法：
    python scripts/validate_ku.py 04-knowledge/units/works/xxx.md
    python scripts/validate_ku.py 04-knowledge/units            # 递归扫目录
    python scripts/validate_ku.py card.md --lenient             # 未知顶层字段降为 WARN
    python scripts/validate_ku.py card.md --json

退出码：0 无 ERROR，1 有 ERROR。
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "01-domain/ku-types.yaml"

E, W, I = "ERROR", "WARN", "INFO"

# 占位符：建卡时若残留，说明内容没写完。
# 注意不匹配 <...>：原契约用 <路径> 写 Markdown 链接，属合法语法。
PLACEHOLDER = re.compile(r"\b(TODO|TBD|XXX|FIXME)\b|待填")
# 工作流水账：原契约要求移到工作包 / 过程记录，不得写入知识字段
PROCESS_TRACE = re.compile(r"(本轮|本次调整|本次收窄|批次|Batch\s*\d+|门禁通过|字段保持不变|待补清单)")
# 他人机器的绝对路径
FOREIGN_PATH = re.compile(r"^[A-Za-z]:[\\/]")
# 出处引用 S1，具体章页……  原契约同时用 S1–S6 表示项目阶段，故只认「S数字+标点」，
# 且命中后仅作提示不判失败（见 INFO-KU §3：「S1、S2 不能误读成项目阶段编号」）。
S_REF = re.compile(r"S(\d+)[，,。；;]")


def load_registry() -> dict:
    if not REGISTRY.exists():
        raise SystemExit("缺少 01-domain/ku-types.yaml，请先运行 scripts/build_registry.py")
    return yaml.safe_load(REGISTRY.read_text(encoding="utf-8"))


def known_keys(reg: dict) -> set[str]:
    c = reg["common"]
    keys = {"title", "name_en", "type", "sources", "created", "updated"}
    for k in ("buildable", "verifiable", "conditional", "legacy_name_fields"):
        keys |= {x["name"] for x in c[k]}
    return {k for k in keys if "[" not in k}


def split_card(text: str):
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, text, "文件未以 YAML frontmatter 开头（首行必须是 ---）"
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            fm = "\n".join(lines[1:i])
            body = "\n".join(lines[i + 1:])
            try:
                data = yaml.safe_load(fm) or {}
            except yaml.YAMLError as exc:
                return None, body, f"frontmatter YAML 解析失败：{exc}"
            if not isinstance(data, dict):
                return None, body, "frontmatter 不是键值映射"
            return data, body, None
    return None, text, "frontmatter 未闭合（找不到第二处 ---）"


def norm(s) -> str:
    return re.sub(r"\s+", "", str(s or ""))


def validate_file(path: Path, reg: dict, lenient: bool = False) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    text = path.read_text(encoding="utf-8")
    fm, body, err = split_card(text)
    if err:
        return [(E, err)]
    assert fm is not None

    known = known_keys(reg)
    types = reg["types"]
    enums = reg["enums"]

    # 1. 建卡硬门槛
    for item in reg["common"]["buildable"]:
        v = fm.get(item["name"])
        if v is None or (isinstance(v, str) and not v.strip()) or (isinstance(v, (list, dict)) and not v):
            out.append((E, f"缺建卡必需字段 `{item['name']}`（{item['desc'][:24]}…）"))

    # 2. 类型
    t = fm.get("type")
    if t and t not in types:
        out.append((E, f"type=`{t}` 不在注册表类型清单中：{'、'.join(types)}"))
        t = None

    # 3. 枚举
    es = fm.get("evidence_status")
    if es and es not in enums["evidence_status"]["values"]:
        out.append((E, f"evidence_status=`{es}` 非法，允许：{'/'.join(enums['evidence_status']['values'])}"))
    for key, enum in (("consensus", "consensus"), ("confidence", "confidence")):
        v = fm.get(key)
        if v and v not in enums[enum]["values"]:
            out.append((E, f"{key}=`{v}` 非法，允许：{'/'.join(enums[enum]['values'])}"))

    # 4. 未知顶层字段（H1：不得新增元数据字段）
    for k in fm:
        if k not in known:
            lvl = W if lenient else E
            out.append((lvl, f"未知顶层字段 `{k}`——契约禁止新增元数据字段，"
                             f"领域扩展请走 sub_type / tags / 正文分组"))

    # 5. 来源与证据
    srcs = fm.get("sources")
    if srcs is not None and not isinstance(srcs, list):
        out.append((E, "sources 必须是列表"))
        srcs = []
    srcs = srcs or []
    for i, s in enumerate(srcs, 1):
        if not isinstance(s, dict):
            out.append((E, f"sources[{i}] 不是对象"))
            continue
        for k in ("citation", "location"):
            if not str(s.get(k) or "").strip():
                out.append((E, f"sources[{i}].{k} 为空——来源必须可引用、可定位"))
        for q in (s.get("original_quotes") or []):
            if not isinstance(q, dict):
                continue
            qt, ss = norm(q.get("text")), norm(s.get("sentence_summary"))
            if qt and ss and qt == ss:
                out.append((E, f"sources[{i}] 引文与句意摘要完全相同——"
                               f"H3：不得用摘要冒充原文引文"))
            if q.get("text") and not q.get("source_span"):
                out.append((W, f"sources[{i}] 引文缺 source_span，无法定位"))
        ref = s.get("evidence_ref") or {}
        sf = str(ref.get("source_file") or "") if isinstance(ref, dict) else ""
        if sf and FOREIGN_PATH.match(sf):
            out.append((W, f"sources[{i}].evidence_ref.source_file 是绝对路径（{sf[:32]}…）——"
                           f"H4：应为项目内相对路径或 URL"))

    if "source_count" in fm:
        try:
            if int(fm["source_count"]) != len(srcs):
                out.append((E, f"source_count={fm['source_count']} 与 sources 实际条数 {len(srcs)} 不一致"))
        except (TypeError, ValueError):
            out.append((E, "source_count 不是整数"))

    # 6. 共识升级条件
    if fm.get("consensus") and fm["consensus"] != "tentative":
        for k in ("last_verified", "verification_level"):
            if not fm.get(k):
                out.append((E, f"consensus=`{fm['consensus']}` 但缺 `{k}`——"
                               f"验证状态不得凭空声明"))

    # 7. 正文结构（采用 PNP 三部分骨架；INFO-KU 九段式示范稿不兼容）
    for sec in ("## 内容", "## 关系与证据"):
        if sec not in body:
            out.append((E, f"正文缺 `{sec}` 一节——本系统采用「元数据 / 内容 / 关系与证据」"
                           f"三部分骨架，INFO-KU 九段式旧稿需改版"))
    if "## 内容" in body and "### 描述" not in body:
        out.append((W, "正文缺 `### 描述` 小节"))
    if "### 描述" in body:
        d = body.split("### 描述", 1)[1].split("\n###", 1)[0]
        if "中文" not in d:
            out.append((W, "描述缺中文段"))
        if "English" not in d and "英文" not in d:
            out.append((W, "描述缺英文对应段"))

    # 8. 出处引用 S1..Sn（软检查：S 也可能是项目阶段号）
    refs = {int(m) for m in S_REF.findall(body)}
    if refs and srcs and max(refs) > len(srcs):
        out.append((W, f"正文出现 S{max(refs)}，但只有 {len(srcs)} 条来源——"
                       f"若 S 指阶段号可忽略，指来源则需补绑"))

    # 9. 占位符与流水账
    for m in sorted({x.group(0) for x in PLACEHOLDER.finditer(text)}):
        out.append((E, f"残留占位符 `{m}`——内容未写完"))
    traces = sorted(set(PROCESS_TRACE.findall(body)))
    if traces:
        out.append((W, f"H5：正文含工作流水账用语 {'、'.join(traces)}——应移入工作包"))

    # 10. 类型提示
    if t and not types[t]["fields"]:
        out.append((I, f"类型 `{t}` 原契约无字段字典，仅按正文分组校验"))

    return out


def collect(targets: list[str]) -> list[Path]:
    files: list[Path] = []
    for t in targets:
        p = Path(t)
        if p.is_dir():
            files += sorted(p.rglob("*.md"))
        elif p.exists():
            files.append(p)
        else:
            print(f"[跳过] 路径不存在：{t}")
    return files


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = {a for a in sys.argv[1:] if a.startswith("--")}
    if not args:
        print(__doc__)
        return 2

    reg = load_registry()
    files = collect(args)
    if not files:
        print("没有可校验的 .md 文件")
        return 2

    report, errors, warns = [], 0, 0
    for f in files:
        issues = validate_file(f, reg, lenient="--lenient" in flags)
        errors += sum(1 for s, _ in issues if s == E)
        warns += sum(1 for s, _ in issues if s == W)
        report.append({"file": str(f), "issues": [{"level": s, "msg": m} for s, m in issues]})

    if "--json" in flags:
        print(json.dumps({"summary": {"files": len(files), "errors": errors, "warns": warns},
                          "results": report}, ensure_ascii=False, indent=2))
    else:
        for r in report:
            if not r["issues"]:
                print(f"[通过] {r['file']}")
                continue
            print(f"\n[{Path(r['file']).name}]")
            for it in r["issues"]:
                mark = {E: "✗", W: "!", I: "·"}[it["level"]]
                print(f"  {mark} {it['level']:5s} {it['msg']}")
        print(f"\n共 {len(files)} 个文件 · ERROR {errors} · WARN {warns}")

    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
