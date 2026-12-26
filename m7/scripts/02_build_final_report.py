# -*- coding: utf-8 -*-
"""
M7 最终报告生成：综合实践项目报告（定稿）
=========================================
输入：figures/ 下 18 张图（M6 图表集 17 张 + 01_make_gantt.py 生成的 图B-1）、scripts/content_en.py 英文文本
输出：deliverables/01_最终报告/人工智能2411-241003660717-韦力天-综合实践项目报告.docx
      （另由 05_word_update_pdf.py 更新目录域并导出同名 PDF）
结构（按模板）：封面 → 成绩评定表（模板完整评分表）→ 中文摘要 → 英文摘要（另起页）→ 目录（自动目录域）→
      1 绪论（含图1-1 技术路线图、表1-1 章节设计理由）→ 2 实验环境与数据准备 → 3 特征工程与模型设计 →
      4 实验结果与分析（含 4.5 英文章节+中文对照）→ 5 可视化分析 → 6 问题与改进 → 7 结论 →
      参考文献（10 条，含 DOI/URL）→ 学习体会 → 附录A 代码仓库、数据与复现说明 →
      附录B 实验日志、甘特图（图B-1）与里程碑达成表 → 附录C 英文文献清单及阅读笔记 →
      附录D AI使用声明表 → 附录E 答辩PPT结构与试讲问答记录 → 附录F 提交材料一致性核对清单
分节页码：封面/评定表不编码；摘要/Abstract/目录为小写罗马数字；正文起阿拉伯数字从 1 开始。
运行：python scripts/02_build_final_report.py && python scripts/05_word_update_pdf.py
"""
from __future__ import annotations

import sys
from pathlib import Path

from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

sys.path.insert(0, str(Path(__file__).resolve().parent))
import report_common as rc  # noqa: E402
import content_en as CE  # noqa: E402
from importlib import util as _util  # noqa: E402

# 复用 M6 报告中的中文摘要文本
_spec = _util.spec_from_file_location("m6rep", str(Path(__file__).resolve().parent / "_m6_text_source.py"))
_m6 = _util.module_from_spec(_spec)
_spec.loader.exec_module(_m6)
ZH_ABSTRACT = _m6.ZH_ABSTRACT
ZH_KEYWORDS = _m6.ZH_KEYWORDS

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "figures"
OUT_DIR = ROOT / "deliverables" / "01_最终报告"
OUT_DOCX = OUT_DIR / "人工智能2411-241003660717-韦力天-综合实践项目报告.docx"
HEADER_TEXT = "上海电机学院《机器学习实验》综合实践项目报告"


# ------------------------------------------------------------------ 版式辅助
def set_margins(sec):
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.top_margin = sec.bottom_margin = Cm(2.54)
    sec.left_margin = sec.right_margin = Cm(3.17)


def clear_hf(sec):
    """清空页眉页脚（并移除页眉下边框），用于封面/评定表节。"""
    sec.different_first_page_header_footer = False
    for part in (sec.header, sec.footer):
        part.is_linked_to_previous = False
        p = part.paragraphs[0]
        p.text = ""
        pPr = p._p.find(qn("w:pPr"))
        if pPr is not None:
            bdr = pPr.find(qn("w:pBdr"))
            if bdr is not None:
                pPr.remove(bdr)


def set_header_footer(sec, header_text=HEADER_TEXT):
    sec.header.is_linked_to_previous = False
    sec.footer.is_linked_to_previous = False
    hp = sec.header.paragraphs[0]
    hp.text = ""
    hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = hp.add_run(header_text)
    rc.set_run_font(r, "宋体", 10.5)
    fp = sec.footer.paragraphs[0]
    fp.text = ""
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = fp.add_run("第 "); rc.set_run_font(r, "宋体", 10.5)
    rc.add_page_number(fp)
    r = fp.add_run(" 页"); rc.set_run_font(r, "宋体", 10.5)


def set_page_fmt(sec, fmt="decimal", start=1):
    sectPr = sec._sectPr
    pg = sectPr.find(qn("w:pgNumType"))
    if pg is None:
        pg = OxmlElement("w:pgNumType")
        cols = sectPr.find(qn("w:cols"))
        if cols is not None:
            cols.addprevious(pg)
        else:
            sectPr.append(pg)
    pg.set(qn("w:fmt"), fmt)
    pg.set(qn("w:start"), str(start))


def title_center(text, size=16, font="宋体", after=12, before=0):
    p = rc.doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = 1.5
    r = p.add_run(text)
    rc.set_run_font(r, font, size, bold=True)
    return p


def h1(text, page_break=False):
    return rc.heading(text, 1, page_break=page_break, font="宋体")


def h2(text):
    return rc.heading(text, 2, font="宋体")


def h3(text):
    return rc.heading(text, 3, font="宋体")


def add_page_break():
    rc.doc.add_page_break()


# ------------------------------------------------------------------ 固定部分
GRADE_ROWS = [
    ["目标1\n（毕业要求1：工程知识）", "算法原理与选型",
     "针对所选应用问题，准确阐述所用机器学习算法的基本原理；能根据数据特点与分析需求，从多种候选算法中选择最合适的算法，并给出充分的理由。",
     "5", "原理阐述准确、清晰，对算法选择的依据论证充分（5分）；基本准确、有一定依据（3~4分）；阐述存在明显错误或选型理由不充分（<3分）。"],
    ["目标2\n(毕业要求2：问题分析)", "代码实现能力",
     "能独立编写Python代码实现机器学习算法（含数据预处理、模型训练、评估全流程）；代码结构清晰，注释完整。",
     "18", "代码仓库有≥8次覆盖第8—16周的有意义提交；核心函数有docstring（输入、输出、算法说明）；提供可一键复现的运行脚本；明确声明参考教材/开源代码的部分及修改点；经测试无重大缺陷（18分）；上述证据基本齐全但提交记录或注释不完整（12~17分）；无法提供提交记录、大量代码无注释或存在明显缺陷（<12分）。"],
    ["目标2\n(毕业要求2：问题分析)", "实验验证能力",
     "每个应用问题至少用三种不同机器学习模型进行对比实验；能正确分析、准确解释实验结果。",
     "12", "完成≥3种模型的对比实验，数据划分、评估指标、预处理流程一致，能正确解释各模型优劣及原因（12分）；完成3种模型对比但实验条件不完全一致，或结果分析较表面（7~10分）；少于3种模型，或只罗列结果不做分析（<5分）。"],
    ["目标3\n(毕业要求3：设计/开发解决方案)", "问题建模能力",
     "具备数据思维，能对应用问题进行合理的数据预处理、特征工程和建模方案设计。",
     "10", "特征工程有创意，预处理策略合理有效（10分）；特征工程有一定思考，策略基本合理（6~9分）；缺乏特征工程意识或策略明显不当（<6分）。"],
    ["目标3\n(毕业要求3：设计/开发解决方案)", "方案创新性",
     "在完成基本任务的基础上，对现有算法进行改进，或引入跨领域技术（如深度学习、集成学习等），或应用于新场景。",
     "15", "A类基础优化档（8~10分）：在教材案例基础上完成有依据的超参数调优、特征选择策略调整、类别不均衡处理等，并给出改进前后对比；B类创新档（11~15分）：有明确的算法改进、跨领域迁移或深度学习引入，且有消融实验或系统对比支撑；完全照搬案例且无任何调整（<8分）。"],
    ["目标4\n(毕业要求9：个人与团队)", "项目管理能力",
     "进度规划：甘特图展示，里程碑达成率100%，执行偏差不超过20%；文档输出：实验日志每日更新，最终报告含技术路线图，结构完整，可完整追溯实验过程。",
     "5", "M1第10周提交EDA报告与数据字典；M2第11周提交清洗脚本与教材基线复现结果；M3第12周提交特征选择说明与三种模型配置表；M4第13周提交三模型对比实验表；M5第14周提交调参记录与失败案例分析；M6第15周提交报告初稿（含英文摘要与英文章节）；M7第16周提交最终报告、代码仓库链接与答辩PPT。里程碑达成率=按时提交的里程碑数/7。"],
    ["目标4\n(毕业要求9：个人与团队)", "分析深度与自主学习",
     "①失败案例归因（5分）：至少对一个失败/低分案例做混淆矩阵或错误样本分析，能定位原因并提出改进思路；②对比实验设计（5分）：≥3种模型在同一数据划分、同一评估指标下对比，结果表格完整；③自主学习记录（5分）：提交自学内容记录（新库、新算法、英文文献笔记等）及可验证产出（代码片段、实验对比、读书笔记）。",
     "15", "三项均有且质量高（15分）；三项均完成但分析较浅（8~14分）；缺项或仅有口号式描述（<8分）。"],
    ["目标5\n(毕业要求10：沟通)", "英文文献阅读与科技写作",
     "① 查阅至少3篇与选题相关的英文科技文献（近3年顶会/核心期刊），并在报告中引用；② 英文摘要（Abstract）准确规范，关键词（Keywords）5个以上。",
     "20", "英文摘要语法准确、表达地道；引用3篇以上高质量英文文献；英文章节内容充实、专业术语准确（20分）；基本合格但有语法错误或引用不足（10~16分）；英文内容严重缺失或质量低（<10分）。"],
]


def _grade_table():
    """按模板复现完整成绩评定表（6 列，末行合并为总评栏，得分留空由教师填写）。"""
    widths = [1.65, 1.2, 3.5, 0.9, 5.85, 1.2]
    headers = ["课程目标\n（毕业要求）", "考核\n类型", "基本要求", "各项\n分值", "评分标准", "实际\n得分"]
    table = rc.doc.add_table(rows=1, cols=6)
    table.style = "Table Grid"
    table.alignment = 1
    table.autofit = False
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.width = Cm(widths[i])
        rc.shade(cell, "DCE6F1")
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0); p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        r = p.add_run(h); rc.set_run_font(r, "宋体", 8.0, bold=True)
    for row in GRADE_ROWS:
        cells = table.add_row().cells
        table.rows[-1]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for i, val in enumerate(row + [""]):
            cell = cells[i]
            cell.width = Cm(widths[i])
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if i in (0, 1, 3, 5) else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(1); p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.line_spacing = 1.0
            r = p.add_run(val); rc.set_run_font(r, "宋体", 7.7)
    # 末行：第 0 列留空，1—5 列合并为总评成绩/评语/签字栏
    last = table.add_row()
    merged = last.cells[1].merge(last.cells[5])
    merged.text = ""
    p = merged.paragraphs[0]
    p.paragraph_format.space_before = Pt(6); p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.4
    r = p.add_run("总评成绩：                 分            评语：                                                              "
                  "指导教师：                   （签字）                                        "
                  "日    期：  2027 年  1 月  10 日")
    rc.set_run_font(r, "宋体", 9.0)
    last.cells[0].width = Cm(widths[0])
    return table


def cover_and_grade():
    rc.setup("")
    sec = rc.doc.sections[0]
    set_margins(sec)
    clear_hf(sec)

    def cpara(text, size, bold=False, before=0, after=0, font="宋体"):
        p = rc.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(before)
        p.paragraph_format.space_after = Pt(after)
        r = p.add_run(text)
        rc.set_run_font(r, font, size, bold=bold)
        return p

    # ---------- 封面（字段与模板一致） ----------
    cpara("上海电机学院", 26, bold=True, before=36, after=6)
    cpara("人工智能与数据科学学院", 18, after=0)
    for _ in range(3):
        rc.doc.add_paragraph()
    cpara("综合实践项目报告", 30, bold=True, font="黑体", after=24)
    for _ in range(2):
        rc.doc.add_paragraph()
    info = [
        ("课程名称", "机器学习实验"),
        ("项目题目", "基于YOLOv10的智能厨房目标检测"),
        ("学生学号", "241003660717"),
        ("专业班级", "人工智能2411"),
        ("学生姓名", "韦力天"),
        ("学生成绩", ""),
        ("指导教师（职称）", "张鹏鹏（讲师）"),
        ("项目起止时间", "2026-11-16 至 2027-01-01"),
    ]
    tbl = rc.doc.add_table(rows=len(info), cols=2)
    tbl.alignment = 1
    tbl.autofit = False
    for i, (k, v) in enumerate(info):
        c0, c1 = tbl.rows[i].cells
        c0.width, c1.width = Cm(4.6), Cm(8.4)
        p0 = c0.paragraphs[0]
        p0.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        p0.paragraph_format.space_before = Pt(4); p0.paragraph_format.space_after = Pt(4)
        r0 = p0.add_run(k + "："); rc.set_run_font(r0, "宋体", 13, bold=True)
        p1 = c1.paragraphs[0]
        p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p1.paragraph_format.space_before = Pt(4); p1.paragraph_format.space_after = Pt(4)
        r1 = p1.add_run(v); rc.set_run_font(r1, "宋体", 13)
        pPr = p1._p.get_or_add_pPr()
        pbdr = OxmlElement("w:pBdr"); bottom = OxmlElement("w:bottom")
        bottom.set(qn("w:val"), "single"); bottom.set(qn("w:sz"), "6")
        bottom.set(qn("w:space"), "2"); bottom.set(qn("w:color"), "000000")
        pbdr.append(bottom); pPr.append(pbdr)
    cpara("2026年12月", 13, before=18)
    add_page_break()

    # ---------- 成绩评定表（模板完整评分表，得分留空） ----------
    title_center("成绩评定表", 16, before=0, after=4)
    p = rc.doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run("（实际得分、总评成绩与评语由指导教师填写）"); rc.set_run_font(r, "宋体", 9, color=(90, 90, 90))
    _grade_table()
    p = rc.doc.add_paragraph(); p.paragraph_format.space_before = Pt(6)
    r = p.add_run("注：本表按课程报告模板复现；各评分维度的对应证据见正文各章与附录 A—F。")
    rc.set_run_font(r, "宋体", 9, color=(90, 90, 90))


def _set_outline(p, lvl=0):
    """给段落设置大纲级别，使 Word 自动目录（TOC \\o \\u）能收录摘要/Abstract 标题。"""
    pPr = p._p.get_or_add_pPr()
    ol = OxmlElement("w:outlineLvl")
    ol.set(qn("w:val"), str(lvl))
    pPr.append(ol)


def abstracts_and_toc():
    sec2 = rc.doc.add_section(WD_SECTION.NEW_PAGE)
    set_margins(sec2)
    set_header_footer(sec2)
    set_page_fmt(sec2, "lowerRoman", 1)

    # 中文摘要
    _p = title_center("摘　要", 16, after=10)
    _set_outline(_p, 0)
    rc.body(ZH_ABSTRACT)
    p = rc.doc.add_paragraph(); rc.set_para(p, indent=False, before=8, after=4)
    r = p.add_run("关键词："); rc.set_run_font(r, "宋体", 12, bold=True)
    r = p.add_run(ZH_KEYWORDS); rc.set_run_font(r, "宋体", 12)
    add_page_break()

    # 英文摘要（另起页）
    _p = title_center("Abstract", 16, font="宋体", after=10)
    _set_outline(_p, 0)
    for para in CE.EN_ABSTRACT:
        rc.body(para)
    p = rc.doc.add_paragraph(); rc.set_para(p, indent=False, before=8, after=4)
    r = p.add_run("Keywords: "); rc.set_run_font(r, "宋体", 12, bold=True)
    r = p.add_run(CE.EN_KEYWORDS); rc.set_run_font(r, "宋体", 12)
    add_page_break()

    # 目录：Word 自动目录域（TOC \o "1-3" \h \z \u）。
    # 本脚本先写入域代码与占位文本，随后由 05_word_update_pdf.py 调用 Word 更新目录域并导出 PDF。
    title_center("目　录", 16, after=8)
    p = rc.doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    r1 = p.add_run()
    fld_begin = OxmlElement("w:fldChar"); fld_begin.set(qn("w:fldCharType"), "begin")
    r1._r.append(fld_begin)
    r2 = p.add_run()
    instr = OxmlElement("w:instrText"); instr.set(qn("xml:space"), "preserve")
    instr.text = ' TOC \\o "1-3" \\h \\z \\u '
    r2._r.append(instr)
    r3 = p.add_run()
    fld_sep = OxmlElement("w:fldChar"); fld_sep.set(qn("w:fldCharType"), "separate")
    r3._r.append(fld_sep)
    r4 = p.add_run("目录将在 Word 中自动更新（若未更新请右键→更新域）")
    rc.set_run_font(r4, "宋体", 10.5, color=(100, 100, 100))
    r5 = p.add_run()
    fld_end = OxmlElement("w:fldChar"); fld_end.set(qn("w:fldCharType"), "end")
    r5._r.append(fld_end)


