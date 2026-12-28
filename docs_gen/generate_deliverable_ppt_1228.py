# -*- coding: utf-8 -*-
"""生成《项目展示PPT》（选题3交付物，2026-12-28，11页，16:9）。
板块：任务与流程 / CNN模型结构 / 数据集与考卷 / 训练曲线 / 优化前后对比 /
四卷成绩与混淆矩阵 / 检测演示 / 不足与展望。"""
import os

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR

BG = RGBColor(0xFB, 0xFD, 0xFB)
CARD = RGBColor(0xEE, 0xF5, 0xF0)
ACCENT = RGBColor(0x5B, 0x9E, 0x8F)
ACCENT_DEEP = RGBColor(0x3E, 0x7D, 0x70)
TEXT = RGBColor(0x3A, 0x4E, 0x47)
GRAY = RGBColor(0x8A, 0x9B, 0x95)
CORAL = RGBColor(0xE0, 0x9B, 0x76)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

OUT = r"E:\deepfake\交付物_选题3\展示PPT_深度伪造检测_20261228.pptx"
RES = r"E:\deepfake\交付物_选题3\结果文件"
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


def table(s, x, y, col_widths, rows, size=12):
    nrows, ncols = len(rows), len(col_widths)
    shp = s.shapes.add_table(nrows, ncols, Inches(x), Inches(y),
                             Inches(sum(col_widths)), Inches(0.4 * nrows))
    tbl = shp.table
    tbl.first_row = False
    tbl.horz_banding = False
    for j, w in enumerate(col_widths):
        tbl.columns[j].width = Inches(w)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = tbl.cell(i, j)
            cell.margin_left = Inches(0.08); cell.margin_right = Inches(0.08)
            cell.margin_top = Inches(0.04); cell.margin_bottom = Inches(0.04)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = ACCENT_DEEP if i == 0 else (WHITE if i % 2 else CARD)
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT
            r = p.add_run(); r.text = str(val)
            r.font.size = Pt(size)
            r.font.bold = (i == 0)
            r.font.color.rgb = WHITE if i == 0 else TEXT
            r.font.name = '微软雅黑'
    return shp


def box(s, x, y, w, h, text, fill=ACCENT, fg=WHITE, size=13, bold=False):
    shp = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,
                             Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid(); shp.fill.fore_color.rgb = fill
    shp.line.fill.background(); shp.shadow.inherit = False
    tf = shp.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = text
    r.font.size = Pt(size); r.font.bold = bold
    r.font.color.rgb = fg; r.font.name = '微软雅黑'
    return shp


def arrow(s, x, y, w, h):
    a = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y),
                           Inches(w), Inches(h))
    a.fill.solid(); a.fill.fore_color.rgb = GRAY
    a.line.fill.background(); a.shadow.inherit = False
    return a


# ===== 1 封面 =====
s = add_slide()
card(s, 0, 0, 13.333, 7.5, ACCENT_DEEP)
tb(s, 0.8, 2.1, 11.7, 1.2, "基于自训练 CNN 的视频人脸深度伪造检测", 42, True, WHITE, PP_ALIGN.CENTER)
tb(s, 0.8, 3.6, 11.7, 0.7, "选题3 · 实践项目展示（模型结构 / 训练曲线 / 优化对比 / 检测演示）", 21, False, RGBColor(0xD5, 0xE8, 0xE2), PP_ALIGN.CENTER)
tb(s, 0.8, 5.5, 11.7, 0.6, "2026年12月29日 ｜ 最优：B0+Xception集成 留出77.5% / 考卷2 82.8% / 考卷3 99.0% / 考卷4 80.5%", 14, False, RGBColor(0xB8, 0xD0, 0xC8), PP_ALIGN.CENTER)

# ===== 2 任务与流程 =====
s = add_slide()
header(s, "任务与检测流程", 2)
tb(s, 0.8, 1.3, 11.7, 0.9,
   "任务：输入一段视频，判断其中人脸是否被深度伪造（换脸/表情重演）。"
   "帧级二分类 + 视频级多数投票，目标：留出集 85% 正确率。", 16, False, TEXT)
steps = [
    ("输入视频", "任意长度/清晰度"),
    ("抽5帧", "时长20%~80%均匀"),
    ("人脸检测+裁剪", "insightface最大人脸\n1.4倍框+面颈"),
    ("CNN二分类", "224×224 → 真/伪"),
    ("多数投票", "3票及以上=伪造\n输出视频级结论"),
]
x = 0.7
for i, (t, d) in enumerate(steps):
    box(s, x, 3.2, 2.2, 1.9, t + "\n\n" + d, ACCENT_DEEP if i % 2 else ACCENT, WHITE, 15, True)
    if i < len(steps) - 1:
        arrow(s, x + 2.25, 3.9, 0.4, 0.4)
    x += 2.6
