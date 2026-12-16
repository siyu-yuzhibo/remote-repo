# -*- coding: utf-8 -*-
"""
M4/M5 报告排版公共模块（与 M3 报告同一套版式）
==============================================
提供：setup(header_text) 初始化文档与页眉页脚；cover(...) 封面；body/note/heading/caption/
add_table/add_figure/add_code/references/add_page_number 等排版函数。
所有函数直接操作模块级全局 doc。
"""
from __future__ import annotations

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

doc = None  # 模块级当前文档


def set_run_font(run, name="宋体", size=12, bold=False, color=None):
    """设置 run 的中西文字体、字号、加粗与颜色。"""
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    run.bold = bold
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), name)
    if color:
        run.font.color.rgb = RGBColor(*color)


def set_para(p, indent=True, before=0, after=0, line=1.5, align=WD_ALIGN_PARAGRAPH.JUSTIFY):
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line
    pf.first_line_indent = Pt(24) if indent else Pt(0)
    p.alignment = align


def body(text, indent=True, after=0):
    """正文段落：宋体小四、1.5 倍行距、首行缩进 2 字符。"""
    p = doc.add_paragraph()
    set_para(p, indent=indent, after=after)
    r = p.add_run(text)
    set_run_font(r, "宋体", 12)
    return p


def note(text):
    """表下/图下补充说明：小五号灰色字。"""
    p = doc.add_paragraph()
    set_para(p, indent=False, before=2, after=6, line=1.0)
    r = p.add_run(text)
    set_run_font(r, "宋体", 9, color=(80, 80, 80))


def heading(text, level=1, page_break=False, font="黑体"):
    """章节标题：默认黑体，可传 font="宋体"；1 级 16pt、2 级 14pt、3 级 12pt、4 级 11pt。"""
    if page_break:
        doc.add_page_break()
    p = doc.add_heading(level=level)
    p.paragraph_format.space_before = Pt(12 if level == 1 else (8 if level == 2 else 6))
    p.paragraph_format.space_after = Pt(6 if level == 1 else 4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    set_run_font(r, font, 16 if level == 1 else (14 if level == 2 else (12 if level == 3 else 11)),
                 bold=True, color=(0, 0, 0))
    return p


def caption(text, table=False):
    """图表题注：居中、宋体五号。表题在表上方（keep_with_next=True），图题在图下方。"""
    p = doc.add_paragraph(style="Caption")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4 if table else 3)
    p.paragraph_format.space_after = Pt(3 if table else 8)
    p.paragraph_format.keep_with_next = bool(table)
    r = p.add_run(text)
    set_run_font(r, "宋体", 10.5)
    return p


def shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), color)
    shd.set(qn("w:val"), "clear")
    tcPr.append(shd)


def add_table(headers, rows, cap, widths, font_size=8.6, align_center=True):
    """三线感表格：表题在上，表头浅蓝底、跨页重复，行不跨页拆分。

    输入：headers 表头列表；rows 二维数据；cap 表题（含编号）；widths 各列宽 cm；
         font_size 表内字号；align_center 单元格是否居中。
    """
    caption(cap, table=True)
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table.width = Cm(sum(widths))
    tblPr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for tag, val in (("top", 30), ("bottom", 30), ("left", 60), ("right", 60)):
        el = OxmlElement(f"w:{tag}"); el.set(qn("w:w"), str(val)); el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblPr.append(mar)
    hdr = table.rows[0]
    trPr = hdr._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader"); th.set(qn("w:val"), "true"); trPr.append(th)
    for i, h in enumerate(headers):
        cell = hdr.cells[i]
        cell.width = Cm(widths[i])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        shade(cell, "DCE6F1")
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        r = p.add_run(str(h)); set_run_font(r, "宋体", font_size, bold=True)
    for row in rows:
        cells = table.add_row().cells
        trPr2 = table.rows[-1]._tr.get_or_add_trPr()
        trPr2.append(OxmlElement("w:cantSplit"))
        for i, val in enumerate(row):
            cell = cells[i]
            cell.width = Cm(widths[i])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if align_center else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            r = p.add_run(str(val)); set_run_font(r, "宋体", font_size)
    for row in table.rows[:-1]:
        for cell in row.cells:
            for p in cell.paragraphs:
                p.paragraph_format.keep_with_next = True
    doc.add_paragraph().paragraph_format.space_after = Pt(0)
    return table


def add_figure(path, cap, width_cm=14.5):
    """插图：图片居中，图题位于图下方。"""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(path), width=Cm(width_cm))
    caption(cap)


