#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""岩画批 6 张卡的证据判读落盘（一次性）。

做两件事：
  1. 把 field / claim_scope 写进 build_evidence.py 生成的证据表空位（按 evidence_id 定位，
     不动 evidence_id / source_span / original_quote / 表头注释）。
  2. 把逐条判读追加到 04-knowledge/evidence/_review.yml 的 reviews 映射末尾。

为什么不重跑 yaml.safe_dump：那会吃掉证据表与台账的表头注释，而注释里写着「哪几列不要手改」。

用法：python scripts/fill_rockart.py            # 落盘
      python scripts/fill_rockart.py --check    # 只核对 evidence_id 与计划条数
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVID = ROOT / "04-knowledge" / "evidence"
REVIEW = EVID / "_review.yml"

# (evidence_id, field, claim_scope, stance, note, 其余被这条证据支持的字段)
PLAN: dict[str, list[tuple[str, str, str, str, str, list[str]]]] = {
    "terms/rock-art.yaml": [
        ("evd-rock-art-001", "释义/定义", "source_claim", "supported",
         "定义句与「首批图像」判断同出一句；「首批」是本书判断，不是可核事实，故记 source_claim 而非 basic_fact", []),
        ("evd-rock-art-002", "评价与研究/年代与位置之争", "source_claim", "supported",
         "「考古学家们仍然有争议」是本书对学界状态的转述，未指名任何一方；同句给出「史前岩石艺术」这一称法", ["名称/中文名"]),
        ("evd-rock-art-003", "基本信息/形态类别", "basic_fact", "supported",
         "三类形态（绘画／石刻／蜡浮雕）是分类事实；「极少数」是原文的量词，卡片照录", ["名称/中文名"]),
        ("evd-rock-art-004", "概念辨析/「岩石文化」与「岩石艺术」", "source_claim", "supported",
         "原文「岩石文化」指礼堂洞穴那处遗存，与「岩石艺术」不是一层；此辨析据本句立", []),
        ("evd-rock-art-005", "基本信息/母题", "basic_fact", "supported",
         "圆形、轨道形、杯形三种几何母题直接列出；卡片不外推其他母题", []),
        ("evd-rock-art-006", "基本信息/母题分布", "basic_fact", "supported",
         "「也出现在澳大利亚其他地区和世界各地」是分布陈述，未给具体地点", []),
        ("evd-rock-art-007", "基本信息/规模", "basic_fact", "supported",
         "数百处遗迹、上千幅图画；「不夸张地说」是原文自注的修辞，见 评价与研究/数量表述", ["基本信息/主要形态"]),
        ("evd-rock-art-008", "基本信息/分布", "basic_fact", "supported",
         "印、澳、南非与法西南、西班牙北部五地同出一句；卡片按原文范围写，不补其他大洲", []),
        ("evd-rock-art-009", "基本信息/年代跨度", "basic_fact", "supported",
         "旧石器时代晚期、约前 40000—前 10000；原文并给出「远早于新石器时代定居文化」这一相对位置", []),
        ("evd-rock-art-010", "释义/题材", "basic_fact", "supported",
         "鸟、动物、狩猎场景是题材陈述；括号里的「彩图1」提示图版，但本章无该图题注，不作图版证据", []),
        ("evd-rock-art-011", "评价与研究/意义之争", "source_claim", "supported",
         "魔力说与宗教说被「近几年否定」是本书转述的学界动向；原文未指名谁否定、依据何在", []),
        ("evd-rock-art-012", "释义/风格", "source_claim", "supported",
         "「风格化大于现实意义」是本书的风格判断；同句给出近年倾向「实际观察的描述」，属解释性主张", ["概念辨析/写实与风格化"]),
        ("evd-rock-art-013", "评价与研究/艺术能力", "source_claim", "supported",
         "「艺术家有能力筛选重大事件并提炼表现形式」是本书的解释，未归给具名学者", []),
        ("evd-rock-art-014", "评价与研究/艺术能力", "source_claim", "supported",
         "「图像暗示经验对文化发展的重要性」是本书论断；与 013 合看才构成完整的艺术能力判断", []),
        ("evd-rock-art-015", "评价与研究/文本状况", "source_claim", "supported",
         "L120 断在「根」字，续句串入 L126；此句只证明文档在此处断栏，不承担内容断言", ["概念辨析/写实与风格化"]),
        ("evd-rock-art-016", "历史用法/与语言的关系", "source_claim", "supported",
         "原文用「很可能」，属推测；「不同于语言交流的传播方式」是本书对图像功能的定位", []),
        ("evd-rock-art-017", "基本信息/年代跨度", "basic_fact", "supported",
         "阿杰尔高原一组的前 2500—前 1500，补足年代跨度的下端；与 009 是两段而非一个区间", []),
        ("evd-rock-art-018", "释义/题材", "basic_fact", "supported",
         "畜牧场景是对 010「狩猎场景」的例外，卡片两处并记，不合并为一个题材", []),
        ("evd-rock-art-019", "历史用法/与文字的关系", "source_claim", "supported",
         "「没有什么理论能够确定性地…联系起来」是否定式判断；后半句的「明显联系」与「过渡并非必然」须一起读", ["名称/异称"]),
        ("evd-rock-art-020", "概念辨析/图像与文字的分工", "source_claim", "supported",
         "「都来源于群体经验的可视化表现形式」是本书的类比论证，非实证结论", []),
        ("evd-rock-art-021", "评价与研究/群体价值", "source_claim", "supported",
         "「所有时期的岩石和洞穴艺术都体现了群体价值」是全称判断，本书未给抽样依据；记 source_claim 以免当作已验证", ["名称/中文名"]),
    ],
    "places/auditorium-cave.yaml": [
        ("evd-auditorium-cave-001", "历史角色/最古老石刻的候选地", "source_claim", "supported",
         "主语是「许多学者」，本书只转述；同句给出中文名、英文名与所在（中央邦），并把所在地并入英文名", ["名称/中文名", "名称/英文名", "名称/原文写法", "基本信息/所在", "基本信息/类型", "基本信息/图像类别", "评价与研究/归属方式"]),
        ("evd-auditorium-cave-002", "分期归属/绝对年代", "basic_fact", "supported",
         "「至少 29 万年」「可能达 70 万年」是同一推定的两级；原文用「认为」「推断」，卡片照录两个数，不取中值", ["分期归属/年代性质", "相关活动/年代测定", "历史角色/在本书叙述中的作用"]),
        ("evd-auditorium-cave-003", "分期归属/年代争议", "source_claim", "supported",
         "同段前文即声明时代与位置有争议；引用此句是为了说明「最古老」不是定论，不是为洞穴本身断代", []),
    ],
    "places/olary.yaml": [
        ("evd-olary-001", "基本信息/母题", "basic_fact", "supported",
         "石刻与三种几何母题直陈；同句给出中文名、英文名与所在（澳大利亚南部）", ["名称/中文名", "名称/英文名", "名称/原文写法", "基本信息/所在", "基本信息/类型", "基本信息/图像类别", "历史角色/早期岩画例证"]),
        ("evd-olary-002", "评价与研究/母题分布", "basic_fact", "supported",
         "同类形状见于澳其他地区与世界；原文未给比较对象清单，卡片不补", ["历史角色/母题可比性的例证地"]),
    ],
    "places/arnhem-land.yaml": [
        ("evd-arnhem-land-001", "基本信息/数量", "basic_fact", "supported",
         "数百处遗迹、上千幅图画、多数为绘画；作者记为「原住民艺术家们」，本章唯一明确作者身份之处", ["名称/中文名", "名称/英文名", "名称/原文写法", "基本信息/所在", "基本信息/类型", "基本信息/图像类别", "历史角色/岩画最丰富之地", "历史角色/作者可考的例证地", "相关活动/图像制作"]),
    ],
    "places/vallon-pont-d-arc.yaml": [
        ("evd-vallon-pont-d-arc-001", "历史角色/关注度最高", "source_claim", "supported",
         "「获得最多关注」是本书的判断；同句给出地名、国别方位与六处并列名单", ["历史角色/首批发现的岩画之一", "名称/中文名", "名称/英文名", "名称/原文写法", "基本信息/所在", "基本信息/类型", "基本信息/图像类别", "基本信息/并列地点"]),
        ("evd-vallon-pont-d-arc-002", "分期归属/年代比较", "basic_fact", "supported",
         "「比之前提到的其他地方年代近得多」是相对判断，比较项为前文印、澳、南非各组", []),
        ("evd-vallon-pont-d-arc-003", "分期归属/绝对年代", "basic_fact", "supported",
         "旧石器时代晚期与前 40000—前 10000 同出一句；「远早于新石器时代定居文化的开始」是相对位置", ["分期归属/所属阶段", "分期归属/与新石器时代的关系"]),
    ],
    "places/ajjer-plateau.yaml": [
        ("evd-ajjer-plateau-001", "分期归属/绝对年代", "basic_fact", "supported",
         "前 2500—前 1500 直陈；「欧洲旧石器时代洞穴壁画之后」给出与前批的先后；「高原」出自地名本身，非独立描述", ["基本信息/所在", "基本信息/类型", "历史角色/欧洲洞穴壁画之后的代表", "分期归属/与欧洲洞穴壁画的先后", "名称/中文名", "名称/原文写法"]),
        ("evd-ajjer-plateau-002", "基本信息/图像内容", "basic_fact", "supported",
         "人与动物、畜牧情景直陈；「因为畜牧是北非该地区的重要活动」是原文给的因果", ["基本信息/图像主题", "相关活动/畜牧", "历史角色/主题转换的对照点", "评价与研究/与欧洲壁画的比较", "评价与研究/因果表述"]),
    ],
}