# ------------------------------------------------------------------ 正文
def ch1():
    sec3 = rc.doc.add_section(WD_SECTION.NEW_PAGE)
    set_margins(sec3)
    set_header_footer(sec3)
    set_page_fmt(sec3, "decimal", 1)

    h1("1 绪论")
    h2("1.1 研究背景与意义")
    rc.body("厨房是食品加工与储存的场所，蟑螂、小鼠和大鼠等害虫的入侵会带来卫生与食品安全隐患，及时、准确地发现并定位这些目标"
            "对智能厨房监控和卫生巡检具有实际意义。与通用目标检测相比，厨房害虫检测有三个突出特点：一是目标很小，标注框在原图"
            "640×480 像素上普遍只有二三十像素宽；二是背景复杂，橱柜、灶台、餐具、地板纹理和光影变化容易造成误检；三是三类目标"
            "外观相近（尤其是小鼠与大鼠）、样本数量不均衡且部分遮挡。因此，直接套用通用检测流程往往在“宽松 IoU 下检出率很高、"
            "严格 IoU 下定位精度不足”或“少数类召回低”处遇到瓶颈，需要通过数据清洗、合理选模、统一评估口径、系统调参与失败归因"
            "来逐步改进。")
    rc.body("本项目对应教材《深度学习及其应用》第3章目标检测实验的内容 [1]。由于教材配套的四类数据（蟑螂、老鼠、蜈蚣、蛇）未下发，"
            "按第11周技术路线“风险与预案”改用公开合成数据集 adR6x/pest_detection_dataset [9]，按课程要求在本机 RTX 4060 Laptop GPU 上"
            "使用 PyTorch/Ultralytics 实现从数据探索（M1）、清洗与基线（M2）、模型设计（M3）、对比实验与初步调参（M4）、优化与失败归因"
            "（M5）到可视化与英文写作（M6）的完整流程。")

    h2("1.2 国内外研究现状")
    rc.body("目标检测是计算机视觉的核心任务之一，主流方法可分为两阶段/单阶段卷积检测器与基于 Transformer 的端到端检测器。"
            "YOLO 系列以单阶段回归实现实时检测，是工业界应用最广的路线：YOLOv8 [3] 采用 CSPDarknet/C2f 骨干、PAN-FPN 颈部与"
            "anchor-free 解耦头，配方成熟；YOLOv9 [5] 通过可编程梯度信息与 GELAN 结构缓解深层网络的信息丢失；YOLOv10 [2] 进一步"
            "提出一致的双重标签分配（一对多与一对一），在推理阶段取消 NMS，实现端到端实时检测。RT-DETR [4] 则代表 Transformer "
            "集合预测范式：用高效混合编码器与 IoU-aware 查询选择直接输出检测集合，无需 NMS，在 COCO 上取得了与 YOLO 相当的实时精度。")
    rc.body("在评估与后处理方面，COCO [6] 定义了 mAP@0.5、mAP@0.5:0.95 以及小/中/大目标划分，是目前目标检测最通用的评价标准；"
            "加权框融合（WBF）[7] 通过对多个模型的同类框进行聚类与加权平均，在集成检测中通常优于普通 NMS。针对小目标检测，"
            "Tian 等提出的 MD-YOLO [10] 面向粘虫板上的微小害虫，采用 DenseNet 块、自适应注意力 AAM、双路径特征融合与随机拼接/撒点"
            "增强，在三类小目标害虫上取得 86.2% mAP@0.5，说明多尺度特征融合、注意力与面向小目标的数据增强对该场景有效；"
            "这与本项目 56.4% 标注框为 COCO 小目标、蟑螂 100% 为小目标的数据特点直接相关。结合上述数据特点（训练集三类样本比约 "
            "3.02:1），本文选择 YOLOv10n 作为基线、YOLOv10s 作为同族放大候选、YOLOv8s 作为跨代 CNN 对照、RT-DETR-L 作为 "
            "Transformer 跨范式候选，并在统一口径下比较 [2][4]。")

    h2("1.3 主要工作与技术路线")
    rc.body("本项目的主要工作包括：（1）对公开合成数据集进行分层抽样（1,875 帧）与质量分析，发现 43.52% 的帧为 MD5 完全重复、"
            "56.4% 的标注框为小目标、类别不均衡明显；（2）以 MD5 精确去重建立固定 YOLO 数据集（1,059 帧、2,431 框；训练/验证/测试"
            "359/364/336 帧），并复现 YOLOv10n 基线（mAP@0.5=97.86%、mAP@0.5:0.95=67.84%）；（3）设计三种候选模型并统一数据划分、"
            "预处理、增强、随机种子与评估口径，完成 10 个配置的对比与单因子调参；（4）以 M4 最优配置 C2-T1 为基准完成 5 组优化"
            "（余弦退火、800 输入日程延长、两组 WBF 融合、多分辨率推理、TTA）与失败归因；（5）完成 17 张图表集、英文摘要与英文章节"
            "（附中文对照）及报告初稿；（6）完成最终报告定稿、代码仓库整理与可复现性检查、实验日志/甘特图/里程碑达成表/英文文献清单/"
            "AI 使用声明表汇总、答辩 PPT 与试讲演练。技术路线如图1-1所示。")
    rc.add_figure(FIG / "fig1-1_roadmap.png", "图1-1 技术路线图（数据层—模型层—分析与输出层）", 14.2)
    rc.body("图1-1 表明：数据层的 EDA、去重清洗与固定划分是后续一切对比实验公平性的基础；模型层从基线到三种候选、对比调参与优化"
            "形成递进；分析与输出层把量化结果、错误归因、案例可视化与中英文写作衔接起来，最终指向第16周的定稿与答辩。")
    h2("1.4 报告结构")
    rc.body("本报告共 7 章，另有参考文献、学习体会与附录 A—F。章节按“问题与数据 → 模型与方法 → 实验与优化 → 可视化与归因 → "
            "结论与复现”的研究逻辑组织，每一章都直接对应本选题（小目标厨房害虫检测）的一个研究环节，并在表1-1中说明设计理由。")
    rc.add_table(["章/节", "主要内容", "与选题的匹配理由"], [
        ["第1章 绪论", "研究背景、国内外现状、主要工作、技术路线（图1-1）与章节设计理由",
         "厨房害虫“小目标、背景杂、三类不均衡”的特点决定后续数据与模型策略；文献综述给出 YOLO/DETR/WBF/小目标害虫检测的依据"],
        ["第2章 实验环境与数据准备", "环境依赖、数据来源、数据字典、EDA、MD5 去重清洗、预处理与增强（表2-1~2-5，图2-1~2-4）",
         "本选题的首要困难是数据：43.52% 重复帧、56.4% 小目标、训练集大鼠仅 148 框；因此先做数据审计与去重，保证后续对比公平"],
        ["第3章 特征工程与模型设计", "图像预处理/增强作为“特征工程”、基线 YOLOv10n、候选 YOLOv10s/YOLOv8s/RT-DETR-L、超参数、评价指标（表3-1~3-3）",
         "至少三种模型对比的要求；同族放大、跨代 CNN、Transformer 三条路线对应“容量/结构/范式”三个变量；小目标特点决定以 mAP@0.5:0.95 为主指标"],
        ["第4章 实验结果与分析", "基线、10 个配置对比与初步调参、5 组优化、失败归因、英文章节 4.5（表4-1~4-4，图4-1~4-8）",
         "直接回答“哪种模型/训练策略在统一口径下最好、为什么”；失败归因把指标差异落到数据、模型、评估三类原因；英文章节对应课程科技写作要求"],
        ["第5章 可视化分析", "检测结果示例、三类典型失败案例与优化对照（图5-1~5-4，表5-1）",
         "用可视化定位混淆矩阵之外的微观错误：大鼠→小鼠混淆、RT-DETR 重复框、严格 IoU 松定位；与第4章定量结果互相印证"],
        ["第6章 问题与改进", "工程问题与处理、失败模式归因表、研究局限（表6-1~6-2）",
         "把实验中真实遇到的问题（重复帧、显存 OOM、评估器口径、FPS 波动）如实记录，并据此给出可执行的改进方向"],
        ["第7章 结论", "主要结论与证据汇总、局限与展望（表7-1）",
         "回到选题目标：给出最优模型、最优优化与可用性权衡，并说明单种子、小测试集等局限，避免过度结论"],
        ["参考文献/学习体会/附录 A—F", "10 条参考文献、学习体会、复现说明、日志与甘特图、英文文献笔记、AI 声明、答辩记录、一致性核对",
         "支撑可追溯与可复现：他人可按附录 A 的路径与命令复现主要结果，按附录 B—F 核对过程材料与学术规范"],
    ], "表1-1 章节设计与选题的对应关系及理由", [2.3, 5.4, 6.6], font_size=7.3, align_center=False)


def ch2():
    h1("2 实验环境与数据准备", page_break=True)
    h2("2.1 实验环境与依赖")
    rc.body("全部实验在同一台机器、同一软件栈下完成，GPU 为 NVIDIA GeForce RTX 4060 Laptop GPU（8 GB 显存），三个模型与对比实验"
            "串行执行以避免显存争用。主要环境与依赖见表2-1。")
    rc.add_table(["项目", "配置"], [
        ["操作系统", "Windows 11 Home China 10.0.26300"],
        ["Python", "3.12.10"],
        ["PyTorch / CUDA", "2.6.0+cu124 / CUDA 12.4"],
        ["Ultralytics", "8.4.234（YOLOv10/YOLOv8/RT-DETR 训练与验证接口）"],
        ["GPU", "NVIDIA GeForce RTX 4060 Laptop GPU，8 GB"],
        ["CPU", "Intel64 Family 6 Model 183 Stepping 1"],
        ["主要依赖", "numpy 2.5.1、pandas 3.0.6、opencv-python 5.0.0.93、matplotlib 3.11.0、Pillow 12.2.0、python-docx 1.2.0"],
        ["数据配置", "D:/Downloads/ml_m2_data/pest_yolo/dataset_clean.yaml"],
        ["代码与权重", "Ultralytics 官方预训练权重（yolov10n/s、yolov8s、rtdetr-l）；AGPL-3.0，仅课程研究使用"],
    ], "表2-1 实验环境与主要依赖", [3.4, 10.8], font_size=8.4, align_center=False)

    h2("2.2 数据集来源与划分")
    rc.body("数据来自 Hugging Face 公开合成数据集 adR6x/pest_detection_dataset（MIT 许可，commit 50011917）[9]，全量包含 2,080 个任务、"
            "52,000 帧、79,525 个标注框、70 张厨房背景，类别为 mouse（小鼠）、rat（大鼠）、cockroach（蟑螂）。受本地磁盘与下载条件限制，"
            "M1 按划分分层抽样了 1,875 帧（每划分 625 帧）进行本地实验。M2 对本地帧做 MD5 精确去重并建立 YOLO 格式数据集，"
            "按采集会话（厨房哈希目录）划分为训练 359 帧、验证 364 帧、测试 336 帧，跨划分 MD5 冲突组为 0，从根源上避免同一场景相邻帧"
            "跨划分泄漏。划分与类别分布见表2-2。")
    rc.add_table(["划分", "图像/帧", "框/个", "蟑螂框", "小鼠框", "大鼠框", "空帧"], [
        ["训练", "359", "786", "447", "191", "148", "3"],
        ["验证", "364", "862", "399", "212", "251", "4"],
        ["测试", "336", "783", "379", "251", "153", "5"],
        ["合计", "1,059", "2,431", "1,225", "654", "552", "12"],
    ], "表2-2 数据集划分与类别分布（清洗后）", [1.8, 1.8, 1.7, 1.9, 1.9, 1.9, 1.6], font_size=8.6)

    h2("2.3 数据字典与探索性分析")
    rc.body("数据以 COCO 标注 JSON 与 YOLO 标签两种形式使用，主要字段的含义见表2-3（详细数据字典见 M1 交付物 data_dictionary.csv）。")
    rc.add_table(["字段/文件", "类型", "含义", "取值范围/示例"], [
        ["images.id", "int", "图像唯一编号", "1—52,000 内"],
        ["images.file_name", "str", "图像相对路径", "{job_id}/frame_XXXX.png"],
        ["images.width / height", "int", "图像宽、高（像素）", "640 / 480（全部一致）"],
        ["annotations.category_id", "int", "类别编号", "1 小鼠、2 大鼠、3 蟑螂"],
        ["annotations.bbox", "list[4]", "边界框 [x, y, w, h]（像素）", "w: 20—98；h: 20—96"],
        ["annotations.area", "float", "框面积 w×h", "400—9,216"],
        ["annotations.iscrowd", "int", "是否群体标注", "全部为 0"],
        ["labels/{split}/*.txt", "txt", "YOLO 标签：class cx cy bw bh（归一化）", "每行一个框"],
        ["dataset_clean.yaml", "yaml", "数据路径、划分与类别名", "path/train/val/test/names"],
    ], "表2-3 数据字典（主要字段，摘自 M1）", [3.5, 1.5, 4.8, 4.2], font_size=8.0, align_center=False)
    rc.body("图2-1 给出清洗后三个划分的类别分布与空帧数量；图2-2 给出测试集 4 个不同采集会话的样本示例；图2-3 给出全部 2,431 个"
            "标注框的宽度分布与 COCO 尺寸分级占比。")
    rc.add_figure(FIG / "fig2-1_class_split.png", "图2-1 类别分布与数据划分", 11.0)
    rc.body("图2-1 表明：训练集类别不均衡最明显（蟑螂 447 框、小鼠 191 框、大鼠 148 框，蟑螂:大鼠≈3.02:1）；测试集为 379/251/153；"
            "空帧在三个划分中分别只有 3、4、5 帧，负样本极少。这为大鼠召回低、大鼠→小鼠混淆与空帧误检提供了数据侧解释。")
    rc.add_figure(FIG / "fig2-2_samples.png", "图2-2 测试集样本示例（GT 框）", 14.0)
    rc.body("图2-2 表明：厨房背景复杂，目标在图中很小且可多目标同框、相互遮挡，标注框需放大后才易辨认；这决定了任务重点在"
            "小目标与严格定位，而非仅仅“是否检出”。")
    rc.add_figure(FIG / "fig2-3_box_size.png", "图2-3 标注框宽度分布与 COCO 尺寸分级占比", 14.0)
    rc.body("图2-3 表明：2,431 个标注框中 56.4% 面积小于 32² 像素（COCO 小目标），43.6% 为中等目标，无大目标；蟑螂框宽度中位数"
            "24 px、100% 属小目标，小鼠 37 px（17.9% 小目标），大鼠 42 px（5.1% 小目标）。小目标对 IoU 阈值非常敏感，这解释了"
            "mAP@0.5 接近饱和而 mAP@0.5:0.95 仍只有 72% 左右，也说明提高输入分辨率（800 训练或 768 推理）有潜在收益。")

    h2("2.4 数据清洗")
    rc.body("数据清洗的核心是去除完全重复帧。相邻帧采样间隔小，同一静止场景会产生多张内容完全相同的图像（M1 抽样中 43.5% 的帧"
            "MD5 完全重复），若不去重，重复帧会跨越训练/验证/测试造成信息泄漏并虚高指标。M2 采用 MD5 精确去重（仅删除哈希完全"
            "相同的冗余帧，不删除模糊图，模糊阈值仅作质量标记），同时检查框的最小边长（4 px）与长宽比（≤10），未发现无效框与"
            "重复框。清洗统计见表2-4 与图2-4。")
    rc.add_table(["划分", "清洗前帧", "删除重复", "清洗后帧", "框数（前→后）", "空帧（前→后）"], [
        ["训练", "625", "266", "359", "1,000→786", "125→3"],
        ["验证", "625", "261", "364", "1,075→862", "125→4"],
        ["测试", "625", "289", "336", "975→783", "150→5"],
        ["合计", "1,875", "816（43.52%）", "1,059", "3,050→2,431", "400（21.33%）→12（1.13%）"],
    ], "表2-4 数据清洗统计（MD5 精确去重）", [1.4, 1.6, 2.0, 1.5, 2.3, 2.6], font_size=8.2)
    rc.add_figure(FIG / "fig2-4_cleaning.png", "图2-4 数据清洗前后对比", 14.0)
    rc.body("图2-4 表明：清洗删除 816 帧（43.52%）重复图像及其携带的 619 个标注框，空帧占比由 21.33% 降到 1.13%。去重保证了"
            "三个划分来自不同采集会话、无跨划分泄漏，但也使训练空帧只剩 3 帧，成为背景误检问题的数据侧根源之一。")

    h2("2.5 预处理与数据增强")
    rc.body("目标检测的“特征工程”主要体现在输入预处理与训练数据增强。所有模型使用同一预处理与增强契约（M2 确定，M3—M5 沿用）："
            "训练分支做 Mosaic、MixUp、HSV 颜色抖动、平移、缩放、透视与水平翻转，最后 10 个 epoch 关闭 Mosaic；验证/测试分支只做"
            "letterbox 缩放与归一化，不做增强、不做 TTA。参数见表2-5。")
    rc.add_table(["增强/预处理项", "取值", "作用与说明"], [
        ["输入尺寸", "640×640（C2-T2 训练为 800；推理扫描另测 768/800/960）", "letterbox 等比缩放，短边对齐，填充值 114；RGB/255 归一化"],
        ["hsv_h / hsv_s / hsv_v", "0.015 / 0.5 / 0.35", "颜色扰动，提升光照与色温鲁棒性"],
        ["translate / scale / perspective", "0.1 / 0.5 / 0.0005", "平移、缩放与透视，模拟不同拍摄距离与视角"],
        ["flipud / fliplr", "0.0 / 0.5", "不做垂直翻转（厨房上下方向有语义），水平翻转概率 0.5"],
        ["mosaic / close_mosaic", "1.0 / 10", "四图拼接丰富小目标背景；最后 10 epoch 关闭以稳定收敛"],
        ["mixup", "0.1", "样本混合正则化（M5 O2 实验曾尝试 0.2，后改为高分辨率日程）"],
        ["copy_paste / degrees / shear", "0.0 / 0.0 / 0.0", "数据为纯检测框无分割掩码，不启用 copy_paste；不做旋转与剪切"],
    ], "表2-5 训练数据增强与预处理参数", [3.6, 4.4, 6.2], font_size=7.9, align_center=False)


