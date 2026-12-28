# -*- coding: utf-8 -*-
"""生成《阶段性进展汇报》PPT 中学生版v7（2026-12-27，8分钟，14页，16:9）。
v7新增：M15双阈值再试入方案（F组）、方案B页改"升级M15"、问题①④改双阈值裁决。"""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

BG = RGBColor(0xFB, 0xFD, 0xFB)
CARD = RGBColor(0xEE, 0xF5, 0xF0)
ACCENT = RGBColor(0x5B, 0x9E, 0x8F)
ACCENT_DEEP = RGBColor(0x3E, 0x7D, 0x70)
TEXT = RGBColor(0x3A, 0x4E, 0x47)
GRAY = RGBColor(0x8A, 0x9B, 0x95)
CORAL = RGBColor(0xE0, 0x9B, 0x76)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

OUT = r"E:\deepfake\研究文档\20261227_阶段性进展汇报.pptx"
prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


def add_slide():
    s = prs.slides.add_slide(BLANK)
    bg = s.shapes.add_shape(1, 0, 0, prs.slide_width, prs.slide_height)
    bg.fill.solid()
    bg.fill.fore_color.rgb = BG
    bg.line.fill.background()
    bg.shadow.inherit = False
    return s


def tb(s, x, y, w, h, text, size=18, bold=False, color=TEXT,
       align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, font='微软雅黑'):
    box = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    lines = text.split('\n')
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run(); r.text = ln
        r.font.size = Pt(size); r.font.bold = bold
        r.font.color.rgb = color; r.font.name = font
    return box


def card(s, x, y, w, h, fill=CARD):
    c = s.shapes.add_shape(1, Inches(x), Inches(y), Inches(w), Inches(h))
    c.fill.solid(); c.fill.fore_color.rgb = fill
    c.line.fill.background(); c.shadow.inherit = False
    return c


def header(s, title, page):
    tb(s, 0.6, 0.32, 10.5, 0.75, title, 26, True, ACCENT_DEEP)
    tb(s, 12.1, 0.42, 0.9, 0.5, str(page), 13, False, GRAY, PP_ALIGN.RIGHT)


def table(s, x, y, col_widths, rows, size=12, header_bold=True):
    """原生PPT表格：行高随文字自动扩展，不重叠。"""
    nrows, ncols = len(rows), len(col_widths)
    total_w = sum(col_widths)
    shp = s.shapes.add_table(nrows, ncols, Inches(x), Inches(y),
                             Inches(total_w), Inches(0.4 * nrows))
    tbl = shp.table
    tbl.first_row = False
    tbl.horz_banding = False
    for j, w in enumerate(col_widths):
        tbl.columns[j].width = Inches(w)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = tbl.cell(i, j)
            cell.margin_left = Inches(0.08)
            cell.margin_right = Inches(0.08)
            cell.margin_top = Inches(0.04)
            cell.margin_bottom = Inches(0.04)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            if i == 0:
                cell.fill.fore_color.rgb = ACCENT_DEEP
            else:
                cell.fill.fore_color.rgb = WHITE if i % 2 else CARD
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT
            r = p.add_run(); r.text = str(val)
            r.font.size = Pt(size)
            r.font.bold = header_bold and i == 0
            r.font.color.rgb = WHITE if i == 0 else TEXT
            r.font.name = '微软雅黑'
    return shp


# ===== 1 封面 =====
s = add_slide()
card(s, 0, 0, 13.333, 7.5, ACCENT_DEEP)
tb(s, 0.8, 2.2, 11.7, 1.2, "阶段性进展汇报", 46, True, WHITE, PP_ALIGN.CENTER)
tb(s, 0.8, 3.6, 11.7, 0.7, "这个月，我把老师说的事情都试了一遍", 24, False, RGBColor(0xD5, 0xE8, 0xE2), PP_ALIGN.CENTER)
tb(s, 0.8, 5.5, 11.7, 0.6, "汇报人：欧阳润谦 ｜ 2026年12月27日 ｜ 约8分钟", 15, False, RGBColor(0xB8, 0xD0, 0xC8), PP_ALIGN.CENTER)