def add_code(lines):
    """等宽字体代码块（浅灰底）。"""
    for line in lines:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.left_indent = Cm(0.4)
        pPr = p._p.get_or_add_pPr()
        shd = OxmlElement("w:shd"); shd.set(qn("w:fill"), "F2F2F2"); pPr.append(shd)
        r = p.add_run(line)
        r.font.name = "Consolas"; r.font.size = Pt(8.4)
        r._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "宋体")


def add_page_number(paragraph):
    run = paragraph.add_run()
    f1 = OxmlElement("w:fldChar"); f1.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = "PAGE"
    f2 = OxmlElement("w:fldChar"); f2.set(qn("w:fldCharType"), "end")
    run._r.append(f1); run._r.append(it); run._r.append(f2)
    set_run_font(run, "宋体", 9)


def setup(header_text: str):
    """初始化 A4 文档、页边距、正文样式、页眉页脚，并返回 doc。"""
    global doc
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.top_margin, sec.bottom_margin = Cm(2.5), Cm(2.4)
    sec.left_margin, sec.right_margin = Cm(2.8), Cm(2.6)
    sec.different_first_page_header_footer = True
    st = doc.styles["Normal"]
    st.font.name = "Times New Roman"; st.font.size = Pt(12)
    st._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    st.paragraph_format.line_spacing = 1.5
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
    hp.text = header_text
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    for r in hp.runs:
        set_run_font(r, "宋体", 9, color=(120, 120, 120))
    pPr = hp._p.get_or_add_pPr()
    bdr = OxmlElement("w:pBdr"); b = OxmlElement("w:bottom")
    b.set(qn("w:val"), "single"); b.set(qn("w:sz"), "4"); b.set(qn("w:space"), "1")
    b.set(qn("w:color"), "BFBFBF"); bdr.append(b); pPr.append(bdr)
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = fp.add_run("第 "); set_run_font(r, "宋体", 9)
    add_page_number(fp)
    r = fp.add_run(" 页"); set_run_font(r, "宋体", 9)
    return doc


def cover(main_title: str, subtitle: str, date_text: str = "2026年12月15日",
          milestone: str = "") -> None:
    """封面：校名、报告主标题、副标题、专业班级/学号/姓名/日期/里程碑、年月。"""
    doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("上海电机学院"); set_run_font(r, "宋体", 28, bold=True)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("《机器学习实验》综合实践项目"); set_run_font(r, "宋体", 18)
    for _ in range(2):
        doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(main_title); set_run_font(r, "黑体", 28, bold=True)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(subtitle); set_run_font(r, "宋体", 17)
    for _ in range(2):
        doc.add_paragraph()
    info = [("专业班级", "人工智能2411"), ("学　　号", "241003660717"),
            ("姓　　名", "韦力天"), ("指导教师", ""), ("完成日期", date_text)]
    if milestone:
        info.append(("里程碑", milestone))
    tbl = doc.add_table(rows=len(info), cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    for i, (k, v) in enumerate(info):
        c0, c1 = tbl.rows[i].cells
        c0.width, c1.width = Cm(3.8), Cm(7.6)
        p0 = c0.paragraphs[0]; p0.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        r0 = p0.add_run(k + "："); set_run_font(r0, "宋体", 14)
        p1 = c1.paragraphs[0]; p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r1 = p1.add_run(v); set_run_font(r1, "宋体", 14)
        pPr = p1._p.get_or_add_pPr()
        pbdr = OxmlElement("w:pBdr"); bottom = OxmlElement("w:bottom")
        bottom.set(qn("w:val"), "single"); bottom.set(qn("w:sz"), "6")
        bottom.set(qn("w:space"), "4"); bottom.set(qn("w:color"), "000000")
        pbdr.append(bottom); pPr.append(pbdr)
        for c in (c0, c1):
            c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            c.paragraphs[0].paragraph_format.space_before = Pt(8)
            c.paragraphs[0].paragraph_format.space_after = Pt(8)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("2026年12月"); set_run_font(r, "宋体", 14)
    doc.add_page_break()


def references(refs: list[str], page_break: bool = True) -> None:
    """参考文献：黑体一级标题 + 宋体五号条目。"""
    heading("参考文献", 1, page_break=page_break)
    for r in refs:
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.line_spacing = 1.4
        p.paragraph_format.space_after = Pt(4)
        run = p.add_run(r); set_run_font(run, "宋体", 10.5)