def ch3():
    h1("3 特征工程与模型设计", page_break=True)
    h2("3.1 图像预处理与数据增强（特征工程）")
    rc.body("本任务输入为图像而非表格数据，因此特征工程体现为输入表示与数据增强设计：letterbox 保留 4:3 原始长宽比并用 114 填充；"
            "归一化采用 RGB/255，不做额外均值方差标准化；Mosaic 与 MixUp 增加小目标出现的上下文多样性，HSV 与几何变换提升对"
            "光照、拍摄距离的鲁棒性。数据探索表明 56.4% 标注框为小目标、蟑螂 100% 为小目标，因此在调参阶段专门验证了输入分辨率"
            "（640→800 训练、640→960 推理）对小目标定位的影响（见第4章）。")

    h2("3.2 基线模型：YOLOv10n")
    rc.body("基线选用 YOLOv10n [2]（参数量 2.74 M），与 M2 保持一致。YOLOv10 的核心是一致双重标签分配：训练时同时使用一对多"
            "（one-to-many）与一对一（one-to-one）头，一对一头的预测经 Hungarian 匹配后可直接作为最终输出，推理阶段无需 NMS，"
            "有利于降低后处理延迟。M2 基线使用 SGD（lr0=0.01、momentum=0.937、weight_decay=0.0005）、batch=16、imgsz=640、"
            "60 epoch、AMP 混合精度、seed=42 与 deterministic=True，在验证集 mAP@0.5:0.95 最高处取 best.pt 并在去重测试集上评估。")

    h2("3.3 候选模型：YOLOv10s、YOLOv8s 与 RT-DETR-L")
    rc.body("三种候选模型分别代表三条技术路线（表3-1）：C1 YOLOv10s 是基线同族放大（参数量约 8.07 M），用于回答“容量是否是瓶颈”；"
            "C2 YOLOv8s 是上一代成熟 CNN 检测器（11.14 M），保留 NMS，作为跨代强对照；C3 RT-DETR-L 是 Transformer 集合预测检测器"
            "（32.81 M），以 HGNetv2 为骨干、AIFI 做多尺度特征交互、可学习 query 集合预测，无需 NMS，作为跨范式探索 [4]。")
    rc.add_table(["模型", "参数量/M", "骨干", "颈部/头部", "NMS", "主要损失"], [
        ["YOLOv10n（B0）", "2.738", "CSP/CIB", "PAN + v10Detect", "否", "box+cls+DFL"],
        ["YOLOv10s（C1）", "8.069", "CSP/CIB", "PAN + v10Detect", "否", "box+cls+DFL"],
        ["YOLOv8s（C2）", "11.137", "CSPDarknet/C2f", "PAN + 解耦头", "是", "box+cls+DFL"],
        ["RT-DETR-L（C3）", "32.812", "HGNetv2", "AIFI + Transformer 解码器", "否", "GIoU+cls+L1"],
    ], "表3-1 三种候选模型与基线结构对比", [2.8, 1.6, 2.6, 3.8, 1.2, 2.2], font_size=8.2)

    h2("3.4 训练策略与超参数配置")
    rc.body("为保证公平性，所有模型使用同一数据划分、同一增强、同一输入（默认 640）、同一随机种子 42 与同一评估口径；模型间"
            "唯一不能完全统一的变量是显存约束下的 batch、AMP 与优化器配方：C1/C2 采用 batch=16、SGD、AMP 开启；C3 在 8 GB 显存上"
            "只能 batch=4、AMP 关闭，并采用 RT-DETR 官方配方 AdamW、lr0=1e-4。M3 初始训练统一为 20 epoch；M4 调参时每次只改变"
            "一个因子（轮数、学习率调度、学习率、输入分辨率），其余继承初始配置。初始配置见表3-2。")
    rc.add_table(["模型（初始配置）", "batch", "epoch", "优化器", "lr0 / lrf", "weight_decay", "AMP", "imgsz"], [
        ["C1 YOLOv10s", "16", "20", "SGD", "0.01 / 0.01", "0.0005", "是", "640"],
        ["C2 YOLOv8s", "16", "20", "SGD", "0.01 / 0.01", "0.0005", "是", "640"],
        ["C3 RT-DETR-L", "4", "20", "AdamW", "1e-4 / 0.01", "0.0001", "否", "640"],
    ], "表3-2 候选模型初始训练超参数（M3）", [2.8, 1.2, 1.2, 1.7, 2.0, 1.9, 1.2, 1.4], font_size=8.2)
    rc.note("注：warmup=3 epoch、momentum（C1/C2）=0.937、momentum（C3）=0.9、workers=4/2、cache=disk、close_mosaic=10；"
            "M4 调参实验的 patience 设为等于 epoch 数以避免早停截断退火日程。")

    h2("3.5 评价指标")
    rc.body("本任务为三类别目标检测，输出为“框的位置 + 类别 + 置信度”，因此不使用分类准确率，而采用 COCO 风格指标 [6]："
            "mAP@0.5（IoU=0.5 时三类 AP 平均）、mAP@0.5:0.95（IoU=0.50:0.05:0.95 十个阈值上 AP 平均，101 点插值）为主指标；"
            "精确率 P、召回率 R、F1 取各类别 F1 最大工作点后平均；分类别 AP 用于观察类别不均衡；FPS（batch=1、640 输入、含预处理"
            "与后处理）与参数量、训练时间、显存峰值用于衡量代价。指标定义与选择理由见表3-3。")
    rc.add_table(["指标", "定义/口径", "选择理由"], [
        ["mAP@0.5", "IoU=0.5 时三类 AP 平均，COCO 101 点插值", "衡量宽松定位下的检出能力，便于与文献对比"],
        ["mAP@0.5:0.95", "IoU=0.50:0.05:0.95 的 AP 平均", "主排序指标；反映小目标与严格定位精度，避免 mAP@0.5 饱和掩盖差异"],
        ["P / R / F1", "各类 F1 最大工作点处的 P、R 后平均", "观察误检/漏检偏向；与 mAP 的全曲线排序互补"],
        ["分类别 AP", "蟑螂/小鼠/大鼠的 AP@0.5 与 AP@0.5:0.95", "暴露类别不均衡与大鼠召回问题"],
        ["FPS / 训练代价", "batch=1 端到端 FPS；训练时间/显存/参数量", "评价部署可行性与实验代价；FPS 受硬件状态影响只作量级参考"],
    ], "表3-3 评价指标定义与选择理由", [2.5, 5.7, 6.0], font_size=8.0, align_center=False)


