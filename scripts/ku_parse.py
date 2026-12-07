"""具体知识元（一张卡）的解析库。

只做机械解析，不做语义判断：
- frontmatter（YAML）
- 正文按 `## ` / `### ` 切成节
- 节内的 markdown 表格、段落、列表项
- sources / relations 的结构化读取

血统判定：PNP 血统（9 个顶层键，## 内容 + ## 关系与证据）；
INFO-KU 血统（含 topic_memberships / tags 等键，九段式正文）。
两套并存，由调用方决定是否接受。
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

import yaml

FRONTMATTER = re.compile(r"\A---\s*\n(.*?)\n---\s*(?:\n|\Z)", re.S)
HEADING = re.compile(r"^(#{2,3})\s+(.+?)\s*$")
TABLE_SEP = re.compile(r"^\|?[\s:|-]+\|[\s:|-]*$")
S_REF = re.compile(r"[（(]\s*(S\s*\d+(?:\s*[–—\-~,，、]\s*S?\s*\d+)*)\s*[)）]")

# 只有 INFO-KU v2 才有的顶层键；出现任意一个即判为另一血统。
# sub_type / tags 不在此列：它们是类型层保留的领域扩展口子，PNP 血统也允许。
INFO_KU_KEYS = {
    "primary_domain", "secondary_domains", "primary_dimension",
    "secondary_dimensions", "primary_theme", "secondary_themes", "role_in_theme",
    "topic_memberships", "hierarchy_scope_note", "name_zh",
    "language_original", "translation_status", "translation_note",
    "scope_note",
}

PROCESS_NOISE = [
    "本轮", "本次", "本批", "本卡", "已复读", "门禁通过", "Batch", "batch",
    "待补", "待填", "后续处理", "下一轮", "此处略", "暂略",
]


@dataclass
class Table:
    header: list[str]
    rows: list[list[str]]
    line: int

    def col(self, *names: str) -> int | None:
        for i, h in enumerate(self.header):
            for n in names:
                if n in h:
                    return i
        return None

    def get(self, row: list[str], *names: str) -> str:
        i = self.col(*names)
        if i is None or i >= len(row):
            return ""
        return row[i].strip()


@dataclass
class Section:
    level: int
    title: str
    body: str
    line: int
    tables: list[Table] = field(default_factory=list)


@dataclass
class Card:
    path: Path
    text: str
    fm: dict = field(default_factory=dict)
    fm_error: str = ""
    body: str = ""
    sections: list[Section] = field(default_factory=list)
    lineage: str = "unknown"

    # ---- 便捷访问 ----
    @property
    def slug(self) -> str:
        return self.path.stem

    @property
    def type(self) -> str:
        return str(self.fm.get("type") or "").strip()

    @property
    def sources(self) -> list[dict]:
        s = self.fm.get("sources")
        return [x for x in s if isinstance(x, dict)] if isinstance(s, list) else []

    @property
    def fm_relations(self) -> list[dict]:
        r = self.fm.get("relations")
        return [x for x in r if isinstance(x, dict)] if isinstance(r, list) else []

    def section(self, *titles: str) -> Section | None:
        for sec in self.sections:
            for t in titles:
                if t in sec.title:
                    return sec
        return None

    def parent_of(self, sec: Section) -> Section | None:
        """找一个 ### 节所属的 ## 节。"""
        parent = None
        for s in self.sections:
            if s is sec:
                return parent
            if s.level == 2:
                parent = s
        return None

    def subsections(self) -> list[Section]:
        return [s for s in self.sections if s.level == 3]

    @property
    def tables(self) -> list[Table]:
        return [t for s in self.sections for t in s.tables]

    def quotes(self) -> list[dict]:
        out = []
        for i, src in enumerate(self.sources, 1):
            for q in src.get("original_quotes") or []:
                if isinstance(q, dict):
                    out.append({"index": i, **q})
                elif isinstance(q, str):
                    out.append({"index": i, "text": q, "source_span": ""})
        return out

    def relation_rows(self) -> list[dict]:
        """只从标题含「关系」的节里的表格抽关系行：谓词 + 目标 + 原文行。

        必须按节标题限定，否则作品清单、成员名录这类表也会被当成关系表。
        """
        rows = []
        for sec in self.sections:
            if "关系" not in sec.title:
                continue
            for t in sec.tables:
                pi = t.col("关系", "方向")
                ti = t.col("关联", "目标", "知识元")
                if pi is None or ti is None:
                    continue
                for row in t.rows:
                    if pi >= len(row):
                        continue
                    m = re.search(r"`([a-z_]+)`", row[pi])
                    link = re.search(r"\]\(([^)]+)\)", row[ti]) if ti < len(row) else None
                    rows.append({
                        "predicate": m.group(1) if m else "",
                        "target": link.group(1) if link else "",
                        "raw": row,
                        "section": sec.title,
                    })
        return rows


