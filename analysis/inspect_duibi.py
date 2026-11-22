# -*- coding: utf-8 -*-
"""查看《论文实验设置对比表》docx 的表格结构，定位本项目实测列。"""
from docx import Document

doc = Document(r"E:\DeepFake\研究文档\20261111_论文实验设置对比表.docx")
print("段落数:", len(doc.paragraphs), "| 表格数:", len(doc.tables))
for ti, tb in enumerate(doc.tables):
    hdr = [c.text.strip() for c in tb.rows[0].cells]
    print(f"\n===== 表{ti} 行数 {len(tb.rows)} 列数 {len(tb.columns)} =====")
    print("表头:", hdr)
    for ri in range(1, min(4, len(tb.rows))):
        row = [c.text.strip()[:40] for c in tb.rows[ri].cells]
        print(f"  行{ri}:", row)