# ===== 2 提纲 =====
s = add_slide()
header(s, "今天讲什么", 2)
items = [
    "① 老师的两条建议，我做了什么",
    "② 搜集数据的情况：亚洲脸难找，西方脸过剩",
    "③ 我的一个思考：什么对模型效果影响最大？",
    "④ 训练池调整已执行：昨晚的入池与重训结果",
    "⑤ 下一步的实验设计 和 想请教的问题",
]
y = 1.55
for it in items:
    card(s, 0.9, y, 11.5, 0.85)
    tb(s, 1.2, y + 0.15, 10.9, 0.6, it, 19, False, TEXT)
    y += 1.02

# ===== 3 骨干对比（原生表格） =====
s = add_slide()
header(s, "建议①「换骨干」：试过的四种主干", 3)
table(s, 0.6, 1.3, [1.8, 4.3, 2.6, 3.4], [
    ["主干", "特点", "三卷成绩", "基本判断"],
    ["B0（现在用的）", "小巧高效的老网络，训练快、稳定", "75.0/83.9/98.0", "作为对照基准"],
    ["Xception", "经典深度网络，善于抓纹理细节", "72.5/84.5/98.0", "考卷2略好，可配合使用"],
    ["ConvNeXt-T", "2022年新设计，像\"现代化老网络\"", "73.8/77.6/95.0", "整体不如B0配置"],
    ["DINOv2-S", "2023年自监督视觉大模型，参数多", "50.0/70.7/40.0", "训练设置问题崩盘，待复测"],
], size=12.5)
tb(s, 0.8, 5.5, 11.7, 1.2,
   "顺带发现一条\"崩盘指纹\"：验证正确率≈伪造占比 = 模型已崩盘（开局就只会说\"假的\"），\n"
   "以后看到这种情况可以提前止损。", 14, False, CORAL)

# ===== 4 数据来源（原生表格） =====
s = add_slide()
header(s, "建议②「数据调整」：新拿到的数据集（来源）", 4)
table(s, 0.6, 1.3, [2.4, 3.2, 1.6, 4.9], [
    ["数据集", "发布机构", "拿到时间", "获取方式"],
    ["CHN-DF（中文基准）", "浙江大学等（2026年）", "12月26日", "百度网盘分享（多次尝试后成功）"],
    ["DeeperForensics-1.0", "南洋理工+商汤（2020年）", "12月23日", "OpenDataLab平台直链"],
    ["ForgeryNet", "中科院自动化所等（2021年）", "11月底~12月初", "OpenDataLab平台直链"],
    ["CMLR（中文唇读）", "中科院自动化所", "12月26日", "百度网盘分享（官网链接）"],
], size=12.5)
tb(s, 0.8, 6.35, 11.7, 0.7,
   "规律：西方样本多、高清、好拿；中文样本少、低清、难拿。", 15, False, CORAL)

# ===== 5 真伪构成与伪造技术（原生表格） =====
s = add_slide()
header(s, "新数据集的真伪构成与伪造技术", 5)
table(s, 0.6, 1.25, [1.9, 1.0, 2.7, 1.4, 5.1], [
    ["数据集", "人种", "真/伪到手", "清晰度", "伪造技术特性"],
    ["CHN-DF", "中文", "全量42.6万；抽真2000/伪1999", "224裁剪",
     "6方法分层：fomm/fsgan/simswap换脸重演、tts/faudio音频篡改；带篡改时间段标注"],
    ["DF-1.0", "西方", "真2000 + 伪2000", "1080p/720p", "DF-VAE多对多换脸 + 7类扰动×5档强度"],
    ["ForgeryNet", "西方", "真3500 + 伪13994", "720p为主", "8种伪造方法（多种换脸+表情重演）"],
    ["CMLR", "中文", "真实10.2万", "480×360", "无伪造（纯真实素材）"],
], size=12)
tb(s, 0.8, 6.55, 11.7, 0.6, "每一批都核对了官方标签，或我自己看过确认。", 13, False, GRAY)

