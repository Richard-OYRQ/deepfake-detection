# -*- coding: utf-8 -*-
"""生成《阶段性进展汇报》PPT 精简版（2026-12-27，8分钟，11页，16:9）。
与14页完整版并存：单线叙事（调整经过→考卷制度→六步→中文现状→全池构成→三结论→主攻方向→请老师指导），
实验编号统一说明，中文样本现状更新至M15升格后。"""
from pptx import Presentation
from pptx.util import Inches, Pt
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

OUT = r"E:\deepfake\研究文档\20261227_阶段性进展汇报_精简版.pptx"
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
            cell.margin_left = Inches(0.08)
            cell.margin_right = Inches(0.08)
            cell.margin_top = Inches(0.04)
            cell.margin_bottom = Inches(0.04)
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


# ===== 1 封面 =====
s = add_slide()
card(s, 0, 0, 13.333, 7.5, ACCENT_DEEP)
tb(s, 0.8, 2.2, 11.7, 1.2, "阶段性进展汇报（精简版）", 46, True, WHITE, PP_ALIGN.CENTER)
tb(s, 0.8, 3.6, 11.7, 0.7, "训练池调整：从3455条到8954条，中文样本正式入池", 24, False, RGBColor(0xD5, 0xE8, 0xE2), PP_ALIGN.CENTER)
tb(s, 0.8, 5.5, 11.7, 0.6, "汇报人：欧阳润谦 ｜ 2026年12月27日 ｜ 约8分钟", 15, False, RGBColor(0xB8, 0xD0, 0xC8), PP_ALIGN.CENTER)

# ===== 2 提纲 =====
s = add_slide()
header(s, "今天讲什么", 2)
items = [
    "① 训练池调整的完整经过（一个编号 = 一次训练加考试，全部在台账）",
    "② 中文真伪样本现状，和三个关键结论",
    "③ 下一步主攻方向的判断，和想请老师指导的两个问题",
]
y = 1.7
for it in items:
    card(s, 0.9, y, 11.5, 1.0)
    tb(s, 1.2, y + 0.22, 10.9, 0.65, it, 18, False, TEXT)
    y += 1.25

# ===== 3 五组成绩（原生表格） =====
s = add_slide()
header(s, "五组成绩对比（考卷全部冻结，成绩可比）", 3)
table(s, 0.7, 1.4, [2.1, 4.6, 1.2, 1.2, 1.2, 1.2], [
    ["编号与配置", "这个实验做了什么", "留出集", "考卷2", "考卷3", "考卷4"],
    ["M5｜旧冠军", "旧池（含299条B站中文真实）", "75.0", "83.9", "98.0", "60.2"],
    ["M13基线", "剔除300条低质中文真实后重训", "62.5", "77.0", "8.0", "52.2"],
    ["M13完整版", "＋ForgeryNet西方真实3500、DF-VAE伪造1000", "71.9", "79.9", "92.0", "55.2"],
    ["M14", "再试入CHN-DF中文真伪各500（有瑕疵※）", "70.0", "83.3", "91.0", "87.2※"],
    ["M15｜新基线", "M14三点修正：无泄题＋真实权重20%＋划分冻结", "70.6", "79.9", "91.0", "85.5"],
], size=11.5)
tb(s, 0.8, 5.9, 11.7, 1.2,
   "※考卷4口径：M14的87.2%含128条泄题（建卷晚于训练），剔除后84.2%，仅作口径示例；M15零重叠，85.5%为干净成绩。\n"
   "说明：M加数字=实验编号，每个编号=一次完整训练加四卷考试，全部记录在实验台账。", 13, False, CORAL)

# ===== 4 四张考卷（原生表格） =====
s = add_slide()
header(s, "四张考卷：构成与目的", 4)
table(s, 0.6, 1.5, [2.6, 5.5, 4.0], [
    ["考卷", "构成", "测什么"],
    ["考卷1·留出集160条", "真80（西方影棚）+ 伪80（自建inswapper换脸）", "总成绩主考卷：模型从未见过的样本"],
    ["考卷2·174条", "伪124（7种伪造方法）+ 真50", "多种伪造方法下的检出与错杀"],
    ["考卷3·100条", "全真实（B站手动批次，中文高清）", "\"错杀\"专项：全真实放行卷"],
    ["考卷4·400条", "CHN-DF低清中文：真200 + 伪200（4种视觉方法各50）", "低清压力卷：低清场景的放行与检出"],
], size=12.5)
tb(s, 0.8, 5.9, 11.7, 1.1,
   "四卷全部冻结、不参加训练。考卷4 于 12/27 建立：\"先建卷、后谈入池\"，杜绝泄题。\n"
   "考卷4 基线（M13完整版）：总分55.2%，伪造检出仅24.5%——低清盲区由此暴露。", 14.5, False, CORAL)

