# -*- coding: utf-8 -*-
"""
M7 过程材料 Markdown → DOCX 排版库
==================================
输入：materials_src/*.md（支持 #/##/###/#### 标题、- 列表、> 注释、| 表格 |、``` 代码块、![图题](路径) 插图、
      <!-- widths: 1,2,3 --> 指定下一表列宽、<!-- pagebreak --> 分页、**加粗**）
输出：deliverables/02—07/对应 .docx；页眉为材料名，页脚为“第 X 页”。
用法：from mat_lib import render_md; render_md(src_md, out_docx, header_text)
"""
from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

FONT_CN = "宋体"
FONT_EN = "Times New Roman"


def _font(run, size=10.5, bold=False, name=FONT_CN, color=None, mono=False):
    run.font.name = "Consolas" if mono else FONT_EN
    run.font.size = Pt(size)
    run.bold = bold
    rPr = run._element.get_or_add_rPr()
    rPr.rFonts.set(qn("w:eastAsia"), name)
    if color:
        run.font.color.rgb = RGBColor(*color)


def _add_page_number(p):
    run = p.add_run()
    f1 = OxmlElement("w:fldChar"); f1.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = "PAGE"
    f2 = OxmlElement("w:fldChar"); f2.set(qn("w:fldCharType"), "end")
    run._r.append(f1); run._r.append(it); run._r.append(f2)
    _font(run, 9)


def _setup(header_text, margins=(2.3, 2.1, 2.4, 2.2)):
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.top_margin, sec.bottom_margin = Cm(margins[0]), Cm(margins[1])
    sec.left_margin, sec.right_margin = Cm(margins[2]), Cm(margins[3])
    st = doc.styles["Normal"]
    st.font.name = FONT_EN; st.font.size = Pt(10.5)
    st._element.rPr.rFonts.set(qn("w:eastAsia"), FONT_CN)
    st.paragraph_format.line_spacing = 1.25
    st.paragraph_format.space_before = Pt(0)
    st.paragraph_format.space_after = Pt(0)
    for name in ("Heading 1", "Heading 2", "Heading 3", "Heading 4"):
        s = doc.styles[name]
        s.font.color.rgb = RGBColor(0, 0, 0)
        col = s._element.rPr.find(qn("w:color"))
        if col is not None:
            for a in ("themeColor", "themeShade", "themeTint"):
                if qn("w:" + a) in col.attrib:
                    del col.attrib[qn("w:" + a)]
    hp = sec.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = hp.add_run(header_text); _font(r, 9, color=(110, 110, 110))
    pPr = hp._p.get_or_add_pPr()
    bdr = OxmlElement("w:pBdr"); b = OxmlElement("w:bottom")
    b.set(qn("w:val"), "single"); b.set(qn("w:sz"), "4"); b.set(qn("w:space"), "1")
    b.set(qn("w:color"), "BFBFBF"); bdr.append(b); pPr.append(bdr)
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = fp.add_run("第 "); _font(r, 9)
    _add_page_number(fp)
    r = fp.add_run(" 页"); _font(r, 9)
    return doc


def _runs(p, text, size=10.5, bold=False):
    """解析 **加粗** 并写入 runs。"""
    parts = re.split(r"(\*\*[^*]+\*\*)", text)
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            r = p.add_run(part[2:-2]); _font(r, size, bold=True)
        else:
            r = p.add_run(part); _font(r, size, bold=bold)


def _para(doc, text, indent=True, size=10.5, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
          before=0, after=3, line=1.3):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(before); pf.space_after = Pt(after)
    pf.line_spacing = line
    if indent:
        pf.first_line_indent = Pt(21)
    p.alignment = align
    _runs(p, text, size)
    return p


def _heading(doc, text, level):
    p = doc.add_heading(level=level)
    p.paragraph_format.space_before = Pt(12 if level == 1 else (8 if level == 2 else 6))
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    _font(r, {1: 15, 2: 12.5, 3: 11, 4: 10.5}[level], bold=True, name="宋体")
    return p


def _shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd"); shd.set(qn("w:fill"), color); shd.set(qn("w:val"), "clear")
    tcPr.append(shd)


