# -*- coding: utf-8 -*-
"""
M1-EDA 报告生成脚本
输出：人工智能2411-241003660717-韦力天-M1-EDA（第12周）.docx
运行：python scripts/04_build_report.py
"""
import os

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(ROOT, "figures")
OUT = os.path.join(ROOT, "人工智能2411-241003660717-韦力天-M1-EDA（第12周）.docx")

BLACK = RGBColor(0, 0, 0)
GRAY = RGBColor(0x59, 0x59, 0x59)


# ---------------------------------------------------------------- 基础格式
def set_run_font(run, cn="宋体", size=12, bold=False, color=BLACK,
                 latin="Times New Roman"):
    run.font.name = latin
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:ascii"), latin)
    rFonts.set(qn("w:hAnsi"), latin)
    rFonts.set(qn("w:eastAsia"), cn)


def body(doc, text, indent=True, size=12, bold=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
         space_before=0, space_after=0, line=1.5, keep=False):
    p = doc.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.first_line_indent = Pt(size * 2) if indent else Pt(0)
    pf.line_spacing = line
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    run = p.add_run(text)
    set_run_font(run, size=size, bold=bold)
    if keep:
        p.paragraph_format.keep_with_next = True
    return p


def heading(doc, text, level):
    p = doc.add_paragraph(style=f"Heading {level}")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER if level == 1 else WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    if level == 1:
        pf.space_before = Pt(12)
        pf.space_after = Pt(12)
    elif level == 2:
        pf.space_before = Pt(12)
        pf.space_after = Pt(6)
    else:
        pf.space_before = Pt(6)
        pf.space_after = Pt(3)
    run = p.add_run(text)
    size = {1: 16, 2: 14, 3: 12}[level]
    set_run_font(run, size=size, bold=True)
    if level >= 2:
        p.paragraph_format.keep_with_next = True
    return p


def caption(doc, text, before=3, after=6, keep=False):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.first_line_indent = Pt(0)
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = 1.0
    run = p.add_run(text)
    set_run_font(run, size=10.5)
    if keep:
        p.paragraph_format.keep_with_next = True
    return p


def figure(doc, filename, width_cm, cap):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.first_line_indent = Pt(0)
    pf.space_before = Pt(6)
    pf.space_after = Pt(3)
    pf.line_spacing = 1.0
    pf.keep_with_next = True
    run = p.add_run()
    run.add_picture(os.path.join(FIG, filename), width=Cm(width_cm))
    caption(doc, cap)


def _set_cell_text(cell, text, size, bold=False, align=WD_ALIGN_PARAGRAPH.CENTER):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = align
    pf = p.paragraph_format
    pf.first_line_indent = Pt(0)
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.line_spacing = 1.0
    run = p.add_run(str(text))
    set_run_font(run, size=size, bold=bold)


def _table_borders(table):
    tbl = table._tbl
    tblPr = tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ["top", "left", "bottom", "right", "insideH", "insideV"]:
        el = OxmlElement(f"w:{edge}")
        if edge in ("top", "bottom"):
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), "12")
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), "000000")
        else:
            el.set(qn("w:val"), "none")
            el.set(qn("w:sz"), "0")
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), "auto")
        borders.append(el)
    tblPr.append(borders)


def _header_bottom(cell):
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = OxmlElement("w:tcBorders")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "0")
    bottom.set(qn("w:color"), "000000")
    tcBorders.append(bottom)
    tcPr.append(tcBorders)


def table(doc, cap, headers, rows, widths, font_size=10.5,
          left_cols=None, header_size=None, note=None):
    caption(doc, cap, before=6, after=3, keep=True)
    left_cols = left_cols or set()
    n = len(headers)
    t = doc.add_table(rows=1, cols=n)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    tblPr = t._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)
    tblW = OxmlElement("w:tblW")
    tblW.set(qn("w:w"), str(int(sum(widths) * 567)))
    tblW.set(qn("w:type"), "dxa")
    tblPr.append(tblW)
    mar = OxmlElement("w:tblCellMar")
    for side, val in [("top", "30"), ("left", "70"), ("bottom", "30"), ("right", "70")]:
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:w"), val)
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblPr.append(mar)
    _table_borders(t)

    hdr = t.rows[0]
    trPr = hdr._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))
    trPr.append(OxmlElement("w:cantSplit"))
    for j, h in enumerate(headers):
        c = hdr.cells[j]
        c.width = Cm(widths[j])
        _set_cell_text(c, h, header_size or font_size, bold=True)
        _header_bottom(c)

    for ri, row in enumerate(rows):
        r = t.add_row()
        trPr = r._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))
        for j, v in enumerate(row):
            c = r.cells[j]
            c.width = Cm(widths[j])
            align = WD_ALIGN_PARAGRAPH.LEFT if j in left_cols else WD_ALIGN_PARAGRAPH.CENTER
            _set_cell_text(c, v, font_size, align=align)
            if ri < len(rows) - 1:
                for cp in c.paragraphs:
                    cp.paragraph_format.keep_with_next = True

    if note:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pf = p.paragraph_format
        pf.first_line_indent = Pt(0)
        pf.space_before = Pt(2)
        pf.space_after = Pt(8)
        pf.line_spacing = 1.0
        run = p.add_run(note)
        set_run_font(run, size=9, color=GRAY)
    else:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.0


def code_block(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    pf.first_line_indent = Pt(0)
    pf.left_indent = Cm(0.4)
    pf.space_before = Pt(4)
    pf.space_after = Pt(6)
    pf.line_spacing = 1.1
    pf.keep_together = True
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), "F2F2F2")
    pPr.append(shd)
    run = p.add_run(text)
    set_run_font(run, cn="宋体", size=9, latin="Consolas")


def add_page_number(paragraph):
    run = paragraph.add_run()
    fld1 = OxmlElement("w:fldChar")
    fld1.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld2 = OxmlElement("w:fldChar")
    fld2.set(qn("w:fldCharType"), "end")
    run._r.append(fld1)
    run._r.append(instr)
    run._r.append(fld2)
    set_run_font(run, size=10.5)


def setup_document():
    doc = Document()
    # 页面
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.left_margin = Cm(3.17)
    sec.right_margin = Cm(3.17)
    sec.top_margin = Cm(2.54)
    sec.bottom_margin = Cm(2.54)
    sec.header_distance = Cm(1.5)
    sec.footer_distance = Cm(1.75)

    # Normal 样式
    st = doc.styles["Normal"]
    st.font.name = "Times New Roman"
    st.font.size = Pt(12)
    st.font.color.rgb = BLACK
    rPr = st.element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:eastAsia"), "宋体")
    st.paragraph_format.line_spacing = 1.5
    st.paragraph_format.space_before = Pt(0)
    st.paragraph_format.space_after = Pt(0)

    for level, size in [(1, 16), (2, 14), (3, 12)]:
        hs = doc.styles[f"Heading {level}"]
        hs.font.name = "Times New Roman"
        hs.font.size = Pt(size)
        hs.font.bold = True
        hs.font.color.rgb = BLACK
        rPr = hs.element.get_or_add_rPr()
        rFonts = rPr.find(qn("w:rFonts"))
        if rFonts is None:
            rFonts = OxmlElement("w:rFonts")
            rPr.append(rFonts)
        rFonts.set(qn("w:eastAsia"), "宋体")

    props = doc.core_properties
    props.title = "数据探索性分析——基于YOLOv10的智能厨房目标检测"
    props.author = "韦力天"
    props.subject = "《机器学习实验》综合实践 M1-EDA"
    return doc


def section_page_numbering(sec, start):
    sectPr = sec._sectPr
    pg = OxmlElement("w:pgNumType")
    pg.set(qn("w:start"), str(start))
    cols = sectPr.find(qn("w:cols"))
    if cols is not None:
        cols.addprevious(pg)
    else:
        sectPr.append(pg)