tb(s, 0.8, 5.9, 11.7, 0.9,
   "每条视频5帧独立判断，逐帧结果可追溯（演示见第9页）。", 14, False, GRAY)

# ===== 3 CNN 模型结构 =====
s = add_slide()
header(s, "CNN 模型结构：EfficientNet-B0", 3)
tb(s, 0.8, 1.25, 11.7, 0.5, "约530万参数 · ImageNet预训练全解冻微调 · 复合缩放的移动端骨干", 15, False, GRAY)
box(s, 0.7, 2.1, 1.9, 1.2, "输入\n224×224×3", ACCENT_DEEP, WHITE, 14, True)
arrow(s, 2.65, 2.5, 0.35, 0.35)
stages = [("Stem\nConv3×3", "32通道"), ("MBConv×2", "24通道"), ("MBConv×2", "40通道"),
          ("MBConv×3", "80通道"), ("MBConv×3", "112通道"), ("MBConv×4", "192通道"),
          ("MBConv\n×1", "320通道"), ("Head\nConv1×1+池化+FC", "→真/伪")]
x = 3.0
for i, (t, d) in enumerate(stages):
    fill = ACCENT if i < 7 else CORAL
    box(s, x, 2.1, 1.55, 1.2, t + "\n" + d, fill, WHITE, 11.5, True)
    if i < len(stages) - 1:
        arrow(s, x + 1.6, 2.5, 0.3, 0.3)
    x += 1.9
tb(s, 0.8, 4.3, 11.7, 2.4,
   "MBConv = 移动倒置瓶颈卷积（EfficientNet 核心模块）：先1×1升维 → 深度可分离卷积 → SE通道注意力 → 1×1降维 + 残差连接。\n"
   "设计要点：本任务本质是高频局部纹理判别（换脸流水线的伪影指纹），CNN局部归纳偏置+轻量容量在5372条小数据上最为匹配\n"
   "（骨干选型详表：Xception≈B0、ConvNeXt-T略低、DINOv2-S小数据全解冻负结果、ArcFace人脸预训练A/B进行中）。", 14, False, TEXT)

# ===== 4 数据集与考卷 =====
s = add_slide()
header(s, "数据集：8954条训练池 + 四卷考试制度", 4)
table(s, 0.6, 1.4, [2.5, 1.0, 1.1, 4.0, 3.3], [
    ["族（12族）", "真伪", "条数", "来源", "清晰度"],
    ["真实 / ForgeryNet真实", "真", "969/3500", "西方影棚+网络视频", "1080p/720p"],
    ["CHN-DF真实", "真", "500", "中文口播（浙大）", "224低清"],
    ["DF-VAE / FaceShifter等8族", "伪", "3384", "FF++七方法+DF-1.0", "480p~1080p"],
    ["自建(inswapper) / CHN-DF伪造", "伪", "101/500", "中文脸消费级换脸+口播伪造", "224/480p"],
], size=11.5)
table(s, 0.6, 4.6, [2.5, 5.0, 4.4], [
    ["考卷（全冻结）", "构成", "测什么"],
    ["考卷1·留出集160条", "真80+伪80（自建inswapper）", "总成绩主考卷"],
    ["考卷2·174条 / 考卷3·100条", "7方法伪造+真50 / 全真实中文高清", "多方法检出 / 错杀专项"],
    ["考卷4·400条", "CHN-DF低清中文真伪各200", "低清压力卷"],
], size=11.5)

# ===== 5 训练曲线 =====
s = add_slide()
header(s, "训练曲线（当前最优配置 M16-d1）", 5)
s.shapes.add_picture(os.path.join(RES, "训练曲线.png"), Inches(2.2), Inches(1.5), height=Inches(4.6))
tb(s, 0.8, 6.4, 11.7, 0.6,
   "EfficientNet-B0 · 12族等权采样 · AdamW lr=1e-4余弦 · 30轮 · 训练正确率96%+ / 验证正确率87.2%，无明显过拟合。", 14, False, GRAY)

# ===== 6 优化前后对比 =====
s = add_slide()
header(s, "优化前后效果对比（关键迭代）", 6)
table(s, 0.6, 1.4, [2.2, 4.6, 2.6, 2.4], [
    ["阶段", "改动", "留出集", "说明"],
    ["M1基线", "整帧直接输入", "50.0%", "噪声太大，接近瞎猜"],
    ["M1改造", "+人脸裁剪输入", "71.2%", "+21.2pp：关键一步"],
    ["M5", "+B站中文真实299条", "75.0%", "旧冠军（考卷2 83.9/考卷3 98.0）"],
    ["M13基线", "剔除300条低质中文真实", "62.5%", "真实配比失衡→考卷3崩到8%"],
    ["M13完整版", "+ForgeryNet3500+DF-VAE1000", "71.9%", "考卷3回92%"],
    ["M15", "CHN-DF各500三修正入池", "70.6%", "双阈值通过（考卷4 85.5%）"],
    ["M16-d1", "采样改12族等权", "72.5%", "单模型最优（考卷2 81.6/考卷3 90.0/考卷4 82.0）"],
    ["M18", "B0+Xception双模型集成", "77.5%", "历史新高（+5.0pp），双偏置互补，骨干线收口"]], size=11.5)
