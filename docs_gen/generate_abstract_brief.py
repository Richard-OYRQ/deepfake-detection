# -*- coding: utf-8 -*-
"""生成《近两周工作：内容摘要与简版》（一个文件两节）。"""
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

OUT = r"E:\deepfake\研究文档\20261122_近两周工作_摘要与简版.docx"


def set_font(run, size=10.5, bold=False, ea="宋体", color=None):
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
r = p.add_run("近两周工作：内容摘要与简版")
set_font(r, 16, True, ea="黑体")
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("（课题三 · 2026年11月8日–22日）")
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
    set_font(r, 10.5, ea="宋体")


def table(header, rows, widths):
    tb = doc.add_table(rows=1 + len(rows), cols=len(header))
    tb.style = "Table Grid"
    tb.alignment = WD_TABLE_ALIGNMENT.CENTER
    for j, htxt in enumerate(header):
        c = tb.rows[0].cells[j]; c.text = ""
        r = c.paragraphs[0].add_run(htxt); set_font(r, 9, True, ea="黑体"); shade(c)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            c = tb.rows[i + 1].cells[j]; c.text = ""
            r = c.paragraphs[0].add_run(str(val)); set_font(r, 9, ea="宋体")
    for j, w in enumerate(widths):
        for row in tb.rows:
            row.cells[j].width = Pt(w)


head("内容摘要")
para("近两周，课题三围绕自训练深度伪造检测模型完成两件大事：一是打穿阶段3实验空间，"
     "9 组消融实验（数据扩充、网络结构、输入结构、集成、权重调参）全部完成，每项只改"
     "一个变量、三张冻结考卷同口径评分；二是搭建 B 站批量采集流水线，402 条中文短视频"
     "真实入库（300 训练 + 100 第三考卷 + 2 剔除），训练池扩至 3755 条。核心成果："
     "错杀真实下降 60%（45→18），全新第三考卷放行率 98%，当前最佳模型 M5 三卷成绩 "
     "75.0% / 83.9% / 98.0%。同时暴露新痛点：自建换脸与中文真实同域，漏检 1→22 条，"
     "频域、双流、集成、调参均未能提供判别信号。下一步聚焦难例重训、真 Face X-ray "
     "边界线索与换骨干，并与老师确认考卷1 的 85% 目标口径。", indent=True)

head("简版")
para("一、做了什么：9 组消融实验 + 402 条 B 站真实数据采集 + 三考卷评估体系。", indent=False)
para("二、核心成绩：", indent=False)
table(["指标", "基线(M2)", "当前(M5)", "变化"],
      [["考卷1 总正确率", "71.2%", "75.0%", "+3.8pp"],
       ["错杀真实（考卷1）", "45/80", "18/80", "-60%"],
       ["考卷2 总正确率", "85.6%", "83.9%", "-1.7pp"],
       ["考卷3 放行率（新卷）", "—", "98.0%", "新基准"]],
      [140, 90, 90, 70])
para("三、主要结论：数据域补齐是最大杠杆；换脸伪影判别是剩余关键；B0 骨干改造空间已尽。",
     indent=False)
para("四、下一步：难例重训 → 真 Face X-ray 边界线索 → 换骨干（待老师意见）；"
     "85% 目标口径需老师确认。", indent=False)

doc.save(OUT)
print("已生成:", OUT)