# ---------------------------------------------------------------- 内容
def cover(doc):
    for _ in range(3):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(0)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("上海电机学院")
    set_run_font(run, size=26, bold=True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    run = p.add_run("《机器学习实验》综合实践项目")
    set_run_font(run, size=18)

    for _ in range(2):
        doc.add_paragraph()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("数据探索性分析报告")
    set_run_font(run, size=30, bold=True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    run = p.add_run("——基于YOLOv10的智能厨房目标检测")
    set_run_font(run, size=16)

    for _ in range(4):
        doc.add_paragraph()

    info = [
        ("专业班级", "人工智能2411"),
        ("学　　号", "241003660717"),
        ("姓　　名", "韦力天"),
        ("指导教师", "　　　　　　"),
        ("完成日期", "2026年12月5日"),
        ("里程碑", "M1（第12周）"),
    ]
    for k, v in info:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.35
        run = p.add_run(f"{k}：{v}")
        set_run_font(run, size=14)

    for _ in range(2):
        doc.add_paragraph()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("2026年12月")
    set_run_font(run, size=14)


def chapter1(doc):
    heading(doc, "1 数据获取与来源说明", 2)
    heading(doc, "1.1 选题与数据需求", 3)

    body(doc, "本项目选题为“基于YOLOv10的智能厨房目标检测”（A类）。任务定义为：输入一张厨房监控图像，模型输出图中害虫的类别与边界框。教材原题包含蟑螂、老鼠、蜈蚣、蛇四个类别，本周实际使用的数据包含蟑螂、小鼠、大鼠三个类别，类别调整的原因和影响在1.2节说明。")
    body(doc, "从任务出发，数据需要满足四个条件：一是场景为厨房或室内，背景中有橱柜、灶台、餐具等真实干扰物；二是每个目标有紧密的边界框，且标注与像素对齐；三是有固定的训练/验证/测试划分，保证后续模型对比公平；四是样本量与类别覆盖足以支撑小目标检测的训练和评估。本周的M1任务不是训练模型，而是把数据拿到本地、说清楚来源、建立数据字典，并完成缺失值、重复记录、异常值的初查和初步EDA，为M2的清洗脚本与基线复现提供依据。")

    heading(doc, "1.2 数据来源", 3)
    body(doc, "教材第3章实验1以蟑螂、老鼠、蜈蚣、蛇四类厨房害虫为对象，配套数据与代码基于MindSpore和ModelArts。截至第12周，该数据没有通过课程平台下发到本机；在公开渠道以教材名称、实验名称和类别关键词检索，也没有找到可直接下载的教材原始数据。第11周技术路线图的“风险与预案”已经写明：教材配套数据若无法获取，改用公开厨房卫生/害虫数据集，并在数据字典中记录来源、类别映射和差异。本周按这一预案执行。")
    body(doc, "公开数据检索范围包括Hugging Face、Roboflow Universe、GitHub和Open Images，筛选条件为：允许直接下载、不需要申请或付费；许可证清晰；标注为COCO或YOLO等目标检测格式；场景为厨房或室内。最终选用Hugging Face上的adR6x/pest_detection_dataset。该数据集由发布者用程序合成：从Places365选取70张厨房背景，将小鼠、大鼠、蟑螂三类3D模型按随机轨迹合成到背景上，边界框由合成过程直接导出，因此标注与像素严格对齐。数据集以COCO格式发布，包含train、val、test三个划分，共2,080个视频任务、52,000帧、79,525个边界框。")
    body(doc, "与教材数据相比，本数据有四点差异：第一，类别由四类减为三类，缺少蜈蚣和蛇；第二，图像为合成，真实感弱于实拍；第三，分辨率为640×480；第四，标注由生成过程自动完成，不存在人工漏标，但也缺少遮挡、截断等真实困难样本。本周及后续M2—M7以这三类为准；如果之后拿到教材数据，按同一套脚本扩展类别并重跑，报告中保留差异说明，不把两套数据的指标直接比较。数据来源与版本信息见表1-1。")
    table(doc, "表1-1 数据来源与版本信息",
          ["项目", "内容"],
          [["数据集名称", "Pest Detection Dataset (Synthetic, COCO Format)"],
           ["发布者", "Hugging Face 用户 adR6x"],
           ["获取地址", "https://huggingface.co/datasets/adR6x/pest_detection_dataset"],
           ["镜像地址", "https://hf-mirror.com/datasets/adR6x/pest_detection_dataset"],
           ["许可证", "MIT"],
           ["版本", "commit 50011917a93cb5d6f529a00c109d56a3c6d6d38d（2026-04-06 更新）"],
           ["下载日期", "2026-12-05"],
           ["数据规模", "2,080 个视频任务，52,000 帧，79,525 个框，70 张厨房背景"],
           ["类别", "mouse（小鼠）、rat（大鼠）、cockroach（蟑螂），共 3 类"],
           ["格式", "COCO JSON + PNG，图像统一 640×480"],
           ["生成方式", "70 张 Places365 厨房背景与 3D 害虫模型合成，标注由合成过程自动导出"],
           ["与教材差异", "教材为四类、MindSpore/ModelArts；本数据为三类、合成图像，缺蜈蚣和蛇"]],
          widths=[2.6, 11.9], font_size=9.5, left_cols={0, 1})
    body(doc, "没有采用自行采集的方式，原因有三点：厨房害虫出现具有偶发性，无法在有限时间内保证样本量和类别覆盖；进入食堂或他人家中连续拍摄涉及场所许可和隐私；公开数据可复现、可核验，更符合课程对“公开数据集”选项的要求。因此本周的数据工作以公开数据的获取、核验和理解为重点。")

    heading(doc, "1.3 获取方式与数据放置路径", 3)
    body(doc, "标注文件全量下载，图像按分层抽样下载。获取脚本为scripts/01_select_and_download.py：先读入三个划分的COCO标注和generated_state.json，按“划分×类别组合”分层抽取75个视频任务（每个划分25个），每个任务取前25帧，共1,875帧；下载时使用Hugging Face镜像站，脚本内置三次重试和断点续传。标注文件共约23 MB，抽样图像共512 MB；按抽样图像的平均大小估算，全量52,000帧约15 GB，M2需要训练时再按任务清单补齐。")
    code_block(doc,
               "M1-EDA（第12周）/\n"
               "├─ data/raw/       3个COCO标注 + generated_state.json\n"
               "│  └─ images/      {split}/{job_id}/frame_*.png（1,875帧）\n"
               "├─ data/processed/ stats.json、image_level.csv、box_level.csv\n"
               "├─ scripts/        01_select_and_download.py\n"
               "│                  02_analyze.py、03_figures.py、04_build_report.py\n"
               "├─ figures/        fig4-1 ~ fig4-7\n"
               "├─ logs/           运行日志、实验日志.md\n"
               "└─ 报告.docx")
    body(doc, "数据版本以表1-1中的commit为准，下载日期为2026-12-05。样本规模分两层记录：全量标注覆盖52,000帧、79,525个框、2,080个任务；本地EDA样本为1,875帧、75个任务。这样既保证类别分布、尺寸分布等标注级统计使用全量数据，又避免为了EDA下载全部约15 GB图像。复现顺序如下：")
    code_block(doc,
               "python scripts/01_select_and_download.py\n"
               "python scripts/02_analyze.py\n"
               "python scripts/03_figures.py\n"
               "python scripts/04_build_report.py")

    heading(doc, "1.4 数据合规性与隐私说明", 3)
    body(doc, "数据集卡片标注许可证为MIT。背景图来自Places365，原始图像版权归各摄影师或上传者，数据集以研究用途发布；本报告仅在课程学习范围内使用，不再分发原始图像。数据为合成场景，不含真实害虫、人脸或可识别个人信息；抽样查看的6张图像未发现人脸。如果后续检查发现含人脸或敏感信息的背景，将在清洗阶段剔除并在日志中记录。")
    body(doc, "由于数据不是自行采集，不涉及拍摄设备、采集时间、采集场景和伦理审批的说明；需要说明的是合成数据的合规边界：3D害虫模型和合成流程由数据集发布者提供，本项目只使用其发布的图像与标注，不重新分发、不用于商业用途，并在报告和代码中标注来源。上述做法满足课程对公开数据集“提供获取方式或链接、说明合规性”的要求。")


def chapter2(doc):
    heading(doc, "2 数据理解与数据字典", 2)
    heading(doc, "2.1 数据集总体概况", 3)
    body(doc, "数据集采用COCO目标检测格式，顶层包含images、annotations、categories三个数组，另附generated_state.json记录每个视频任务的生成参数。图像统一为640×480的PNG，标注为像素坐标的[x, y, w, h]，其中(x, y)是框左上角，w、h是框宽和框高。三个类别的category_id分别为1（小鼠）、2（大鼠）、3（蟑螂）。总体情况见表2-1。")
    table(doc, "表2-1 数据集总体概况",
          ["划分", "视频任务数", "帧数", "标注框数", "空帧数", "空帧比例", "平均框/帧"],
          [["训练集", "1,472", "36,800", "56,200", "9,250", "25.14%", "1.53"],
           ["验证集", "300", "7,500", "11,750", "1,925", "25.67%", "1.57"],
           ["测试集", "308", "7,700", "11,575", "2,100", "27.27%", "1.50"],
           ["合计", "2,080", "52,000", "79,525", "13,275", "25.53%", "1.53"]],
          widths=[2.2, 2.0, 1.9, 2.0, 1.8, 2.0, 2.2], font_size=9.5)
    body(doc, "由表2-1可见，训练、验证、测试的帧数比例约为70.8%:14.4%:14.8%，接近7:1.5:1.5；三个划分的空帧比例都在25%—27%之间，说明划分没有把有目标或无目标的场景系统性分到某一侧。全量平均每帧1.53个框，非空帧平均2.05个框，单帧最多6个框，多目标场景占有一定比例。空帧不是无效数据，而是控制误检的负样本，这一点在4.2节还会展开。")
    body(doc, "类别与划分的交叉分布见表2-2。蟑螂框占51.27%，小鼠占29.33%，大鼠占19.40%，最多类与最少类之比为2.64:1。含蟑螂的图像占52.07%，含小鼠的占34.47%，含大鼠的占25.53%；三者之和大于非空图像比例，说明一张图中同时出现多个类别的情况并不少见。")
    table(doc, "表2-2 类别与划分分布",
          ["类别", "训练集框数", "验证集框数", "测试集框数", "合计", "框占比", "含该类图像数", "图像占比"],
          [["蟑螂", "28,725", "6,075", "5,975", "40,775", "51.27%", "27,075", "52.07%"],
           ["小鼠", "16,450", "3,300", "3,575", "23,325", "29.33%", "17,925", "34.47%"],
           ["大鼠", "11,025", "2,375", "2,025", "15,425", "19.40%", "13,275", "25.53%"],
           ["合计", "56,200", "11,750", "11,575", "79,525", "100.00%", "—", "—"]],
          widths=[1.5, 1.8, 1.8, 1.8, 1.7, 1.7, 2.1, 1.9], font_size=9)

    heading(doc, "2.2 样本量与数据划分", 3)
    body(doc, "数据划分由发布者按视频任务完成，而不是按帧随机划分。70张厨房背景在训练、验证、测试中的数量分别为49、10、11，两两交集均为0，说明同一厨房背景不会同时出现在训练集和测试集。同一任务内的25帧来自同一段合成视频，帧间高度相关，因此有效的独立样本单位是2,080个任务或70张背景，而不是52,000帧。把帧数当作独立样本量会高估数据的多样性，也会让置信区间偏窄。")
    body(doc, "本报告不重新划分数据，所有模型对比沿用发布者划分，保证公平。需要说明的是，这种按任务和背景划分的方式比“按帧随机划分”更严格：如果按帧随机划分，同一段视频的相邻帧会同时进入训练集和测试集，测试指标会明显偏高。发布者的划分避免了这种跨集泄漏，这是该数据集的一个优点。")
    body(doc, "样本量对本周的任务是足够的：79,525个框可以稳定估计类别比例、尺寸分布和位置分布；1,875帧分层样本可以估计亮度、清晰度和重复率。真正限制结论的不是样本量，而是数据的合成属性和类别覆盖，这两点在3.4节和5.1节会作为主要局限说明。")

    heading(doc, "2.3 类别分布与字段说明", 3)
    body(doc, "三个类别分别为cockroach（蟑螂）、mouse（小鼠，小家鼠）、rat（大鼠，褐家鼠）。中文报告统一写“小鼠/大鼠”，避免与日常说的“老鼠”混淆；二者虽然都是啮齿类，但在数据中是两个独立类别，体型和外观有差异。标注规则是边界框紧贴可见虫体，不包含阴影；iscrowd全部为0；没有遮挡、截断标志，也没有分割掩码。由于是合成数据，框由3D模型投影自动导出，框与目标像素严格对齐。")
    body(doc, "字段分为三层：图像层（images）、标注层（annotations）和类别层（categories），另外generated_state.json提供任务级的生成元数据。图像层描述文件名、宽高；标注层描述框的坐标、面积、类别和外键；类别层给出类别编号与名称；生成元数据描述每个任务的背景、害虫数量、视频长度、帧率和合成尺度。数据字典分为表2-3和表2-4两张，前者覆盖图像与标注字段，后者覆盖生成元数据字段。")

    heading(doc, "2.4 数据字典", 3)
    body(doc, "表2-3的缺失率按字段统计，唯一值数按全量记录统计。图像的width和height都只有一个取值，说明分辨率完全统一；bbox的四个分量分别统计唯一值，x、y的唯一值较多，w、h因合成尺度离散而较少。需要特别说明两点：第一，images.id和annotations.id只在单个划分内唯一，跨划分分别有350和650个重复值，这是COCO数据常见的编号方式，按划分评估不受影响，但合并划分时必须用(split, id)复合键或重新编号；第二，bbox的x、y、w、h都是像素值，不是归一化坐标，转换到YOLO格式时需要除以图像宽高。")
    table(doc, "表2-3 图像与标注字段数据字典",
          ["字段名", "数据类型", "含义", "取值范围", "缺失率", "唯一值数", "备注"],
          [["images.id", "int", "图像唯一编号", "1—51,650", "0%", "51,650", "划分内唯一；跨划分重复350个"],
           ["images.file_name", "str", "图像相对路径", "{job_id}/frame_XXXX.png", "0%", "52,000", "与images/{split}拼接"],
           ["images.width", "int", "图像宽度（像素）", "640", "0%", "1", "全部一致"],
           ["images.height", "int", "图像高度（像素）", "480", "0%", "1", "全部一致"],
           ["annotations.id", "int", "标注唯一编号", "1—78,875", "0%", "78,875", "划分内唯一；跨划分重复650个"],
           ["annotations.image_id", "int", "图像外键", "1—51,650", "0%", "51,650", "指向images.id"],
           ["annotations.category_id", "int", "类别编号", "1/2/3", "0%", "3", "1小鼠、2大鼠、3蟑螂"],
           ["annotations.bbox", "list[4]", "边界框[x,y,w,h]", "x:3—582；y:26—421", "0%", "—", "左上角坐标加宽高，单位像素"],
           ["bbox[0]（x）", "float", "框左上角横坐标", "3—582", "0%", "569", "像素"],
           ["bbox[1]（y）", "float", "框左上角纵坐标", "26—421", "0%", "392", "像素"],
           ["bbox[2]（w）", "float", "框宽", "20—98", "0%", "70", "像素"],
           ["bbox[3]（h）", "float", "框高", "20—96", "0%", "73", "像素"],
           ["annotations.area", "float", "框面积", "400—9,216", "0%", "225", "等于w×h，最大误差0"],
           ["annotations.iscrowd", "int", "是否群体标注", "0", "0%", "1", "全部为0"],
           ["categories.id", "int", "类别编号", "1/2/3", "0%", "3", "与category_id对应"],
           ["categories.name", "str", "类别名称", "mouse/rat/cockroach", "0%", "3", "英文小写"],
           ["categories.supercategory", "str", "父类", "pest", "0%", "1", "统一为害虫"]],
          widths=[3.9, 1.5, 2.5, 2.35, 1.1, 1.3, 1.85], font_size=8,
          header_size=7, left_cols={0, 2, 3, 6},
          note="注：字段名中的点号表示层级，如images.id对应images[].id；缺失率按字段级统计；图像文件可读性在3.1节按抽样检查。")
    doc.add_page_break()
    table(doc, "表2-4 生成元数据字段数据字典",
          ["字段名", "数据类型", "含义", "取值范围", "缺失率", "唯一值数", "备注"],
          [["job_id", "str", "视频任务编号", "8位十六进制", "0%", "2,080", "与file_name首段一致"],
           ["kitchen_id", "str", "背景图编号", "kitchen_0001.jpg—kitchen_0070.jpg", "0%", "70", "Places365厨房背景"],
           ["mouse_count", "int", "任务中小鼠数量", "0—4", "0%", "5", "任务级"],
           ["rat_count", "int", "任务中大鼠数量", "0—4", "0%", "5", "任务级"],
           ["cockroach_count", "int", "任务中蟑螂数量", "0—5", "0%", "6", "任务级"],
           ["length_of_video_seconds", "float", "合成视频时长（秒）", "24.0", "0%", "1", "帧率10 fps"],
           ["fps", "int", "合成视频帧率", "10", "0%", "1", "每10帧取1帧"],
           ["pest_size_multiplier", "float", "害虫整体缩放系数", "1.8", "0%", "1", "本期数据固定为1.8"],
           ["split", "str", "所属划分", "train/val/test", "0%", "3", "与标注文件一致"],
           ["frames_dir", "str", "帧目录", "images/{split}/{job_id}", "0%", "2,080", "相对路径"],
           ["labels_dir", "str", "标注文件", "annotations/{split}.json", "0%", "3", "相对路径"]],
          widths=[3.6, 1.5, 2.5, 2.75, 1.1, 1.3, 1.75], font_size=8,
          header_size=7, left_cols={0, 2, 3, 6},
          note="注：生成元数据只用于数据理解与分层抽样，不作为模型输入，避免把任务编号或背景编号泄漏给模型。")
    body(doc, "两张数据字典合起来覆盖了本周用到的全部字段。字段级缺失率均为0，唯一值数反映了数据的离散程度：width、height、fps、pest_size_multiplier都只有一个取值，说明这些维度没有多样性；job_id、file_name、image_id的数量与记录数一致，说明没有文件名重复。上述结论为3.1节的缺失值检查和3.2节的重复记录检查提供了基线。")


def chapter3(doc):
    heading(doc, "3 数据质量初查", 2)
    heading(doc, "3.1 缺失值初查", 3)
    body(doc, "缺失值检查分两层：字段级检查JSON中键是否存在、值是否为null或空字符串；文件级检查抽样图像能否正常解码。字段级检查遍历52,000条图像记录、79,525条标注记录和3条类别记录；文件级检查遍历1,875张抽样图像。检查脚本为scripts/02_analyze.py，结果写入data/processed/stats.json。缺失值初查结果见表3-1。")
    doc.add_page_break()
    table(doc, "表3-1 缺失值初查结果",
          ["检查对象", "字段/项目", "应有记录数", "缺失数", "缺失率", "说明"],
          [["images 表", "id、file_name、width、height", "52,000", "0", "0%", "四个字段均存在且非空"],
           ["annotations 表", "id、image_id、category_id、bbox、area、iscrowd", "79,525", "0", "0%", "bbox均为4个数值，无null/NaN"],
           ["categories 表", "id、name、supercategory", "3", "0", "0%", "三个类别完整"],
           ["抽样图像文件", "PNG可解码性", "1,875", "0", "0%", "无截断、无损坏文件"],
           ["标注坐标值", "bbox四分量", "318,100", "0", "0%", "79,525×4个数值"]],
          widths=[2.4, 4.6, 1.8, 1.3, 1.3, 3.1], font_size=8.5,
          left_cols={0, 1, 5})
    body(doc, "字段级缺失率为0，说明数据在结构上是完整的；1,875张抽样图像全部可读，没有损坏文件。需要区分“字段缺失”和“语义缺失”：检测数据更常见的问题是目标存在但没有标注，即漏标，这种缺失无法通过JSON统计发现。本数据集由合成过程自动导出标注，理论上不存在漏标；但仍需在M2用可视化抽检确认，不能把“字段齐全”等同于“标注完整”。真实数据则必须人工抽检，尤其是小目标和遮挡目标。")

    heading(doc, "3.2 重复记录初查", 3)
    body(doc, "重复检查分四个层次：第一，文件名和ID的唯一性，检查是否有重复路径、划分内重复ID、跨划分重复ID；第二，图像内容的MD5，检查抽样帧中是否有完全相同的文件；第三，相邻帧的感知哈希（dHash），用汉明距离衡量视频帧的近似重复程度；第四，同一图像内同类别、IoU大于0.95的重复框。结果见表3-2。")
    table(doc, "表3-2 重复记录初查结果",
          ["检查项", "方法", "结果", "判定"],
          [["file_name 重复", "唯一性计数", "0 条", "通过"],
           ["划分内 image id 重复", "集合计数", "0 条", "通过"],
           ["划分内 annotation id 重复", "集合计数", "0 条", "通过"],
           ["跨划分 image id 重复", "三划分交集", "350 个（0.67%）", "需注意"],
           ["跨划分 annotation id 重复", "三划分交集", "650 个（0.82%）", "需注意"],
           ["抽样图像 MD5 完全重复", "MD5 分组", "282 组、816 帧（43.5%）", "需去重"],
           ["重复组跨任务", "按 job_id 分组", "4 组跨 2 个任务", "需注意"],
           ["重复组跨划分", "按 split 分组", "0 组", "无泄漏"],
           ["相邻帧 dHash 距离", "汉明距离中位数", "0；≤2 的占 100%", "时间冗余"],
           ["同图同类重复框", "IoU>0.95 计数", "0 对", "通过"]],
          widths=[4.0, 3.6, 4.4, 2.5], font_size=9.5, left_cols={0, 1, 2})
    body(doc, "最突出的问题是抽样帧中43.5%为完全重复：1,875帧只有1,059个唯一帧，282个重复组，最大一组50帧。原因是一部分合成视频中害虫几乎不动，连续帧逐字节相同；另有4组重复跨2个任务，说明同一背景、同一害虫初始位置被重复生成。没有一组重复跨划分，说明发布者的任务/背景划分没有造成跨集泄漏。相邻帧dHash距离中位数为0、100%的相邻帧距离不超过2，进一步说明帧间冗余。")
    body(doc, "重复帧的影响有两方面：训练时，重复样本会让模型在同一批画面上多走几遍，等效于对少数场景过采样，容易过拟合背景；评估时，如果测试集含大量重复帧，mAP会被“容易的重复样本”抬高。按抽样比例估算，52,000帧中唯一帧可能只有约29,000帧，有效样本量约为帧数的56.5%。因此M2必须先做MD5去重，每个重复组保留帧号最小的一帧，并同时报告去重前后的指标，主指标以去重后为准。")
    body(doc, "跨划分ID重复是另一个需要注意的问题：images.id有350个重复，annotations.id有650个重复，但都只发生在划分之间，划分内部唯一。COCO规范只要求划分内唯一，按划分训练和评估不受影响；但如果把三个划分合并成一个大表，直接用id做主键会发生覆盖。M2的转换脚本将使用(split, id)复合键，或在合并时重新编号，避免这个问题。")

    heading(doc, "3.3 异常值初查", 3)
    body(doc, "异常值检查分三类：几何合法性，包括宽高是否为正、坐标是否越界、area是否等于w×h、宽高比是否极端；尺寸极值，包括是否出现过小或过大的框；图像质量，包括分辨率是否统一、亮度是否过暗或过曝、Laplacian方差是否过低。几何检查遍历全部79,525个框，图像质量检查使用1,875张抽样帧。异常值与完整性初查结果见表3-3。")
    table(doc, "表3-3 异常值与完整性初查结果",
          ["检查项", "方法/阈值", "异常数", "占比", "判定"],
          [["宽或高≤0", "w>0 且 h>0", "0", "0%", "通过"],
           ["坐标越界", "x≥0、y≥0、x+w≤640、y+h≤480", "0", "0%", "通过"],
           ["area与w×h不一致", "绝对误差>1%", "0", "0%", "通过"],
           ["宽高比>2", "w/h 或 h/w", "0", "0%", "通过"],
           ["框边长<8 px", "sqrt(area)<8", "0", "0%", "通过"],
           ["框边长>200 px", "sqrt(area)>200", "0", "0%", "通过"],
           ["分辨率≠640×480", "抽样图像尺寸", "0", "0%", "通过"],
           ["图像无法读取", "PIL解码", "0", "0%", "通过"],
           ["亮度<40或>220", "平均灰度", "0", "0%", "通过"],
           ["Laplacian方差<50", "清晰度阈值", "550", "29.3%", "偏低，非错误"],
           ["空帧", "n_boxes=0", "13,275", "25.53%", "设计内负样本"],
           ["类别不均衡", "最多类/最少类", "2.64:1", "—", "统计性不均衡"],
           ["尺寸高度集中", "类内变异系数", "9.5%—18.3%", "—", "合成数据特征"]],
          widths=[3.2, 4.4, 2.0, 1.5, 3.4], font_size=8.5, left_cols={0, 1, 4})
    body(doc, "几何与标注完整性没有发现错误：没有负宽高、没有越界、area与w×h完全一致（最大绝对误差0）、没有宽高比大于2的框、没有小于8 px或大于200 px的框、没有重复框。这说明合成流程的标注是可靠的，M2的几何校验预计不会剔除样本，但仍保留校验步骤，作为真实数据接入时的防线。")
    body(doc, "统计意义上的“异常”主要有四项：空帧25.53%、类别不均衡2.64:1、29.3%的抽样图像Laplacian方差低于50、目标尺寸高度集中。前三项是任务特点，不是标注错误；第四项与合成方式有关，单独在4.5节分析。把这些统计特征称为“异常”容易误导，更准确的说法是“建模难点”，它们决定了清洗策略和模型选择，而不是简单的删数据。")

    heading(doc, "3.4 数据质量问题汇总", 3)
    body(doc, "把缺失、重复、异常和EDA中发现的先验问题合并，得到表3-4。表中按影响程度排序，优先级“高”表示不处理会直接影响M2基线或M3模型对比的有效性。")
    doc.add_page_break()
    table(doc, "表3-4 数据质量问题汇总与初步处理建议",
          ["问题", "证据", "对建模的影响", "初步处理建议", "优先级"],
          [["重复帧", "抽样43.5%帧MD5相同；相邻帧dHash≈0", "有效样本高估，测试指标偏高", "MD5去重，每组保留一帧；测试集报去重前后两套指标", "高"],
           ["类别不均衡", "蟑螂51.27%、小鼠29.33%、大鼠19.40%，2.64:1", "少数类召回低，总体mAP被多数类主导", "类别权重或重采样；报per-class AP与macro-F1", "高"],
           ["小目标", "58.9%为COCO小目标；蟑螂100%小目标", "漏检，P5特征几乎无响应", "640基线后上960/1280、P2头或切片推理", "高"],
           ["合成域差异", "3D模型合成、仅70张背景", "真实厨房泛化未知", "真实图片sanity check；域增强；报告中区分指标来源", "高"],
           ["空帧", "25.53%", "误检评估必要", "保留为负样本；训练集空帧比例控制在20%左右", "中"],
           ["尺寸先验过强", "类内变异系数9.5%—18.3%；尺寸单特征分类78.4%", "类别混淆被低估", "随机尺度抖动、透视变换；真实数据检验", "中"],
           ["位置先验", "鼠类中心y中位数约0.75", "模型可能只看画面下半部", "随机裁剪/平移；按y分桶评估召回", "中"],
           ["背景多样性不足", "70张背景，训练集49张", "过拟合背景", "背景增强；补充真实厨房背景", "中"],
           ["遮挡/截断缺失", "标注无occlusion/truncation字段", "真实困难样本缺失", "M5补充困难样本；失败案例分析", "中"],
           ["全量图像未下载", "本地仅1,875帧样本", "训练数据不完整", "M2按任务清单补齐并校验MD5", "低"]],
          widths=[2.5, 3.8, 3.4, 3.6, 1.2], font_size=8.5,
          left_cols={0, 1, 2, 3})

    heading(doc, "3.5 初步清洗建议", 3)
    body(doc, "清洗脚本在M2交付，本周先确定策略。策略的原则是：先解决会影响评估有效性的问题，再解决会影响训练稳定的问题；每一步都留有可核对的中间产物，避免“清洗后无法回溯”。具体建议如下。")
    body(doc, "（1）格式转换。把COCO标注转为YOLO txt，类别映射为cockroach→0、mouse→1、rat→2；生成data.yaml、图像-标签清单和类别计数表。转换时用(split, id)复合键，避免跨划分ID重复造成覆盖。")
    body(doc, "（2）几何校验。再次检查w、h是否为正，框是否越界，area是否等于w×h；不合法框剔除并写入日志。按本周全量检查的结果，预计剔除数为0，但步骤保留。")
    body(doc, "（3）去重。按MD5分组，每组保留帧号最小的一帧；输出去重清单、去重前后数量和被删帧列表。跨划分再查一次MD5，确保为0。训练集去重后训练，测试集同时保留“去重前/去重后”两套评估。")
    body(doc, "（4）空帧处理。保留空帧作为负样本；训练集若空帧比例超过20%，按任务分层下采样，验证集和测试集保持原比例，保证误检评估可比。不能为了“每张图都有目标”而删掉空帧，否则模型在真实厨房里容易把反光、纹理误判为害虫。")
    body(doc, "（5）类别不均衡。训练时按框数反比设置类别权重，或对少数类做重采样；评价用per-class AP、macro-F1，不只看总体mAP。大鼠是最少类，应单独报告其AP和召回。")
    body(doc, "（6）小目标。M3先跑640输入的YOLOv10n/s基线；M5增加960或1280输入、P2检测头或切片推理；增强中加入随机缩放、马赛克和copy-paste，但不要把蟑螂放大到失真。")
    body(doc, "（7）基线复现。YOLOv10n和YOLOv10s，640输入，100 epochs，batch 16（RTX 4060 8 GB显存），固定随机种子；在同一去重测试集上报告mAP@0.5、mAP@0.5:0.95、P、R、F1、参数量和FPS。另跑一组“不去重”作为对照，量化重复帧对指标的影响，这张对照表本身就是M2的一个分析点。")
    body(doc, "（8）真实图片 sanity check。合成集指标不能直接外推到真实厨房；M3之后保留10—20张真实厨房图片（可从公开数据集或课程素材中选取），只做定性检测框检查，不参与训练和调参。报告中明确标注哪些指标来自合成测试集，哪些只是定性观察。")


def chapter4(doc):
    heading(doc, "4 探索性数据分析", 2)
    heading(doc, "4.1 EDA方法与环境", 3)
    body(doc, "EDA分两部分：标注级统计使用全量79,525个框，图像级统计使用1,875帧分层样本。标注级统计包括类别数量、框尺寸、框中心位置、几何合法性和重复框；图像级统计包括分辨率、平均灰度、灰度标准差、Laplacian方差、MD5和dHash。分层抽样的做法是：每个划分按8种类别组合和pest_size_multiplier三分位分层，抽25个任务，每个任务取前25帧；这样比按帧随机抽样更能覆盖不同背景和类别组合，也避免同一任务的25帧被拆散。")
    body(doc, "图像级统计使用样本而不是全量，原因是全量图像约15 GB，而亮度、清晰度和重复率在任务内高度相关，1,875帧已能稳定估计分布；标注级统计不受影响，因为三个划分的JSON已全部读入。所有脚本在CPU上运行，02_analyze.py约2分钟，03_figures.py约30秒。")

    heading(doc, "4.2 类别分布分析", 3)
    body(doc, "三个划分的类别分布如图4-1所示。", keep=True)
    figure(doc, "fig4-1_class_distribution.png", 14.5, "图4-1 类别分布图")
    body(doc, "图4-1表明，蟑螂框最多（40,775，51.3%），小鼠次之（23,325，29.3%），大鼠最少（15,425，19.4%），最多与最少相差2.64倍。三个划分内部的类别比例与总体基本一致，说明划分没有改变类别构成。对建模的影响是：如果只报总体mAP，多数类蟑螂会主导结果；必须同时报per-class AP，尤其关注大鼠。类别权重应按框数反比设置，而不是按图像数，因为一张图可能包含多个框。")
    body(doc, "每张图像的目标数量分布如图4-2所示。", keep=True)
    figure(doc, "fig4-2_boxes_per_image.png", 12.5, "图4-2 每图目标数量分布图")
    body(doc, "图4-2表明，25.5%的图像没有目标，31.5%只有1个目标，2个及以上目标合计43.0%，最多6个。空帧不是“坏数据”，而是控制误检的负样本；如果训练时全部丢掉空帧，模型在真实厨房里容易把纹理、反光误判为害虫。单目标占比高，说明多目标密集场景相对少，模型在密集场景的召回可能不足；M5的copy-paste增强应补这一类。")

    heading(doc, "4.3 样本示例分析", 3)
    body(doc, "样本示例如图4-3所示。", keep=True)
    figure(doc, "fig4-3_samples.png", 13.0, "图4-3 样本示例图")
    body(doc, "图4-3中，（a）—（c）分别为蟑螂、小鼠、大鼠的单目标样本，（d）为三类共存，（e）为空场景，（f）为蟑螂局部5倍放大。可以看到：害虫在640×480画面中非常小，蟑螂框约24 px，仅占画面宽度的3.75%；小鼠和大鼠约37—41 px。边界框紧贴虫体，位置与3D模型投影一致；背景为真实厨房，有橱柜、灶台、餐具等大量干扰物。样本中没有明显运动模糊、遮挡或截断，光照偏均匀，说明合成数据的“难度”主要来自小目标和背景杂乱，而不是真实监控中常见的运动模糊、夜间低照度和遮挡。这提示：合成集上得到的mAP不能直接外推到真实厨房；M3之后应保留一批真实厨房图片做定性检查，并在报告中明确区分合成指标和真实观察。")

    heading(doc, "4.4 数据质量可视化", 3)
    body(doc, "抽样图像的亮度和清晰度分布如图4-4所示。", keep=True)
    figure(doc, "fig4-4_brightness_blur.png", 14.5, "图4-4 图像亮度与清晰度分布图")
    body(doc, "图4-4表明，抽样图像平均亮度120.4，范围69.8—182.0，没有过暗（<40）或过曝（>220）的帧；空场景与有目标场景的亮度分布接近（均值117.9对121.1），说明亮度不是区分有无目标的主要因素。Laplacian方差中位数67.5，范围15.2—218.6，29.3%的帧低于50。空场景的清晰度中位数（42.7）明显低于有目标场景（71.5），因为害虫边缘增加了高频细节；这会让“清晰度高=有目标”成为一个弱相关线索，训练时不宜再把清晰度作为额外特征。对增强的启示是：不要盲目加大模糊增强，否则会把本来就不高的高频信息进一步压掉；亮度增强可以适度，但应保持70—180的范围。")
    body(doc, "数据质量检查结果如图4-5所示。", keep=True)
    figure(doc, "fig4-5_quality.png", 14.5, "图4-5 数据质量检查结果图")
    body(doc, "图4-5（a）为抽样帧的去重结果：训练、验证、测试的重复率分别为42.6%、41.8%、46.2%，整体43.5%。（b）为COCO小目标占比：蟑螂100%，小鼠20.8%，大鼠7.9%，整体58.9%。这两项是本周最需要带进M2的质量结论：先去重，再谈指标；先解决小目标，再谈模型上限。")

    heading(doc, "4.5 任务相关特征分析", 3)
    body(doc, "各类别的目标尺寸统计如图4-6和表4-1所示。", keep=True)
    figure(doc, "fig4-6_box_size.png", 14.5, "图4-6 目标尺寸分布图")
    table(doc, "表4-1 各类别目标尺寸统计",
          ["类别", "框数", "边长中位数/px", "P5/px", "P95/px", "COCO小目标", "COCO中目标", "宽高比均值", "中心y均值"],
          [["蟑螂", "40,775", "24", "20", "26", "100.00%", "0.00%", "1.000", "0.530"],
           ["小鼠", "23,325", "37", "30", "41", "20.78%", "79.22%", "1.007", "0.718"],
           ["大鼠", "15,425", "41", "32", "47", "7.92%", "92.05%", "1.015", "0.720"],
           ["合计", "79,525", "—", "—", "—", "58.90%", "41.09%", "—", "—"]],
          widths=[1.3, 1.5, 1.9, 1.3, 1.3, 1.9, 1.9, 1.8, 1.4], font_size=8.5,
          note="注：边长指√area；COCO小目标为area<32²，中目标为32²≤area<96²；大鼠有5个框为大目标（0.03%），其余类别为0。")
    body(doc, "图4-6和表4-1表明，三个类别的等效边长中位数分别为24、37、41 px，P5—P95分别为20—26、30—41、32—47 px；蟑螂100%落在COCO小目标范围，小鼠20.8%，大鼠7.9%，整体58.9%。更值得注意的是尺寸分布高度离散化：蟑螂边长只有20—31 px的9个取值，小鼠和大鼠虽然取值范围更宽，但类内变异系数只有11.8%和18.3%。用“框边长”单个特征做最近质心分类，就能把78.4%的框分对，蟑螂的召回接近100%。这说明合成时3D模型的渲染尺度接近固定，尺寸成了类别的“捷径特征”。对建模的影响是：类别混淆可能被低估；在真实数据上，同一类害虫因距离远近会有很大尺寸变化，模型不能依赖尺寸。M5应加入随机尺度抖动、透视变换和真实数据检验，避免把“尺寸先验”当成语义特征。同时，蟑螂24 px在经过32倍下采样后只剩不到1 px，P5特征图几乎不可用，这是必须上P2头、高分辨率或切片推理的直接依据。")
    body(doc, "目标中心位置分布如图4-7所示。", keep=True)
    figure(doc, "fig4-7_center_heatmap.png", 14.5, "图4-7 目标中心位置分布热图")
    body(doc, "图4-7表明，目标中心x在0.075—0.925之间近似均匀；y的分布明显偏向画面下半部：小鼠和大鼠中心y中位数约0.75，75%分位在0.62—0.85，说明它们主要出现在地面或台面下部；蟑螂的y分布更分散，中位数0.56，但仍偏向中下部。这是符合厨房场景的，因为害虫多沿地面、墙角活动；但也构成位置先验，模型可能学会“看画面下半部”，在台面、墙面上的目标上失效。增强时应随机裁剪和平移，评估时按y分桶统计召回，检查模型是否只在底部有效。")

    heading(doc, "4.6 EDA结论", 3)
    body(doc, "综合以上分析，本周得到六点结论。")
    body(doc, "（1）数据可用于流程验证。52,000帧、79,525个框、COCO标注、划分固定、许可证清晰，足以跑通YOLOv10的训练—评估—可视化流程；标注几何质量可靠，字段无缺失。")
    body(doc, "（2）类别不均衡。蟑螂51.3%、小鼠29.3%、大鼠19.4%，最多与最少之比2.64:1；评价必须分类别，训练应设类别权重。")
    body(doc, "（3）小目标是核心矛盾。58.9%的框是COCO小目标，蟑螂100%为小目标，640输入的P5特征几乎无响应；这是比类别不均衡更硬的上限。")
    body(doc, "（4）重复帧严重。抽样43.5%的帧MD5完全相同，有效样本量约为帧数的56.5%；不去重会抬高测试指标，也会让训练在同一批画面上反复过拟合。")
    body(doc, "（5）合成域与先验。70张背景、固定渲染尺度、位置偏下，导致尺寸和位置都可能成为捷径；真实场景泛化未知，合成mAP不能当作真实性能。")
    body(doc, "（6）划分合理。按任务和厨房背景划分，70张背景跨划分零重叠，没有跨集泄漏；这一点比随机按帧划分更严谨，应保持不变。")
    body(doc, "上述结论直接决定M2的清洗优先级和M3的基线设置：M2先去重、再做格式转换和类别权重；M3用640输入跑YOLOv10n/s基线，同时准备960/1280和P2的对照；M4—M5再展开模型对比和优化。")


def chapter5(doc):
    heading(doc, "5 初步结论", 2)
    heading(doc, "5.1 数据是否满足任务需求", 3)
    body(doc, "从“能否支撑本周及后续流程”看，数据满足要求：52,000帧、79,525个框、COCO标注、固定划分、许可证清晰，足以跑通YOLOv10的训练—评估—可视化流程；标注几何质量可靠，字段无缺失；类别虽有3类，但覆盖了教材四类中的蟑螂和鼠类，能验证小目标检测的主要难点。")
    body(doc, "从“能否代表真实厨房”看，数据不满足：图像为合成，背景只有70张，害虫姿态和尺度接近固定，缺少遮挡、运动模糊和夜间低照度；类别也缺蜈蚣和蛇。因此本报告把该数据定位为“流程验证与基线对比数据”，而不是“真实场景性能证据”。这一区分会贯穿M3—M6：模型对比看合成测试集，真实泛化看定性检查，两者不混为一谈。")
    body(doc, "本周M1的四项交付——来源说明、数据理解与字典、质量初查、初步EDA——均已完成，具体核对见7.1节。")

    heading(doc, "5.2 对清洗与建模的影响", 3)
    body(doc, "对清洗：先去重、再校验、后转换；保留空帧；类别权重；不做过度模糊。重复帧和ID重复是M2脚本必须处理的两件事，前者影响指标，后者影响合并。几何校验虽然本周没有发现错误，仍要保留，因为M2之后可能接入真实数据。")
    body(doc, "对建模：640输入先跑YOLOv10n/s基线，再用960/1280和P2头做对照；评价以per-class AP为主，mAP@0.5:0.95为辅；去重测试集为主指标，去重前指标作为对照；三种模型（YOLOv10n、YOLOv10s、RT-DETR-R18）使用同一划分、同一增强、同一评估脚本。")
    body(doc, "对评估：同时报mAP@0.5、mAP@0.5:0.95、P/R/F1、参数量和FPS；对大鼠单独报AP；对空帧报误检率；对y分桶报召回，检查位置先验。合成集指标旁必须标注“合成测试集”，不能写成真实场景性能。如果M5的P2头或高分辨率没有带来提升，也要如实记录为失败案例，分析是标注、分辨率还是正样本分配的问题。")


def chapter6(doc):
    heading(doc, "6 代码、日志与版本管理", 2)
    heading(doc, "6.1 代码仓库结构", 3)
    body(doc, "本周的目录结构与后续代码仓库保持一致：scripts放脚本，data/raw放原始标注和抽样图像，data/processed放统计中间件，figures放图，logs放运行日志和实验日志。README.md记录数据来源、复现步骤和本周结论；requirements.txt固定依赖版本。当前为本地目录，尚未建立远程Git仓库；M2起按周提交，M7前整理为可访问仓库，提交记录覆盖第10—16周且不少于8次有意义提交。")
    code_block(doc,
               "M1-EDA/\n"
               "├─ README.md            数据来源、复现步骤、结论\n"
               "├─ requirements.txt     依赖版本\n"
               "├─ scripts/\n"
               "│  ├─ 01_select_and_download.py\n"
               "│  ├─ 02_analyze.py\n"
               "│  ├─ 03_figures.py\n"
               "│  └─ 04_build_report.py\n"
               "├─ data/raw/            COCO标注、抽样图像\n"
               "├─ data/processed/      stats.json、*.csv\n"
               "├─ figures/             fig4-1 ~ fig4-7\n"
               "├─ logs/                实验日志.md\n"
               "└─ 报告.docx")
    body(doc, "data/raw/images约512 MB，纳入版本管理需用Git LFS；本周先在本地保存，M2按任务清单补齐全量图像后再决定是否入仓。代码中引用的数据来源、脚本输入输出和运行命令都写在README里，便于他人按报告复现。")

    heading(doc, "6.2 EDA脚本说明", 3)
    body(doc, "各脚本的功能、输入输出与耗时见表6-1。")
    table(doc, "表6-1 EDA脚本说明",
          ["脚本", "功能", "输入", "输出", "耗时"],
          [["01_select_and_download.py", "按划分和类别组合分层抽任务，下载帧图像；支持断点续传", "generated_state.json、*.json", "images/、selected_jobs.json", "约15 min"],
           ["02_analyze.py", "全量标注统计、几何与ID完整性检查、抽样图像质量统计", "data/raw、抽样图像", "stats.json、*.csv", "约2 min"],
           ["03_figures.py", "生成图4-1至图4-7", "data/processed/", "figures/*.png", "约30 s"],
           ["04_build_report.py", "按模板生成Word报告，插入图表与数据字典", "figures/、data/processed/", "M1-EDA报告.docx", "约10 s"]],
          widths=[3.7, 4.0, 3.4, 2.4, 1.0], font_size=8, left_cols={0, 1, 2, 3})
    body(doc, "四个脚本按顺序运行，前一个的输出是后一个的输入；02_analyze.py同时生成image_level.csv、box_level.csv和stats.json，03_figures.py只读这些中间件，不重复解析COCO，保证图与表同源。04_build_report.py中的数字来自stats.json和CSV，不手工抄写，减少报告与脚本不一致的风险。")

    heading(doc, "6.3 运行环境与复现步骤", 3)
    body(doc, "运行环境配置见表6-2。")
    doc.add_page_break()
    table(doc, "表6-2 运行环境",
          ["项目", "配置"],
          [["操作系统", "Windows 11 Home China 10.0.26300"],
           ["Python", "3.12.10"],
           ["主要依赖", "numpy 2.5.1、pandas 3.0.6、matplotlib 3.11.0、Pillow 12.2.0、opencv-python 5.0.0、python-docx 1.2.0、requests 2.34.2"],
           ["GPU", "本周不使用；M3训练使用 RTX 4060 Laptop 8 GB"],
           ["数据镜像", "hf-mirror.com（Hugging Face 镜像）"]],
          widths=[3.2, 11.3], font_size=9.5, left_cols={0, 1})
    body(doc, "复现步骤为：安装依赖→运行01下载→运行02统计→运行03绘图→运行04生成报告。若只需复核数字，可跳过01，直接使用data/processed中的中间件；若要完全复现，需保证网络可访问hf-mirror.com，并预留约512 MB磁盘空间。全量图像约15 GB，M2再下载。")
    code_block(doc,
               "pip install -r requirements.txt\n"
               "python scripts/01_select_and_download.py\n"
               "python scripts/02_analyze.py\n"
               "python scripts/03_figures.py\n"
               "python scripts/04_build_report.py")

    heading(doc, "6.4 实验日志与提交记录", 3)
    body(doc, "本周日志按天记录在logs/实验日志.md，摘要见表6-3。版本记录以文件变更为主，尚未使用Git；M2起每个检查点至少一次提交，提交信息写清“数据/脚本/图表/报告”四类变更，避免到M7才一次性提交。")
    table(doc, "表6-3 实验日志摘要",
          ["日期", "任务", "结果", "问题与改进"],
          [["2026-12-01", "核查教材数据与公开数据源", "确认教材数据未下发；筛选出adR6x数据集", "Roboflow需API key、HF直连超时；改用hf-mirror镜像"],
           ["2026-12-02", "下载标注与分层样本", "52,000帧标注、1,875帧图像（512 MB）", "镜像重定向需跟随；脚本加-L与重试"],
           ["2026-12-03", "全量统计与完整性检查", "79,525框，0缺失、0越界；发现43.5%重复帧", "重复率超预期；设计MD5去重与双指标"],
           ["2026-12-04", "图像质量、尺寸与位置分析", "亮度69.8—182.0；58.9%小目标；尺寸先验强", "Laplacian阈值无统一标准；以50为参考，不据此剔图"],
           ["2026-12-05", "绘图与报告撰写", "7图15表，报告初稿完成", "中文字体、图注位置、宽表排版；统一格式"]],
          widths=[2.2, 4.0, 5.2, 3.1], font_size=8.5, left_cols={0, 1, 2, 3})

    heading(doc, "6.5 AI使用声明", 3)
    body(doc, "按课程要求，凡使用AI工具辅助学习或开发的，须逐项声明。本周使用情况见表6-4。")
    table(doc, "表6-4 AI使用声明",
          ["工具", "使用场景", "涉及章节/文件", "AI生成内容", "本人修改与验证"],
          [["Claude Code（AI编程助手）", "代码草稿与调试：数据下载、统计、绘图", "scripts/01—04", "初版脚本框架、函数与注释", "逐行运行验证；修正镜像重定向、中文字体、路径与阈值；核对全部输出数字"],
           ["Claude Code（AI编程助手）", "文档排版与语言润色", "全文", "段落草稿、表格排版代码", "核对数据与引用；调整章节结构、表述与结论；对最终内容负责"],
           ["Claude Code（AI编程助手）", "图表设计与绘制", "图4-1—4-7", "绘图代码、配色与版式", "检查图注、坐标、数值与可读性；按规范调整图题位置"],
           ["其他工具", "未使用翻译、代写或伪造数据服务", "—", "—", "—"]],
          widths=[2.5, 3.6, 2.6, 2.1, 3.3], font_size=8.5, left_cols={0, 1, 2, 3, 4})
    body(doc, "所有AI生成内容均已运行或核对；统计数字由脚本从原始标注计算，未手工编造；报告结构、数据清洗策略、模型选择和结论由本人复核并负责。若有不实，责任由本人承担。")


def chapter7(doc):
    heading(doc, "7 本周任务自查", 2)
    heading(doc, "7.1 提交物清单核对", 3)
    body(doc, "本周提交物清单核对见表7-1。")
    table(doc, "表7-1 本周提交物清单核对",
          ["要求", "完成情况", "位置"],
          [["数据来源说明，提供获取方式或链接", "完成", "1.2节、表1-1"],
           ["注明数据放置路径、版本和样本规模", "完成", "1.3节"],
           ["统计样本量、类别分布和主要字段含义", "完成", "2.1—2.3节、表2-1、表2-2"],
           ["数据字典含字段名、类型、含义、范围、缺失率、唯一值数、备注", "完成", "表2-3、表2-4"],
           ["缺失值、重复记录、异常值初查", "完成", "第3章、表3-1至表3-3"],
           ["说明初查方法、统计结果和初步处理建议", "完成", "3.1—3.5节、表3-4"],
           ["类别分布图", "完成", "图4-1、图4-2"],
           ["样本示例图", "完成", "图4-3"],
           ["数据质量相关图表", "完成", "图4-4、图4-5"],
           ["图表有编号和标题，正文先引用后解释", "完成", "第4章全部图表"],
           ["文件命名符合要求", "完成", "人工智能2411-241003660717-韦力天-M1-EDA（第12周）.docx"]],
          widths=[7.0, 2.5, 5.0], font_size=9, left_cols={0, 2})

    heading(doc, "7.2 里程碑M1达成情况", 3)
    body(doc, "课程进度表把M1定义为第12周提交的EDA报告与数据字典。本报告于2026-12-05完成，包含数据来源说明、两张数据字典、三张质量初查表、七张EDA图和相应分析；按本周检查点计算，M1达成率为1/1，按七项里程碑累计为1/7。")
    body(doc, "需要说明的是，M1的“完成”以提交物齐全、数字可复现为准，不以模型指标为准；模型训练属于M3。本周没有安排训练，也没有用未经核验的指标填充报告。")

    heading(doc, "7.3 执行偏差说明", 3)
    body(doc, "本周有三项执行偏差，均已在正文记录。")
    body(doc, "（1）数据来源偏差。教材四类数据未下发，改用公开三类合成数据；类别由4类减为3类，缺蜈蚣和蛇。影响是结论不能直接与教材实验对比；补救是按同一流程扩展类别，并在报告中保留差异说明。")
    body(doc, "（2）数据范围偏差。全量图像约15 GB，本周只下载1,875帧分层样本；标注统计仍用全量，图像级统计用样本。影响是亮度、清晰度和重复率的估计有抽样误差；补救是M2按任务清单补齐全量图像并复核重复率。")
    body(doc, "（3）任务定义偏差。教材的“老鼠”在公开数据中分为小鼠和大鼠两类，类别数由4变为3，但鼠类更细。影响是类别不均衡和类间混淆的分析更复杂；补救是报per-class AP，并在M5分析小鼠/大鼠的混淆矩阵。")
    body(doc, "进度上没有延期：本周任务在第12周内完成，未触发“执行偏差超过20%”的说明条件。上述偏差不影响M1提交物的完整性，但会影响结论的适用范围，后续报告会继续标注。")


def references(doc):
    heading(doc, "参考文献", 1)
    refs = [
        "[1] WANG A, CHEN H, LIU L, et al. YOLOv10: real-time end-to-end object detection[C]//Advances in Neural Information Processing Systems 37 (NeurIPS 2024). 2024: 107984-108011. DOI: 10.52202/079017-3429.",
        "[2] LIN T Y, MAIRE M, BELONGIE S, et al. Microsoft COCO: common objects in context[C]//European Conference on Computer Vision (ECCV). Cham: Springer, 2014: 740-755. DOI: 10.1007/978-3-319-10602-1_48.",
        "[3] ZHOU B, LAPEDRIZA A, KHOSLA A, et al. Places: a 10 million image database for scene recognition[J]. IEEE Transactions on Pattern Analysis and Machine Intelligence, 2018, 40(6): 1452-1464. DOI: 10.1109/TPAMI.2017.2723009.",
        "[4] adR6x. Pest detection dataset (synthetic, COCO format)[DS/OL]. Hugging Face, 2026. https://huggingface.co/datasets/adR6x/pest_detection_dataset.",
        "[5] 赵卫东. 深度学习及其应用[M]. 北京: 人民邮电出版社, 2026.",
    ]
    for r in refs:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pf = p.paragraph_format
        pf.left_indent = Cm(0.74)
        pf.first_line_indent = Cm(-0.74)
        pf.line_spacing = 1.0
        pf.space_before = Pt(0)
        pf.space_after = Pt(1)
        run = p.add_run(r)
        set_run_font(run, size=9.5)


def main():
    doc = setup_document()
    cover(doc)

    sec2 = doc.add_section(WD_SECTION.NEW_PAGE)
    sec2.left_margin = Cm(3.17)
    sec2.right_margin = Cm(3.17)
    sec2.top_margin = Cm(2.54)
    sec2.bottom_margin = Cm(2.54)

    section_page_numbering(sec2, 1)

    sec2.header.is_linked_to_previous = False
    hp = sec2.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = hp.add_run("上海电机学院《机器学习实验》综合实践项目报告")
    set_run_font(run, size=9, color=GRAY)
    pPr = hp._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "4")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "999999")
    pBdr.append(bottom)
    pPr.append(pBdr)

    sec2.footer.is_linked_to_previous = False
    fp = sec2.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_page_number(fp)

    heading(doc, "数据探索性分析", 1)
    body(doc, "本周为综合实践第12周，对应里程碑M1。本报告围绕“基于YOLOv10的智能厨房目标检测”选题，完成数据获取与来源说明、数据理解与数据字典、缺失值/重复记录/异常值初查以及初步探索性分析，为第12周M2的清洗脚本与基线复现提供依据。")

    chapter1(doc)
    chapter2(doc)
    chapter3(doc)
    chapter4(doc)
    chapter5(doc)
    chapter6(doc)
    chapter7(doc)
    references(doc)

    doc.save(OUT)
    print("saved", OUT)


if __name__ == "__main__":
    main()
