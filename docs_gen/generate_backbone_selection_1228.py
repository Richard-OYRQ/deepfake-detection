# -*- coding: utf-8 -*-
"""生成《骨干选型方案》（2026-12-28）。
内容：骨干比较选型过程（已完成5项尝试+成绩）、候选骨干三大类分类、
选型标准、推荐分档、执行记录（M17进行中）、85%目标组合路径。"""
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

OUT = r"E:\deepfake\研究文档\骨干选型方案_20261228.docx"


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
r = p.add_run("骨干选型方案")
set_font(r, 17, True, ea="黑体")
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("（选题3 自训练模型 · 帧级人脸鉴伪 · 2026年12月28日）")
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


head("一、背景与约束")
para("老师于11月29日指示\"换更新更大的主干\"。本方案梳理截至12月28日的骨干比较选型过程与结果。"
     "本机条件：RTX 5060 Laptop GPU（8GB显存）；训练池8954条（12族，6:2:2划分）；"
     "训练口径：帧级224×224输入、batch 32、AdamW lr=1e-4余弦退火、30轮早停6；"
     "考试制度：四卷（留出集160/考卷2·174/考卷3·100/考卷4·400），双阈值判定"
     "（留出≥70%且考卷4≥75%）。目标：留出集85%。")

head("二、已完成尝试与成绩（过程）")
para("五次骨干相关实验的成绩如下（考卷全部冻结、可比）：")
table(["实验", "骨干类别", "参数", "留出/考卷2/考卷3/考卷4", "结论"],
      [["基线（D1采样）", "现代CNN（复合缩放）", "5.3M", "72.5 / 81.6 / 90.0 / 82.0", "现役基准，41秒/轮"],
       ["M12-Xception", "深度可分离CNN（老经典）", "22.8M", "72.5 / 84.5 / 98.0 / —", "考卷2反超+2.9pp，留出打平→集成候选"],
       ["M12-ConvNeXt-T", "现代CNN（2022）", "28M", "73.8 / 77.6 / 95.0 / —", "留出+1.3但考卷2崩-6.3，整体不如"],
       ["M12/M16-e DINOv2-S", "自监督ViT（2023）", "21M", "57.5 / 73.0 / 53.0 / —", "全解冻微调小数据负结果（warmup后仍弱）"],
       ["冻结特征层对照", "B0只训输出层", "—", "留出50.0（全判伪造）", "全解冻微调是必要的"]],
      [65, 95, 35, 95, 110], 8.5)
para("规律：骨干替换的收益量级约±2个百分点——单靠换骨干到不了85%，但选对骨干可叠加到数据线收益上；"
     "本任务本质是高频局部纹理判别（伪影指纹），CNN局部归纳偏置天然对口。")

head("三、候选骨干分类（三大类）")
table(["类别", "代表骨干", "与帧级鉴伪任务的匹配点", "主要风险"],
      [["现代CNN系", "EfficientNet-B3/V2-S、ConvNeXt-S/V2、ResNet-50、RegNetY-8GF",
        "数据效率高、小数据微调稳、显存友好；2026基准中冻结特征下ConvNeXt为CNN最强",
        "容量增大收益趋平；ConvNeXt-T已现考卷2隐忧"],
       ["自监督/视觉-语言系", "DINOv2/v3、EVA-02、SigLIP 2",
        "特征几何质量好（检索/下游任务强），正确用法=冻结特征+轻头而非全解冻",
        "小数据全解冻已证负结果；最小模型体积偏大；许可需核查（DINOv3自定义许可）"],
       ["人脸领域预训练系", "ArcFace IR-SE-50/100（MS1MV2/WebFace）、AdaFace",
        "领域相关性最强：人脸识别预训练的五官纹理表征与伪影判别直接对口（文献：转移效果=归纳偏置+预训练策略+领域相关性）",
        "112预训练口径需适配224微调；权重获取渠道受限"]],
      [75, 115, 125, 85], 8.5)

