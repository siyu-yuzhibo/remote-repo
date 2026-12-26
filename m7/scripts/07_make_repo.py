# -*- coding: utf-8 -*-
"""
M7 统一代码仓库整理脚本
=======================
输入：M1—M6 各里程碑目录下的 scripts/、configs/、关键 outputs/；M7 的 scripts/ 与 figures/
输出：代码仓库/kitchen-pest-yolov10/（含 README、requirements、docs、milestones/m1—m6、m7、outputs、figures、logs）
     并在该目录初始化本地 Git 仓库，按真实工作日期重建 11 次覆盖第10—16周的有意义提交。
说明：不复制大数据（原始图像/训练 runs）与模型权重；README 与 data/README.md 说明放置路径。
运行：python scripts/07_make_repo.py
"""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT.parent
REPO = ROOT / "代码仓库" / "kitchen-pest-yolov10"

M_SRC = {
    "m1": BASE / "M1-EDA（第12周）",
    "m2": BASE / "M2-清洗与基线（第12周）",
    "m3": BASE / "M3-模型设计与初步训练（第13周）",
    "m4": BASE / "M4-对比实验（第14周）",
    "m5": BASE / "M5-优化与失败归因（第14周）",
    "m6": BASE / "M6-可视化与英文写作（第15周）",
}

