# kitchen-pest-yolov10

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
