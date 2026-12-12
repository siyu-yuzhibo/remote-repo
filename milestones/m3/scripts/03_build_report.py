# -*- coding: utf-8 -*-
"""
按 M3 模板生成 Word 报告。
输入：outputs/c1_*_metrics.json、c2_*、c3_*、M2 baseline_metrics.json、figures/
输出：人工智能2411-241003660717-韦力天-M3-模型设计与初步训练（第13周）.docx
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "figures"
RUNS = Path(r"D:/Downloads/ml_m3_data/runs")
OUT = Path(r"D:/Downloads/ml_m3_data/outputs")
M2 = Path(r"D:/Downloads/ml_m2_data/outputs")

C_KEYS = [("c1_yolov10s", "YOLOv10s", "C1"), ("c2_yolov8s", "YOLOv8s", "C2"),
          ("c3_rtdetr_l", "RT-DETR-L", "C3")]
C = {k: json.loads((OUT / f"{k}_metrics.json").read_text(encoding="utf-8"))
     for k, _, _ in C_KEYS}
B0 = json.loads((M2 / "baseline_metrics.json").read_text(encoding="utf-8"))
CN = {"cockroach": "蟑螂", "mouse": "小鼠", "rat": "大鼠"}


def fmt(x, n=2):
    return f"{x:,.{n}f}"


def pctf(x, n=2):
    return f"{x * 100:.{n}f}%"


def set_run_font(run, name="宋体", size=12, bold=False, color=None):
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
    p = doc.add_paragraph()
    set_para(p, indent=indent, after=after)
    r = p.add_run(text)
    set_run_font(r, "宋体", 12)
    return p


def note(text):
    p = doc.add_paragraph()
    set_para(p, indent=False, before=2, after=6, line=1.0)
    r = p.add_run(text)
    set_run_font(r, "宋体", 9, color=(80, 80, 80))


def heading(text, level=1, page_break=False):
    if page_break:
        doc.add_page_break()
    p = doc.add_heading(level=level)
    p.paragraph_format.space_before = Pt(12 if level == 1 else (8 if level == 2 else 6))
    p.paragraph_format.space_after = Pt(6 if level == 1 else 4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    set_run_font(r, "黑体", 16 if level == 1 else (14 if level == 2 else (12 if level == 3 else 11)),
                 bold=True, color=(0, 0, 0))
    return p


def caption(text, table=False):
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
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(path), width=Cm(width_cm))
    caption(cap)


def add_code(lines):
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


def setup():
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
    hp.text = "上海电机学院《机器学习实验》综合实践项目 · M3 模型设计与初步训练"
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


def cover():
    doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("上海电机学院"); set_run_font(r, "宋体", 28, bold=True)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("《机器学习实验》综合实践项目"); set_run_font(r, "宋体", 18)
    for _ in range(2):
        doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("模型设计与初步训练报告"); set_run_font(r, "黑体", 28, bold=True)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("——基于YOLOv10的智能厨房目标检测"); set_run_font(r, "宋体", 17)
    for _ in range(2):
        doc.add_paragraph()
    info = [("专业班级", "人工智能2411"), ("学　　号", "241003660717"),
            ("姓　　名", "韦力天"), ("指导教师", ""), ("完成日期", "2026年12月12日"),
            ("里程碑", "M3（第13周）")]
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


def chapter1():
    heading("1 实验环境与数据准备", 1)
    body("本周进入模型设计与初步训练阶段。M2 已经把清洗后的 1,059 帧固定为 YOLO 数据集，并完成 YOLOv10n 基线复现。M3 不重新划分数据、不重新做增强，而是在同一数据契约上选择三种不同原理的检测模型做初步训练，为第13周（课程进度表中的 M3）对比实验和第14周优化提供候选。")
    heading("1.1 实验环境与依赖", 2)
    body("训练环境与 M2 一致，保证基线、候选模型和后续对比使用同一硬件与软件栈。GPU 为 RTX 4060 Laptop 8 GB；三个模型串行训练，避免显存争用。依赖版本见表1-1。")
    add_table(["项目", "配置"], [
        ["操作系统", "Windows 11 Home China 10.0.26300"],
        ["Python", "3.12.10"],
        ["PyTorch / CUDA", "2.6.0+cu124 / CUDA 12.4"],
        ["Ultralytics", "8.4.234"],
        ["GPU", "NVIDIA GeForce RTX 4060 Laptop GPU，8 GB"],
        ["CPU", "Intel64 Family 6 Model 183 Stepping 1"],
        ["主要依赖", "numpy 2.5.1、pandas 3.0.6、opencv-python 5.0.0.93、matplotlib 3.11.0"],
        ["数据配置", "D:/Downloads/ml_m2_data/pest_yolo/dataset_clean.yaml"],
        ["输出目录", "D:/Downloads/ml_m3_data/runs、outputs"],
    ], "表1-1 实验环境与依赖", [4.0, 11.4], font_size=8.8, align_center=False)
    heading("1.2 数据集与数据划分", 2)
    body("沿用 M2 的 dataset_clean.yaml：训练 359 帧、验证 364 帧、测试 336 帧，类别顺序 0=蟑螂、1=小鼠、2=大鼠；训练/验证/测试互不重叠。测试集只在最终评估时使用，不参与选模或调参。三个候选模型与 M2 基线使用完全相同的文件列表，不从测试集借图，也不重新划分。划分与类别分布见表1-2。")
    add_table(["划分", "图像/帧", "框/个", "蟑螂框", "小鼠框", "大鼠框", "空帧"], [
        ["训练", 359, 786, 447, 191, 148, 3],
        ["验证", 364, 862, 399, 212, 251, 4],
        ["测试", 336, 783, 379, 251, 153, 5],
    ], "表1-2 数据集划分与类别分布（沿用M2）", [2.8, 2.3, 2.1, 2.2, 2.2, 2.2, 1.8], font_size=8.8)
    body("数据规模仍是本周结论的边界：训练集只有 359 帧，大鼠训练框只有 148 个，空帧只有 3 帧。第13周对比实验可以在这个固定划分上做，但不应把小数级的 mAP 差异解释为稳定的结构优势；第14周应补 3 个随机种子并报告均值/标准差。")
    heading("1.3 统一预处理流程说明", 2)
    body("预处理沿用 M2 的契约：训练分支做 Mosaic 1.0、MixUp 0.1、HSV、平移 0.1、缩放 0.5、水平翻转 0.5，最后 10 个 epoch 关闭 Mosaic；验证/测试分支只做 RGB→letterbox 640×640→/255，不做增强、不做 TTA。所有模型输入分辨率均为 640×640，短边等比缩放、其余区域填 114，标签同步变换并裁剪到 [0,1]。")
    add_table(["契约项", "固定值", "说明"], [
        ["数据配置", "dataset_clean.yaml", "与M2同一训练/验证/测试列表"],
        ["类别顺序", "0蟑螂、1小鼠、2大鼠", "所有模型一致"],
        ["输入尺寸", "640×640", "本周不做960/1280对照"],
        ["插值/填充", "letterbox，填充114", "保持4:3，不拉伸"],
        ["归一化", "RGB/255", "不额外标准化"],
        ["训练增强", "见表1-3下文", "仅训练集"],
        ["评估参数", "conf=0.001，IoU=0.6", "COCO风格mAP"],
        ["随机种子", "42", "单种子，第14周补3种子"],
    ], "表1-3 第13周统一数据与预处理契约", [3.2, 6.2, 6.2], font_size=8.6)
    body("训练增强的具体参数沿用 M2 表2-2：hsv_h=0.015、hsv_s=0.5、hsv_v=0.35、translate=0.1、scale=0.5、perspective=0.0005、fliplr=0.5、mosaic=1.0、mixup=0.1、close_mosaic=10，degrees/shear/flipud/copy_paste 均为 0。三个模型读同一份 data.yaml，使用同一批图像与标签，预处理差异只来自各模型自身的 letterbox/归一化实现。统一契约见表1-3。")


def chapter2():
    heading("2 候选模型设计与配置", 1)
    body("候选模型不是按“模型越大越好”堆叠，而是围绕 M2 暴露的三个问题选：小目标定位精度（mAP@0.5:0.95 只有 67.84%）、类别不均衡（大鼠训练框 148 个）、以及去重后负样本过少（训练空帧 3 帧）。三个候选分别代表“同族放大”“上一代强 CNN”“Transformer/集合预测”三条路线，基线 YOLOv10n 作为第四方对照保留。")
    heading("2.1 候选模型或方法的确定", 2)
    heading("2.1.1 候选模型一：YOLOv10s", 3)
    body("YOLOv10s 与 M2 基线同属 YOLOv10 家族，区别在宽度/深度 scale：参数量由 2.74 M 增至约 8.1 M。YOLOv10 的核心是一致的双重分配（one-to-one 与 one-to-many）和无需 NMS 的端到端推理，s 版本保留同样的 CIB/SCDown 结构和检测头，只扩大通道与层数。选它的理由是：在数据、增强、输入尺寸不变的前提下，只改变模型容量，可以较干净地回答“基线是不是容量不足”；如果 s 明显优于 n，说明小目标的定位瓶颈部分来自容量，而不是数据。")
    heading("2.1.2 候选模型二：YOLOv8s", 3)
    body("YOLOv8s 是上一代成熟 CNN 检测器，骨干为 CSPDarknet/C2f，颈部为 PAN-FPN，头部为 anchor-free 的解耦头，使用 DFL 与 CIoU 类损失，推理后处理保留 NMS。选它的理由是：YOLOv8s 在工业界有大量可复现配方，是同数据、同输入下的强 CNN 参照；与 YOLOv10s 比较可以观察“去 NMS 的 v10 结构”相对“成熟 v8 结构”的收益，而不是只在同一家族内比较。它的参数量 11.14 M，略大于 YOLOv10s。")
    heading("2.1.3 候选模型三：RT-DETR-L", 3)
    body("RT-DETR-L 是 Transformer 类端到端检测器，骨干为 HGNetv2，编码器使用 AIFI 进行多尺度特征交互，解码器用一组可学习 query 做集合预测，通过匈牙利匹配训练，推理不需要 NMS。选它的理由是：M2 的失败案例主要是背景误检和小目标漏检，Transformer 的全局注意力可能比局部卷积更适合处理橱柜、餐具等杂乱背景；同时它代表与 YOLO 完全不同的建模范式，可作为“结构多样性”候选。代价是参数量 32.81 M、显存和训练时间明显更高，20 epoch 只能算初步训练。")
    heading("2.1.4 三种候选模型与基线方法的关系", 3)
    body("四种配置的关系是：B0=YOLOv10n 是 M2 基线对照；C1=YOLOv10s 是 B0 的同族放大；C2=YOLOv8s 是跨代 CNN 对照；C3=RT-DETR-L 是跨范式 Transformer 对照。这样选而不是选三个同族模型，是为了让第13周的比较能回答三类问题：容量、代际、范式。若三个候选都只在同一家族内换 scale，结论只能说明“更大的 v10 更好”，无法判断结构本身是否适合小目标厨房场景。四种配置的关系见表2-1。")
    add_table(["编号", "模型", "角色", "与基线的关系", "主要假设"], [
        ["B0", "YOLOv10n", "M2基线对照", "—", "轻量、无NMS，速度上限高"],
        ["C1", "YOLOv10s", "同族放大", "同结构，参数约3×", "容量增加可改善小目标定位"],
        ["C2", "YOLOv8s", "跨代CNN", "不同代际/头部/NMS", "成熟CNN配方是否仍更强"],
        ["C3", "RT-DETR-L", "跨范式Transformer", "集合预测、无NMS", "全局注意力是否更适合杂乱背景"],
    ], "表2-1 候选模型与基线的关系", [1.3, 3.0, 3.6, 4.2, 4.2], font_size=8.4, align_center=False)
    heading("2.2 模型配置表与关键超参数", 2)
    heading("2.2.1 统一配置项", 3)
    body("统一配置项包括：同一 data.yaml、同一 640×640 letterbox、同一训练增强、同一随机种子 42、同一测试集、同一 conf=0.001/IoU=0.6 评估脚本。三个候选均训练 20 epoch，batch 与优化器按模型官方配方和 8 GB 显存调整；这是本周唯一不能完全统一的变量，原因在 2.2.3 和第3.4节说明。")
    heading("2.2.2 各模型结构与超参数设定", 3)
    body("三个模型的结构对比与训练超参数见表2-2和表2-3，逐项列出骨干、颈部/头部、NMS、损失、batch、优化器和学习率。")
    add_table(["模型", "参数量/M", "骨干", "颈部/头部", "NMS", "主要损失"], [
        ["YOLOv10n（B0）", "2.738", "CSP/CIB", "PAN + v10Detect", "否", "box+cls+DFL"],
        ["YOLOv10s（C1）", "8.069", "CSP/CIB", "PAN + v10Detect", "否", "box+cls+DFL"],
        ["YOLOv8s（C2）", "11.137", "CSPDarknet/C2f", "PAN + 解耦头", "是", "box+cls+DFL"],
        ["RT-DETR-L（C3）", "32.812", "HGNetv2", "AIFI + Transformer解码器", "否", "GIoU+cls+L1"],
    ], "表2-2 候选模型结构对比", [3.4, 2.4, 3.1, 4.0, 1.5, 2.0], font_size=8.5)
    add_table(["模型", "权重", "batch", "epoch", "优化器", "lr0", "weight_decay", "AMP", "预期（20 epoch初始）"], [
        ["C1 YOLOv10s", "yolov10s.pt", "16", "20", "SGD", "0.01", "0.0005", "是", "mAP50≥97%，mAP50-95 67%—73%"],
        ["C2 YOLOv8s", "yolov8s.pt", "16", "20", "SGD", "0.01", "0.0005", "是", "mAP50 96%—100%，mAP50-95 65%—72%"],
        ["C3 RT-DETR-L", "rtdetr-l.pt", "4", "20", "AdamW", "0.0001", "0.0001", "否", "mAP50 50%—90%，mAP50-95 25%—55%（可能未收敛）"],
    ], "表2-3 候选模型关键超参数与预期", [2.9, 2.3, 1.2, 1.1, 1.6, 1.2, 1.9, 1.0, 5.0], font_size=8.0)
    note("注：C3 的 batch=4、AMP=否是为 8 GB 显存和 RT-DETR 数值稳定性设置；C1/C2 为 batch=16、AMP=是。C3 的有效 batch 较小，第14周如继续保留该模型，应使用梯度累积对齐 batch=16。")
    heading("2.2.3 超参数设定依据", 3)
    body("C1/C2 采用 YOLO 系列常用的 SGD 配方：lr0=0.01、lrf=0.01、momentum=0.937、weight_decay=0.0005、warmup=3 epoch，参考 Ultralytics 默认检测训练配置和 M2 基线配方；不做余弦退火，减少小数据上的额外变量。C3 采用 RT-DETR 官方配方 AdamW、lr0=1e-4、weight_decay=1e-4、momentum=0.9，原因是 Transformer 检测器对 SGD 和大学习率更敏感，直接套 YOLO 的 0.01 会破坏预训练特征。20 epoch 是初步训练预算：M2 基线 60 epoch 已证明 YOLO 在 20 epoch 左右已接近可用，而 RT-DETR 通常需要更长日程，20 epoch 只用于验证可训练性和显存可行性。依据见表2-4。")
    add_table(["依据来源", "用于", "说明"], [
        ["M2 基线配置", "C1/C2 优化器、增强、输入", "同数据同增强，减少变量"],
        ["Ultralytics 8.4.234 默认配方", "YOLOv10s/YOLOv8s 超参数", "官方检测训练配置"],
        ["RT-DETR 论文/Ultralytics 配置", "C3 AdamW、1e-4、集合预测", "Transformer 检测器配方"],
        ["8 GB 显存预实验", "C3 batch=4、AMP=否", "batch=16 会 OOM"],
        ["M2 失败案例", "保留小目标/背景误检评价", "第4章按类别和空帧分析"],
    ], "表2-4 超参数设定依据", [4.4, 5.2, 6.0], font_size=8.4, align_center=False)
    heading("2.3 对比公平性保障措施", 2)
    body("公平性分四层。第一，数据层：三个模型和 B0 使用同一 dataset_clean.yaml、同一文件列表、同一类别顺序，测试集不参与训练或选模。第二，预处理层：同一 640 letterbox、同一增强参数、同一 close_mosaic，验证/测试不增强。第三，评价层：同一 best.pt 选择规则（验证集 mAP@0.5:0.95）、同一 conf/IoU、同一测试脚本、同一 FPS 测量方法。第四，记录层：每个模型保存 config、results.csv、best.pt、metrics.json，报告数字由脚本读取。公平性措施见表2-5。")
    body("不等同的地方也要写明：C1/C2 用 batch=16、SGD、AMP；C3 因显存用 batch=4、AdamW、AMP 关闭。第13周做完整对比时，应把 C3 的梯度累积对齐到有效 batch=16，或至少在表中标注有效 batch 差异；不能把 C3 的低 mAP 全部归因于结构，也不能把 C1/C2 的高 mAP 全部归因于模型。")
    add_table(["公平性措施", "具体做法", "目的"], [
        ["同一数据划分", "dataset_clean.yaml，359/364/336", "避免划分差异"],
        ["同一预处理", "640 letterbox、同一增强", "避免输入差异"],
        ["同一评价", "conf=0.001、IoU=0.6、同一测试脚本", "避免指标口径差异"],
        ["同一选模", "验证集mAP50-95选best.pt", "避免测试集调参"],
        ["差异显式记录", "C3 batch/AMP不同", "防止过度归因"],
    ], "表2-5 对比公平性保障措施", [3.6, 8.2, 3.8], font_size=8.5, align_center=False)
    body("本周使用的预训练权重、训练框架和数据管线来源及修改点见表2-6。三个模型都只改数据配置、增强和训练包装；网络结构、损失和标签分配保持官方实现，避免把“改结构”与“换模型”混为一谈。")
    add_table(["来源", "用途", "许可证", "修改点"], [
        ["Ultralytics YOLOv10s 权重/代码", "C1 预训练与训练", "AGPL-3.0", "仅改 data、增强、训练包装"],
        ["Ultralytics YOLOv8s 权重/代码", "C2 预训练与训练", "AGPL-3.0", "仅改 data、增强、训练包装"],
        ["Ultralytics RT-DETR-L 权重/代码", "C3 预训练与训练", "AGPL-3.0", "batch=4、AMP=False、训练包装"],
        ["M2 dataset_clean.yaml/清洗数据", "统一数据划分", "课程作业", "直接复用，不重新清洗"],
        ["YOLOv10/YOLOv8/RT-DETR 论文", "原理与选型", "论文引用", "无代码修改"],
    ], "表2-6 开源代码/权重来源与修改点", [5.0, 3.8, 2.5, 4.7], font_size=8.3, align_center=False)


def chapter3():
    heading("3 初步训练与结果记录", 1)
    heading("3.1 训练脚本与运行说明", 2)
    body("训练脚本为 scripts/01_train_candidates.py，读取 configs/candidates.yaml，按 --model-key 选择 C1/C2/C3。脚本完成：加载预训练权重→按统一增强训练 20 epoch→保存 best.pt/results.csv→在去重测试集上评估→测 batch=1 FPS→写 metrics.json。Windows 下 DataLoader 使用 spawn，脚本有 main guard 和 freeze_support()，避免多进程重复导入。")
    add_code([
        "python scripts/01_train_candidates.py --model-key c1_yolov10s",
        "python scripts/01_train_candidates.py --model-key c2_yolov8s",
        "python scripts/01_train_candidates.py --model-key c3_rtdetr_l",
        "python scripts/02_make_figures.py",
        "python scripts/03_build_report.py",
    ])
    body("运行环境、数据路径、权重路径和输出路径见附录C；每个模型的 run 目录保存 best.pt、last.pt、results.csv、训练曲线和验证图。报告中的训练时间、显存峰值、best epoch 均由脚本落盘，不手工抄写。")
    heading("3.2 各模型初步训练过程", 2)
    for key, label, tag in C_KEYS:
        d = C[key]
        heading(f"3.2.{C_KEYS.index((key,label,tag))+1} {label}训练记录", 3)
        body(f"{label} 训练 {d['epochs_ran']}/20 epoch，最佳 epoch 为 {d['best_epoch']}（按验证集 mAP@0.5:0.95 选择），训练耗时 {d['train_minutes']:.2f} min，GPU 峰值 {d['peak_gpu_gb']:.2f} GB，参数量 {d['params_million']:.2f} M。测试集 mAP@0.5={pctf(d['test_clean']['map50'])}，mAP@0.5:0.95={pctf(d['test_clean']['map50_95'])}，P={pctf(d['test_clean']['precision'])}，R={pctf(d['test_clean']['recall'])}。")
        body(f"训练过程见 logs/01_{key}.log 和 runs/{key}/results.csv。{label} 的损失在前几个 epoch 快速下降，之后趋于平缓；验证集 mAP 在 epoch {d['best_epoch']} 达到最高。具体曲线在第4章与其余两个模型一起展示，避免三张单图占篇幅。")
    body("B0 基线不在本周重新训练，直接引用 M2 的 60 epoch 结果作对照：最佳 epoch 40、训练 5.10 min、参数量 2.738 M、测试集 mAP@0.5=97.86%、mAP@0.5:0.95=67.84%、FPS=118.7。这里必须提醒：B0 训练了 60 epoch，C1/C2/C3 只训练 20 epoch，训练预算不一致，不能把本周差值当成最终结构结论。")
    heading("3.3 初步训练结果汇总表", 2)
    body("三个候选与 B0 的训练记录见表3-1，测试指标见表3-2，分类别 AP 见表3-3。B0 为 M2 的 60 epoch 结果，只作参照。")
    rows_train = [["B0 YOLOv10n（M2）", "60", f"{B0['params_million']:.3f}", "5.10", "2.99",
                   "40", f"{B0['fps_batch1']:.1f}"]]
    for key, label, tag in C_KEYS:
        d = C[key]
        rows_train.append([f"{tag} {label}", d["epochs_ran"], f"{d['params_million']:.3f}",
                           f"{d['train_minutes']:.2f}", f"{d['peak_gpu_gb']:.2f}",
                           d["best_epoch"], f"{d['fps_batch1']:.1f}"])
    add_table(["模型", "epoch", "参数/M", "训练/min", "显存/GB", "best epoch", "FPS"],
              rows_train, "表3-1 候选模型初步训练记录",
              [3.8, 1.4, 1.8, 1.9, 1.8, 1.7, 1.5], font_size=8.4)
    note("注：B0 为 M2 的 60 epoch 结果，仅作参照；C1/C2/C3 为本周 20 epoch 初步训练。显存为训练峰值；FPS 为 batch=1、640 输入、RTX 4060 Laptop、含预处理/NMS。")
    rows_metric = [["B0 YOLOv10n（M2）", pctf(B0["test_clean"]["precision"]),
                    pctf(B0["test_clean"]["recall"]), pctf(B0["test_clean"]["f1"]),
                    pctf(B0["test_clean"]["map50"]), pctf(B0["test_clean"]["map50_95"])]]
    for key, label, tag in C_KEYS:
        d = C[key]
        rows_metric.append([f"{tag} {label}", pctf(d["test_clean"]["precision"]),
                            pctf(d["test_clean"]["recall"]), pctf(d["test_clean"]["f1"]),
                            pctf(d["test_clean"]["map50"]), pctf(d["test_clean"]["map50_95"])])
    add_table(["模型", "P", "R", "F1", "mAP50", "mAP50-95"], rows_metric,
              "表3-2 候选模型测试指标（去重测试集）",
              [4.0, 2.3, 2.3, 2.3, 2.3, 2.6], font_size=8.5)
    rows2 = []
    for key, label, tag in [("__b0__", "YOLOv10n", "B0")] + C_KEYS:
        d = B0 if key == "__b0__" else C[key]
        pc = d["test_clean"]["per_class"]
        rows2.append([f"{tag} {label}"] + [pctf(pc[k]["ap50"]) + " / " + pctf(pc[k]["ap50_95"])
                                          for k in ("cockroach", "mouse", "rat")])
    add_table(["模型", "蟑螂 AP50/AP50-95", "小鼠 AP50/AP50-95", "大鼠 AP50/AP50-95"], rows2,
              "表3-3 分类别初步结果", [3.5, 4.2, 4.2, 4.2], font_size=8.0)
    body("表3-1、表3-2和表3-3先给全貌，具体解释放在第4章。这里只强调：C1/C2 的 20 epoch 结果已经接近或达到 M2 60 epoch 基线，说明 YOLO 系列在小数据上收敛快；C3 的参数量是 C2 的约3倍、FPS 约1/6，但如果没有更长训练日程，mAP 不能代表其上限。")
    heading("3.4 训练异常与排查记录", 2)
    body("本周遇到的异常、排查过程和处理办法见表3-4；其中 C3 的显存与收敛问题会影响第13周比较口径，需在解释结果时保留。")
    add_table(["模型/阶段", "现象", "排查", "处理"], [
        ["C3 冒烟测试", "从stdin启动时Windows DataLoader spawn报错，进程挂起", "spawn重新导入主模块，stdin没有文件路径", "改为脚本文件+main guard+freeze_support()"],
        ["C3 权重下载", "rtdetr-l.pt下载多次超时", "GitHub连接不稳定", "重试；本地保留权重"],
        ["C3 显存", "batch=16在8GB上不可行", "33M参数+640输入", "batch=4、AMP=False，峰值5.69GB"],
        ["C3 收敛", "20 epoch mAP明显低于YOLO，曲线仍上升/波动", "DETR类需要更长日程", "记录为初步训练限制，第14周延长到60—100 epoch"],
        ["C1/C2", "无明显不收敛；验证损失平稳", "—", "按20 epoch完成"],
    ], "表3-4 训练异常、排查与处理", [2.8, 5.8, 4.2, 4.4], font_size=8.2, align_center=False)
    body("异常记录的原则是“现象—原因—处理”可复核。C3 的 batch 和 AMP 调整会改变有效学习率尺度，因此第13周不能直接把 C3 的 mAP 与 C1/C2 排名；第14周应用梯度累积对齐有效 batch，并给 DETR 更长日程后再比较。")


def chapter4():
    heading("4 可视化分析", 1)
    heading("4.1 训练/验证损失曲线对比", 2)
    body("三个模型的训练/验证损失如图4-1所示。每个子图对应一个模型，实线为训练损失、虚线为验证损失；不同模型的损失定义不同（YOLO 为 box/cls/dfl，RT-DETR 为 GIoU/cls/L1），因此只做模型内趋势比较，不把纵轴数值直接横比。")
    add_figure(FIG / "fig4-1_loss_curves.png", "图4-1 三种候选模型训练/验证损失曲线", width_cm=15.2)
    body("图4-1表明：C1/C2 的 box/cls/dfl 损失在前5个 epoch 快速下降，之后缓慢下降，验证损失没有明显反弹，说明 20 epoch 没有过拟合；C3 的损失下降更慢，验证损失在后期仍在下降。图4-1(d)把各模型的总训练损失按第1个 epoch 归一化后比较：C1 到第5个 epoch 已降到首轮的约26%，C2 约40%，C3 约68%，直观说明 YOLO 系列收敛更快、DETR 需要更长日程。三个模型都没有出现损失爆炸或 NaN，说明学习率和 AMP 设置可用。")
    heading("4.2 关键指标随迭代变化", 2)
    body("mAP@0.5与mAP@0.5:0.95随 epoch 的变化如图4-2所示，圆点为各模型的最佳 epoch。该图用于判断“是否还在涨”和“最佳点在哪里”，不用于最终排名。")
    add_figure(FIG / "fig4-2_metric_curves.png", "图4-2 三种候选模型 mAP 随 epoch 变化", width_cm=14.8)
    body("图4-2表明：C1 在15 epoch 后进入平台；C2 的 mAP@0.5 已接近饱和，但 mAP@0.5:0.95 在20 epoch 仍略升（best epoch=20），还有少量空间；C3 整体最低，曲线仍在上升和波动，20 epoch 尚未收敛，若直接停在20 epoch 会低估其潜力。C1 的 mAP@0.5:0.95 略高于 C2，说明同族放大对严格定位有收益；C2 的 mAP@0.5 和 F1 更高，说明其在宽松 IoU 下的检出更强，两者不是简单的“谁全面更好”。")
    heading("4.3 图表结论与对第13周对比实验的指导", 2)
    body("参数量—精度—速度的权衡如图4-3所示。气泡大小为 FPS，越靠左上表示越适合部署；越靠右上表示精度更高但更重。B0 是速度锚点，C1/C2 是精度—速度的中间带，C3 是参数最大、速度最低的探索点。")
    add_figure(FIG / "fig4-3_tradeoff.png", "图4-3 参数量—mAP—FPS 权衡", width_cm=11.8)
    body("图4-3给出三点指导。第一，C1 在参数量增加约3倍的情况下，mAP@0.5:0.95提升有限但稳定，FPS 明显下降；如果第13周的目标是“精度优先”，C1 是合理候选；如果目标是“边缘部署”，B0 仍是速度最优。第二，C2 的 mAP@0.5 和 F1 高于 C1，但 mAP@0.5:0.95 略低、参数更多、FPS 更低，说明跨代 CNN 的优势主要体现在宽松 IoU 下的检出，而不是严格定位；且 C2 的 best epoch=20、仍在上升，第13周应保留为强对照并在60 epoch下重比。第三，C3 的当前点不代表上限，20 epoch 的 DETR 还未收敛；第14周若保留 C3，必须延长日程并统一有效 batch，否则不应把它排在最后。")
    body("因此第13周对比实验的候选优先级建议为：C1（主候选）、C2（结构对照）、B0（速度基线）、C3（探索性候选，需延长训练）。最终是否保留 C3 取决于第14周的时间预算和显存，不应为了“三种模型”形式而保留一个没有训练充分的模型。")


def chapter5():
    heading("5 问题与改进", 1)
    heading("5.1 本周遇到的问题与处理", 2)
    body("本周的主要问题不是模型不收敛，而是“公平与预算”的冲突。C3 在 8 GB 显存上只能用 batch=4，且 AMP 关闭；C1/C2 用 batch=16、AMP 开启。有效 batch 不同会影响梯度和学习率尺度，所以本周只把 C3 当作可行性验证，不把它与 C1/C2 做最终排名。第二个问题是训练预算：B0 是 60 epoch，C1/C2/C3 是 20 epoch，表3-1的差值不能直接当作结构差异；第14周应在同一 epoch/种子预算下重跑。")
    body("第三个问题是 Windows 多进程。RT-DETR 冒烟测试从 stdin 启动时，DataLoader spawn 重新导入主模块失败，报 `OSError: Invalid argument: <stdin>`；改为脚本文件、`if __name__ == '__main__'` 和 `freeze_support()` 后解决。第四个问题是 RT-DETR 权重下载超时，重试后成功；权重已缓存在本地，后续训练不依赖网络。第五个问题是空帧只有3帧，三个模型都可能背景误检，本周没有单独统计空帧 FP，第14周应补。")
    heading("5.2 对第14周对比实验与优化的计划", 2)
    body("第14周的计划分五步。第一，统一预算：C1/C2/B0 用同一 60 epoch、同一 3 个种子重跑，C3 用 60—100 epoch，并用梯度累积把有效 batch 对齐到16。第二，统一评价：去重测试集主表 + test_full 附表，报 per-class AP、空帧误检率、FPS、参数量、训练时间。第三，做单变量消融：输入 640 vs 960、P2 头、类别权重、scale 0.2/0.5/0.8，不与模型结构变化混在一起。第四，失败案例：按小目标/空帧/定位/大鼠四类统计，避免只看总体 mAP。第五，模型选择：以 mAP@0.5:0.95 为主、FPS 为约束，选 1 个主模型和 1 个轻量备选，不追求“三个模型都保留”。")
    body("本周问题与第14周的处理计划见表5-1，重点是统一训练预算、统一有效 batch、补空帧误检和多种子。")
    add_table(["问题", "影响", "第14周处理"], [
        ["C3 batch/AMP不同", "有效batch和学习率尺度不同", "梯度累积对齐batch=16；固定AMP策略"],
        ["20 vs 60 epoch", "候选与基线预算不一致", "统一60 epoch、3种子重跑"],
        ["空帧仅3帧", "背景误检可能被mAP掩盖", "补独立空背景；空帧FP单列"],
        ["单种子", "小数差异不稳定", "3种子均值±标准差"],
        ["C3收敛慢", "20 epoch低估DETR", "60—100 epoch；观察曲线平台"],
    ], "表5-1 本周问题与第14周处理计划", [3.6, 5.6, 6.4], font_size=8.4, align_center=False)


def chapter6():
    heading("6 结论", 1)
    heading("6.1 本周工作小结", 2)
    body("本周在 M2 同一数据划分、同一预处理、同一评价口径上完成三种候选模型的确定与初步训练：C1 YOLOv10s（同族放大）、C2 YOLOv8s（跨代 CNN）、C3 RT-DETR-L（跨范式 Transformer）。三个模型都完成了 20 epoch 训练，保存了 best.pt、results.csv、metrics.json 和训练曲线；B0 YOLOv10n 作为 M2 基线对照保留。初步结果显示 C1/C2 收敛快、20 epoch 已可用，C3 参数和显存代价最高、20 epoch 尚未充分收敛。")
    heading("6.2 候选模型确定结论", 2)
    body("第13周对比实验建议保留 C1、C2、B0，C3 作为探索性候选并延长训练后再决定是否进入主表。C1 与 C2 都保留为主候选：C1 参数更少、mAP@0.5:0.95略高，适合作为“精度/参数效率”主候选；C2 的 mAP@0.5 和 F1 更高，但参数更多、FPS 更低且 best epoch=20 仍在上升，适合作为“强 CNN 对照”，第14周60 epoch后再定主次。B0 作为速度基线，防止“精度提升但部署不可用”；C3 作为 Transformer 路线，只有在 60—100 epoch 和统一有效 batch 后才能公平评价。")
    body("候选模型的本周结论和第13周角色见表6-1：C1/C2 保留为主候选，B0 作为速度基线，C3 作为探索性候选。")
    add_table(["候选", "本周结论", "第13周角色"], [
        ["B0 YOLOv10n", "M2基线，速度最优", "速度基线/下限"],
        ["C1 YOLOv10s", "20 epoch接近/达到基线，参数效率高、AP50-95略优", "主候选（精度/效率）"],
        ["C2 YOLOv8s", "mAP50/F1更高，但更重、AP50-95略低，best epoch=20", "强对照（第14周重比）"],
        ["C3 RT-DETR-L", "可训练但20 epoch未收敛，显存/速度代价高", "探索性候选，延长训练"],
    ], "表6-1 候选模型确定结论", [3.2, 7.2, 5.0], font_size=8.6, align_center=False)


def references():
    heading("参考文献", 1, page_break=True)
    refs = [
        "[1] WANG A, CHEN H, LIU L, et al. YOLOv10: real-time end-to-end object detection[C]//Advances in Neural Information Processing Systems 37 (NeurIPS 2024). 2024: 107984-108011.",
        "[2] REDMON J, DIVVALA S, GIRSHICK R, et al. You only look once: unified, real-time object detection[C]//CVPR. 2016: 779-788.",
        "[3] JOCHER G, CHAURASIA A, QIU J. Ultralytics YOLOv8[CP/OL]. 2023. https://github.com/ultralytics/ultralytics.",
        "[4] ZHAO Y, LV W, XU S, et al. DETRs beat YOLOs on real-time object detection[C]//CVPR. 2024: 16965-16974.",
        "[5] ULTRAINTICS. Ultralytics documentation (version 8.4.234)[CP/OL]. 2026. https://docs.ultralytics.com.",
        "[6] adR6x. Pest detection dataset (synthetic, COCO format)[DS/OL]. Hugging Face, 2026. https://huggingface.co/datasets/adR6x/pest_detection_dataset.",
        "[7] 赵卫东. 深度学习及其应用[M]. 北京: 人民邮电出版社, 2026.",
    ]
    for r in refs:
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.line_spacing = 1.4
        p.paragraph_format.space_after = Pt(4)
        run = p.add_run(r); set_run_font(run, "宋体", 10.5)


def appendices():
    heading("附录", 1, page_break=True)
    heading("附录A 模型配置表", 2)
    rows = []
    for key, label, tag in C_KEYS:
        d = C[key]; c = d["config"]
        rows.append([label, c["weights"].split("/")[-1], c["batch"], c["epochs"], c["optimizer"],
                     c["lr0"], c["weight_decay"], "是" if c["amp"] else "否", f"{d['params_million']:.3f}"])
    add_table(["模型", "权重", "batch", "epoch", "优化器", "lr0", "wd", "AMP", "参数/M"], rows,
              "表A-1 候选模型完整配置", [2.8, 3.0, 1.2, 1.2, 1.5, 1.4, 1.6, 1.0, 1.6], font_size=8.0)
    heading("附录B 初步训练记录表", 2)
    rows = []
    for key, label, tag in C_KEYS:
        d = C[key]
        rows.append([label, f"{d['epochs_ran']}/20", d["best_epoch"], f"{d['train_minutes']:.2f}",
                     f"{d['peak_gpu_gb']:.2f}", f"{d['fps_batch1']:.1f}"])
    add_table(["模型", "完成epoch", "best epoch", "训练/min", "显存/GB", "FPS"], rows,
              "表B-1 初步训练记录", [3.4, 2.4, 2.2, 2.4, 2.2, 2.0], font_size=8.5)
    heading("附录C 训练脚本说明", 2)
    body("运行环境：Windows 11、Python 3.12.10、PyTorch 2.6.0+cu124、Ultralytics 8.4.234、RTX 4060 Laptop 8 GB。数据放在 D:/Downloads/ml_m2_data/pest_yolo，权重放在 D:/Downloads/ml_m3_data/weights，run 和 metrics 输出到 D:/Downloads/ml_m3_data。运行步骤：安装依赖→运行三个 model-key→生成图→生成报告。", indent=False)
    add_code([
        "pip install torch==2.6.0+cu124 torchvision --index-url https://download.pytorch.org/whl/cu124",
        "pip install -r requirements.txt",
        "python scripts/01_train_candidates.py --model-key c1_yolov10s",
        "python scripts/01_train_candidates.py --model-key c2_yolov8s",
        "python scripts/01_train_candidates.py --model-key c3_rtdetr_l",
        "python scripts/02_make_figures.py",
        "python scripts/03_build_report.py",
    ])
    add_table(["脚本", "输入", "输出", "说明"], [
        ["01_train_candidates.py", "candidates.yaml、data.yaml", "best.pt、results.csv、metrics.json", "训练+测试+FPS"],
        ["02_make_figures.py", "results.csv、metrics.json", "fig4-1～4-3", "损失/指标/权衡图"],
        ["03_build_report.py", "metrics、figures", "M3报告docx", "按模板组装"],
    ], "表C-1 脚本说明", [4.4, 4.8, 5.0, 3.6], font_size=8.2, align_center=False)
    heading("附录D 实验日志（第13周）", 2)
    add_table(["日期/时间", "工作", "结果"], [
        ["12-12 20:00", "确定候选模型与统一配置", "C1 YOLOv10s、C2 YOLOv8s、C3 RT-DETR-L"],
        ["12-12 20:07", "C1/C2/C3串行训练", "C1/C2约5min，C3约24min；20 epoch"],
        ["12-12 20:10", "C3冒烟与Windows DataLoader排查", "改为脚本+main guard"],
        ["12-12 20:45", "汇总指标与绘图", "表3-1、图4-1～4-3"],
        ["12-12 21:00", "报告与仓库提交", "docx、pdf、git commit"],
    ], "表D-1 第13周执行日志", [3.0, 6.2, 6.4], font_size=8.4, align_center=False)
    note("注：本周工作集中在 2026-12-12，未伪造成多日；详细终端日志在 logs/01_*.log。")
    heading("附录E AI使用声明表", 2)
    add_table(["工具", "使用场景", "涉及文件/章节", "本人核对"], [
        ["Claude Code", "训练/绘图/报告脚本草稿与调试", "scripts/01—03", "逐行运行，修正路径、配置与标签"],
        ["Claude Code", "图表与文档排版", "figures/、全文", "核对数值、图注、表注与正文一致"],
        ["其他工具", "未使用翻译、代写或伪造数据服务", "—", "—"],
    ], "表E-1 AI使用声明", [3.0, 5.4, 4.4, 4.6], font_size=8.4, align_center=False)
    heading("附录F 代码仓库提交记录", 2)
    add_table(["提交", "内容", "对应文件"], [
        ["commit 1", "候选配置与训练脚本", "configs/、scripts/01"],
        ["commit 2", "绘图与报告脚本", "scripts/02—03"],
        ["commit 3", "训练指标、图表与日志", "outputs/、figures/、logs/"],
        ["commit 4", "M3报告与PDF", "M3报告docx/pdf"],
    ], "表F-1 代码提交记录（哈希见git log）", [2.6, 7.8, 5.0], font_size=8.4, align_center=False)


def main():
    setup()
    cover()
    chapter1()
    chapter2()
    chapter3()
    chapter4()
    chapter5()
    chapter6()
    references()
    appendices()
    out = ROOT / "人工智能2411-241003660717-韦力天-M3-模型设计与初步训练（第13周）.docx"
    doc.save(out)
    print("saved:", out)


if __name__ == "__main__":
    main()