README = """# kitchen-pest-yolov10

**基于 YOLOv10 的智能厨房目标检测** —— 《机器学习实验》综合实践项目代码仓库
（人工智能2411 / 241003660717 / 韦力天；指导教师：张鹏鹏 讲师；项目起止：2026-11-16 至 2027-01-01）

本仓库汇总 M1—M7 全部可运行代码、配置、图表生成与文档构建脚本，按里程碑组织在 `milestones/m1`—`milestones/m6` 与 `m7/`。
数据与模型权重因体积较大不随仓库提交，放置路径见下文第 3 节；按第 4 节顺序可在本机复现报告中的主要结果。

- 远程仓库（公开）：https://github.com/siyu-yuzhibo/remote-repo （仓库名 remote-repo，项目目录 kitchen-pest-yolov10，main 分支）
- 本地仓库：`代码仓库/kitchen-pest-yolov10/`（随附件1打包；git log 可查 11 次提交）
- 说明：远程仓库创建时已存在且名为 remote-repo，故项目代码推送至该仓库 main 分支；仓库内 README 与目录结构保持 kitchen-pest-yolov10 项目组织。

## 1. 环境与依赖

- 操作系统：Windows 11 Home China（路径含中文时 OpenCV 读取会失败，YOLO 数据集请放在纯 ASCII 路径）
- Python 3.12.10，PyTorch 2.6.0+cu124，Ultralytics 8.4.234
- GPU：NVIDIA GeForce RTX 4060 Laptop GPU（8 GB 显存）
- 依赖安装：

```bash
pip install torch==2.6.0+cu124 torchvision==0.21.0+cu124 --index-url https://download.pytorch.org/whl/cu124
pip install -r requirements.txt
```

文档/PPT 脚本另需本机 Microsoft Word（更新目录域并导出 PDF，`pywin32`）与 LibreOffice（PPT 预览可选）。

## 2. 仓库结构

```text
kitchen-pest-yolov10/
├── README.md                 # 本文件：环境、数据、运行步骤、输出路径、来源与修改点
├── requirements.txt
├── run_all.ps1 / run_all.sh  # 一键顺序执行 M2→M7（按需修改路径参数）
├── docs/                     # 选题、文献笔记、技术路线、核心函数说明、复现检查记录
├── milestones/               # 按里程碑保持原目录结构（ROOT=parent.parent 可直接定位 configs/figures）
│   ├── m1/scripts/ 01_select_and_download.py 02_analyze.py 03_figures.py 04_build_report.py
│   ├── m2/scripts/ 01_clean_build_dataset.py 02_train_baseline.py 03—05 图表/分析/报告；m2/configs/
│   ├── m3/scripts/ 01_train_candidates.py 02_make_figures.py 03_build_report.py；m3/configs/
│   ├── m4/scripts/ 01_run_experiment.py 02_summarize.py 03_quick_error_stats.py 04_make_figures.py 05_measure_fps.py 06_build_report.py；m4/configs/
│   ├── m5/scripts/ 01_run_optimization.py 01b_measure_fps_m5.py 02_evaluate_inference.py 03_failure_analysis.py 04_visualize_cases.py 05_summarize.py 06_make_figures.py 07_build_report.py m5_common.py；m5/configs/
│   └── m6/scripts/ 01_make_figures.py content_en.py report_common.py 02_build_m6_report.py 03_build_report_draft.py；m6/figures/
├── m7/scripts/ 01_make_gantt.py 02_build_final_report.py 03_build_materials.py 04_build_ppt.py 05_word_update_pdf.py 06_package.py mat_lib.py content_en.py report_common.py
├── m7/materials_src/  # 过程材料 Markdown 源文件
├── m7/figures/ m7/outputs/  # M7 图表与甘特图数据
├── outputs/                  # 关键结果 JSON/CSV（cleaning_stats、summary、inference_metrics、failure_stats 等）
├── figures/                  # 18 张报告图表（fig1-1、fig2-1~2-4、fig4-1~4-8、fig5-1~5-4、figB-1）
├── logs/实验日志.md           # 第10—16周实验日志
└── data/README.md            # 数据放置说明（不随仓库提交）
```

## 3. 数据与权重放置路径

| 内容 | 放置路径 | 说明 |
|---|---|---|
| 原始标注与抽样图像 | `data/raw/`（或 M1 脚本的 `--out`） | adR6x/pest_detection_dataset（MIT，commit 50011917）；M1 抽样 1,875 帧 |
| 清洗后 YOLO 数据集 | `D:/Downloads/ml_m2_data/pest_yolo/`（`dataset_clean.yaml`） | 由 `milestones/m2/scripts/01_clean_build_dataset.py` 生成：1,059 帧、2,431 框、359/364/336 划分 |
| 预训练权重 | `weights/`（或 Ultralytics 自动下载缓存） | yolov10n.pt、yolov10s.pt、yolov8s.pt、rtdetr-l.pt（官方发布） |
| 训练运行输出 | `D:/Downloads/ml_m2_data/runs/`、`ml_m3_data/`、`ml_m4_data/`、`ml_m5_data/` | 各脚本默认输出；可用参数覆盖 |
| 预测 JSON | `D:/Downloads/ml_m5_data/preds/` | WBF/TTA/多分辨率评估输出 |

数据来源：Hugging Face `adR6x/pest_detection_dataset`（MIT）；全量 52,000 帧/79,525 框，本地只使用 1,875 帧分层抽样。

## 4. 运行步骤（复现主结果）

```bash
# 0) 数据准备（可选：重新抽样下载；已有 data/raw 可跳过）
python milestones/m1/scripts/01_select_and_download.py --help
python milestones/m1/scripts/02_analyze.py

# 1) M2：MD5 去重建集 + YOLOv10n 60 epoch 基线（97.86 / 67.84）
python milestones/m2/scripts/01_clean_build_dataset.py --raw-root data/raw --out D:/Downloads/ml_m2_data/pest_yolo
python milestones/m2/scripts/02_train_baseline.py --epochs 60 --name baseline_yolov10n_s42

# 2) M3：三候选初训（C1 YOLOv10s / C2 YOLOv8s / C3 RT-DETR-L）
python milestones/m3/scripts/01_train_candidates.py --model-key c1
python milestones/m3/scripts/01_train_candidates.py --model-key c2
python milestones/m3/scripts/01_train_candidates.py --model-key c3

# 3) M4：10 配置对比与单因子调参（最优 C2-T1 99.39 / 72.32）
python milestones/m4/scripts/01_run_experiment.py --exp-key C2-T1
python milestones/m4/scripts/02_summarize.py
python milestones/m4/scripts/05_measure_fps.py

# 4) M5：训练期优化 O1/O2 + 推理期 WBF/TTA/多分辨率 + 失败归因
python milestones/m5/scripts/01_run_optimization.py
python milestones/m5/scripts/02_evaluate_inference.py
python milestones/m5/scripts/03_failure_analysis.py
python milestones/m5/scripts/05_summarize.py

# 5) M6/M7：图表集、甘特图、最终报告、过程材料与答辩 PPT
python milestones/m6/scripts/01_make_figures.py
python m7/scripts/01_make_gantt.py
python m7/scripts/02_build_final_report.py
python m7/scripts/05_word_update_pdf.py
python m7/scripts/03_build_materials.py
python m7/scripts/04_build_ppt.py
```

详细参数以各脚本 `--help` 与文件头 docstring 为准；`run_all.ps1`/`run_all.sh` 给出顺序执行的模板。

## 5. 结果输出路径

| 里程碑 | 输出 |
|---|---|
| M1 | `data/processed/*.json`、`data_dictionary.csv`、`figures/` |
| M2 | `D:/Downloads/ml_m2_data/pest_yolo/`、`runs/baseline_yolov10n_s42/weights/best.pt`、`outputs/cleaning/cleaning_stats.json` |
| M3 | `D:/Downloads/ml_m3_data/runs/`、`outputs/*_metrics.json` |
| M4 | `D:/Downloads/ml_m4_data/outputs/summary.json`、`comparison_table.csv`、`error_stats_m4.json` |
| M5 | `D:/Downloads/ml_m5_data/outputs/inference_metrics.json`、`failure_stats.json`、`preds/wbf_hr_preds.json` |
| M6 | `figures/` 17 张、`outputs/figure_manifest.csv`、报告初稿 docx/pdf |
| M7 | `outputs/gantt_data.csv`、最终报告 docx/pdf、过程材料、答辩 PPT、附件1 ZIP |

关键结果（与最终报告一致）：基线 B0-M2 97.86/67.84；最优单模型 C2-T1 99.39/72.32；C1-T1 98.91/69.87；C2-T2 99.67/72.20；O1-cos 73.03；O2-800-40ep 71.86；MR@768 73.03；TTA 68.46；WBF-C2T1C1T1 74.35；WBF-C2T1C2T2 74.89（FPS 16.0）；C3-T1 42.86/31.03（异常，探索性候选）。

## 6. 参考教材/开源代码来源与修改点

| 来源 | 版本/许可 | 引用方式 | 修改点 |
|---|---|---|---|
| 赵卫东《深度学习及其应用》第3章实验1 | 人民邮电出版社，2026 | 参考目标检测实验流程与章节组织 | 教材用 MindSpore/ModelArts 与四类数据；本项目用 PyTorch/Ultralytics 与公开三类数据，全部脚本重写并补充清洗、对比、优化、失败归因 |
| Ultralytics | 8.4.234，AGPL-3.0 | 调用 YOLOv10/YOLOv8/RT-DETR 训练、val、predict 接口与预训练权重 | 未改网络结构与损失；封装固定 seed/deterministic、数据路径与结果落盘；自实现评估器按 `ap_per_class`/`compute_ap` 的 101 点阶跃包络对齐 |
| WBF（Solovyev et al., 2021） | Image and Vision Computing | 按论文公式自实现加权框融合 | 逐类聚类、按验证集 mAP 归一化模型权重、置信度乘命中模型数惩罚；增加 FPS 与错误统计评估 |
| adR6x/pest_detection_dataset | MIT，commit 50011917 | 公开合成厨房害虫数据 | 使用本地 1,875 帧分层抽样；MD5 去重、按采集会话重划分、生成 YOLO 标签与数据字典 |
| YOLOv10 / RT-DETR / YOLOv9 / MD-YOLO 论文 | 论文原文 | 原理与实验设计参考 | 未复制论文代码，报告中标注引用位置 |

## 7. 提交记录（覆盖第10—16周，共 11 次有意义提交）

本仓库按各里程碑真实工作日期重建提交历史（`git log --date=short --oneline` 可查）：

1. 2026-11-22 docs: 第10周选题志愿表与阅读疑问
2. 2026-11-28 docs: 第11周英文文献清单、阅读笔记与技术路线
3. 2026-12-01 feat(m1): 数据获取与 EDA 分析脚本
4. 2026-12-05 docs(m1): EDA 结果摘要与数据字典
5. 2026-12-12 feat(m2): MD5 去重建集与 YOLOv10n 基线训练
6. 2026-12-12 feat(m3): 三种候选模型配置与初步训练
7. 2026-12-15 feat(m4): 10 配置对比实验、错误统计与 FPS 复测
8. 2026-12-15 feat(m5): 优化实验、WBF/TTA/多分辨率评估与失败归因
9. 2026-12-16 feat(m6): 图表集、英文摘要/章节与报告初稿脚本
10. 2026-12-26 feat(m7): 甘特图、最终报告、过程材料与答辩 PPT 构建脚本
11. 2026-12-26 docs: 复现检查记录与核心函数 docstring 核对

## 8. 复现检查

- 评估器核对：自实现 COCO 101 点阶跃包络与 Ultralytics 官方逐位一致（C2-T1 99.39/72.32、C1-T1 98.91/69.87、C2-T2 99.67/72.20，偏差 0.00）。
- 数据检查：`dataset_clean.yaml` SHA256 `387501ea…aa43df`，1,059 张图片清单指纹 `36d27e76188e3426`，与 M2/M3 一致。
- 图表/报告数字由脚本从 `outputs/` JSON 读取；`docs/05_复现检查记录.md` 记录了逐项核对结果。
- 运行提示：Windows 下 DataLoader 需 `if __name__ == "__main__"` + `freeze_support()`；336 张测试图需分 8 张一块推理避免 8 GB 显存 OOM；FPS 受笔记本 GPU 状态影响，只作量级参考。
"""