# ===== 5 调整六步 =====
s = add_slide()
header(s, "调整经过六步（每步都由预注册规则触发）", 5)
steps = [
    ("① 剔除300条低质 → 崩盘", "B站自动批次目检低质，剔除重训：考卷3 98%→8%，真实配比1/9，模型\"默认说假\"", CORAL),
    ("② 西方真实入池 → 恢复", "ForgeryNet真实3500＋DF-VAE伪造1000入池：考卷3回92%（池内仍无中文真实）——配比＞人种", ACCENT_DEEP),
    ("③ CHN-DF试入 → 退出", "中文低清真伪各500试入：留出回退1.9pp，触发止损线\"≥1pp整族退出\"，按规则退出", CORAL),
    ("④ 建第四考卷 → 暴露盲区", "CHN-DF低清压力卷400条先冻结：低清伪造几乎全漏（fomm仅10%检出）；M14成绩含泄题作废", CORAL),
    ("⑤ M15三点修正 → 两全", "无泄题＋真实权重锁20%＋原池划分冻结：留出70.6%守住70线、考卷4 85.5%（fomm 10%→94%）", ACCENT_DEEP),
    ("⑥ 双阈值通过 → 正式入池", "预注册双阈值（留出≥70且考卷4≥75）通过：CHN-DF正式入池，新基线8954条", ACCENT_DEEP),
]
pos = [(0.6, 1.35), (6.9, 1.35), (0.6, 3.15), (6.9, 3.15), (0.6, 4.95), (6.9, 4.95)]
for (x, y), (t, d, col) in zip(pos, steps):
    card(s, x, y, 5.85, 1.6)
    tb(s, x + 0.2, y + 0.12, 5.45, 0.4, t, 15, True, col)
    tb(s, x + 0.2, y + 0.55, 5.45, 0.95, d, 12.5, False, TEXT)

# ===== 6 中文样本现状（原生表格） =====
s = add_slide()
header(s, "中文真伪样本现状（更新至今日）", 6)
table(s, 0.6, 1.4, [1.6, 3.3, 3.1, 1.8, 2.3], [
    ["类别", "池内（训练中）", "池外可用", "清晰度", "主要缺口"],
    ["中文真实", "CHN-DF 500条", "本地尚余1300条；全量可扩至21.3万", "224低清", "高清为0；男性占77.3%性别不平衡"],
    ["中文伪造", "CHN-DF 500条＋自建换脸101条", "本地尚余1299条；全量可扩至21.3万", "224/480p", "高清仅49条(自建族)"],
    ["高清中文", "无", "考卷3有100条手动批次（仅作考试）", "1080p", "训练池为零，待高质量重采"],
], size=11.5)
tb(s, 0.8, 5.15, 11.7, 1.9,
   "补线一：下载公开数据集——CHN-DF（浙大，42.6万条224低清）、CMLR（中科院，真实10.2万，480×360）、KoDF（韩国，申请制）、WildDeepfake（伪造，镜像）。量大但低清。\n"
   "补线二：高质量自建重采——按考卷3手动批次标准（1080p、逐条人工目检），无现成渠道、成本高。\n"
   "西方样本已过剩（池内西方真实4469/伪造3384），建议封顶不再搜集。", 13.5, False, TEXT)

# ===== 7 训练池整体构成（原生表格） =====
s = add_slide()
header(s, "训练池整体构成（12族，8954条：真实4969 / 伪造3985）", 7)
table(s, 0.6, 1.35, [2.4, 1.0, 1.1, 7.6], [
    ["族", "真伪", "条数", "来源与清晰度"],
    ["真实", "真", "969", "西方影棚/网络（FF++等），1080p/720p为主"],
    ["ForgeryNet真实", "真", "3500", "西方网络视频（官方标签），720p为主"],
    ["CHN-DF真实", "真", "500", "中文口播（浙大），224低清"],
    ["DF-VAE(DF1.0)", "伪", "1190", "西方，换脸＋7类扰动×5档（原190＋新1000）"],
    ["FaceShifter", "伪", "950", "西方，表情重演（FF++）"],
    ["Face2Face", "伪", "308", "西方，表情重演（FF++）"],
    ["NeuralTextures", "伪", "293", "西方，神经纹理（FF++）"],
    ["Deepfakes", "伪", "215", "西方，换脸（FF++）"],
    ["DeepFakeDetection", "伪", "214", "西方，换脸（FF++）"],
    ["FaceSwap", "伪", "214", "西方，换脸（FF++）"],
    ["自建(inswapper)", "伪", "101", "中文脸自建换脸，480p"],
    ["CHN-DF伪造", "伪", "500", "中文口播，4种视觉方法各125，224低清"],
], size=10)
tb(s, 0.8, 6.6, 11.7, 0.6,
   "池外候选：DF-1.0真实2000（场景单一转考卷候选）、ForgeryNet伪造1.4万（西方过剩备用）、CHN-DF本地剩余约2600、CMLR 10.2万、KoDF（申请制）、WildDeepfake（镜像）。", 12, False, GRAY)