def ch4():
    h1("4 实验结果与分析", page_break=True)
    h2("4.1 基线结果")
    rc.body("M2 复现的 YOLOv10n 基线在去重测试集（336 帧、783 框）上取得 mAP@0.5=97.86%、mAP@0.5:0.95=67.84%、P=99.14%、R=94.74%、"
            "F1=96.89%，训练 60 epoch、最佳 epoch 为 40、训练耗时 5.10 min、参数量 2.74 M；在未去重的全量测试集（625 帧）上为 "
            "97.87%/68.90%。去重前后指标接近，说明清洗没有改变数据分布难度，但消除了重复帧泄漏风险。基线在严格 IoU 下仍有约 32 "
            "个百分点（97.86→67.84）的落差，主要来自小目标定位误差与少数类召回不足。基线测试结果见表4-1。")
    rc.add_table(["测试集", "P", "R", "F1", "mAP@0.5", "mAP@0.5:0.95"], [
        ["去重测试集（336 帧，主口径）", "99.14%", "94.74%", "96.89%", "97.86%", "67.84%"],
        ["未去重全量测试集（625 帧，参考）", "98.47%", "96.14%", "97.29%", "97.87%", "68.90%"],
    ], "表4-1 M2 基线（YOLOv10n，60 epoch）测试结果", [4.6, 1.8, 1.8, 1.8, 2.0, 2.4], font_size=8.4)

    h2("4.2 对比实验与初步调参")
    rc.body("M4 在相同数据划分、预处理、增强、随机种子与评估口径下完成 10 个配置的对比与单因子调参（表4-2）：包括 M2 基线 B0-M2、"
            "同预算对照 B0-20（20 epoch）、三种候选初始配置（C1-init/C2-init/C3-init）及 5 个调参配置（C1-T1、C1-T2、C2-T1、C2-T2、"
            "C3-T1）。调参因子与依据为：C1-T1 把 20 epoch 延长到 40 epoch 并开启余弦退火（M3 中 best epoch=18/20 且曲线仍上升）；"
            "C1-T2 把 lr0 0.01 加倍到 0.02（短日程加速收敛尝试）；C2-T1 把 20 epoch 延长到 40 epoch（best epoch=20/20 尚未走完退火）；"
            "C2-T2 把 imgsz 640 提高到 800、batch 16→8（56.4% 小目标，8 GB 显存所迫）；C3-T1 把 20 epoch 延长到 40 epoch"
            "（20 epoch 未收敛，官方配方 72 epoch）。")
    rows42 = [
        ["B0-M2", "YOLOv10n", "60ep/b16/640/SGD 0.01", "99.14%", "94.74%", "96.89%", "97.86%", "67.84%", "5.10", "76.1", "0.00"],
        ["B0-20", "YOLOv10n", "20ep/b16/640/SGD 0.01", "97.63%", "97.54%", "97.58%", "98.48%", "66.17%", "2.17", "92.9", "-1.67"],
        ["C1-init", "YOLOv10s", "20ep/b16/640/SGD 0.01", "98.14%", "97.03%", "97.58%", "98.98%", "68.23%", "4.89", "84.2", "+0.39"],
        ["C1-T1", "YOLOv10s", "40ep/b16/640/SGD 0.01/cos", "97.22%", "92.70%", "94.91%", "98.91%", "69.87%", "5.46", "74.1", "+2.03"],
        ["C1-T2", "YOLOv10s", "20ep/b16/640/SGD 0.02", "99.24%", "95.70%", "97.44%", "98.60%", "67.53%", "3.84", "67.2", "-0.31"],
        ["C2-init", "YOLOv8s", "20ep/b16/640/SGD 0.01", "99.21%", "98.05%", "98.63%", "99.67%", "67.85%", "4.27", "72.4", "+0.01"],
        ["C2-T1", "YOLOv8s", "40ep/b16/640/SGD 0.01", "99.08%", "98.09%", "98.58%", "99.39%", "72.32%", "6.63", "76.4", "+4.48"],
        ["C2-T2", "YOLOv8s", "20ep/b8/800/SGD 0.01", "99.90%", "99.13%", "99.52%", "99.67%", "72.20%", "4.98", "74.5", "+4.36"],
        ["C3-init", "RT-DETR-L", "20ep/b4/640/AdamW 1e-4", "58.78%", "50.35%", "54.24%", "53.55%", "28.26%", "24.07", "19.8", "-39.58"],
        ["C3-T1", "RT-DETR-L", "40ep/b4/640/AdamW 1e-4", "32.40%", "68.06%", "43.91%", "42.86%", "31.03%", "45.35", "28.0", "-36.81"],
    ]
    rc.add_table(["配置", "模型", "配置摘要", "P", "R", "F1", "mAP50", "mAP50-95", "训练/min", "FPS", "Δvs基线(pp)"], rows42,
                 "表4-2 对比实验与初步调参结果（去重测试集，同口径；按 mAP@0.5:0.95 与基线差）",
                 [1.15, 1.5, 3.1, 1.1, 1.1, 1.1, 1.15, 1.25, 1.05, 0.9, 1.0], font_size=6.9)
    rc.note("注：Δvs基线为相对 B0-M2 的 mAP@0.5:0.95 差值（百分点）；FPS 为训练结束后统一复测值（batch=1、640 输入，C2-T2 为 640 输入复测），"
            "受笔记本 GPU 状态影响只作量级参考；C3 的 batch=4、AMP 关闭为 8 GB 显存约束。")
    rc.body("从表4-2 可以读出四点。第一，预算效应：同一 YOLOv10n 从 20 epoch 增至 60 epoch，mAP@0.5:0.95 由 66.17% 升到 67.84%"
            "（+1.67 pp）而 mAP@0.5 由 98.48% 降到 97.86%，说明更长训练使工作点偏向高精度、低召回，不能把不同预算的基线差直接当作"
            "结构差异。第二，同预算下更大容量有效：20 epoch 时 C1-init（68.23%）与 C2-init（67.85%）均高于 B0-20（66.17%）。"
            "第三，调参后 C2-T1 取得全场最优（mAP@0.5:0.95=72.32%，mAP@0.5=99.39%，F1=98.58%），比 M2 基线高 4.48 pp；C1-T1 次之"
            "（69.87%），参数仅 8.07 M；C2-T2 以 20 epoch/800 输入达到 72.20%，与 C2-T1 仅差 0.12 pp（在单种子波动内），F1 最高"
            "（99.52%），但原生 800 推理 FPS 仅 53.1、换回 640 评估时 mAP@0.5:0.95 降到 67.77%，对训练分辨率高度敏感。第四，负向与"
            "异常：C1-T2（lr0=0.02）mAP@0.5:0.95 降 0.70 pp，说明短日程下加大学习率无益；C3-T1 的 mAP@0.5:0.95 虽比初始高 2.77 pp，"
            "但 mAP@0.5 降 10.69 pp、F1 降 10.33 pp、P 从 58.78% 降到 32.40%、R 从 50.35% 升到 68.06%，训练曲线前 20 个 epoch 的验证"
            " mAP@0.5 长期低于 16%、epoch 21 后才恢复、best epoch=39/40，属于高召回低精度的不稳定异常，不能视为有效优化。")
    rc.body("图4-1 给出 M2 基线、同预算对照与三种候选最优配置的 P/R/F1/mAP 对比；图4-2 给出全部 10 个配置在参数量—mAP@0.5:0.95—FPS"
            "平面上的权衡；图4-3 给出三个模型调参前后的 mAP@0.5:0.95 变化。")
    rc.add_figure(FIG / "fig4-1_metrics_bar.png", "图4-1 调参后各模型与基线评估指标对比柱状图", 14.2)
    rc.body("图4-1 表明：mAP@0.5 在候选最优配置间已接近饱和（C2-T1 99.39%、C1-T1 98.91%），真正区分模型的是 mAP@0.5:0.95"
            "（C2-T1 72.32% > C1-T1 69.87% ≫ C3-T1 31.03%）与 F1（C2-T1 98.58% > C1-T1 94.91%，后者最大 F1 点召回仅 92.70%）。")
    rc.add_figure(FIG / "fig4-2_tradeoff.png", "图4-2 参数量—mAP@0.5:0.95—FPS 权衡图（全部 10 个配置）", 13.2)
    rc.body("图4-2 表明：B0（2.74 M）位于左侧高 FPS 区，是速度锚点；C1/C2 位于 8—11 M 中间带且调参后精度明显上移；C3（32.81 M）"
            "位于最右且纵轴最低、FPS 最低。在 C1/C2 容量带内改进训练日程比继续增大参数更划算，这为 M5 选择训练策略与推理期优化"
            "提供依据。")
    rc.add_figure(FIG / "fig4-3_tuning_change.png", "图4-3 各模型调参前后 mAP@0.5:0.95 变化图", 14.2)
    rc.body("图4-3 表明：C1-T1（+1.64 pp）、C2-T1（+4.47 pp）、C2-T2（+4.35 pp）为有效调参，C1-T2（−0.70 pp）负向，C3-T1（+2.77 pp）"
            "虽然数值上升但伴随 P/F1 大幅下降的不稳定异常，需结合表4-2 的完整指标解读。")

    h2("4.3 优化实验")
    rc.body("M5 以 M4 最优配置 C2-T1 为基准，按“有依据、单因子优先、同一评估口径”的原则完成 5 组优化：训练期 O1-cos（40 epoch，"
            "线性退火→余弦退火）、O2-800-40ep（基于 C2-T2，800 输入 batch 8，20→40 epoch）；推理期 WBF-C2T1C1T1（跨模型族融合）、"
            "WBF-C2T1C2T2（跨分辨率融合）、多分辨率推理扫描（同一 C2-T1 权重 640→960）与 TTA（augment=True）。结果见表4-3。")
    rows43 = [
        ["B0-M2", "M2基线", "YOLOv10n 60ep/640/SGD 0.01", "97.86%", "67.84%", "96.89%", "76.1", "-4.48"],
        ["C2-T1", "M4参考", "YOLOv8s 40ep/640/b16/SGD 0.01 线性", "99.39%", "72.32%", "98.58%", "72.9", "0.00"],
        ["O1-cos", "训练优化", "同 C2-T1，仅 cos_lr=True（余弦退火）", "99.30%", "73.03%", "97.19%", "56.2", "+0.71"],
        ["O2-800-40ep", "训练优化", "同 C2-T2，仅 epoch 20→40（b8/800）", "99.01%", "71.86%", "99.45%", "66.3", "-0.46"],
        ["MR@768", "推理扫描", "C2-T1 权重，推理 imgsz 640→768", "99.98%", "73.03%", "99.04%", "72.9", "+0.71"],
        ["MR@800", "推理扫描", "C2-T1 权重，推理 imgsz 640→800", "99.67%", "72.52%", "99.40%", "46.6", "+0.20"],
        ["MR@960", "推理扫描", "C2-T1 权重，推理 imgsz 640→960", "99.99%", "72.28%", "99.55%", "51.8", "-0.04"],
        ["TTA-C2T1", "推理优化", "C2-T1 权重，augment=True（多尺度+翻转平均）", "99.43%", "68.46%", "98.19%", "49.9", "-3.86"],
        ["WBF-C2T1C1T1", "模型融合", "C2-T1+C1-T1（跨模型族），WBF iou_thr=0.55", "99.43%", "74.35%", "99.08%", "20.2", "+2.03"],
        ["WBF-C2T1C2T2", "模型融合", "C2-T1+C2-T2（跨分辨率），WBF iou_thr=0.55", "99.67%", "74.89%", "99.91%", "16.0", "+2.57"],
    ]
    rc.add_table(["配置", "类型", "改动/配置摘要", "mAP50", "mAP50-95", "F1", "FPS", "ΔmAP50-95 vs C2-T1(pp)"], rows43,
                 "表4-3 优化前后结果对比表（去重测试集，统一口径）",
                 [1.65, 1.15, 4.3, 1.2, 1.3, 1.2, 0.9, 1.5], font_size=7.2, align_center=False)
    rc.note("注：WBF 评估采用自实现 COCO 风格 101 点评估器，先在单模型上与 Ultralytics 官方 mAP 核对（C2-T1 99.39/72.32、C1-T1 98.91/69.87、"
            "C2-T2 99.67/72.20 均完全一致）；TTA 与推理扫描用 Ultralytics val 官方口径。FPS 在不同会话测量、受 GPU 状态影响大（同一 C2-T1 "
            "权重在不同时段测得 37—93 FPS），仅作量级与相对代价参考。")
    rc.body("表4-3 表明：训练期 O1-cos 是唯一有明确正收益的单因子训练改动（+0.71 pp），但 F1 由 98.58% 降至 97.19%（召回工作点"
            "从 98.09% 降至 96.94%）；O2-800-40ep 相对父配置 C2-T2（72.20%）为 −0.34 pp、相对 C2-T1 为 −0.46 pp，验证集最优（0.747）"
            "高于 C2-T2（0.738）而测试集未提升，属基本持平/略负。推理期两组 WBF 融合分别提升 2.03 与 2.57 pp，其中跨分辨率融合 "
            "WBF-C2T1C2T2 达到 74.89% mAP@0.5:0.95、99.67% mAP@0.5、99.91% F1，为全部配置最优，但两模型串行推理使 FPS 降至约 16；"
            "多分辨率 768 以不重训方式获得 +0.71 pp（FPS 72.9）；TTA 使 mAP@0.5:0.95 降至 68.46%（−3.86 pp）且更慢，被判为负向优化。")
    rc.body("图4-4 汇总各优化相对 C2-T1 的 mAP@0.5:0.95 变化，图4-5 给出多分辨率推理扫描，图4-8 给出优化前后指标与 FPS 代价。")
    rc.add_figure(FIG / "fig4-4_opt_delta.png", "图4-4 优化前后 mAP@0.5:0.95 相对变化图（相对 M4 最优 C2-T1）", 11.6)
    rc.add_figure(FIG / "fig4-5_multires.png", "图4-5 高分辨率推理扫描图（同一 C2-T1 权重，不重新训练）", 10.8)
    rc.add_figure(FIG / "fig4-8_opt_metrics_bar.png", "图4-8 优化前后评估指标对比柱状图（左：指标；右：FPS 代价）", 14.2)
    rc.body("图4-4、图4-5 与图4-8 表明：WBF 跨分辨率融合以约 4—5 倍的推理代价换取 2.57 pp 的严格定位提升；O1-cos 与 768 推理以"
            "很小代价获得约 0.7 pp 提升；TTA 负向，O2 与 960 基本持平。精度—速度权衡要求在部署场景中按需取舍。")

    h2("4.4 失败归因分析")
    rc.body("为解释各配置的残余错误，M5 对 12 个模型/方案在 conf=0.25、同类贪心匹配 IoU=0.5 下做逐框匹配与错误归类（与 M2 失败分析"
            "同口径），主要统计见表4-4，错误类型构成见图4-6，分类别 AP 见图4-7。")
    rows44 = [
        ["B0-M2", "761", "39", "22", "93.5%", "97.1%", "102", "大鼠背景误检 20；鼠类类别混淆 15；空帧误检 1/5"],
        ["C2-T1", "774", "41", "9", "94.9%", "98.9%", "59", "大鼠背景误检 31；大鼠→小鼠混淆漏检 6；小鼠混淆 6"],
        ["C2-T2", "777", "7", "6", "99.2%", "99.2%", "57", "蟑螂类别混淆/漏检；松定位 TP 57"],
        ["O1-cos", "769", "26", "14", "96.7%", "98.2%", "49", "大鼠→小鼠混淆 13+19；松定位 TP 较 C2-T1 少 10"],
        ["O2-800-40ep", "778", "3", "5", "99.6%", "99.4%", "68", "误检最少，但松定位 TP 最多（68）"],
        ["WBF-C2T1C1T1", "775", "39", "8", "95.2%", "98.9%", "49", "鼠类类别混淆 24+6；背景误检 12"],
        ["WBF-C2T1C2T2", "779", "7", "4", "99.1%", "99.5%", "48", "FP 7、FN 4、松定位 TP 48：错误最少"],
        ["C3-init", "769", "11569", "14", "6.2%", "98.2%", "333", "重复框 11,418 个；定位偏差 105；召回虚高"],
        ["C3-T1", "771", "9969", "12", "7.2%", "98.5%", "82", "重复框 9,948 个；恢复后仍有大量重复框"],
    ]
    rc.add_table(["配置", "TP", "FP", "FN", "P@0.25", "R@0.25", "松定位TP", "主要错误类型与归因（conf=0.25，匹配 IoU=0.5）"], rows44,
                 "表4-4 典型配置测试集错误统计摘要", [1.5, 0.7, 0.9, 0.7, 1.0, 1.0, 1.1, 7.5], font_size=6.9, align_center=False)
    rc.note("注：TP/FP/FN 与错误归类为 conf=0.25 工作点统计，AP 为 conf=0.001 完整评估口径，两者数值不可混用；“松定位TP”指 IoU∈[0.5,0.75) 的真正例。")
    rc.add_figure(FIG / "fig4-6_error_types.png", "图4-6 各模型错误类型构成堆叠柱状图", 14.2)
    rc.add_figure(FIG / "fig4-7_per_class_ap.png", "图4-7 各配置分类别 AP@0.5:0.95 对比图", 14.2)
    rc.body("表4-4、图4-6 与图4-7 给出失败归因的证据：① 数据问题——训练集大鼠仅 148 框（蟑螂 447 框），大鼠和小鼠尺寸接近"
            "（中位宽度 42 vs 37 px），造成大鼠→小鼠类别混淆（C2-T1 的 9 个漏检中有 6 个；C1-T1 有 19 个大鼠类别混淆漏检）与小鼠误检；"
            "训练空帧仅 3 帧，基线 B0-M2 在 5 帧空测试图上出现 1 个 conf=0.439 的大鼠背景误检。② 预处理与特征工程——56.4% 标注框为小目标、"
            "蟑螂 100% 为小目标，640 输入下小目标像素少；C2-T2 提高到 800 后误检仅 7 个、FP 最少，但大鼠类松定位仍多；推理 768 使"
            "C2-T1 提升 0.71 pp，说明分辨率与细节是影响因素之一。③ 模型与超参数——RT-DETR-L 在 20/40 epoch 线性日程下训练不稳定（前期"
            "退化、后期恢复）且对同一目标输出大量重叠 query 框，NMS(IoU=0.6) 未完全抑制，导致 C3-T1 有 9,948 个重复框、P 仅 32.40%；"
            "C1-T2 因学习率加倍负向。④ 评估设计——mAP@0.5 已饱和，严格定位的差异要看 mAP@0.5:0.95；最大 F1 工作点与全曲线 AP 含义不同"
            "（C1-T1 即为例）；C3 的 R@0.25 高达 98.5% 是由大量低精度重复框堆出的“虚高召回”。⑤ 运行环境——8 GB 显存限制了 C3 的 "
            "batch=4、C2-T2 的 batch=8；FPS 跨时段在 37—93 之间波动，说明环境因素会造成测量噪声。基于以上证据：WBF 融合把松定位 TP 从"
            " 59 降到 48、FP 降到 7、FN 降到 4，是 mAP@0.5:0.95 提升 2.57 pp 的直接来源。")

    # ---------- 4.5 英文章节 + 中文对照 ----------
    h2("4.5 英文章节：Experimental Results and Optimization Analysis（附中文对照）")
    rc.body("本节为与中文 4.1—4.4 节对应的英文写作章节（约 1,100 词），图表编号与中文报告一致（Figure 4-1~4-8、Table 4-2~4-4）；"
            "后附中文对照。")
    h3("4.5.1 Experimental Results and Optimization Analysis")
    for h, paras in CE.EN_SECTION:
        rc.heading(h, 4, font="宋体")
        for para in paras:
            rc.body(para)
    h3("4.5.2 中文对照：实验结果与优化分析")
    for h, paras in CE.ZH_TRANSLATION:
        rc.heading(h, 4, font="宋体")
        for para in paras:
            rc.body(para)


