# -*- coding: utf-8 -*-
"""生成《近两周工作汇报》PPT（课题三，16:9，11页）。"""
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

BLUE = RGBColor(0x1F, 0x4E, 0x79)
LBLUE = RGBColor(0x2E, 0x74, 0xB5)
GRAY = RGBColor(0x66, 0x66, 0x66)
DARK = RGBColor(0x33, 0x33, 0x33)
GREEN = RGBColor(0x4F, 0x9D, 0x4F)
RED = RGBColor(0xC0, 0x50, 0x4D)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

OUT = r"E:\deepfake\研究文档\20261122_近两周工作汇报.pptx"
prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


def add_slide():
    return prs.slides.add_slide(BLANK)


def textbox(slide, x, y, w, h, text, size=18, bold=False, color=DARK,
            align=PP_ALIGN.LEFT):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color
    r.font.name = '微软雅黑'
    return tb


def bullets(slide, x, y, w, h, items, size=16, color=DARK, gap=8):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    first = True
    for item in items:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.space_after = Pt(gap)
        r = p.add_run()
        r.text = '• ' + item
        r.font.size = Pt(size)
        r.font.color.rgb = color
        r.font.name = '微软雅黑'
    return tb


def title_bar(slide, text, sub=''):
    bar = slide.shapes.add_shape(1, Inches(0), Inches(0), Inches(13.333), Inches(1.05))
    bar.fill.solid()
    bar.fill.fore_color.rgb = BLUE
    bar.line.fill.background()
    tf = bar.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    r = p.add_run()
    r.text = text
    r.font.size = Pt(26)
    r.font.bold = True
    r.font.color.rgb = WHITE
    r.font.name = '微软雅黑'
    if sub:
        p2 = tf.add_paragraph()
        r2 = p2.add_run()
        r2.text = sub
        r2.font.size = Pt(12)
        r2.font.color.rgb = RGBColor(0xCF, 0xE0, 0xF0)
        r2.font.name = '微软雅黑'


def table(slide, x, y, w, rows_data, col_widths, font=11):
    nrow, ncol = len(rows_data), len(rows_data[0])
    shape = slide.shapes.add_table(nrow, ncol, Inches(x), Inches(y),
                                   Inches(w), Inches(0.42 * nrow))
    tbl = shape.table
    for j, cw in enumerate(col_widths):
        tbl.columns[j].width = Inches(cw)
    for i, row in enumerate(rows_data):
        for j, val in enumerate(row):
            cell = tbl.cell(i, j)
            cell.text = str(val)
            for p in cell.text_frame.paragraphs:
                p.alignment = PP_ALIGN.CENTER
                for r in p.runs:
                    r.font.size = Pt(font)
                    r.font.name = '微软雅黑'
                    r.font.bold = (i == 0)
                    r.font.color.rgb = WHITE if i == 0 else DARK
            if i == 0:
                cell.fill.solid()
                cell.fill.fore_color.rgb = LBLUE
            elif i % 2 == 0:
                cell.fill.solid()
                cell.fill.fore_color.rgb = RGBColor(0xF2, 0xF6, 0xFB)
    return shape


# ---------- 1 封面 ----------
s = add_slide()
textbox(s, 0, 2.4, 13.333, 1.2, '近两周工作汇报', 44, True, BLUE, PP_ALIGN.CENTER)
textbox(s, 0, 3.7, 13.333, 0.6, '课题三 · 自训练深度伪造检测模型', 22, False, GRAY, PP_ALIGN.CENTER)
textbox(s, 0, 4.4, 13.333, 0.5, '2026年11月8日 – 22日', 16, False, GRAY, PP_ALIGN.CENTER)

# ---------- 2 总览 ----------
s = add_slide()
title_bar(s, '一、两周总览', '9组消融 · 402条数据 · 三考卷体系')
bullets(s, 0.6, 1.5, 12.2, 5.5, [
    '9 组消融实验全部完成：数据扩充、网络结构、输入结构、集成、权重调参五大类，每项只改一个变量',
    '搭建 B 站批量采集流水线：402 条中文短视频真实入库（300 训练 + 100 第三考卷 + 2 剔除）',
    '训练池 3455 → 3755 条；三张冻结考卷并行评估（160 / 174 / 100）',
    '核心成果：错杀真实下降 60%（45→18），全新第三考卷放行率 98%',
    '当前最佳模型 M5：考卷1 75.0% / 考卷2 83.9% / 考卷3 98.0%',
], 17)

# ---------- 3 数据线 ----------
s = add_slide()
title_bar(s, '二、数据线：B站真实批量采集', '发现→下载→质检→去重→入库 全自动')
bullets(s, 0.6, 1.5, 12.2, 2.6, [
    'yt-dlp 批量发现：4 个内容方向 × 28 关键词（生活/健身/口播/美妆）',
    '三路并行下载（温和限速）→ 四道质检：1080p+、抽帧检脸≥2/4、时长15s-1h、标题过滤',
    '内容指纹去重（文件大小+头部哈希），杜绝重复入库',
], 16)
table(s, 0.6, 4.1, 12.1, [
    ['去向', '训练池(真实(中文)族)', '第三考卷(冻结)', '损坏剔除', '合计'],
    ['数量', '300 条', '100 条', '2 条', '402 条'],
], [4.0, 3.0, 2.7, 1.4, 1.0], 13)