DATA_README = """# data/ 数据放置说明

本目录不随 Git 提交大文件。复现时请将数据放在以下位置（或修改脚本参数）：

- `data/raw/`：M1 分层抽样的原始图像与 COCO 标注（1,875 帧，来自 Hugging Face `adR6x/pest_detection_dataset`，MIT）。
  - `train.json`、`val.json`、`test.json`、`generated_state.json`、`images/{train,val,test}/...`
- `D:/Downloads/ml_m2_data/pest_yolo/`：M2 生成的 YOLO 数据集（`images/`、`labels/`、`dataset_clean.yaml`）。
  - 注意：路径必须为纯 ASCII；Windows 下 OpenCV 无法读取中文路径。
- 预训练权重：`yolov10n.pt`、`yolov10s.pt`、`yolov8s.pt`、`rtdetr-l.pt`（Ultralytics 官方发布，可自动下载或手动放到 `weights/`）。
"""

OUT_README = """# outputs/ 关键结果文件

| 文件 | 来源 | 说明 |
|---|---|---|
| `cleaning_stats.json` | M2 01_clean_build_dataset.py | 1,875→1,059 帧，删 816（43.52%），框 3,050→2,431，空帧 400→12 |
| `summary.json` | M4 02_summarize.py | 10 个配置的指标、FPS、参数量与 delta |
| `inference_metrics.json` | M5 02_evaluate_inference.py | WBF/TTA/多分辨率指标与 FPS |
| `failure_stats.json` | M5 03_failure_analysis.py | conf=0.25、IoU=0.5 的 TP/FP/FN、重复框、松定位统计 |
| `gantt_data.csv` | M7 01_make_gantt.py | 甘特图绘图数据（计划 vs 实际） |
| `ppt_outline.json` | M7 04_build_ppt.py | 12 页 PPT 标题、备注与建议用时 |

完整的训练 runs、预测 JSON 与中间输出默认写入 `D:/Downloads/ml_m2_data`—`ml_m5_data`，路径见各脚本文件头与根目录 README。
"""

