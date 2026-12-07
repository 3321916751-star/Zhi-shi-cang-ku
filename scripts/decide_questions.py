# -*- coding: utf-8 -*-
"""【一次性脚本】把 16 个开放问题的裁决结果写回四个配置文件（只追加字段，不改原有行）。

裁决已于 2026-12-02 写入配置。此后请直接改 00-config 里的条目，不要再跑本脚本——
它会用文件内的旧文本覆盖你对配置的后续修改。保留本文件只为记录当时的裁决原文。

保留 CRLF 行尾；按 `- id: Qxx` 定位块，在块尾最后一个非空行后插入。
"""
from pathlib import Path

D = {
    # ── domain-adaptation ─────────────────────────────
    "Q1": dict(
        status="parked",
        decision="不新增类型。风格／流派用 term 卡承载，配 style_of 谓词连到 work/procedure。",
        trigger="出现整段或整节以风格／流派为叙述主体（如「某风格在某时期形成，其特征为…」）。",
        basis="本章仅 s05.p03「尽管各地的绘画风格不同」一句，blocked_by 条件未满足。",
    ),
    "Q2": dict(
        status="decided",
        decision="按叙述角色定：以「被设计的作品」出现 → 建 work 卡，所在地写 location 组；"
                 "以「发生地点」出现 → 用 place.building，不另建类型。两者同章并存时建 work 卡，place 只作 location 值。",
        basis="设计史的叙述焦点是「谁设计、形式有何意图」，落在 work 的设计者/年代/形式/意义字段组；"
              "place.building 保留给遗址与地点义。本章无建筑（s04.p12「建造固定居所」一句），口径先定，第二章首现时复核。",
    ),
    "Q3": dict(
        status="parked",
        decision="family 与 archive 保留在类型表中，但本章不建卡、不设槽位。",
        trigger="出现具名家族三代以上传承（family），或图纸／手稿／合同作为叙述对象（archive）。",
        basis="本章无设计世家、无档案材料；s07 的 4 条书目是参考文献，不是档案。",
    ),
    "Q4": dict(
        status="parked",
        decision="不新增「材料／工艺」类型。材料记在 work.材质 与 procedure.原料 字段。",
        trigger="出现以材料为主体的整节论述（如「青铜的出现改变了…」）。",
        basis="本章材料只作为工序的一环出现（阿舍利选料、绳文陶土、骨角木材），论述密度不足以支撑独立类型。",
    ),
    # ── instance-adaptation ───────────────────────────
    "Q5": dict(
        status="decided",
        decision="卡外。卡内不新增主题键，主题在 ⑧ 结构层涌现后写 structure/。",
        basis="主题是结构层的涌现物；写进卡等于把「涌现」写死，违反手册 P7（知识发现靠语义推理，不预设）。",
    ),
    "Q6": dict(
        status="decided",
        decision="建 term 卡 + style_of 谓词；不降为标签。",
        basis="标签不能被引用、不能被证伪、不能挂证据；term 卡可以。与 Q1 同答（类型不新增，仍用 term）。",
    ),
    "Q7": dict(
        status="decided",
        decision="填「本章未记收藏机构与编号」，不填「未查清」，不留空；图片版权与图录信息另记附注，不进 location。",
        basis="绳文陶罐卡实证：原写「图1.05 版权署 The British Museum」把图片版权当成藏品归属，已改。"
              "版权行只说照片由谁提供，不证明藏品藏于该馆。",
    ),
    "Q8": dict(
        status="decided",
        merged_into="Q2",
        decision="继承 place.building 子类，不新增类型；建筑作设计对象时按 Q2 建 work 卡。",
        basis="见 Q2。",
    ),
    # ── boundary-rules ────────────────────────────────
    "Q13": dict(
        status="decided",
        decision="继续用 procedure。时空单元内容按 level_pairs.PROCEDURE_AS_INDUSTRY 记代价，器物细节由 work 卡承担。",
        trigger="同一章出现 ≥3 个工业／文化，且各有独立的年代-分布段（即时空属性成为叙述主体）时重议。",
        basis="阿舍利工业满足「做法可复述」三步（选料／打制／两端对称成型）；新增 industry 类型会把「工艺」与「文化」"
              "两个概念塞进一个类型，反而更乱。代价已知并已落在 level_pairs 与卡片散文里。",
    ),
    "Q14": dict(
        status="decided",
        merged_into="Q2",
        decision="按 Q2 的角色判据：作设计对象进 work，作地点进 place.building。",
        basis="见 Q2。本章无建筑，第二章首现时按此判。",
    ),
    "Q15": dict(
        status="decided",
        decision="不分轴。work 卡承载器型；单件不建卡，作为 work 卡「实施案例」组的实例记录。",
        trigger="出现以具体单件为叙述主体（有尺寸、出土地、馆藏号）时，再议 individual 轴或 work 子类。",
        basis="本章手斧讲的是类型分类（心形／锥形／卵形），无以单件为主体的段落；Q7 已承认本章普遍缺收藏信息，"
              "为单件建卡会大面积空字段。",
    ),
    "Q16": dict(
        status="decided",
        decision="用 term 卡；不新增 taxon。",
        trigger="出现物种分类、演化关系或亚种辨析作为叙述主体时重议。",
        basis="本章物种只作为制造者出现（L38「与『能人』以及亚种东非直立人、直立猿人相关的石器工具制造」），"
              "无分类学或演化树论述。",
    ),
    "Q20": dict(
        status="decided",
        decision="允许，但两条同时成立：① 两卡对该句的用法不同（一句定义工业、一句描述器型）；"
                 "② 在 _review.yml 的 note 与本节记账。重叠率不作为并卡依据，除非两卡同层且重叠 >70%。",
        basis="阿舍利工业 11 条中 8 条与手斧卡同源（73%），但两卡不同层（procedure vs work），"
              "重叠由原文句子本身跨层造成；并卡会丢掉层次，拆半句会造出原文没有的半句，都更坏。",
    ),
    # ── evidence-adaptation ───────────────────────────
    "Q17": dict(
        status="decided",
        decision="默认不拆。但当同一字段内混有「事实断言 + 推测断言」时必须拆，因为一条证据只能有一个 claim_scope，"
                 "混记会让推测借事实的名义过关。",
        basis="partial 已能表达「只支持一部分」，但粒度不能替代表述性质。手斧卡「择偶说」即此类："
              "原写「由上一条推得」，实为原文 L46 直陈的推测，已改。",
    ),
    "Q18": dict(
        status="decided",
        decision="不允许。否定式字段登记为 declared_absent（kind=declared_absent），不给证据行。"
                 "全文检索也不能改变这一点。",
        basis="检索只能证明「我没找到」，不能证明「原文没有」。本章 22 个未载字段全部按此处理，无一造「全章无」证据行。",
    ),
    "Q19": dict(
        status="decided",
        decision="图注不算第二来源，independence_group 不变；但图注与正文口径冲突时，两处都进 claim_ids 并列记。",
        basis="同一本书的正文与图注出自同一编者，不构成独立性。阿舍利卡实证：正文「170 万年前开始传播」"
              "vs 图1.02 注「公元前 500,000–300,000 年」，按「规则与例外/年代口径」并列，未替原文调和。",
    ),
}


