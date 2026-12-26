# -*- coding: utf-8 -*-
"""
M7 答辩 PPT 生成（12 页，原创简洁学术版式）
==========================================
输入：figures/ 下与最终报告一致的图表（fig2-4、fig4-2、fig4-4、fig4-6、fig5-1~5-4）
输出：deliverables/07_答辩PPT/人工智能2411-241003660717-韦力天-答辩PPT.pptx
      outputs/ppt_outline.json（每页标题、讲稿备注、建议用时，供试讲记录使用）
版式：16:9（33.87×19.05 cm），白底 + 深蓝主色 #1F3A68 + 砖红强调 #B03A2E，微软雅黑；每页 ≤ 4 个信息块。
说明：图表、指标与结论全部取自最终报告，不使用报告之外的数据；每页写入演讲者备注。
运行：python scripts/04_build_ppt.py
"""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Cm, Pt
from lxml import etree

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "figures"
OUT_DIR = ROOT / "deliverables" / "07_答辩PPT"
OUT = OUT_DIR / "人工智能2411-241003660717-韦力天-答辩PPT.pptx"
OUT_DIR.mkdir(parents=True, exist_ok=True)
(ROOT / "outputs").mkdir(exist_ok=True)

NAVY = RGBColor(0x1F, 0x3A, 0x68)
NAVY_L = RGBColor(0x3B, 0x5A, 0x8C)
ACCENT = RGBColor(0xB0, 0x3A, 0x2E)
GREEN = RGBColor(0x2E, 0x7D, 0x5B)
GRAY = RGBColor(0x59, 0x59, 0x59)
LGRAY = RGBColor(0x8A, 0x8A, 0x8A)
LIGHT = RGBColor(0xEC, 0xF1, 0xF7)
LIGHT2 = RGBColor(0xF5, 0xF7, 0xFA)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Microsoft YaHei"

prs = Presentation()
prs.slide_width = Cm(33.87)
prs.slide_height = Cm(19.05)
BLANK = prs.slide_layouts[6]
OUTLINE = []


def _font(run, size=14, bold=False, color=NAVY, name=FONT):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = name
    rPr = run._r.get_or_add_rPr()
    ea = rPr.find(qn("a:ea"))
    if ea is None:
        ea = etree.SubElement(rPr, qn("a:ea"))
    ea.set("typeface", name)
    la = rPr.find(qn("a:latin"))
    if la is None:
        la = etree.SubElement(rPr, qn("a:latin"))
    la.set("typeface", name)


