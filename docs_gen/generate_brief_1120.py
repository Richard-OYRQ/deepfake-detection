# -*- coding: utf-8 -*-
"""生成《近两天工作简报》（11月18日–20日，第一版：相位谱成绩未出）。"""
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

OUT = r"E:\deepfake\研究文档\20261120_近两天工作简报_第2版.docx"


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
r = p.add_run("近两天工作简报")
set_font(r, 16, True, ea="黑体")
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("（课题三 · 2026年11月18日–20日 · 第二版：含双卷考试最终成绩）")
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
        r = c.paragraphs[0].add_run(htxt); set_font(r, 9.5, True, ea="黑体"); shade(c)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            c = tb.rows[i + 1].cells[j]; c.text = ""
            r = c.paragraphs[0].add_run(str(val)); set_font(r, 9.5, ea="宋体")
    for j, w in enumerate(widths):
        for row in tb.rows:
            row.cells[j].width = Pt(w)


head("一、总体情况")
para("近两天围绕课题三阶段3开展工作：盘点三周计划进度并完成时间表重排；跑通"
     "“只训输出层 vs 全解冻”对照实验，用数据回应老师点评；精读 SPSL 论文方法节并"
     "开工相位谱四通道（RGBP）改造，训练已挂机进行中；补齐第二考卷的考试脚本空缺；"
     "更新论文实验设置对比表台账。基线：人脸裁剪版 EfficientNet-B0，留出集 71.2%。")

head("二、对照实验：只训输出层 vs 全解冻")
para("老师上次点评指出“只换输出层上限有限”。为用数据回应，做了严格对照：两臂同"
     "数据、同配置、同早停，唯一变量是特征层是否冻结。")
table(["方案", "验证集", "留出集 160 条", "抓对伪造", "错杀真实", "漏掉伪造"],
      [["全解冻微调（基线）", "81.8%", "71.2%", "79/80", "45/80", "1"],
       ["冻结特征层·只训输出层", "71.8%", "50.0%", "80/80", "80/80", "0"]],
      [110, 70, 100, 70, 70, 70])
para("结论：只训输出层在留出集上把 160 条全判成伪造，与整帧版首训同款系统性偏差——"
     "冻结的 ImageNet 特征认不出“中文短视频式真实”，输出层怎么学都补不上，"
     "留出集比全解冻低 21.2 个百分点。老师点评量化成立：全解冻微调是把特征层"
     "教懂中文短视频人脸的关键。")

head("三、SPSL 精读与相位谱改造（已出结论：放弃）")
para("精读 SPSL（CVPR 2021）方法节并核对相位谱算法：灰度图 → 2D 傅里叶变换 → "
     "取相位角 → 纯相位逆变换得空间相位图 → 归一化后作为第 4 通道拼在 RGB 后。"
     "理论依据：换脸管线必经的上采样伪影在相位谱中最明显，正对口本课题自建 "
     "inswapper 伪造家族。")
para("已实现 RGBP 四通道改造并完成双卷考试：")
table(["方案", "留出集 160", "第二考卷 174"],
      [["RGB 三通道全解冻（基线）", "71.2%（抓79/错杀45/漏1）", "85.6%（抓116/错杀17/漏8）"],
       ["RGBP 四通道（+相位谱）", "68.8%（抓78/错杀48/漏2）", "82.8%（抓115/错杀21/漏9）"]],
      [160, 180, 200])
para("结论：相位谱通道在两张考卷上均小幅拖后腿（-2.4pp / -2.8pp），按预案放弃，"
     "不恋战；下一棒转频域幅度谱分支（F3-Net 思路），复用现有管线。")

head("四、第二考卷补齐")
para("盘点发现“双卷并行评估”此前只有 160 条留出集考过，174 条第二考试卷"
     "（7 家族伪造 124 + 外部真实 50）虽有冻结清单但无考试脚本。已写好通用考试"
     "脚本并给两个模型补考完毕（成绩见上表）。亮点：M2 基线在第二考卷上首次"
     "摸到 85% 线（85.6%），但错杀真实 17/50 仍是短板。")

head("五、台账与文档")
para("①论文实验设置对比表已更新：新增“对照实验·只训输出层”行（成绩入表）与"
     "“相位谱四通道·SPSL”行（训练中），并修正基线行“只换输出层”的旧表述为"
     "“全解冻微调”；②三周计划滞后盘点后完成四周时间表重排（11/20–12/15，"
     "每项挂验收线），md 与 docx 双格式已存研究文档。")

head("六、下一步")
para("按既定顺序推进：频域幅度谱分支 A/B（相位谱已放弃后的同频域最后一棒）→ "
     "双流输入改造 → 注意力模块 → 集成；每项与 71.2%/85.6% 双卷基线做 A/B 对照、"
     "填对比表台账。另需催办：老师三个问题（真实素材源、StyleGAN 优先级、"
     "改造顺序）待答复。")

doc.save(OUT)
print("已生成:", OUT)