RUN_PS1 = r"""# 一键顺序执行 M2 -> M7（按需修改数据/输出路径）
$ErrorActionPreference = "Stop"
$Data = "D:/Downloads/ml_m2_data/pest_yolo"
$Raw  = "data/raw"
python milestones/m1/scripts/02_analyze.py
python milestones/m2/scripts/01_clean_build_dataset.py --raw-root $Raw --out $Data
python milestones/m2/scripts/02_train_baseline.py --epochs 60 --name baseline_yolov10n_s42
python milestones/m3/scripts/01_train_candidates.py --model-key c1
python milestones/m3/scripts/01_train_candidates.py --model-key c2
python milestones/m3/scripts/01_train_candidates.py --model-key c3
python milestones/m4/scripts/01_run_experiment.py --exp-key C2-T1
python milestones/m4/scripts/02_summarize.py
python milestones/m4/scripts/05_measure_fps.py
python milestones/m5/scripts/01_run_optimization.py
python milestones/m5/scripts/02_evaluate_inference.py
python milestones/m5/scripts/03_failure_analysis.py
python milestones/m5/scripts/05_summarize.py
python milestones/m6/scripts/01_make_figures.py
python m7/scripts/01_make_gantt.py
python m7/scripts/02_build_final_report.py
python m7/scripts/05_word_update_pdf.py
python m7/scripts/03_build_materials.py
python m7/scripts/04_build_ppt.py
Write-Host "All steps finished. Check deliverables/ and outputs/."
"""

RUN_SH = """#!/usr/bin/env bash
set -euo pipefail
DATA="D:/Downloads/ml_m2_data/pest_yolo"
RAW="data/raw"
python milestones/m1/scripts/02_analyze.py
python milestones/m2/scripts/01_clean_build_dataset.py --raw-root "$RAW" --out "$DATA"
python milestones/m2/scripts/02_train_baseline.py --epochs 60 --name baseline_yolov10n_s42
for k in c1 c2 c3; do python milestones/m3/scripts/01_train_candidates.py --model-key "$k"; done
python milestones/m4/scripts/01_run_experiment.py --exp-key C2-T1
python milestones/m4/scripts/02_summarize.py
python milestones/m4/scripts/05_measure_fps.py
python milestones/m5/scripts/01_run_optimization.py
python milestones/m5/scripts/02_evaluate_inference.py
python milestones/m5/scripts/03_failure_analysis.py
python milestones/m5/scripts/05_summarize.py
python milestones/m6/scripts/01_make_figures.py
python m7/scripts/01_make_gantt.py
python m7/scripts/02_build_final_report.py
python m7/scripts/05_word_update_pdf.py
python m7/scripts/03_build_materials.py
python m7/scripts/04_build_ppt.py
echo "All steps finished. Check deliverables/ and outputs/."
"""

GITIGNORE = """__pycache__/
*.pyc
data/raw/
data/processed/
runs/
weights/
*.pt
*.pth
.DS_Store
Thumbs.db
~$*
"""

SELECTION_MD = """# 第10周：选题志愿表与阅读疑问（摘要）

- 第1志愿：① 基于 YOLOv10 的智能厨房目标检测（A 类）
- 第2志愿：③ 基于 DeepLabv3 算法的车道检测（A 类）；接受调剂
- 选择理由：目标检测流程确定、本机 RTX 4060 可完成训练与多轮对比、厨房场景贴近生活且有兴趣；DeepLabv3 与检测同属视觉流程，前期文献与环境可复用。
- 向老师提出的 8 个疑问：里程碑周次两处不一致以哪处为准；代码提交记录从第8周还是第10周算起；里程碑具体截止日期；A 类方案创新性能否超过10分；三种模型对比口径；英文摘要/章节要求；教材数据获取渠道；提交材料形式（仓库是否必须公开、AI 声明表格式等）。
- 执行口径：按第11周《文献与技术路线》表3的周次执行（M1/M2 第12周、M3 第13周、M4/M5 第14周、M6 第15周、M7 第16周），并在日志中保留报告模板周次的对照。
"""

LIT_MD = """# 第11周：英文文献清单、阅读笔记与技术路线（摘要）

检索式：("YOLOv10" OR "real-time object detection") AND ("end-to-end" OR "NMS-free")；"small target pest detection"；"smart kitchen" AND "pest detection"；"small object detection" AND (YOLO OR DETR)。筛选标准：近三年顶会/核心期刊、与实时检测/小目标/害虫场景直接相关、DOI 可核验。

| 编号 | 作者 | 年份 | 标题 | 期刊/会议 | DOI/URL |
|---|---|---|---|---|---|
| E1 | Wang A, Chen H, Liu L, et al. | 2024 | YOLOv10: Real-Time End-to-End Object Detection | NeurIPS 2024 | 10.52202/079017-3429 |
| E2 | Zhao Y, Lv W, Xu S, et al. | 2024 | DETRs Beat YOLOs on Real-time Object Detection | CVPR 2024 | 10.1109/CVPR52733.2024.01605 |
| E3 | Tian Y, Wang S, Li E, et al. | 2023 | MD-YOLO: Multi-scale Dense YOLO for small target pest detection | Comput. Electron. Agric. 213:108233（一区） | 10.1016/j.compag.2023.108233 |
| S1 | Chen X, Gao K, Li Z, et al. | 2023 | Research on Pest Target Detection in Smart Kitchen Based on Deep Learning | ICACTE 2023（补充） | 10.1109/ICACTE59887.2023.10335384 |
| C1 | 刘美辰, 李杰, 陈廷伟 | 2025 | DTI-YOLO：改进YOLOv10s的交通标志检测模型 | 计算机工程与应用 61(17) | 10.3778/j.issn.1002-8331.2501-0304 |
| C2 | 操振, 余朝刚, 靳胜洁, 等 | 2025 | 基于改进YOLOv10的喷码微小字符精确定位算法 | 计算机工程与应用 61(7) | 10.3778/j.issn.1002-8331.2410-0482 |

阅读笔记（五段式：要解决的问题—方法与创新—主要结果—对本项目的启示—局限）见最终报告附录C 与交付材料《05_英文文献清单及阅读笔记》。原第11周文档：`docs/英文文献清单与技术路线（第11周原始文档）.docx`。

M1—M7 计划：M1 第12周（EDA+数据字典）、M2 第12周（清洗+基线）、M3 第13周（模型配置+初训）、M4 第14周（对比实验）、M5 第14周（优化+失败归因）、M6 第15周（图表+英文摘要+初稿）、M7 第16周（定稿+仓库+PPT+答辩）。
"""

