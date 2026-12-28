# -*- coding: utf-8 -*-
"""生成《训练池样本集调整方案》（2026-12-27）。
DF-VAE限量1000入池；ForgeryNet真实3500全量入池替换DF-1.0真实方案。"""
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

OUT = r"E:\deepfake\研究文档\训练池调整方案_20261227.docx"


def set_font(run, size=11, bold=False, ea="宋体", color=None):
    run.font.size = Pt(size)
    run.bold = bold
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), ea)
    if color:
        run.font.color.rgb = RGBColor(*color)


def shade(cell, hex_color="D9E2F3"):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


doc = Document()
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("训练池样本集调整方案")
set_font(r, 16, True, ea="黑体")
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("（2026年12月27日 · 待老师批准后执行 · 基于已到手全部样本集）")
set_font(r, 9.5, ea="楷体", color=(0x66, 0x66, 0x66))
doc.add_paragraph()


def head(text):
    h = doc.add_paragraph()
    h.paragraph_format.space_before = Pt(10)
    h.paragraph_format.space_after = Pt(4)
    r = h.add_run(text)
    set_font(r, 13, True, ea="黑体", color=(0x1F, 0x3B, 0x63))


def para(text):
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Pt(24)
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run(text)
    set_font(r, 11)
    return p


def table(header, rows, widths, size=9):
    tb = doc.add_table(rows=1 + len(rows), cols=len(header))
    tb.style = "Table Grid"
    for j, htxt in enumerate(header):
        c = tb.rows[0].cells[j]; c.text = ""
        r = c.paragraphs[0].add_run(htxt); set_font(r, size, True, ea="黑体"); shade(c)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            c = tb.rows[i + 1].cells[j]; c.text = ""
            r = c.paragraphs[0].add_run(str(val)); set_font(r, size, ea="宋体")
    for j, w in enumerate(widths):
        for row in tb.rows:
            row.cells[j].width = Pt(w)
    doc.add_paragraph()


head("一、调整原则")
para("1. 真实侧增厚优先：M5实验证明，补真实样本是降\"错杀\"（把真的误判成假的）的最高杠杆；")
para("2. 伪造小族补强：insWapper漏检22条与自建族仅101条直接相关，小族优先扩产；")
para("3. 低清中文先试后扩：CHN-DF以A/B实验（只改一个条件、对比看效果的实验）定去留；")
para("4. 西方过剩不追：ForgeryNet伪造等西方样本只做备用与考卷，不入训练池。")

head("二、阶段一调整明细（待批准，立即执行）")
para("（前置说明：12月27日已将原训练池300条低质B站视频剔除（文件移至剔除目录存档，"
     "账本同步更新），训练池现为3455条；B站自动采集管线52条新采与167候选一并作废。）")
table(["序号", "动作", "来源位置", "标签依据", "说明"],
      [["①", "ForgeryNet真实3500条全量入池（新族\"ForgeryNet真实\"）",
        "E:\\DeepFake\\_forgerynet\\extract19\\", "官方标签（目录19全真实）",
        "场景多元（网络视频），替换原DF-1.0真实方案；含低清约22.8%（320~480px档，保留以增强低清鲁棒性）"],
       ["②", "DF-1.0伪造1000条入池（并入DF-VAE族）",
        "E:\\DeepFake\\data_ingest\\deeperforensics\\fake\\", "官方标签（DF-VAE）",
        "限量1000：三扰动档分层抽453/452/95条；DF-VAE族190→1190，占伪造约30%"],
       ["③", "CHN-DF真伪各500条试入池（新族\"CHN-DF真实/伪造\"）",
        "E:\\DeepFake\\data_ingest\\CHN-DF\\real|fake\\", "官方CHN-DF.json（n_fakes字段）",
        "A/B实验组；伪造侧6方法各83~84条分层；留出集回退≥1pp则整族退出"],
       ["④", "B站自动采集管线作废（已执行）",
        "E:\\DeepFake\\data_ingest\\剔除_低质B站自动批次\\", "人工目检判定",
        "原300条+新采52条+候选167条均质量不达标；中文真实重建待高质量方案（见阶段二⑧）"],
       ["—", "DF-1.0真实2000条不入池",
        "E:\\DeepFake\\data_ingest\\deeperforensics\\real\\", "—",
        "场景单一（7名演员影棚反复拍摄），改定位：西方影棚考卷候选，暂存"]],
      [25, 155, 105, 75, 120], 8.5)

