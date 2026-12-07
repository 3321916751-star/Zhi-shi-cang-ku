# -*- coding: utf-8 -*- """第36章 分片23：著作参考文献（一）"""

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
    K("chapter36-packaging-poster-books", "第36章包装、海报与平面参考书", "Packaging, Poster and Graphic Books in Chapter 36",
      "publication", "monograph", "著作",
      "记东京艺术总监俱乐部《日本包装》、戴维斯亚洲航空与弗雷泽日本现代主义、 posters Japan、斯文顿恩地孝四郎及森菲尔德玛沃。",
      "本章包装与平面参考书包括东京艺术总监俱乐部《日本包装，1858—1956》、戴维斯《1920年以来的亚洲航空》与弗雷泽等《日本现代主义：两次大战之间的平面设计》、《20世纪初到20世纪末日本海报》、斯文顿《恩地孝四郎的图形艺术：创新与传统》以及森菲尔德《玛沃：日本艺术家和先锋派，1905—1931》。",
      "Books and catalogues document packaging, posters and graphic modernism.",
      [["主题", "包装与平面设计"], ["类型", "参考书与展览图录"]],
      [["包装", "《日本包装，1858—1956》由东京艺术总监俱乐部出版"], ["航空", "戴维斯《1920年以来的亚洲航空》与弗雷泽等《日本现代主义》同列"], ["海报", "《20世纪初到20世纪末日本海报》研究日本海报"], ["恩地", "斯文顿《恩地孝四郎的图形艺术》论创新与传统"], ["先锋", "森菲尔德《玛沃》论1905—1931年日本艺术家和先锋派"]],
      [["定位", "平面与包装资料"]],
      [Q([575, 0], "创作过程/包装", ["题名/中文名", "题名/英文名", "基本信息/主题", "基本信息/类型", "创作过程/包装"]),
       Q([629, 0], "创作过程/航空", ["创作过程/航空"]),
       Q([751, 0], "创作过程/海报", ["创作过程/海报"]),
       Q([787, 0], "创作过程/恩地", ["创作过程/恩地"]),
       Q([823, 0], "创作过程/先锋", ["创作过程/先锋", "评价与研究/定位"])]),

    K("chapter36-art-nouveau-mingei-books", "第36章新艺术与民艺参考书", "Art Nouveau and Mingei Books in Chapter 36",
      "publication", "monograph", "著作",
      "记《日本新艺术1900—1923》、勃兰特《美丽王国》与菊池裕子《日本现代化和民艺理论》提供民艺政策与理论参考。",
      "本章相关书籍包括东京国立近代美术馆《日本新艺术1900—1923：工艺与设计的新时代》、基姆·勃兰特《美丽王国：帝国主义日本的民艺与民间艺术政治》以及菊池裕子《日本现代化和民艺理论：文化民族主义与东方主义》。",
      "Art Nouveau and mingei books frame craft policy and theory.",
      [["主题", "新艺术与民艺"], ["类型", "展览图录与专著"]],
      [["新艺术", "《日本新艺术1900—1923》由东京国立近代美术馆出版"], ["政治", "勃兰特《美丽王国》论帝国主义日本的民艺与民间艺术政治"], ["理论", "菊池裕子《日本现代化和民艺理论》论文化民族主义与东方主义"]],
      [["定位", "工艺理论与政策研究"]],
      [Q([581, 0], "创作过程/新艺术", ["题名/中文名", "题名/英文名", "基本信息/主题", "基本信息/类型", "创作过程/新艺术"]),
       Q([587, 0], "创作过程/政治", ["创作过程/政治"]),
       Q([690, 0], "创作过程/理论", ["创作过程/理论", "评价与研究/定位"])]),

    K("chapter36-history-books", "第36章日本与韩国历史参考书", "Japanese and Korean History Books in Chapter 36",
      "publication", "monograph", "著作",
      "记布鲁马《日本发明》、剑桥日本史第六卷、韩《日本简史》、杨《日本帝国》与叶《韩国新史》提供历史框架。",
      "本章历史参考书包括伊恩·布鲁马《日本发明，1853—1964》、彼得杜思编《剑桥日本史》第六卷《二十世纪》、米琪索·汉《日本简史》、路易斯·阳《日本帝国：满洲与战时帝国主义文化》以及耶安白《韩国新史》。",
      "Cambridge, Duus, Hane, Young and Ye provide historical frameworks.",
      [["主题", "日本与韩国历史"], ["类型", "通史与断代史"]],
      [["发明", "布鲁马《日本发明，1853—1964》覆盖幕末至现代"], ["剑桥", "《剑桥日本史》第六卷《二十世纪》由彼得杜思编"], ["简史", "米琪索·汉《日本简史》由One World出版"], ["帝国", "路易斯·阳《日本帝国》论满洲与战时帝国主义文化"], ["颜水龙", "颜水龙《公众精神：制作工艺之美》2011年出版"], ["韩国", "耶安白《韩国新史》由哈佛大学出版社出版"]],
      [["定位", "历史背景资料"]],
      [dict(text="Buruma, Ian. Inventing Japan 1853—1964. New York: The Modern Library, 2003.", field="创作过程/发明", claims=["题名/中文名", "题名/英文名", "基本信息/主题", "基本信息/类型", "创作过程/发明"], scope="basic_fact"),
       Q([642, 0], "创作过程/剑桥", ["创作过程/剑桥"]),
       Q([648, 0], "创作过程/简史", ["创作过程/简史"]),
       Q([835, 0], "创作过程/帝国", ["创作过程/帝国"]),
       dict(text="Yen, Shui-long. Shui-long Yen: e Public Spirit: Beauty in the Making. Taipei: Taipei Fine Arts Museum, 2011.", field="创作过程/颜水龙", claims=["创作过程/颜水龙"], scope="basic_fact"),
       dict(text="Ye, Ki-Baik, A New History of Korea. Translated by Edward W. Wagner with Edward J. Schultz. Cambridge, MA: Harvard University Press, 1984\\.", field="创作过程/韩国", claims=["创作过程/韩国", "评价与研究/定位"], scope="basic_fact")]),

    K("chapter36-business-industrial-books", "第36章商业与工业参考书", "Business and Industry Books in Chapter 36",
      "publication", "monograph", "著作",
      "记日本汽车产业、政府企业关系、企业发展、贸易霸权、技术转变、金融评估与交通发展等工业史著作。",
      "本章工业与经济参考书包括库苏马诺《日本汽车产业》、金瑟《日本政府—企业关系：载人汽车产业》、赫希迈尔与由衣《日本企业的发展》、豪《日本贸易霸权的起源》、莫里森·铃木《日本的技术转变》、莫尔顿与高雄纯一《日本：经济与金融评估》、小田与后藤《日本的技术与工业发展》、熊彼特《日本和伪满洲国的工业化》以及山本浩史编《日本的技术创新与交通发展》。",
      "Business and industry books explain Japan's industrial trajectory.",
      [["主题", "商业与工业"], ["类型", "经济史与产业史"]],
      [["汽车", "库苏马诺《日本汽车产业》研究汽车产业"], ["政府企业", "金瑟《日本政府—企业关系：载人汽车产业》研究政府企业关系"], ["企业", "赫希迈尔与由衣《日本企业的发展》提供商业史"], ["贸易", "豪《日本贸易霸权的起源》论1540至太平洋战争"], ["技术", "莫里森·铃木论技术转变"], ["金融", "莫尔顿与高雄纯一《日本：经济与金融评估》"], ["工业发展", "小田与后藤《日本的技术与工业发展》论能力与政策"], ["满洲", "熊彼特《日本和伪满洲国的工业化》论1930—1940年工业化"], ["交通", "山本浩史编《日本的技术创新与交通发展》"]],
      [["定位", "工业化研究资料"]],
      [Q([617, 0], "创作过程/汽车", ["题名/中文名", "题名/英文名", "基本信息/主题", "基本信息/类型", "创作过程/汽车"]),
       Q([636, 0], "创作过程/政府企业", ["创作过程/政府企业"]),
       Q([654, 0], "创作过程/企业", ["创作过程/企业"]),
       dict(text="Howe, Christopher. The Origins of Japanese Trade Supremacy: Development and Technology in Asia from 1540 to the Paci c War. Chicago: University of Chicago Press, 1996.", field="创作过程/贸易", claims=["创作过程/贸易"], scope="basic_fact"),
       Q([720, 0], "创作过程/技术", ["创作过程/技术"]),
       dict(text="Moulton, Harold G. with the collaboration of Junichi Ko. Japan: An Economic and Financial Appraisal. Washington, DC: e Brookings Institution, 1931.", field="创作过程/金融", claims=["创作过程/金融"], scope="basic_fact"),
       Q([745, 0], "创作过程/工业发展", ["创作过程/工业发展"]),
       Q([769, 0], "创作过程/满洲", ["创作过程/满洲"]),
       Q([829, 0], "创作过程/交通", ["创作过程/交通", "评价与研究/定位"])]),

    K("chapter36-modernity-culture-books", "第36章现代性与文化参考书", "Modernity and Culture Books in Chapter 36",
      "publication", "monograph", "著作",
      "记克拉克现代亚洲艺术与现代性文选、基恩日本文学、拉希日本现代主义、梅森日本艺术史、梦希思现代男孩现代女孩、大正摩登与蒂普顿克拉克文集。",
      "本章现代性与文化参考书包括约翰·克拉克《现代亚洲艺术》与其编《亚洲艺术中的现代特色》、唐纳德·基恩《黎明到西方：现代日本文学》、艾马尔·拉希《日本现代主义》、佩内洛普·梅森《日本艺术史》、杰基·梦希思编《现代男孩，现代女孩》、 Kendall Brown与Sharon Minichiello《大正摩登》以及蒂普顿与克拉克编《日本现代化进程》。",
      "Modernity books cover art, literature and 1920s culture.",
      [["主题", "现代性与文化"], ["类型", "艺术史、文学史、展览图录"]],
      [["艺术", "克拉克《现代亚洲艺术》"], ["现代特色", "克拉克编《亚洲艺术中的现代特色》"], ["文学", "基恩《黎明到西方》论现代日本文学"], ["现代主义", "拉希《日本现代主义》"], ["艺术史", "梅森《日本艺术史》"], ["大正", "梦希思《现代男孩现代女孩》论1920年代文化"], ["大正摩登", "Brown与Minichiello《大正摩登》论现代性怀旧与装饰"], ["文集", "蒂普顿与克拉克编《日本现代化进程》"]],
      [["定位", "文化史资料"]],
      [Q([605, 0], "创作过程/艺术", ["题名/中文名", "题名/英文名", "基本信息/主题", "基本信息/类型", "创作过程/艺术"]),
       Q([611, 0], "创作过程/现代特色", ["创作过程/现代特色"]),
       Q([684, 0], "创作过程/文学", ["创作过程/文学"]),
       Q([696, 0], "创作过程/现代主义", ["创作过程/现代主义"]),
       Q([702, 0], "创作过程/艺术史", ["创作过程/艺术史"]),
       Q([708, 0], "创作过程/大正", ["创作过程/大正"]),
       dict(text="Taishō Chic: Japanese Modernity, Nostalgia, and Deco. Essays by Kendall H. Brown and Sharon A. Minichiello. Honolulu: Honolulu Academy of Arts, 2001.", field="创作过程/大正摩登", claims=["创作过程/大正摩登"], scope="basic_fact"),
       Q([811, 0], "创作过程/文集", ["创作过程/文集", "评价与研究/定位"])]),

    K("chapter36-photography-interior-books", "第36章摄影与室内参考书", "Photography and Interior Books in Chapter 36",
      "publication", "monograph", "著作",
      "记日本摄影家协会《日本摄影史》、桑德《现代日本家庭与房屋》、陶特《日本住宅与人民》、桑顿《日本室内设计精神》与塔克《日本摄影史》。",
      "本章摄影与室内参考书包括日本摄影家协会《日本摄影的历史》、约旦·桑德《现代日本家庭与房屋：建筑、国内空间与资本文化》、布鲁诺·陶特《日本的房屋与人民》与理查德·桑顿《日本室内设计精神》，以及安·塔克《日本摄影史》。",
      "Books connect domestic space, architecture and photographic history.",
      [["主题", "摄影与室内"], ["类型", "专著与摄影史"]],
      [["摄影史", "日本摄影家协会《日本摄影的历史》由Dower作序"], ["家庭", "桑德《现代日本家庭与房屋》论建筑与国内空间"], ["住宅", "陶特《日本的房屋与人民》1958年第二版"], ["室内", "桑顿《日本室内设计精神》1991年出版"], ["摄影", "塔克《日本摄影史》2003年出版"]],
      [["定位", "空间与图像资料"]],
      [Q([672, 0], "创作过程/摄影史", ["题名/中文名", "题名/英文名", "基本信息/主题", "基本信息/类型", "创作过程/摄影史"]),
       Q([763, 0], "创作过程/家庭", ["创作过程/家庭"]),
       Q([805, 0], "创作过程/住宅", ["创作过程/住宅"]),
       Q([817, 0], "创作过程/摄影", ["创作过程/摄影", "评价与研究/定位"])]),
]
