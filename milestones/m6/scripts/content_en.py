# -*- coding: utf-8 -*-
"""
M6 英文摘要与英文章节文本（与中文报告对应；供 M6 周报与报告初稿共用）
====================================================================
EN_TITLE / EN_ABSTRACT / EN_KEYWORDS / EN_SECTION / ZH_TRANSLATION
英文内容由本人根据本项目实验结果撰写，AI 仅用于语法检查与表达润色（见 AI 使用声明表）。
"""
from __future__ import annotations

EN_TITLE = ("Small-Object Pest Detection in Kitchen Scenes: A Comparative Study of YOLOv10, "
            "YOLOv8 and RT-DETR with Optimization and Failure Analysis")

EN_ABSTRACT = [
    "Pest intrusion in kitchens is a practical hygiene and food-safety hazard, and automatic detection is "
    "challenging because the targets are small, partly occluded and unevenly distributed across three "
    "classes (cockroach, mouse and rat). This report presents a complete small-object detection study "
    "built on the public synthetic dataset adR6x/pest_detection_dataset (52,000 frames, 79,525 boxes) "
    "and the YOLOv10 baseline. From 1,875 locally sampled frames, exact MD5 de-duplication removed 816 "
    "redundant frames (43.52%), leaving 1,059 frames with 2,431 boxes that were split by acquisition "
    "session into 359 training, 364 validation and 336 test frames. Exploratory analysis showed that "
    "56.4% of the cleaned boxes are COCO small objects and that all cockroach boxes are small, which "
    "motivated an input-resolution and localization-oriented evaluation based on mAP@0.5, "
    "mAP@0.5:0.95, precision, recall, F1, per-class AP, FPS and training cost under one fixed data "
    "split and evaluation protocol.",
    "Ten configurations covering YOLOv10n, YOLOv10s, YOLOv8s and RT-DETR-L were compared. The M2 "
    "YOLOv10n baseline reached 97.86% mAP@0.5 and 67.84% mAP@0.5:0.95. After single-factor tuning, "
    "YOLOv8s trained for 40 epochs at 640×640 (C2-T1) achieved the best overall result with 99.39% "
    "mAP@0.5 and 72.32% mAP@0.5:0.95, an improvement of 4.48 percentage points over the baseline, "
    "while YOLOv10s with cosine annealing (C1-T1) reached 69.87% mAP@0.5:0.95 with fewer parameters. "
    "High-resolution training at 800×800 (C2-T2) matched C2-T1 on mAP@0.5:0.95 (72.20%) with a "
    "20-epoch budget, whereas RT-DETR-L remained unstable on this small dataset.",
    "Five optimization attempts were then evaluated on C2-T1. Cosine annealing (O1) improved "
    "mAP@0.5:0.95 to 73.03%, and weighted boxes fusion (WBF) of the 640-pixel and 800-pixel YOLOv8s "
    "detectors (C2-T1+C2-T2) achieved the best result of 74.89% mAP@0.5:0.95 and 99.67% mAP@0.5, at "
    "the cost of a much lower inference speed. Test-time augmentation degraded mAP@0.5:0.95 to 68.46% "
    "and was rejected. Per-box error analysis showed that the remaining errors are dominated by loose "
    "localization at strict IoU thresholds (48–59 true positives with IoU below 0.75 for the best "
    "single models), rat-to-mouse class confusion, background false positives and, for RT-DETR-L, "
    "massive duplicate boxes. Six representative cases were visualized and attributed. The study is "
    "limited by a single random seed, a small test set (336 frames, 5 empty frames) and hardware-induced "
    "FPS variance; these limitations and the corresponding improvements are discussed for final reporting.",
]

EN_KEYWORDS = ("object detection; YOLOv10; YOLOv8; RT-DETR; small-object detection; "
               "weighted boxes fusion; failure analysis")

