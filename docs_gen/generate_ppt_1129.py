# -*- coding: utf-8 -*-
"""生成《工作进展情况汇报》PPT（20分钟，清新雅致风格，12页，16:9）。"""
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

# 清新雅致配色：米白底 + 青绿主色 + 柔橙点缀
BG = RGBColor(0xFB, 0xFD, 0xFB)
CARD = RGBColor(0xEE, 0xF5, 0xF0)
ACCENT = RGBColor(0x5B, 0x9E, 0x8F)
ACCENT_DEEP = RGBColor(0x3E, 0x7D, 0x70)
TEXT = RGBColor(0x3A, 0x4E, 0x47)
GRAY = RGBColor(0x8A, 0x9B, 0x95)
CORAL = RGBColor(0xE0, 0x9B, 0x76)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

OUT = r"E:\deepfake\研究文档\20261129_工作进展汇报_v3.pptx"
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
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color
    r.font.name = font
    return box


def card(s, x, y, w, h, fill=CARD):
    c = s.shapes.add_shape(1, Inches(x), Inches(y), Inches(w), Inches(h))
    c.fill.solid()
    c.fill.fore_color.rgb = fill
    c.line.fill.background()
    c.shadow.inherit = False
    return c


def dot(s, x, y, d, color):
    c = s.shapes.add_shape(9, Inches(x), Inches(y), Inches(d), Inches(d))
    c.fill.solid()
    c.fill.fore_color.rgb = color
    c.line.fill.background()
    c.shadow.inherit = False
    return c


def title(s, text, page):
    tb(s, 0.8, 0.45, 9, 0.9, text, 30, True, ACCENT_DEEP)
    tb(s, 0.82, 1.05, 4, 0.4, page, 12, False, GRAY)


# ---------- 1 封面 ----------
s = add_slide()
dot(s, 1.1, 1.3, 0.55, ACCENT)
dot(s, 11.6, 1.05, 0.35, RGBColor(0xC9, 0xDF, 0xD4))
dot(s, 12.2, 1.6, 0.18, CORAL)
dot(s, 0.85, 6.3, 0.28, RGBColor(0xC9, 0xDF, 0xD4))
tb(s, 0, 2.35, 13.333, 1.0, '工作进展情况汇报', 44, True, ACCENT_DEEP, PP_ALIGN.CENTER)
tb(s, 0, 3.45, 13.333, 0.6, '自训练模型进行深度伪造检测 · 课题三', 20, False, GRAY, PP_ALIGN.CENTER)
tb(s, 0, 5.55, 13.333, 0.5, '汇报人：欧阳润谦    2026年11月29日', 15, False, GRAY, PP_ALIGN.CENTER)

# ---------- 2 衔接 ----------
s = add_slide()
title(s, '从课题二到课题三', '01 · 衔接')
card(s, 1.0, 1.8, 5.3, 4.2)
tb(s, 1.4, 2.1, 4.6, 0.5, '课题二 · 大模型检测系统', 19, True, ACCENT_DEEP)
tb(s, 1.4, 2.7, 4.6, 2.9, '提示词工程五轮迭代\n留出集正确率 67.5%\n\n发现：通用大模型没有专门\n学过换脸检测，靠提示词\n很难再提升', 16, False, TEXT)
card(s, 7.0, 1.8, 5.3, 4.2)
tb(s, 7.4, 2.1, 4.6, 0.5, '课题三 · 自训练小模型', 19, True, ACCENT_DEEP)
tb(s, 7.4, 2.7, 4.6, 2.9, '自己训练一个专门检测\n换脸的小模型\n\n本月主线：数据建设 →\n模型训练 → 消融实验', 16, False, TEXT)
tb(s, 4.9, 6.3, 3.6, 0.6, '专用小模型的上限更高', 16, True, CORAL, PP_ALIGN.CENTER)

# ---------- 3 本月主线 ----------
s = add_slide()
title(s, '本月做了三件大事', '02 · 总览')
steps = [('数据建设', 'B站批量采集 402 条中文真实\n训练池 3455 → 3755 条\n三张冻结考卷'),
         ('模型训练', 'M2 基线 71.2%\n超过课题二基线 67.5%\n（人脸裁剪是关键）'),
         ('消融实验', '11 组对照实验\nM5 冠军：75.0% / 83.9% / 98.0%\n错杀真实下降 60%')]