def ch5():
    h1("5 可视化分析", page_break=True)
    h2("5.1 检测结果可视化")
    rc.body("为直观展示模型在厨房场景中的检测效果，图5-1 给出最优融合模型 WBF-C2T1C2T2 在 4 幅测试图像上的检测结果（绿色细框为"
            "真实标签 GT 并标注类别，彩色粗框为预测框并标注类别与置信度；4 幅图均为 TP=GT、FP=0、FN=0）。")
    rc.add_figure(FIG / "fig5-1_detection_examples.png", "图5-1 检测结果示例（WBF-C2T1C2T2，全部为 TP）", 14.0)
    rc.body("图5-1 表明：在目标较清晰的帧上，融合模型能同时正确检出蟑螂、小鼠与大鼠（置信度 0.81—0.88），预测框与 GT 贴合，未在"
            "橱柜、电器、地板等背景上产生误检；4 幅图来自 4 个不同采集会话，说明模型对不同厨房布局有一定泛化能力。由于目标是"
            "几十像素的小框，该图也直观反映了“小目标检测”的难度与标注框的尺度。")

    h2("5.2 失败案例可视化")
    rc.body("图5-2 为典型失败案例“大鼠被误判为小鼠”（507fe663/frame_0070.png）：C2-T1 输出一个与 GT 大鼠 IoU=0.917 的“小鼠”框"
            "（conf=0.576）且漏检大鼠；800 输入的 C2-T2 在该帧两类均判对；WBF-C2T1C2T2 检出了大鼠但仍残留低置信小鼠框（0.29）。"
            "图5-3 为 RT-DETR-L（C3-T1）在 7bcf6f16/frame_0150.png 上的重复框爆炸（41 个重复框，C2-T1 在该帧无错误）。图5-4 为"
            "大鼠低 IoU 定位（fb9a38cd/frame_0220.png）：C2-T1 两只大鼠 IoU 仅 0.701/0.712，WBF-C2T1C2T2 改善为 0.726 与 >0.75。")
    rc.add_figure(FIG / "fig5-2_case_class_confusion.png", "图5-2 失败案例：大鼠被误判为小鼠（类别混淆）", 13.8)
    rc.body("图5-2 表明：两类鼠在 640 输入下仅约 29—44 px，外观相近且大鼠训练框少（148 个），C2-T1 倾向用样本更多的小鼠类别解释"
            "大鼠框；C2-T2 判对说明输入分辨率/细节损失是重要因素（初步观察）。该案例对应全测试集 C2-T1 的 6/9 个大鼠漏检为类别混淆。")
    rc.add_figure(FIG / "fig5-3_case_c3_duplicates.png", "图5-3 失败案例：C3-T1（RT-DETR-L）重复框爆炸", 13.8)
    rc.body("图5-3 表明：C3-T1 能检出全部 3 个目标却对同一目标输出大量高度重叠的同类框（如 conf=0.56/0.557/0.539/0.499…），"
            "NMS 无法完全抑制；全测试集 9,969 个 FP 中 9,948 个为重复框，直接导致 P=32.40%、mAP@0.5 仅 42.86%。结合其训练前期"
            "退化后期恢复的轨迹，这是模型训练不稳定与后处理去重不足共同造成的失败（初步观察）。")
    rc.add_figure(FIG / "fig5-4_case_low_iou.png", "图5-4 失败案例与优化对照：大鼠低 IoU 定位及 WBF 改善", 13.8)
    rc.body("图5-4 表明：C2-T1 的两只大鼠都是 TP 但 IoU 未到 0.75（0.701、0.712），这正是 mAP@0.5 近 100% 而 mAP@0.5:0.95 只有"
            " 72.32% 的微观来源；跨分辨率融合对重叠框加权平均，使 IoU 提升到 0.726 与 >0.75，全测试集松定位 TP 从 59 降到 48，"
            "对应 mAP@0.5:0.95 +2.57 pp。")

    h2("5.3 可视化结论")
    rc.body("可视化分析从定性角度验证并补充了定量结论，汇总见表5-1：成功案例说明方法在清晰、尺度适中的目标上可靠；失败案例揭示"
            "了类别混淆、重复框与严格 IoU 定位三类主要问题，并说明融合有效性的来源；这些图表将用于第16周答辩的“可视化结果”页。")
    rc.add_table(["图号", "观察内容", "结论与对结论的支撑"], [
        ["图5-1", "4 幅不同会话测试帧，WBF-C2T1C2T2 全部 TP、无 FP/FN，置信度 0.81—0.88", "方法在厨房场景可行；与失败案例形成对照"],
        ["图5-2", "C2-T1 大鼠→小鼠（FP 小鼠 0.576、FN 大鼠）；C2-T2 判对；WBF 残留 0.29 小鼠框", "类别混淆与尺度/样本不均衡有关；支持补大鼠样本与高分辨率路线"],
        ["图5-3", "C3-T1 单帧 41 个重复框；全测试集 9,948/9,969 FP 为重复框", "RT-DETR 训练不稳定 + 后处理去重不足；解释其低 P 与低 mAP@0.5"],
        ["图5-4", "C2-T1 大鼠 IoU 0.701/0.712 → WBF 0.726/>0.75；松定位 TP 59→48", "解释 mAP@0.5 饱和而 mAP@0.5:0.95 区分度大；支持 WBF 融合优化"],
    ], "表5-1 可视化分析结论汇总", [1.3, 5.9, 7.0], font_size=7.8, align_center=False)


def ch6():
    h1("6 问题与改进", page_break=True)
    h2("6.1 遇到的问题与处理")
    rc.body("项目执行中遇到的主要问题、影响与处理见表6-1。")
    rc.add_table(["编号", "问题/现象", "影响", "处理"], [
        ["P1", "相邻帧 43.52% 为 MD5 完全重复（1,875 帧中 816 帧）", "会造成跨划分泄漏、指标虚高", "M2 以 MD5 精确去重并固定划分，跨划分冲突组为 0"],
        ["P2", "去重后训练空帧仅 3 帧、大鼠训练框仅 148 个", "背景误检与类别混淆/大鼠召回低", "在失败归因中量化；改进方向为补独立空背景与大鼠样本/类别重采样"],
        ["P3", "RT-DETR-L 在 8 GB 显存上只能 batch=4、AMP 关；40 epoch 出现前期退化后期恢复", "C3 结果不可与 YOLO 公平排名；重复框 9,948 个", "如实标注差异；将 C3 列为探索性候选，不据此否定结构；建议恢复官方长日程与稳定性设置"],
        ["P4", "自实现 COCO 评估器最初用线性插值，mAP@0.5:0.95 比官方高 2—3.6 pp", "融合结果评估口径可能不一致", "对照 Ultralytics ap_per_class/compute_ap 源码改为阶跃式 101 点包络；单模型预测改用官方 val(save_txt) 后偏差 0.00 pp"],
        ["P5", "336 张图一次性 model.predict 导致 8 GB 显存 OOM（申请 2.31 GiB 失败）", "推理脚本中断", "m5_common.predict_records 改为 8 张一块分块推理并 empty_cache"],
        ["P6", "FPS 跨时段波动大（同一 C2-T1 权重测得 37—93 FPS）", "不同会话 FPS 不能严格横比", "同会话内比较；报告中注明只作量级参考；训练期/推理期分别取同会话值"],
        ["P7", "单种子、测试集仅 336 帧（5 帧空帧）", "小数级差异（<0.5 pp）可能来自随机性；空帧统计不稳健", "结论只对较大差异下判断；小差异标“初步观察”；多种子列入后续计划"],
        ["P8", "Windows DataLoader spawn 报错、早停可能截断退火日程", "程序挂起或日程不完整", "main guard+freeze_support；调参实验 patience=epochs 不早停"],
    ], "表6-1 项目遇到的问题、影响与处理", [0.7, 4.5, 3.4, 5.4], font_size=7.3, align_center=False)

    h2("6.2 失败归因与改进方向")
    rc.body("结合第4.4节与第5.2节的失败归因，未来改进方向归纳为表6-2。")
    rc.add_table(["失败模式", "归因维度", "证据", "改进方向"], [
        ["严格 IoU 定位偏松（松定位 TP 多）", "数据/预处理、模型", "C2-T1 松定位 TP 59、WBF 48；56.4% 小目标、蟑螂 100% 小目标；mAP@0.5 饱和而 mAP@0.5:0.95 仅 72—75%", "提高训练/推理分辨率；在小目标上尝试更高分辨率特征或切块推理；关注高 IoU 损失"],
        ["大鼠→小鼠类别混淆；大鼠漏检", "数据问题", "训练框 447:191:148；两类中位宽度 42 vs 37 px；C2-T1 6/9 FN 为大鼠类别混淆", "补大鼠样本或类别均衡重采样；对比学习/特征增强；按类报告 AP 与混淆矩阵"],
        ["空帧/背景误检", "数据问题、评估设计", "训练空帧 3、测试空帧 5；B0-M2 空帧误检 1/5；C2-T1 大鼠背景误检 31", "补独立空背景与难负样本；单列空帧 FP；测试集扩充"],
        ["RT-DETR 重复框爆炸/训练不稳定", "模型与超参数、评估设计", "C3-T1 FP 9,969（重复框 9,948）；前 20 epoch 退化后恢复", "恢复官方 72+ epoch 与稳定 warmup/LR 配方；检查 NMS/解码阈值；多种子"],
        ["优化无效或负向（O2 持平、TTA −3.86 pp）", "模型与超参数", "O2 71.86% vs C2-T1 72.32%；TTA 68.46%", "只保留实测有效的优化；将负向结果写入报告；进一步分析 TTA 框平均对严格 IoU 的影响"],
        ["FPS 波动与单种子/小测试集", "运行环境、评估设计", "FPS 37—93；336 帧测试集、5 空帧、单种子", "固定 GPU 状态与热机流程复测；多种子均值±标准差；扩充测试集"],
    ], "表6-2 失败归因与改进方向", [2.9, 1.9, 4.9, 4.5], font_size=7.2, align_center=False)

    h2("6.3 研究局限")
    rc.body("本研究存在四方面局限：其一，受本地磁盘与下载条件限制，只使用 1,875 帧本地样本（清洗后 1,059 帧；训练 359 帧），"
            "未使用全量 52,000 帧，数据规模尤其是大鼠与空背景样本偏少；其二，全部结果来自单一种子，验证集 mAP 在不同 epoch 间波动较大"
            "（C2-T1 在 epoch 22 达峰 0.751 后回落），小数级差异的统计显著性不足；其三，测试集只有 336 帧（5 帧空帧），空帧误检率与"
            "分类别 AP 的置信区间较宽；其四，8 GB 显存的硬件约束使 RT-DETR 的 batch/AMP 与 YOLO 不同，其低分不能完全归因于结构，"
            "且 FPS 跨时段波动影响速度结论的精确性。")


def ch7():
    h1("7 结论", page_break=True)
    h2("7.1 主要结论")
    rc.body("本文围绕厨房场景蟑螂、小鼠、大鼠三类小目标检测，完成了从数据清洗、基线复现、模型设计、对比调参、优化与失败归因到"
            "可视化与英文写作的完整实践。主要结论见表7-1：去重清洗（删 43.52% 重复帧）与固定划分保证了评估公平；在统一口径下，"
            "YOLOv8s 40 epoch（C2-T1）以 99.39% mAP@0.5、72.32% mAP@0.5:0.95 成为最优单模型，比 M2 基线（67.84%）提高 4.48 pp；"
            "YOLOv10s 余弦退火（C1-T1，69.87%）参数更省；800 输入的 C2-T2（72.20%）以一半 epoch 基本追平；RT-DETR-L 在该小数据上"
            "训练不稳定、重复框严重；优化中跨分辨率 WBF 融合（WBF-C2T1C2T2）达到 74.89% mAP@0.5:0.95（+2.57 pp）为最优，但 FPS 降至"
            "约 16；余弦退火与 768 推理各提升约 0.71 pp；TTA 负向（−3.86 pp）。失败归因显示剩余错误集中在严格 IoU 松定位、大鼠→小鼠"
            "类别混淆、大鼠背景误检与 C3 重复框，均与数据不均衡、小目标尺度、模型训练稳定性及评估口径有关。")
    rc.add_table(["维度", "结论与证据"], [
        ["数据", "1,875→1,059 帧（去重 43.52%）；359/364/336 划分；2,431 框；56.4% 小目标；蟑螂 100% 小目标；训练类别比 3.02:1；空帧训练 3/测试 5"],
        ["基线与对比", "B0-M2 97.86/67.84；C2-T1 99.39/72.32（+4.48 pp，最优单模型）；C1-T1 98.91/69.87；C2-T2 99.67/72.20；C3-T1 42.86/31.03（异常）"],
        ["优化", "WBF-C2T1C2T2 99.67/74.89（+2.57 pp，FPS 16，最优）；WBF-C2T1C1T1 99.43/74.35（+2.03）；O1-cos 99.30/73.03（+0.71）；MR768 99.98/73.03（+0.71）；TTA 99.43/68.46（−3.86，负向）"],
        ["失败归因", "C2-T1 FP 41（大鼠背景 31）、FN 9（大鼠混淆 6）；C3-T1 重复框 9,948；松定位 TP 59→48（WBF）；空帧误检 B0 1/5；六案例可视化"],
        ["局限", "单种子；336 帧测试集/5 空帧；8 GB 显存约束；FPS 跨时段 37—93 波动；仅使用本地 1,875 帧样本"],
    ], "表7-1 主要结论与证据汇总", [1.8, 12.4], font_size=7.9, align_center=False)
    h2("7.2 局限与展望")
    rc.body("后续工作可从四方面改进：其一，补独立空背景、大鼠与难负样本，或采用类别均衡采样，扩充测试集并采用多种子重复实验报告"
            "均值与标准差；其二，为 RT-DETR 恢复官方更长的训练日程与更稳定的学习率/warmup 配方并改进后处理去重，检验 Transformer "
            "路线的真实潜力；其三，进一步优化严格 IoU 定位（更高分辨率、小目标专用特征/损失、SAHI 类切块推理）与 WBF 的类别权重"
            "校准；其四，面向部署开展推理加速与稳定 FPS 评测。通过本项目对目标检测全流程的实践，为后续课程设计、竞赛与毕业设计打下基础。")