# ===== 8 三个关键结论 =====
s = add_slide()
header(s, "三个关键结论", 8)
card(s, 0.8, 1.45, 11.7, 1.5, ACCENT_DEEP)
tb(s, 1.1, 1.6, 11.1, 1.2,
   "1. 真实配比失衡会直接崩盘\n"
   "真实占比1/9→考卷3仅8%；恢复1/5→92%，且靠西方真实——配比＞人种。唯一代价：低清真实轻微伤高清真实识别（-6.3pp）。", 14.5, False, WHITE)
card(s, 0.8, 3.15, 11.7, 1.4)
tb(s, 1.1, 3.3, 11.1, 1.1,
   "2. 低清训练数据对低清检测是特效药\n"
   "考卷4伪造检出24.5%→83.5%（fomm 10%→94%）。部署以中文短视频为主，低清覆盖是刚需；双阈值让\"低清能力\"与\"高清主考卷\"两全。", 14.5, False, TEXT)
card(s, 0.8, 4.75, 11.7, 1.4)
tb(s, 1.1, 4.9, 11.1, 1.1,
   "3. 预注册纪律让每一步有据可依\n"
   "止损线→整族退出，双阈值→正式入池。数据决策从\"凭感觉\"变成\"按规则\"，负结果也能变成结论。", 14.5, False, TEXT)

# ===== 9 主攻方向 =====
s = add_slide()
header(s, "下一步主攻方向：先完善样本集，暂缓换骨干", 9)
card(s, 0.6, 1.4, 7.0, 4.6)
tb(s, 0.9, 1.6, 6.4, 0.5, "为什么数据线优先", 17, True, ACCENT_DEEP)
tb(s, 0.9, 2.2, 6.4, 3.6,
   "① 每步见效且成本极低：\n"
   "　一次入池实验约30分钟，\n"
   "　收益是 8%→92%、55%→85%\n"
   "　这种几十个百分点的量级\n\n"
   "② 骨干线已试四型：最好的\n"
   "　Xception也只是与B0打平，\n"
   "　DINOv2-S崩盘待复测\n\n"
   "③ 当前瓶颈仍在数据侧：\n"
   "　留出真实侧63.7%、自建伪造族\n"
   "　只有101条——是样本问题，\n"
   "　不是模型容量问题", 14, False, TEXT)
card(s, 7.9, 1.4, 4.8, 4.6, ACCENT_DEEP)
tb(s, 8.2, 1.6, 4.2, 0.5, "建议顺序", 17, True, WHITE)
tb(s, 8.2, 2.2, 4.2, 3.6,
   "① 修复真实侧\n"
   "　（高质量中文真实入池\n"
   "　或真实权重微调）\n\n"
   "② 自建伪造扩产\n"
   "　（101→500条）\n\n"
   "③ DINOv2复测\n"
   "　（并行支线）\n\n"
   "等样本集稳定后，\n"
   "再换大骨干——\n"
   "避免\"池子未定就换模型\"\n"
   "两边晃动。", 14, False, WHITE)

# ===== 10 请老师指导 =====
s = add_slide()
header(s, "想请老师指导的两个问题", 10)
card(s, 0.6, 1.5, 12.1, 2.3)
tb(s, 0.9, 1.7, 11.5, 0.5, "问题① 完善中文样本集的途径", 17, True, ACCENT_DEEP)
tb(s, 0.9, 2.3, 11.5, 1.4,
   "(a) 继续下载公开数据集：CHN-DF全量 / CMLR / KoDF / WildDeepfake——量大但低清\n"
   "(b) 高质量自建重采：1080p手动批次——质量好但慢　(c) 两者并行\n"
   "→ 您是否有推荐的中文数据源？", 14.5, False, TEXT)
card(s, 0.6, 4.1, 12.1, 2.3)
tb(s, 0.9, 4.3, 11.5, 0.5, "问题② 换骨干选型", 17, True, ACCENT_DEEP)
tb(s, 0.9, 4.9, 11.5, 1.4,
   "(a) 人脸领域预训练骨干（用大量人脸数据专门训练过的网络）\n"
   "(b) 更大容量的通用骨干（ConvNeXt-B / 更大档EfficientNet）\n"
   "(c) 等DINOv2复测结果再定 → 您建议先试哪一类？", 14.5, False, TEXT)

# ===== 11 结束 =====
s = add_slide()
card(s, 0, 0, 13.333, 7.5, ACCENT_DEEP)
tb(s, 0.8, 2.9, 11.7, 1.2, "请老师们批评指正", 42, True, WHITE, PP_ALIGN.CENTER)
tb(s, 0.8, 4.3, 11.7, 0.6, "谢谢大家！", 24, False, RGBColor(0xD5, 0xE8, 0xE2), PP_ALIGN.CENTER)

prs.save(OUT)
print("已生成:", OUT)