for i, (h, b) in enumerate(steps):
    x = 0.9 + i * 4.05
    card(s, x, 2.0, 3.6, 3.9)
    tb(s, x + 0.3, 2.3, 3.0, 0.5, h, 19, True, ACCENT_DEEP)
    tb(s, x + 0.3, 3.0, 3.1, 2.7, b, 14.5, False, TEXT)
    if i < 2:
        tb(s, x + 3.5, 3.5, 0.7, 0.6, '→', 22, False, ACCENT)

# ---------- 4 数据建设 ----------
s = add_slide()
title(s, '数据建设：B站批量采集流水线', '03 · 数据')
flow = ['自动搜索\n28个关键词', '自动下载\n三路并行', '四道质检\n分辨率/时长\n检脸/标题', '去重入库\n402条']
for i, f in enumerate(flow):
    x = 0.9 + i * 3.0
    card(s, x, 2.0, 2.5, 1.9)
    tb(s, x + 0.15, 2.35, 2.2, 1.4, f, 14, False, TEXT, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    if i < 3:
        tb(s, x + 2.45, 2.7, 0.7, 0.6, '→', 20, False, ACCENT)
tb(s, 0.9, 4.4, 11.5, 0.5, '成果：402 条中文短视频真人入库（300 训练 + 100 第三考卷 + 2 剔除）', 16, True, TEXT)
tb(s, 0.9, 5.1, 11.5, 0.5, '训练池 3455 → 3755 条，真实侧从 20 条中文样本补到 300 条', 15, False, GRAY)

# ---------- 5 样本构成 ----------
s = add_slide()
title(s, '训练池构成：两个真实域 × 四个伪造流派', '03 · 数据')
rows = [
    ['真伪', '流派 / 来源', '家族', '数量', '特点'],
    ['真实', '中文短视频域', '真实(中文)', '300', 'B站采集：手机拍摄、自然场景'],
    ['真实', '外国影棚域', '真实', '970', '公开数据集：影棚、打光规范'],
    ['伪造', '第一代换脸', 'Deepfakes等3族', '676', '自编码器，伪影明显'],
    ['伪造', '第二代换脸', 'FaceShifter等2族', '1200', 'GAN/VAE，高保真'],
    ['伪造', '表情重演', 'Face2Face等2族', '632', '不换脸，改表情口型'],
    ['伪造', '自建', 'inswapper', '101', '本地流水线，与中文真实同域'],
]
shape = s.shapes.add_table(len(rows), 5, Inches(0.9), Inches(1.9), Inches(11.5), Inches(4.6))
tbl = shape.table
for j, w in enumerate([1.1, 2.3, 2.6, 1.4, 4.1]):
    tbl.columns[j].width = Inches(w)
for i, row in enumerate(rows):
    for j, val in enumerate(row):
        c = tbl.cell(i, j)
        c.text = val
        c.vertical_anchor = MSO_ANCHOR.MIDDLE
        for p in c.text_frame.paragraphs:
            p.alignment = PP_ALIGN.CENTER if j < 4 else PP_ALIGN.LEFT
            for r in p.runs:
                r.font.size = Pt(12.5)
                r.font.name = '微软雅黑'
                r.font.bold = (i == 0)
                r.font.color.rgb = WHITE if i == 0 else TEXT
        if i == 0:
            c.fill.solid(); c.fill.fore_color.rgb = ACCENT
        elif row[0] == '真实':
            c.fill.solid(); c.fill.fore_color.rgb = RGBColor(0xE4, 0xF2, 0xEB)
        else:
            c.fill.solid(); c.fill.fore_color.rgb = WHITE
tb(s, 0.9, 6.55, 11.5, 0.5, '设计思路：真实覆盖两个世界，伪造覆盖技术演进全谱，每族平等抽样', 14, True, CORAL)

# ---------- 6 三张考卷 ----------
s = add_slide()
title(s, '三张冻结考卷：构成与理由', '03 · 数据')
exams = [('考卷1 · 160条', '自建换脸80 + 中文真实80\n\n考"自己人"：同域的\n换脸和真人分不分得开'),
         ('考卷2 · 174条', '外部8家族伪造124 + 真实50\n\n考"外人"：对其他\n造假技术认不认得'),
         ('考卷3 · 100条', '纯中文真实100（新冻结）\n\n考"新人"：补了中文数据后\n会不会拿同源内容充数')]
for i, (h, b) in enumerate(exams):
    x = 0.9 + i * 4.05
    card(s, x, 2.0, 3.6, 3.6)
    tb(s, x + 0.3, 2.25, 3.0, 0.5, h, 16.5, True, ACCENT_DEEP)
    tb(s, x + 0.3, 2.85, 3.1, 2.5, b, 13.5, False, TEXT)
tb(s, 0.9, 5.95, 11.5, 0.6, '三卷全部冻结、永不进训练 —— 所有模型用同样的新题打分', 15, True, CORAL)

# ---------- 6 训练故事 ----------
s = add_slide()
title(s, '训练第一课：50% 的教训', '04 · 训练')
card(s, 1.0, 1.9, 5.4, 2.0)
tb(s, 1.3, 2.1, 4.8, 0.5, '第一版 · 整帧输入', 17, True, GRAY)
tb(s, 1.3, 2.6, 4.8, 1.2, '验证成绩看着不错\n考卷上 160 题全答"伪造"\n正确率只有 50%', 14.5, False, TEXT)
card(s, 6.9, 1.9, 5.4, 2.0)
tb(s, 7.2, 2.1, 4.8, 0.5, '排查发现', 17, True, GRAY)
tb(s, 7.2, 2.6, 4.8, 1.2, '模型在"认背景"\n而不是"认脸"', 14.5, False, TEXT)
card(s, 1.0, 4.2, 11.3, 1.9)
tb(s, 1.3, 4.4, 10.7, 0.5, '整改：输入改成人脸+颈部裁剪 → 正确率 50% → 71.2%', 17, True, ACCENT_DEEP)
tb(s, 1.3, 4.95, 10.7, 1.0, '超过了课题二大模型系统的 67.5% —— 输入怎么处理，比模型本身还重要', 15, False, TEXT)

# ---------- 7 实验全景 ----------
s = add_slide()
title(s, '11 组对照实验：只改一个变量', '04 · 训练')
rows = [
    ['实验', '唯一变量', '考卷1', '结论'],
    ['M2 基线', '—', '71.2%', '起点'],
    ['M3 只训输出层', '冻结特征层', '50.0%', '✗ 全解冻必须'],
    ['M4 相位谱(旧数据)', '+相位谱通道', '68.8%', '✗'],
    ['M5 中文真实扩充', '+300条B站真实', '75.0%', '✅ 冠军'],
    ['M6 相位谱(新数据)', '+相位谱通道', '74.4%', '✗'],
    ['M7 双流', '整脸+局部放大', '69.4%', '✗'],
    ['M8 幅度谱', '+幅度谱通道', '69.4%', '✗'],
    ['M9 权重调参', '中文真实权重×0.5', '68.8%', '✗'],
    ['M10 分辨率增广', '随机降采样50%', '75.0%', '△ 打平'],
    ['M11 剧集清洗', '剔除剧集119条', '66.9%', '✗ 已回滚'],
    ['集成（3模型）', '投票×4规则', '75.6%', '无增益'],
]
shape = s.shapes.add_table(len(rows), 4, Inches(0.9), Inches(1.55), Inches(11.5), Inches(5.5))
tbl = shape.table
for j, w in enumerate([2.6, 2.9, 2.0, 4.0]):
    tbl.columns[j].width = Inches(w)
for i, row in enumerate(rows):
    for j, val in enumerate(row):
        c = tbl.cell(i, j)
        c.text = val
        c.vertical_anchor = MSO_ANCHOR.MIDDLE
        for p in c.text_frame.paragraphs:
            p.alignment = PP_ALIGN.CENTER if j < 3 else PP_ALIGN.LEFT
            for r in p.runs:
                r.font.size = Pt(11)
                r.font.name = '微软雅黑'
                r.font.bold = (i == 0)
                r.font.color.rgb = WHITE if i == 0 else TEXT
        if i == 0:
            c.fill.solid(); c.fill.fore_color.rgb = ACCENT
        elif i == 4:
            c.fill.solid(); c.fill.fore_color.rgb = RGBColor(0xE4, 0xF2, 0xEB)
        else:
            c.fill.solid(); c.fill.fore_color.rgb = WHITE

# ---------- 8 核心成绩 ----------
s = add_slide()
title(s, '核心成绩', '05 · 成绩')
nums = [('75.0%', '考卷1\n(超基线+3.8pp)'), ('83.9%', '考卷2\n(外部域)'),
        ('98.0%', '考卷3\n(中文真实放行)'), ('-60%', '错杀真实\n45→18条')]
for i, (n, d) in enumerate(nums):
    x = 0.9 + i * 3.05
    card(s, x, 2.0, 2.7, 3.5)
    tb(s, x + 0.1, 2.5, 2.5, 1.0, n, 34, True, ACCENT_DEEP, PP_ALIGN.CENTER)
    tb(s, x + 0.1, 3.7, 2.5, 1.4, d, 13.5, False, TEXT, PP_ALIGN.CENTER)
tb(s, 0.9, 5.9, 11.5, 0.6, '最大胜利：补对数据，比改模型结构更管用', 16, True, CORAL, PP_ALIGN.CENTER)

# ---------- 9 发现一 ----------
s = add_slide()
title(s, '发现一：数据域补齐 > 算法改造', '06 · 发现')
card(s, 1.0, 1.9, 11.3, 2.0)
tb(s, 1.4, 2.15, 10.5, 0.5, '问题：训练数据里中文短视频真人只有 20 条', 17, True, TEXT)
tb(s, 1.4, 2.7, 10.5, 1.0, '模型几乎没见过考场上的中文真人 → 错杀真实 45/80 条', 15, False, GRAY)
card(s, 1.0, 4.2, 11.3, 2.0)
tb(s, 1.4, 4.45, 10.5, 0.5, '解法：B站采集 300 条中文真实 → 错杀降至 18 条（-60%）', 17, True, ACCENT_DEEP)
tb(s, 1.4, 5.0, 10.5, 1.0, '而频域、双流、集成等 9 种算法改造全部无效 —— 数据对了，事半功倍', 15, False, GRAY)

# ---------- 10 发现二 ----------
s = add_slide()
title(s, '发现二：新痛点——换脸漏检', '06 · 发现')
card(s, 1.0, 1.9, 11.3, 2.2)
tb(s, 1.4, 2.15, 10.5, 0.5, '自建换脸视频漏检：1 条 → 22 条', 17, True, TEXT)
tb(s, 1.4, 2.7, 10.5, 1.3, '原因：这种换脸就是用中文真人视频做的，和真的"长得一样"\n11 条漏检中模型 5 帧全票判真 —— 完全分不开', 15, False, GRAY)
card(s, 1.0, 4.4, 11.3, 2.0)
tb(s, 1.4, 4.6, 10.5, 0.5, '已试过的办法：频域×3、双流、集成、增广、权重、清洗 —— 全部无效', 17, True, ACCENT_DEEP)
tb(s, 1.4, 5.15, 10.5, 1.0, '结论：现有架构能力到顶，需要"换脸伪影"级别的判别能力', 15, False, GRAY)

# ---------- 11 下一步 ----------
s = add_slide()
title(s, '下一步计划', '07 · 计划')
plans = [('同源真伪对', '用真实视频做换脸素材，训练时\n同一段视频既有真人版又有换脸版'),
         ('换骨干网络', '更强的特征学习能力\n需与老师讨论轻量化的取舍'),
         ('口径确认', '考卷1 的 85% 目标确认\n当前 75.0%，差距集中在换脸漏检')]
for i, (h, b) in enumerate(plans):
    x = 0.9 + i * 4.05
    card(s, x, 2.0, 3.6, 3.6)
    tb(s, x + 0.3, 2.3, 3.0, 0.5, h, 18, True, ACCENT_DEEP)
    tb(s, x + 0.3, 3.0, 3.1, 2.4, b, 14, False, TEXT)

# ---------- 12 结束 ----------
s = add_slide()
dot(s, 1.5, 1.2, 0.4, ACCENT)
dot(s, 11.2, 1.6, 0.3, RGBColor(0xC9, 0xDF, 0xD4))
dot(s, 12.0, 2.3, 0.16, CORAL)
tb(s, 0, 2.9, 13.333, 1.0, '谢谢聆听', 40, True, ACCENT_DEEP, PP_ALIGN.CENTER)
tb(s, 0, 4.0, 13.333, 0.6, '请老师们批评指正', 18, False, GRAY, PP_ALIGN.CENTER)

# ---------- 13 备注1：样本集存放与构成 ----------
s = add_slide()
title(s, '备注 · 样本集存放位置与构成', '备查')
rows = [
    ['分类', '存放位置', '数量', '特点'],
    ['真实·中文短视频域', 'videos\\（1-100手动 + 282-683自动）', '训练300+考卷3·100+考卷1·80', '手机拍摄、自然场景、美颜滤镜'],
    ['真实·外国影棚域', '外部评测集100\\real\\', '1000（训练950+考卷2·50）', '西式影棚、多机位、打光规范'],
    ['伪造·第一代换脸', '外部评测集100\\fake\\', 'Deepfakes226/FaceSwap225/DFD225', '自编码器，伪影明显'],
    ['伪造·第二代换脸', '同上', 'FaceShifter1000/DF-VAE200', 'GAN/VAE，高保真'],
    ['伪造·表情重演', '同上', 'Face2Face324/NeuralTextures308', '不换脸只改表情口型'],
    ['伪造·自建inswapper', 'videos\\F101-F200 + _self160拷贝', '训练101+考卷1·80', '本地流水线，480p为主'],
]
shape = s.shapes.add_table(len(rows), 4, Inches(0.7), Inches(1.7), Inches(11.9), Inches(4.9))
tbl = shape.table
for j, w in enumerate([2.5, 3.5, 3.3, 2.6]):
    tbl.columns[j].width = Inches(w)
for i, row in enumerate(rows):
    for j, val in enumerate(row):
        c = tbl.cell(i, j)
        c.text = val
        c.vertical_anchor = MSO_ANCHOR.MIDDLE
        for p in c.text_frame.paragraphs:
            p.alignment = PP_ALIGN.CENTER
            for r in p.runs:
                r.font.size = Pt(11.5)
                r.font.name = '微软雅黑'
                r.font.bold = (i == 0)
                r.font.color.rgb = WHITE if i == 0 else TEXT
        if i == 0:
            c.fill.solid(); c.fill.fore_color.rgb = ACCENT
        elif row[0].startswith('真实'):
            c.fill.solid(); c.fill.fore_color.rgb = RGBColor(0xE4, 0xF2, 0xEB)
        else:
            c.fill.solid(); c.fill.fore_color.rgb = WHITE

# ---------- 14 备注2：考卷位置与账本 ----------
s = add_slide()
title(s, '备注 · 考卷实体位置与账本', '备查')
rows = [
    ['考卷', '实体位置'],
    ['考卷1（160）', '_self160\\（独立拷贝目录，与训练隔离）'],
    ['考卷2（174）', '外部评测集100\\{fake,real} 中按清单指定'],
    ['考卷3（100）', 'videos\\ 中按清单指定'],
]
shape = s.shapes.add_table(len(rows), 2, Inches(2.2), Inches(1.9), Inches(8.9), Inches(2.4))
tbl = shape.table
for j, w in enumerate([2.5, 6.4]):
    tbl.columns[j].width = Inches(w)
for i, row in enumerate(rows):
    for j, val in enumerate(row):
        c = tbl.cell(i, j)
        c.text = val
        c.vertical_anchor = MSO_ANCHOR.MIDDLE
        for p in c.text_frame.paragraphs:
            p.alignment = PP_ALIGN.CENTER
            for r in p.runs:
                r.font.size = Pt(12.5)
                r.font.name = '微软雅黑'
                r.font.bold = (i == 0)
                r.font.color.rgb = WHITE if i == 0 else TEXT
        if i == 0:
            c.fill.solid(); c.fill.fore_color.rgb = ACCENT
        else:
            c.fill.solid(); c.fill.fore_color.rgb = WHITE
tb(s, 0.7, 4.9, 11.9, 1.8, '账本（权威记录）：data\\ 目录下\n训练池清单.csv · 留出集清单.csv · 第二考试卷清单.csv ·\n第三考试卷清单.csv · 数据清单.csv（全量盘点4048） · 划分结果.csv',
   14, False, TEXT, PP_ALIGN.CENTER)

prs.save(OUT)
print("已生成:", OUT)
