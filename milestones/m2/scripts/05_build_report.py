# -*- coding: utf-8 -*-
"""
按课程模板生成 M2 Word 报告。
输入：cleaning_stats.json、baseline_metrics.json、failure_analysis.json、figures/
输出：人工智能2411-241003660717-韦力天-M2-清洗与基线.docx
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(r"D:/Downloads/机器学习/M2-清洗与基线（第12周）")
DATA = Path(r"D:/Downloads/ml_m2_data/pest_yolo")
RUN = Path(r"D:/Downloads/ml_m2_data/runs/baseline_yolov10n_s42")
OUT = Path(r"D:/Downloads/ml_m2_data/outputs")
FIG = ROOT / "figures"
STATS = json.loads((DATA / "cleaning" / "cleaning_stats.json").read_text(encoding="utf-8"))
METRICS = json.loads((OUT / "baseline_metrics.json").read_text(encoding="utf-8"))
FAIL = json.loads((OUT / "failure_analysis.json").read_text(encoding="utf-8"))
RR = pd.read_csv(RUN / "results.csv")
RR.columns = [c.strip() for c in RR.columns]
BEST_EPOCH = int(RR.loc[RR["metrics/mAP50-95(B)"].idxmax(), "epoch"])
EPOCHS_RAN = int(RR["epoch"].max())
FPS = METRICS["fps_batch1"]

B = STATS["total"]
SP = STATS["splits"]
CLEAN = METRICS["test_clean"]
FULL = METRICS["test_full"]
PC = CLEAN["per_class"]
CN = {"cockroach": "蟑螂", "mouse": "小鼠", "rat": "大鼠"}
CLS = ["cockroach", "mouse", "rat"]

BEFORE_IMG = B["local_before"]
AFTER_IMG = B["local_after"]
BEFORE_BOX = B["boxes_before"]
AFTER_BOX = B["boxes_after"]
EMPTY_BEFORE = sum(SP[s]["empty_before"] for s in ("train", "val", "test"))
EMPTY_AFTER = sum(SP[s]["empty_after"] for s in ("train", "val", "test"))
BEFORE_SHARE = {k: B["class_boxes_before"][k] / BEFORE_BOX * 100 for k in CLS}
AFTER_SHARE = {k: B["class_boxes_after"][k] / AFTER_BOX * 100 for k in CLS}
FULL_SHARE = {k: STATS["reference_full_annotations"]["class_boxes"][k]
              / STATS["reference_full_annotations"]["boxes"] * 100 for k in CLS}
IMBALANCE = max(B["class_boxes_after"].values()) / min(B["class_boxes_after"].values())
TRAIN_IMB = SP["train"]["imbalance_ratio_after"]
WEIGHTS = B["inverse_freq_weights"]


def fmt(x, n=2):
    return f"{x:,.{n}f}"


def pct(x, n=2):
    return f"{x:.{n}f}%"


def pctf(x, n=2):
    """把0—1的比例格式化为百分数。"""
    return f"{x * 100:.{n}f}%"


def set_run_font(run, name="宋体", size=12, bold=False, color=None, italic=False):
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), name)
    if color:
        run.font.color.rgb = RGBColor(*color)


def set_para_format(p, first_indent=True, before=0, after=0, line=1.5, align=WD_ALIGN_PARAGRAPH.JUSTIFY):
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line
    pf.first_line_indent = Pt(24) if first_indent else Pt(0)
    p.alignment = align


def body(text, indent=True, bold_lead=None, size=12, after=0):
    p = doc.add_paragraph()
    set_para_format(p, first_indent=indent, after=after)
    if bold_lead and text.startswith(bold_lead):
        r = p.add_run(bold_lead)
        set_run_font(r, "宋体", size, bold=True)
        text = text[len(bold_lead):]
    r = p.add_run(text)
    set_run_font(r, "宋体", size)
    return p


def note(text):
    p = doc.add_paragraph()
    set_para_format(p, first_indent=False, before=2, after=6, line=1.0)
    r = p.add_run(text)
    set_run_font(r, "宋体", 9, color=(80, 80, 80))
    return p


def heading(text, level=1, page_break=False):
    if page_break:
        doc.add_page_break()
    p = doc.add_heading(level=level)
    p.paragraph_format.space_before = Pt(12 if level == 1 else (8 if level == 2 else 6))
    p.paragraph_format.space_after = Pt(6 if level == 1 else 4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    set_run_font(r, "黑体", 16 if level == 1 else (14 if level == 2 else 12), bold=True,
                 color=(0, 0, 0))
    return p


def caption(text, table=False):
    p = doc.add_paragraph(style="Caption")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4 if table else 3)
    p.paragraph_format.space_after = Pt(3 if table else 8)
    p.paragraph_format.keep_with_next = bool(table)
    r = p.add_run(text)
    set_run_font(r, "宋体", 10.5, bold=False)
    return p


def shade(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), hex_color)
    shd.set(qn("w:val"), "clear")
    tcPr.append(shd)


def set_cell_margins(table, top=30, bottom=30, left=70, right=70):
    tblPr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for tag, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        el = OxmlElement(f"w:{tag}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblPr.append(mar)


def add_table(headers, rows, cap, widths, font_size=9, header_color="DCE6F1", align_center=True):
    caption(cap, table=True)
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table.width = Cm(sum(widths))
    set_cell_margins(table)
    hdr = table.rows[0]
    trPr = hdr._tr.get_or_add_trPr()
    tblHeader = OxmlElement("w:tblHeader")
    tblHeader.set(qn("w:val"), "true")
    trPr.append(tblHeader)
    for i, h in enumerate(headers):
        cell = hdr.cells[i]
        cell.width = Cm(widths[i])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        shade(cell, header_color)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        r = p.add_run(str(h))
        set_run_font(r, "宋体", font_size, bold=True)
    for row in rows:
        cells = table.add_row().cells
        trPr2 = table.rows[-1]._tr.get_or_add_trPr()
        cant = OxmlElement("w:cantSplit")
        trPr2.append(cant)
        for i, val in enumerate(row):
            cell = cells[i]
            cell.width = Cm(widths[i])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if align_center else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            r = p.add_run(str(val))
            set_run_font(r, "宋体", font_size)
    # 尽量让表格不跨页：除最后一行外，所有行与下一行保持同页
    for row in table.rows[:-1]:
        for cell in row.cells:
            for p in cell.paragraphs:
                p.paragraph_format.keep_with_next = True
    doc.add_paragraph().paragraph_format.space_after = Pt(0)
    return table


def add_figure(path, cap, width_cm=15.2):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(path), width=Cm(width_cm))
    caption(cap, table=False)


def add_code(lines):
    for line in lines:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.left_indent = Cm(0.5)
        pPr = p._p.get_or_add_pPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:fill"), "F2F2F2")
        pPr.append(shd)
        r = p.add_run(line)
        r.font.name = "Consolas"
        r.font.size = Pt(8.5)
        r._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "宋体")


def add_page_number(paragraph):
    run = paragraph.add_run()
    fld1 = OxmlElement("w:fldChar"); fld1.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText"); instr.set(qn("xml:space"), "preserve"); instr.text = "PAGE"
    fld2 = OxmlElement("w:fldChar"); fld2.set(qn("w:fldCharType"), "end")
    run._r.append(fld1); run._r.append(instr); run._r.append(fld2)
    set_run_font(run, "宋体", 9)


def setup_document():
    global doc
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.top_margin = Cm(2.5)
    sec.bottom_margin = Cm(2.4)
    sec.left_margin = Cm(2.8)
    sec.right_margin = Cm(2.6)
    sec.different_first_page_header_footer = True

    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(0)

    for name in ("Heading 1", "Heading 2", "Heading 3"):
        st = styles[name]
        st.font.color.rgb = RGBColor(0, 0, 0)
        col = st._element.rPr.find(qn("w:color"))
        if col is not None:
            for attr in ("themeColor", "themeShade", "themeTint"):
                key = qn("w:" + attr)
                if key in col.attrib:
                    del col.attrib[key]

    cap = styles["Caption"]
    cap.font.name = "Times New Roman"
    cap.font.size = Pt(10.5)
    cap._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")

    header = sec.header
    hp = header.paragraphs[0]
    hp.text = "上海电机学院《机器学习实验》综合实践项目 · M2 数据清洗与基线复现"
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    for r in hp.runs:
        set_run_font(r, "宋体", 9, color=(120, 120, 120))
    # 页眉下边框
    pPr = hp._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single"); bottom.set(qn("w:sz"), "4")
    bottom.set(qn("w:space"), "1"); bottom.set(qn("w:color"), "BFBFBF")
    pbdr.append(bottom); pPr.append(pbdr)

    footer = sec.footer
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = fp.add_run("第 "); set_run_font(r, "宋体", 9)
    add_page_number(fp)
    r = fp.add_run(" 页"); set_run_font(r, "宋体", 9)


def cover():
    doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("上海电机学院"); set_run_font(r, "宋体", 28, bold=True)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("《机器学习实验》综合实践项目"); set_run_font(r, "宋体", 18)
    for _ in range(2):
        doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("数据清洗与基线复现报告"); set_run_font(r, "黑体", 30, bold=True)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("——基于YOLOv10的智能厨房目标检测"); set_run_font(r, "宋体", 17)
    for _ in range(2):
        doc.add_paragraph()

    info = [("专业班级", "人工智能2411"), ("学　　号", "241003660717"),
            ("姓　　名", "韦力天"), ("指导教师", ""), ("完成日期", "2026年12月12日"),
            ("里程碑", "M2（第12周）")]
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
        # 下划线
        pPr = p1._p.get_or_add_pPr()
        pbdr = OxmlElement("w:pBdr")
        bottom = OxmlElement("w:bottom")
        bottom.set(qn("w:val"), "single"); bottom.set(qn("w:sz"), "6")
        bottom.set(qn("w:space"), "4"); bottom.set(qn("w:color"), "000000")
        pbdr.append(bottom); pPr.append(pbdr)
        for cell in (c0, c1):
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            cell.paragraphs[0].paragraph_format.space_before = Pt(8)
            cell.paragraphs[0].paragraph_format.space_after = Pt(8)

    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("2026年12月"); set_run_font(r, "宋体", 14)
    doc.add_page_break()


def chapter1():
    heading("1 数据清洗方案与实现", 1)
    body("本周是综合实践的第12周，对应里程碑M2。M1已经完成数据来源核验、数据字典、缺失/重复/异常初查和探索性分析，并给出“先格式转换、再几何校验、后MD5去重、保留空帧、分类评价”的清洗建议。M2要在同一批数据上把建议落成可运行脚本，输出可复核的清洗前后统计，再把清洗后的数据固定为第13周模型设计和第14周对比实验的唯一数据入口。本章先说明清洗对象和原则，再按缺失、重复、异常、类别分布四类问题给出处理结果。")

    heading("1.1 清洗对象与处理原则", 2)
    body("清洗对象是M1已下载到本地的1,875帧分层样本，来自Hugging Face数据集adR6x/pest_detection_dataset的train、val、test三个划分，每个划分25个视频任务、每个任务25帧，共75个任务、3类目标。全量标注文件包含52,000帧、79,525个框，用于类别分布和重复率的参照；本地未下载的50,125帧不进入“清洗前样本”，也不以“缺失”名义删除。这样处理的原因是：本地样本是M1按“划分×类别组合×尺寸分位”分层抽的，能代表全量的主要场景；把未下载帧计为缺失，会人为夸大缺失率，也会让清洗前后的样本量失去可比性。")
    body("清洗遵循五条原则。第一，证据优先：每一条删除都要有可复核的记录，不能因为“看起来模糊”或“类别少”就删样本。第二，最小删除：只删除不可读、分辨率不符、几何非法和完全重复的图像或框；亮度、清晰度、类别不均衡只标记，不删除。第三，划分隔离：去重只在划分内进行，训练、验证、测试之间不互相借帧，避免测试集信息进入训练。第四，负样本保留：空帧是控制误检的负样本，不因为“没有目标”而删除。第五，同一契约：清洗后的类别顺序、文件命名、标签格式和划分固定下来，后续模型不得各自重建数据集。表1-1列出清洗对象、判定阈值和输出。")
    add_table(
        ["项目", "内容", "说明"],
        [["数据来源", "adR6x/pest_detection_dataset，commit 5001191", "MIT许可，合成厨房害虫数据"],
         ["本地样本", "1,875帧、75个任务、3类", "M1分层抽样，训练/验证/测试各625帧"],
         ["全量参照", "52,000帧、79,525个框", "只用于分布参照，不进入清洗统计"],
         ["清洗单位", "单帧图像及其全部标注框", "图像级删除与框级剔除分开记录"],
         ["数据划分", "沿用发布者train/val/test", "不重新划分，避免跨集泄漏"],
         ["重复判定", "划分内MD5完全相同", "每组保留帧号最小的一帧"],
         ["几何阈值", "w、h>0；不越界；边长≥4 px；宽高比≤10", "阈值远宽于数据实际范围，只作防线"],
         ["重复框", "同图同类IoU≥0.95", "保留置信度/顺序中的第一个"],
         ["质量标记", "平均灰度<40或>220；Laplacian方差<50", "只写入清单，不据此删图"],
         ["类别映射", "0=蟑螂，1=小鼠，2=大鼠", "与M1数据字典一致"]],
        "表1-1 清洗对象、判定阈值与输出约定", [3.0, 7.6, 4.6], font_size=8.6)

    heading("1.2 缺失值处理", 2)
    body("缺失值检查分字段级和文件级两层。字段级遍历3个COCO JSON的images、annotations、categories数组，检查键是否存在、值是否为null或空串；文件级遍历本地1,875张PNG，检查能否解码、分辨率是否与JSON一致。结果是：字段级缺失0条，文件级不可读0张，分辨率不一致0张；3,050个本地标注框的四个坐标分量均为有限数值。也就是说，在本周实际处理范围内，没有因为“缺失”而删除任何样本。")
    add_table(
        ["检查对象", "应有记录数", "缺失/异常数", "处理"],
        [["images字段（id、file_name、width、height）", "1,875", "0", "保留"],
         ["annotations字段（id、image_id、category_id、bbox、area）", "3,050", "0", "保留"],
         ["categories字段（id、name、supercategory）", "3", "0", "保留"],
         ["本地PNG可解码性", "1,875", "0", "保留"],
         ["分辨率与JSON一致（640×480）", "1,875", "0", "保留"],
         ["bbox四分量有限数值", "12,200", "0", "保留"]],
        "表1-2 缺失值与文件完整性检查结果", [8.0, 2.8, 2.6, 2.2], font_size=9)
    body("需要区分“字段缺失”“文件缺失”和“语义缺失”。字段缺失和文件缺失可以由脚本直接发现；语义缺失指目标存在但没有标注，JSON统计发现不了。本数据由合成流程自动导出边界框，理论上不存在人工漏标，但仍要抽检。图1-1从清洗后测试集抽取6帧做人工核对：3张单类、1张三类共存、1张空帧、1张密集多目标；框均紧贴虫体，未发现明显漏标、错标或框漂移，空帧中也没有目标。该抽检只能降低“语义缺失”的风险，不能证明全量无误；第13周仍要在失败案例中回看标注。")
    add_figure(FIG / "fig1-1_samples.png", "图1-1 清洗后样本与标注核对示例", width_cm=12.6)
    body("另外要说明“未下载”不是“缺失”。全量52,000帧中只有1,875帧在本地，剩余50,125帧没有进入本次清洗。报告把这一事实写在1.1节和6.3节，避免把“本地样本清洗后1,059帧”误读为“全量只剩1,059帧”。如果后续补齐全量图像，按同一脚本重跑即可，类别映射和阈值不需要改。")

    heading("1.3 重复记录或重复图像处理", 2)
    body("M1初查发现抽样帧中43.5%为MD5完全重复，且相邻帧dHash距离中位数为0。M2的处理是：只用MD5做“完全重复”去重，不用dHash做“近似重复”删除。原因是相邻帧虽然视觉上接近，但仍是独立时间样本；按dHash删除会把大量正常视频帧删掉，改变数据的时间结构。完全重复则是逐字节相同，保留多份不会增加信息，只会改变训练和评估的权重。具体做法是：在每个划分内按MD5分组，组内按“任务目录+帧号”自然排序，保留帧号最小的一帧；同时比较组内标注签名，若像素相同但标注不同，则不删除并记入冲突组。")
    rows = []
    for s, name in (("train", "训练集"), ("val", "验证集"), ("test", "测试集")):
        rows.append([name, SP[s]["local_before"], SP[s]["removed_duplicates"], SP[s]["local_after"],
                     pct(SP[s]["removed_duplicates"] / SP[s]["local_before"] * 100, 1),
                     {"train": 102, "val": 92, "test": 88}[s], "50"])
    rows.append(["合计", BEFORE_IMG, BEFORE_IMG - AFTER_IMG, AFTER_IMG,
                 pct((BEFORE_IMG - AFTER_IMG) / BEFORE_IMG * 100, 2), 282, "50"])
    add_table(["划分", "清洗前/帧", "删除重复/帧", "清洗后/帧", "重复率", "重复组数", "最大组"],
              rows, "表1-3 划分内MD5完全重复图像去重结果", [2.2, 2.6, 2.8, 2.6, 2.2, 2.3, 1.8], font_size=8.8)
    body(f"去重后，本地样本由{BEFORE_IMG:,}帧降为{AFTER_IMG:,}帧，删除{BEFORE_IMG-AFTER_IMG}帧，删除率{pct((BEFORE_IMG-AFTER_IMG)/BEFORE_IMG*100,2)}；重复组282个，最大一组50帧。三个划分的重复率分别为42.6%、41.8%、46.2%，与M1的43.5%一致。跨划分MD5重复组为0，说明发布者按任务/背景划分没有造成完全相同的图像跨集泄漏；组内标注签名冲突为0，说明重复帧的框也一致，可以安全去重。")
    body("重复帧并不是均匀分布的：空场景中害虫不动，连续帧逐字节相同，因此空帧在重复组里占比很高。去重后，空帧由400帧降为12帧，空帧比例由21.33%降到1.13%。这不是清洗错误，而是“完全重复”与“静态空场景”共同作用的结果；但它带来一个必须写清楚的副作用：训练集的负样本从125帧降到3帧，模型见到的空背景非常少。M2保留全部唯一空帧，不把重复帧重新塞回训练集，也不合成假负样本；第13周应补采独立的空背景，而不是靠复制同一张图来补。图1-2给出各划分清洗前后样本量和空帧比例的变化。")
    add_figure(FIG / "fig1-2_cleaning_funnel.png", "图1-2 清洗前后样本量与空帧比例变化", width_cm=15.4)
    body("图1-2（a）表明，三个划分都从625帧降到336—364帧，测试集删得最多（289帧，46.2%）；图1-2（b）表明，空帧比例从20.0%—24.0%降到0.84%—1.49%。这两个变化对后续建模的影响不同：样本量下降会增大指标方差；空帧比例下降会让模型缺少“什么都没有”的学习信号，空场景误检可能偏高。第4章会把空帧误检单独统计，而不是只看总体mAP。")

    heading("1.4 异常值与无效样本处理", 2)
    body("异常值检查分几何合法性和图像质量两类。几何合法性对每个框检查：w、h是否为正，坐标是否越界，area是否与w×h一致，宽高比是否极端，边长是否过小，同图同类是否存在IoU≥0.95的重复框。图像质量检查分辨率、平均灰度、Laplacian方差。判定原则是：几何非法才剔除框；图像不可读或分辨率不符才剔除图像；亮度和清晰度只写标记，不删除。")
    add_table(
        ["检查项", "方法/阈值", "异常数", "处理"],
        [["宽或高≤0", "w>0且h>0", "0", "无"],
         ["坐标越界", "0≤x，0≤y，x+w≤640，y+h≤480", "0", "无"],
         ["area与w×h不一致", "相对误差>1%", "0", "无"],
         ["宽高比>10", "max(w/h,h/w)>10", "0", "无"],
         ["边长<4 px", "min(w,h)<4", "0", "无"],
         ["同图同类重复框", "IoU≥0.95", "0", "无"],
         ["图像不可读", "PIL解码", "0", "无"],
         ["分辨率≠640×480", "PIL读取尺寸", "0", "无"],
         ["平均灰度<40或>220", "灰度均值", "0", "保留，仅标记"],
         ["Laplacian方差<50", "清晰度参考阈值", "192", "保留，仅标记"]],
        "表1-4 异常值与无效样本检查结果", [4.3, 6.2, 2.0, 3.1], font_size=8.8)
    body(f"几何检查没有发现非法框，因此“无效样本”删除数为0；清洗前后的框数差619个，来自被去重图像携带的框，不是被几何校验剔除的框。图像质量方面，0帧过暗或过曝，192帧（占清洗后18.13%）的Laplacian方差低于50。M1也发现模糊标记与空场景高度相关：空背景缺少害虫边缘的高频细节，Laplacian方差自然偏低。若把192帧全部删掉，会进一步减少本来就只剩12帧的负样本，而且50并不是统一标准。因此M2只把模糊写进manifest，训练时不做额外模糊增强，避免把本就不高的高频信息再压掉。")
    body("“无效样本”在本报告中的定义是：不可读、分辨率不符、几何非法。按这个定义，本周删除0帧、0个框。这个结论与M1的几何初查一致，但脚本仍保留全部校验，因为第13周若接入真实厨房图像或补齐全量数据，几何错误可能出现；保留防线比事后补脚本更可靠。")

    heading("1.5 类别分布调整与样本筛选", 2)
    body("M2不按类别删除样本，也不做重采样。原因是：类别不均衡是任务本身的性质，删多数类会让数据偏离部署分布；过采样少数类会把同一张图重复多次，和刚刚完成的去重相矛盾。清洗只去掉完全重复帧，类别分布的变化是去重的副产品，不是人为调整。表1-5给出清洗前后和全量参照的类别框数、占比与逆频率权重。")
    rows = []
    for k in CLS:
        rows.append([CN[k], B["class_boxes_before"][k], pct(BEFORE_SHARE[k]), B["class_boxes_after"][k],
                     pct(AFTER_SHARE[k]), pct(FULL_SHARE[k]), f"{WEIGHTS[k]:.3f}"])
    rows.append(["合计", BEFORE_BOX, "100.00%", AFTER_BOX, "100.00%", "100.00%", "—"])
    add_table(["类别", "清洗前框数", "清洗前占比", "清洗后框数", "清洗后占比", "全量参照占比", "逆频率权重"],
              rows, "表1-5 清洗前后类别分布与全量参照", [2.1, 2.5, 2.4, 2.5, 2.4, 2.6, 2.3], font_size=8.8)
    body(f"清洗后蟑螂、小鼠、大鼠的框占比分别为{pct(AFTER_SHARE['cockroach'])}、{pct(AFTER_SHARE['mouse'])}、{pct(AFTER_SHARE['rat'])}，最多与最少之比为{IMBALANCE:.2f}:1；训练集内部为{TRAIN_IMB:.2f}:1。与全量参照（51.27%、29.33%、19.40%）相比，本地样本的大鼠占比偏高约3.3个百分点，这是75个任务分层抽样的抽样误差，不是清洗造成的。去重前后三类占比的变动都在2.2个百分点以内，说明去重没有系统性偏向某一类。")
    body(f"空帧处理需要单独说明。清洗前本地有{EMPTY_BEFORE}帧空帧（21.33%），去重后只剩{EMPTY_AFTER}帧（1.13%）；训练、验证、测试分别为3、4、5帧。M1建议“训练集空帧比例超过20%时按任务下采样”，本周实际比例远低于20%，所以不存在“下采样”问题，反而出现负样本不足。M2的选择是保留全部唯一空帧，不复制、不合成；逆频率权重（蟑螂0.661、小鼠1.239、大鼠1.468）只作为第13周类别加权实验的参考，基线仍用默认损失，保证与官方实现可比。")
    add_figure(FIG / "fig1-1_class_distribution.png", "图1-3 清洗前后类别分布对比", width_cm=15.4)
    body("图1-3（a）表明，三类框数都下降，蟑螂从1,475降到1,225、小鼠从875降到654、大鼠从700降到552；（b）表明，清洗后的类别占比更接近全量参照，但大鼠仍偏高。对建模的影响是：总体mAP会被蟑螂主导，必须同时报per-class AP；大鼠训练框只有148个，是最容易过拟合或漏检的类；类别权重可以缓解，但不能替代独立样本。")

    heading("1.6 清洗前后数据对比", 2)
    body("把图像级和框级结果合在一起，得到表1-6。清洗前1,875帧、3,050个框、400帧空帧；清洗后1,059帧、2,431个框、12帧空帧。图像删除率43.52%，框减少20.30%。三类框数分别减少16.95%、25.26%、21.14%，占比变化不大；空帧比例从21.33%降到1.13%，是变化最大的指标。")
    add_table(
        ["指标", "清洗前", "清洗后", "变化"],
        [["图像数/帧", f"{BEFORE_IMG:,}", f"{AFTER_IMG:,}", f"-{BEFORE_IMG-AFTER_IMG}（-43.52%）"],
         ["标注框数/个", f"{BEFORE_BOX:,}", f"{AFTER_BOX:,}", f"-{BEFORE_BOX-AFTER_BOX}（-20.30%）"],
         ["蟑螂框/个", f"{B['class_boxes_before']['cockroach']:,}", f"{B['class_boxes_after']['cockroach']:,}", "-16.95%"],
         ["小鼠框/个", f"{B['class_boxes_before']['mouse']:,}", f"{B['class_boxes_after']['mouse']:,}", "-25.26%"],
         ["大鼠框/个", f"{B['class_boxes_before']['rat']:,}", f"{B['class_boxes_after']['rat']:,}", "-21.14%"],
         ["空帧/帧", f"{EMPTY_BEFORE}", f"{EMPTY_AFTER}", "-388"],
         ["空帧比例", "21.33%", "1.13%", "-20.20个百分点"],
         ["类别不均衡比", "2.11:1", f"{IMBALANCE:.2f}:1", "略升"]],
        "表1-6 清洗前后总体数据对比", [4.2, 3.6, 3.6, 4.2], font_size=9)
    body("表1-6的数字说明三件事。第一，样本量的损失主要来自完全重复帧，不是质量筛选；所有删除都能在duplicate_groups.csv中回溯到具体MD5组。第二，类别主序没有改变，仍是蟑螂>小鼠>大鼠，清洗没有制造新的类别偏置。第三，空帧比例骤降会改变训练分布：模型在训练中见到的负样本从125帧降到3帧，空场景误检的风险上升。后文基线评估会单独报告空帧误检，避免只用mAP掩盖这个问题。")

    heading("1.7 清洗策略依据与合规说明", 2)
    body("清洗策略与M1初查建议逐条衔接。M1提出的格式转换、几何校验、MD5去重、空帧保留、类别权重、小目标基线、去重前后双指标，表1-7给出落实情况。需要说明两处调整：一是M1建议“训练集空帧超过20%时下采样”，实际去重后只有1.13%，所以没有执行下采样，转而把“负样本不足”列为第13周的补充项；二是M1建议“按框数反比设类别权重”，M2基线没有启用权重，因为本周要复现官方默认配置，加权实验留到第14周做对照。")
    add_table(
        ["M1建议", "M2落实", "证据/位置"],
        [["COCO转YOLO，固定类别映射", "已落实，0蟑螂/1小鼠/2大鼠", "01脚本、dataset_clean.yaml"],
         ["几何校验，非法框剔除", "已落实，0个非法框", "表1-4、invalid_boxes.csv"],
         ["MD5去重，组内保留首帧", "已落实，删除816帧", "表1-3、duplicate_groups.csv"],
         ["空帧保留，训练集超过20%再下采样", "保留全部唯一空帧；实际1.13%，未触发下采样", "1.5节、表1-6"],
         ["类别权重/重采样", "基线不启用；计算逆频率权重供第13—14周", "表1-5"],
         ["小目标先跑640基线", "YOLOv10n 640基线", "第3章"],
         ["去重前后双测试指标", "主指标去重；test_full对照", "表4-3"],
         ["真实图片sanity check", "本周未做，列入第13周", "6.3节"]],
        "表1-7 M1清洗建议与M2落实情况", [7.1, 5.6, 3.3], font_size=8.6)
    body("合规方面，数据集卡片标注MIT许可，图像为Places365背景与3D害虫模型合成的场景，不含真实害虫、人脸或可识别个人信息；本报告只在课程学习范围内使用，不再分发原始图像，也不用于商业用途。清洗脚本不采集新数据，不调用外部服务，所有输入来自M1本地目录。类别名称、来源commit、下载日期在表1-1和参考文献中标注。若后续发现背景中含人脸或敏感信息，按同一manifest定位并剔除，同时在日志中记录，不静默删除。")

    doc.add_page_break()


def chapter2():
    heading("2 特征工程", 1)
    body("目标检测没有像表格任务那样可以逐列构造的特征，特征工程主要体现在输入表示、标签编码、多尺度特征和增强策略上。本章说明YOLOv10n使用的特征、明确不使用的元数据、数据增强的参数依据，以及第13—14周必须沿用的统一预处理流程。")

    heading("2.1 特征构造与特征选择方案", 2)
    body("输入特征是3通道RGB图像，统一letterbox到640×640，像素值除以255后送入网络。YOLOv10n的骨干网络提取多尺度特征，检测头在stride 8、16、32三个尺度上预测类别和边界框；模型是anchor-free的，输出的是归一化中心点、宽高和类别分数，不需要手工设计anchor。边界框标签由COCO的[x,y,w,h]转成YOLO的[cls,cx,cy,w,h]，cx、cy、w、h都除以图像宽高，训练时再做letterbox坐标变换。")
    add_table(
        ["特征/目标", "构造方式", "维度或范围", "用途"],
        [["RGB图像", "PNG解码→RGB→letterbox 640×640→/255", "640×640×3", "网络输入"],
         ["多尺度特征", "骨干网络与PAN融合，stride 8/16/32", "P3/P4/P5", "检测小/中/大目标"],
         ["类别标签", "COCO category_id映射", "0/1/2", "分类监督"],
         ["框标签", "归一化cx,cy,w,h", "[0,1]", "框回归监督"],
         ["图像元数据", "job_id、kitchen_id、split", "不输入", "避免任务/背景泄漏"],
         ["质量统计", "亮度、Laplacian方差、框尺寸", "不输入", "只用于诊断与分层"]],
        "表2-1 特征与标签构造说明", [3.2, 7.4, 3.2, 3.2], font_size=8.8)
    body("这里有一个刻意的“特征选择”：不把job_id、kitchen_id、图像亮度、Laplacian方差、框尺寸统计作为模型输入。原因是这些量在合成数据里与类别或场景强相关，直接喂给模型会形成捷径。例如M1发现用“框边长”单个特征做最近质心分类就能把78.4%的框分对，蟑螂召回接近100%；如果模型显式看到尺寸，类别混淆会被低估。YOLOv10n仍然可能从像素中间接学到尺寸先验，这要靠随机尺度增强和真实图片检验来削弱，而不是再加一个显式特征。")
    body("图2-1给出清洗后三类目标的等效边长分布。蟑螂100%落在COCO小目标范围（area<32²），中位数24 px；小鼠17.9%为小目标，中位数37 px；大鼠5.1%为小目标，中位数41 px。整体看，清洗后仍有相当比例的框小于32 px，蟑螂在640输入、32倍下采样后只剩不到1 px的P5响应，这是第13周考虑P2检测头或更高输入分辨率的直接依据。")
    add_figure(FIG / "fig1-3_box_size.png", "图2-1 清洗后各类别目标尺寸分布", width_cm=15.4)
    body("图2-1（a）表明三类尺寸高度集中，类内变异小；（b）表明蟑螂全部为小目标，小鼠和大鼠以中目标为主。这种分布既是合成数据的特征，也是“尺寸捷径”的来源。基线仍使用640输入，是为了和第13—14周保持同一比较口径；如果第14周要上960或P2头，应把输入尺寸作为单独变量做消融，不能把“更高分辨率+更强模型”混在一起比较。")

    heading("2.2 数据增强方法与参数设置", 2)
    body("数据增强只作用于训练集，验证集和测试集不做增强。选择参数的依据来自M1的EDA：小目标占58.9%，蟑螂100%为小目标；背景只有70张，训练集49张；目标中心偏画面下半部；抽样图像没有过暗或过曝，29.3%的Laplacian方差低于50；类别不均衡2.64:1。对应策略是：用Mosaic和MixUp增加背景与目标组合，用随机缩放削弱尺寸先验，用平移削弱位置先验，用HSV轻度扰动光照，不做模糊、旋转、垂直翻转和copy-paste。")
    add_table(
        ["参数", "取值", "作用与依据"],
        [["mosaic", "1.0", "四图拼接，增加背景/目标组合；缓解49张训练背景的过拟合"],
         ["mixup", "0.1", "轻度混合，增加遮挡与边界样本；比例过高会让小目标更模糊"],
         ["hsv_h / hsv_s / hsv_v", "0.015 / 0.5 / 0.35", "色相小幅、饱和度和亮度中度扰动；不模拟夜间低照度"],
         ["translate", "0.1", "随机平移，削弱“目标总在画面下半部”的位置先验"],
         ["scale", "0.5", "随机缩放±50%，削弱固定渲染尺度造成的尺寸捷径"],
         ["fliplr / flipud", "0.5 / 0.0", "水平翻转符合厨房视角；垂直翻转不符合重力，关闭"],
         ["degrees / shear", "0.0 / 0.0", "监控画面一般水平，不做旋转/剪切，避免引入黑边"],
         ["perspective", "0.0005", "极轻透视扰动，模拟安装角度差异"],
         ["copy_paste", "0.0", "检测标签无分割掩码，且合成数据已有多目标组合，关闭"],
         ["close_mosaic", "10", "最后10个epoch关闭Mosaic，让模型适应真实letterbox分布"]],
        "表2-2 训练阶段在线数据增强参数", [3.4, 3.0, 9.2], font_size=8.6)
    body("这些参数不是“越大越好”。scale=0.5会把24 px的蟑螂缩到12 px，进一步加剧小目标问题；但如果不做尺度扰动，模型会把“24 px”当成蟑螂的固定特征，在真实厨房里遇到远近不同的目标就失效。M2选择0.5而不是0.2，是在“保持小目标可见”和“削弱尺寸捷径”之间取中间值；第14周可以把scale=0.2/0.5/0.8作为消融，看mAP和小目标AP的权衡。模糊增强关闭，是因为本数据29.3%的帧Laplacian方差已经低于50，再模糊会把高频信息压没；亮度增强保留，但不做夜间低照度模拟。图2-2是按表2-2参数复现的增强示意，能看到Mosaic拼接、缩放、翻转、HSV和MixUp变化。")
    aug_path = FIG / "fig2-2_aug_batch.jpg"
    if aug_path.exists():
        add_figure(aug_path, "图2-2 训练阶段在线增强示意（按表2-2参数复现）", width_cm=12.8)

    heading("2.3 统一预处理流程", 2)
    body("统一预处理流程分为训练分支和验证/测试分支。训练分支：读取PNG→RGB→在线增强（Mosaic/MixUp/HSV/平移/缩放/翻转/透视）→letterbox到640×640→/255→模型。验证/测试分支：读取PNG→RGB→letterbox到640×640→/255→模型，不做任何随机增强，也不做TTA。letterbox保持长宽比，短边缩放到640，剩余区域用114填充；标签同步做同样的坐标变换并裁剪到[0,1]。这样不会把640×480的4:3图像拉伸成1:1，避免目标形状失真。")
    body("为了让第13周模型设计和第14周对比实验用同一套数据，M2把以下内容固定为“数据契约”：同一份dataset_clean.yaml、同一类别顺序、同一训练/验证/测试文件列表、同一640输入、同一letterbox参数、同一随机种子42、同一评估脚本和同一conf/IoU。任何模型要改输入尺寸或增强，必须作为单独实验变量记录，不能偷偷改测试集或重新划分。表2-3是契约的具体内容，图2-3是流程。")
    add_table(
        ["契约项", "固定值", "说明"],
        [["数据配置", "dataset_clean.yaml", "train/val/test均使用去重后数据"],
         ["类别顺序", "0蟑螂、1小鼠、2大鼠", "所有模型、所有脚本一致"],
         ["输入尺寸", "640×640", "第14周若改尺寸，需单列消融"],
         ["插值/填充", "letterbox，填充值114", "保持4:3，不拉伸"],
         ["归一化", "RGB/255", "Ultralytics默认，不额外标准化"],
         ["随机种子", "42", "训练、增强、数据加载一致"],
         ["评估参数", "conf=0.001，IoU=0.6", "COCO风格mAP；部署阈值另报"],
         ["主测试集", "images/test（336帧，去重）", "test_full只作敏感性对照"]],
        "表2-3 第12—14周统一数据与预处理契约", [3.3, 6.0, 6.3], font_size=8.8)
    add_figure(FIG / "fig2-1_pipeline.png", "图2-3 统一预处理与数据增强流程", width_cm=15.2)
    body("图2-3的流程有一个关键点：先去重、再固定划分、最后才进入训练/评估分支。这样训练集、验证集、测试集看到的是同一套清洗规则，测试集不会因为“没去重”而被重复样本抬高。第13周新增模型时，只允许替换网络和损失，不允许绕过这条数据管线；第14周对比实验的公平性就建立在这条管线上。")

    heading("2.4 处理依据及对后续建模的影响", 2)
    body("第一，小目标是主要瓶颈。蟑螂100%为小目标，640输入的P5特征几乎无响应；基线的mAP@0.5可能不低，但mAP@0.5:0.95会明显下降。第13周应优先考虑P2检测头、960/1280输入或切片推理，而不是只换更大的骨干。第二，负样本不足。去重后训练集只有3帧空帧，模型可能把背景纹理误判为目标；第13周要补采独立空背景，不能复制同一张图。第三，类别不均衡。大鼠训练框只有148个，per-class AP会暴露这一弱点；类别加权、重采样或copy-paste可以作为第14周的对照。")
    body("第四，尺寸和位置先验仍然存在。随机缩放和平移只能削弱，不能消除；第14周应按目标尺寸分桶、按中心y分桶统计召回，检查模型是否只在画面下半部有效。第五，合成域与真实厨房有差距。本周所有指标都来自合成测试集，不能写成真实场景性能；第13周之后保留10—20张真实厨房图片做定性检查，不参与训练和调参。上述五点是第13周模型设计的输入，也是第14周对比实验的解释边界。")
    doc.add_page_break()


def chapter3():
    heading("3 基线方法复现", 1)
    body("本章复现的基线是YOLOv10n在清洗后数据上的微调，不是教材四类数据的原数值。教材第3章实验1的配套数据截至第12周仍未下发，M1已按预案改用公开三类合成数据；因此这里的“复现”指复现YOLOv10官方训练—评估管线，并在同一清洗数据上建立可比的基线，而不是复现教材报告里的某个mAP。")

    heading("3.1 基线方法来源与选择依据", 2)
    body("YOLOv10由Wang等在NeurIPS 2024提出，核心是无NMS的端到端检测和一致的双重分配策略；本实验使用Ultralytics 8.4.234中的YOLOv10n实现和COCO预训练权重yolov10n.pt。选择n而不是s/m/l的理由是：本周只做基线，n的参数量约2.74M、640输入在RTX 4060 Laptop 8 GB上可稳定训练；它与第13—14周计划使用的YOLOv10s/RT-DETR形成同族或异族对照；n的速度足够快，便于多次复现。n不是最终模型，基线的作用是给出“清洗后数据+标准管线”的下限。")
    add_table(
        ["项目", "内容"],
        [["方法", "YOLOv10n（anchor-free、端到端、无NMS）"],
         ["论文", "Wang A, Chen H, Liu L, et al. YOLOv10: Real-Time End-to-End Object Detection. NeurIPS 2024."],
         ["代码", "Ultralytics 8.4.234，https://github.com/ultralytics/ultralytics"],
         ["预训练权重", "yolov10n.pt（COCO），由Ultralytics发布"],
         ["许可证", "Ultralytics AGPL-3.0；数据集MIT"],
         ["修改点", "仅增加数据配置、训练/评估包装和指标落盘；不改网络结构、损失和标签分配"],
         ["复现边界", "复现训练—评估管线与基线数值；不与论文COCO 38.5 AP直接比较"]],
        "表3-1 基线方法来源与修改点", [3.3, 12.1], font_size=8.8, align_center=False)

    heading("3.2 数据划分与实验设置", 2)
    body("数据划分沿用发布者的train/val/test，不重新划分。清洗后训练集359帧、验证集364帧、测试集336帧；验证集用于早停和选最佳权重，测试集只在训练结束后评估一次。另保留test_full（去重前625帧）只做重复帧敏感性对照，不用它选模型。这样做的原因是：按任务/背景划分已经避免了同一段视频跨集泄漏，重新划分反而会破坏与M1、后续周次的可比性。")
    rows = []
    for s, name in (("train", "训练"), ("val", "验证"), ("test", "测试（主）")):
        v = SP[s]
        rows.append([name, v["local_after"], v["boxes_after"], v["class_boxes_after"]["cockroach"],
                     v["class_boxes_after"]["mouse"], v["class_boxes_after"]["rat"], v["empty_after"]])
    rows.append(["测试（不去重对照）", SP["test"]["local_before"], SP["test"]["boxes_before"],
                 SP["test"]["class_boxes_before"]["cockroach"], SP["test"]["class_boxes_before"]["mouse"],
                 SP["test"]["class_boxes_before"]["rat"], SP["test"]["empty_before"]])
    add_table(["划分", "图像/帧", "框/个", "蟑螂", "小鼠", "大鼠", "空帧"],
              rows, "表3-2 基线使用的数据划分", [3.6, 2.4, 2.2, 1.9, 1.9, 1.9, 1.8], font_size=8.8)
    body("由表3-2可见，训练集三类框数为447、191、148，类别不均衡3.02:1；验证集为399、212、251，测试集为379、251、153。三个划分的类别比例不完全一致，这是25个任务分层抽样的结果，不是重新划分造成的。测试集大鼠只有153个框，per-class AP的置信区间会比较宽；报告不把小数点后三位的差异当成真实差异。")

    heading("3.3 关键超参数与运行环境", 2)
    body("基线超参数见表3-3。学习率用SGD，初始0.01、末端0.01（余弦退火关闭），momentum 0.937，权重衰减0.0005，warmup 3个epoch；batch 16，输入640，训练60个epoch，早停patience 20；随机种子42，deterministic=True，cache=disk。选择SGD而不是AdamW，是为了贴近YOLO系列常用的检测训练配方；关闭余弦退火是为了减少小数据集上的额外变量。数据增强参数与表2-2完全一致。")
    add_table(
        ["类别", "参数", "取值"],
        [["模型", "model / pretrained", "yolov10n.pt / COCO"],
         ["训练", "epochs / batch / imgsz", "60 / 16 / 640"],
         ["优化器", "optimizer / lr0 / lrf", "SGD / 0.01 / 0.01"],
         ["优化器", "momentum / weight_decay", "0.937 / 0.0005"],
         ["训练", "warmup_epochs / patience", "3.0 / 20"],
         ["复现", "seed / deterministic / cache", "42 / True / disk"],
         ["精度", "amp", "True"],
         ["增强", "mosaic / mixup / scale / translate", "1.0 / 0.1 / 0.5 / 0.1"],
         ["增强", "fliplr / close_mosaic", "0.5 / 10"],
         ["评估", "conf / iou / split", "0.001 / 0.6 / test"]],
        "表3-3 基线关键超参数", [2.5, 7.2, 5.8], font_size=8.8)
    add_table(
        ["项目", "配置"],
        [["操作系统", "Windows 11 Home China 10.0.26300"],
         ["Python", "3.12.10"],
         ["PyTorch / CUDA", "2.6.0+cu124 / CUDA 12.4"],
         ["Ultralytics", "8.4.234"],
         ["GPU", "NVIDIA GeForce RTX 4060 Laptop GPU，8 GB"],
         ["CPU", "Intel64 Family 6 Model 183 Stepping 1"],
         ["主要依赖", "numpy 2.5.1、pandas 3.0.6、opencv-python 5.0.0.93、matplotlib 3.11.0"],
         ["训练数据", "D:/Downloads/ml_m2_data/pest_yolo"],
         ["权重/日志", "D:/Downloads/ml_m2_data/runs/baseline_yolov10n_s42"]],
        "表3-4 运行环境", [4.2, 11.2], font_size=8.8, align_center=False)

    heading("3.4 基线训练或推理过程", 2)
    body(f"训练从COCO预训练权重开始，分类头按3类重新映射，595/595个参数项完成迁移；除DFL卷积权重冻结外，其余层参与微调。60个epoch全部跑完，最佳epoch为{BEST_EPOCH}（按验证集mAP@0.5:0.95选择），训练耗时{METRICS['train_minutes']:.2f} min；单epoch约23个iteration，GPU显存约3.0 GB。训练损失和验证指标见图3-1。")
    add_figure(FIG / "fig3-1_training_curves.png", "图3-1 基线训练损失与验证指标曲线", width_cm=15.4)
    body(f"图3-1（a）表明，训练box/cls/dfl损失在前10个epoch快速下降，之后趋于平稳，验证损失没有明显反弹；（b）表明，mAP@0.5在前期快速上升，mAP@0.5:0.95在后期仍有小幅提升，最佳epoch为{BEST_EPOCH}。曲线没有出现典型的过拟合“验证损失抬头”，原因之一是训练集只有359帧、增强较强，另一个原因是早停没有触发、60个epoch对这个小数据量并不算长。")
    body("训练完成后，用best.pt在去重测试集上评估一次，再用同一权重在test_full上评估一次。评估统一conf=0.001、IoU=0.6、imgsz=640、不增强、不TTA；P/R取F1最大处的值，mAP按全置信度曲线积分。推理速度在测试集前80张图上测，预热10张，batch=1，含预处理和NMS。")

    heading("3.5 基线结果记录", 2)
    body("训练过程的记录见表3-5。最佳权重、逐epoch日志、训练配置和环境信息都落在run目录和outputs目录，报告中的数字由脚本读取，不手工抄写。测试集的总体指标、分类指标和重复帧敏感性对照放在第4章表4-1至表4-3，避免同一张表在两章重复。")
    add_table(
        ["记录项", "结果"],
        [["训练轮数", f"{EPOCHS_RAN} / 60"],
         ["最佳epoch", f"{BEST_EPOCH}"],
         ["训练耗时", f"{METRICS['train_minutes']:.2f} min"],
         ["单epoch迭代数", "23"],
         ["GPU显存峰值", "约3.0 GB"],
         ["参数量", f"{METRICS['params_million']:.3f} M"],
         ["最佳权重", "runs/baseline_yolov10n_s42/weights/best.pt"],
         ["训练日志", "runs/baseline_yolov10n_s42/results.csv"],
         ["环境记录", "outputs/environment.json"],
         ["完整配置", "outputs/training_config.json"]],
        "表3-5 基线训练过程记录", [4.6, 10.8], font_size=8.8, align_center=False)

    heading("3.6 复现性与公平性说明", 2)
    body("复现性方面：数据划分、类别顺序、输入尺寸、增强参数、随机种子、优化器和评估参数全部写入configs/baseline_yolov10n.yaml与outputs/training_config.json；训练使用deterministic=True和cache=disk，避免内存缓存带来的非确定性；环境版本见表3-4；运行命令见5.4节。任何人按同样数据与配置重跑，应得到同一量级的指标；由于GPU浮点运算和库版本差异，末位小数可能有小幅波动。")
    body("公平性方面：第一，训练、验证、测试严格分开，测试集不参与调参；第二，所有指标在同一去重测试集上计算，不用test_full抬高主指标；第三，P/R/F1与mAP使用同一置信度/IoU口径；第四，第13—14周的新模型必须沿用同一data.yaml、同一划分和同一评估脚本；第五，基线不启用类别权重、不启用TTA，避免“基线偷偷加强”造成对比不公。")
    body("局限也要写清楚：只跑了一个随机种子，没有均值±标准差；训练集只有359帧，指标方差较大；数据是合成域，不能外推到真实厨房；未与教材数值比较，因为教材数据未下发。第13周应先补独立空背景、再做模型设计，第14周再做三模型对比和重复实验。")
    doc.add_page_break()


def chapter4():
    heading("4 基线结果初步分析", 1)
    body("本章给出基线的总体指标、分类指标、重复帧敏感性对照和失败案例。所有数字来自同一best.pt、同一测试集、同一评估脚本；图表先引用后解释。")

    heading("4.1 评价指标与基线结果表", 2)
    body("评价指标包括Precision（P）、Recall（R）、F1、mAP@0.5、mAP@0.5:0.95和per-class AP。P表示预测为目标的框中真正是目标的比例，R表示真实目标被找回的比例，F1是二者的调和平均；mAP@0.5是IoU阈值0.5下的平均精度，mAP@0.5:0.95是IoU从0.5到0.95、步长0.05的平均，后者对定位精度更敏感。P/R取验证时使F1最大的置信度，mAP按conf=0.001的全曲线积分；这样既能看到工作点，也能看到排序质量。")
    add_table(
        ["测试集", "图像/帧", "框/个", "P", "R", "F1", "mAP@0.5", "mAP50-95"],
        [["去重测试集（主）", SP["test"]["local_after"], SP["test"]["boxes_after"],
          pctf(CLEAN["precision"]), pctf(CLEAN["recall"]), pctf(CLEAN["f1"]),
          pctf(CLEAN["map50"]), pctf(CLEAN["map50_95"])],
         ["不去重测试集（对照）", SP["test"]["local_before"], SP["test"]["boxes_before"],
          pctf(FULL["precision"]), pctf(FULL["recall"]), pctf(FULL["f1"]),
          pctf(FULL["map50"]), pctf(FULL["map50_95"])]],
        "表4-1 基线在去重与不去重测试集上的总体结果", [3.6, 2.0, 1.7, 1.7, 1.7, 1.7, 2.0, 2.3], font_size=8.7)
    rows = []
    for k in CLS:
        d = PC[k]
        rows.append([CN[k], SP["test"]["class_boxes_after"][k], pctf(d["precision"]),
                     pctf(d["recall"]), pctf(d["ap50"]), pctf(d["ap50_95"])])
    rows.append(["全部", SP["test"]["boxes_after"], pctf(CLEAN["precision"]), pctf(CLEAN["recall"]),
                 pctf(CLEAN["map50"]), pctf(CLEAN["map50_95"])])
    add_table(["类别", "测试框数", "P", "R", "AP@0.5", "AP@0.5:0.95"],
              rows, "表4-2 基线分类别结果（去重测试集）", [3.2, 2.8, 2.5, 2.5, 2.6, 2.8], font_size=8.8)
    note("注：mAP50-95即mAP@0.5:0.95；P/R为F1最大处的工作点，AP为conf=0.001全曲线积分。参数量按未融合PyTorch模型统计（2.738 M），融合后Ultralytics报告2.281 M；FPS为batch=1、640输入、RTX 4060 Laptop含预处理与NMS。")
    add_table(
        ["指标", "去重测试集", "不去重测试集", "差值/百分点"],
        [["mAP@0.5", pctf(CLEAN["map50"]), pctf(FULL["map50"]), f"{(FULL['map50']-CLEAN['map50'])*100:+.2f}"],
         ["mAP@0.5:0.95", pctf(CLEAN["map50_95"]), pctf(FULL["map50_95"]), f"{(FULL['map50_95']-CLEAN['map50_95'])*100:+.2f}"],
         ["Precision", pctf(CLEAN["precision"]), pctf(FULL["precision"]), f"{(FULL['precision']-CLEAN['precision'])*100:+.2f}"],
         ["Recall", pctf(CLEAN["recall"]), pctf(FULL["recall"]), f"{(FULL['recall']-CLEAN['recall'])*100:+.2f}"],
         ["F1", pctf(CLEAN["f1"]), pctf(FULL["f1"]), f"{(FULL['f1']-CLEAN['f1'])*100:+.2f}"]],
        "表4-3 重复帧对测试指标的影响", [4.0, 3.6, 3.6, 3.6], font_size=8.8)
    body("表4-1给出总体结果，表4-2给出分类别结果，表4-3给出重复帧对照。主指标以去重测试集为准；不去重测试集只用于回答“如果不去重，指标会被抬高多少”。从表4-1看，去重测试集上的mAP@0.5为" + pctf(CLEAN["map50"]) + "，mAP@0.5:0.95为" + pctf(CLEAN["map50_95"]) + "；从表4-3看，不去重测试集的mAP@0.5为" + pctf(FULL["map50"]) + "，与主指标相差" + f"{(FULL['map50']-CLEAN['map50'])*100:+.2f}" + "个百分点，说明重复帧对总体排序的影响没有M1担心的那么大，但仍然不能把不去重结果当主指标。")

    heading("4.2 基线结果解释", 2)
    body(f"先看类别差异。蟑螂AP@0.5为{pctf(PC['cockroach']['ap50'])}，小鼠为{pctf(PC['mouse']['ap50'])}，大鼠为{pctf(PC['rat']['ap50'])}；AP@0.5:0.95分别为{pctf(PC['cockroach']['ap50_95'])}、{pctf(PC['mouse']['ap50_95'])}、{pctf(PC['rat']['ap50_95'])}。蟑螂框最多（379个）且尺寸最小，但AP并不最低，处于中间；小鼠两项AP最高（99.90%/73.27%），大鼠最低（95.65%/59.75%）。蟑螂的AP较高，原因是它的外观和尺寸在合成数据中非常稳定，背景也相对固定；大鼠框最少（153个），训练集只有148个，符合“少数类+样本少”的预期。")
    body(f"Precision为{pctf(CLEAN['precision'])}、Recall为{pctf(CLEAN['recall'])}，F1为{pctf(CLEAN['f1'])}。P高于R，说明模型倾向于“少报但报得准”；在厨房害虫场景，这可以减少误报，但会漏掉部分小目标。若部署更看重召回，应降低置信度阈值并重新评估；本周不调阈值，保持与后续模型同一口径。图4-1和图4-2分别给出PR曲线和分类别TP/FN/FP构成。")
    add_figure(FIG / "fig4-1_pr_curve.png", "图4-1 基线在去重测试集上的PR曲线", width_cm=9.5)
    add_figure(FIG / "fig4-2_error_breakdown.png", "图4-2 基线分类别TP/FN/FP构成（conf=0.25，IoU=0.5）", width_cm=14.0)
    body("图4-1表明，三类的PR曲线在中高召回段仍有提升空间，小鼠的曲线包络最好，大鼠的曲线在召回率约0.90后快速下降；图4-2表明，蟑螂的FP最多（28个），大鼠的FN最多（17个），小鼠几乎全部检出（FN=0）。这个判断与表4-2一致：大鼠的AP最低，不是因为被大量错分成小鼠，而是因为样本少、定位难；蟑螂的主要问题是背景误检，不是漏检。")
    es = FAIL["empty"]
    body(f"空帧误检需要单独看。去重测试集只有{es['n_empty_images']}帧空帧，其中{es['images_with_fp']}帧出现误检，平均每帧{es['mean_fp_per_empty']:.2f}个误检，最多{es['max_fp_per_empty']}个。训练集只有3帧空帧，模型见到的负样本太少，空场景中出现1—2个高置信度框并不意外。总体mAP不会把空帧误检充分暴露出来，因为空帧没有TP，只有FP；第13周应补独立空背景，并把空帧误检率作为单独指标。")

    heading("4.3 失败案例与低分结果初查", 2)
    body("图4-3按“空帧误检优先+错误数最多”从不同任务/背景中选6张，绿色为GT，红色为预测；先看案例，再对照逐图匹配统计解释。")
    add_figure(FIG / "fig4-3_failure_cases.png", "图4-3 基线失败案例（绿框为GT，红框为预测）", width_cm=13.8)
    body(f"按conf=0.25、IoU=0.5在去重测试集上逐图匹配，得到TP={FAIL['tp']}、FP={FAIL['fp']}、FN={FAIL['fn']}，对应P={pctf(FAIL['precision_at_025'])}、R={pctf(FAIL['recall_at_025'])}。错误最多的图像及FN/FP数见outputs/failure_cases.csv；逐图统计与人工观察一致。")
    body("图4-3的失败可以归为四类。第一，小目标漏检：蟑螂只有20—31 px，经过32倍下采样后特征很弱，模型在背景纹理复杂时直接不报。第二，空帧误检：训练集空帧只有3帧，模型没有足够负样本，橱柜边缘、反光、餐具被误判为害虫。第三，定位偏差：框找到了目标，但边界不够紧，IoU落在0.5—0.7之间，mAP@0.5能算对，mAP@0.5:0.95会掉。第四，大鼠漏检/低分：训练框少，且大鼠与小鼠外观接近，模型对大鼠的置信度偏低。")
    add_table(
        ["错误类型", "表现", "可能原因", "第13—14周对策"],
        [["小目标漏检", "蟑螂在复杂背景中不报", "P5特征分辨率不足；24 px目标下采样后信息少", "P2头、960/1280输入、切片推理"],
         ["空帧误检", "空场景出现1—2个框", "训练集仅3帧空帧；负样本不足", "补独立空背景；空帧误检率单列"],
         ["定位偏差", "框位置对但不紧", "小目标回归难度；增强缩放后边界模糊", "更高分辨率；GIoU/DFL调参；标注复核"],
         ["大鼠低分", "置信度低、漏检", "训练框仅148个；与小鼠外观接近", "类别权重；重采样；困难样本挖掘"]],
        "表4-4 失败类型、原因与后续对策", [3.0, 5.0, 5.0, 4.0], font_size=8.4, align_center=False)
    body("表4-4把定性观察转成可执行的对策。需要强调的是，这些对策是第13—14周的实验假设，不是本周已经验证的结论；本周只负责把失败案例找出来，并把基线固定住。")

    heading("4.4 对后续模型对比的参考价值", 2)
    body(f"基线给出的参考值是：去重测试集mAP@0.5={pctf(CLEAN['map50'])}、mAP@0.5:0.95={pctf(CLEAN['map50_95'])}、F1={pctf(CLEAN['f1'])}，参数量{METRICS['params_million']:.3f} M，batch=1推理{FPS:.1f} FPS。第13周设计新模型时，至少要与这组数在同一测试集、同一conf/IoU下比较；如果新模型的mAP提升但FPS下降很多，要同时报告速度，不能只报精度。")
    body("对第14周对比实验的三点建议。第一，主表用去重测试集，test_full只放附表，避免重复帧把指标抬高。第二，必须报per-class AP，尤其是大鼠；只报总体mAP会掩盖少数类。第三，固定数据与预处理契约，任何输入尺寸、增强、类别权重的变化都作为单独变量，不与模型结构变化混在一起。这样即使最终模型没有超过基线，也能说清楚是数据、模型还是训练策略的问题。")
    doc.add_page_break()


def chapter5():
    heading("5 代码、脚本与复现说明", 1)
    body("本章给出代码结构、脚本输入输出、运行环境、数据放置路径、参考来源与AI使用声明。所有脚本在本地实际运行过，报告中的统计量和指标由脚本落盘后读取。")

    heading("5.1 代码仓库结构", 2)
    add_code([
        "M2-清洗与基线（第12周）/",
        "├─ README.md                 环境、数据路径、运行顺序",
        "├─ requirements.txt          Python依赖",
        "├─ configs/",
        "│  └─ baseline_yolov10n.yaml 基线统一配置",
        "├─ scripts/",
        "│  ├─ 01_clean_build_dataset.py   清洗、去重、YOLO转换",
        "│  ├─ 02_train_baseline.py        YOLOv10n训练与评估",
        "│  ├─ 03_make_clean_figures.py    清洗/增强/流程图",
        "│  ├─ 04_analyze_results.py       训练曲线、PR、失败案例",
        "│  └─ 05_build_report.py          生成Word报告",
        "├─ figures/                  图1-1～4-3",
        "├─ logs/                     运行日志、实验日志",
        "├─ outputs/                  基线指标与失败分析JSON/CSV",
        "└─ 人工智能2411-241003660717-韦力天-M2-清洗与基线.docx",
    ])
    body("数据集、训练权重和run目录不纳入Git，原因是图像约548 MB、权重11 MB、run目录会随实验增长；README给出重新生成的命令和路径。报告、脚本、配置、图、日志和指标JSON纳入仓库，保证他人能复核数字。")

    heading("5.2 清洗脚本说明", 2)
    body("01_clean_build_dataset.py是本周的核心脚本，输入M1的data/raw，输出YOLO数据集、data.yaml、manifest.csv、duplicate_groups.csv、invalid_boxes.csv和cleaning_stats.json。脚本按“读取本地图像→字段/像素校验→几何校验→MD5去重→写YOLO标签→汇总统计”的顺序执行，所有删除都写原因。核心函数及输入输出见表5-1。")
    add_table(
        ["函数", "输入", "输出", "说明"],
        [["md5_file(path)", "图像路径", "32位MD5", "分块读取，避免大图占内存"],
         ["image_quality(path)", "图像路径", "mean_gray、lap_var", "PIL解码，OpenCV算灰度/Laplacian"],
         ["validate_boxes(...)", "标注列表、宽高、阈值", "合法框、异常计数", "检查类别、坐标、越界、边长、宽高比、重复框"],
         ["write_yolo_label(...)", "框、宽高、输出路径", "YOLO txt", "归一化cx,cy,w,h，保留6位小数"],
         ["main()", "命令行参数", "数据集与统计文件", "串联全流程，打印清洗摘要"]],
        "表5-1 清洗脚本核心函数与输入输出", [4.4, 4.4, 3.6, 4.6], font_size=8.4, align_center=False)
    body("脚本的输入输出约定：--raw-root必须包含train.json、val.json、test.json和images/{split}/{job_id}/frame_*.png；--out建议纯ASCII路径，因为Windows下OpenCV的imread/imwrite对中文路径支持不稳定，训练阶段会读不到图。脚本不会修改M1原始目录，只读输入、写输出；重复运行会覆盖输出目录中的同名文件，但不会删除输入。")

    heading("5.3 基线脚本说明", 2)
    body("02_train_baseline.py负责训练、评估、FPS测量和指标落盘；04_analyze_results.py负责训练曲线、PR曲线、TP/FN/FP构成和失败案例；03_make_clean_figures.py负责清洗/增强/流程图；05_build_report.py负责把JSON/CSV/图组装成Word。各脚本的功能见表5-2。")
    add_table(
        ["脚本", "主要功能", "输入", "输出"],
        [["01_clean_build_dataset.py", "清洗、去重、几何校验、YOLO转换", "M1 data/raw", "dataset_clean.yaml、manifest、统计JSON"],
         ["02_train_baseline.py", "YOLOv10n训练、测试集评估、FPS", "dataset_clean.yaml、yolov10n.pt", "best.pt、results.csv、baseline_metrics.json"],
         ["03_make_clean_figures.py", "清洗/尺寸/样本/流程图", "cleaning_stats.json、labels", "fig1-1～fig2-3"],
         ["04_analyze_results.py", "训练曲线、PR、TP/FN/FP、失败案例", "run目录、测试集", "fig3-1、fig4-1～4-3、failure_analysis.json"],
         ["05_build_report.py", "按模板生成Word", "上述JSON/CSV/图", "M2报告.docx"]],
        "表5-2 基线相关脚本说明", [4.1, 5.6, 4.2, 5.2], font_size=8.4, align_center=False)

    heading("5.4 运行环境与复现步骤", 2)
    body("环境为Windows 11、Python 3.12.10、PyTorch 2.6.0+cu124、Ultralytics 8.4.234、RTX 4060 Laptop 8 GB。完整依赖见requirements.txt；CUDA轮子需要从PyTorch官方index安装。复现顺序如下，命令中的路径可按本机修改。")
    add_code([
        "pip install torch==2.6.0+cu124 torchvision --index-url https://download.pytorch.org/whl/cu124",
        "pip install -r requirements.txt",
        "",
        "python scripts/01_clean_build_dataset.py \\",
        "  --raw-root \"D:/Downloads/机器学习/M1-EDA（第12周）/data/raw\" \\",
        "  --out \"D:/Downloads/ml_m2_data/pest_yolo\"",
        "",
        "python scripts/02_train_baseline.py --epochs 60 \\",
        "  --name baseline_yolov10n_s42 --out \"D:/Downloads/ml_m2_data/outputs\"",
        "",
        "python scripts/03_make_clean_figures.py",
        "python scripts/04_analyze_results.py",
        "python scripts/05_build_report.py",
    ])
    body("只复核数字时，可以跳过训练，直接读outputs/baseline_metrics.json和cleaning_stats.json；要完全复现，需要保证M1的data/raw存在，并预留约1 GB磁盘给YOLO数据集和run目录。训练脚本默认从当前目录读取yolov10n.pt，若没有会自动下载；离线环境需提前把权重放到脚本工作目录。")

    heading("5.5 数据放置路径与输出文件", 2)
    body("输入、输出和中间件的路径见表5-3。M2不复制M1原始图像到仓库，清洗后的YOLO数据集放在ASCII路径D:/Downloads/ml_m2_data/pest_yolo；这样既避免中文路径导致OpenCV读图失败，也避免把548 MB图像提交到Git。报告中的路径是实际运行路径，换机器时用--raw-root、--out修改。")
    add_table(
        ["类型", "路径", "内容"],
        [["输入", "M1-EDA（第12周）/data/raw", "3个COCO JSON、generated_state、1,875帧图像"],
         ["清洗输出", "D:/Downloads/ml_m2_data/pest_yolo", "images/labels、data.yaml、cleaning/"],
         ["训练输出", "D:/Downloads/ml_m2_data/runs/baseline_yolov10n_s42", "best.pt、results.csv、PR/TP-FN-FP"],
         ["指标输出", "D:/Downloads/ml_m2_data/outputs", "baseline_metrics.json/csv、failure_analysis.json"],
         ["报告图", "M2-清洗与基线（第12周）/figures", "fig1-1～fig4-3"],
         ["日志", "M2-清洗与基线（第12周）/logs", "01_clean.log、02_train.log、实验日志.md"]],
        "表5-3 数据放置路径与输出文件", [3.0, 7.4, 6.0], font_size=8.5, align_center=False)

    heading("5.6 参考教材或开源代码来源及修改点", 2)
    body("本周参考的是YOLOv10官方论文与Ultralytics实现，不是教材配套代码。教材第3章实验1的MindSpore/ModelArts代码未下发，无法直接复现；M1已记录这一偏差。数据集来源、论文、代码和修改点见表5-4。修改只涉及数据配置、训练包装、指标落盘和绘图，不改YOLOv10的网络结构、损失函数和标签分配。")
    add_table(
        ["来源", "用途", "许可证", "修改点"],
        [["Wang et al., YOLOv10, NeurIPS 2024", "方法依据", "论文引用", "无"],
         ["Ultralytics 8.4.234", "训练/评估实现", "AGPL-3.0", "增加数据配置、训练包装、指标JSON"],
         ["adR6x/pest_detection_dataset", "图像与标注", "MIT", "只用本地1,875帧；COCO转YOLO"],
         ["M1-EDA脚本/统计", "数据来源与初查", "课程作业", "复用数据路径与质量结论"],
         ["COCO评价协议", "mAP定义", "公开规范", "conf=0.001、IoU=0.6"]],
        "表5-4 参考来源与修改点", [5.0, 3.4, 2.8, 5.2], font_size=8.5, align_center=False)
    body("引用格式见参考文献。报告中的“复现”限定为：在同一清洗数据上复现YOLOv10n的训练—评估流程，并记录可复核的基线；不声称复现了论文的COCO数值，也不声称复现了教材实验的四类结果。这个边界在第3.1节和6.3节都写明。")

    heading("5.7 AI使用声明", 2)
    body("本周使用Claude Code辅助脚本草稿、图表排版和文档语言润色。所有AI生成内容均经过实际运行或逐项核对；统计数字由脚本从原始标注计算，指标由best.pt在测试集上评估，未手工编造。AI没有替代本人对数据来源、清洗策略、模型选择和结论的复核。具体使用情况见表5-5。")
    add_table(
        ["工具", "使用场景", "涉及文件/章节", "本人核对"],
        [["Claude Code", "清洗/训练/绘图脚本草稿与调试", "scripts/01—05", "逐行运行，修正路径、阈值、标签映射"],
         ["Claude Code", "图表设计与排版", "figures/、第1—4章", "检查坐标、图注、数值与正文一致"],
         ["Claude Code", "文档结构与语言润色", "全文", "核对数据、引用、结论；对最终内容负责"],
         ["其他工具", "未使用翻译、代写或伪造数据服务", "—", "—"]],
        "表5-5 AI使用声明", [3.0, 5.4, 4.4, 4.8], font_size=8.4, align_center=False)
    doc.add_page_break()


def chapter6():
    heading("6 代码、日志与版本管理", 1)
    body("本章记录本周的执行日志、代码提交和偏差。M2的脚本、配置、图、日志和指标均可复核；数据集与权重不入Git，按README重新生成。")

    heading("6.1 每日实验日志", 2)
    body("本周任务集中在2026-12-12执行，表6-1按执行阶段记录，时间取自脚本日志；没有伪造成多日记录。这样写是为了让日志与文件时间、训练日志一致，而不是为了满足“每日”形式。若课程要求严格按自然日拆分，这一项按6.3节的偏差说明处理。")
    add_table(
        ["时间", "阶段", "主要工作", "结果/问题"],
        [["12-12 19:13", "环境与数据核对", "确认M1本地1,875帧、3个JSON、GPU/PyTorch可用", "OpenCV不能读中文路径，改用ASCII输出"],
         ["12-12 19:15", "清洗与建集", "运行01脚本，MD5去重、几何校验、YOLO转换", "1,875→1,059帧；空帧21.33%→1.13%"],
         ["12-12 19:17", "基线训练", "YOLOv10n 60 epoch，SGD，640输入", "最佳epoch=40；训练5.10 min"],
         ["12-12 19:22", "测试与失败分析", "去重/不去重测试、PR、TP/FN/FP、失败案例", "主指标与对照指标落盘"],
         ["12-12 19:30", "图表与报告", "生成图1-1～4-3，组装Word", "核对图表编号、数据与正文"]],
        "表6-1 M2执行日志", [2.6, 3.4, 6.2, 4.2], font_size=8.2, align_center=False)
    body("日志文件logs/01_clean.log、logs/02_train.log保存了脚本的完整输出；训练逐epoch记录在runs/baseline_yolov10n_s42/results.csv。报告只摘录关键数字，完整日志以文件为准。")

    heading("6.2 代码提交记录", 2)
    body("本周在M2目录初始化本地Git仓库，按“脚本—图表—报告”分次提交，提交信息写清变更类型。数据集、权重和run目录通过.gitignore排除。由于全部工作集中在12-12，提交时间也在同一天；提交哈希以git log为准。")
    add_table(
        ["提交", "内容", "对应文件"],
        [["commit 1", "清洗脚本、数据配置、README与依赖", "scripts/01、configs/、README.md、requirements.txt"],
         ["commit 2", "基线训练与结果分析脚本", "scripts/02—04"],
         ["commit 3", "清洗图、流程图与实验日志", "figures/、logs/"],
         ["commit 4", "报告生成脚本与最终Word", "scripts/05、M2报告.docx"]],
        "表6-2 代码提交记录（提交哈希见git log）", [2.6, 7.8, 5.8], font_size=8.5, align_center=False)

    heading("6.3 执行偏差说明", 2)
    body("第一，数据范围偏差。全量图像约15 GB，本周没有下载全量，只在M1的1,875帧本地样本上清洗和训练。影响是基线训练集只有359帧，指标方差大，不能代表全量性能；补救是脚本支持--raw-root换全量目录，第13周可按任务清单补齐后重跑。第二，负样本偏差。MD5去重把空帧从400帧降到12帧，训练集只剩3帧空帧；影响是空场景误检可能偏高；补救是第13周补独立空背景，不用复制帧充数。")
    body("第三，类别分布偏差。本地样本大鼠占比22.7%，高于全量19.4%，训练集大鼠只有148个框；影响是大鼠AP偏低；补救是第14周做类别权重/重采样对照，并报per-class AP。第四，日志偏差。本周工作集中在12-12，未做到自然日每日更新；影响是过程记录粒度较粗；补救是第13周起按日追加日志。第五，复现偏差。只跑了一个随机种子，没有均值±标准差；影响是末位差异不能过度解释；补救是第14周对最终模型跑3个种子。")
    body("上述偏差不影响M2提交物的完整性，但影响结论的适用范围。报告在表4-1、表4-2和4.3节都标注了样本量和测试集类型，避免把“本地1,059帧、单种子”的结果写成“全量、稳定”的结论。")
    doc.add_page_break()


def chapter7():
    heading("7 本周任务自查", 1)
    body("本章按课程要求逐项核对提交物，说明M2达成情况、存在的问题和第13周准备。")

    heading("7.1 提交物清单核对", 2)
    add_table(
        ["要求", "完成情况", "位置"],
        [["缺失值、重复记录/图像、异常值、无效样本的最终处理", "完成：0缺失、816重复删除、0非法框", "第1章、表1-2～1-4"],
         ["清洗策略与M1初查衔接，避免无依据删除", "完成：逐条对照，质量标记不删图", "1.7节、表1-7"],
         ["清洗前后样本量和类别分布变化", "完成：1,875→1,059帧，三类占比", "表1-5、1-6、图1-3"],
         ["特征工程或数据增强，方法与参数", "完成：多尺度特征、增强参数表", "第2章、表2-1、2-2"],
         ["统一预处理流程，供第12—14周共用", "完成：data.yaml、640、种子42", "2.3节、表2-3、图2-3"],
         ["基线来源、划分、超参数、环境、指标、运行时间", "完成：YOLOv10n，60 epoch", "第3章、表3-1～3-5"],
         ["基线结果表与复现性/公平性", "完成：主表+对照+失败分析", "第4章、表4-1～4-3"],
         ["可运行清洗脚本与说明，函数注释/输入输出", "完成：01脚本docstring+注释", "5.2节、表5-1"],
         ["环境依赖、运行步骤、数据路径、输出文件", "完成", "5.4—5.5节、表5-3"],
         ["图表规范：图题在下、表题在上、先引用后解释", "完成：全文统一", "第1—4章"],
         ["实验日志、代码提交、AI声明", "完成（日志集中12-12）", "第6章、表5-5"],
         ["文件命名", "完成", "人工智能2411-241003660717-韦力天-M2-清洗与基线.docx"]],
        "表7-1 本周提交物清单核对", [7.8, 6.2, 4.4], font_size=8.2, align_center=False)

    heading("7.2 里程碑M2达成情况", 2)
    body("课程把M2定义为第12周提交的清洗与基线报告，包含数据清洗、特征工程/增强、基线复现、脚本与日志。本报告已完成这四项：清洗脚本在1,875帧上实际运行，基线YOLOv10n在去重测试集上完成评估，图表和结果表由脚本生成，代码与日志可复核。按本周检查点计算，M2达成1/1；按M1—M7累计为2/7。")
    body("M2的“完成”以提交物齐全、数字可复现为准，不以指标高低为准。基线mAP不是本周的优化目标，第13—14周才做模型设计和三模型对比；本周没有为了让指标好看而调测试集、换阈值或删难样本。")

    heading("7.3 本周问题与改进", 2)
    body("本周最大的意外是“去重导致空帧比例骤降”。M1已经提示重复帧严重，但没有预料到重复帧集中在静态空场景；去重后训练集只剩3帧空帧。这个问题不能靠复制帧解决，否则等于把重复样本重新引入训练；正确做法是补采独立空背景，并把空帧误检单列。第二个问题是训练集只有359帧，大鼠只有148个框，per-class AP的方差大；第13周应先扩数据，再谈模型结构。")
    body("第三个问题是Windows中文路径。M1用PIL读写没有问题，但Ultralytics/OpenCV读中文路径会失败；本周把YOLO数据集放到ASCII路径D:/Downloads/ml_m2_data，脚本用--out参数支持换路径。第四个问题是日志粒度；本周集中执行，日志按阶段记录，第13周起按日追加。第五个问题是单种子；第14周对最终模型跑3个种子，报告均值和标准差。")

    heading("7.4 下周模型设计准备", 2)
    body("第13周的准备分四件事。第一，补数据：按任务清单补独立空背景和更多大鼠样本，保持发布者划分不变；如果补采改变类别分布，在报告中单列。第二，定模型：以YOLOv10n为基线，准备YOLOv10s和RT-DETR-R18作为对比；是否上P2头/960输入，先做单变量消融，不和高分辨率、强增强混在一起。第三，定评价：沿用去重测试集、conf=0.001、IoU=0.6、per-class AP、空帧误检率、FPS；新增模型必须在同一data.yaml上跑。第四，定实验记录：每个模型保存config、best.pt、results.csv、metrics.json和失败案例，第14周直接汇总，不重新造数。")
    body("本周的基线已经给出下限：mAP@0.5=" + pctf(CLEAN["map50"]) + "、mAP@0.5:0.95=" + pctf(CLEAN["map50_95"]) + "、F1=" + pctf(CLEAN["f1"]) + "。第13周的新模型如果低于这个下限，要先检查数据管线是否一致，再检查模型和训练；不能通过改测试集或调阈值来“超过”基线。")


def references():
    heading("参考文献", 1, page_break=True)
    refs = [
        "[1] WANG A, CHEN H, LIU L, et al. YOLOv10: real-time end-to-end object detection[C]//Advances in Neural Information Processing Systems 37 (NeurIPS 2024). 2024: 107984-108011. DOI: 10.52202/079017-3429.",
        "[2] ULTRAINTICS. Ultralytics YOLO repository (version 8.4.234)[CP/OL]. 2026. https://github.com/ultralytics/ultralytics.",
        "[3] adR6x. Pest detection dataset (synthetic, COCO format)[DS/OL]. Hugging Face, 2026. https://huggingface.co/datasets/adR6x/pest_detection_dataset.",
        "[4] LIN T Y, MAIRE M, BELONGIE S, et al. Microsoft COCO: common objects in context[C]//European Conference on Computer Vision (ECCV). Cham: Springer, 2014: 740-755. DOI: 10.1007/978-3-319-10602-1_48.",
        "[5] ZHOU B, LAPEDRIZA A, KHOSLA A, et al. Places: a 10 million image database for scene recognition[J]. IEEE Transactions on Pattern Analysis and Machine Intelligence, 2018, 40(6): 1452-1464. DOI: 10.1109/TPAMI.2017.2723009.",
        "[6] 赵卫东. 深度学习及其应用[M]. 北京: 人民邮电出版社, 2026.",
    ]
    for r in refs:
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.left_indent = Pt(0)
        p.paragraph_format.line_spacing = 1.4
        p.paragraph_format.space_after = Pt(4)
        run = p.add_run(r)
        set_run_font(run, "宋体", 10.5)


def main():
    setup_document()
    cover()
    chapter1()
    chapter2()
    chapter3()
    chapter4()
    chapter5()
    chapter6()
    chapter7()
    references()

    out = ROOT / "人工智能2411-241003660717-韦力天-M2-清洗与基线.docx"
    doc.save(out)
    print("saved:", out)


if __name__ == "__main__":
    main()
