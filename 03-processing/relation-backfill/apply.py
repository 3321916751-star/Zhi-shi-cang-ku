# -*- coding: utf-8 -*-
"""把审核确认的直陈关系回填到 cards-def-*.py 的 K() 调用。

用法（在仓库根运行）：
  python -X utf8 -B 03-processing/relation-backfill/apply.py ch20-soviet-union relations.json

relations.json 格式：
  [{"sub":"kazimir-malevich","pred":"formulates",
    "obj":"terms/suprematism.md","ctx":"S1，L107：马列维奇1915年发起至上主义"}]

规则：只在 K() 调用的 quotes 列表之后插入 relations 位置参数；幂等（已有则跳过）。
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]


def find_k_block(lines, slug):
    """返回 (start, end)：K( 调用中首个参数为 slug 的块的行区间。"""
    # 只认两种合法卡片开头：
    #   A) K("slug", ...)  —— K 与 slug 同行
    #   B) "slug", ...     —— slug 独占参数首行，K( 在上一行
    inline = re.compile(r'^\s*K\("' + re.escape(slug) + r'"\s*,')
    alone = re.compile(r'^\s*"' + re.escape(slug) + r'"\s*,')
    for i, line in enumerate(lines):
        s = None
        if inline.match(line):
            s = i
        elif alone.match(line):
            s = i - 1
            if s < 0 or 'K(' not in lines[s]:
                continue
        if s is None:
            continue
        # 向下找匹配的 ),  用圆括号计数（忽略字符串内括号，本批定义无此情形）
        depth = 0
        started = False
        for j in range(s, len(lines)):
            for ch in lines[j]:
                if ch == '(':
                    depth += 1
                    started = True
                elif ch == ')':
                    depth -= 1
            if started and depth <= 0:
                return (s, j)
    return None


def main():
    doc = sys.argv[1]
    rel_file = pathlib.Path(sys.argv[2])
    rels = json.loads(rel_file.read_text(encoding='utf-8'))
    by_sub = {}
    for r in rels:
        by_sub.setdefault(r['sub'], []).append(r)

    for p in sorted((ROOT / '03-processing' / doc).glob('cards-def-*.py')):
        text = p.read_text(encoding='utf-8')
        lines = text.splitlines()
        changed = False
        for slug, rows in by_sub.items():
            blk = find_k_block(lines, slug)
            if not blk:
                print(f'  [skip] {p.name}: 未找到 {slug}')
                continue
            s, e = blk
            seg = '\n'.join(lines[s:e + 1])
            if re.search(r'relations\s*=', seg):
                print(f'  [skip] {p.name}: {slug} 已有 relations')
                continue
            # 在 K( 调用的最后一个参数（quotes 列表 ]）之后、闭合 ), 之前插入
            # 找到 e 行之前的最后一个以 ] 结尾的参数行
            ins = e
            while ins > s and not re.match(r'^\s*\]\s*,?\s*$', lines[ins - 1]):
                ins -= 1
            block = ['        relations=[']
            for r in rows:
                ctx = r['ctx'].replace('|', '\\|')
                block.append(f'            ["{r["pred"]}", "{r["obj"]}", "{ctx}"],')
            block.append('        ],')
            if ins > s:
                # 多行 quotes：在独立的 ] 行之后插入
                lines[ins:ins] = block
            else:
                # 单行/紧凑写法：[Q(...)]), —— 在最后一个 ] 之后、闭合 ) 之前插入
                line = lines[e]
                ends = list(re.finditer(r'\]\s*\)', line))
                if not ends:
                    print(f'  [skip] {p.name}: {slug} 无法定位 quotes 列表结尾')
                    continue
                pos = ends[-1].start() + 1
                reltxt = ', relations=[' + ', '.join(
                    f'["{r["pred"]}", "{r["obj"]}", "{r["ctx"].replace("|", "\\|")}"]'
                    for r in rows) + ']'
                lines[e] = line[:pos] + reltxt + line[pos:]
            changed = True
            print(f'  [add] {p.name}: {slug} -> {len(rows)} 条')
        if changed:
            p.write_text('\n'.join(lines) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
