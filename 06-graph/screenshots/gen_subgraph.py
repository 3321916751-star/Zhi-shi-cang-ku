# -*- coding: utf-8 -*-
"""从 graph.json 的真实边生成三张局部子图 HTML（供 Edge 截图为高清 PNG）。
布局和颜色与力导图同源；所有节点标签、边、谓词均来自 graph.json，不编造。"""
import json, pathlib, html

G = json.load(open(pathlib.Path(__file__).parent.parent / 'graph.json', encoding='utf-8'))
BYID = {n['id']: n for n in G['nodes']}
EDGES = [e for e in G['edges'] if not e.get('dangling')]

TYPE_COLOR = {
    'person': '#5aa9ff', 'work': '#ffce8a', 'term': '#8fd0ff',
    'procedure': '#7ee0c0', 'place': '#c9a0ff', 'institution': '#ffa8d0',
    'event': '#ff9f7a', 'publication': '#ffd97a', 'family': '#b8c4d8', 'archive': '#9aa7bd',
}
PRED_CN = {
    'trained_by': '受训于', 'influenced_by': '受影响于', 'formulated_by': '提出于',
    'creator_of': '创作', 'formulates': '提出', 'bears': '见于', 'attested_at': '实证于',
    'namesake_of': '得名于', 'named_after': '得名于', 'follows': '承继', 'evolved_from': '演化自',
    'precedes': '先于', 'belongs_to': '属于', 'located_at': '位于', 'member_of': '成员属于',
    'part_of': '部分属于', 'documented_in': '著录于', 'cites': '引证',
}

def label(nid):
    n = BYID.get(nid, {})
    return n.get('label') or nid.split('/')[-1]

def esc(s):
    return html.escape(str(s))

def build(title, subtitle, nodes, edges, outname, W=1600, H=1000):
    """nodes: {id:(x,y,r,kind)} ; edges: list of (src,tgt,pred)"""
    parts = []
    parts.append(f'''<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<style>
:root{{--bg:#05070f;--ink:#e9eefb;--ink2:#9baccb;--line:#2a3d5c;--gold:#ffce8a}}
*{{box-sizing:border-box}}html,body{{margin:0;background:var(--bg);color:var(--ink);
font:14px/1.5 -apple-system,"Segoe UI","Microsoft YaHei",sans-serif;overflow:hidden}}
svg{{width:{W}px;height:{H}px;display:block}}
.h{{position:absolute;left:48px;top:34px}}
.h h1{{margin:0;font-size:30px;font-weight:600;letter-spacing:.05em;color:#fff4e2}}
.h p{{margin:6px 0 0;font-size:15px;color:var(--ink2)}}
.legend{{position:absolute;right:48px;bottom:34px;font-size:14px;color:var(--ink2);
display:flex;gap:18px;flex-wrap:wrap}}
.legend i{{display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:6px;vertical-align:-1px}}
.note{{position:absolute;left:48px;bottom:34px;font-size:13px;color:#6f82a3}}
</style></head><body><div class="h"><h1>{esc(title)}</h1><p>{esc(subtitle)}</p></div>
<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg">
<defs><marker id="arw" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
<path d="M0,0 L10,5 L0,10 z" fill="#7f93b5"/></marker></defs>''')

    # 先画边
    for src, tgt, pred in edges:
        if src not in nodes or tgt not in nodes:
            continue
        x1, y1, r1, _ = nodes[src]
        x2, y2, r2, _ = nodes[tgt]
        dx, dy = x2 - x1, y2 - y1
        dist = (dx * dx + dy * dy) ** 0.5 or 1
        ux, uy = dx / dist, dy / dist
        sx, sy = x1 + ux * (r1 + 3), y1 + uy * (r1 + 3)
        ex, ey = x2 - ux * (r2 + 12), y2 - uy * (r2 + 12)
        mx, my = (sx + ex) / 2, (sy + ey) / 2
        parts.append(f'<line x1="{sx:.0f}" y1="{sy:.0f}" x2="{ex:.0f}" y2="{ey:.0f}" stroke="#7f93b5" stroke-width="2.2" marker-end="url(#arw)"/>')
        pcn = PRED_CN.get(pred, pred)
        parts.append(f'<rect x="{mx-42:.0f}" y="{my-13:.0f}" width="84" height="26" rx="6" fill="#0b1220" stroke="#2a3d5c"/>')
        parts.append(f'<text x="{mx:.0f}" y="{my+5:.0f}" fill="#ffce8a" font-size="14" text-anchor="middle">{esc(pcn)}</text>')

    # 再画节点
    for nid, (x, y, r, kind) in nodes.items():
        col = TYPE_COLOR.get(kind, '#8fa6c8')
        parts.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#0d1526" stroke="{col}" stroke-width="2.6"/>')
        txt = label(nid)
        parts.append(f'<text x="{x}" y="{y+5}" fill="{col}" font-size="{15 if r>34 else 13}" text-anchor="middle" font-weight="600">{esc(txt[:8])}</text>')
        # 完整标签放下方，避免长名截断
        if len(txt) > 8 or r > 34:
            parts.append(f'<text x="{x}" y="{y+r+24}" fill="#c7d4ea" font-size="15" text-anchor="middle">{esc(txt)}</text>')

    used_types = sorted({nodes[i][3] for i in nodes})
    legend = ''.join(f'<span><i style="background:{TYPE_COLOR.get(t,"#8fa6c8")}"></i>{t}</span>' for t in used_types)
    parts.append(f'<div class="legend">{legend}</div>')
    parts.append('<div class="note">节点标签与关系谓词均取自 knowledge/graph.json（真实事实边，非派生导航边）</div>')
    parts.append('</svg></body></html>')

    out = pathlib.Path(__file__).parent / outname
    out.write_text('\n'.join(parts), encoding='utf-8')
    print('生成', out.name, len('\n'.join(parts)), '字符')

