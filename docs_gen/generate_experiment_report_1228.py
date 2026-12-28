# -*- coding: utf-8 -*-
"""生成《实验报告》（选题3交付物，2026-12-28）。
覆盖：数据集构建、模型设计、训练过程、优化记录、性能评估、最终结果分析。"""
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

OUT = r"E:\deepfake\交付物_选题3\实验报告_深度伪造检测_20261228.docx"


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
r = p.add_run("基于自训练 CNN 的视频人脸深度伪造检测")
set_font(r, 17, True, ea="黑体")
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("实验报告（选题3 · 实践项目交付物）")
set_font(r, 12, False, ea="楷体", color=(0x1F, 0x3B, 0x63))
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("2026年12月28日")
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


head("一、项目概述")
para("本项目面向视频人脸深度伪造检测：对输入视频逐帧提取人脸并做真/伪二分类，按多数投票给出视频级结论。"
     "技术路线为自训练轻量 CNN（帧级鉴伪），目标为在留出集（模型从未见过的160条真伪对半样本）上达到85%正确率。"
     "本报告记录数据集构建、模型设计、训练过程、优化迭代与性能评估的全过程。")

head("二、数据集构建")
para("训练池共8954条视频（真实4969 / 伪造3985，12个族），训练/验证/测试按6:2:2划分（5372/1792/1790），"
     "族=按伪造方法或来源划分的类别：")
table(["族", "真伪", "条数", "来源与清晰度"],
      [["真实", "真", "969", "西方影棚/网络（FF++等），1080p/720p为主"],
       ["ForgeryNet真实", "真", "3500", "西方网络视频（官方标签），720p为主"],
       ["CHN-DF真实", "真", "500", "中文口播（浙大），224低清"],
       ["DF-VAE(DF1.0)", "伪", "1190", "西方，多对多换脸+7类扰动×5档"],
       ["FaceShifter", "伪", "950", "西方，表情重演+身份替换（FF++）"],
       ["Face2Face", "伪", "308", "西方，表情重演（FF++）"],
       ["NeuralTextures", "伪", "293", "西方，神经纹理表情重演（FF++）"],
       ["Deepfakes", "伪", "215", "西方，自编码器换脸（FF++）"],
       ["DeepFakeDetection", "伪", "214", "西方，换脸（谷歌DFD）"],
       ["FaceSwap", "伪", "214", "西方，图形学换脸（FF++）"],
       ["自建(inswapper)", "伪", "101", "中文脸消费级换脸（inswapper_128+GFPGAN），480p为主"],
       ["CHN-DF伪造", "伪", "500", "中文口播，4种视觉伪造方法各125，224低清"]],
      [95, 35, 45, 225], 8.5)
para("预处理管线：insightface（buffalo_l）检测最大人脸 → 1.4倍人脸框+向下延伸含面颈裁剪（无脸回退原帧）"
     "→ 短边缩放256缓存JPEG → 训练时224×224随机裁剪+增强（随机翻转、色彩扰动、高斯模糊模拟美颜、"
     "低质量JPEG重编码模拟平台压缩）。每条视频抽取5帧（时长20%~80%均匀分布）参与训练与考试。")
para("考试制度为四张完全冻结的考卷（不参与训练、成绩不可作弊）：")
table(["考卷", "构成", "测什么"],
      [["考卷1·留出集160条", "真80（西方影棚）+ 伪80（自建inswapper）", "总成绩主考卷"],
       ["考卷2·174条", "伪124（7种伪造方法）+ 真50", "多方法检出与错杀"],
       ["考卷3·100条", "全真实（B站手动批次，中文高清）", "错杀专项：全真实放行卷"],
       ["考卷4·400条", "CHN-DF低清中文：真200+伪200（4方法×50）", "低清压力卷"]],
      [90, 165, 125], 8.5)

head("三、模型设计")
para("模型为EfficientNet-B0（约530万参数，ImageNet预训练后全解冻微调）做帧级二分类："
     "输入224×224×3人脸图，输出真/伪二类logits。视频级结论=5帧多数投票（3票及以上判伪造）。"
     "采样采用真伪×家族分层加权（12族等权），保证小族（如自建101条）不被大族淹没。"
     "设计要点：本任务本质是高频局部纹理判别（换脸流水线留下的伪影指纹），"
     "CNN的局部归纳偏置与轻量容量在5372条的小数据上最为匹配（骨干选型见《骨干选型方案》）。")

head("四、训练过程")
para("训练配置：AdamW lr=1e-4 + 余弦退火（T=30）、batch 32、30轮早停（验证6轮不升即停）、"
     "交叉熵损失、随机5帧抽取配合随机裁剪增强多样性。单轮约41秒（RTX 5060 Laptop），完整训练约30分钟。"
     "当前最优配置（M16-d1）训练曲线见 结果文件/训练曲线.png：训练正确率收敛至96%+，验证正确率87.2%，无明显过拟合。")

