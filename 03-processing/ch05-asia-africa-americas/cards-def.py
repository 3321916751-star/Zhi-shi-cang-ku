# -*- coding: utf-8 -*-
"""第5章建卡定义。引文 text 必须逐字取自 raw.md；工厂脚本会回原件校验。"""

CARDS = [
    dict(
        slug="terracotta-army", title="秦始皇兵马俑", name_en="Terracotta Army",
        type="work", sub_type="ceramics", section="早期系列生产和发明",
        summary="记秦始皇于公元前221年统一中国时已能熟练运用大规模技术生产陶俑，西安帝陵出土由数千个等大士兵与马匹组成的军队；生产者是掌握陶瓷模块组合技术的陶工而非雕塑家；每俑由七部分分别塑造后湿黏土粘接，小队工人在监工下用相同且数量有限的基本部件制作，靠组合得到不同姿势。",
        desc_zh="秦始皇兵马俑是本章举出的中国模块化、批量生产的首要例证。本章强调其生产者不是希腊罗马式的雕塑家，而是掌握陶瓷模块制作与组合的陶工：每个陶俑由七大部分分别塑造、湿黏土粘接，基本形状完成后再手工添加细节。生产不采用装配线，而是小队工人在监工管理下使用相同且数量有限的基本部件，靠组合变化得到不同姿势与状态。本章以此说明中国对批量生产技术的早期探索。",
        desc_en="The chapter uses the Terracotta Army as its foremost example of Chinese modular, mass production. Its makers were potters skilled in ceramic modules and assembly, not sculptors in the Greek-Roman sense: each figure was built from seven separately moulded parts joined with wet clay, with details added by hand. Small teams used a limited set of standard parts under supervisors, varying combinations to obtain different postures.",
        fields={
            "题名": [["中文名", "秦始皇兵马俑"], ["英文名", "Terracotta Army"]],
            "基本信息": [["年代", "公元前3世纪晚期"], ["出土地", "陕西西安秦始皇帝陵"],
                     ["性质", "由数千个等大尺寸士兵与马匹组成的陶俑军队"]],
            "创作者": [["生产者", "掌握陶瓷模块制造与组合的陶工，非雕塑家"], ["生产组织", "高度严密组织的官窑"]],
            "创作过程": [["模块化", "每个陶俑由七大部分分别塑造后湿黏土粘接"],
                     ["组合方式", "小队工人在监工下用相同且数量有限的基本部件制作"],
                     ["细节加工", "手工添加眉毛等细节使每个陶俑略有不同"]],
            "评价与研究": [["本章定位", "中国对批量生产技术思考和探索的标志"]],
        },
        relations=[["（本章未记可与既有知识元相接的直陈关系）", "—", "S1：本章只把它作为中国模块化生产的例证，未指名可相接的知识元"]],
        quotes=[
            dict(text="中国第一个皇帝秦始皇于公元前221年统一中国，这时中国已经可以熟练地运用大规模的技术生产陶俑。", line=19,
                 field="基本信息/年代", scope="basic_fact", claims=["基本信息/年代", "基本信息/性质"]),
            dict(text="负责生产这些陶俑的是具有高度严密组织的官窑。", line=19, field="创作者/生产组织", scope="basic_fact"),
            dict(text="每个陶俑一般由七大部分组成，需要分别塑造然后用湿黏土粘接。", line=19, field="创作过程/模块化", scope="basic_fact"),
            dict(text="生产过程不采用装配线，而是小队工人在监工的管理下使用相同的、数量有限的基本部件进行制作。", line=19, field="创作过程/组合方式", scope="source_claim"),
        ],
    ),
    dict(
        slug="chinese-modular-production", title="中国模块化生产", name_en="Chinese modular production",
        type="procedure", sub_type="manufacturing", section="早期系列生产和发明",
        summary="记陶瓷模块的使用与陶俑组装工人的团队组织标志中国对批量生产技术的思考和探索；有证据表明早在公元前3000年就有模块化生产的陶罐；秦朝在较短时期组织大量工人制造皇帝军队，管理技术更像工厂而非小作坊。",
        desc_zh="本章把模块化生产作为中国古代工业化的核心方法提出。其要素有二：陶瓷模块的使用，以及组装工人的团队组织。本章上溯至公元前3000年的模块化陶罐，并以秦朝为成熟例证——在较短时间内组织大量工人制造皇帝的军队，其管理技术更像工厂而非小作坊。这与第二章地中海世界的小作坊传统形成对照，是本章中国叙事的主线。",
        desc_en="The chapter presents modular production as the core of ancient Chinese industrialization. Its two elements are ceramic modules and the team organization of assembly workers. It traces modular pottery back to 3000 BCE and cites the Qin dynasty as the mature case, where large numbers of workers were organized in a short period to make the emperor's army — management closer to a factory than to the small workshops dominant in the Mediterranean and earlier Chinese dynasties.",
        fields={
            "名称": [["中文名", "中国模块化生产"], ["英文名", "Chinese modular production"]],
            "基本信息": [["性质", "以陶瓷模块与团队组装为核心的批量生产技术"], ["最早证据", "早在公元前3000年就有模块化生产的陶罐"]],
            "步骤": [["一 制模块", "用相同且数量有限的基本部件分别塑造"],
                   ["二 组装", "由工人团队按不同方式组合模块"], ["三 修饰", "手工添加细节使成品略有不同"]],
            "实施案例": [["秦朝", "在较短时期组织大量工人制造皇帝的军队"]],
            "评价与研究": [["与地中海对照", "本章称其管理技术更像工厂而非小作坊"]],
        },
        relations=[["used_by（←）", "../works/terracotta-army.md", "S1：兵马俑是这一生产方法的实例"]],
        quotes=[
            dict(text="陶瓷模块的使用和陶俑组装工人的团队组织标志着中国对批量生产技术的思考和探索。", line=29, field="基本信息/性质", scope="source_claim"),
            dict(text="事实上，有证据表明，早在公元前3000年就有模块化生产的陶罐。", line=29, field="基本信息/最早证据", scope="basic_fact"),
            dict(text="在秦朝，组织大量的生产工人在较短的时期内制造皇帝的“军队”，这种管理技术更像是出自一家工厂，而非出自古代地中海世界或中国之前的朝代占据主导地位的小作坊。", line=29, field="实施案例/秦朝", scope="source_claim", claims=["实施案例/秦朝", "评价与研究/与地中海对照"]),
        ],
    ),
    dict(
        slug="han-lacquerware", title="汉代漆器", name_en="Han dynasty lacquerware",
        type="work", sub_type="vessel", section="早期系列生产和发明",
        summary="记早期工厂式生产制度从公元前206年秦朝存续至公元220年，在汉代漆器生产中同样发挥显著作用；漆器作为奢侈品主要由朝廷控制的工厂生产，供给皇室和朝廷机构官员；生产中劳动分工明确，工种包括漆匠、轮金工、画家和抛光工，皆由监工监管。",
        desc_zh="本章以汉代漆器说明工厂式生产制度在秦之后的延续。漆器是奢侈品，主要由朝廷控制的工厂生产，供皇室与各级朝廷机构官员使用。其劳动分工明确，工种包括漆匠、轮金工、画家和抛光工，全部由监工监管。本章还指出使用组合模具的青铜器铸造也存在由不同技术专长工匠参与的类似小型分工，作为同一生产逻辑的旁证。",
        desc_en="The chapter uses Han lacquerware to show the continuation of the factory system after the Qin. A luxury good, lacquerware was made mainly in court-controlled factories for the emperor and officials. Division of labour was explicit, with lacquerers, decorators, painters and polishers under supervisors. The chapter adds that bronze casting with composite moulds involved a similar division among craftsmen of different specialisms.",
        fields={
            "题名": [["中文名", "汉代漆器"], ["英文名", "Han dynasty lacquerware"]],
            "基本信息": [["年代", "公元前206年至公元220年"], ["性质", "奢侈品"], ["生产主体", "朝廷控制的工厂"]],
            "创作者": [["工种", "漆匠、轮金工、画家和抛光工"], ["监管", "皆由监工监管"]],
            "委托与赞助": [["供给对象", "皇室和朝廷机构的官员"]],
            "创作过程": [["劳动分工", "分工明确，工种分明"], ["旁证", "组合模具的青铜器铸造也存在类似小型分工"]],
        },
        relations=[["uses_procedure（←）", "../procedures/chinese-modular-production.md", "S1：漆器生产沿用组合模具与分工的批量生产逻辑"]],
        quotes=[
            dict(text="早期工厂式的生产制度从公元前206年秦朝时期获得成功并存续至公元220年，它在汉代漆器的生产中同样发挥着显著作用。", line=31, field="基本信息/年代", scope="basic_fact"),
            dict(text="漆器作为奢侈品，主要由朝廷控制的工厂生产并供给皇室和各 种朝廷机构的官员使用。", line=31, field="基本信息/生产主体", scope="basic_fact", claims=["基本信息/生产主体", "委托与赞助/供给对象"]),
            dict(text="在漆器生产中，劳动分工明确，工匠工种包括漆匠、轮金工、画家和抛光工。", line=31, field="创作者/工种", scope="basic_fact", claims=["创作者/工种", "创作过程/劳动分工"]),
        ],
    ),
]
