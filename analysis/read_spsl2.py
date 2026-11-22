# -*- coding: utf-8 -*-
"""提取 SPSL 3.2 节相位谱计算方法原文。"""
import fitz, re

doc = fitz.open(r"E:\DeepFake\研究文档\SPSL_translated_cn.pdf")
full = "\n".join(p.get_text() for p in doc)
# 定位 3.2 附近
i = full.find("3.2")
if i < 0:
    i = full.find("空间相位")
print(full[i:i + 2600])