def normalize(text: str) -> str:
    """用于比对：全角转半角、压缩空白、去标点。"""
    t = unicodedata.normalize("NFKC", text or "")
    t = re.sub(r"\s+", "", t)
    t = re.sub(r"[，。、；：！？·—…“”‘’\"'()《》\[\]【】,.;:!?\-]", "", t)
    return t.lower()


def split_frontmatter(text: str) -> tuple[dict, str, str]:
    m = FRONTMATTER.match(text)
    if not m:
        return {}, text, "缺少 YAML frontmatter"
    try:
        fm = yaml.safe_load(m.group(1)) or {}
    except yaml.YAMLError as e:
        return {}, text[m.end():], f"frontmatter YAML 解析失败：{e}"
    if not isinstance(fm, dict):
        return {}, text[m.end():], "frontmatter 不是映射"
    return fm, text[m.end():], ""


def parse_tables(block: str, base_line: int) -> list[Table]:
    lines = block.splitlines()
    out: list[Table] = []
    i = 0
    while i < len(lines) - 1:
        if lines[i].lstrip().startswith("|") and TABLE_SEP.match(lines[i + 1].strip()):
            header = _cells(lines[i])
            rows = []
            j = i + 2
            while j < len(lines) and lines[j].lstrip().startswith("|"):
                if not TABLE_SEP.match(lines[j].strip()):
                    rows.append(_cells(lines[j]))
                j += 1
            out.append(Table(header=header, rows=rows, line=base_line + i + 1))
            i = j
        else:
            i += 1
    return out


def _cells(line: str) -> list[str]:
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [c.strip() for c in s.split("|")]


def parse_sections(body: str, start_line: int = 1) -> list[Section]:
    lines = body.splitlines()
    heads = [(i, len(m.group(1)), m.group(2)) for i, l in enumerate(lines)
             if (m := HEADING.match(l))]
    out: list[Section] = []
    for idx, (i, lvl, title) in enumerate(heads):
        end = heads[idx + 1][0] if idx + 1 < len(heads) else len(lines)
        chunk = "\n".join(lines[i + 1:end])
        out.append(Section(level=lvl, title=title, body=chunk,
                           line=start_line + i,
                           tables=parse_tables(chunk, start_line + i + 1)))
    return out


def parse(path: str | Path) -> Card:
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    fm, body, err = split_frontmatter(text)
    card = Card(path=p, text=text, fm=fm, fm_error=err, body=body)
    card.sections = parse_sections(body, start_line=text[: len(text) - len(body)].count("\n") + 1)
    if INFO_KU_KEYS & set(fm):
        card.lineage = "info-ku"
    elif "type" in fm and ("## 内容" in body or "## 关系与证据" in body):
        card.lineage = "pnp"
    return card


def source_signature(src: dict) -> str:
    """来源的归一化指纹：同一条引文重复登记应得到同一指纹。"""
    raw = str(src.get("citation") or src.get("url") or "")
    return normalize(raw)[:120]


def domain_of(src: dict) -> str:
    for key in ("url", "archive_url"):
        u = str(src.get(key) or "")
        m = re.search(r"https?://([^/]+)", u)
        if m:
            return m.group(1).lower()
    return ""


def referenced_s_numbers(text: str) -> set[int]:
    """正文里 (S1–S3) / （S1、S2）/ （S1–3） 形式引用的来源序号。

    区间必须支持 `S1–S3` 与 `S1–3` 两种写法：真实卡两者都有，
    只认后一种会让绝大多数引用隐形。
    """
    out: set[int] = set()
    for m in S_REF.finditer(text):
        for token in re.findall(r"\d+", m.group(1)):
            out.add(int(token))
    return out


def has_process_noise(text: str) -> list[str]:
    return [w for w in PROCESS_NOISE if w in text]


def iter_cards(target: str | Path) -> list[Path]:
    p = Path(target)
    if p.is_file():
        return [p]
    return sorted(x for x in p.rglob("*.md") if x.is_file())