# ===== 6 家底格局 =====
s = add_slide()
header(s, "现在的家底：中文缺，西方剩", 6)
card(s, 0.6, 1.4, 5.9, 4.9)
tb(s, 0.9, 1.6, 5.3, 0.6, "中文（最缺）", 18, True, CORAL)
tb(s, 0.9, 2.35, 5.3, 3.6,
   "真实：训练池已剔除（低质）\n"
   "　+ CHN-DF备选（试入已退，低清）\n\n"
   "伪造：自建101条（480p）\n"
   "　+ CHN-DF备选（试入已退）\n\n"
   "→ 高清真实为零\n"
   "→ 高清伪造仅49条（自建族）", 16, False, TEXT)
card(s, 6.8, 1.4, 5.9, 4.9)
tb(s, 7.1, 1.6, 5.3, 0.6, "西方（过剩）", 18, True, ACCENT_DEEP)
tb(s, 7.1, 2.35, 5.3, 3.6,
   "真实：约6500条（1080p/720p）\n\n"
   "伪造：约1.9万条（720p为主）\n"
   "　+ 还有4.1万条随时可解\n\n"
   "→ 数量、清晰度都饱和了", 16, False, TEXT)
tb(s, 0.8, 6.5, 11.7, 0.6,
   "结论：模型成绩的上限，卡在中文同场景数据上。", 16, False, CORAL)

# ===== 7 选题3现状 =====
s = add_slide()
header(s, "选题3：昨晚的训练池调整与重训", 7)
card(s, 0.8, 1.4, 5.6, 2.4)
tb(s, 1.0, 1.6, 5.2, 0.5, "历史最佳 M5（含中文真实）", 16, True)
tb(s, 1.0, 2.2, 5.2, 1.5,
   "留出集   75.0%\n考卷2    83.9%\n考卷3    98.0%（全真实放行）", 18, False, TEXT)
card(s, 6.7, 1.4, 6.0, 2.4)
tb(s, 6.9, 1.6, 5.6, 0.5, "新基线 M13完整版（昨晚）", 16, True, ACCENT_DEEP)
tb(s, 6.9, 2.2, 5.6, 1.5,
   "留出集   71.9%\n考卷2    79.9%\n考卷3    92.0%（从8%恢复）", 18, False, TEXT)
table(s, 0.8, 4.0, [2.4, 1.4, 1.4, 1.4, 1.4, 3.4], [
    ["配置", "留出集", "考卷2", "考卷3", "考卷4※", "说明"],
    ["M5（历史最佳）", "75.0", "83.9", "98.0", "60.2", "含299条中文真实"],
    ["M13基线（剔除后）", "62.5", "77.0", "8.0", "52.2", "真实配比失衡→崩盘"],
    ["M13完整版（新基线）", "71.9", "79.9", "92.0", "55.2", "ForgeryNet3500+DF-VAE1000入池"],
    ["M14（+CHN-DF试入）", "70.0", "83.3", "91.0", "87.2", "回退1.9pp→整族退出"],
    ["M15（+CHN-DF再试入）", "70.6", "79.9", "91.0", "85.5", "双阈值通过→保留"],
], size=10.5)
tb(s, 0.8, 6.55, 11.7, 0.85,
   "教训：真实配比失衡会崩盘（模型\"默认说假\"）；配比恢复后，西方人脸也能教会模型认中文真实。\n"
   "※考卷4：M14含泄题128条只作口径示例；M15零重叠：双阈值通过（留出≥70且考卷4≥75），fomm检出10%→94%。", 12, False, CORAL)

# ===== 8 四张考卷 =====
s = add_slide()
header(s, "四张考卷：构成与目的", 8)
table(s, 0.6, 1.5, [2.6, 5.5, 4.0], [
    ["考卷", "构成", "测什么"],
    ["考卷1·留出集160条", "真80（西方影棚）+ 伪80（自建inswapper换脸）", "总成绩主考卷：模型从未见过的样本"],
    ["考卷2·174条", "伪124（7种伪造方法）+ 真50", "多种伪造方法下的检出与错杀"],
    ["考卷3·100条", "全真实（B站手动批次，中文高清）", "\"错杀\"专项：全真实放行卷"],
    ["考卷4·400条（新）", "CHN-DF低清中文：真200 + 伪200（4种视觉方法各50）", "低清压力卷：低清场景的放行与检出"],
], size=12.5)
tb(s, 0.8, 5.9, 11.7, 1.1,
   "四卷全部冻结、不参加训练。考卷4 于 12/27 建立：\"先建卷、后谈入池\"，杜绝泄题。\n"
   "基线（M13完整版）：总分55.2%，真实放行86.0%、伪造检出仅24.5%。", 14.5, False, CORAL)