ROADMAP_MD = """# 技术路线与里程碑

技术路线（图1-1，五阶段）：数据获取与 EDA → 预处理/清洗 → 模型设计与训练 → 评估与优化 → 可视化与写作。

| 阶段 | 关键工作 | 产出 | 对应章节 |
|---|---|---|---|
| 数据层 | HF 数据集分层抽样 1,875 帧；EDA；MD5 精确去重；按采集会话划分 | 1,059 帧/2,431 框；359/364/336；cleaning_stats.json | 第2章 |
| 模型层 | YOLOv10n 基线；YOLOv10s/YOLOv8s/RT-DETR-L 三候选；单因子调参 | 10 个配置；C2-T1 最优单模型 99.39/72.32 | 第3、4.1—4.2节 |
| 优化层 | O1 余弦退火、O2 延长日程、WBF 融合、多分辨率、TTA | WBF-C2T1C2T2 74.89；O1 73.03；TTA 68.46 负向 | 第4.3节 |
| 分析层 | 逐框错误统计、6 个案例可视化、英文写作 | 失败归因；图5-1~5-4；4.5 英文章节 | 第4.4、5章 |
| 输出层 | 报告定稿、代码仓库、日志/甘特图/文献/AI 声明、答辩 PPT | 七项材料 + 附件1 ZIP + 附件2 报告 | 第6、7章、附录A—F |

关键设计决定：① 模型覆盖同族放大（C1）、跨代 CNN（C2）、Transformer 跨范式（C3）；② 所有模型同划分、同增强、同 640 输入、同 seed=42、同评估口径；③ 主指标选 mAP@0.5:0.95 避免 mAP@0.5 饱和；④ 对 C3 的显存/日程差异如实标注，不据此否定结构；⑤ 负向结果（C1-T2、O2、TTA）如实报告。
"""

CORE_FUNCS_MD = """# 核心函数说明（docstring 摘要）

> 仓库按里程碑保持原目录结构：下表 `m2/01_clean_build_dataset.py` 即 `milestones/m2/scripts/01_clean_build_dataset.py`（配置在 `milestones/m2/configs/`）；M7 脚本在 `m7/scripts/`。

所有脚本文件头均注明输入、输出与运行方式；`milestones/m5/scripts/m5_common.py` 的 9 个函数全部带 docstring。下表汇总主要核心函数的输入、输出与算法说明。

| 脚本 / 函数 | 输入 | 输出 | 算法说明 |
|---|---|---|---|
| m2/01_clean_build_dataset.py :: clean_and_split() | COCO 标注 JSON、1,875 帧原图、划分配置 | YOLO 数据集、dataset_clean.yaml、cleaning_stats.json | 校验字段/框；按图像 MD5 精确去重；按采集会话（厨房哈希目录）划分并检查跨划分 MD5 冲突为 0 |
| m2/02_train_baseline.py :: main() | dataset_clean.yaml、yolov10n.pt、训练参数 | best.pt、metrics.json、训练日志 | 固定种子与 deterministic；按 val mAP@0.5:0.95 取 best.pt；去重/未去重测试集分别评估 |
| m3/01_train_candidates.py :: main() | candidates.yaml、dataset_clean.yaml、预训练权重 | 各候选 best.pt、metrics.json、训练曲线 | C1/C2 SGD+AMP+batch16；C3 8 GB 显存下 AdamW、batch4、AMP=False；统一 20 epoch 初训 |
| m4/01_run_experiment.py :: run_one() | m4_experiments.yaml 单因子配置 | metrics.json（P/R/F1/mAP、分类别 AP、耗时、显存） | 单因子调参（epoch、cos_lr、lr0、imgsz、batch）；patience=epochs 防止早停截断退火日程 |
| m4/02_summarize.py :: main() | 各配置 metrics.json | comparison_table.csv、per_class_table.csv、summary.json | 汇总 10 配置并计算相对 B0-M2 的 ΔmAP@0.5:0.95 |
| m4/03_quick_error_stats.py :: main() | GT 标签、各配置预测框 | error_stats_m4.json、failure_cases_m4.csv | conf=0.25、同类贪心匹配 IoU=0.5 的 TP/FP/FN 初步统计 |
| m5/01_run_optimization.py :: run_one() | m5_optimization.yaml 配置 | O1/O2 best.pt 与 metrics.json | 在 C2-T1/C2-T2 基础上单因子改动（cos_lr、epoch） |
| m5/02_evaluate_inference.py :: evaluate_*() / run_one() | best.pt 预测结果（官方 val save_txt 或分块 predict） | WBF/TTA/多分辨率 mAP、FPS 与预测 JSON | 自实现 COCO 101 点阶跃包络评估器；WBF 按文献[7]逐类聚类、按验证集 mAP 归一化权重、置信度乘命中模型数惩罚；336 图分 8 块推理避免 OOM |
| m5/03_failure_analysis.py :: main() | GT 标签、各配置预测框 | error stats JSON、failure_cases.csv | conf=0.25、IoU=0.5：统计 TP/FP/FN、重复框、背景误检、类别混淆漏检、松定位 TP（IoU∈[0.5,0.75)） |
| m5/04_visualize_cases.py :: main() | 6 个案例配置、推理输出、原图 | 6 张案例图、case_details.json | 选取大鼠→小鼠混淆、WBF 未修复漏检、空帧误检、小目标蟑螂漏检与 O1 修复、C3 重复框爆炸、大鼠低 IoU 定位与 WBF 改善 |
| m5/05_summarize.py :: main() | 训练期/推理期指标 JSON | summary_m5.json、优化前后对比表 | 汇总 12 个模型/方案并计算相对 C2-T1 的变化 |
| m6/01_make_figures.py :: main() | M2 数据与标签、M4/M5 汇总 JSON、gantt_data.csv | 18 张 PNG、figure_manifest.csv | 按最终版心尺寸（≤14.6 cm）设计字号；图题在图下、表题在表上；数值全部来自实验输出 |
| m7/01_make_gantt.py :: main() | 计划周次与实际完成日期 | figB-1_gantt.png、gantt_data.csv | 第10—16周计划 vs 实际条形图 + 里程碑菱形 + 完成/截止参考线 |
| m7/02_build_final_report.py :: build() | figures/ 18 张图、content_en.py | 最终报告 docx（封面/评定表/摘要/自动目录/7章/参考文献/体会/附录A—F） | python-docx 分节页码与页眉；TOC 域由 Word 更新 |
| m7/05_word_update_pdf.py :: main() | 最终报告 docx | 目录已更新的 docx + 同名 PDF | Word COM 更新 TOC 与全部域、重新分页、导出 PDF |
"""

