# -*- coding: utf-8 -*-
"""
Word 自动目录域更新 + PDF 导出
==============================
输入：deliverables/01_最终报告/人工智能2411-241003660717-韦力天-综合实践项目报告.docx
处理：调用本机 Microsoft Word（COM）打开文档 → 更新目录域（TOC）与全部域 → 重新分页 → 保存 docx → 导出 PDF。
输出：同名 .docx（目录已带页码）与 .pdf（Word 直接导出，保证与 Word 版内容一致）。
说明：需本机安装 Microsoft Office Word 与 pywin32；只处理报告 docx，不修改内容。
运行：python scripts/05_word_update_pdf.py
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import win32com.client

ROOT = Path(__file__).resolve().parent.parent
DOCX = ROOT / "deliverables" / "01_最终报告" / "人工智能2411-241003660717-韦力天-综合实践项目报告.docx"
PDF = DOCX.with_suffix(".pdf")


def main():
    if not DOCX.exists():
        raise FileNotFoundError(DOCX)
    t0 = time.time()
    word = win32com.client.DispatchEx("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    try:
        doc = word.Documents.Open(str(DOCX.resolve()))
        word.ScreenUpdating = False
        # 更新目录（若存在多个目录则逐个更新）与所有域
        n_toc = doc.TablesOfContents.Count
        for i in range(1, n_toc + 1):
            doc.TablesOfContents.Item(i).Update()
        doc.Fields.Update()
        doc.Repaginate()
        pages = doc.ComputeStatistics(2)  # wdStatisticPages
        doc.Save()
        doc.ExportAsFixedFormat(
            OutputFileName=str(PDF.resolve()), ExportFormat=17, OpenAfterExport=False,
            OptimizeFor=0, Range=0, From=1, To=1, Item=0, IncludeDocProps=True,
            KeepIRM=True, CreateBookmarks=1, DocStructureTags=True,
            BitmapMissingFonts=True, UseISO19005_1=False,
        )
        doc.Close(False)
        print(f"updated TOC={n_toc}, pages={pages}, pdf={PDF.name}, {time.time() - t0:.1f}s")
    finally:
        word.Quit()


if __name__ == "__main__":
    sys.exit(main())