# ===== 8 影响排序 =====
s = add_slide()
header(s, "我的思考：什么对训练效果影响最大？", 9)
card(s, 0.8, 1.35, 11.7, 1.5, ACCENT_DEEP)
tb(s, 1.1, 1.5, 11.1, 1.2,
   "第1位：伪造技术（假视频是用什么方法做的）\n"
   "模型学的是\"伪影指纹\"，每种方法痕迹不同——证据：考卷1漏掉的22条全是insWapper族，模型对没见过的族会\"失明\"。", 15, False, WHITE)
card(s, 0.8, 3.05, 11.7, 1.3)
tb(s, 1.1, 3.2, 11.1, 1.05,
   "第2位：拍摄场景（影棚、手机实拍、美颜、压缩）\n"
   "M5加入B站300条后涨了3.8个百分点，主要就是拍摄场景的贡献。", 15, False, TEXT)
card(s, 0.8, 4.55, 11.7, 1.45)
tb(s, 1.1, 4.7, 11.1, 1.2,
   "第3位：人种（亚洲脸/西方脸）\n"
   "影响真实存在（训练少的就认得差）；但昨晚实证：训练池里没有任何中文真实，西方人脸补足配比后，考卷3从8%恢复到92%——配比比人种更致命。", 15, False, TEXT)
tb(s, 0.8, 6.25, 11.7, 0.9,
   "六组改造实验（相位谱/双流/频域等）全部没超过M5——外部手段难提升，数据才是关键。\n下一步：把这份排序变成数据结论（见第12页）。", 13.5, False, CORAL)

# ===== 9 混合还是分开 =====
s = add_slide()
header(s, "混合训练？还是分开训练两个模型？", 10)
card(s, 0.8, 1.6, 5.4, 4.3)
tb(s, 1.1, 1.8, 4.8, 0.5, "分开训练的问题", 17, True, CORAL)
tb(s, 1.1, 2.45, 4.8, 3.2,
   "实际检测是盲测，\n"
   "并不知道送来的视频\n"
   "是哪国人脸。\n\n"
   "分开训练就得先加一个\n"
   "\"人种分类器\"，\n"
   "而它自己也会认错，\n"
   "反而添乱。", 16, False, TEXT)
card(s, 6.5, 1.6, 6.2, 4.3)
tb(s, 6.8, 1.8, 5.6, 0.5, "我的做法", 17, True, ACCENT_DEEP)
tb(s, 6.8, 2.45, 5.6, 3.2,
   "① 训练：一个混合模型，\n"
   "　各族各方法配比均衡\n\n"
   "② 考试：考卷按\n"
   "　\"人种×伪造方法\"分层报成绩，\n"
   "　短板一目了然\n\n"
   "③ 分开训练只做研究分析，\n"
   "　不用于实际部署", 16, False, TEXT)
tb(s, 0.8, 6.2, 11.7, 0.7,
   "一句话：一个模型上考场，分层成绩找短板。", 16, False, CORAL)

# ===== 10 训练池调整：已执行 =====
s = add_slide()
header(s, "训练池调整：昨晚已执行，结果如下", 11)
card(s, 0.6, 1.35, 5.9, 4.9)
tb(s, 0.9, 1.55, 5.3, 0.5, "方案A（稳健）已执行", 18, True, ACCENT_DEEP)
tb(s, 0.9, 2.2, 5.3, 3.8,
   "· ForgeryNet真实3500条入池\n"
   "　（场景多元，补真实基数）\n\n"
   "· DF-1.0伪造1000条入池\n"
   "　（三扰动档分层453/452/95）\n\n"
   "· CHN-DF真伪各500试入 → 退出\n"
   "　（留出回退1.9pp，触发止损线）\n\n"
   "· 三卷考试制度不动", 14.5, False, TEXT)
