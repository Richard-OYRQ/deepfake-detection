# -*- coding: utf-8 -*-
"""生成《论文实验设置对比表》——6 篇调研论文 + 本项目基线的横向对比。
数据来源：arXiv 摘要（已核实 ID）+ 领域已知论文报告值；不确定处标注【待核对】。"""
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor, Cm

OUT = r"E:\deepfake\研究文档\20261111_论文实验设置对比表.docx"


def set_font(run, size=9, bold=False, ea="宋体", color=None):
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
sec = doc.sections[0]
sec.orientation = WD_ORIENT.LANDSCAPE
sec.page_width = Cm(29.7)
sec.page_height = Cm(21.0)
sec.left_margin = sec.right_margin = Cm(1.5)
sec.top_margin = sec.bottom_margin = Cm(1.5)

p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("论文实验设置对比表（伪造检测模型架构升级调研）")
set_font(r, 15, True, ea="黑体")
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("2026年11月11日 · 2026-12-27 更新台账（M12 骨干 A/B、M13/M14 数据线三连成绩入表）")
set_font(r, 9, ea="楷体", color=(0x66, 0x66, 0x66))
doc.add_paragraph()

header = ["论文 / 出处", "预处理", "网络与输入", "训练配置", "FF++ c23 成绩",
          "跨库泛化", "可借鉴点", "本项目实测（台账）"]