def _table(doc, rows, widths=None, font_size=8.2):
    ncol = len(rows[0])
    avail = 16.0
    if not widths or len(widths) != ncol:
        widths = [avail / ncol] * ncol
    else:
        s = sum(widths)
        widths = [w * avail / s for w in widths]
    table = doc.add_table(rows=1, cols=ncol)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    for i, h in enumerate(rows[0]):
        cell = table.rows[0].cells[i]
        cell.width = Cm(widths[i])
        _shade(cell, "DCE6F1")
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.0
        _runs(p, h.strip(), font_size, bold=True)
    trPr = table.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader"); th.set(qn("w:val"), "true"); trPr.append(th)
    for row in rows[1:]:
        cells = table.add_row().cells
        for i in range(ncol):
            val = row[i].strip() if i < len(row) else ""
            cell = cells[i]
            cell.width = Cm(widths[i])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            _runs(p, val, font_size)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return table


def render_md(src: str | Path, out: str | Path, header_text: str):
    src, out = Path(src), Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    doc = _setup(header_text)
    lines = src.read_text(encoding="utf-8").splitlines()
    i = 0
    pending_widths = None
    while i < len(lines):
        line = lines[i].rstrip()
        s = line.strip()
        if not s:
            i += 1; continue
        if s.startswith("<!-- widths:"):
            m = re.search(r"widths:\s*([0-9.,\s]+)", s)
            if m:
                pending_widths = [float(x) for x in m.group(1).split(",") if x.strip()]
            i += 1; continue
        if s == "<!-- pagebreak -->":
            doc.add_page_break(); i += 1; continue
        if s.startswith("```"):
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                p = doc.add_paragraph()
                p.paragraph_format.space_before = Pt(0); p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.0
                p.paragraph_format.left_indent = Cm(0.3)
                pPr = p._p.get_or_add_pPr()
                shd = OxmlElement("w:shd"); shd.set(qn("w:fill"), "F2F2F2"); pPr.append(shd)
                r = p.add_run(lines[i].rstrip()); _font(r, 8.4, mono=True)
                i += 1
            i += 1
            continue
        if s.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                    rows.append(cells)
                i += 1
            if rows:
                _table(doc, rows, pending_widths)
            pending_widths = None
            continue
        m = re.match(r"!\[([^\]]*)\]\(([^)]+)\)(?:\{width=([0-9.]+)\})?", s)
        if m:
            cap, path, w = m.group(1), m.group(2), m.group(3)
            full = (src.parent / path).resolve() if not Path(path).is_absolute() else Path(path)
            if not full.exists():
                # 允许相对 M7 根目录
                full = (src.parent.parent / path).resolve()
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(4); p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.keep_with_next = True
            p.add_run().add_picture(str(full), width=Cm(float(w) if w else 14.0))
            cp = doc.add_paragraph()
            cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            cp.paragraph_format.space_after = Pt(6)
            r = cp.add_run(cap); _font(r, 9.5, bold=True)
            i += 1; continue
        if s.startswith("#### "):
            _heading(doc, s[5:].strip(), 3); i += 1; continue
        if s.startswith("### "):
            _heading(doc, s[4:].strip(), 2); i += 1; continue
        if s.startswith("## "):
            _heading(doc, s[3:].strip(), 1); i += 1; continue
        if s.startswith("# "):
            p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(6); p.paragraph_format.space_after = Pt(4)
            r = p.add_run(s[2:].strip()); _font(r, 18, bold=True, name="黑体")
            i += 1; continue
        if s.startswith("> "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(2); p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.left_indent = Cm(0.4); p.paragraph_format.line_spacing = 1.2
            _runs(p, s[2:].strip(), 9, bold=False)
            for r in p.runs:
                r.font.color.rgb = RGBColor(80, 80, 80)
            i += 1; continue
        if s.startswith("- "):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.55)
            p.paragraph_format.first_line_indent = Cm(-0.35)
            p.paragraph_format.space_after = Pt(1)
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            _runs(p, "• " + s[2:].strip(), 10.5)
            i += 1; continue
        if s == "---":
            i += 1; continue
        _para(doc, s)
        i += 1
    doc.save(out)
    print("saved:", out)