def refs_and_experience():
    rc.heading("参考文献", 1, page_break=True, font="宋体")
    refs = [
        "[1] 赵卫东. 深度学习及其应用[M]. 北京: 人民邮电出版社, 2026.",
        "[2] WANG A, CHEN H, LIU L, et al. YOLOv10: real-time end-to-end object detection[C]//Advances in Neural Information Processing Systems 37 (NeurIPS 2024). 2024: 107984-108011. DOI: 10.52202/079017-3429.",
        "[3] JOCHER G, CHAURASIA A, QIU J. Ultralytics YOLOv8[CP/OL]. 2023. https://github.com/ultralytics/ultralytics.",
        "[4] ZHAO Y, LV W, XU S, et al. DETRs beat YOLOs on real-time object detection[C]//Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR). 2024: 16965-16974. DOI: 10.1109/CVPR52733.2024.01605.",
        "[5] WANG C Y, YEH I H, LIAO H Y M. YOLOv9: learning what you want to learn using programmable gradient information[C]//Proceedings of the European Conference on Computer Vision (ECCV). 2024. arXiv:2402.13616. https://arxiv.org/abs/2402.13616.",
        "[6] LIN T Y, MAIRE M, BELONGIE S, et al. Microsoft COCO: common objects in context[C]//Proceedings of the European Conference on Computer Vision (ECCV). 2014: 740-755. DOI: 10.1007/978-3-319-10602-1_48.",
        "[7] SOLOVYEV R, WANG W, GABRUSEVA T. Weighted boxes fusion: ensembling boxes from different object detection models[J]. Image and Vision Computing, 2021, 107: 104117. DOI: 10.1016/j.imavis.2021.104117.",
        "[8] ULTRAINTICS. Ultralytics documentation (version 8.4.234)[CP/OL]. 2026. https://docs.ultralytics.com.",
        "[9] adR6x. Pest detection dataset (synthetic, COCO format)[DS/OL]. Hugging Face, 2026. https://huggingface.co/datasets/adR6x/pest_detection_dataset (commit 50011917).",
        "[10] TIAN Y, WANG S, LI E, et al. MD-YOLO: multi-scale dense YOLO for small target pest detection[J]. Computers and Electronics in Agriculture, 2023, 213: 108233. DOI: 10.1016/j.compag.2023.108233.",
    ]
    for r in refs:
        p = rc.doc.add_paragraph()
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.line_spacing = 1.4
        p.paragraph_format.space_after = Pt(3)
        run = p.add_run(r); rc.set_run_font(run, "宋体", 10.5)

    # 学习体会
    h1("学习体会", page_break=True)
    rc.body("这个项目是我第一次完整走完一个目标检测任务，从数据到模型、从评估到写作，收获最大的一点是“数据与评估口径决定结论是否可信”。"
            "在 M2 清洗时，我发现本地 1,875 帧里竟有 816 帧（43.52%）是 MD5 完全重复的连续静止帧；如果不做去重，重复场景会同时出现在"
            "训练集和测试集里，指标会虚高，所以最终用 MD5 精确去重建立了 1,059 帧的固定划分（359/364/336）。另一件让我印象很深的是小目标："
            "清洗后 2,431 个框里有 56.4% 面积小于 32² 像素，蟑螂框 100% 是小目标、宽度中位数只有 24 像素；这也让我理解了为什么各模型的 "
            "mAP@0.5 都接近 99%，但 mAP@0.5:0.95 只有 68%—75%——能“看到”目标与能把框贴合好是两回事，指标必须和任务匹配，不能只看一个"
            "好看的数字。")
    rc.body("项目里遇到的最棘手困难有两个。一是自实现 COCO 评估器时，我按“101 点线性插值”计算 AP，结果比 Ultralytics 官方高了 2—3.6 "
            "个百分点；我最初以为是自己预测不一致，反复检查后发现官方 ap_per_class/compute_ap 的实现是在 101 个 recall 阈值上取"
            "“首个达到该 recall 的检测点”的 precision 包络（阶跃式），对照源码改成同式后 AP50-95 立刻逐位一致；随后又把单模型预测改为"
            "官方 val(save_txt=True) 生成，才真正做到偏差 0.00。二是把 336 张测试图一次性交给 model.predict 时，8 GB 显存直接 OOM（尝试"
            "分配 2.31 GiB 失败），改成 8 张一块分块推理并 empty_cache 后解决。此外 FPS 在同一权重上不同时段测出 37—93 的巨大差异，让我"
            "学会在报告中说明环境噪声、只对同会话内的结果做比较。")
    rc.body("对失败和不足的反思也很具体：把 RT-DETR-L 的日程从 20 epoch 延长到 40 epoch 后，mAP@0.5:0.95 只涨了 2.77 个百分点，但 mAP@0.5 "
            "从 53.55% 跌到 42.86%，训练曲线前 20 个 epoch 长期低迷、第 39 个 epoch 才恢复，说明“延长训练”不是对任何模型都成立，RT-DETR "
            "在这个小数据集和 8 GB 显存约束下训练不稳定、还输出了 9,948 个重复框。测试时增强（TTA）原以为能改善严格定位，实测 mAP@0.5:0.95 "
            "反而从 72.32% 降到 68.46%（−3.86 个百分点）且更慢，这让我明白优化必须用实验验证而不能凭直觉。WBF 跨分辨率融合确实把 "
            "mAP@0.5:0.95 提到 74.89%（+2.57 个百分点），但 FPS 从 72.9 降到 16，精度与部署代价需要权衡。项目最大的不足是只用了一个随机种子、"
            "测试集只有 336 帧（空帧仅 5 帧）、只用了本地 1,875 帧样本，因此小数级的差异无法有把握地解读。")
    rc.body("在自主学习方面，我通过阅读 YOLOv10、RT-DETR、YOLOv9 等论文理解原理，通过查阅 Ultralytics 文档和源码弄清楚 AP 计算、"
            "letterbox 与 val 的真实行为，也用 AI 辅助检查英文语法、整理写作结构和调试报错，但所有数据、结论和代码都自己逐项运行核对。"
            "如果继续做这个项目，我打算补独立空背景与大鼠样本、做多种子重复实验报告均值与标准差、为 RT-DETR 恢复更稳定的长日程与后处理"
            "去重，并在不显著增加延迟的前提下尝试更轻量的融合方案。这个项目也让我对目标检测的完整流程有了信心，希望把它作为后续竞赛或"
            "毕业设计的起点。")


