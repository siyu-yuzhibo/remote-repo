# -*- coding: utf-8 -*-
"""
M7 过程材料生成：Markdown → DOCX（→ PDF）
=========================================
输入：materials_src/*.md（01 M7 周报、02 代码仓库链接及运行说明、03 实验日志、04 甘特图与里程碑达成表、
      05 英文文献清单及阅读笔记、06 AI 使用声明表、07 答辩试讲与问答记录）
输出：deliverables/ 下对应 docx；并用 LibreOffice headless 转同名 PDF（可选，若已安装 soffice）
运行：python scripts/03_build_materials.py
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mat_lib import render_md  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "materials_src"
DEL = ROOT / "deliverables"
SOFFICE = Path(r"C:/Program Files/LibreOffice/program/soffice.exe")

JOBS = [
    ("01_M7-最终材料与答辩PPT（第16周）.md", DEL / "人工智能2411-241003660717-韦力天-M7-最终材料与答辩PPT（第16周）.docx",
     "上海电机学院《机器学习实验》综合实践项目 M7 材料与答辩说明（韦力天 241003660717）"),
    ("02_代码仓库链接及运行说明.md", DEL / "02_代码仓库链接及运行说明" / "代码仓库链接及运行说明.docx",
     "代码仓库链接及运行说明（kitchen-pest-yolov10）"),
    ("03_实验日志.md", DEL / "03_实验日志" / "实验日志（第10—16周）.docx",
     "综合实践项目实验日志（第10—16周）"),
    ("04_甘特图与里程碑达成表.md", DEL / "04_甘特图与里程碑达成表" / "甘特图与里程碑达成表.docx",
     "甘特图与里程碑达成表（第10—16周）"),
    ("05_英文文献清单及阅读笔记.md", DEL / "05_英文文献清单及阅读笔记" / "英文文献清单及阅读笔记.docx",
     "英文文献清单及阅读笔记"),
    ("06_AI使用声明表.md", DEL / "06_AI使用声明表" / "AI使用声明表.docx",
     "AI 使用声明表"),
    ("07_答辩试讲与问答记录.md", DEL / "07_答辩PPT" / "答辩试讲与问答记录.docx",
     "答辩试讲与问答记录"),
]


def to_pdf(docx: Path):
    if not SOFFICE.exists():
        return
    outdir = docx.parent
    subprocess.run([str(SOFFICE), "--headless", "--convert-to", "pdf", "--outdir", str(outdir), str(docx)],
                   capture_output=True, timeout=180)


def main():
    outs = []
    for src_name, dst, header in JOBS:
        src = SRC / src_name
        if not src.exists():
            print("SKIP(missing):", src)
            continue
        render_md(src, dst, header)
        outs.append(dst)
    for d in outs:
        to_pdf(d)
    # 复制 04 的甘特图 PNG 到交付目录，方便单独查看
    g = DEL / "04_甘特图与里程碑达成表" / "figB-1_gantt.png"
    shutil.copy2(ROOT / "figures" / "figB-1_gantt.png", g)
    print("done:", len(outs), "documents")


if __name__ == "__main__":
    main()
