#!/usr/bin/env bash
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