def fill_table(path: Path, rows: list) -> int:
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    want = {r[0]: r for r in rows}
    out, cur, n = [], None, 0
    for line in lines:
        m = re.match(r"^- evidence_id: (\S+)\s*$", line)
        if m:
            cur = m.group(1)
            if cur not in want:
                sys.exit(f"{path.name}: 证据表里有计划外的行 {cur}")
            out.append(line)
            continue
        if cur and line.strip() == "field: ''":
            out.append(f"  field: {want[cur][1]}\n")
            continue
        if cur and line.strip() == "claim_scope: ''":
            out.append(f"  claim_scope: {want[cur][2]}\n")
            n += 1
            cur = None
            continue
        out.append(line)
    path.write_text("".join(out), encoding="utf-8")
    return n


def review_block(rows: list) -> str:
    buf = []
    for eid, field, scope, stance, note, extra in rows:
        buf.append(f"  {eid}:\n    claim_ids:\n    - {field}\n")
        for c in extra:
            buf.append(f"    - {c}\n")
        buf.append(f"    stance: {stance}\n    note: {note}\n")
    return "".join(buf)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()

    total = 0
    for rel, rows in PLAN.items():
        p = EVID / rel
        if not p.exists():
            sys.exit(f"缺证据表：{rel}")
        text = p.read_text(encoding="utf-8")
        ids = re.findall(r"^- evidence_id: (\S+)\s*$", text, re.M)
        if ids != [r[0] for r in rows]:
            sys.exit(f"{rel}: 计划 {len(rows)} 条，证据表 {len(ids)} 条或顺序不符\n{ids}")
        if a.check:
            print(f"[OK] {rel}  {len(rows)} 条")
            total += len(rows)
            continue
        # 字段必须在卡里真实存在
        card = (ROOT / "04-knowledge" / "units" /
                rel.replace(".yaml", ".md"))
        body = card.read_text(encoding="utf-8")
        for eid, field, scope, stance, note, extra in rows:
            for c in [field] + extra:
                grp, _, item = c.partition("/")
                ok = (f"### {grp}" in body) and (f"| {item} |" in body)
                if not ok:
                    sys.exit(f"{rel}: 字段「{c}」不在卡里（{eid}）")
        n = fill_table(p, rows)
        print(f"[WRITE] {rel}  填 {n} 行")
        total += n

    if not a.check:
        txt = REVIEW.read_text(encoding="utf-8")
        if "evd-rock-art-001:" in txt:
            print("判读台账已含本轮条目，跳过追加")
        else:
            if not txt.endswith("\n"):
                txt += "\n"
            txt += "".join(review_block(rows) for rows in PLAN.values())
            REVIEW.write_text(txt, encoding="utf-8")
            print(f"[WRITE] _review.yml  追加 {total} 条判读")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
