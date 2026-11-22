# -*- coding: utf-8 -*-
"""生成《课题三阶段3时间表重排》（原三周计划滞后后的重排，2026年11月19日）。"""
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

OUT = r"E:\deepfake\研究文档\20261119_课题三时间表重排.docx"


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
r = p.add_run("课题三阶段3时间表重排")
set_font(r, 16, True, ea="黑体")
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("（原三周计划滞后后的重排 · 2026年11月19日）")
set_font(r, 9.5, ea="楷体", color=(0x66, 0x66, 0x66))
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("对照基线：人脸裁剪版 EfficientNet-B0，留出集 71.2%（课题二基线 67.5%）")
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


head("一、背景：原计划与滞后盘点")
para("原三周计划（11月11日汇报定）：第1周——全解冻对照实验、精读 SPSL/F3-Net 并核对"
     "对比表、选定真实素材源；第2周——相位谱输入（RGBP 四通道）改造+A/B、真实素材入库"
     "重划分重训重考；第3周——双流/频域/注意力逐项 A/B、StyleGAN 样本调研。")
table(["周次", "任务", "验收"],
      [["第1周 11/11–17", "①全解冻对照实验 ②精读 SPSL/F3-Net、核对对比表 ③选定真实素材源",
        "对照成绩出炉；【待核对】清零"],
       ["第2周 11/18–24", "①相位谱输入（RGBP 四通道）+A/B ②真实素材入库、重划分、重训重考",
        "相位谱版成绩 vs 71.2%"],
       ["第3周 11/25–12/1", "①双流/频域/注意力逐项 A/B ②StyleGAN 样本调研",
        "对比表逐项填写"]],
      [90, 300, 140])
para("滞后盘点（截至 11月19日）：第1周①全解冻对照实验未做（training/ 目录无新训练"
     "痕迹、无新 git 提交）；第1周②论文中译本已就绪但精读与核对无产出；第1周③素材源"
     "仅完成 WildDeepfake（已弃）与 CelebDF 试用下载，未定案；第2周两项均未开始。")
para("净进度：一周多实际落地 0 项，71.2% 基线原地未动。", indent=False)


head("二、重排原则")
para("1. 不依赖新素材的先跑：相位谱改造用现有 3455 条训练池即可，是唯一现在就能全力"
     "推进的事；2. 素材源不等老师：按默认方案（公开数据集优先）先动，同时把三个问题"
     "再发老师催答复；3. 每项挂验收线：所有成绩填《论文实验设置对比表》台账，涨/跌都记。",
     indent=False)


head("三、重排时间表（四周）")

para("第1周：11/20–11/24 —— 补欠账 + 两条线开工", indent=False)
table(["任务", "验收"],
      [["① 全解冻对照实验（冻结特征层只训输出层 vs 全解冻）", "对照成绩出炉（最迟 11/21）"],
       ["② 相位谱输入改造（RGBP 四通道）+ 开训", "训练跑起来，周末可出分"],
       ["③ SPSL/F3-Net 方法节精读 + 对比表数字核对", "【待核对】标记清零"],
       ["④ 真实素材源定案（默认公开数据集优先；老师三个问题再发一次）", "选定源、启动下载"]],
      [320, 210])

para("第2周：11/25–12/1 —— 两个验收点", indent=False)
table(["任务", "验收"],
      [["① 相位谱版 A/B 成绩 vs 71.2%", "对比表填一行"],
       ["② 真实素材入库 → 重划分 → 重训重考", "新成绩出炉，重点看“错杀真实 45/80”降没降"],
       ["③ 若相位谱无效 → 不恋战，直接启动双流改造", "有启动记录"]],
      [320, 210])

para("第3周：12/2–12/8 —— 改造连打", indent=False)
table(["任务", "验收"],
      [["① 双流输入 A/B、频域分支 A/B、注意力模块 A/B", "每项一行成绩进台账"]],
      [320, 210])
para("说明：StyleGAN/扩散全生成类样本鉴伪经决策暂不纳入（2026-11-21），原第3周②"
     "取消，空出的时间作为素材线的缓冲。", indent=False)

para("第4周：12/9–12/15 —— 收尾缓冲（预留，防再滞后）", indent=False)
table(["任务", "验收"],
      [["① 集成方案（B0/B1/B2）A/B", "最终成绩"],
       ["② 消融记录整理 + 阶段3小结", "可交汇报材料"]],
      [320, 210])


head("四、关键路径")
para("相位谱改造（不依赖素材，第1周就能动）→ 真实素材重训重考（长杆，卡“错杀真实”）"
     "→ 双流/频域/注意力连打 → 集成 → 12/15 收口。", indent=False)
para("最乐观：12/1 前看到“错杀真实”是否改善；12/15 前阶段3消融记录成型，赶得上"
     "结题材料。", indent=False)


head("五、风险与提醒")
para("1. 素材源决策卡着第2周任务：本周必须催老师答复，同时默认按公开数据集先下载；"
     "2. 相位谱若无效立即止损换双流，不恋战；3. 全程用周报生成器产出周报，"
     "对比表台账逐项填写。", indent=False)

doc.save(OUT)
print("已生成:", OUT)
