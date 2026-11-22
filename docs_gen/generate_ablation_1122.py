# -*- coding: utf-8 -*-
"""生成《阶段3 消融记录》（2026-11-22）：M2~M8 实验全景 + 三卷成绩 + 结论。"""
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

OUT = r"E:\deepfake\研究文档\20261122_阶段3消融记录.docx"


def set_font(run, size=10, bold=False, ea="宋体", color=None):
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
r = p.add_run("阶段3 消融实验记录")
set_font(r, 16, True, ea="黑体")
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("（课题三 · 自训练模型架构与数据改造 · 2026年11月22日）")
set_font(r, 9.5, ea="楷体", color=(0x66, 0x66, 0x66))
doc.add_paragraph()


def head(text):
    h = doc.add_paragraph()
    h.paragraph_format.space_before = Pt(6)
    h.paragraph_format.space_after = Pt(3)
    r = h.add_run(text)
    set_font(r, 12, True, ea="黑体", color=(0x1F, 0x3B, 0x63))


def para(text, indent=True):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(4)
    if indent:
        p.paragraph_format.first_line_indent = Pt(21)
    r = p.add_run(text)
    set_font(r, 10, ea="宋体")


def table(header, rows, widths):
    tb = doc.add_table(rows=1 + len(rows), cols=len(header))
    tb.style = "Table Grid"
    tb.alignment = WD_TABLE_ALIGNMENT.CENTER
    for j, htxt in enumerate(header):
        c = tb.rows[0].cells[j]; c.text = ""
        r = c.paragraphs[0].add_run(htxt); set_font(r, 8.5, True, ea="黑体"); shade(c)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            c = tb.rows[i + 1].cells[j]; c.text = ""
            r = c.paragraphs[0].add_run(str(val)); set_font(r, 8.5, ea="宋体")
    for j, w in enumerate(widths):
        for row in tb.rows:
            row.cells[j].width = Pt(w)


head("一、实验全景（唯一变量 · 三卷同考）")
para("口径：全部实验用同一套冻结考卷（考卷1=留出集160；考卷2=第二考卷174；"
     "考卷3=新冻结B站真实域100），同一训练配置（EfficientNet-B0、AdamW lr=1e-4 "
     "余弦退火、batch32、30轮早停、真伪×家族加权采样、5帧多数票）。每项只改一个变量。")
table(["实验", "变量", "考卷1", "考卷2", "考卷3", "结论"],
      [["M2 基线", "—", "71.2%（错杀45/漏1）", "85.6%", "—", "参照"],
       ["M3 只训输出层", "冻结特征层", "50.0%（全判伪造）", "—", "—", "✗ 全解冻不可回退"],
       ["M4 相位谱(旧数据)", "+相位通道", "68.8%", "82.8%", "—", "✗"],
       ["M5 中文真实扩充", "+300条B站真实", "75.0%（错杀18/漏22）", "83.9%", "98.0%", "✅ 主力"],
       ["M6 相位谱(新数据)", "+相位通道", "74.4%", "82.8%", "96.0%", "✗ 频域放弃"],
       ["M7 双流", "整脸+局部放大", "69.4%（错杀31/漏18）", "79.9%", "94.0%", "✗"],
       ["M8 幅度谱", "+幅度谱通道", "69.4%", "80.5%", "95.0%", "✗ 频域收官"],
       ["集成(M2+M5+M7)", "投票规则×4", "最优75.6%(全票)", "85.1%(多数)", "98.0%(全票)", "无明显增益"]],
      [90, 80, 100, 60, 60, 85])

head("二、关键发现")
para("1. 数据补齐是阶段3最大胜利：300条B站真实入库后，错杀真实从45/80降至18/80"
     "（-60%），全新第三考卷放行率98%——模型真正学会了中文短视频真人。")
para("2. 代价暴露新痛点：漏检inwapper从1条升至22条（其中11条0/5票，模型完全确信"
     "为真）。根因：自建inwapper伪造正是用中文真人视频换脸生成，与B站真实同域，"
     "数据先验无法区分。")
para("3. 架构改造全线负结果：相位谱两次、幅度谱一次、双流一次，均未提供可学习的"
     "判别信号；B0骨干对频域与双流的利用率有限。")
para("4. 集成无免费午餐：四种投票规则均未显著超越M5单模型。")

head("三、结论与下一步")
para("M5（中文真实扩充版）为当前最佳：考卷1 75.0%、考卷2 83.9%、考卷3 98.0%，"
     "距离85%目标：考卷1还差10个百分点，卡点=inswapper漏检22条。")
para("建议下一步（供老师讨论）：①换更强骨干（Xception/ResNet）提升伪影学习能力，"
     "平衡轻量约束；②针对inswapper的专用检测头或难例重训（22条漏检+边界样本）；"
     "③扩充伪造侧难例数据（更多自建换脸）；④考卷1的85%目标口径与老师确认。")

doc.save(OUT)
print("已生成:", OUT)