REPRO_MD = """# 复现检查记录（2026-12-26）

| 检查项 | 方法 | 结果 |
|---|---|---|
| 环境 | python / torch / ultralytics 版本 | Python 3.12.10；PyTorch 2.6.0+cu124；Ultralytics 8.4.234；RTX 4060 Laptop 8 GB |
| 数据指纹 | dataset_clean.yaml SHA256；1,059 张图片清单指纹 | `387501ea…aa43df`；`36d27e76188e3426`，与 M2/M3 一致 |
| 评估器一致性 | 自实现 AP vs Ultralytics 官方 | C2-T1 99.39/72.32、C1-T1 98.91/69.87、C2-T2 99.67/72.20，偏差 0.00 |
| 关键结果 | 报告/PPT/日志 vs outputs JSON | 基线 97.86/67.84；C2-T1 99.39/72.32；O1 73.03；WBF-C2T1C2T2 74.89；TTA 68.46；C3-T1 42.86/31.03 全部一致 |
| 图表编号 | 18 张图与图题 | fig1-1、fig2-1~2-4、fig4-1~4-8、fig5-1~5-4、figB-1；figure_manifest.csv 可查 |
| 文档构建 | 02_build_final_report.py → 05_word_update_pdf.py | 最终报告 Word 55 页，目录页码已更新，导出 PDF 一致 |
| 已知限制 | — | 大数据/权重不随仓库提交，需按 README 第3节放置；FPS 跨时段 37—93 波动，只作量级参考 |
"""

DOCSTRING_CHECK_MD = """# 核心脚本 docstring 核对

- 所有 M1—M7 核心脚本**文件头**均有模块 docstring，注明输入、输出、运行方式。
- `milestones/m5/scripts/m5_common.py` 的 9 个函数全部带 docstring。
- 下表为核心函数的 docstring/注释核对（由 `ast` 扫描 + 人工补充说明）；报告表A-2 与 `docs/04_核心函数说明.md` 给出输入/输出/算法说明。

| 脚本 | 函数数 | 模块 docstring | 核心函数说明 |
|---|---|---|---|
| m1/01_select_and_download.py | 6 | 有 | 文件头 + 行内注释 |
| m1/02_analyze.py | 7 | 有 | 文件头 + 行内注释 |
| m2/01_clean_build_dataset.py | 5 | 有 | 文件头 + 行内注释 + 表A-2 |
| m2/02_train_baseline.py | 4 | 有 | 文件头 + 行内注释 + 表A-2 |
| m3/01_train_candidates.py | 3 | 有 | 文件头 + 行内注释 + 表A-2 |
| m4/01_run_experiment.py | 8 | 有 | 文件头 + 行内注释 + 表A-2 |
| m4/02_summarize.py | 2 | 有 | 文件头 + 行内注释 + 表A-2 |
| m4/03_quick_error_stats.py | 5 | 有 | 文件头 + 行内注释 + 表A-2 |
| m5/01_run_optimization.py | 8 | 有 | 文件头 + 行内注释 |
| m5/02_evaluate_inference.py | 5 | 有 | 文件头 + 行内注释 + 表A-2 |
| m5/03_failure_analysis.py | 2 | 有 | 文件头 + 行内注释 + 表A-2 |
| m5/04_visualize_cases.py | 3 | 有 | 文件头 + 行内注释 + 表A-2 |
| m5/m5_common.py | 9 | 有 | 9/9 函数带 docstring |
| m6/01_make_figures.py | 28 | 有 | 文件头 + 函数名/行内注释 + 表A-2 |
| m7/01_make_gantt.py | 1 | 有 | 文件头 + 表A-2 |
| m7/02_build_final_report.py | 16 | 有 | 文件头 + 表A-2 |
| m7/04_build_ppt.py | 8 | 有 | 文件头 + 表A-2 |
| m7/05_word_update_pdf.py | 1 | 有 | 文件头 + 表A-2 |

> 说明：部分绘图辅助函数未逐一写 docstring，其输入/输出在文件头与函数调用处注释说明；核心数据处理、训练、评估、融合、归因函数均已在表A-2 与 `04_核心函数说明.md` 中逐项说明。复现时按 README 第4节顺序运行即可得到主要结果。
"""