# 英文章节：每个元素为 (heading, [paragraphs])
EN_SECTION = [
    ("4.5.1 Experimental Setup and Evaluation Protocol", [
        "All experiments in this section use the same cleaned dataset and the same evaluation protocol as the "
        "previous milestones. The dataset contains three classes, namely cockroach (class 0), mouse (class 1) "
        "and rat (class 2). The training, validation and test splits contain 359, 364 and 336 frames with 786, "
        "862 and 783 boxes, respectively. Images are resized with a 640×640 letterbox transform by default, "
        "and the training augmentation follows the M2 configuration (Mosaic 1.0, MixUp 0.1, HSV jitter, translation "
        "0.1, scale 0.5, horizontal flip 0.5, and Mosaic disabled in the last 10 epochs). The test split is used "
        "only for final evaluation and never for model selection. The random seed is fixed at 42.",
        "Detection quality is measured by mAP@0.5 and mAP@0.5:0.95 (COCO-style 101-point interpolation), precision, "
        "recall and F1 at the maximum-F1 operating point, and per-class AP [6]. Inference speed is reported as "
        "end-to-end FPS with batch size 1, including preprocessing and post-processing. Three candidates were "
        "compared with the YOLOv10n baseline: YOLOv10s (C1), YOLOv8s (C2) and RT-DETR-L (C3). Fig. 4-1 summarizes "
        "the final metrics, and Fig. 4-2 places all configurations on a parameter–accuracy–speed plane.",
    ]),
    ("4.5.2 Comparison of Candidate Models", [
        "Table 4-2 lists the ten configurations evaluated on the test split. The 60-epoch YOLOv10n baseline (B0-M2) "
        "obtains 97.86% mAP@0.5 and 67.84% mAP@0.5:0.95 with only 2.74 M parameters. Its 20-epoch counterpart "
        "(B0-20) reaches 66.17% mAP@0.5:0.95, indicating that the epoch budget itself accounts for about 1.7 "
        "percentage points when the architecture is fixed. With the same 20-epoch budget, the larger YOLOv10s "
        "(C1-init, 68.23%) and YOLOv8s (C2-init, 67.85%) already outperform B0-20, which supports the hypothesis "
        "that additional capacity improves strict-IoU localization.",
        "After tuning, YOLOv8s trained for 40 epochs (C2-T1) gives the best overall accuracy: 99.39% mAP@0.5, "
        "72.32% mAP@0.5:0.95, 99.08% precision and 98.09% recall. It improves mAP@0.5:0.95 by 4.48 percentage "
        "points over the M2 baseline. YOLOv10s with 40 epochs and cosine annealing (C1-T1) ranks second with "
        "69.87% mAP@0.5:0.95 using 8.07 M parameters, but its maximum-F1 recall is lower (92.70%). The 800×800 "
        "YOLOv8s model trained for 20 epochs (C2-T2) reaches 72.20% mAP@0.5:0.95 and 99.52% F1, practically "
        "tying C2-T1 with half the epochs, although its native inference speed is lower and its accuracy drops "
        "to 67.77% mAP@0.5:0.95 when evaluated at 640×640. RT-DETR-L is clearly weaker: the 20-epoch model "
        "reaches only 53.55% mAP@0.5 and 28.26% mAP@0.5:0.95, and the 40-epoch model obtains 42.86% mAP@0.5 "
        "and 31.03% mAP@0.5:0.95 with an abnormal trajectory in which validation accuracy remains low for the "
        "first 20 epochs and recovers only near epoch 39. This instability prevents a conclusion about the "
        "architectural limit of transformer detectors from this single schedule [4].",
    ]),
    ("4.5.3 Preliminary Hyperparameter Tuning", [
        "Each tuning experiment changes one factor only. For YOLOv10s, extending the schedule from 20 to 40 "
        "epochs with cosine annealing (C1-T1) increases mAP@0.5:0.95 from 68.23% to 69.87% (+1.64 points), "
        "whereas doubling the initial learning rate from 0.01 to 0.02 (C1-T2) reduces it to 67.53% (−0.70 "
        "points), showing that a larger learning rate is harmful under a short linear schedule. For YOLOv8s, "
        "extending training from 20 to 40 epochs (C2-T1) brings the largest gain (+4.47 points), and raising "
        "the input resolution to 800×800 with batch size 8 (C2-T2) gives a comparable gain (+4.35 points) "
        "within 20 epochs. For RT-DETR-L, extending training to 40 epochs improves mAP@0.5:0.95 by 2.77 points "
        "but lowers mAP@0.5 by 10.69 points, because the model degenerates into a high-recall, low-precision "
        "mode. Fig. 4-3 visualizes these changes. Overall, longer schedules are consistently beneficial for "
        "the YOLO models, and higher input resolution is a promising alternative direction.",
    ]),
    ("4.5.4 Optimization Experiments", [
        "Five optimization strategies were evaluated on top of C2-T1, and the results are reported in Table 4-3 "
        "and Fig. 4-8. First, replacing the linear schedule with cosine annealing at the same 40-epoch budget "
        "(O1-cos) raises mAP@0.5:0.95 from 72.32% to 73.03% (+0.71 points) and slightly lowers F1; it is the "
        "only training-time modification with a clear positive gain. Second, extending the 800×800 schedule of "
        "C2-T2 from 20 to 40 epochs (O2-800-40ep) yields 71.86% mAP@0.5:0.95, which is 0.34 points below C2-T2 "
        "and 0.46 points below C2-T1; the higher-validation-score (0.747) and lower test score indicate that the "
        "gain does not transfer under a single seed.",
        "Third, weighted boxes fusion (WBF) [7] was applied at inference time. Fusing C2-T1 (640×640) with "
        "C1-T1 (YOLOv10s) improves mAP@0.5:0.95 to 74.35% (+2.03 points). Fusing C2-T1 with C2-T2, i.e. the "
        "same architecture at two training resolutions, gives the best result of 74.89% mAP@0.5:0.95 and "
        "99.67% mAP@0.5 (+2.57 points over C2-T1 and +7.05 points over the M2 baseline), while the inference "
        "speed decreases to about 16 FPS because two models must be evaluated. Fourth, inference at 768×768 "
        "with the unchanged C2-T1 weights improves mAP@0.5:0.95 to 73.03% (+0.71 points), whereas 800 and 960 "
        "give 72.52% and 72.28%, respectively (Fig. 4-5). Fifth, test-time augmentation (TTA) reduces "
        "mAP@0.5:0.95 to 68.46% (−3.86 points) and is therefore rejected. Fig. 4-4 summarizes the relative "
        "changes of all optimization settings with respect to C2-T1.",
    ]),
    ("4.5.5 Failure Analysis and Case Studies", [
        "A per-box analysis at a confidence threshold of 0.25 and a matching IoU of 0.5 was performed for twelve "
        "models and configurations; the main statistics are listed in Table 4-4 and Fig. 4-6, and per-class AP "
        "is shown in Fig. 4-7. For C2-T1, 41 false positives and 9 false negatives are observed: 31 false "
        "positives are rat detections on background regions, and 6 of the 9 misses are rats classified as mice. "
        "The number of true positives with IoU below 0.75 decreases from 59 for C2-T1 to 48 for the fused "
        "WBF-C2T1C2T2 model, which explains why the fusion mainly improves mAP@0.5:0.95 rather than mAP@0.5. "
        "RT-DETR-L produces 11,569 (C3-init) and 9,969 (C3-T1) false positives, of which 11,418 and 9,948 are "
        "duplicate boxes, i.e. the model predicts many overlapping boxes for the same object. The baseline "
        "B0-M2 produces one false positive on the five empty test frames.",
        "Six representative cases were visualized (Figs. 5-1 to 5-4). A rat is misclassified as a mouse by "
        "C2-T1 under 640×640 input but is recognized by C2-T2 at 800×800 (Fig. 5-2), which is consistent with "
        "the small size of the two rodents (about 29×31 and 44×42 pixels) and the class imbalance in the "
        "training set (148 rat boxes versus 447 cockroach boxes). WBF does not repair every failure: in the "
        "second case the conflicting predictions of the two models are fused into a low-confidence mouse box "
        "while the rat remains missed. A small cockroach missed by C2-T1 is recovered as a true positive "
        "(IoU = 0.678) by O1-cos, illustrating the benefit of the cosine schedule for small objects. The "
        "duplicate-box explosion of RT-DETR-L is directly visible in Fig. 5-3. Finally, two loosely localized "
        "rats (IoU 0.701 and 0.712) in C2-T1 get tighter boxes (IoU 0.726 and above 0.75) after cross-resolution "
        "fusion (Fig. 5-4), which is the main source of the mAP@0.5:0.95 gain.",
    ]),
    ("4.5.6 Summary", [
        "Taking all results together, YOLOv8s at 640×640 with a 40-epoch schedule is the strongest single model, "
        "and its combination with the 800×800 variant through WBF gives the best accuracy at the price of "
        "inference speed. YOLOv10s remains an efficient alternative with fewer parameters, while RT-DETR-L "
        "requires a more careful training recipe before a fair comparison is possible. The error analysis "
        "indicates that future work should focus on strict-IoU localization, rat samples and class confusion, "
        "empty-background false positives, and stable training of transformer detectors. Because all results "
        "are obtained with a single seed on a 336-frame test set, small differences should be interpreted with "
        "caution.",
    ]),
]