def text(slide, s, l, t, w, h, size=14, bold=False, color=NAVY,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, line=1.1, space_after=2):
    box = slide.shapes.add_textbox(Cm(l), Cm(t), Cm(w), Cm(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Cm(0.05)
    tf.margin_top = tf.margin_bottom = Cm(0.02)
    tf.vertical_anchor = anchor
    lines = s.split("\n")
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line
        p.space_after = Pt(space_after)
        r = p.add_run(); r.text = ln
        _font(r, size, bold, color)
    return box


def rich(slide, runs, l, t, w, h, size=15, line=1.15, space_after=7,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    """runs: list of paragraphs; each paragraph = list of (text, bold, color[, size])."""
    box = slide.shapes.add_textbox(Cm(l), Cm(t), Cm(w), Cm(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Cm(0.05)
    tf.margin_top = tf.margin_bottom = Cm(0.02)
    tf.vertical_anchor = anchor
    for i, para in enumerate(runs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line
        p.space_after = Pt(space_after)
        for seg in para:
            s, b, c = seg[0], seg[1], seg[2]
            sz = seg[3] if len(seg) > 3 else size
            r = p.add_run(); r.text = s
            _font(r, sz, b, c)
    return box


def rect(slide, l, t, w, h, fill, line=None):
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Cm(l), Cm(t), Cm(w), Cm(h))
    shp.fill.solid(); shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line; shp.line.width = Pt(0.75)
    shp.shadow.inherit = False
    return shp


def image_fit(slide, path, l, t, w, h):
    im = Image.open(path); iw, ih = im.size
    s = min(w / iw, h / ih)
    nw, nh = iw * s, ih * s
    slide.shapes.add_picture(str(path), Cm(l + (w - nw) / 2), Cm(t + (h - nh) / 2), Cm(nw), Cm(nh))


def table(slide, headers, rows, l, t, w, h, col_w, font=11, header=NAVY,
          aligns=None, row_h=None, first_col_bold=False):
    nrow, ncol = len(rows) + 1, len(headers)
    shape = slide.shapes.add_table(nrow, ncol, Cm(l), Cm(t), Cm(w), Cm(h))
    tbl = shape.table
    total = sum(col_w)
    for i, cw in enumerate(col_w):
        tbl.columns[i].width = Cm(w * cw / total)
    if row_h:
        for i, rh in enumerate(row_h):
            tbl.rows[i].height = Cm(rh)
    for j, htxt in enumerate(headers):
        cell = tbl.cell(0, j)
        cell.fill.solid(); cell.fill.fore_color.rgb = header
        cell.margin_left = cell.margin_right = Cm(0.12)
        cell.margin_top = cell.margin_bottom = Cm(0.05)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER if j > 0 else PP_ALIGN.LEFT
        r = p.add_run(); r.text = htxt; _font(r, font, True, WHITE)
    for i, row in enumerate(rows, start=1):
        for j, val in enumerate(row):
            cell = tbl.cell(i, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = WHITE if i % 2 else LIGHT2
            cell.margin_left = cell.margin_right = Cm(0.12)
            cell.margin_top = cell.margin_bottom = Cm(0.04)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            al = (aligns[j] if aligns else (PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER))
            p.alignment = al
            p.line_spacing = 1.0
            r = p.add_run(); r.text = str(val)
            _font(r, font, bool(first_col_bold and j == 0), NAVY if j else NAVY)
    return tbl


def new_slide(tag, title, page, footer=True, total=12):
    s = prs.slides.add_slide(BLANK)
    if tag:
        rect(s, 1.6, 1.03, 0.22, 1.25, ACCENT)
        text(s, tag, 2.05, 0.72, 12, 0.55, 10.5, True, ACCENT)
        text(s, title, 2.05, 1.13, 29.5, 1.25, 25, True, NAVY, anchor=MSO_ANCHOR.MIDDLE)
    if footer:
        ln = s.shapes.add_connector(1, Cm(1.6), Cm(2.45), Cm(32.27), Cm(2.45))
        ln.line.color.rgb = RGBColor(0xC9, 0xD3, 0xE0); ln.line.width = Pt(0.75)
        text(s, "基于YOLOv10的智能厨房目标检测｜机器学习实验综合实践", 1.6, 17.78, 22, 0.5, 8.5, False, LGRAY)
        text(s, f"{page:02d} / {total:02d}", 29.6, 17.78, 2.7, 0.5, 8.5, False, LGRAY, PP_ALIGN.RIGHT)
    return s


def takeaway(slide, msg, y=15.55, h=1.45):
    rect(slide, 1.6, y, 30.67, h, LIGHT)
    rect(slide, 1.6, y, 0.16, h, ACCENT)
    text(slide, msg, 2.0, y + 0.08, 30.0, h - 0.16, 13, True, NAVY, anchor=MSO_ANCHOR.MIDDLE)


def notes(slide, txt):
    slide.notes_slide.notes_text_frame.text = txt


# ============================================================ 1 封面
s = prs.slides.add_slide(BLANK)
rect(s, 0, 0, 10.2, 19.05, NAVY)
rect(s, 10.2, 0, 0.22, 19.05, ACCENT)
text(s, "上海电机学院", 1.35, 1.6, 8.2, 1.0, 20, True, WHITE)
text(s, "人工智能与数据科学学院", 1.35, 2.65, 8.4, 0.8, 13, False, RGBColor(0xD6, 0xE0, 0xEE))
text(s, "《机器学习实验》\n综合实践项目答辩", 1.35, 7.0, 8.4, 2.3, 17, True, WHITE, line=1.35)
text(s, "2026 年 12 月 26 日", 1.35, 15.6, 8.2, 0.8, 13, False, RGBColor(0xD6, 0xE0, 0xEE))
text(s, "基于 YOLOv10 的\n智能厨房目标检测", 11.6, 4.2, 20.8, 4.2, 38, True, NAVY, line=1.18)
rect(s, 11.6, 9.05, 5.2, 0.16, ACCENT)
text(s, "小目标 · 统一口径 · 对比优化 · 失败归因", 11.6, 9.55, 20.4, 0.9, 17, False, GRAY)
info = [("答辩人", "韦力天"), ("学　号", "241003660717"), ("专业班级", "人工智能2411"), ("指导教师", "张鹏鹏（讲师）")]
for i, (k, v) in enumerate(info):
    y = 11.6 + i * 0.95
    text(s, k + "：", 11.6, y, 2.6, 0.7, 14, False, LGRAY)
    text(s, v, 14.3, y, 14.0, 0.7, 14, True, NAVY)
notes(s, "各位老师好，我是人工智能2411班的韦力天，学号241003660717。我的综合实践项目题目是《基于YOLOv10的智能厨房目标检测》，指导教师是张鹏鹏老师。下面我从选题背景、数据、模型、实验结果、优化与失败归因、可视化、文献和结论八个部分汇报。")
OUTLINE.append(("封面", 20, "各位老师好，我是人工智能2411班的韦力天……"))

# ============================================================ 2 汇报提纲
s = new_slide("CONTENTS", "汇报提纲", 2)
items = [
    ("01", "选题背景与意义", "厨房害虫检测的价值与三大难点"),
    ("02", "数据与预处理", "公开数据集、MD5 去重、固定划分"),
    ("03", "模型与方法", "4 个模型、统一口径、评价指标"),
    ("04", "对比实验结果", "10 个配置、C2-T1 最优单模型"),
    ("05", "优化实验与权衡", "余弦退火、WBF、多分辨率、TTA"),
    ("06", "失败归因与可视化", "松定位、类别混淆、重复框与案例"),
    ("07", "英文文献引用", "3 篇顶会 + 1 篇一区期刊"),
    ("08", "结论与局限展望", "主要结论、局限与改进方向"),
]
for i, (n, t1, t2) in enumerate(items):
    col, row = i % 2, i // 2
    x, y = 1.9 + col * 15.6, 3.15 + row * 3.35
    text(s, n, x, y, 1.9, 1.2, 30, True, ACCENT)
    text(s, t1, x + 2.2, y - 0.02, 12.6, 0.75, 19, True, NAVY)
    text(s, t2, x + 2.2, y + 0.72, 12.6, 0.6, 12, False, GRAY)
notes(s, "汇报分为八个部分：先介绍选题背景与数据，再说明模型与统一评估口径，随后给出对比实验、优化实验和失败归因，最后是可視化、英文文献与结论。")
OUTLINE.append(("汇报提纲", 20, "汇报分为八个部分……"))

# ============================================================ 3 选题背景与意义
s = new_slide("01 · 选题背景与意义", "厨房害虫：小目标、杂背景、类别不均衡", 3)
rich(s, [
    [("应用价值  ", True, ACCENT, 16), ("厨房是食品加工与储存场所，蟑螂、小鼠、大鼠入侵带来卫生与食品安全隐患；自动检测可用于智能厨房监控与卫生巡检。", False, NAVY, 14)],
    [("难点一：目标极小  ", True, ACCENT, 16), ("清洗后 56.4% 标注框为 COCO 小目标（面积 < 32²），蟑螂 100% 为小目标，宽度中位数仅 24 px。", False, NAVY, 14)],
    [("难点二：背景复杂  ", True, ACCENT, 16), ("橱柜、灶台、餐具、地板纹理与光影变化容易造成误检；部分目标相互遮挡。", False, NAVY, 14)],
    [("难点三：类别不均衡  ", True, ACCENT, 16), ("训练集蟑螂 447 框、小鼠 191 框、大鼠仅 148 框（3.02:1）；两类鼠外观接近，容易混淆。", False, NAVY, 14)],
], 1.7, 3.05, 16.6, 11.0, line=1.28, space_after=13)
stats = [("56.4%", "标注框为 COCO 小目标\n（1,370 / 2,431 框）"),
         ("3.02 : 1", "训练集类别比\n蟑螂 : 大鼠"),
         ("100%", "蟑螂框属于小目标\n宽度中位 24 px")]
for i, (num, lab) in enumerate(stats):
    y = 3.0 + i * 3.7
    rect(s, 19.3, y, 13.0, 3.15, LIGHT)
    rect(s, 19.3, y, 0.16, 3.15, ACCENT)
    text(s, num, 19.8, y + 0.18, 12.0, 1.35, 36, True, NAVY)
    text(s, lab, 19.8, y + 1.62, 12.0, 1.2, 12.5, False, GRAY, line=1.15)
rect(s, 1.6, 14.45, 30.67, 1.6, NAVY)
text(s, "研究问题：在小目标、背景杂、类别不均衡条件下，如何统一口径比较检测模型，并定位失败原因？",
     2.1, 14.65, 29.7, 1.2, 16.5, True, WHITE, anchor=MSO_ANCHOR.MIDDLE)
notes(s, "厨房害虫检测有三个突出难点：目标很小，56.4%的框是COCO小目标，蟑螂全部是小目标；背景复杂，容易误检；三类样本不均衡，训练集蟑螂比大鼠约3比1。这三点决定了后面的数据清洗、模型选择和严格IoU指标。")
OUTLINE.append(("选题背景与意义", 50, "厨房害虫检测有三个突出难点……"))

# ============================================================ 4 数据与预处理
s = new_slide("02 · 数据与预处理", "数据审计与 MD5 去重：先保证评估公平", 4)
table(s, ["项目", "结果"], [
    ["数据来源", "adR6x/pest_detection_dataset（MIT）\n3 类：蟑螂 / 小鼠 / 大鼠"],
    ["全量规模", "52,000 帧、79,525 框、70 张厨房背景"],
    ["本地抽样", "1,875 帧（train/val/test 各 625 帧）"],
    ["MD5 去重", "删除 816 帧（43.52%）重复帧"],
    ["清洗后", "1,059 帧、2,431 框；空帧 400 → 12"],
    ["固定划分", "训练 359 / 验证 364 / 测试 336 帧"],
    ["小目标", "56.4%（1,370 框）；蟑螂 100%"],
], 1.6, 2.85, 15.4, 11.4, [3.4, 12.0], font=12, row_h=[0.78] + [1.45] * 7, first_col_bold=True)
image_fit(s, FIG / "fig2-4_cleaning.png", 17.35, 2.75, 14.9, 10.6)
text(s, "图2-4 数据清洗前后对比（报告图2-4）", 17.35, 13.45, 14.9, 0.55, 10.5, False, LGRAY, PP_ALIGN.CENTER)
takeaway(s, "去重消除跨划分泄漏；但训练空帧仅剩 3 帧、大鼠训练框仅 148 个 —— 成为后续背景误检与类别混淆的数据侧根源。")
notes(s, "数据来自公开合成数据集，本地分层抽样1875帧。探索性分析发现43.52%的帧MD5完全重复，如果不去重会造成跨划分泄漏。M2做MD5精确去重后保留1059帧、2431框，并固定划分为359、364、336帧。去重也带来副作用：训练空帧只剩3帧，这是后面背景误检的原因之一。")
OUTLINE.append(("数据与预处理", 60, "数据来自公开合成数据集……"))

# ============================================================ 5 模型与方法
s = new_slide("03 · 模型与方法", "三种技术路线 + 统一评估口径", 5)
cards = [
    ("B0  YOLOv10n", "2.74 M", "基线（M2）", "M2 基线 97.86 / 67.84"),
    ("C1  YOLOv10s", "8.07 M", "同族放大", "C1-T1 98.91 / 69.87"),
    ("C2  YOLOv8s", "11.14 M", "跨代 CNN 对照", "C2-T1 99.39 / 72.32（最优）"),
    ("C3  RT-DETR-L", "32.81 M", "Transformer 跨范式", "batch 4 / AMP 关；探索性候选"),
]
for i, (name, par, role, res) in enumerate(cards):
    x = 1.6 + i * 7.78
    fill = LIGHT if i != 2 else RGBColor(0xE3, 0xF0, 0xE8)
    rect(s, x, 2.85, 7.3, 4.15, fill)
    rect(s, x, 2.85, 7.3, 0.14, ACCENT if i != 2 else GREEN)
    text(s, name, x + 0.35, 3.1, 6.7, 0.8, 17, True, NAVY)
    text(s, par, x + 0.35, 3.88, 6.7, 0.95, 24, True, ACCENT if i != 2 else GREEN)
    text(s, role, x + 0.35, 4.95, 6.7, 0.6, 12.5, True, NAVY)
    text(s, res, x + 0.35, 5.6, 6.7, 0.95, 11.5, False, GRAY)
rich(s, [
    [("统一评估口径", True, NAVY, 17)],
    [("• 同一数据划分（359/364/336）、同一增强、输入 640、seed=42", False, NAVY, 13)],
    [("• 主指标 mAP@0.5:0.95；辅以 mAP@0.5、P/R/F1、分类别 AP、FPS", False, NAVY, 13)],
    [("• 单因子调参：epoch、cos_lr、lr0、imgsz；patience=epochs 防早停截断", False, NAVY, 13)],
    [("• 显存约束如实标注：C3 batch=4、AMP 关、AdamW 1e-4", False, NAVY, 13)],
], 1.7, 7.55, 15.3, 6.8, line=1.25, space_after=7)
rich(s, [
    [("优化与归因方法", True, NAVY, 17)],
    [("• WBF：逐类聚类、按验证集 mAP 归一化权重、置信度乘命中模型数惩罚", False, NAVY, 13)],
    [("• 自评估器：COCO 101 点阶跃包络，与 Ultralytics 官方逐位对齐", False, NAVY, 13)],
    [("• 336 张测试图分 8 张一块推理，避免 8 GB 显存 OOM", False, NAVY, 13)],
    [("• 失败归因：conf=0.25、IoU=0.5 逐框匹配，统计 FP/FN/重复框/松定位", False, NAVY, 13)],
], 17.3, 7.55, 15.0, 6.8, line=1.25, space_after=7)
takeaway(s, "结论只对同一口径下的差异下判断；模型之间的显存/日程差异全部如实标注，不把 C3 的低分简单归因于结构。")
notes(s, "模型覆盖三条路线：B0 YOLOv10n 是基线，C1 YOLOv10s 是同族放大，C2 YOLOv8s 是跨代CNN对照，C3 RT-DETR-L 是Transformer跨范式探索。所有模型使用同一数据划分、同一增强、同一随机种子，主指标用mAP@0.5:0.95。C3在8GB显存下只能batch4、关AMP，这一点在报告里如实标注。")
OUTLINE.append(("模型与方法", 65, "模型覆盖三条路线……"))

# ============================================================ 6 对比实验结果
s = new_slide("04 · 对比实验结果", "10 个配置对比：C2-T1 为最优单模型", 6)
table(s, ["配置", "模型 / 要点", "mAP50", "mAP50-95", "Δ"], [
    ["B0-M2", "YOLOv10n｜60ep", "97.86", "67.84", "—"],
    ["B0-20", "YOLOv10n｜20ep", "98.48", "66.17", "−1.67"],
    ["C1-T1", "YOLOv10s｜40ep+cos", "98.91", "69.87", "+2.03"],
    ["C2-T1", "YOLOv8s｜40ep｜640", "99.39", "72.32", "+4.48"],
    ["C2-T2", "YOLOv8s｜20ep｜800", "99.67", "72.20", "+4.36"],
    ["C3-T1", "RT-DETR-L｜40ep", "42.86", "31.03", "−36.81"],
], 1.6, 2.9, 15.6, 9.4, [1.9, 5.5, 2.0, 2.3, 2.0], font=11.5,
    row_h=[0.8] + [1.2] * 6, first_col_bold=True)
text(s, "表4-2（节选，去重测试集 336 帧；Δ 为相对 B0-M2 的 mAP@0.5:0.95，百分点）", 1.6, 12.55, 15.6, 0.75, 9.5, False, LGRAY)
image_fit(s, FIG / "fig4-2_tradeoff.png", 17.55, 2.75, 14.7, 10.4)
text(s, "图4-2 参数量—mAP@0.5:0.95—FPS 权衡（报告图4-2）", 17.55, 13.25, 14.7, 0.55, 10.5, False, LGRAY, PP_ALIGN.CENTER)
takeaway(s, "mAP@0.5 接近饱和，区分度在 mAP@0.5:0.95：C2-T1 比基线提高 4.48 pp；C3 训练不稳定，标为探索性候选。")
notes(s, "在10个配置中，YOLOv8s 40个epoch的 C2-T1 是最好的单模型，mAP50 99.39%，mAP50-95 72.32%，比基线提高4.48个百分点。C1-T1 参数更少，69.87%。C2-T2 用800输入、一半epoch达到72.20%。RT-DETR-L 只有42.86/31.03，训练不稳定，我们不把它当作结构优劣的结论。")
OUTLINE.append(("对比实验结果", 75, "在10个配置中，C2-T1是最好的单模型……"))

# ============================================================ 7 优化实验与权衡
s = new_slide("05 · 优化实验与权衡", "WBF 跨分辨率融合最优，TTA 为负向", 7)
table(s, ["配置", "改动", "mAP50-95", "Δ", "FPS"], [
    ["C2-T1", "M4 参考", "72.32", "0.00", "72.9"],
    ["O1-cos", "余弦退火", "73.03", "+0.71", "56.2"],
    ["O2-800-40ep", "20→40ep", "71.86", "−0.46", "66.3"],
    ["MR@768", "推理 640→768", "73.03", "+0.71", "72.9"],
    ["TTA", "augment=True", "68.46", "−3.86", "49.9"],
    ["WBF-C2T1C1T1", "跨模型族融合", "74.35", "+2.03", "20.2"],
    ["WBF-C2T1C2T2", "跨分辨率融合", "74.89", "+2.57", "16.0"],
], 1.6, 2.9, 15.7, 10.3, [3.4, 3.8, 2.2, 1.8, 1.6], font=11.5,
    row_h=[0.8] + [1.22] * 7, first_col_bold=True)
text(s, "表4-3（节选；Δ 为相对 C2-T1 的 mAP@0.5:0.95，百分点；FPS 只作量级参考）", 1.6, 13.45, 15.7, 0.75, 9.5, False, LGRAY)
image_fit(s, FIG / "fig4-4_opt_delta.png", 17.55, 2.75, 14.7, 10.4)
text(s, "图4-4 优化相对变化（报告图4-4）", 17.55, 13.25, 14.7, 0.55, 10.5, False, LGRAY, PP_ALIGN.CENTER)
takeaway(s, "WBF 以约 4—5 倍推理代价换取 +2.57 pp；O1 与 768 推理以很小代价 +0.71 pp；TTA 负向，已如实报告。")
notes(s, "优化以 C2-T1 为参考。余弦退火O1提升0.71个百分点；O2延长到40轮基本持平略负；推理分辨率768也提升0.71；TTA反而下降3.86个百分点。最好的是跨分辨率WBF融合 C2-T1+C2-T2，mAP50-95 74.89%，提高2.57个百分点，但FPS从约73降到16，精度和速度要权衡。")
OUTLINE.append(("优化实验与权衡", 70, "优化以C2-T1为参考……"))

# ============================================================ 8 失败归因
s = new_slide("06 · 失败归因", "剩余错误集中在哪里：数据、模型与评估", 8)
blocks = [
    ("严格 IoU 定位偏松", "C2-T1 松定位 TP 59 个（IoU∈[0.5,0.75)）；WBF 后降到 48 个。56.4% 小目标、蟑螂 100% 小目标。", ACCENT),
    ("大鼠 → 小鼠类别混淆", "C2-T1 的 9 个 FN 中 6 个为大鼠被漏检/混淆；训练集大鼠仅 148 框，两类中位宽度 42 vs 37 px。", ACCENT),
    ("空帧 / 背景误检", "C2-T1 的 41 个 FP 中 31 个为大鼠背景误检；训练空帧仅 3 帧、测试空帧 5 帧。", NAVY_L),
    ("RT-DETR 重复框爆炸", "C3-T1 FP 9,969 个，其中 9,948 个为重复框；前 20 epoch 退化、epoch 21 后恢复。", NAVY_L),
]
for i, (h1, d, c) in enumerate(blocks):
    y = 2.85 + i * 3.15
    rect(s, 1.6, y, 0.16, 2.75, c)
    text(s, h1, 2.0, y + 0.02, 14.2, 0.72, 16, True, NAVY)
    text(s, d, 2.0, y + 0.78, 14.2, 1.85, 12.5, False, GRAY, line=1.2)
image_fit(s, FIG / "fig4-6_error_types.png", 17.3, 2.8, 15.0, 10.3)
text(s, "图4-6 各模型错误类型构成（报告图4-6）", 17.3, 13.2, 15.0, 0.55, 10.5, False, LGRAY, PP_ALIGN.CENTER)
takeaway(s, "归因落到数据（大鼠/空帧少）、模型（C3 不稳定）与评估（mAP@0.5 饱和、松定位）三类，并对应到改进方向。")
notes(s, "失败归因有三类。第一是严格IoU下定位偏松，C2-T1有59个松定位TP，WBF后降到48个。第二是大鼠被误判为小鼠，9个漏检里6个是这种情况，和训练集大鼠只有148框有关。第三是空帧和背景误检。RT-DETR的问题是重复框爆炸，9969个FP里9948个是重复框。")
OUTLINE.append(("失败归因", 60, "失败归因有三类……"))

# ============================================================ 9 可视化结果
s = new_slide("06 · 可视化结果", "成功案例与失败案例对照", 9)
image_fit(s, FIG / "fig5-1_detection_examples.png", 1.6, 2.65, 15.9, 10.9)
text(s, "图5-1 WBF-C2T1C2T2 检测示例：4 幅均 TP、无 FP/FN", 1.6, 13.62, 15.9, 0.55, 10.5, False, GRAY, PP_ALIGN.CENTER)
image_fit(s, FIG / "fig5-2_case_class_confusion.png", 17.65, 2.65, 14.6, 5.05)
text(s, "图5-2 失败案例：大鼠被误判为小鼠（类别混淆）", 17.65, 7.78, 14.6, 0.5, 10, False, GRAY, PP_ALIGN.CENTER)
image_fit(s, FIG / "fig5-4_case_low_iou.png", 17.65, 8.35, 14.6, 5.05)
text(s, "图5-4 大鼠低 IoU 定位及 WBF 改善；另见图5-3 C3-T1 重复框爆炸", 17.65, 13.48, 14.6, 0.7, 10, False, GRAY, PP_ALIGN.CENTER)
takeaway(s, "可视化与定量结果互相印证：清晰目标全部检出；错误集中在鼠类混淆、重复框与严格 IoU 定位。", y=15.55, h=1.3)
notes(s, "左侧是融合模型在4幅测试图上的检测结果，全部正确、没有误检漏检。右上是典型失败案例，大鼠被误判为小鼠，和前面9个漏检里6个鼠类混淆对应。右下是大鼠低IoU定位，WBF后从0.70改善到0.73以上。另有一个C3-T1单帧41个重复框的案例在报告图5-3。")
OUTLINE.append(("可视化结果", 60, "这一页展示成功案例与典型失败案例……"))

# ============================================================ 10 英文文献引用
s = new_slide("07 · 英文文献引用", "3 篇近三年顶会 + 1 篇中科院一区期刊", 10)
table(s, ["编号", "文献（作者/年份/标题）", "发表 venue", "DOI / URL", "对本项目的作用"], [
    ["E1", "Wang A 等，2024\nYOLOv10: Real-Time End-to-End Object Detection", "NeurIPS 2024", "10.52202/079017-3429", "基线 B0 / 候选 C1 的来源；无 NMS 设计"],
    ["E2", "Zhao Y 等，2024\nDETRs Beat YOLOs on Real-time Object Detection", "CVPR 2024", "10.1109/CVPR52733.2024.01605", "C3 RT-DETR-L 来源；对比公平性提醒"],
    ["E3", "Wang C Y 等，2024\nYOLOv9: Learning What You Want to Learn Using PGI", "ECCV 2024", "arXiv:2402.13616", "研究现状对照；信息丢失解释松定位"],
    ["E4", "Tian Y 等，2023\nMD-YOLO: Multi-scale Dense YOLO for small target pest detection", "Comput. Electron. Agric. 213:108233（一区）", "10.1016/j.compag.2023.108233", "小目标害虫依据；注意力/增强改进方向"],
], 1.6, 2.9, 30.67, 9.8, [1.1, 9.0, 4.4, 5.0, 6.2], font=11, row_h=[0.82] + [2.2] * 4)
rich(s, [
    [("引用位置：", True, ACCENT, 14), ("报告 1.2 研究现状、3.2 基线、3.3 候选模型、4.2/4.4 结果与归因、6.2 改进方向；参考文献 [2][4][5][10]。", False, NAVY, 13)],
    [("阅读产出：", True, ACCENT, 14), ("每篇均有“要解决的问题—方法与创新—主要结果—对本项目的启示—局限”五段式阅读笔记（附录C 与独立文档）。", False, NAVY, 13)],
], 1.7, 13.3, 30.4, 1.9, line=1.25, space_after=4)
notes(s, "英文文献共4篇，3篇是近三年顶会：YOLOv10 NeurIPS 2024、RT-DETR CVPR 2024、YOLOv9 ECCV 2024；还有一篇中科院一区期刊MD-YOLO，研究小目标害虫。它们分别支撑基线、跨范式对比、研究现状和小目标改进方向，报告里都标注了引用位置。")
OUTLINE.append(("英文文献引用", 45, "英文文献共4篇……"))

# ============================================================ 11 结论与局限展望
s = new_slide("08 · 结论与局限展望", "主要结论、局限与后续改进", 11)
rect(s, 1.6, 2.85, 15.0, 0.85, NAVY)
text(s, "主要结论", 2.0, 2.92, 14.2, 0.7, 16, True, WHITE, anchor=MSO_ANCHOR.MIDDLE)
rich(s, [
    [("数据  ", True, ACCENT, 14), ("MD5 去重删除 43.52% 重复帧，建立 1,059 帧固定划分，保证对比公平。", False, NAVY, 13)],
    [("模型  ", True, ACCENT, 14), ("C2-T1（YOLOv8s，40ep）99.39% / 72.32%，比基线提高 4.48 pp，为最优单模型。", False, NAVY, 13)],
    [("优化  ", True, ACCENT, 14), ("WBF-C2T1C2T2 达到 74.89%（+2.57 pp）为最优，但 FPS 降至约 16。", False, NAVY, 13)],
    [("归因  ", True, ACCENT, 14), ("剩余错误集中于严格 IoU 松定位、大鼠→小鼠混淆、空帧误检与 C3 重复框。", False, NAVY, 13)],
], 1.7, 3.95, 14.8, 10.6, line=1.3, space_after=12)
rect(s, 17.3, 2.85, 15.0, 0.85, ACCENT)
text(s, "局限与展望", 17.7, 2.92, 14.2, 0.7, 16, True, WHITE, anchor=MSO_ANCHOR.MIDDLE)
rich(s, [
    [("局限  ", True, ACCENT, 14), ("单一种子；336 帧测试集、5 帧空帧；8 GB 显存限制 C3；FPS 跨时段 37—93 波动。", False, NAVY, 13)],
    [("数据  ", True, NAVY_L, 14), ("补独立空背景与大鼠样本，类别均衡采样，扩充测试集，多种子均值±标准差。", False, NAVY, 13)],
    [("模型  ", True, NAVY_L, 14), ("RT-DETR 恢复官方长日程与去重；尝试 P2 小目标头、注意力、小目标增强。", False, NAVY, 13)],
    [("部署  ", True, NAVY_L, 14), ("在精度不显著下降前提下降低 WBF 延迟，固定 GPU 状态复测 FPS。", False, NAVY, 13)],
], 17.4, 3.95, 14.8, 10.6, line=1.3, space_after=12)
takeaway(s, "一句话总结：去重与统一口径是结论可信的前提；C2-T1 单模型最优，WBF 融合最优但更慢，所有负向结果均已如实报告。", y=15.55)
notes(s, "总结一下：去重和统一口径是结论可信的前提；C2-T1是最好的单模型，mAP50-95 72.32%；WBF跨分辨率融合达到74.89%但速度降到16 FPS；TTA是负向的。局限主要是单种子、测试集只有336帧和8GB显存限制，后续会补数据、多种子和长日程。")
OUTLINE.append(("结论与局限展望", 50, "总结一下……"))

# ============================================================ 12 致谢
s = prs.slides.add_slide(BLANK)
rect(s, 0, 0, 33.87, 19.05, NAVY)
rect(s, 13.4, 8.55, 7.0, 0.14, ACCENT)
text(s, "感谢聆听  敬请批评指正", 3.0, 5.6, 27.87, 2.2, 40, True, WHITE, PP_ALIGN.CENTER)
text(s, "答辩人：韦力天　｜　人工智能2411　｜　241003660717", 4.0, 10.3, 25.87, 1.0, 16, False, RGBColor(0xD6, 0xE0, 0xEE), PP_ALIGN.CENTER)
text(s, "指导教师：张鹏鹏（讲师）　｜　2026 年 12 月 26 日", 4.0, 11.5, 25.87, 1.0, 14, False, RGBColor(0xB8, 0xC6, 0xDA), PP_ALIGN.CENTER)
notes(s, "我的汇报到此结束，感谢各位老师聆听，请老师们批评指正。")
OUTLINE.append(("致谢", 15, "我的汇报到此结束……"))

prs.save(OUT)
with open(ROOT / "outputs" / "ppt_outline.json", "w", encoding="utf-8") as f:
    json.dump([{"page": i + 1, "title": t, "seconds": s, "notes": n} for i, (t, s, n) in enumerate(OUTLINE)],
              f, ensure_ascii=False, indent=1)
print("saved:", OUT, "slides:", len(prs.slides))