head("三、调整后训练池构成")
para("总量约8955条，真实4970/伪造3985，真伪比约1.25:1；重划分6:2:2：训练约5373/验证约1791/测试约1791。")
table(["族", "真伪", "数量", "占比", "备注"],
      [["ForgeryNet真实（新）", "真", "3500", "39.1%", "官方标签，场景多元"],
       ["真实（FF++影棚）", "真", "970", "10.8%", "原有"],
       ["CHN-DF真实（新，试入）", "真", "500", "5.6%", "224裁剪中文口播"],
       ["DF-VAE", "伪", "1190", "13.3%", "原190+新增1000（三扰动档）"],
       ["FaceShifter", "伪", "950", "10.6%", "原有"],
       ["CHN-DF伪造（新，试入）", "伪", "500", "5.6%", "6方法各83~84条"],
       ["Face2Face", "伪", "308", "3.4%", "原有"],
       ["NeuralTextures", "伪", "293", "3.3%", "原有"],
       ["Deepfakes", "伪", "215", "2.4%", "原有"],
       ["DeepFakeDetection", "伪", "214", "2.4%", "原有"],
       ["FaceSwap", "伪", "214", "2.4%", "原有"],
       ["自建(inswapper)", "伪", "101", "1.1%", "阶段一/二间扩产至500"]],
      [100, 28, 45, 40, 110], 8.5)

head("四、执行步骤与技术要求")
para("1. 重划分：新增数据按族分层抽样并入现有train/val/test（6:2:2，族比例一致）；"
     "三张考卷（留出160/考卷2·174/考卷3·100）继续冻结，不参与训练；")
para("2. 采样制度：训练继续\"真伪×家族\"加权采样（每族等权），新增族不淹没小族；")
para("3. 台账编号：M13=剔除低质中文真实后的重训基线+ForgeryNet真实3500与DF-1.0伪造1000入池；"
     "M14=M13基础上CHN-DF各500试入（A/B）；M15=自建扩产重训；每号实验记录三卷成绩与错杀/漏检数；")
para("4. 数据清理：入池前对ForgeryNet真实3500条补全官方标签核对（extract19_清单.csv已齐）；"
     "CHN-DF抽取件按CHN-DF.json核对n_fakes字段。")

head("五、验收标准")
para("1. M14（CHN-DF试入）对照M13：留出集回退≥1个百分点，则CHN-DF族整体退出训练池，降级为纯考卷；")
para("2. 重点观察错杀：真实侧新增4000余条后，留出集错杀（基线18条）应继续下降；")
para("3. 重点观察漏检：自建族扩产后（M15），考卷1的insWapper漏检（基线22条）应明显下降；")
para("4. 全部成绩进台账，涨跌都记。")

head("六、阶段二（阶段一验收通过后触发）")
table(["序号", "动作", "明细"],
      [["⑤", "CHN-DF各加1500条（共各2000）", "中文口播族成型，6伪造方法分层保持"],
       ["⑥", "增设第四考卷400条", "CHN-DF真200+伪200（6方法分层），冻结隔离，检验中文低清场景错杀/漏检"],
       ["⑦", "ForgeryNet伪造考卷候选", "从已解13994条中抽真200+伪200做第五考卷候选（西方720p跨场景）"],
       ["⑧", "高质量中文真实采集重启", "按1~100手动批次质量标准重新设计采集流程（1080p、真实生活场景、逐条人工过目），目标补充高质量中文真实族"]],
      [25, 155, 210], 9)

head("七、风险与兜底")
para("1. CHN-DF低清样本可能拉低整体成绩：A/B判据（回退≥1pp即退出）兜底；")
para("2. 重划分后旧成绩不可直接对比：M13起用新划分重报基线，台账注明口径；")
para("3. 磁盘：新增入池文件总量约20GB（DF-1.0伪1000+CHN-DF各500+新采52），E盘当前剩余137GB，足够；")
para("4. 训练时间：训练池9307条较当前3755条增加约1.5倍，单轮训练时长增加，提前安排算力。")

doc.save(OUT)
print("已生成:", OUT)
