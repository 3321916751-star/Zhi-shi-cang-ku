#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 cards-def*.py 生成过程日志（每卡一个锚点，供 process_ref 指回）。"""
import sys, importlib.util
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
doc_id = sys.argv[1]
base = ROOT / '03-processing' / doc_id
cards = []
for i, p in enumerate(sorted(base.glob('cards-def*.py'))):
    spec = importlib.util.spec_from_file_location(f'd{i}', p)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    cards.extend(m.CARDS)
L = [f'# {doc_id} 建卡过程日志', '',
     '> 由 scripts/make_cards.py 的建卡定义生成；每卡锚点供卡片 process_ref 指回。',
     '> 记录的是「为什么建这张卡、引了哪些句」，不写「本次调整后关系不变」这类流水账（H5）。', '']
for c in cards:
    L += [f'### {c["slug"]}', '',
          f'- **标题**：{c["title"]}（{c.get("name_en") or "—"}）',
          f'- **类型**：{c["type"]}' + (f' / {c["sub_type"]}' if c.get('sub_type') else ''),
          f'- **出处节**：{c.get("section") or "—"}',
          f'- **准入四问**：摘要「{c["summary"][:60]}…」；端点与区分见卡片字段表与关系记录。',
          '- **引文**（逐字取自原件，行号/句序）：']
    for q in c['quotes']:
        src = f'L{q["sq"][0]} 第{q["sq"][1]}句' if 'sq' in q else f'L{q.get("line")}'
        L.append(f'  - {src} → {q["field"]}（{q.get("scope", "source_claim")}）')
    L += ['', f'- **不设的关系**：见卡片「关系与证据」表；无直陈谓词处不造边（H6）。', '']
out = base / 'process'
out.mkdir(exist_ok=True)
(out / 'log.md').write_text('\n'.join(L), encoding='utf-8')
print(f'写入 {out / "log.md"}（{len(cards)} 卡）')