rows = [
    ["本项目基线\n（对照行）", "insightface 检测 → 人脸1.4倍框+颈部裁剪 → 256 缓存 → 224×224 随机裁剪",
     "EfficientNet-B0 预训练 + 全解冻微调；5帧/视频多数投票",
     "AdamW lr=1e-4 + 余弦退火；batch 32；30轮早停；真伪×家族加权采样",
     "—（留出集 71.2%、验证 81.8%）", "—", "—", "留出集 71.2%（2026-11-10 基线）"],
    ["对照实验·只训输出层\n（本课题 A/B）", "与基线同口径",
     "EfficientNet-B0 冻结特征层 + 只训输出层；5帧/视频多数投票",
     "与基线同配置（AdamW lr=1e-4 余弦退火；batch 32；早停）",
     "—（验证 71.8%）", "—", "回应老师“只换输出层上限低”点评",
     "留出集 50.0%（160条全判伪造：抓对80/错杀80/漏0）；全解冻 71.2% → 全解冻微调是教特征层认中文短视频人脸的关键，-21.2pp（2026-11-20）"],
    ["相位谱四通道·SPSL\n（本课题改造）", "与基线同口径 + 灰度图DFT相位→空间相位图作第4通道（RGBP）",
     "EfficientNet-B0 首层3→4通道（第4通道用RGB权重均值初始化）+ 全解冻",
     "与基线同配置",
     "—", "—", "SPSL 相位谱输入改造（理论克制 insWapper 上采样伪影）",
     "✗ 两次A/B全负：旧数据 68.8%/82.8%；新数据(M6) 74.4%/82.8%/96.0% 仍低于RGB对照组(75.0%/83.9%/98.0%)；正式放弃（2026-11-22）"],
    ["中文真实数据扩充·M5\n（本课题数据实验）", "B站批量采集300条入训练池，冻结100条为第三考卷",
     "EfficientNet-B0 全解冻（与基线同配置）", "与基线同配置",
     "—", "—", "真实侧域补齐（老师问题①的落实）",
     "考卷1 75.0%（错杀真实45→18、漏检inswapper 1→22）；考卷2 83.9%；考卷3(新) 放行98%——真实侧大胜，inswapper漏检成为新痛点（2026-11-22）"],
    ["双流输入·M7\n（Face X-ray 思路）", "整脸+局部放大两路并行（同口径）",
     "共享 B0 特征层 + 拼接分类头", "与基线同配置",
     "—", "—", "边界线索双流（论文优先级1）",
     "✗ 69.4%/79.9%/94.0%：漏检22→18 但错杀18→31，得不偿失，负结果（2026-11-22）"],
    ["频域幅度谱·M8\n（F3-Net 简化）", "log|FFT| 幅度谱作第4通道（RGBM）",
     "B0 首层 3→4 通道 + 全解冻", "与基线同配置",
     "—", "—", "频域幅度谱分支（最后一张频域牌）",
     "✗ 69.4%/80.5%/95.0% 全线低于对照；频域三连全负（相位×2+幅度×1），频域路线收官（2026-11-22）"],
    ["采样权重调参·M9\n（数据平衡实验）", "真实(中文)族采样权重 ×0.5",
     "与 M5 同模型同配置", "仅改采样权重",
     "—", "—", "漏检/错杀平衡点搜索",
     "✗ 68.8%/81.0%/97.0%：降权后错杀18→33（回归严格），M5 的 ×1.0 已是最优平衡点（2026-11-22）"],
    ["分辨率均衡增广·M10\n（抗捷径实验）", "训练随机降采样50%（25-70%尺度）",
     "与 M5 同模型同配置", "仅加 RandomDownscale",
     "—", "—", "堵\"分辨率=真伪\"隐性捷径",
     "△ 考卷1 75.0%打平（错杀17/漏23）；考卷2 80.5%回退。漏检未改善→分辨率捷径理论证伪，漏检是内容级混淆（2026-11-29）"],
    ["剧集清洗·M11\n（数据质量实验）", "剔除《雍正王朝》精讲119条+考卷3换血25条",
     "与 M5 同配置", "CN有效样本 300→181",
     "—", "—", "人工抽查发现的剧集噪声清洗",
     "✗ 66.9%/83.9%/95.0%：CN训练量210→125，错杀18→33。结论=剧集是噪声但更是真实人脸训练量，当前量下弊大于利；M5新口径考卷3仍98%→水分质疑不成立（2026-11-29）"],
    ["骨干替换 A/B·M12\n（本课题架构实验）", "与 M5 同口径（人脸1.4倍框+颈部裁剪 → 224×224）",
     "Xception / ConvNeXt-T / DINOv2-S 三种骨干替换 B0，全解冻；5帧/视频多数投票",
     "与 M5 同配置（AdamW lr=1e-4 余弦退火；batch 32；30轮早停）",
     "—（验证 80.9% / 77.4% / 69.9%）", "—", "换骨干上限摸底（FF++ 论文用 Xception 有先例）",
     "留出集 Xception 72.5% / ConvNeXt-T 73.8% / DINOv2-S 50.0%；考卷2 84.5% / 77.6% / 70.7%；考卷3(全真实放行) 98.0% / 95.0% / 40.0%。Xception 考卷2 反超 M5(+0.6pp)、考卷3 打平、留出-2.5pp，互有胜负，可作集成候选；DINOv2-S 全解冻全新训练仍崩盘：第1轮起验证钉在 66.7%（=验证集伪造占比 66.1%），留出/考卷2 全判伪造、考卷3 错杀 60%——ViT 小数据无 warmup 训练不稳，“验证好≠泛化好”再现（2026-12-02）"],
    ["剔除低质后重训·M13基线\n（数据配比极限实验）", "与 M5 同口径；训练池剔除300条低质B站中文真实后仅 2420 条（真实配比 2/10→1/9）",
     "EfficientNet-B0 全解冻（与 M5 同配置）", "与 M5 同配置",
     "—（验证 77.2%，=伪造占比 71.8%+5.4pp）", "—", "真实配比失衡的极限测试（老师问题①的数据侧）",
     "✗ 62.5%/77.0%/8.0%：留出真实 25.0%、考卷2真实 32.0%、考卷3放行仅8条——真实侧全面崩盘，伪造侧反升（留出fake 100%、考卷2fake 95.2%）；“验证≈伪造占比”崩盘指纹再现，验证集伪造占比71.8%掩护伪偏向早停（2026-12-27）"],
    ["入池重训·M13完整版\n（新基线，数据实验）", "训练池 7954 条：+ForgeryNet真实3500（官方标签全真实）+DF-VAE伪造1000（三扰动档453/452/95）；全池按族分层 6:2:2 重划分（4772/1592/1590）",
     "EfficientNet-B0 全解冻（与 M5 同配置）", "与 M5 同配置",
     "—（验证 88.1%，验证集真实占比52.9%后盲区消失）", "—", "真实基数+配比是主杠杆；跨人种真实泛化实证",
     "△ 71.9%/79.9%/92.0%（新基线）：考卷3 从8%→92%，而训练池内没有任何中文真实——真实配比修复即恢复中文真实识别，证伪“必须用同人种真实训练”；仍差M5 -3.1/-4.0/-6.0pp，缺口在留出真实侧（70.0% vs 77.5%）与考卷2伪造侧（79.0% vs 89.5%）（2026-12-27）"],
    ["CHN-DF试入 A/B·M14\n（预注册止损实验）", "M13完整版 + CHN-DF真伪各500试入（新族“CHN-DF真实/伪造”；伪造侧4纯视觉方法各125，tts/纯音频篡改按官方元数据排除）",
     "EfficientNet-B0 全解冻（与 M13完整版同配置）", "与 M5 同配置",
     "—（验证 87.6%）", "—", "低清中文样本的价值检验；预注册止损线纪律",
     "✗ 70.0%/83.3%/91.0%：留出回退-1.9pp，触发预设“回退≥1pp整族退出”止损线，已退出；真实侧受损（留出real 62.5%、考卷2real 64.0%）、伪造侧受益（考卷2fake 91.1%）——224裁剪低清口播真实样本干扰真实判别；中文线改走高质量重采（2026-12-27）"],
    ["FaceForensics++\nRossler 等 / ICCV 2019\narXiv 1901.08971",
     "人脸检测（Dlib HOG）→ 1.3倍框裁剪 → 缩放 299×299（Xception 输入）",
     "Xception（ImageNet 预训练）全微调",
     "Adam【lr 待核对】；batch 32；约 10 轮",
     "95.73%（二分类，论文报告值）", "—", "评测协议：人脸裁剪预处理 + 逐视频聚合（我们已采用）",
     "✓ 已借鉴人脸裁剪：整帧 50.0% → 裁剪 71.2%（+21.2pp）"],
    ["MesoNet\nAfchar 等 / WIFS 2018\narXiv 1809.00888",
     "人脸检测后直接输入（尺寸较小）",
     "自建浅层网络 Meso-4 / MesoInception-4（参数约 2.8万）",
     "浅层训练、无需预训练权重",
     "未在 FF++ 全面评测（早期数据集上 ~95%）", "—", "轻量化结构参考：参数极少、推理快",
     "待实验"],
    ["F3-Net\nQian 等 / ECCV 2020\narXiv 2007.09355",
     "人脸裁剪（与 FF++ 类似）",
     "Xception 变体 + 频域分解 FAD + 局部频域统计 LFS + MixBlock 融合",
     "【细节待核对】",
     "97.52%（论文报告值）", "优于纯 RGB 方法", "频域幅度谱分支设计——我们阶段3改造首选",
     "待实验（频域分支，优先级 2）"],
    ["SPSL\nLiu 等 / CVPR 2021\n（CVF open access）",
     "人脸裁剪 + 相位谱（DFT 相位）作输入",
     "浅层 CNN（仅 2 个卷积块，参数少）",
     "【细节待核对】",
     "96.91%（论文报告值）", "跨库泛化显著优于深网络（Celeb-DF/DFDC）", "相位谱输入 + 浅层结构：轻量+泛化双对口",
     "✓ 已开工（2026-11-20，见“相位谱四通道·SPSL”行）"],
    ["Face X-ray\nLi 等 / CVPR 2020\narXiv 1912.13458",
     "人脸图 + 自监督生成“X射线”拼接边界灰度图",
     "HRNet 骨干 + 边界线索双通道输入",
     "【细节待核对】",
     "（论文主要报告 AUC 与跨库成绩）", "跨库泛化著称（不依赖具体伪造痕迹）", "输入结构改造：双流输入的直接依据",
     "待实验（双流输入，优先级 1）"],
    ["CBAM\nWoo 等 / ECCV 2018\narXiv 1807.06521",
     "通用模块，无关预处理",
     "通道注意力 + 空间注意力，可插入任意 CNN 中间层",
     "即插即用、开销可忽略",
     "—（ImageNet 提升约 1–2%）", "—", "注意力模块：B0 中段插入即可做 A/B",
     "待实验（注意力模块）"],
    ["DeeperForensics 挑战优胜方案\n（2020）",
     "DF-1.0 官方扰动增强（压缩/模糊/噪声等 7 类×5 档）",
     "EfficientNet-B0/B1/B2 集成",
     "【细节待核对】",
     "挑战赛第一（DF-1.0 基准）", "—", "我们骨干 B0 有先例；扰动增强直接可做",
     "待实验（扰动增强/集成）"],
]
tb = doc.add_table(rows=1 + len(rows), cols=len(header))
tb.style = "Table Grid"
tb.alignment = WD_TABLE_ALIGNMENT.CENTER
for j, htxt in enumerate(header):
    c = tb.rows[0].cells[j]; c.text = ""
    r = c.paragraphs[0].add_run(htxt); set_font(r, 9, True, ea="黑体"); shade(c)
for i, row in enumerate(rows):
    for j, val in enumerate(row):
        c = tb.rows[i + 1].cells[j]; c.text = ""
        r = c.paragraphs[0].add_run(val); set_font(r, 8.5, ea="宋体")
widths = [2.7, 3.5, 3.9, 3.1, 2.9, 2.9, 3.4, 3.6]
for j, w in enumerate(widths):
    for row in tb.rows:
        row.cells[j].width = Cm(w)

doc.add_paragraph()
p = doc.add_paragraph()
r = p.add_run("说明：①标注【待核对】的数字来自领域常见报告值，精读原文后修正；"
              "②本项目基线行用于逐项对比“别人怎么设、我们怎么设”；"
              "③改造优先级：数据线优先（M13系列证明真实配比是主杠杆，新基线7954条池）"
              "→ 换骨干（M12 已试：Xception≈M5 可集成、ConvNeXt-T 略低、DINOv2-S 崩盘待warmup复测）"
              "→ 双流输入（Face X-ray 依据）→ 频域分支（已三连负收官）"
              "→ 注意力（CBAM）→ 集成（挑战优胜方案）。")
set_font(r, 9, ea="楷体", color=(0x66, 0x66, 0x66))

doc.save(OUT)
print("已生成:", OUT)
