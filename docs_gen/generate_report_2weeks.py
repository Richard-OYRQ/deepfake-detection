# -*- coding: utf-8 -*-
"""生成《近两周工作汇报·详细版》（2026年11月8日–22日）。"""
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

OUT = r"E:\deepfake\研究文档\20261122_近两周工作汇报_详细版.docx"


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
r = p.add_run("近两周工作汇报")
set_font(r, 17, True, ea="黑体")
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("（课题三 · 自训练深度伪造检测模型 · 2026年11月8日–22日 · 详细版）")
set_font(r, 10, ea="楷体", color=(0x66, 0x66, 0x66))
doc.add_paragraph()


def head(text):
    h = doc.add_paragraph()
    h.paragraph_format.space_before = Pt(8)
    h.paragraph_format.space_after = Pt(3)
    r = h.add_run(text)
    set_font(r, 13, True, ea="黑体", color=(0x1F, 0x3B, 0x63))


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
para("近两周围绕课题三（自训练模型进行深度伪造检测）完成三件大事：其一，"
     "完成 9 组消融实验（唯一变量、三卷同考），把阶段3的实验空间全部打穿；"
     "其二，搭建 B 站真实数据批量采集流水线，入库 402 条中文短视频真实样本，"
     "训练池扩充至 3755 条并新冻结第三考卷；其三，形成完整的三考卷评估体系与"
     "消融记录台账。核心成果：当前最佳模型 M5 三卷成绩 75.0% / 83.9% / 98.0%，"
     "其中错杀真实（把真人误判为伪造）比基线下降 60%。")

head("二、实验线：9 组消融全景")
para("全部实验遵循同一口径：同一训练配置（EfficientNet-B0、AdamW lr=1e-4 余弦退火、"
     "batch 32、30 轮早停、真伪×家族加权采样）、同一三张冻结考卷评分、每次只改一个变量。")
table(["实验", "唯一变量", "考卷1(160)", "考卷2(174)", "考卷3(100)", "结论"],
      [["M2 基线", "—", "71.2%（错杀45/漏1）", "85.6%", "—", "参照基准"],
       ["M3 只训输出层", "冻结特征层", "50.0%（全判伪造）", "—", "—", "✗ 全解冻不可回退"],
       ["M4 相位谱(旧数据)", "+相位谱通道", "68.8%", "82.8%", "—", "✗"],
       ["M5 中文真实扩充", "+300条B站真实", "75.0%（错杀18/漏22）", "83.9%", "98.0%", "✅ 当前最佳"],
       ["M6 相位谱(新数据)", "+相位谱通道", "74.4%", "82.8%", "96.0%", "✗ 频域放弃"],
       ["M7 双流输入", "整脸+局部放大", "69.4%（错杀31/漏18）", "79.9%", "94.0%", "✗"],
       ["M8 频域幅度谱", "+幅度谱通道", "69.4%", "80.5%", "95.0%", "✗ 频域收官"],
       ["集成(3模型)", "投票规则×4", "最优75.6%（全票）", "85.1%", "98.0%", "无显著增益"],
       ["M9 权重调参", "中文真实权重×0.5", "68.8%（错杀33/漏17）", "81.0%", "97.0%", "✗ ×1.0已最优"]],
      [100, 85, 100, 60, 60, 75])

head("三、数据线：B站真实批量采集（402条）")
para("为解决训练池真实侧「中文短视频域」严重不足的问题（此前仅 20 条），搭建全自动"
     "采集流水线：yt-dlp 按 28 个关键词批量发现（生活记录/健身/口播/美妆四方向）→ "
     "三路并行下载（温和限速）→ 四道自动质检（1080p+、抽帧检脸≥2/4、时长15秒-1小时、"
     "标题过滤）→ 内容指纹去重 → 编号入库。三轮共入库 402 条，去向：300 条进训练池"
     "（家族=真实(中文)独立成族，加权采样权重拉满）、100 条随机冻结为第三考试卷、"
     "1 条损坏剔除、1 条重名冲突。训练池由 3455 条扩充至 3755 条。")
para("同时补齐了考试体系：此前「双卷并行评估」只有考卷1实际考过，本周为考卷2写了"
     "通用考试脚本并全部补考，另冻结全新第三考卷（纯 B 站真实域 100 条，防训练同域"
     "虚高的独立检验）。三卷定位：考卷1=自建域核心卷（中文真实+自建换脸双向）；"
     "考卷2=外部公开域泛化卷（8 家族伪造+外部真实）；考卷3=新中文真实域放行卷。")

head("四、关键发现")
para("1. 数据补齐是阶段3最大胜利：错杀真实从 45/80 降至 18/80（-60%），全新第三考卷"
     "放行率 98%——模型真正学会了中文短视频真人。")
para("2. 新痛点浮出水面：漏检自建 inswapper 换脸从 1 条升至 22 条（其中 11 条 5 帧"
     "全票判真）。根因：自建换脸正是用中文真人视频生成的，与 B 站真实同域，"
     "且考卷1伪造侧以 480p 低清为主（69/80），压缩抹掉了换脸伪影——数据先验与现有"
     "骨干都分不开这两类。")
para("3. 架构改造全线负结果：相位谱两次、幅度谱一次、双流一次、集成四种规则、"
     "权重调参一次，均未超越 M5——B0 骨干对频域/多流特征的利用率已到上限。")
para("4. 考卷口径问题（待与老师确认）：考卷1 真伪两侧分辨率失衡（真实 69/80 为"
     "1080p，伪造 69/80 为 480p），在该口径上定义 85% 目标的方法论基础需要讨论。")

head("五、工程与文档")
para("①对比表台账更新至全部 9 组实验；②《阶段3消融记录》《时间表重排》《本周周报》"
     "等 5 份文档成文；③新增训练/考试/采集/质检脚本 40 余个；④目录规范化：约 230 个"
     "历史实验目录归档，根目录由 250 个收敛至 20 个；⑤git 提交 5 次，全部成果留档。")

head("六、下一步（三个层次）")
para("短期（可立即做）：难例加权重训（22 条漏检+18 条错杀加倍权重，约 30 分钟）；"
     "真 Face X-ray 边界线索通道（自监督拼接边界图，区别于已试的局部放大）。")
para("中期（待老师意见）：换更强骨干 Xception（需权衡「轻量级」约束）；inswapper 专用"
     "检测头；伪造侧难例扩充。")
para("口径（需老师拍板）：考卷1 的 85% 目标口径确认；若维持 85%，当前 75.0% 的差距"
     "集中在 inswapper 漏检，需上短期方案后重测。")

doc.save(OUT)
print("已生成:", OUT)
