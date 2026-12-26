# -*- coding: utf-8 -*-
"""
M7 最终材料打包：附件2 单独报告 + 附件1 七项材料压缩包
=====================================================
输入：deliverables/01—07 与 代码仓库/kitchen-pest-yolov10/
输出：
  deliverables/人工智能2411-241003660717-韦力天-综合实践项目报告.docx        （附件2，与附件1内报告一致）
  deliverables/人工智能2411-241003660717-韦力天-基于YOLOv10的智能厨房目标检测.zip （附件1，七项材料+代码仓库）
运行：python scripts/06_package.py
"""
from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEL = ROOT / "deliverables"
REPO = ROOT / "代码仓库" / "kitchen-pest-yolov10"
NAME = "人工智能2411-241003660717-韦力天"
PROJECT = "基于YOLOv10的智能厨房目标检测"
ZIP = DEL / f"{NAME}-{PROJECT}.zip"
REPORT = DEL / "01_最终报告" / f"{NAME}-综合实践项目报告.docx"
ATT2 = DEL / f"{NAME}-综合实践项目报告.docx"


def main():
    assert REPORT.exists(), REPORT
    shutil.copy2(REPORT, ATT2)

    intro = f"""# 附件1 材料清单（{NAME}-{PROJECT}）

本项目按任务书要求提交两个附件：
- 附件1：本压缩包 {ZIP.name}（七项材料齐全 + 完整本地 Git 代码仓库）
- 附件2：{ATT2.name}（单独最终报告 Word，仅用于方便下载；与附件1中 01_最终报告 的报告内容完全一致）

## 七项材料
1. 01_最终报告/：{NAME}-综合实践项目报告.docx 与同名 .pdf（正文 55 页，目录页码已更新，Word 与 PDF 内容一致）
2. 02_代码仓库链接及运行说明/：代码仓库链接及运行说明.docx/.pdf；仓库 代码仓库/kitchen-pest-yolov10/（11 次提交，覆盖第10—16周）；远程链接 https://github.com/siyu-yuzhibo/remote-repo
3. 03_实验日志/：实验日志（第10—16周）.docx/.pdf（逐日记录与检查点提交记录、执行偏差说明）
4. 04_甘特图与里程碑达成表/：甘特图与里程碑达成表.docx/.pdf + figB-1_gantt.png（第10—16周计划 vs 实际，M1—M7 达成率）
5. 05_英文文献清单及阅读笔记/：英文文献清单及阅读笔记.docx/.pdf（4 篇近三年英文文献：3 篇顶会 + 1 篇一区期刊，含 DOI/URL 与阅读笔记）
6. 06_AI使用声明表/：AI使用声明表.docx/.pdf（逐项列出工具、场景、涉及章节/代码文件与本人修改；未使用注明“未使用”）
7. 07_答辩PPT/：{NAME}-答辩PPT.pptx（12 页，含演讲者备注）+ 答辩试讲与问答记录.docx/.pdf（试讲计时 9 分 50 秒 + 12 个问答要点）

## 附：M7 阶段说明文档
根目录另附 {NAME}-M7-最终材料与答辩PPT（第16周）.docx/.pdf，汇总本周定稿、仓库、过程材料、PPT 与一致性核对过程。

提交前自检：两个附件可正常打开；压缩包完整；报告 Word/PDF 一致；代码仓库链接可访问（HTTPS 200）；报告、PPT、日志、仓库中的模型名称、指标数值、图表编号一致。
"""
    (DEL / "00_附件1材料清单.txt").write_text(intro, encoding="utf-8")

    if ZIP.exists():
        ZIP.unlink()
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        top = f"{NAME}-{PROJECT}"
        z.writestr(f"{top}/00_附件1材料清单.txt", intro)
        for folder in ["01_最终报告", "02_代码仓库链接及运行说明", "03_实验日志",
                       "04_甘特图与里程碑达成表", "05_英文文献清单及阅读笔记", "06_AI使用声明表", "07_答辩PPT"]:
            d = DEL / folder
            for p in sorted(d.rglob("*")):
                if p.is_file() and p.suffix.lower() in (".docx", ".pdf", ".pptx", ".png"):
                    z.write(p, f"{top}/{folder}/{p.name}")
        # 本地 Git 代码仓库（保留 .git 以支持 git log）
        for p in sorted(REPO.rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(REPO)
            if "__pycache__" in rel.parts:
                continue
            z.write(p, f"{top}/代码仓库/kitchen-pest-yolov10/{rel.as_posix()}")
        # M7 阶段说明文档
        for p in DEL.glob("人工智能2411-241003660717-韦力天-M7-最终材料与答辩PPT（第16周）.*"):
            z.write(p, f"{top}/{p.name}")

    with zipfile.ZipFile(ZIP) as z:
        n = len(z.namelist())
        bad = z.testzip()
    print(f"zip: {ZIP.name} files={n} testzip={bad} size={ZIP.stat().st_size/1024/1024:.1f} MB")
    print("att2:", ATT2.name, ATT2.stat().st_size)


if __name__ == "__main__":
    main()
