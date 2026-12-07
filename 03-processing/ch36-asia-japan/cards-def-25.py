# -*- coding: utf-8 -*- """第36章 分片25：文章与会议论文参考文献（L897-L925）"""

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
    K("chapter36-articles-press-education", "第36章报刊教育与德绍回忆文章", "Press, Education and Dessau Articles in Chapter 36",
      "publication", "periodical", "文章和会议论文",
      "记奥尔特曼论韩国第一份现代报纸、增田论日本美术教育史与山胁岩夫回忆德绍经历。",
      "本章相关论文包括艾伦·奥尔特曼《韩国第一份新报纸：日本〈高丽新闻〉》、金子增田《日本美术教育史概览》以及山胁岩夫《德绍回忆》（玛丽·周译注）。",
      "Articles cover Korean newspapers, Japanese art education and Dessau memory.",
      [["主题", "报刊、教育、德绍"], ["类型", "期刊论文"]],
      [["报纸", "奥尔特曼论韩国第一份现代报纸《高丽新闻》"], ["教育", "增田《日本美术教育史概览》发表于《美学教育杂志》"], ["德绍", "山胁岩夫《德绍回忆》发表于《设计问题》"]],
      [["定位", "报刊与教育研究文章"]],
      [Q([897, 0], "创作过程/报纸", ["题名/中文名", "题名/英文名", "基本信息/主题", "基本信息/类型", "创作过程/报纸"]),
       Q([909, 0], "创作过程/教育", ["创作过程/教育"]),
       Q([925, 0], "创作过程/德绍", ["创作过程/德绍", "评价与研究/定位"])]),

    K("chapter36-articles-mingei", "第36章民艺理论文章", "Mingei Theory Articles in Chapter 36",
      "publication", "periodical", "文章和会议论文",
      "记菊池裕子论柳宗悦原创性神话与民艺理论形成及混合东方化，布莱恩·莫兰论伯纳德·里奇与日本民族技艺运动成型期。",
      "本章民艺论文包括菊池裕子《柳宗悦原创性的神话：民艺理论在其社会历史语境中的形成》与《民艺理论的混合性与东方化》，以及布莱恩·莫兰《伯纳德·里奇与日本民间工艺运动：成型时期》。",
      "Kikuchi and Moeran refine mingei theory debates.",
      [["主题", "民艺理论"], ["类型", "期刊论文"]],
      [["原创", "菊池裕子《柳宗悦原创性的神话》论民艺理论形成"], ["混合", "菊池裕子《民艺理论的混合性与东方化》讨论东方化"], ["里奇", "莫兰论伯纳德·里奇与日本民间工艺运动的成型期"]],
      [["定位", "民艺理论争论"]],
      [Q([903, 0], "创作过程/原创", ["题名/中文名", "题名/英文名", "基本信息/主题", "基本信息/类型", "创作过程/原创"]),
       Q([905, 0], "创作过程/混合", ["创作过程/混合"]),
       Q([913, 0], "创作过程/里奇", ["创作过程/里奇", "评价与研究/定位"])]),

    K("chapter36-articles-design-history", "第36章设计史与现代化文章", "Design History and Modernity Articles in Chapter 36",
      "publication", "periodical", "文章和会议论文",
      "记卡普科娃论山胁夫妇跨国网络、藤田春彦论双重生活、麦克尼尔论现代主义神话与萨平论明治商品与身份。",
      "本章设计史论文包括海伦娜·卡普科娃《跨国网络者：山胁岩夫与山胁美智子与日本现代主义设计的形成》、藤田春彦《双重生活的意义：西式化与国际化时代的日本家具与室内设计》、彼得·麦克尼尔《现代主义神话：日本建筑、室内设计与西方》以及朱莉娅·萨平《明治日本的商品销售与身份》。",
      "Articles trace networks, domesticity, modernism and merchandising.",
      [["主题", "设计史与现代化"], ["类型", "期刊与会议论文"]],
      [["网络", "卡普科娃论山胁夫妇与日本现代主义设计形成"], ["生活", "藤田春彦论西式化与国际化时代的家具室内"], ["现代主义", "麦克尼尔论日本建筑室内与西方"], ["商品", "萨平论明治日本高岛屋百货的日本画设计"]],
      [["定位", "现代化研究论文"]],
      [Q([899, 0], "创作过程/网络", ["题名/中文名", "题名/英文名", "基本信息/主题", "基本信息/类型", "创作过程/网络"]),
       Q([901, 0], "创作过程/生活", ["创作过程/生活"]),
       Q([911, 0], "创作过程/现代主义", ["创作过程/现代主义"]),
       Q([915, 0], "创作过程/商品", ["创作过程/商品", "评价与研究/定位"])]),

    K("chapter36-articles-urban-commercial", "第36章都市消费与宣传文章", "Urban Consumption and Propaganda Articles in Chapter 36",
      "publication", "periodical", "文章和会议论文",
      "记提斯里论森谷信夫都市家居、森菲尔德论帝国旅行叙事花王肥皂与1930年代宣传，展示现代主义作为方法。",
      "本章都市与消费论文包括莎拉·提斯里《 furnishing the Modern Metropolitan：森谷信夫1922—1927年家居设计》、詹尼佛·维森菲尔德《游历“日本作为博物馆”》《从婴儿第一次洗澡开始：花王肥皂与日本现代商业设计》与《1930年代日本的宣传与宣传：作为方法的现代主义》。",
      "Articles connect interior design, tourism, soap advertising and propaganda.",
      [["主题", "都市消费与宣传"], ["类型", "期刊论文"]],
      [["都市", "提斯里论森谷信夫的都市家居设计"], ["旅行", "森菲尔德论《日本》等帝国主义旅行叙事"], ["花王", "森菲尔德论花王肥皂与日本现代商业设计"], ["宣传", "森菲尔德论1930年代日本现代主义作为宣传方法"]],
      [["定位", "消费与宣传研究"]],
      [Q([917, 0], "创作过程/都市", ["题名/中文名", "题名/英文名", "基本信息/主题", "基本信息/类型", "创作过程/都市"]),
       Q([919, 0], "创作过程/旅行", ["创作过程/旅行"]),
       Q([921, 0], "创作过程/花王", ["创作过程/花王"]),
       Q([923, 0], "创作过程/宣传", ["创作过程/宣传", "评价与研究/定位"])]),

    K("chapter36-articles-korea-development", "第36章韩国发展型国家文章", "Korean Developmental State Article in Chapter 36",
      "publication", "periodical", "文章和会议论文",
      "记阿图尔·科里《高增长政治经济从何而来？日本谱系与韩国发展型国家》刊于《世界发展》1994年第22卷第9期。",
      "阿图尔·科里《高增长政治经济从何而来？日本谱系与韩国“发展型国家”》发表于《世界发展》1994年第22卷第9期，为本章讨论韩国殖民工业化提供参考。",
      "Kohli's article links Korean development to a Japanese lineage.",
      [["主题", "韩国发展型国家"], ["类型", "期刊论文"]],
      [["发展型国家", "科里文章论高增长政治经济与韩国发展型国家的日本谱系"]],
      [["定位", "韩国工业化解释"]],
      [dict(text='Kohli, Atul, Where do High Growth Political Economies Come From? e Japanese Lineage of Korea\'s "Developmental State", World Development 22, no. 9 (1994).', field="创作过程/发展型国家", claims=["题名/中文名", "题名/英文名", "基本信息/主题", "基本信息/类型", "创作过程/发展型国家", "评价与研究/定位"], scope="basic_fact")]),
]