def indent_of(lines, i: int) -> int:
    return len(lines[i]) - len(lines[i].lstrip(" "))


def insert_block(lines: list[str], start: int, indent: int, fields: list[tuple[str, str]], cr: str) -> list[str]:
    """在 start 起的问题块尾部插入字段。返回新行列表。"""
    end = start + 1
    while end < len(lines):
        s = lines[end].lstrip("\r").strip()
        if s.startswith("- id:"):
            break
        end += 1
    # 块内最后一个非空行
    last = end - 1
    while last > start and not lines[last].strip():
        last -= 1
    pad = " " * indent
    new = [pad + k + ": " + v + cr for k, v in fields]
    return lines[: last + 1] + new + lines[last + 1:]


def patch(path: str, indent: int, tag: str) -> list[str]:
    p = Path(path)
    raw = p.read_text(encoding="utf-8")
    cr = "\r" if "\r\n" in raw else ""
    lines = raw.split("\n")
    done = []
    for qid in sorted(D, key=lambda x: int(x[1:])):
        idx = None
        for i, ln in enumerate(lines):
            if ln.lstrip("\r").strip() == f"- id: {qid}":
                idx = i
                break
        if idx is None:
            continue
        d = D[qid]
        fields = [("status", d["status"]),
                  ("decision", '"%s"' % d["decision"])]
        if d.get("merged_into"):
            fields.append(("merged_into", d["merged_into"]))
        if d.get("trigger"):
            fields.append(("trigger", '"%s"' % d["trigger"]))
        fields += [("basis", '"%s"' % d["basis"]),
                   ("decided_at", "2026-12-02"),
                   ("decided_by", tag)]
        lines = insert_block(lines, idx, indent, fields, cr)
        done.append(qid)
    p.write_text("\n".join(lines), encoding="utf-8")
    return done


total = []
total += patch("00-config/domain-adaptation.yaml", 4, "run-2026-12-02")
total += patch("00-config/instance-adaptation.yaml", 4, "run-2026-12-02")
total += patch("00-config/boundary-rules.yaml", 4, "run-2026-12-02")
total += patch("00-config/evidence-adaptation.yaml", 2, "run-2026-12-02")
print("已裁决", len(total), "条：", " ".join(total))