head("四、选型标准（四条）")
para("①领域相关性：人脸预训练先验是否对口伪影判别（权重最高）；"
     "②数据效率：5372条训练数据下的收敛稳定性（ViT系在此失分）；"
     "③本机预算：8GB显存全解冻批32的舒适区≤30M参数，ConvNeXt-S为上限；"
     "④管线兼容：224输入、四卷评估脚本（m8_eval_any.py已通用化）、训练时长可承受。")

head("五、推荐分档")
table(["档位", "骨干", "依据"],
      [["A级·优先试", "ArcFace IR-SE-50（M17已开工）→ EfficientNet-B3 → ConvNeXt-S",
        "领域相关性最强 / B0直系升级零风险 / T档留出已+1.3"],
       ["B级·可选对照", "EfficientNetV2-S、ResNet-50、RegNetY-8GF",
        "训练更快 / 老基准底线 / 冻结特征基准好"],
       ["C级·不推荐", "ConvNeXt-B及更大、MobileNetV3等轻量系、纯ViT全解冻",
        "8GB显存批32会OOM / 容量不足 / E组已证小数据不匹配"]],
      [65, 150, 185], 8.5)

head("六、执行记录")
para("M17 ArcFace IR-SE-50 骨干A/B（12月28日晚完成，**负结果**）：权重采用AdaFace作者官方镜像"
     "（HuggingFace minchul/cvlface_adaface_ir50_ms1mv2，IR-50+MS1MV2人脸识别预训练，174.5MB）；"
     "112原生输入+batch64（224输入在8GB显存下批32触顶颠簸，首轮实测54分钟，故改112——与B0的224口径存在分辨率混杂，需注意）；"
     "训练与D1同配置（12族等权采样、lr 1e-4、30轮早停6），第8轮早停：验证钉在0.45~0.52（≈伪造占比44.5%），"
     "\"验证≈伪造占比\"崩盘指纹再现；四卷 50.6/73.6/4.0/59.5（考卷3放行仅4条=96%真实被错杀），双阈值未通过→按规则退出。"
     "评估用通用四卷脚本m8_eval_any.py（新增arcface键，112口径）。")
para("结果汇总：")
table(["实验", "骨干（类别）", "状态", "留出/考卷2/考卷3/考卷4", "判决"],
      [["D1（对照）", "EfficientNet-B0（现代CNN）", "已完成", "72.5 / 81.6 / 90.0 / 82.0", "双阈值通过"],
       ["M17", "ArcFace IR-SE-50（人脸预训练，112输入）", "已完成·负结果", "50.6 / 73.6 / 4.0 / 59.5", "双阈值未通过→退出"],
       ["待做①", "B0+Xception集成", "未开始", "—", "—"],
       ["待做②", "EfficientNet-B3", "未开始", "—", "—"],
       ["待做③", "ArcFace@224+AMP补测（可选）", "未开始", "—", "—"]],
      [50, 110, 40, 120, 60], 8.5)
para("两次负结果（DINOv2-S全解冻、ArcFace-112）指向同一规律：非B0类骨干在本任务小数据+伪影判别设置下"
     "易陷入伪偏向崩盘；B0的224口径+轻量容量是当前最稳配置。骨干线建议收口为\"B0为主+Xception集成验证\"，"
     "数据线继续作主力。")

head("七、85%目标组合路径")
para("骨干（±2pp）+ 采样制度（12族等权已+1.9pp）+ 数据线（历史10~30pp量级：中文样本线、暗光增广、"
     "高清inswapper扩产）+ 集成（B0+Xception互补已见证据）。预计叠加路径："
     "ArcFace若+2~3pp则留出约75%→集成再+1~2pp→数据线继续推→逼近80~85%。")

head("八、参考来源")
para("Ultralytics《最佳图像分类模型》(2026)：ultralytics.com/blog/best-image-classification-models；"
     "SLJoT预训练特征提取器横向基准：seu.ac.lk/sljot/publication/v7n1/SLJoT_V07_Iss01_006.pdf；"
     "CNN/混合/Transformer医学影像分类对比(2026)：springer.com/article/10.1007/s10278-026-02154-0。")

doc.save(OUT)
print("已生成:", OUT)
