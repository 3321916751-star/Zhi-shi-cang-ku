# -*- coding: utf-8 -*- """第36章 分片26：论文与网络参考文献（L929-L941）"""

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
    K("chapter36-dissertation-lacquer", "第36章日本漆艺博士论文", "Japanese Lacquer Dissertation in Chapter 36",
      "publication", "monograph", "论文",
      "记简·迪斯博士论文《面对现代：日本漆艺的复兴，1890—1950》由莱顿大学2007年完成并在线开放。",
      "简·迪斯博士论文《面对现代：日本漆艺的复兴，1890—1950》于2007年在莱顿大学完成，并以开放获取PDF形式发布。",
      "Dees's dissertation studies the revival of Japanese lacquer art.",
      [["主题", "日本漆艺复兴"], ["类型", "博士论文"]],
      [["漆艺", "迪斯论文研究1890—1950年日本漆艺复兴"], ["开放", "论文由莱顿大学2007年完成并在线开放"]],
      [["定位", "漆艺研究资料"]],
      [Q([929, 0], "创作过程/漆艺", ["题名/中文名", "题名/英文名", "基本信息/主题", "基本信息/类型", "创作过程/漆艺", "评价与研究/定位"])]),

    K("chapter36-web-exhibition-sources", "第36章台湾展览网络资料", "Taiwan Exhibition Web Sources in Chapter 36",
      "publication", "periodical", "网络",
      "记约瑟夫·艾伦《展示殖民地，提示民族：1935年台湾展》与数字台湾“台湾最盛大的展览”网络资料。",
      "网络资料包括约瑟夫·艾伦《展示殖民地，提示民族：1935年台湾展》以及数字台湾—文化与自然网站的“台湾最盛大的展览”。",
      "Web sources document the 1935 Taiwan Exhibition.",
      [["主题", "1935年台湾展"], ["类型", "网络文章"]],
      [["论文", "艾伦《展示殖民地，提示民族》分析1935年台湾展"], ["网站", "数字台湾网站提供“台湾最盛大的展览”资料"]],
      [["定位", "展览网络资源"]],
      [Q([933, 0], "创作过程/论文", ["题名/中文名", "题名/英文名", "基本信息/主题", "基本信息/类型", "创作过程/论文"]),
       Q([941, 0], "创作过程/网站", ["创作过程/网站", "评价与研究/定位"])]),

    K("chapter36-web-propaganda-shiseido", "第36章战时宣传与资生堂网络资料", "Wartime Propaganda and Shiseido Web Sources in Chapter 36",
      "publication", "periodical", "网络",
      "记格雷默论东亚战时视觉宣传与名取洋之助、森菲尔德论20世纪初资生堂化妆品广告设计及森一论日美设计通过拉塞尔·赖特展开的交流。",
      "网络资料包括安德烈亚·格雷默《战时东亚的视觉宣传：名取洋之助案例》、詹尼佛·维森菲尔德《销售资生堂：20世纪初期日本的化妆品广告与设计》（MIT视觉文化工程）以及森一《通过拉塞尔·赖特看日美设计》。",
      "Web essays cover wartime propaganda, Shiseido advertising and design exchange.",
      [["主题", "宣传、广告、设计交流"], ["类型", "网络文章"]],
      [["宣传", "格雷默论战时东亚视觉宣传与名取洋之助"], ["资生堂", "森菲尔德论20世纪初资生堂化妆品广告与设计"], ["交流", "森一论通过拉塞尔·赖特的日美设计交流"]],
      [["定位", "视觉文化与网络资料"]],
      [dict(text="Greimer, Andrea, Visual Propaganda in Wartime East Asia—The Case of Natori Yonosuke, The Asia-Paci c Journal; Japan Focus, http://www.japanfocus.org/-Andrea-Germer/3530 (accessed Weisenfeld, Gennifer, Selling Shiseido: Cosmetics Advertising & Design in Early 20th-Century Japan, MIT Visualizing Cultures, http://ocw.mit.edu/ans7870/21f/21f.027/shiseido_01/sh_essay03.html (accessed October 2, 2014).", field="创作过程/资生堂", claims=["题名/中文名", "题名/英文名", "基本信息/主题", "基本信息/类型", "创作过程/宣传", "创作过程/资生堂"], scope="basic_fact"),
       dict(text="Mori, Hitoshi, Japanese and American Design rough Russel Wright, www.livingwithgooddesign.org/essay_3/html (accessed October 2, 2014).", field="创作过程/交流", claims=["创作过程/交流", "评价与研究/定位"], scope="basic_fact")]),
]
