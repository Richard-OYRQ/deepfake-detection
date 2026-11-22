# -*- coding: utf-8 -*-
"""生成《本周工作汇报》（2026年11月19日–22日）。"""
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

OUT = r"E:\deepfake\研究文档\20261122_本周工作汇报.docx"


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
r = p.add_run("本周工作汇报")
set_font(r, 16, True, ea="黑体")
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("（课题三 · 2026年11月19日–22日）")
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


head("一、总体进展")
para("本周完成阶段3消融实验收官：8 组对照实验全部跑完（含数据扩充、网络结构、"
     "输入结构、集成四大类），三卷冻结考卷并行评估；配套完成 B 站真实数据批量采集"
     "流水线（402 条入库）、第三考卷冻结、对比表台账与消融记录文档。核心结论："
     "中文真实数据扩充是最大杠杆，错杀真实下降 60%；架构类改造（频域×3、双流）"
     "全部负结果；当前最佳模型 M5 三卷成绩 75.0% / 83.9% / 98.0%。")

head("二、数据线：B站真实批量采集（402条）")
para("搭建了全自动采集流水线：yt-dlp 批量发现（4 个内容方向 28 个关键词）→ "
     "并行下载（3 路×8 连接，带温和间隔）→ 自动质检（1080p+、检脸≥2/4、"
     "时长≤1h、标题过滤）→ 内容指纹去重 → 编号入库。三轮共入库 402 条，"
     "其中 300 条进训练池（家族=真实(中文)独立成族），100 条随机冻结为"
     "第三考试卷，1 条损坏剔除、1 条重名冲突。训练池 3455→3755 条。")

head("三、实验线：8 组消融（唯一变量，三卷同考）")
table(["实验", "变量", "考卷1", "考卷2", "考卷3", "结论"],
      [["M2 基线", "—", "71.2%（错杀45/漏1）", "85.6%", "—", "参照"],
       ["M3 只训输出层", "冻结特征层", "50.0%", "—", "—", "✗"],
       ["M4/M6 相位谱", "+相位通道×2", "68.8%/74.4%", "82.8%", "96.0%", "✗ 放弃"],
       ["M5 中文真实扩充", "+300 B站真实", "75.0%（错杀18/漏22）", "83.9%", "98.0%", "✅ 冠军"],
       ["M7 双流", "整脸+局部放大", "69.4%", "79.9%", "94.0%", "✗"],
       ["M8 幅度谱", "+幅度通道", "69.4%", "80.5%", "95.0%", "✗ 频域收官"],
       ["集成4规则", "投票", "最优75.6%", "85.1%", "98.0%", "无增益"]],
      [95, 80, 105, 55, 55, 80])

head("四、关键发现")
para("1. 数据补齐最大胜利：错杀真实 45/80→18/80（-60%），全新第三考卷放行率 98%。")
para("2. 新痛点：漏检 inswapper 1→22 条（11 条 0/5 票完全确信为真）——自建换脸与"
     "B 站真实同域，B0 骨干学不会判别伪影；频域/双流改造均未能提供该信号。")
para("3. 距 85% 目标：考卷1 75.0% 差 10 个百分点，卡点全在 inswapper 漏检。")

head("五、文档与工程")
para("①对比表台账更新至全部 8 实验；②《阶段3消融记录》成文（结题素材）；"
     "③《时间表重排》双格式；④采集/质检/考试脚本 30+ 个；⑤全部成果已本地 git 提交。")

head("六、下一步")
para("1. 权重调参实验已完成：真实(中文)×0.5 三卷 68.8%/81.0%/97.0%，负结果——"
     "M5 的 ×1.0 已是最优平衡点；2. 与老师确认考卷1 的 85% 目标口径；"
     "3. 候选方向：换骨干（Xception）、inswapper 难例重训/专用检测头、"
     "伪造难例扩充——待老师意见排序。")

doc.save(OUT)
print("已生成:", OUT)
