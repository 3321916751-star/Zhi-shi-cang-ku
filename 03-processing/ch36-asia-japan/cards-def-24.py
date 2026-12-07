# -*- coding: utf-8 -*- """第36章 分片24：著作章节参考文献（L861-L891）"""

REL_NONE = [["（本章未记可与既有知识元相接的直陈关系）", "—", "S1：本章未以登记谓词直陈其与既有知识元的关系，不造边（H6）"]]


def Q(sq, field, claims=None, scope="basic_fact"):
    return dict(sq=sq, field=field, scope=scope, claims=claims or [field])


def K(slug, title, name_en, typ, sub, section, summary, desc_zh, desc_en,
      info, process, evaluation, quotes, relations=None):
    fields = {
        "题名": [["中文名", title], ["英文名", name_en]],
        "基本信息": info,
        "创作过程": process,
        "评价与研究": evaluation,
    }
    return dict(slug=slug, title=title, name_en=name_en, type=typ, sub_type=sub,
                section=section, summary=summary, desc_zh=desc_zh, desc_en=desc_en,
                fields=fields, relations=relations or REL_NONE, quotes=quotes)


CARDS = [
    K("chapter36-book-chapters-design-ideology", "第36章设计思想著作章节", "Design Ideology Book Chapters in Chapter 36",
      "publication", "catalogue", "著作章节",
      "记杰克逊论东亚装饰艺术与东方灵感、柏木博论合理化与民族生活、佐藤和子论日本从无名工艺到西方典范。",
      "本章设计思想章节包括安娜·杰克逊《东亚的装饰艺术》与《来自东方的灵感》（均收入《装饰艺术1910—1939》）、柏木博《论合理化与民族生活方式：1920—1930年代的日本设计》、佐藤和子《日本：从无名技艺到西方典范》（收入《工业设计史》第三卷）。",
      "Chapters on Deco, rationalization and craft model frame design ideology.",
      [["主题", "设计思想"], ["类型", "著作章节"]],
      [["装饰", "杰克逊《东亚的装饰艺术》收入《装饰艺术1910—1939》"], ["灵感", "杰克逊《来自东方的灵感》同载于《装饰艺术1910—1939》"], ["合理化", "柏木博《论合理化与民族生活方式》论1920—1930年代日本设计"], ["典范", "佐藤和子《日本：从无名技艺到西方典范》收入《工业设计史》第三卷"]],
      [["定位", "设计思想研究资料"]],
      [Q([861, 0], "创作过程/装饰", ["题名/中文名", "题名/英文名", "基本信息/主题", "基本信息/类型", "创作过程/装饰"]),
       Q([867, 0], "创作过程/灵感", ["创作过程/灵感"]),
       Q([873, 0], "创作过程/合理化", ["创作过程/合理化"]),
       Q([891, 0], "创作过程/典范", ["创作过程/典范", "评价与研究/定位"])]),

    K("chapter36-book-chapters-space-craft", "第36章空间与工艺著作章节", "Space and Craft Book Chapters in Chapter 36",
      "publication", "catalogue", "著作章节",
      "记菊池裕子论颜水龙与地方主义在台湾工艺发展中的作用，桑德论1920年代居住作为争议空间的文化生活。",
      "本章空间与工艺章节包括菊池裕子《颜水龙与地方主义在现代台湾工艺发展中的作用》（收入《颜水龙：公众精神》），以及约旦·桑德《作为争议空间的文化生活：1920年代的居住与话语》（收入《日本现代化进程》）。",
      "Chapters connect Taiwanese craft vernacularism with contested domestic space.",
      [["主题", "空间与工艺"], ["类型", "著作章节"]],
      [["工艺", "菊池裕子论颜水龙与地方主义在现代台湾工艺发展中的作用"], ["空间", "桑德《作为争议空间的文化生活》论1920年代居住与话语"]],
      [["定位", "空间与地方工艺研究"]],
      [Q([879, 0], "创作过程/工艺", ["题名/中文名", "题名/英文名", "基本信息/主题", "基本信息/类型", "创作过程/工艺"]),
       Q([885, 0], "创作过程/空间", ["创作过程/空间", "评价与研究/定位"])]),
]
