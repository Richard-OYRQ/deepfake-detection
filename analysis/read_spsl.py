# -*- coding: utf-8 -*-
"""提取 SPSL 中译本方法节文本，核对相位谱计算细节。"""
import fitz

doc = fitz.open(r"E:\DeepFake\研究文档\SPSL_translated_cn.pdf")
print("pages:", len(doc))
full = ""
for i in range(len(doc)):
    full += doc[i].get_text() + "\n"
# 找方法节关键词
import re
idx = full.find("方法")
print("总字符:", len(full))
for kw in ["相位", "phase", "傅里叶", "Fourier", "四通道", "4通道"]:
    for m in re.finditer(kw, full):
        s = max(0, m.start() - 120)
        print(f"--- [{kw}] ---")
        print(full[s:m.start() + 200].replace("\n", " "))
        break