# ---------- 4 实验全景 ----------
s = add_slide()
title_bar(s, '三、9 组消融实验全景', '唯一变量 · 三卷同考 · 同配置')
table(s, 0.5, 1.45, 12.3, [
    ['实验', '变量', '考卷1', '考卷2', '考卷3', '结论'],
    ['M2 基线', '—', '71.2%', '85.6%', '—', '参照'],
    ['M3 只训输出层', '冻结特征层', '50.0%', '—', '—', '✗'],
    ['M4/M6 相位谱', '+相位通道×2', '68.8/74.4%', '82.8%', '96.0%', '✗'],
    ['M5 中文真实扩充', '+300 B站真实', '75.0%', '83.9%', '98.0%', '✅ 最佳'],
    ['M7 双流', '整脸+局部放大', '69.4%', '79.9%', '94.0%', '✗'],
    ['M8 幅度谱', '+幅度通道', '69.4%', '80.5%', '95.0%', '✗'],
    ['集成 3模型', '投票×4规则', '75.6%', '85.1%', '98.0%', '无增益'],
    ['M9 权重调参', '中文真实×0.5', '68.8%', '81.0%', '97.0%', '✗'],
], [1.9, 2.2, 2.0, 1.5, 1.5, 1.4], 11)

# ---------- 5 三卷成绩对比 ----------
s = add_slide()
title_bar(s, '四、三卷成绩：M5 vs M2 基线')
table(s, 0.5, 1.7, 12.3, [
    ['考卷', '构成', 'M2 基线', 'M5 当前', '关键变化'],
    ['考卷1(160)', '中文真实80+自建换脸80', '71.2%', '75.0%', '错杀45→18（-60%）'],
    ['考卷2(174)', '外部8家族伪造124+真实50', '85.6%', '83.9%', '漏检8→13（小幅回退）'],
    ['考卷3(100)', '新冻结B站真实100', '未考', '98.0%', '全新基准'],
], [1.6, 3.6, 1.8, 1.8, 3.5], 13)

# ---------- 6 关键发现1 ----------
s = add_slide()
title_bar(s, '五、关键发现（1）：数据补齐是最大胜利')
textbox(s, 0.6, 1.6, 5.6, 4.5, '错杀真实', 30, True, BLUE)
textbox(s, 0.6, 2.2, 5.6, 1.6, '45 → 18', 56, True, GREEN)
textbox(s, 0.6, 3.9, 5.6, 1.2, '（考卷1，-60%）', 20, False, GRAY)
bullets(s, 6.6, 1.8, 6.2, 4.5, [
    '训练前：中文短视频真实仅 20 条，模型把 45/80 条真人误判为伪造',
    '训练后：300 条 B 站真实入池、独立成族加权采样',
    '全新第三考卷放行率 98% —— "认中文真人"真正学会了',
    '验证了"数据域补齐优先于架构改造"的判断',
], 16)

# ---------- 7 关键发现2 ----------
s = add_slide()
title_bar(s, '五、关键发现（2）：inswapper 漏检成为新痛点')
bullets(s, 0.6, 1.5, 12.2, 4.6, [
    '漏检自建换脸 1 → 22 条（11 条 5 帧全票判真，模型完全确信为真）',
    '根因：自建换脸正是用中文真人视频做的 —— 与 B 站真实同域，长得一样',
    '且考卷1伪造侧 69/80 为 480p 低清，压缩抹掉了换脸伪影',
    '频域×3、双流、集成、权重调参全部没能提供判别信号 —— B0 骨干利用率到顶',
], 17)
textbox(s, 0.6, 6.0, 12.2, 0.7, '结论：需要换脸伪影级的判别信号 —— 难例重训 / 真Face X-ray边界线索 / 换骨干',
        16, True, RED)

# ---------- 8 关键发现3 ----------
s = add_slide()
title_bar(s, '五、关键发现（3）：考卷口径问题')
bullets(s, 0.6, 1.5, 12.2, 4.2, [
    '考卷1 真伪两侧分辨率失衡：真实 69/80 是 1080p，伪造 69/80 是 480p',
    '考卷天然带"分辨率捷径"，在该口径上定义 85% 目标的方法论基础待讨论',
    '建议：新冻结一张分辨率平衡的考卷（含 1080p 自建换脸 + 480p 真实）',
], 17)

# ---------- 9 下一步 ----------
s = add_slide()
title_bar(s, '六、下一步')
bullets(s, 0.6, 1.5, 12.2, 5.0, [
    '短期（可立即做）：难例加权重训（22漏检+18错杀加倍权重）；真 Face X-ray 边界线索通道',
    '中期（待老师意见）：换骨干 Xception（权衡轻量级约束）；inswapper 专用检测头；伪造难例扩充',
    '口径（需老师拍板）：考卷1 的 85% 目标口径；若维持，差距集中在 inswapper 漏检',
], 17)

# ---------- 10 结束 ----------
s = add_slide()
textbox(s, 0, 3.0, 13.333, 1.2, '谢谢', 44, True, BLUE, PP_ALIGN.CENTER)
textbox(s, 0, 4.2, 13.333, 0.6, '汇报人：欧阳润谦', 18, False, GRAY, PP_ALIGN.CENTER)

prs.save(OUT)
print("已生成:", OUT)