tb(s, 0.8, 6.5, 11.7, 0.7,
   "全程预注册判定（止损线/双阈值），负结果同样计入台账——每步都有数据依据。", 14, False, CORAL)

# ===== 7 四卷成绩与混淆矩阵 =====
s = add_slide()
header(s, "四卷成绩与混淆矩阵（B0+Xception集成）", 7)
s.shapes.add_picture(os.path.join(RES, "混淆矩阵_四卷.png"), Inches(0.8), Inches(1.6), height=Inches(4.4))
tb(s, 0.8, 6.3, 11.7, 0.8,
   "留出77.5%（历史新高）、考卷3 99.0%（历史新高）；增益来自真实侧（放行+15条），伪造侧68.8%为当前短板。", 14, False, CORAL)

# ===== 8 检测演示 =====
s = add_slide()
header(s, "模型检测演示（双模型集成推理）", 8)
card(s, 0.8, 1.6, 5.7, 3.4)
tb(s, 1.1, 1.8, 5.1, 0.5, "演示① 伪造视频（自建换脸 F1.mp4）", 16, True, CORAL)
tb(s, 1.1, 2.4, 5.1, 2.3,
   "逐帧集成伪造影概率：\n"
   "0.64 / 0.76 / 0.83 / 0.97 / 0.82\n\n"
   "伪造票 5/5\n"
   "→ 结论：伪造(deepfake) ✓ 判定正确", 16, False, TEXT)
card(s, 6.9, 1.6, 5.6, 3.4)
tb(s, 7.2, 1.8, 5.0, 0.5, "演示② 真实视频（留出集 14.mp4）", 16, True, ACCENT_DEEP)
tb(s, 7.2, 2.4, 5.0, 2.3,
   "逐帧集成伪造影概率：\n"
   "0.00 / 0.01 / 0.16 / 0.02 / 0.00\n\n"
   "伪造票 0/5\n"
   "→ 结论：真实 ✓ 放行正确", 16, False, TEXT)
tb(s, 0.8, 5.5, 11.7, 1.3,
   "演示入口：python predict_ensemble.py <视频路径>（模型代码/，双模型逐帧概率平均，自动完成人脸检测、裁剪、5帧投票全流程）。\n"
   "两个演示均一次判定正确，逐帧票数可追溯。", 14, False, GRAY)

# ===== 9 不足与展望 =====
s = add_slide()
header(s, "不足与展望", 9)
card(s, 0.8, 1.5, 5.9, 4.3)
tb(s, 1.1, 1.7, 5.3, 0.5, "当前不足", 17, True, CORAL)
tb(s, 1.1, 2.35, 5.3, 3.3,
   "· 距85%目标差7.5pp\n"
   "· 留出伪造侧检出68.8%\n"
   "· 15条暗光顽固漏检——\n"
   "　两模型共同盲区；\n"
   "　合成暗光增广已证治标不治本\n"
   "· 骨干线已收口（B0+Xception集成）", 14.5, False, TEXT)
card(s, 7.0, 1.5, 5.5, 4.3, ACCENT_DEEP)
tb(s, 7.3, 1.7, 4.9, 0.5, "提升路径", 17, True, WHITE)
tb(s, 7.3, 2.35, 4.9, 3.3,
   "① 数据线（主力）：中文样本扩充、\n"
   "　真实暗光伪造数据（A3暗光子集）、\n"
   "　高清inswapper扩产\n"
   "② 采样制度：12族等权已+1.9pp\n"
   "③ 集成已收口：B0+Xception\n"
   "　（留出77.5%历史新高）\n"
   "→ 数据线继续推，逼近85%", 14.5, False, WHITE)

# ===== 10 结束 =====
s = add_slide()
card(s, 0, 0, 13.333, 7.5, ACCENT_DEEP)
tb(s, 0.8, 2.9, 11.7, 1.2, "谢谢观看", 42, True, WHITE, PP_ALIGN.CENTER)
tb(s, 0.8, 4.3, 11.7, 0.6, "配套交付物：实验报告 / 模型代码 / 模型文件 / 结果文件（混淆矩阵·训练曲线·评估报告）", 16, False, RGBColor(0xD5, 0xE8, 0xE2), PP_ALIGN.CENTER)

prs.save(OUT)
print("已生成:", OUT)