head("五、优化记录（关键迭代）")
table(["编号", "改动", "效果", "结论"],
      [["M1基线", "整帧输入", "留出50.0%", "整帧噪声太大"],
       ["M1改造", "人脸裁剪输入", "留出71.2%（+21.2pp）", "判别信息集中在人脸局部"],
       ["M5", "加入B站中文真实299条", "75.0/83.9/98.0", "旧冠军；真实侧扩充有效"],
       ["M12", "骨干替换A/B（Xception/ConvNeXt-T/DINOv2-S）", "Xception≈B0、ConvNeXt-T略低、DINOv2-S崩盘", "小数据全解冻ViT不匹配"],
       ["M13基线", "剔除300条低质中文真实", "考卷3 98→8（崩盘）", "真实配比失衡→默认判伪"],
       ["M13完整版", "+ForgeryNet真实3500+DF-VAE伪造1000", "考卷3回92", "配比>人种"],
       ["M14", "CHN-DF各500试入", "留出回退1.9pp", "预注册止损线退出"],
       ["M15", "三修正再试入（无泄题+真实权重20%+划分冻结）", "70.6/79.9/91.0/85.5", "双阈值通过，正式入池"],
       ["M16-d1", "采样改12族等权（真实25%）", "72.5/81.6/90.0/82.0", "当前最优"],
       ["M16-e", "DINOv2-S warmup复测", "57.5/73.0/53.0", "骨干线维持B0"],
       ["M17", "ArcFace IR-SE-50人脸预训练骨干（112输入）", "50.6/73.6/4.0/59.5", "负结果：伪偏向崩盘（验证≈伪造占比），含112分辨率混杂"],
       ["M18", "B0+Xception双模型集成（逐帧概率平均）", "77.5/82.8/99.0/80.5", "当前最优：留出+5.0pp，双偏置互补"]],
      [55, 140, 105, 100], 8.5)
para("方法论要点：所有改动预注册判定规则（止损线：留出回退≥1pp整族退出；双阈值：留出≥70%且考卷4≥75%），"
     "决策全程由数据驱动，负结果同样计入台账。")

head("六、性能评估（当前最优：B0+Xception 集成 M18）")
para("四卷成绩与混淆矩阵（详细图见 结果文件/混淆矩阵_四卷.png）：")
table(["考卷", "样本数", "正确率", "真真实", "漏检(假判真)", "错杀(真判假)", "真伪造"],
      [["考卷1·留出集", "160", "77.5%", "69", "25", "11", "55"],
       ["考卷2", "174", "82.8%", "36", "16", "14", "108"],
       ["考卷3（全真实）", "100", "99.0%", "99", "0", "1", "0"],
       ["考卷4（低清压力）", "400", "80.5%", "183", "61", "17", "139"]],
      [70, 40, 45, 45, 60, 60, 45], 8.5)
para("（各卷真真实/漏检/错杀/真伪造四项细分见 结果文件/混淆矩阵_四卷.csv 与 测试集评估报告.docx。）"
     "分侧解读：集成增益全部来自真实侧——B0（伪造偏置）与Xception（真实偏置）互补，留出真实放行54→69（+15条）；"
     "当前短板有二——①伪造侧检出68.8%（留出），其中15条暗光顽固漏检两模型共同失明；②合成暗光增广（D3）已证治标不治本。")

head("七、最终结果分析")
para("当前最优为B0+Xception双模型集成：留出77.5%（历史新高） / 考卷2 82.8% / 考卷3 99.0%（历史新高） / 考卷4 80.5%，"
     "距85%目标（留出集口径）差7.5个百分点。差距已收敛定位：留出伪造侧检出68.8%，其中15条暗光顽固漏检是已定位的具体盲区"
     "（合成暗光增广治标不治本，需真实暗光伪造数据）。")
para("提升路径（按预期收益排序）：①数据线——中文样本线扩充（历史收益10~30pp量级）、暗光增广（直击15条盲区）、"
     "高清inswapper扩产；②采样制度——12族等权已生效（+1.9pp）；③骨干与集成——ArcFace人脸预训练A/B进行中、"
     "B0+Xception互补集成（考卷2一个81.6一个84.5，互补证据充分）；④以上叠加逼近80~85%。")

head("八、交付物清单")
para("本报告为交付物之一，配套文件：①展示PPT与演示（另行交付）；②模型代码（模型代码/：数据读取、增强、"
     "训练、四卷评估、预测脚本，均带中文注释）；③模型文件（模型文件/best_model.pth，EfficientNet-B0权重，"
     "可配合 predict.py 直接推理）；④结果文件（结果文件/：训练日志、准确率变化记录、混淆矩阵、测试集评估报告）。")

doc.save(OUT)
print("已生成:", OUT)