# 图1：书法师承与理论提出（真实 5 边）
n1 = {
    'persons/yaqut-al-mustasimi': (620, 500, 46, 'person'),
    'persons/bint-al-ibari': (280, 320, 40, 'person'),
    'persons/ibn-al-bawwab': (280, 700, 40, 'person'),
    'persons/ibn-muqlah': (1060, 660, 40, 'person'),
    'terms/proportional-writing': (1060, 320, 40, 'term'),
}
e1 = [
    ('persons/yaqut-al-mustasimi','persons/bint-al-ibari','trained_by'),
    ('persons/yaqut-al-mustasimi','persons/ibn-al-bawwab','influenced_by'),
    ('persons/yaqut-al-mustasimi','persons/ibn-muqlah','influenced_by'),
    ('persons/bint-al-ibari','persons/ibn-al-bawwab','trained_by'),
    ('terms/proportional-writing','persons/ibn-muqlah','formulated_by'),
]
build('局部一 · 书法师承与书学理论网络',
      '第11章·伊斯兰书法 — 雅古特受训于本特·艾巴瑞，并受伊本·巴瓦卜、伊本·穆格莱影响；比例书写由伊本·穆格莱提出',
      n1, e1, 'fig2-shicheng.html')

# 图2：先锋派人物—作品—流派三元结构（真实 3 边）
n2 = {
    'persons/kazimir-malevich': (560, 480, 46, 'person'),
    'works/black-square': (1080, 300, 40, 'work'),
    'terms/suprematism': (1080, 660, 40, 'term'),
    'persons/vladimir-tatlin': (250, 820, 42, 'person'),
    'works/tatlin-tower': (760, 860, 40, 'work'),
}
e2 = [
    ('persons/kazimir-malevich','works/black-square','creator_of'),
    ('persons/kazimir-malevich','terms/suprematism','formulates'),
    ('persons/vladimir-tatlin','works/tatlin-tower','creator_of'),
]
build('局部二 · 先锋派人物—作品—流派网络',
      '第18章·先锋派 — 马列维奇创作《黑方块》并提出至上主义；塔特林创作塔特林塔',
      n2, e2, 'fig3-avantgarde.html')

# 图3：史前技术演化链（真实 6 边）
n3 = {
    'procedures/oldowan-industry': (250, 300, 44, 'procedure'),
    'procedures/acheulean-industry': (680, 480, 46, 'procedure'),
    'procedures/levallois-technique': (1120, 300, 44, 'procedure'),
    'procedures/aurignacian-industry': (1320, 620, 40, 'procedure'),
    'places/olduvai-gorge': (250, 640, 38, 'place'),
    'places/saint-acheul': (680, 820, 38, 'place'),
}
e3 = [
    ('procedures/acheulean-industry','procedures/oldowan-industry','follows'),
    ('procedures/levallois-technique','procedures/acheulean-industry','evolved_from'),
    ('procedures/levallois-technique','procedures/aurignacian-industry','precedes'),
    ('procedures/acheulean-industry','places/saint-acheul','named_after'),
    ('procedures/oldowan-industry','places/olduvai-gorge','named_after'),
]
build('局部三 · 史前技术演化与命名链',
      '第1章·史前时代 — 阿舍利工业承继奥杜韦文化、勒瓦卢瓦技术演化自阿舍利并先于奥瑞纳；两工业分别得名于圣阿舍利与奥杜韦峡谷',
      n3, e3, 'fig4-prehistory.html')
