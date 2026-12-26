# 一键顺序执行 M2 -> M7（按需修改数据/输出路径）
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