card(s, 6.8, 1.35, 5.9, 4.9)
tb(s, 7.1, 1.55, 5.3, 0.5, "方案B → M15已通过", 18, True, CORAL)
tb(s, 7.1, 2.2, 5.3, 3.8,
   "· M15已跑完：双阈值通过\n"
   "　留出70.6%≥70 且 考卷4 85.5%≥75\n\n"
   "· 三处修正：无泄题、真实权重20%、\n"
   "　原池划分冻结\n\n"
   "· 待老师确认：CHN-DF正式入池\n"
   "　（中文高清重采继续并行）", 14.5, False, TEXT)
tb(s, 0.8, 6.45, 11.7, 0.6,
   "新基线 = M13完整版（7954条池，10族，6:2:2）：留出71.9 / 考卷2 79.9 / 考卷3 92.0。", 14, False, CORAL)

# ===== 11 实验进展（原生表格） =====
s = add_slide()
header(s, "对比实验：三组已落地，还有两笔欠账", 12)
tb(s, 0.8, 1.35, 11.7, 0.6,
   "其他设置与M5完全一致，成绩全部进台账：", 16, False, TEXT)
table(s, 0.6, 2.0, [1.8, 5.2, 5.1], [
    ["组", "训练数据", "状态与结果"],
    ["A组（基线）", "剔除低质样本后的重训基线", "已完成（M13基线）62.5/77.0/8.0：暴露真实配比问题"],
    ["B组", "A + CHN-DF真伪各500试入", "已完成（M14）留出回退1.9pp → 整族退出"],
    ["C组", "A + ForgeryNet3500 + DF-1.0·1000", "已完成（M13完整版）71.9/79.9/92.0：新基线"],
    ["D组（待做）", "新基线 + 真实侧强化（来源/权重待定）", "追M5真实侧缺口（留出真实70.0 vs 77.5）"],
    ["E组（待做）", "DINOv2-S 加warmup复测", "补完\"换骨干\"结论"],
    ["F组", "M15：CHN-DF 500+500再入池（真实权重锁20%，考卷4零重叠）", "已完成 70.6/79.9/91.0/85.5：双阈值通过 → 保留"],
], size=11.5)
tb(s, 0.8, 5.9, 11.7, 1.1,
   "已完成：定量回答了\"真实配比失衡会崩盘、低清入池对低清场景是特效药（考卷4 +30pp）\"；\n"
   "M15证明可以\"两全\"——双阈值通过。待做：真实侧缺口怎么补、换骨干结论补完。", 13.5, False, CORAL)

# ===== 12 请教老师 =====
s = add_slide()
header(s, "想请老师把关的问题", 13)
qs = [
    "① M15双阈值通过（留出70.6/考卷4 85.5）：确认CHN-DF正式入池、以M15为新基线？",
    "② 西方样本过剩了：是否同意封顶不再搜集，集中精力攻中文线？",
    "③ 新基线真实侧仍差M5约3~7个百分点：先追真实侧，还是先补DINOv2复测、把骨干定下来？",
    "④ 考卷4已纳入双阈值机制（M15由此通过）：确认纳入正式制度、作第二主考卷？",
    "⑤ DINOv2复测若无起色，是否改试\"人脸领域预训练\"的网络？",
]
y = 1.5
for q in qs:
    card(s, 0.8, y, 11.7, 0.92)
    tb(s, 1.1, y + 0.15, 11.1, 0.65, q, 15.5, False, TEXT)
    y += 1.06

# ===== 13 结束 =====
s = add_slide()
card(s, 0, 0, 13.333, 7.5, ACCENT_DEEP)
tb(s, 0.8, 2.9, 11.7, 1.2, "请老师们批评指正", 42, True, WHITE, PP_ALIGN.CENTER)
tb(s, 0.8, 4.3, 11.7, 0.6, "谢谢大家！", 24, False, RGBColor(0xD5, 0xE8, 0xE2), PP_ALIGN.CENTER)

prs.save(OUT)
print("已生成:", OUT)
