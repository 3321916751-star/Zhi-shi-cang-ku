# -*- coding: utf-8 -*- """第33章 分片9：文献综述（L471-L483）"""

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
    K("africa-design-historiography-gap", "非洲设计史文献缺口", "Gap in African Design Historiography",
      "term", "periodization", "文献综述",
      "记非洲殖民主义背景资料丰富但设计主题文章稀少，相关材料散见于工艺技术与工业化研究。",
      "关于非洲殖民主义诸多方面的背景资料十分丰富，但几乎没有关于设计主题的文章。与该主题相关的材料以工艺、技术或工业化视角出现在许多与设计历史文献没有直接关系的出版物中。一般经济史特别有帮助，如奥斯汀《非洲经济史》、霍普金斯《西非经济史》、芒罗《非洲和世界经济》和威尔逊《联合利华的历史》。",
      "African design history relies on adjacent economic and technological literatures.",
      [["主题", "设计史文献"], ["性质", "文献缺口"]],
      [["背景", "殖民主义背景资料十分丰富"], ["缺口", "几乎没有关于设计主题的文章"], ["材料", "相关材料以工艺技术或工业化视角出现"], ["经济史", "一般经济史特别有帮助"]],
      [["定位", "跨领域取材"]],
      [Q([471, 0], "创作过程/背景", ["题名/中文名", "题名/英文名", "基本信息/主题", "基本信息/性质", "创作过程/背景", "创作过程/缺口"]),
       Q([471, 1], "创作过程/材料", ["创作过程/材料"]),
       Q([471, 2], "创作过程/经济史", ["创作过程/经济史", "评价与研究/定位"])]),

    K("africa-economic-history-sources", "非洲经济史专题研究", "Specialized Studies of African Economic History",
      "publication", "monograph", "文献综述",
      "记阿帕纳、布雷特、霍华德、佩德拉等经济史著作与论文构成殖民时期非洲经济研究基础。",
      "该阶段非洲经济研究的专门著作包括阿帕纳《尼日利亚的殖民化、商业和企业家精神》、布雷特《东非殖民主义与不发达》、霍华德《加纳的殖民主义和欠发达》、佩德拉《非洲的狮子和独角兽》、凡·万恩伯格与安妮·金《肯尼亚和乌干达经济史》、喀纳勒《热带非洲的法国殖民主义》、孔扎茨基等《南非经济史研究》以及拉瓦尔论文“作为象征主义的工业化”。",
      "Specialized economic histories underpinned the chapter's colonial economy analysis.",
      [["类型", "经济史著作"], ["时期", "1914—1970年研究"]],
      [["著作", "经济史专题研究著作"], ["范围", "涵盖殖民时期非洲经济"], ["阿帕纳", "研究尼日利亚殖民化商业和企业家精神"], ["布雷特与霍华德", "研究东非与加纳殖民主义和不发达"], ["佩德拉", "写联合非洲公司发展史"], ["其他", "涵盖肯尼亚乌干达热带非洲和南非经济史"], ["拉瓦尔", "论文讨论作为象征主义的工业化"]],
      [["定位", "经济史基础"]],
      [dict(text="该阶段非洲经济的更为专业的研究包括阿帕纳（Adeline Apena）的《尼日利亚的，殖民化，商业和企业家精神：西部三角洲，1914—1960》、布雷特（E. A. Brett）的《东非殖民主义与不发达：经济变革的政治，1919—1939》（Colonialism and Underdevelopment in East Africa: The Politics of Economic Change, 1919—1939）、罗达·霍华德（Rhoda Howard）的《加纳的殖民主义和欠发达》（Colonialism and Underdevelopment in Ghana）、佩德拉（Frederick Pedlar）的《非洲的狮子和独角兽：联合非洲公司发展史》（The Lion and the Unicorn in Africa: A History of the Origins of the United Africa Company 1787—1931）、凡·万恩伯格（R. M. A. Van Zwanenberg）和安妮·金（Anne King）的《肯尼亚和乌干达经济史，1800—1970》（An Economic History of Kenya and Uganda, 1800—1970）、喀纳勒（Jean Suret-Canale）的《热带非洲的法国殖民主义1900—1945》（French Colonialism in Tropical Africa, 1900—1945），还有Zbigniew A. Konczacki、帕帕特（Jane L. Parpart）和斯沃（Timothy M. Shaw）的《南非经济史研究》，2卷，以及拉瓦尔（A. A. Lawal）的论文“作为象征主义的工业化”（Industrialisation as Tokenism），发表在Toyin Falola的《英国和尼日利亚：剥削或者发展？", field="创作过程/著作", claims=["题名/中文名", "题名/英文名", "基本信息/类型", "基本信息/时期", "创作过程/著作", "创作过程/范围", "评价与研究/定位"], scope="basic_fact")]),

    K("africa-technology-craft-sources", "非洲技术与手工艺研究", "Studies of African Technology and Craft",
      "publication", "monograph", "文献综述",
      "记技术史与工艺著作提供材料，但手工艺研究常把作品视为无名永恒并忽略历史进程。",
      "非洲技术与书籍文章包含有价值材料，重要者包括格雷戈里《技术和热带非洲边境的经济发展》、海德里克《进步的触手》、奥斯丁与哈德里克“技术在非洲过去的作用”及弗伯斯“黑人的工业”。关于非洲艺术和手工艺的书籍远多于技术书籍，意味着许多学者仍认为非洲生产处于前工业实践。手工艺著作共同问题是图片信息通常不提供工匠姓名与创作时间，暗示作品无名且天然永恒，而非像其他人类活动那样影响历史进程。重要著作包括加迪《非洲手工艺和工匠》、杰弗逊《非洲装饰艺术》、梅耶《非洲的艺术和工艺》、西贝尔《非洲家具及家居用品》和特罗维尔《非洲设计》。纳德尔《黑色拜占庭》把工艺纳入努佩社会组织部语境。哈罗德关于迈克尔·卡迪尤与陶艺工作室的文章则研究阿奇莫塔学院工艺教育。",
      "Craft literature preserved objects while often erasing makers and historicity.",
      [["类型", "技术与工艺研究"], ["主题", "非洲生产"]],
      [["技术", "技术史著作提供有价值材料"], ["工艺多于技术", "艺术和手工艺著作远多于技术著作"], ["前工业观", "许多学者仍认为非洲生产处于前工业实践"], ["匿名", "图片不提供工匠姓名与时间使作品显得无名永恒"], ["代表", "加迪杰弗逊梅耶西贝尔和特罗维尔著作"], ["纳德尔", "将工艺纳入努佩社会组织部语境"], ["哈罗德", "研究阿奇莫塔学院工艺教育"]],
      [["定位", "工艺文献批判"]],
      [Q([475, 0], "创作过程/技术", ["题名/中文名", "题名/英文名", "基本信息/类型", "基本信息/主题", "创作过程/技术"]),
       Q([475, 2], "创作过程/工艺多于技术", ["创作过程/工艺多于技术"]),
       Q([475, 3], "创作过程/匿名", ["创作过程/匿名"]),
       Q([475, 4], "创作过程/代表", ["创作过程/代表"]),
       Q([475, 6], "创作过程/纳德尔", ["创作过程/纳德尔"]),
       Q([477, 0], "创作过程/哈罗德", ["创作过程/哈罗德", "评价与研究/定位"])]),

    K("africa-art-architecture-sources", "非洲艺术建筑与展览研究", "Studies of African Art, Architecture and Exhibitions",
      "publication", "monograph", "文献综述",
      "记本杰明、伊尔布、麦克拉伦、巴贾特、奇普金、维尔容与罗宾逊等著作支撑北非与南非设计分析。",
      "艺术、建筑和装饰艺术史家著作也很有帮助。本杰明《东方主义美学》和伊尔布《殖民主义服务艺术》是了解法国北非手工艺和装饰政策主要来源。麦克拉伦《意大利殖民地利比亚的建筑和旅游业》讨论工艺政策与旅游推广。巴贾特“南非的装饰艺术”、奇普金《约翰内斯堡风格》、维尔容与拉贝《海角家具和金属制品》以及罗宾逊关于1936年帝国博览会的文章都对南非建筑设计和展览研究有用。",
      "Art and architectural histories supplied North and South African design evidence.",
      [["类型", "艺术建筑研究"], ["地区", "北非与南非"]],
      [["帮助", "艺术建筑与装饰艺术史著作有帮助"], ["法国", "本杰明与伊尔布为法国北非工艺政策主要来源"], ["利比亚", "麦克拉伦讨论工艺政策与旅游推广"], ["南非", "巴贾特奇普金维尔容和拉贝研究南非设计"], ["展览", "罗宾逊研究1936年帝国博览会"]],
      [["定位", "展示与建筑资料"]],
      [Q([479, 0], "创作过程/帮助", ["题名/中文名", "题名/英文名", "基本信息/类型", "基本信息/地区", "创作过程/帮助"]),
       Q([479, 1], "创作过程/法国", ["创作过程/法国"]),
       Q([479, 2], "创作过程/利比亚", ["创作过程/利比亚"]),
       dict(text="巴加特（Dipti Baghat）的文章“南非的装饰艺术”（Art Deco in South Africa），发表在《Art Deco, 1910—1939》中，与南非的建筑、设计和展览的其他研究成果一样非常有用——奇普金（Clive Chipkin）的《约翰内斯堡风格：建筑和社会，1880—1960》（Johannesburg Style: Architecture and Society 1880s—1960s）、维尔容（Deon Viljoen）和拉贝（Pier Rabe）的《海角家具和金属制品》（Cape Furniture and Metalware），以及罗宾逊（Jennifer Robinson）的文章“约翰内斯堡的1936年帝国博览会：南非城市的互动、隔离和现代性”（Johannesburg's 1936 Empire Exhibition: Interaction, Segregation and Modernity in a South African City),《南非研究期刊》29, no. 3 (2003 年 9 月)。", field="创作过程/南非", claims=["创作过程/南非", "创作过程/展览", "评价与研究/定位"], scope="basic_fact")]),

    K("africa-image-advertising-sources", "非洲图像与广告研究文献", "Sources on African Images and Advertising",
      "publication", "monograph", "文献综述",
      "记马弗恩迪克瓦、斯拉维、托马斯、斯维特斯及帝国主义宣传与广告研究支撑图像分析。",
      "非洲图像研究文章不多。书法和音节信息几乎完全依赖马弗恩迪克瓦《非洲字母表》。斯拉维《东方主义海报》是北非法国旅游海报视觉文献和背景文本不可或缺资源。托马斯关于1930年代南非现代女性与种族尊重及皮肤美白剂的文章是非洲广告研究罕见成果。斯维特斯《南非的另类新闻》提供南非报纸史信息。欧洲关于非洲人民和殖民地的展览广告文献包括奥古斯特《帝国的销售》、霍尔兹《异国情调的海报》、拉曼蒂《帝国说客》、霍尔《展示中的种族》、平克斯《身体的政治制度》、NégriPub和麦克林托克“阿谀帝国”。",
      "The chapter drew on a small but rich literature of colonial images and advertising.",
      [["类型", "图像与广告研究"], ["主题", "殖民再现"]],
      [["稀少", "非洲图像研究文章不多"], ["书写", "依赖马弗恩迪克瓦非洲字母表"], ["海报", "斯拉维东方主义海报为北非旅游海报关键资源"], ["广告", "托马斯文章是非洲广告研究罕见成果"], ["报纸", "斯维特斯研究南非另类新闻"], ["帝国", "奥古斯特霍尔兹拉曼蒂霍尔平克斯等研究帝国宣传与广告"]],
      [["定位", "殖民图像文献"]],
      [Q([483, 0], "创作过程/稀少", ["题名/中文名", "题名/英文名", "基本信息/类型", "基本信息/主题", "创作过程/稀少"]),
       Q([483, 1], "创作过程/书写", ["创作过程/书写"]),
       Q([483, 2], "创作过程/海报", ["创作过程/海报"]),
       Q([483, 3], "创作过程/广告", ["创作过程/广告"]),
       Q([483, 4], "创作过程/报纸", ["创作过程/报纸"]),
       Q([483, 6], "创作过程/帝国", ["创作过程/帝国", "评价与研究/定位"])]),
]
