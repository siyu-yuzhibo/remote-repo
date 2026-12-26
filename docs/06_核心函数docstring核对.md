# 核心脚本 docstring 核对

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