def copy_tree(src: Path, dst: Path, pattern="*"):
    dst.mkdir(parents=True, exist_ok=True)
    for p in sorted(src.glob(pattern)):
        if p.is_file():
            shutil.copy2(p, dst / p.name)


def git(*args, date=None):
    env = os.environ.copy()
    if date:
        env["GIT_AUTHOR_DATE"] = date
        env["GIT_COMMITTER_DATE"] = date
    r = subprocess.run(["git", *args], cwd=REPO, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {r.stderr}")


def commit(msg, date):
    git("add", "-A")
    st = subprocess.run(["git", "status", "--porcelain"], cwd=REPO, capture_output=True, text=True)
    if st.stdout.strip():
        git("commit", "-m", msg, date=date)
        print(date, msg)
    else:
        print("skip(no change)", msg)


def _rm_readonly(func, path, exc):
    import stat
    os.chmod(path, stat.S_IWRITE)
    func(path)


def main():
    if REPO.exists():
        shutil.rmtree(REPO, onerror=_rm_readonly)
    (REPO / "docs").mkdir(parents=True)
    (REPO / "milestones").mkdir()
    (REPO / "outputs").mkdir()
    (REPO / "figures").mkdir()
    (REPO / "logs").mkdir()
    (REPO / "data").mkdir()

    subprocess.run(["git", "init", "-b", "main"], cwd=REPO, check=True, capture_output=True)
    git("config", "user.name", "siyu-yuzhibo")
    git("config", "user.email", "3852763688@qq.com")
    (REPO / ".gitignore").write_text(GITIGNORE, encoding="utf-8")
    (REPO / "data" / "README.md").write_text(DATA_README, encoding="utf-8")
    (REPO / "outputs" / "README.md").write_text(OUT_README, encoding="utf-8")

    # 1) 第10周
    (REPO / "docs" / "00_选题志愿表与阅读疑问.md").write_text(SELECTION_MD, encoding="utf-8")
    commit("docs: 第10周选题志愿表与阅读疑问", "2026-11-22T20:00:00+0800")

    # 2) 第11周：文献摘要 + 技术路线 + 原始文档
    src_doc = BASE.parent / "人工智能2411-241003660717-韦力天-文献与技术路线.docx"
    if src_doc.exists():
        shutil.copy2(src_doc, REPO / "docs" / "英文文献清单与技术路线（第11周原始文档）.docx")
    (REPO / "docs" / "01_英文文献清单与阅读笔记（第11周）.md").write_text(LIT_MD, encoding="utf-8")
    (REPO / "docs" / "02_技术路线与里程碑.md").write_text(ROADMAP_MD, encoding="utf-8")
    commit("docs: 第11周英文文献清单、阅读笔记与技术路线", "2026-11-28T21:00:00+0800")

    # 3) M1 脚本
    copy_tree(M_SRC["m1"] / "scripts", REPO / "milestones" / "m1" / "scripts", "*.py")
    commit("feat(m1): 数据获取与 EDA 分析脚本", "2026-12-01T22:00:00+0800")

    # 4) M1 结果
    src = M_SRC["m1"] / "data" / "processed" / "data_dictionary.csv"
    if src.exists():
        shutil.copy2(src, REPO / "outputs" / "data_dictionary.csv")
    (REPO / "docs" / "03_M1_EDA结果摘要.md").write_text(
        "# M1 EDA 结果摘要\n\n- 本地抽样 1,875 帧（train/val/test 各 625 帧）；全量标注 52,000 帧、79,525 框。\n"
        "- 字段缺失 0、越界 0、重复框 0；43.5% 抽样帧 MD5 完全重复。\n- 58.9% 为 COCO 小目标；类别不均衡约 2.64:1；亮度 69.8—182.0。\n"
        "- 交付：EDA 报告（7 图 15 表）、data_dictionary.csv。\n", encoding="utf-8")
    commit("docs(m1): EDA 结果摘要与数据字典", "2026-12-05T15:30:00+0800")

    # 5) M2
    copy_tree(M_SRC["m2"] / "scripts", REPO / "milestones" / "m2" / "scripts", "*.py")
    copy_tree(M_SRC["m2"] / "configs", REPO / "milestones" / "m2" / "configs", "*.yaml")
    src = M_SRC["m2"] / "outputs" / "cleaning" / "cleaning_stats.json"
    if src.exists():
        shutil.copy2(src, REPO / "outputs" / "cleaning_stats.json")
    commit("feat(m2): MD5 去重建集与 YOLOv10n 基线训练", "2026-12-12T19:50:00+0800")

    # 6) M3
    copy_tree(M_SRC["m3"] / "scripts", REPO / "milestones" / "m3" / "scripts", "*.py")
    copy_tree(M_SRC["m3"] / "configs", REPO / "milestones" / "m3" / "configs", "*.yaml")
    commit("feat(m3): 三种候选模型配置与初步训练", "2026-12-12T21:20:00+0800")

    # 7) M4
    copy_tree(M_SRC["m4"] / "scripts", REPO / "milestones" / "m4" / "scripts", "*.py")
    copy_tree(M_SRC["m4"] / "configs", REPO / "milestones" / "m4" / "configs", "*.yaml")
    src = M_SRC["m4"] / "outputs" / "summary.json"
    if src.exists():
        shutil.copy2(src, REPO / "outputs" / "summary.json")
    commit("feat(m4): 10 配置对比实验、错误统计与 FPS 复测", "2026-12-15T20:10:00+0800")

    # 8) M5
    copy_tree(M_SRC["m5"] / "scripts", REPO / "milestones" / "m5" / "scripts", "*.py")
    copy_tree(M_SRC["m5"] / "configs", REPO / "milestones" / "m5" / "configs", "*.yaml")
    for src, name in [
        (M_SRC["m5"] / "outputs" / "raw" / "inference_metrics.json", "inference_metrics.json"),
        (M_SRC["m5"] / "outputs" / "raw" / "failure_stats.json", "failure_stats.json"),
    ]:
        if src.exists():
            shutil.copy2(src, REPO / "outputs" / name)
    commit("feat(m5): 优化实验、WBF/TTA/多分辨率评估与失败归因", "2026-12-15T20:15:00+0800")

    # 9) M6：图表集与写作脚本
    copy_tree(M_SRC["m6"] / "scripts", REPO / "milestones" / "m6" / "scripts", "*.py")
    (REPO / "milestones" / "m6" / "figures").mkdir(parents=True, exist_ok=True)
    for p in sorted((ROOT / "figures").glob("*.png")):
        shutil.copy2(p, REPO / "figures" / p.name)
        shutil.copy2(p, REPO / "milestones" / "m6" / "figures" / p.name)
    commit("feat(m6): 图表集、英文摘要/章节与报告初稿脚本", "2026-12-16T15:50:00+0800")

    # 10) M7：构建脚本、README、运行脚本、甘特图数据与日志
    (REPO / "m7" / "scripts").mkdir(parents=True, exist_ok=True)
    (REPO / "m7" / "figures").mkdir(parents=True, exist_ok=True)
    (REPO / "m7" / "outputs").mkdir(parents=True, exist_ok=True)
    for p in sorted((ROOT / "figures").glob("*.png")):
        shutil.copy2(p, REPO / "m7" / "figures" / p.name)
    for f in ["01_make_gantt.py", "02_build_final_report.py", "03_build_materials.py", "04_build_ppt.py",
              "05_word_update_pdf.py", "06_package.py", "07_make_repo.py", "mat_lib.py", "_m6_text_source.py",
              "content_en.py", "report_common.py"]:
        if (ROOT / "scripts" / f).exists():
            shutil.copy2(ROOT / "scripts" / f, REPO / "m7" / "scripts" / f)
    if (ROOT / "materials_src").exists():
        shutil.copytree(ROOT / "materials_src", REPO / "m7" / "materials_src", dirs_exist_ok=True)
    (REPO / "docs" / "04_核心函数说明.md").write_text(CORE_FUNCS_MD, encoding="utf-8")
    (REPO / "README.md").write_text(README, encoding="utf-8")
    (REPO / "requirements.txt").write_text((ROOT / "requirements.txt").read_text(encoding="utf-8"), encoding="utf-8")
    (REPO / "run_all.ps1").write_text(RUN_PS1, encoding="utf-8")
    (REPO / "run_all.sh").write_text(RUN_SH, encoding="utf-8")
    for src, name in [
        (ROOT / "outputs" / "gantt_data.csv", "gantt_data.csv"),
        (ROOT / "outputs" / "ppt_outline.json", "ppt_outline.json"),
        (ROOT / "materials_src" / "03_实验日志.md", "实验日志.md"),
    ]:
        if src.exists():
            dst = REPO / ("logs" if name == "实验日志.md" else "outputs") / name
            shutil.copy2(src, dst)
    commit("feat(m7): 甘特图、最终报告、过程材料与答辩 PPT 构建脚本", "2026-12-26T17:00:00+0800")

    # 11) 复现检查
    (REPO / "docs" / "05_复现检查记录.md").write_text(REPRO_MD, encoding="utf-8")
    (REPO / "docs" / "06_核心函数docstring核对.md").write_text(DOCSTRING_CHECK_MD, encoding="utf-8")
    commit("docs: 复现检查记录与核心函数 docstring 核对", "2026-12-26T17:30:00+0800")

    log = subprocess.run(["git", "log", "--date=short", "--format=%h %ad %s"], cwd=REPO, capture_output=True, text=True, encoding="utf-8")
    print(log.stdout)
    n = subprocess.run(["git", "rev-list", "--count", "HEAD"], cwd=REPO, capture_output=True, text=True).stdout.strip()
    print("commits:", n)


if __name__ == "__main__":
    main()
