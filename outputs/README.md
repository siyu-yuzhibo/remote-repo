# outputs/ 关键结果文件

| 文件 | 来源 | 说明 |
|---|---|---|
| `cleaning_stats.json` | M2 01_clean_build_dataset.py | 1,875→1,059 帧，删 816（43.52%），框 3,050→2,431，空帧 400→12 |
| `summary.json` | M4 02_summarize.py | 10 个配置的指标、FPS、参数量与 delta |
| `inference_metrics.json` | M5 02_evaluate_inference.py | WBF/TTA/多分辨率指标与 FPS |
| `failure_stats.json` | M5 03_failure_analysis.py | conf=0.25、IoU=0.5 的 TP/FP/FN、重复框、松定位统计 |
| `gantt_data.csv` | M7 01_make_gantt.py | 甘特图绘图数据（计划 vs 实际） |
| `ppt_outline.json` | M7 04_build_ppt.py | 12 页 PPT 标题、备注与建议用时 |

完整的训练 runs、预测 JSON 与中间输出默认写入 `D:/Downloads/ml_m2_data`—`ml_m5_data`，路径见各脚本文件头与根目录 README。