# 中文对照：与 EN_SECTION 一一对应
ZH_TRANSLATION = [
    ("4.5.1 实验设置与评估口径", [
        "本节所有实验使用与前面各里程碑相同的数据清洗结果和评估口径。数据集包含三个类别：蟑螂（类别 0）、小鼠（类别 1）和大鼠（类别 2）。"
        "训练集、验证集和测试集分别为 359、364 和 336 帧，标注框分别为 786、862 和 783 个。图像默认经 640×640 letterbox 变换，"
        "训练增强沿用 M2 配置（Mosaic 1.0、MixUp 0.1、HSV 抖动、平移 0.1、缩放 0.5、水平翻转 0.5，最后 10 个 epoch 关闭 Mosaic）。"
        "测试集只用于最终评估，不参与选模；随机种子固定为 42。",
        "检测质量采用 mAP@0.5、mAP@0.5:0.95（COCO 风格 101 点插值）、最大 F1 工作点处的精确率、召回率与 F1，以及分类别 AP 衡量 [6]。"
        "推理速度以 batch=1、包含预处理与后处理的端到端 FPS 表示。以 YOLOv10n 为基线比较三种候选模型：YOLOv10s（C1）、"
        "YOLOv8s（C2）与 RT-DETR-L（C3）。图4-1 汇总最终指标，图4-2 把全部配置放在“参数量—精度—速度”平面上。",
    ]),
    ("4.5.2 候选模型对比", [
        "表4-2 列出在测试集上评估的 10 个配置。60 epoch 的 YOLOv10n 基线（B0-M2）以仅 2.74 M 的参数量取得 97.86% mAP@0.5 和 "
        "67.84% mAP@0.5:0.95；同结构的 20 epoch 对照（B0-20）为 66.17% mAP@0.5:0.95，说明仅在结构固定时由训练预算带来的差异约为 1.7 个百分点。"
        "在相同 20 epoch 预算下，容量更大的 YOLOv10s（C1-init，68.23%）和 YOLOv8s（C2-init，67.85%）已经超过 B0-20，支持“增加容量可以改善严格 IoU 定位”的假设。",
        "调参后，训练 40 epoch 的 YOLOv8s（C2-T1）取得最好的综合精度：mAP@0.5 为 99.39%，mAP@0.5:0.95 为 72.32%，精确率为 99.08%，召回率为 98.09%，"
        "mAP@0.5:0.95 比 M2 基线高 4.48 个百分点。采用 40 epoch 余弦退火的 YOLOv10s（C1-T1）以 8.07 M 参数位居第二（mAP@0.5:0.95 为 69.87%），"
        "但其最大 F1 点召回率较低（92.70%）。以 800×800 输入训练 20 epoch 的 YOLOv8s（C2-T2）达到 72.20% mAP@0.5:0.95 和 99.52% F1，"
        "用一半的 epoch 数几乎追平 C2-T1，但其原生推理速度较低，且换回 640×640 输入时 mAP@0.5:0.95 仅为 67.77%。RT-DETR-L 明显较弱："
        "20 epoch 模型仅有 53.55% mAP@0.5 和 28.26% mAP@0.5:0.95；40 epoch 模型为 42.86% mAP@0.5 和 31.03% mAP@0.5:0.95，"
        "且训练轨迹异常——前 20 个 epoch 验证精度长期偏低，到第 39 个 epoch 才恢复。该不稳定性使得本文无法仅凭这一组日程对 Transformer 检测器的结构上限下结论 [4]。",
    ]),
    ("4.5.3 初步调参", [
        "每组调参只改变一个因子。对 YOLOv10s，把日程从 20 epoch 延长到 40 epoch 并采用余弦退火（C1-T1），使 mAP@0.5:0.95 由 68.23% 提高到 69.87%（+1.64 个百分点）；"
        "而把初始学习率由 0.01 加倍到 0.02（C1-T2）则使 mAP@0.5:0.95 降到 67.53%（−0.70 个百分点），说明在短日程线性退火下增大学习率是有害的。"
        "对 YOLOv8s，训练由 20 epoch 延长到 40 epoch（C2-T1）带来最大收益（+4.47 个百分点）；把输入分辨率提高到 800×800 并把 batch 改为 8（C2-T2）"
        "在 20 epoch 内也带来相近的收益（+4.35 个百分点）。对 RT-DETR-L，把日程延长到 40 epoch 使 mAP@0.5:0.95 提高 2.77 个百分点，但 mAP@0.5 下降 10.69 个百分点，"
        "模型退化为“高召回、低精度”状态。图4-3 展示了这些变化。总体来看，延长日程对 YOLO 系列模型一致有利，提高输入分辨率是一条有前景的替代路线。",
    ]),
    ("4.5.4 优化实验", [
        "在 C2-T1 基础上评估了五种优化策略，结果见表4-3 与图4-8。第一，在相同 40 epoch 预算下把线性退火改为余弦退火（O1-cos），使 mAP@0.5:0.95 由 72.32% 提高到 73.03%"
        "（+0.71 个百分点），F1 略降；它是唯一有明确正收益的训练期改动。第二，把 800×800 输入下 C2-T2 的日程从 20 epoch 延长到 40 epoch（O2-800-40ep），"
        "mAP@0.5:0.95 为 71.86%，比 C2-T2 低 0.34 个百分点、比 C2-T1 低 0.46 个百分点；验证集最优值（0.747）较高而测试集未提升，说明单种子下该收益未能迁移到测试集。",
        "第三，在推理期应用加权框融合（WBF）[7]。把 C2-T1（640×640）与 C1-T1（YOLOv10s）融合，mAP@0.5:0.95 提高到 74.35%（+2.03 个百分点）；"
        "把 C2-T1 与 C2-T2（同一结构、两种训练分辨率）融合取得最佳结果：mAP@0.5:0.95 为 74.89%，mAP@0.5 为 99.67%（比 C2-T1 高 2.57 个百分点，比 M2 基线高 7.05 个百分点），"
        "但需要评估两个模型，推理速度降到约 16 FPS。第四，保持 C2-T1 权重不变、以 768×768 推理，mAP@0.5:0.95 提高到 73.03%（+0.71 个百分点），"
        "800 与 960 分别为 72.52% 与 72.28%（图4-5）。第五，测试时增强（TTA）使 mAP@0.5:0.95 降到 68.46%（−3.86 个百分点），因此不采用。"
        "图4-4 汇总了各优化设置相对 C2-T1 的变化。",
    ]),
    ("4.5.5 失败分析与案例研究", [
        "对 12 个模型与方案在置信度阈值 0.25、匹配 IoU 0.5 下做了逐框分析，主要统计见表4-4 与图4-6，分类别 AP 见图4-7。C2-T1 有 41 个误检和 9 个漏检："
        "其中 31 个误检是在背景区域把目标判为大鼠，9 个漏检中有 6 个是把大鼠误判为小鼠。IoU<0.75 的真正例数量由 C2-T1 的 59 个降到融合模型 WBF-C2T1C2T2 的 48 个，"
        "这解释了融合主要提高 mAP@0.5:0.95 而不是 mAP@0.5 的原因。RT-DETR-L 的误检数分别为 11,569（C3-init）和 9,969（C3-T1），其中 11,418 和 9,948 个是重复框，"
        "即模型对同一目标输出大量重叠框。基线 B0-M2 在 5 帧空测试图像上产生 1 个误检。",
        "本文可视化并分析了 6 个典型案例（图5-1 至图5-4）。一只大鼠在 640×640 输入的 C2-T1 下被误判为小鼠，而在 800×800 的 C2-T2 下被正确识别（图5-2），"
        "这与两类鼠的框尺寸很小（约 29×31 与 44×42 像素）以及训练集类别不均衡（大鼠 148 框、蟑螂 447 框）一致。WBF 并不能修复所有失败："
        "在第二个案例中，两个模型的冲突预测被融合成低置信度的小鼠框，大鼠仍然漏检。C2-T1 漏检的一只小蟑螂被 O1-cos 以真正例找回（IoU=0.678），"
        "体现了余弦日程对小目标的帮助。RT-DETR-L 的重复框爆炸在图5-3 中清晰可见。最后，C2-T1 中两只定位偏松的大鼠（IoU 0.701 与 0.712）"
        "在跨分辨率融合后得到更紧的框（IoU 0.726 及 0.75 以上，图5-4），这是 mAP@0.5:0.95 提升的主要来源。",
    ]),
    ("4.5.6 小结", [
        "综合全部结果：640×640 输入、40 epoch 日程的 YOLOv8s 是最强的单模型，它与 800×800 变体经 WBF 融合后取得最高精度，代价是推理速度下降。"
        "YOLOv10s 仍是参数量更少的有效备选；RT-DETR-L 则需要更谨慎的训练配方后才能进行公平比较。错误分析表明，后续工作应聚焦严格 IoU 定位、"
        "大鼠样本与鼠类混淆、空背景误检，以及 Transformer 检测器的稳定训练。由于全部结果都来自单一种子与 336 帧测试集，小数级差异应谨慎解读。",
    ]),
]