def appendices():
    rc.heading("附录", 1, page_break=True, font="宋体")

    # ================= 附录A 代码仓库、数据与复现说明 =================
    rc.heading("附录A 代码仓库、数据与复现说明", 2, font="宋体")
    rc.body("代码仓库已按里程碑整理为统一项目仓库 kitchen-pest-yolov10，包含 M1—M7 全部数据处理、训练、评估、推理融合、绘图、文档生成脚本与配置，"
            "核心函数带 docstring（输入、输出、算法说明），文件头注明运行方式。远程仓库地址：https://github.com/siyu-yuzhibo/remote-repo （main 分支，"
            "仓库名 remote-repo，含覆盖第10—16周的 11 次有意义提交，提交前已检查可访问）；运行说明另见交付材料《02_代码仓库链接及运行说明》。"
            "仓库按里程碑保持原目录结构：M1—M6 的脚本与配置归档在 milestones/m1—m6/{scripts,configs} 与 docs/ 下（M6 图表在 milestones/m6/figures/），"
            "M7 新增甘特图、最终报告、过程材料与答辩 PPT 构建脚本（m7/scripts/01_make_gantt.py、02_build_final_report.py、03_build_materials.py、04_build_ppt.py）。")
    rc.add_table(["里程碑/模块", "核心脚本（输入→输出）", "数据/权重放置路径", "结果输出路径"], [
        ["M1 EDA", "01_select_and_download.py（HF 数据集→data/raw）；02_analyze.py（raw→stats、data_dictionary）；03_figures.py；04_build_report.py", "data/raw/（本地 1,875 帧，640×480）", "data/processed/、figures/、outputs/"],
        ["M2 清洗与基线", "01_clean_build_dataset.py（raw→YOLO 数据集、cleaning_stats.json）；02_train_baseline.py（dataset_clean.yaml→best.pt、metrics.json）；03—05 绘图/分析/报告", "D:/Downloads/ml_m2_data/pest_yolo（dataset_clean.yaml）", "D:/Downloads/ml_m2_data/runs/、outputs/；M2 figures/"],
        ["M3 模型设计", "01_train_candidates.py --model-key c1/c2/c3（dataset_clean.yaml＋预训练权重→metrics.json）；02_make_figures.py；03_build_report.py", "D:/Downloads/ml_m3_data/weights/{yolov10s,yolov8s,rtdetr-l}.pt", "D:/Downloads/ml_m3_data/runs/、outputs/；M3 figures/"],
        ["M4 对比实验", "01_run_experiment.py（m4_experiments.yaml→各配置 metrics.json）；02_summarize.py；03_quick_error_stats.py；04_make_figures.py；05_measure_fps.py；06_build_report.py", "同 M2 数据；M2/M3 权重与 best.pt", "D:/Downloads/ml_m4_data/runs/、outputs/；M4 figures/"],
        ["M5 优化归因", "01_run_optimization.py；01b_measure_fps_m5.py；02_evaluate_inference.py（WBF/TTA/多分辨率）；03_failure_analysis.py；04_visualize_cases.py；05_summarize.py；06_make_figures.py；07_build_report.py", "M4 best.pt；configs/m5_*.yaml", "D:/Downloads/ml_m5_data/runs/、outputs/、preds/；M5 figures/"],
        ["M6 可视化写作", "01_make_figures.py（数据/标签/预测 JSON→figures/ 17 张与 figure_manifest.csv）；content_en.py；02/03_build_report_draft.py", "M2 数据标签与 cleaning_stats；M4/M5 figures 与 preds", "M6 figures/、outputs/figure_manifest.csv、M6 报告与报告初稿"],
        ["M7 定稿答辩", "01_make_gantt.py（计划/实际→figB-1_gantt.png、gantt_data.csv）；02_build_final_report.py（17+1 图→最终报告 docx）；05_word_update_pdf.py（更新目录域→PDF）；03/04_build_materials.py、04_build_ppt.py、06_package.py", "M6 figures/、outputs/gantt_data.csv、scripts/content_en.py", "deliverables/01_最终报告/…docx|pdf、02—07 过程材料与答辩 PPT、附件1 ZIP"],
    ], "表A-1 代码仓库各里程碑脚本、数据与输出路径", [1.55, 5.0, 3.55, 4.3], font_size=6.6, align_center=False)

    rc.body("运行环境与依赖：Windows 11、Python 3.12.10、PyTorch 2.6.0+cu124、Ultralytics 8.4.234、NVIDIA RTX 4060 Laptop GPU（8 GB）；"
            "依赖文件为仓库根目录 requirements.txt。安装与一键复现顺序如下（数据需先按上表放置，路径均为 ASCII）：")
    rc.add_code([
        "pip install torch==2.6.0+cu124 torchvision==0.21.0+cu124 --index-url https://download.pytorch.org/whl/cu124",
        "pip install -r requirements.txt",
        "python milestones/m2/scripts/01_clean_build_dataset.py --raw-root data/raw --out D:/Downloads/ml_m2_data/pest_yolo",
        "python milestones/m2/scripts/02_train_baseline.py --epochs 60 --name baseline_yolov10n_s42",
        "python milestones/m3/scripts/01_train_candidates.py --model-key c1   # 同理 c2 / c3",
        "python milestones/m4/scripts/01_run_experiment.py && python milestones/m4/scripts/02_summarize.py && python milestones/m4/scripts/05_measure_fps.py",
        "python milestones/m5/scripts/01_run_optimization.py && python milestones/m5/scripts/02_evaluate_inference.py && python milestones/m5/scripts/03_failure_analysis.py",
        "python milestones/m6/scripts/01_make_figures.py && python m7/scripts/01_make_gantt.py",
        "python m7/scripts/02_build_final_report.py && python m7/scripts/05_word_update_pdf.py",
    ])
    rc.add_table(["核心函数/模块", "输入", "输出", "算法/实现说明"], [
        ["m2/01_clean_build_dataset.py：clean_and_split()", "COCO 标注 JSON、1,875 帧原图、划分配置", "YOLO 数据集（images/labels）、dataset_clean.yaml、cleaning_stats.json", "校验字段/框；按图像 MD5 精确去重；按采集会话（厨房哈希目录）划分 train/val/test 并检查跨划分 MD5 冲突为 0"],
        ["m2/02_train_baseline.py：main()", "dataset_clean.yaml、yolov10n.pt、训练参数（60 epoch/batch16/640/SGD 0.01/seed42）", "runs/…/weights/best.pt、metrics.json、训练日志", "固定随机种子与 deterministic；按验证集 mAP@0.5:0.95 取 best.pt；在去重测试集与未去重测试集分别评估"],
        ["m3/01_train_candidates.py：main()", "candidates.yaml、dataset_clean.yaml、预训练权重", "各候选 best.pt、metrics.json、训练曲线", "C1/C2 用 SGD+AMP+batch16，C3 在 8 GB 显存下用 AdamW、batch4、AMP=False；统一 20 epoch 初训"],
        ["m4/01_run_experiment.py：run_one()", "m4_experiments.yaml 中单因子配置", "metrics.json（P/R/F1/mAP、分类别 AP、耗时、显存）", "单因子调参（epoch、cos_lr、lr0、imgsz、batch）；patience=epochs 防止早停截断退火日程"],
        ["m5/02_evaluate_inference.py：evaluate_*() / run_one()", "best.pt 预测结果（官方 val save_txt=True 或 model.predict 分块推理）", "WBF/TTA/多分辨率 mAP、FPS 与预测 JSON", "自实现 COCO 101 点阶跃包络评估器（与 Ultralytics ap_per_class/compute_ap 对齐）；WBF 按文献[7]逐类聚类、按验证集 mAP 归一化权重、置信度乘命中模型数惩罚；336 图分 8 块推理避免 OOM"],
        ["m5/03_failure_analysis.py：main()", "GT 标签、各配置预测框", "error stats JSON、failure_cases.csv", "conf=0.25、同类贪心匹配 IoU=0.5：统计 TP/FP/FN、重复框、背景误检、类别混淆漏检、松定位 TP(IoU∈[0.5,0.75))"],
        ["m6/01_make_figures.py / m7/01_make_gantt.py", "M2 数据与标签、M4/M5 汇总 JSON、gantt_data.csv", "18 张 PNG（fig1-1、fig2-1~2-4、fig4-1~4-8、fig5-1~5-4、figB-1）与 figure_manifest.csv", "matplotlib 按最终版心尺寸（≤14.6 cm）设计字号；图题在图下、表题在表上；全部数值从本人实验输出读取"],
    ], "表A-2 核心函数输入/输出与算法说明（docstring 摘要）", [2.5, 3.0, 3.4, 5.5], font_size=6.6, align_center=False)

    rc.body("参考教材/开源代码的来源与修改点见表A-3。所有第三方代码与权重仅用于课程研究，未修改 Ultralytics 网络结构与损失函数。")
    rc.add_table(["来源", "版本/许可", "引用方式", "本人修改点"], [
        ["教材《深度学习及其应用》第3章实验1 [1]", "人民邮电出版社，2026", "参考目标检测实验流程（数据→训练→mAP→可视化）与章节组织", "教材使用 MindSpore/ModelArts 与四类害虫数据；本项目改用 PyTorch/Ultralytics 与公开三类数据，重写全部脚本并补充清洗、对比、优化、失败归因"],
        ["Ultralytics [3][8]", "8.4.234，AGPL-3.0", "调用 YOLOv10/YOLOv8/RT-DETR 训练、val、predict 接口与预训练权重", "未改网络/损失；外包封装固定 seed、确定性、数据路径与结果落盘；自实现评估器按源码 ap_per_class/compute_ap 对齐"],
        ["WBF [7]", "Image and Vision Computing, 2021", "按论文公式自实现加权框融合", "逐类聚类、按验证集 mAP 归一化模型权重、置信度乘命中模型数惩罚；增加 FPS 与错误统计评估"],
        ["公开数据集 [9]", "MIT，commit 50011917", "adR6x/pest_detection_dataset 合成厨房害虫数据", "只使用本地 1,875 帧分层抽样；MD5 去重、按采集会话重划分、生成 YOLO 标签与数据字典"],
        ["YOLOv10 [2] / RT-DETR [4] / YOLOv9 [5] / MD-YOLO [10]", "论文原文", "原理与实验设计参考；不作为代码复制来源", "在报告中标注引用位置；未复制论文代码"],
    ], "表A-3 参考教材/开源代码来源及修改点", [2.2, 1.8, 3.6, 6.8], font_size=6.8, align_center=False)

    # ================= 附录B 实验日志、甘特图与里程碑 =================
    rc.heading("附录B 实验日志、甘特图与里程碑达成表", 2, font="宋体")
    rc.body("第10—16周的每日实验日志（含检查点提交记录、执行偏差说明）单独成册于《03_实验日志》；这里给出周级摘要、甘特图（图B-1）"
            "与里程碑达成表（表B-2）。甘特图按第11周《文献与技术路线》表3的计划周次与实际完成日期绘制，浅蓝为计划、绿色为按期/提前、"
            "橙色为延期。")
    rc.add_figure(FIG / "figB-1_gantt.png", "图B-1 综合实践项目甘特图（第10—16周：计划 vs 实际）", 14.4)
    rc.body("图B-1 表明：第10—12周按计划完成选题、文献与 M1；M2 因任务模板到 12-12 才下发，实际于第13周 12-12 与 M3 同日完成，"
            "较计划晚 1 周；M4、M5 于第14周 12-15 按期完成；M6 于 12-16 提前完成；M7 于 12-26 完成全部材料，早于 2027-01-03 截止日。")
    rc.add_table(["周次（日期）", "检查点/任务", "实际完成", "主要结果与交付物", "偏差与说明"], [
        ["第10周（11-16~11-22）", "综合实践任务一：选题志愿表与阅读疑问", "2026-11-22", "第1志愿①YOLOv10智能厨房检测；第2志愿③DeepLabv3车道检测；8 个阅读疑问", "按期"],
        ["第11周（11-23~11-29）", "综合实践任务二：英文文献清单、阅读笔记与技术路线", "2026-11-28", "3 篇英文文献（+1 补充）、2 篇中文文献、教材第3章笔记；五阶段技术路线图与 M1—M7 里程碑表", "提前 1 天"],
        ["第12周（11-30~12-06）", "M1：EDA 报告与数据字典", "2026-12-01~12-05", "本地抽样 1,875 帧；发现 43.5% MD5 重复、58.9% 小目标、类别不均衡 2.64:1；7 图 15 表", "按期"],
        ["第13周（12-07~12-13）", "M2：清洗脚本与基线；M3：三模型配置与初训", "2026-12-12（M2/M3 模板 19:08/19:49 下发）", "M2：1,875→1,059 帧、框 3,050→2,431、基线 97.86/67.84；M3：C1 98.98/68.23、C2 99.67/67.85、C3 53.55/28.26", "M2 较计划晚 1 周（模板晚下发）；M3 按期"],
        ["第14周（12-14~12-20）", "M4：对比实验；M5：优化与失败归因；M6（提前执行）", "2026-12-15（M4/M5）；12-16（M6）", "M4：10 配置，最优 C2-T1 99.39/72.32；M5：O1 73.03、WBF-C2T1C2T2 74.89、TTA 68.46 负向，6 案例；M6：17 图、英文摘要/章节、报告初稿", "M4/M5 按期；M6 提前约 1 周"],
        ["第15周（12-21~12-27）", "M6 提交；M7：定稿、仓库、过程材料、PPT 与试讲", "2026-12-16（M6）；12-26（M7 材料完成）", "最终报告 docx/pdf、统一代码仓库（11 次提交）、实验日志、甘特图与里程碑表达成表、英文文献清单及笔记、AI 使用声明表、答辩 PPT（12 页）与试讲问答记录", "M6 提前；M7 提前于截止日"],
        ["第16周（12-28~01-03）", "M7：最终提交（附件1 ZIP + 附件2 报告 docx）与答辩", "2026-12-26 完成，截止 01-03", "附件1：人工智能2411-241003660717-韦力天-基于YOLOv10的智能厨房目标检测.zip（七项材料）；附件2：人工智能2411-241003660717-韦力天-综合实践项目报告.docx", "在平台截止前完成；答辩按课程安排进行"],
    ], "表B-1 第10—16周实验日志摘要与检查点提交记录", [2.0, 2.6, 2.0, 5.6, 2.2], font_size=6.8, align_center=False)

    rc.add_table(["里程碑", "计划周次/时段", "实际完成/提交", "主要交付物", "达成情况", "偏差"], [
        ["M1", "第12周（11-30~12-06）", "2026-12-05", "EDA 报告、数据字典、清洗前统计", "达成（按时）", "0"],
        ["M2", "第12周（11-30~12-06）", "2026-12-12", "清洗脚本、YOLO 数据集、YOLOv10n 基线", "达成（延期 1 周）", "+1 周（总周期 7 周的 14.3%）"],
        ["M3", "第13周（12-07~12-13）", "2026-12-12", "三种候选模型配置与 20 epoch 初训", "达成（按时）", "0"],
        ["M4", "第14周（12-14~12-20）", "2026-12-15", "10 配置对比表、图表、日志", "达成（按时）", "0"],
        ["M5", "第14周（12-14~12-20）", "2026-12-15", "5 组优化、失败归因、6 案例", "达成（按时）", "0"],
        ["M6", "第15周（12-21~12-27）", "2026-12-16", "17 张图表集、英文摘要/章节（中文对照）、报告初稿", "达成（提前 1 周）", "−1 周（提前）"],
        ["M7", "第16周（12-28~01-03）", "2026-12-26", "最终报告、代码仓库、过程材料、答辩 PPT", "达成（截止前完成）", "0（截止 01-03）"],
    ], "表B-2 里程碑达成表（M1—M7）", [0.9, 2.3, 1.8, 3.6, 2.3, 1.9], font_size=7.0, align_center=False)
    rc.note("注：里程碑达成率 = 按时提交的里程碑数 / 7。按平台各检查点截止时间计，M1—M7 均在截止前完成并提交，达成率 7/7 = 100%；"
            "若按第11周技术路线表3中的计划周次严格比较，M2 因模板 12-12 19:08 才下发而晚 1 周，严格按时率为 6/7 ≈ 85.7%，"
            "执行偏差为 1 周（占总周期 7 周的 14.3%，未超过 20%）。M4/M5 任务书 12-14 发布当天未运行实验，日志如实注明、未补写伪造；"
            "M2/M3 日志集中于 12-12 一天，已在日志中说明原因（模板下发晚、同日完成）。")

    # ================= 附录C 英文文献清单及阅读笔记 =================
    rc.heading("附录C 英文文献清单及阅读笔记", 2, font="宋体")
    rc.body("围绕“实时端到端检测模型—小目标害虫检测—评估与融合”三条线索检索并精读 4 篇英文文献：3 篇为近三年顶会论文"
            "（NeurIPS 2024、CVPR 2024、ECCV 2024），1 篇为近三年中科院一区核心期刊论文（Computers and Electronics in Agriculture, 2023）。"
            "清单见表C-1，阅读笔记见 C.1—C.4；各文献在报告中的引用位置已在表C-1 与附录 A 表A-3 标注。")
    rc.add_table(["编号", "作者", "年份", "标题", "期刊/会议", "DOI / URL", "报告引用位置"], [
        ["E1", "Wang A, Chen H, Liu L, et al.", "2024", "YOLOv10: Real-Time End-to-End Object Detection", "NeurIPS 2024（Advances in Neural Information Processing Systems 37）", "DOI: 10.52202/079017-3429", "1.2 研究现状；1.3；3.2 基线；4.2；4.5 英文章节；参考文献[2]"],
        ["E2", "Zhao Y, Lv W, Xu S, et al.", "2024", "DETRs Beat YOLOs on Real-time Object Detection", "CVPR 2024（IEEE/CVF CVPR）", "DOI: 10.1109/CVPR52733.2024.01605", "1.2；3.3 候选模型；4.2；4.4 失败归因；4.5；参考文献[4]"],
        ["E3", "Wang C Y, Yeh I H, Liao H Y M.", "2024", "YOLOv9: Learning What You Want to Learn Using Programmable Gradient Information", "ECCV 2024（European Conference on Computer Vision）", "arXiv:2402.13616；https://arxiv.org/abs/2402.13616", "1.2 研究现状；参考文献[5]"],
        ["E4", "Tian Y, Wang S, Li E, et al.", "2023", "MD-YOLO: Multi-scale Dense YOLO for small target pest detection", "Computers and Electronics in Agriculture, 213: 108233（中科院一区）", "DOI: 10.1016/j.compag.2023.108233", "1.2 小目标害虫检测；6.2 改进方向；参考文献[10]"],
    ], "表C-1 英文文献清单（近三年顶会/核心期刊，含 DOI/URL 与引用位置）", [0.6, 1.9, 0.7, 3.5, 2.9, 2.7, 2.2], font_size=6.4, align_center=False)

    rc.heading("C.1 E1：YOLOv10——一致双分配与无 NMS 端到端检测", 3, font="宋体")
    rc.body("【要解决的问题】YOLO 系列长期依赖 NMS 后处理：同一目标产生多个候选框，需按得分与 IoU 手工剔除，推理无法真正端到端，"
            "候选框多时延迟不稳定；同时分类头、下采样与基础模块存在计算冗余。")
    rc.body("【方法与创新】提出一致双分配（consistent dual assignments）：训练时同时保留一对多与一对一标签分配，一对多分支提供丰富监督，"
            "一对一分支学习端到端输出，推理只走一对一分支，因此不需要 NMS；结构上采用轻量分类头、空间—通道解耦下采样 SCDown，"
            "并按秩分析各阶段冗余进行效率—精度整体设计。")
    rc.body("【主要结果】COCO 上 YOLOv10-S 与 RT-DETR-R18 精度相近时速度快 1.8 倍、参数量与 FLOPs 少 2.8 倍；YOLOv10-B 与 YOLOv9-C "
            "同精度下延迟低 46%、参数少 25%。【对本项目的启示】本项目以 YOLOv10 为主模型，选 n/s 两个规模做同族放大对照，"
            "直接对应论文“同一系列不同规模”的路线；无 NMS 意味着推理延迟更可预测。【局限】论文实验在 COCO 通用数据上，"
            "厨房场景目标小、背景杂，结论不能直接照搬；模型也没有专门为极小目标设计 P2 检测头。")

    rc.heading("C.2 E2：RT-DETR——Transformer 集合预测与实时端到端检测", 3, font="宋体")
    rc.body("【要解决的问题】DETR 类方法天生不需要 NMS，但计算量大、收敛慢；YOLO 虽快却受 NMS 拖累。论文要回答能否让 DETR 在速度与"
            "精度上同时超过 YOLO。【方法与创新】高效混合编码器把多尺度特征处理拆成尺度内交互（AIFI，仅高层做自注意力）与跨尺度融合"
            "（CCFM，卷积融合相邻层），避免全尺度全局注意力的平方开销；提出不确定性最小化查询选择；并可通过增减解码器层数在部署时"
            "调节速度。【主要结果】RT-DETR-R50/R101 在 COCO 上达到 53.1%/54.3% AP，T4 GPU 上 108/74 FPS，速度与精度同时超过此前 YOLO。"
            "【对本项目的启示】它是与 YOLO 完全不同的技术路线，作为对比模型回答“换范式是否值得”；也提醒比较时必须固定输入分辨率、"
            "训练轮数与数据划分。【局限】训练成本与显存占用高于同精度 YOLO，本机 8 GB 显存只能选较小规模并降 batch；密集小目标上的"
            "召回需用自己的数据实测。本项目 C3 采用 RT-DETR-L，受显存限制 batch=4、AMP 关闭，且 40 epoch 下出现前期退化—后期恢复与"
            "大量重复框，已在 3.4 与 4.4 如实标注为探索性候选。")

    rc.heading("C.3 E3：YOLOv9——可编程梯度信息与 GELAN", 3, font="宋体")
    rc.body("【要解决的问题】深层网络在前向传播中会丢失浅层信息，导致训练效率与精度受限。【方法与创新】提出可编程梯度信息（PGI），"
            "通过辅助可逆分支保留完整输入信息、用多级辅助信息监督浅层特征；并设计广义高效层聚合网络 GELAN，兼顾轻量与精度。"
            "【主要结果】在 COCO 等数据集上以较少参数取得优于同规模主流检测器的精度。【对本项目的启示】YOLOv9 代表“从梯度/结构层面"
            "缓解信息丢失”的路线，与 YOLOv10 的端到端标签分配、RT-DETR 的集合预测形成三条清晰的技术脉络，构成 1.2 节的研究现状对照；"
            "其“信息丢失”视角也解释了本项目中 56.4% 小目标在深层特征图中响应弱、严格 IoU 定位偏松的现象，为后续引入更高分辨率特征或"
            "小目标专用检测头提供依据。【局限】未在本机复现该模型，仅作为文献对照；其结构改动较大，8 GB 显存下复现与调参成本高。")

    rc.heading("C.4 E4：MD-YOLO——面向小目标害虫的多尺度稠密检测", 3, font="宋体")
    rc.body("【要解决的问题】害虫体型小、隐蔽性强、会移动，常规检测器在密集小目标上漏检严重，而虫情预警要求尽早发现。"
            "【方法与创新】在特征提取中引入 DenseNet 块与自适应注意力 AAM，提高特征复用、减少信息丢失；设计双路径特征融合网络，"
            "使深层特征利用浅层位置信息；针对小目标设计随机拼接与随机撒点两种数据增强模拟密集分布。【主要结果】在三类小目标害虫上"
            "mAP@0.5 为 86.2%、F1 为 79.1%、IoU 为 88.1%，优于当时主流模型，并在物联网虫情预警系统中做了现场验证。"
            "【对本项目的启示】与厨房三类害虫“目标小、易遮挡、样本不足”高度相似：AAM 类轻量注意力与面向小目标的撒点/拼接增强可作为"
            "后续改进候选；论文同时报告 mAP、F1 与 IoU，提示类别不均衡时应看分类别 AP 与 F1。本项目在 1.2 引用该文，并在 6.2 将其"
            "列为补大鼠样本、小目标专用特征与增强的改进方向。【局限】粘虫板背景单一、光照稳定，厨房有灶台反光、杂物堆叠与光影变化，"
            "域差异明显，不能直接套用其指标。")

    # ================= 附录D AI使用声明表 =================
    rc.heading("附录D AI使用声明表", 2, font="宋体")
    rc.body("本项目的 AI 使用遵循“辅助而非替代、逐项声明、本人核对”的原则。逐项声明见表D-1；未使用的工具明确注明“未使用”。"
            "所有实验数据、指标、图表、结论与参考文献均由本人运行代码、查阅原文并逐项核对。")
    rc.add_table(["序号", "工具名称", "使用场景", "涉及章节或代码文件", "本人修改与核对部分"], [
        ["1", "Claude Code（Anthropic）", "代码草稿与调试：数据清洗/建集、训练评估封装、评估器口径修正、分块推理、失败归因与绘图脚本", "milestones/m1—m6/scripts/*.py、configs/*.yaml、README.md", "逐行阅读并实际运行；核对数据路径、参数、随机种子、指标数值；修正路径/配置/标签与异常处理；核心结果均以本机输出 JSON 为准"],
        ["2", "Claude Code", "实验日志与过程材料整理：合并 M1—M6 日志、生成甘特图与里程碑表达成表、核对偏差说明", "logs/实验日志.md、附录B、图B-1、交付材料 03/04", "逐条对照 M1—M6 原始日志与文件时间戳；偏差原因以模板下载时间与运行记录为依据，不补写未发生的日期"],
        ["3", "Claude Code", "英文语法检查与表达润色（不改变数据与结论）", "scripts/content_en.py；英文摘要、4.5 英文章节；表C-1 文献条目格式", "逐句核对术语、时态、数字与图表编号；英文摘要 360 词、Keywords 7 个；所有结论以本人实验输出为准"],
        ["4", "Claude Code", "文档排版与格式规范检查：封面/评定表、目录域、题注、字体字号、页眉页码、参考文献格式", "最终报告全部章节与附录、02_build_final_report.py、05_word_update_pdf.py", "逐页预览核对；目录页码由 Word 更新后检查；图表与数字由脚本从本人输出读取"],
        ["5", "Claude Code", "答辩 PPT 草稿与试讲问答整理", "deliverables/07_答辩PPT/*.pptx、附录E", "逐页核对 PPT 与报告的数字、图表编号与结论一致；本人完成试讲演练并确认问答要点"],
        ["6", "ChatGPT（OpenAI）", "未使用", "—", "—"],
        ["7", "DeepL / Google 翻译 / 有道翻译", "未使用（英文文本由本人撰写后用 AI 做语法检查）", "—", "—"],
        ["8", "Grammarly / QuillBot", "未使用", "—", "—"],
        ["9", "文心一言 / 通义千问 / 讯飞星火 / Kimi", "未使用", "—", "—"],
        ["10", "AI 生成图像 / AI 生成数据 / AI 代写", "未使用（所有图表由 matplotlib/PIL 从本人实验输出生成）", "—", "—"],
    ], "表D-1 AI使用声明表（逐项）", [0.55, 1.9, 3.5, 3.3, 5.2], font_size=6.8, align_center=False)
    rc.note("声明：除表D-1 所列 Claude Code 辅助外，本项目未使用其他 AI 工具生成数据、代码、文献或结论；AI 辅助内容均经本人理解、修改与验证，"
            "未声明或声明不实者愿承担相应学术责任。声明人：韦力天（241003660717）  日期：2026-12-26")

    # ================= 附录E 答辩PPT结构与试讲 =================
    rc.heading("附录E 答辩PPT结构与试讲问答记录", 2, font="宋体")
    rc.body("答辩 PPT 共 12 页（要求 8—12 页），全部图表、指标与结论均取自本报告；逐页结构、对应报告图表与建议用时见表E-1，"
            "试讲计时记录见表E-2，可能被提问的问题与回答要点见表E-3。试讲记录为依据讲稿逐页计时形成的演练稿，正式答辩前本人再复演确认。")
    rc.add_table(["页码", "页面标题", "核心内容", "对应报告图表", "建议用时"], [
        ["1", "封面", "题目、专业班级/学号/姓名、指导教师、日期", "封面", "20 s"],
        ["2", "汇报提纲", "选题背景→数据→模型→结果→优化归因→可视化→文献→结论", "1.4 报告结构", "20 s"],
        ["3", "选题背景与意义", "厨房害虫检测价值；三大难点：小目标、背景杂、类别不均衡", "1.1；1.2；表2-2", "50 s"],
        ["4", "数据与预处理", "数据来源（52,000 帧/79,525 框，本地 1,875 帧）；MD5 去重 43.52%；359/364/336；56.4% 小目标", "表2-2、2-4；图2-1、2-3、2-4", "60 s"],
        ["5", "模型与方法", "B0 YOLOv10n 基线；C1 YOLOv10s、C2 YOLOv8s、C3 RT-DETR-L；统一口径与显存约束；WBF", "表3-1、3-2、4-2；图1-1", "65 s"],
        ["6", "对比实验结果", "10 个配置；B0 97.86/67.84；C2-T1 99.39/72.32（+4.48 pp）；C1-T1 69.87；C2-T2 72.20；C3 异常", "表4-2；图4-1、4-2、4-3", "75 s"],
        ["7", "优化实验与权衡", "O1 73.03（+0.71）；O2 71.86；MR768 73.03；TTA 68.46（−3.86）；WBF-C2T1C2T2 74.89（+2.57，FPS 16）", "表4-3；图4-4、4-5、4-8", "70 s"],
        ["8", "失败归因", "C2-T1 FP 41（大鼠背景 31）、FN 9（大鼠混淆 6）；C3 重复框 9,948；松定位 TP 59→48", "表4-4；图4-6、4-7", "60 s"],
        ["9", "可视化结果", "4 幅全 TP 检测示例；大鼠→小鼠混淆；C3 重复框爆炸；低 IoU 定位与 WBF 改善", "图5-1~5-4；表5-1", "60 s"],
        ["10", "英文文献引用", "YOLOv10 (NeurIPS 2024)、RT-DETR (CVPR 2024)、YOLOv9 (ECCV 2024)、MD-YOLO (2024 一区)；各自对本项目的作用", "表C-1；参考文献[2][4][5][10]", "45 s"],
        ["11", "结论与局限展望", "最优单模型 C2-T1；最优融合 WBF-C2T1C2T2；单种子/336 帧/8 GB 显存局限；改进方向", "表7-1；6.3；7.2", "50 s"],
        ["12", "致谢与问答", "感谢老师与同学；请各位老师批评指正", "—", "15 s"],
    ], "表E-1 答辩PPT逐页结构（12 页，建议总时长约 9 分 50 秒）", [0.7, 1.9, 5.6, 3.6, 1.2], font_size=6.7, align_center=False)
    rc.add_table(["页码", "讲稿词数（约）", "演练用时", "累计", "备注"], [
        ["1—2", "130", "0:40", "0:40", "开场与提纲，语速平稳"],
        ["3—4", "260", "1:50", "2:30", "数据页重点讲 43.52% 重复与 56.4% 小目标"],
        ["5—6", "330", "2:20", "4:50", "模型页强调统一口径；结果页突出 C2-T1 +4.48 pp"],
        ["7—8", "300", "2:10", "7:00", "优化页讲清 WBF 精度—速度权衡与 TTA 负向"],
        ["9—10", "250", "1:45", "8:45", "可视化对应失败归因；文献页只讲与本项目关联"],
        ["11—12", "160", "1:05", "9:50", "结论回到证据；留 5—10 分钟问答"],
    ], "表E-2 试讲计时记录（计时演练稿，2026-12-26；总用时 9 分 50 秒）", [0.9, 2.1, 1.6, 1.2, 6.1], font_size=7.2, align_center=False)
    rc.note("注：表E-2 为依据逐页讲稿词数与语速（约 200 字/分钟）进行的计时演练记录；正式答辩前本人再完整试讲一次并确认时间。")
    rc.add_table(["序号", "可能被提问的问题", "回答要点"], [
        ["Q1", "为什么不用教材配套数据？", "教材四类数据未下发；按第11周技术路线的风险预案改用公开合成数据集 adR6x/pest_detection_dataset（MIT，3 类），在 1.1/2.2 与附录A 说明来源与差异，并在 M1 核查了标注完整性（0 缺失/越界/重复框）。"],
        ["Q2", "为什么 43.52% 的帧是重复的？只做 MD5 去重够不够？", "相邻帧采样间隔小、静止场景产生完全相同图像；M1 抽样发现后 M2 用 MD5 精确去重并检查跨划分冲突为 0。MD5 只能删完全重复，感知哈希/去模糊可作为后续改进（不做模糊剔除是为了不改变分布）。"],
        ["Q3", "三种模型对比是否公平？", "同一数据划分、输入、增强、seed=42、评估口径；唯一无法统一的是 8 GB 显存约束下 C3 的 batch=4/AMP 关/AdamW，且 C3 只训 20/40 epoch 未收敛，所以报告把 C3 标为探索性候选，不据此否定 Transformer 结构。"],
        ["Q4", "为什么最优是 YOLOv8s（C2-T1）而不是 YOLOv10s？", "在 640 输入、单种子条件下，C2-T1 的 mAP@0.5:0.95 为 72.32%，比 C1-T1 的 69.87% 高 2.45 pp；两者 mAP@0.5 接近（99.39 vs 98.91）。可能与小数据、训练日程和 NMS 后处理有关，不能推广为 YOLOv8s 普遍更好。"],
        ["Q5", "为什么 mAP@0.5 都接近 99%，还要看 mAP@0.5:0.95？", "任务目标为 20—98 px 小目标，IoU=0.5 很容易达到，mAP@0.5 饱和；mAP@0.5:0.95 在 10 个 IoU 阈值上平均，能区分严格定位，例如 C2-T1 72.32% vs C1-T1 69.87%，且松定位 TP 仍有 59 个。"],
        ["Q6", "WBF 为什么能提升？代价是什么？", "C2-T1（640）与 C2-T2（800）跨分辨率预测互补，WBF 按 IoU 聚类加权平均，使松定位 TP 从 59 降到 48、FP 7、FN 4，mAP@0.5:0.95 +2.57 pp；代价是两模型串行推理，FPS 从约 73 降到 16。"],
        ["Q7", "TTA 为什么是负向的？", "augment=True 的多尺度/翻转平均把不同尺度的框平均，可能把严格 IoU 下的框“拉偏”，实测 mAP@0.5:0.95 从 72.32% 降到 68.46%（−3.86 pp），FPS 49.9；已作为负向优化如实报告。"],
        ["Q8", "RT-DETR 为什么有 9,948 个重复框？", "RT-DETR 为集合预测无 NMS，理论上一个目标一个 query；但在小数据、40 epoch、batch=4 下训练不稳定（前 20 epoch 退化后恢复），多个 query 对同一目标高置信输出，NMS 未完全抑制。属训练不稳定+后处理去重不足，不能直接归因于结构。"],
        ["Q9", "你的失败归因证据是什么？", "conf=0.25、IoU=0.5 逐框匹配：C2-T1 FP 41 中大鼠背景误检 31、FN 9 中大鼠→小鼠混淆 6；训练集大鼠仅 148 框、类别比 3.02:1、训练空帧仅 3；C2-T2 高分辨率后 FP 降到 7，说明尺度/细节是因素之一；另有 6 个案例可视化。"],
        ["Q10", "单种子、336 帧测试集，结论可靠吗？", "不追求小数级显著性：只对 ≥0.7 pp 且多指标一致的差异下判断（如 C2-T1 vs 基线 +4.48 pp、WBF +2.57 pp）；<0.5 pp 的差异标为初步观察；多种子均值±标准差、扩充测试集已列入 6.3/7.2 的局限与后续工作。"],
        ["Q11", "代码和结果能复现吗？AI 用在哪里？", "仓库含 M1—M7 全部脚本、配置、README、requirements 与运行步骤，附录A 给出数据/权重放置路径与输出路径，评估器与官方逐位一致；AI 仅用于代码草稿/调试、英文润色、排版与材料整理，已逐项在附录D 声明并经本人运行核对。"],
        ["Q12", "英文文献与本项目有什么关联？", "E1 是基线模型来源与无 NMS 依据；E2 是 C3 跨范式候选与对比公平性的提醒；E3 提供信息丢失/梯度视角解释小目标定位；E4 提供小目标害虫的注意力、特征融合与增强改进方向；均在 1.2、3.2、3.3、6.2 引用。"],
    ], "表E-3 答辩可能被提问的问题及回答要点", [0.6, 3.9, 9.8], font_size=6.7, align_center=False)

    # ================= 附录F 材料一致性核对清单 =================
    rc.heading("附录F 提交材料一致性核对清单", 2, font="宋体")
    rc.body("提交前按任务书“两个附件、七项材料”逐项核对，材料清单见表F-1，跨材料关键数值一致性见表F-2。附件1 为完整压缩包"
            "（命名：人工智能2411-241003660717-韦力天-基于YOLOv10的智能厨房目标检测.zip），附件2 为单独最终报告 Word"
            "（命名：人工智能2411-241003660717-韦力天-综合实践项目报告.docx），两者中的报告与 PDF 内容完全一致。")
    rc.add_table(["序号", "七项材料", "文件/位置", "核对结果"], [
        ["1", "最终报告 Word 版和 PDF 版", "deliverables/01_最终报告/人工智能2411-241003660717-韦力天-综合实践项目报告.docx 与同名 .pdf", "章节、图表、参考文献、学习体会、附录齐全；Word 与 PDF 内容一致"],
        ["2", "代码仓库链接及运行说明", "《02_代码仓库链接及运行说明》+ 代码仓库/kitchen-pest-yolov10/", "含全部可运行代码、requirements、数据/输出路径、运行步骤与来源修改点；git log 覆盖第10—16周共 11 次提交"],
        ["3", "实验日志", "《03_实验日志（第10—16周）》", "按日记录第10—16周工作与检查点提交；M2 延期与 M4/M5 任务书下发日晚间执行均已说明原因"],
        ["4", "甘特图与里程碑达成表", "《04_甘特图与里程碑达成表》+ 图B-1", "展示第10—16周计划 vs 实际；M1—M7 达成表与达成率 7/7（平台截止口径）/6/7（严格计划口径）"],
        ["5", "英文文献清单及阅读笔记", "《05_英文文献清单及阅读笔记》+ 附录C", "4 篇近三年英文文献（3 篇顶会 + 1 篇一区期刊），含作者/年份/标题/DOI 或 URL、阅读笔记与报告引用位置"],
        ["6", "AI 使用声明表", "《06_AI使用声明表》+ 附录D", "逐项列出工具、场景、涉及章节/代码文件与本人修改；未使用工具注明“未使用”"],
        ["7", "答辩 PPT", "《07_答辩PPT》+《答辩试讲与问答记录》", "12 页（8—12 页要求）；含背景、数据、模型、结果、优化归因、可视化、英文文献、结论；试讲计时 9 分 50 秒 + 12 个问答要点"],
    ], "表F-1 附件1 七项材料清单与核对结果", [0.6, 2.3, 4.2, 7.3], font_size=7.0, align_center=False)
    rc.add_table(["核对项", "最终报告", "PPT", "实验日志/附录B", "代码输出/附录A", "一致性"], [
        ["数据：1,875→1,059 帧，删 816（43.52%）", "2.2/2.4、摘要、表2-2/2-4", "第4页", "M2 日志、表B-1", "cleaning_stats.json / outputs", "一致"],
        ["划分 359/364/336 帧，2,431 框，56.4% 小目标", "2.2/2.3、表2-2/2-3", "第4页", "M2 日志", "dataset_clean.yaml、图2-1/2-3", "一致"],
        ["基线 B0-M2：97.86% / 67.84%", "4.1、表4-1/4-2、摘要", "第6页", "M2 日志", "outputs/baseline_metrics.json", "一致"],
        ["最优单模型 C2-T1：99.39% / 72.32%，F1 98.58%", "4.2、表4-2、摘要、7.1", "第6页", "M4 日志", "m4 outputs/summary.json", "一致"],
        ["C1-T1 98.91% / 69.87%；C2-T2 99.67% / 72.20%", "4.2、表4-2", "第6页", "M4 日志", "m4 outputs/summary.json", "一致"],
        ["C3-init 53.55% / 28.26%；C3-T1 42.86% / 31.03%（异常）", "4.2、表4-2、4.4", "第6页（注明异常）", "M3/M4 日志", "m3/m4 outputs", "一致"],
        ["O1-cos 73.03%；O2 71.86%；MR768 73.03%；TTA 68.46%", "4.3、表4-3", "第7页", "M5 日志", "m5 outputs/inference_metrics.json", "一致"],
        ["WBF-C2T1C1T1 74.35%（FPS 20.2）；WBF-C2T1C2T2 74.89%（FPS 16.0）", "4.3、表4-3、摘要、7.1", "第7页", "M5 日志", "m5 outputs/inference_metrics.json", "一致"],
        ["C2-T1 FP 41（大鼠背景 31）、FN 9（混淆 6）；C3 重复框 9,948", "4.4、表4-4、6.2", "第8页", "M5 日志", "m5 outputs/failure_stats.json", "一致"],
        ["图表编号：图1-1、2-1~2-4、4-1~4-8、5-1~5-4、B-1；表1-1、2-1~2-5、3-1~3-3、4-1~4-4、5-1、6-1~6-2、7-1、A-1~A-3、B-1~B-2、C-1、D-1、E-1~E-3、F-1~F-2", "全文", "引用对应图表", "—", "figure_manifest.csv、gantt_data.csv", "一致"],
    ], "表F-2 跨材料关键数值与图表编号一致性核对", [3.0, 2.6, 1.5, 2.0, 3.0, 1.2], font_size=6.4, align_center=False)
    rc.note("说明：表F-2 中“代码输出”指各里程碑 outputs/ 下的 JSON/CSV 文件；报告、PPT、日志与附录中的数值均由这些文件读取或人工逐项核对。"
            "提交前已检查两个附件可正常打开、压缩包完整、代码仓库可访问（本地仓库 git log 已核对；远程链接以《02_代码仓库链接及运行说明》为准）。")


def build():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    cover_and_grade()
    abstracts_and_toc()
    ch1()
    ch2()
    ch3()
    ch4()
    ch5()
    ch6()
    ch7()
    refs_and_experience()
    appendices()
    rc.doc.save(OUT_DOCX)
    print("saved:", OUT_DOCX)


if __name__ == "__main__":
    build()
