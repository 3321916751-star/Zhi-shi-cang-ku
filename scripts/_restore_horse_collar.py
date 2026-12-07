#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""一次性：重建被误覆盖的第四章 works/horse-collar.md 卡与证据表。"""
import sys, yaml
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_cards as M

seg, raw = M.load_doc('ch04-medieval-islamic')
defn = dict(
    slug='horse-collar', title='马颈圈（horse collar）', name_en='horse collar',
    type='work', sub_type='tool', section='手工艺与科技',
    summary='记中世纪农民用马匹替代公牛作役畜，马匹使用颈圈而不像旧挽具那样扼住喉咙影响呼吸；马颈圈最早起源于中国，第一款胸部颈圈马具于8世纪引入欧洲；颈圈是马具的最终形态，使役畜拖力增至公牛的三到四倍。',
    desc_zh='本章在重轮犁一节说明马匹作为役畜的兴起：公牛靠木质牛轭与车犁结合，而马匹使用颈圈，不会像先前挽具那样扼住喉咙、影响呼吸。本章明言马颈圈最早起源于中国，第一款胸部颈圈马具于8世纪被引入欧洲，并称颈圈是马具的最终形态，能让马匹用全部力气拖拉重负，使役畜拖力增长到此前公牛的三到四倍。本章未给颈圈的具体形制。',
    desc_en='In its section on the heavy plough, the chapter explains the rise of horses as draft animals: oxen were yoked with a wooden yoke, while horses used a collar that did not choke the throat as earlier harnesses did. The chapter states the horse collar originated in China, the first breast-collar harness reaching Europe in the 8th century, and calls it the final form of equine harness, letting the horse pull with full force and raising draft power to three or four times that of oxen. No specific form is given.',
    fields={
        '题名': [['中文名', '马颈圈'], ['英文名', 'horse collar']],
        '基本信息': [['类别', '马匹挽具'], ['年代', '8世纪引入欧洲']],
        '创作过程': [['功能', '不扼住喉咙、不影响呼吸'], ['力学效果', '让马匹用全部力气拖拉重负']],
        '评价与研究': [['与欧洲对照', '最早起源于中国，8世纪引入欧洲'],
                   ['效果', '役畜拖力增至公牛的三到四倍'], ['本章定位', '马具的最终形态']],
    },
    relations=[['（本章未记可与既有知识元相接的直陈关系）', '—',
                'S1：本章只述其起源与力学效果，未指名可相接的知识元']],
    quotes=[
        dict(sq=[26, 5], field='创作过程/功能', scope='basic_fact',
             claims=['创作过程/功能', '题名/中文名', '基本信息/类别']),
        dict(sq=[26, 6], field='评价与研究/与欧洲对照', scope='basic_fact',
             claims=['评价与研究/与欧洲对照', '基本信息/年代']),
        dict(sq=[26, 7], field='创作过程/力学效果', scope='source_claim',
             claims=['创作过程/力学效果', '评价与研究/本章定位']),
        dict(sq=[26, 8], field='评价与研究/效果', scope='basic_fact'),
    ],
)
p, ev, rv = M.build_card(defn, 'ch04-medieval-islamic', seg, raw)
print('重建卡片', p)

import ku_parse as K
card = K.parse(p)
real_quotes = [q['text'] for q in card.quotes()]
evrows = []
for i, (e, q) in enumerate(zip(ev, real_quotes), 1):
    evrows.append({'evidence_id': f'evd-horse-collar-{i:03d}', 'field': e['field'],
                   'source_id': 'ch04-medieval-islamic', 'source_span': 'L26',
                   'original_quote': q,
                   'claim_scope': defn['quotes'][i - 1]['scope'], 'accessed_date': None})
body = {'schema_version': 1, 'kind': 'evidence-table', 'ku_id': 'works/horse-collar.md',
        'ku_type': 'work', 'doc_id': 'ch04-medieval-islamic',
        'independence_group': 'book_ch04-medieval-islamic', 'evidence': evrows}
out = M.ROOT / '04-knowledge/evidence/works/horse-collar.yaml'
out.write_text('# 证据表 · horse-collar\n' +
               yaml.safe_dump(body, allow_unicode=True, sort_keys=False, width=200), encoding='utf-8')
print('重建证据表', out)
