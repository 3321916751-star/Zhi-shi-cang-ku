# -*- coding: utf-8 -*- """第15章 分片3：阿根廷海报与期刊、古巴雪茄商标"""

CARDS = [
    dict(
        slug="paris-cigarette-poster", title="巴黎牌香烟海报", name_en="Paris cigarette posters",
        type="work", sub_type="graphic", section="阿根廷",
        summary="记19世纪末阿根廷拥有拉美最强经济实力，众多欧洲移民带来最新欧洲艺术潮流，在布宜诺斯艾利斯新艺术运动产生特殊影响；1900年为宣传品牌为“巴黎”的阿根廷香烟举办全国海报设计大赛，一二三等奖归于欧洲设计师包括意大利莱奥波尔多·麦提尔科维奇和西班牙雷蒙德·卡萨斯；科利瓦迪诺的招贴表现中产阶级人士吸烟，新艺术运动风格字体叠加其上，受赫克多·吉玛德为巴黎地铁站设计的字体启示，图像文字周边是新艺术常见曲线样式，这种风格影射巴黎繁华精致成为宣传图像核心。",
        desc_zh="本章记至19世纪末期阿根廷拥有拉丁美洲最强的经济实力，尽管出口原材料多于成品并不断进口成品；世纪末众多欧洲移民刺激创业精神，也给这个经济龙头带来最新欧洲艺术潮流。在整个19世纪拉美商业艺术家主要汲取欧洲艺术传统趣味，但在布宜诺斯艾利斯新艺术运动产生了特殊影响。1900年一场为宣传品牌为“巴黎”的阿根廷香烟的全国海报设计大赛成功举办，一位名叫曼努埃尔·马格瑞特（Manuel Malagrida, 1864—194（?）年）（的人参与）；一二三等奖归于欧洲设计师名下，包括意大利的莱奥波尔多·麦提尔科维奇和西班牙的雷蒙德·卡萨斯。科利瓦迪诺的招贴表现一群中产阶级人士津津有味吸香烟的场面，新艺术运动风格字体叠加于叙事图像之上，这种字体受赫克多·吉玛德（Hector Guimard）为巴黎地铁站设计的别致字体启示，图像文字周边装饰图案是新艺术运动常见曲线样式。新艺术风格正好影射巴黎繁华精致，于是成为这家公司宣传图像核心，各路艺术家都使用受其启发的字体插画。",
        desc_en="The chapter records that by the end of the 19th century Argentina had Latin America's strongest economy, though exporting more raw materials than finished goods and importing manufactures; numerous European immigrants stimulated enterprise and brought the latest European art trends. While 19th-century Latin American commercial artists drew mainly on traditional European taste, in Buenos Aires Art Nouveau had a particular impact. In 1900 a national poster competition for an Argentine cigarette brand called 'Paris' was held; first, second and third prizes went to European designers including the Italian Leopoldo Metlicovitz and the Spanish Ramón Casas. Collivadino's poster depicted middle-class people enjoying cigarettes with Art Nouveau lettering layered over the narrative image, inspired by Hector Guimard's lettering for the Paris Métro, with the usual curvilinear ornament around image and text. The style's suggestion of Parisian glamour and refinement made it the core of the company's publicity imagery.",
        fields={
            "题名": [["中文名", "巴黎牌香烟海报"], ["英文名", "Paris cigarette posters"]],
            "基本信息": [["年代", "1900年"], ["地点", "阿根廷布宜诺斯艾利斯"], ["性质", "新艺术风格商业海报"]],
            "创作过程": [["大赛", "1900年全国海报设计大赛宣传巴黎牌香烟"], ["奖金", "一二三等奖归欧洲设计师麦提尔科维奇卡萨斯"], ["图像", "科利瓦迪诺招贴表现中产阶级吸烟"], ["字体", "受吉玛德巴黎地铁字体启示，曲线装饰"]],
            "评价与研究": [["定位", "新艺术运动在拉美商业海报中的本土化"]],
        },
        relations=[["（本章未记可与既有知识元相接的直陈关系）", "—", "S1：本章未以登记谓词直陈其与既有知识元的关系，不造边（H6）"]],
        quotes=[
            dict(sq=[252, 3], field="题名/中文名", scope="basic_fact", claims=["题名/中文名", "题名/英文名", "基本信息/地点", "基本信息/性质", "评价与研究/定位"]),
            dict(sq=[254, 0], field="创作过程/大赛", scope="basic_fact", claims=["创作过程/大赛", "基本信息/年代"]),
            dict(sq=[254, 1], field="创作过程/奖金", scope="basic_fact", claims=["创作过程/奖金"]),
            dict(sq=[254, 2], field="创作过程/图像", scope="basic_fact", claims=["创作过程/图像"]),
            dict(sq=[254, 4], field="创作过程/字体", scope="basic_fact", claims=["创作过程/字体"]),
        ],
    ),
    dict(
        slug="caras-y-caretas", title="《面孔和面具》", name_en="Caras y Caretas",
        type="publication", sub_type="periodical", section="阿根廷",
        summary="记19世纪阿根廷从1801年《商务电讯报》算起有稳定报纸期刊发行量，《民族报》《新闻报》为主要报纸；首份插图期刊《每周公告》1837年又有时尚杂志《时尚》；带插图周刊《面孔和面具》1898年初刊，刊登新闻政治讽刺文学科学文化文章，编辑为何塞·S.阿尔瓦雷茨（1858—1903年）别名Fray Mocho，视觉成分含绘画照片漫画，职员有画家曼努埃尔·马约尔（1865—1929年）和何塞·玛丽亚·曹，曹早先做《国家》日报美术指导后指导政治讽刺杂志《炸弹》，刊载“血腥漫画”。",
        desc_zh="本章记19世纪从1801年的《商务电讯报》（El Telégrafo Mercantil）算起，阿根廷见证了稳定的报纸和期刊发行量，其他拉美国家也是如此。《民族报》（La Nación）和《新闻报》（La Prensa）是布宜诺斯艾利斯最主要报纸，也始于这个时期；该城第一份带插图期刊是《每周公告》（El Diario de Anuncios），1837年又有时尚杂志《时尚》（La Moda）。带插图周刊《面孔和面具》（Caras y Caretas）发行要晚得多，初刊于1898年，刊登新闻、政治讽刺、文学以及科学文化类文章。这本杂志的编辑是何塞·S.阿尔瓦雷茨（José S. Alvarez, 1858—1903年），别名Fray Mocho；杂志视觉成分包括绘画、照片以及漫画，职员包括著名画家曼努埃尔·马约尔（Manuel Mayol, 1865—1929年）和何塞·玛丽亚·曹（José María Cao）。曹早先做过《国家》日报美术指导，后来指导过一份名为《炸弹》（La Bomba）的观点犀利的政治讽刺杂志，它刊载了一系列“血腥漫画”。",
        desc_en="The chapter records that from El Telégrafo Mercantil (1801) Argentina had a steady run of newspapers and periodicals, as did other Latin American countries. La Nación and La Prensa were Buenos Aires's leading papers, also beginning then; the city's first illustrated periodical was El Diario de Anuncios, and in 1837 the fashion magazine La Moda. The illustrated weekly Caras y Caretas appeared later, first published in 1898, carrying news, political satire, literature and scientific and cultural articles. Its editor was José S. Alvarez (1858–1903), known as Fray Mocho; its visual component included painting, photography and cartoons, with staff artists Manuel Mayol (1865–1929) and José María Cao. Cao had earlier been art director of the newspaper El Nacional and later directed the sharp political satire magazine La Bomba, which ran a series of 'bloody cartoons'.",
        fields={
            "题名": [["中文名", "《面孔和面具》"], ["英文名", "Caras y Caretas"]],
            "基本信息": [["创刊", "1898年"], ["地点", "布宜诺斯艾利斯"], ["性质", "带插图周刊"]],
            "创作过程": [["内容", "新闻政治讽刺文学科学文化文章"], ["编辑", "何塞·S.阿尔瓦雷茨别名Fray Mocho"], ["视觉", "绘画照片漫画，画家马约尔与曹"], ["曹", "指导《炸弹》刊载血腥漫画"]],
            "评价与研究": [["定位", "阿根廷现代大众画报的代表"]],
        },
        relations=[["（本章未记可与既有知识元相接的直陈关系）", "—", "S1：本章未以登记谓词直陈其与既有知识元的关系，不造边（H6）"]],
        quotes=[
            dict(sq=[269, 0], field="题名/中文名", scope="basic_fact", claims=["题名/中文名", "题名/英文名", "基本信息/创刊", "基本信息/性质", "评价与研究/定位"]),
            dict(sq=[269, 1], field="创作过程/内容", scope="basic_fact", claims=["创作过程/内容"]),
            dict(sq=[269, 2], field="创作过程/编辑", scope="basic_fact", claims=["创作过程/编辑", "基本信息/地点"]),
            dict(sq=[269, 3], field="创作过程/视觉", scope="basic_fact", claims=["创作过程/视觉"]),
            dict(sq=[269, 5], field="创作过程/曹", scope="basic_fact", claims=["创作过程/曹"]),
        ],
    ),
    dict(
        slug="cuban-cigar-labels", title="古巴雪茄商标", name_en="Cuban cigar labels",
        type="term", sub_type="craft_terminology", section="古巴",
        summary="记古巴直到1902年才获主权，经历漫长西班牙统治和短暂美国统治；西班牙占领时期蔗糖为主要出口商品，雪茄是最成功工业产品，雪茄商标设计登峰造极，平版印刷商标使用11种色彩每种需单独巴伐利亚石灰石，贴在雪松木盒成为标准包装；1830年H.阿普曼金融公司开始封存雪茄于雪松木盒运伦敦，雷蒙·阿隆尼1837年创雪茄品牌用多彩商标；画家搜尽西方美术史用弗兰斯·哈尔斯华托提埃坡罗等图像，品牌有宾虚罗密欧与朱丽叶；早期条带用金叶因成本过高未持续。",
        desc_zh="本章记古巴直到1902年才获得主权，经历了漫长的西班牙统治和短暂的美国统治。在西班牙占领时期蔗糖一直是主要出口商品，雪茄是古巴最成功的工业产品，雪茄商标设计登峰造极；在古巴这些平版印刷商标使用11种色彩，每一种都需要准备单独一块巴伐利亚石灰石；商标贴在雪松木盒子上，这种盒子成为古巴雪茄标准包装。一开始雪茄按捆出售，1830年H.阿普曼的金融公司开始将雪茄封存在雪松木盒里运到伦敦，全面投入雪茄生意后继续使用这种包装，他们将公司徽标印在盒子上，西班牙移民雷蒙·阿隆尼（Ramon Allones）在1837年始创的雪茄品牌上使用多彩商标，其他制造商如法炮制品牌数量增加。画家搜尽西方美术史获取图像转化为平版商标，弗兰斯·哈尔斯、华托、提埃坡罗等成为图像来源；品牌名称有历史人物宾虚和莎剧角色罗密欧与朱丽叶；从西方艺术经典取形象不为雪茄商独有，啤酒成药生产商也这么做。每支雪茄包着细小条带设计衍生于盒上商标，早期条带用金叶因成本过高未持续。",
        desc_en="The chapter records that Cuba gained sovereignty only in 1902 after long Spanish and brief American rule. Under Spain, sugar was the main export and cigars Cuba's most successful industrial product, with cigar-label design reaching its apex; these lithographic labels used eleven colours, each requiring a separate Bavarian limestone, and were pasted on cedar boxes that became standard packaging. Initially cigars were sold in bundles, but in 1830 the banking house of H. Upmann began sealing them in cedar boxes for shipment to London, printing its logo on the box, while the Spanish immigrant Ramon Allones used colourful labels on his brand founded in 1837, a practice others followed. Artists scoured Western art history for images to convert into lithographic labels—Frans Hals, Watteau and Tiepolo among them—with brand names such as Ben Hur and Romeo and Juliet; this borrowing was not unique to cigars, as brewers and patent-medicine makers did the same. Each cigar bore a small band derived from the box label; early bands used gold leaf, which did not last owing to cost.",
        fields={
            "题名": [["中文名", "古巴雪茄商标"], ["英文名", "Cuban cigar labels"]],
            "基本信息": [["背景", "西班牙占领时期雪茄为最成功工业产品"], ["工艺", "平版印刷11色，每色单独石灰石"], ["包装", "雪松木盒与细小条带"]],
            "创作过程": [["商标", "公司徽标与多彩商标，雷蒙阿隆尼1837年启用"], ["图像", "取自哈尔斯华托提埃坡罗等西方艺术经典"], ["品牌名", "宾虚与罗密欧朱丽叶等历史文学人物"], ["条带", "衍生于盒上商标，早期金叶后放弃"]],
            "评价与研究": [["定位", "平版彩色印刷与西方经典图像结合的商业艺术高峰"]],
        },
        relations=[["（本章未记可与既有知识元相接的直陈关系）", "—", "S1：本章未以登记谓词直陈其与既有知识元的关系，不造边（H6）"]],
        quotes=[
            dict(sq=[273, 1], field="题名/中文名", scope="basic_fact", claims=["题名/中文名", "题名/英文名", "基本信息/背景", "评价与研究/定位"]),
            dict(sq=[273, 3], field="基本信息/工艺", scope="basic_fact", claims=["基本信息/工艺"]),
            dict(sq=[273, 4], field="基本信息/包装", scope="basic_fact", claims=["基本信息/包装"]),
            dict(sq=[273, 7], field="创作过程/商标", scope="basic_fact", claims=["创作过程/商标"]),
            dict(sq=[275, 1], field="创作过程/图像", scope="basic_fact", claims=["创作过程/图像"]),
            dict(sq=[275, 2], field="创作过程/品牌名", scope="basic_fact", claims=["创作过程/品牌名"]),
            dict(sq=[275, 7], field="创作过程/条带", scope="basic_fact", claims=["创作过程/条带"]),
        ],
    ),
]
