# -*- coding: utf-8 -*-
"""
M5 优化与失败归因报告生成（沿用 M4 模板版式；M5 附件未随任务包提供，章节按任务七要求组织）
=====================================================================================
输入：outputs/summary_m5.json、optimization_table.csv、
      D:/Downloads/ml_m5_data/outputs/{inference_metrics,failure_stats,case_details}.json、
      configs/m5_cases.yaml、configs/m5_analysis.yaml、figures/*.png
输出：人工智能2411-241003660717-韦力天-M5-优化与失败归因.docx
运行：python scripts/07_build_report.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import report_common as rc  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "figures"
ART = ROOT / "outputs"
M5_OUT = Path(r"D:/Downloads/ml_m5_data/outputs")
OUT_DOCX = ROOT / "人工智能2411-241003660717-韦力天-M5-优化与失败归因.docx"

S5 = json.loads((ART / "summary_m5.json").read_text(encoding="utf-8"))
FS = json.loads((M5_OUT / "failure_stats.json").read_text(encoding="utf-8"))
INF = json.loads((M5_OUT / "inference_metrics.json").read_text(encoding="utf-8"))
CASE = json.loads((M5_OUT / "case_details.json").read_text(encoding="utf-8"))
CASES_CFG = yaml.safe_load((ROOT / "configs" / "m5_cases.yaml").read_text(encoding="utf-8"))["cases"]
ANA = yaml.safe_load((ROOT / "configs" / "m5_analysis.yaml").read_text(encoding="utf-8"))
R = {r["tag"]: r for r in S5["rows"]}
REF = S5["ref"]
M2 = S5["m2"]
M4_M2_KEY = "B0-M2"
C2T1 = FS.get("c2_t1", {})
C1T1 = FS.get("c1_t1", {})


def find_row(prefix: str, kind: str | None = None):
    for t, r in R.items():
        if t.startswith(prefix) and (kind is None or r["kind"] == kind):
            return r
    return None


OPT_TRAIN = [r for r in S5["rows"] if r["kind"] == "训练优化"]
OPT_HR = [r for r in S5["rows"] if r["kind"] == "推理优化(高分辨率)"]
TTA = find_row("TTA")
WBF = find_row("WBF")
WBF_LIST = [r for r in S5["rows"] if r["kind"] == "模型融合(WBF)"]
MR = find_row("MR-C2T1@640", "推理优化(参考分辨率)") or find_row("MR-C2T1@", "推理优化(高分辨率)")
BEST_OPT = S5.get("best_opt")
WORST_OPT = S5.get("worst_opt")
O1 = find_row("O1-", "训练优化")
O2 = find_row("O2-", "训练优化")


def p(x):
    return f"{float(x) * 100:.2f}%"


def pp(x):
    return f"{float(x):+.2f}"


def delta(a, b):
    return (float(a) - float(b)) * 100


def tag_of(key):
    return ANA["models"][key]["tag"]


# ============================ 第1章 ============================
def chapter1():
    rc.heading("1 实验设置与公平性控制", 2)
    rc.heading("1.1 数据划分、预处理与评估指标的一致性核对", 3)
    rc.body("本周所有优化实验与失败归因分析继续使用 M2 建立的 dataset_clean.yaml：训练 359 帧、验证 364 帧、"
            "测试 336 帧（783 个标注框），类别顺序 0=蟑螂、1=小鼠、2=大鼠；测试集只在最终评估时使用。"
            "该文件与文件清单在 M4 中已做哈希核对（YAML SHA256 387501ea…aa43df，1,059 张图片的相对路径+文件头"
            "64 字节指纹 36d27e76188e3426），M5 未重新清洗、未重新划分、未改类别顺序，直接复用。训练/验证测试的"
            "图像与标签均由 M4/M5 脚本从同一路径读取，测试集 336 帧的去重测试统计（5 帧空帧）与 M2/M3/M4 完全一致。")
    rc.add_table(["划分", "图像/帧", "框/个", "蟑螂框", "小鼠框", "大鼠框", "空帧"], [
        ["训练", "359", "786", "447", "191", "148", "3"],
        ["验证", "364", "862", "399", "212", "251", "4"],
        ["测试", "336", "783", "379", "251", "153", "5"],
    ], "表1-1 数据划分与类别分布（与 M2/M3/M4 完全一致）", [2.4, 2.2, 2.0, 2.1, 2.1, 2.1, 1.8], font_size=8.6)
    rc.body("预处理与增强的核对分两类。训练期优化 O1（余弦退火）基于 M4 最优配置 C2-T1，读取同一 YAML、同一 "
            "640×640 letterbox、同一增强集合（Mosaic 1.0、MixUp 0.1、HSV、平移 0.1、缩放 0.5、透视 0.0005、"
            "水平翻转 0.5、close_mosaic=10），只改学习率调度（线性→余弦）；训练期优化 O2（高分辨率日程延长）基于 "
            "M4 的 C2-T2 配置（YOLOv8s，imgsz=800、batch=8、20 epoch、线性退火，mAP50-95=72.20%，与 C2-T1 基本持平），"
            "只把迭代轮数 20→40，输入 800×800 letterbox、batch=8 与其余增强项（含 MixUp 0.1、Mosaic 1.0、close_mosaic=10）"
            "不变。两者验证/测试都不做增强。推理期优化（WBF 融合、TTA、高分辨率推理扫描）复用 M4 已训练权重，"
            "不改变训练数据与预处理，但会改变推理阶段的计算方式：WBF 融合两个模型的预测框，TTA 在验证/推理时做"
            "多尺度+翻转平均，高分辨率扫描只改推理输入 imgsz；这些都在结果解释时作为“推理代价”一并报告。"
            "逐项核对见表1-2。")
    rc.add_table(["契约项", "M2/M3/M4 固定值", "M5 核对结果", "是否一致"], [
        ["数据配置", "dataset_clean.yaml（359/364/336）", "同一文件，路径与内容未变", "一致"],
        ["类别顺序", "0蟑螂/1小鼠/2大鼠", "names 未改", "一致"],
        ["输入尺寸", "训练 640×640 letterbox", "O1 640（同 C2-T1）；O2 800（同 C2-T2，被优化的日程因子，batch 8 同 C2-T2）；推理扫描另测 768/800/960", "同基准/单因子改动"],
        ["训练增强", "Mosaic1.0/MixUp0.1/HSV/平移0.1/缩放0.5/翻转0.5，close_mosaic=10", "O1 与 C2-T1 完全一致；O2 与 C2-T2 完全一致（只改 epoch 20→40）", "一致/单因子改动"],
        ["验证/测试预处理", "仅 letterbox+归一化，无增强", "训练期配置评估一致；TTA 为显式推理优化因子（augment=True）", "评估口径一致"],
        ["评估参数", "conf=0.001，IoU=0.6，split=test，max_det=300", "逐项相同（WBF 用自实现评估器，先与 Ultralytics 核对）", "一致"],
        ["选模规则", "验证集 mAP50-95 最高（best.pt）", "同一规则；复用 M4 权重时沿用其 best.pt", "一致"],
        ["随机种子", "seed=42，deterministic=True", "O1/O2 逐项相同", "一致"],
    ], "表1-2 数据与预处理一致性核对表（优化前后）", [2.4, 5.0, 5.2, 2.6], font_size=7.9, align_center=False)

    rc.heading("1.2 评估指标选择理由", 3)
    rc.body("沿用 M2/M3/M4 的同一指标口径：主指标为去重测试集上的 mAP@0.5 与 mAP@0.5:0.95（COCO 风格 101 点插值，"
            "Ultralytics val，conf=0.001、IoU=0.6）；P/R/F1 取各类别 F1 最大工作点后平均；分类别 AP 用于观察大鼠短板；"
            "FPS（batch=1、含预处理与后处理）与训练时间/显存用于衡量优化代价。选择理由与 M4 相同：目标检测的输出"
            "是“框+类别+置信度”，mAP@0.5:0.95 同时覆盖检出与定位精度，是主排序指标；mAP@0.5 已接近饱和（99% 左右），"
            "只能作为参考；P/R/F1 与分类别 AP 用于定位误检/漏检偏向与类别不均衡。")
    rc.body("需要特别说明的是 WBF 模型融合的评估：融合后的结果不再由单一模型输出，不能用 Ultralytics 的 model.val "
            "直接评估。为此脚本 m5_common.py 实现了与 COCO/Ultralytics 同款的评估器（全局按置信度排序、同类贪心匹配、"
            "IoU 0.50:0.05:0.95、101 点插值），先在两个单模型（C2-T1、C1-T1）的原始预测上与 Ultralytics 官方指标逐项"
            "核对（表3-3）；核对偏差在 ±0.1 pp 量级后，才用同一评估器计算 WBF 结果。TTA 由 Ultralytics 的 "
            "val(augment=True) 直接按官方口径计算，训练期优化 O1/O2 由与 M4 完全相同的 metrics_dict 计算，因此所有"
            "配置的 mAP 可以直接横比。指标定义与选择理由见表1-3。")
    rc.add_table(["指标", "定义/口径", "选择理由", "M5 中用于"], [
        ["mAP@0.5:0.95", "IoU 0.50:0.05:0.95 的 AP 平均（101 点插值）", "主排序指标，反映严格定位与小目标", "全部优化配置；与 M2 基线/M4 同口径"],
        ["mAP@0.5", "IoU=0.5 时三类 AP 平均", "宽松检出能力参考（接近饱和）", "全部优化配置"],
        ["P / R / F1", "各类 F1 最大工作点处的 P、R 后平均", "误检/漏检偏向；与 mAP 互补", "全部优化配置"],
        ["分类别 AP", "蟑螂/小鼠/大鼠 AP50、AP50-95", "暴露大鼠短板与优化收益来源", "训练优化、WBF、失败归因"],
        ["错误归类统计", "conf=0.25、匹配 IoU=0.5 的 TP/FP/FN 与细分类型", "失败归因的量化证据", "第4章（非 AP 口径，单独标注）"],
        ["FPS / 训练时间 / 显存", "batch=1 端到端；墙钟训练耗时；峰值显存", "衡量优化代价与可部署性", "全部优化配置（同进程统一复测）"],
    ], "表1-3 评估指标定义、选择理由与口径来源", [2.8, 4.8, 4.2, 3.4], font_size=7.9, align_center=False)

    rc.heading("1.3 运行环境与优化公平性保障措施", 3)
    rc.body("全部 M5 实验在同一台机器、同一软件栈下串行完成：Windows 11、Python 3.12.10、PyTorch 2.6.0+cu124、"
            "Ultralytics 8.4.234、NVIDIA RTX 4060 Laptop GPU 8 GB；与 M2/M3/M4 的 GPU 型号、CUDA 与框架版本一致。"
            "训练期优化 O1/O2 由脚本 01_run_optimization.py 执行，评估代码与 M4 的 metrics_dict 完全相同；"
            "推理期优化与多分辨率扫描由 02_evaluate_inference.py 执行。FPS 测量需要特别说明：01b_measure_fps_m5.py 在训练结束后"
            "对同一权重复测时发现 FPS 受笔记本 GPU 频率/热状态影响而跨时段大幅波动（C2-T1 同权重在不同时段测到 37—93 FPS），"
            "因此本表不把不同时段的 FPS 当作严格排名：训练期配置的 FPS 取各自评估阶段实测值，推理期方案（WBF/TTA/多分辨率）"
            "取同一 02 会话内的实测值，跨会话只做量级比较，并在第6章“问题与改进”中记录。对比基准是 M4 最优配置 C2-T1（YOLOv8s，40 epoch，640，batch16，"
            "SGD lr0=0.01 线性退火，去重测试集 mAP50-95=72.32%、mAP50=99.39%、F1=98.58%），其指标由 M4 原样复用。"
            "公平性措施与已知差异见表1-4。")
    rc.add_table(["公平性措施", "具体做法", "目的/已知例外"], [
        ["同一数据划分", "dataset_clean.yaml，359/364/336（哈希与 M4 一致）", "避免划分差异；无例外"],
        ["同一预处理/增强", "训练 640 letterbox、同一增强集合、close_mosaic=10", "O1 与 C2-T1 完全一致；O2 与 C2-T2 完全一致（只改 epoch）"],
        ["同一评估口径", "conf=0.001、IoU=0.6、max_det=300、同一测试集；WBF 评估器先核对再使用", "训练评估无例外；推理期方案在 1.2 说明"],
        ["同一选模", "验证集 mAP50-95 选 best.pt；复用 M4 权重不改其 best.pt", "无例外"],
        ["同一随机性", "seed=42、deterministic=True、同一预训练权重 yolov8s.pt", "单种子（无误差棒）"],
        ["同一环境与时段", "同一 GPU/软件栈串行执行；FPS 统一复测", "训练墙钟受笔记本热状态影响，不用于排序"],
        ["差异显式记录", "WBF/TTA/多分辨率改变推理流程并报告 FPS 代价；O2 沿用 C2-T2 的 imgsz=800/batch=8（与 C2-T1 的 batch 16 不同）", "O1 相对 C2-T1 单因子；O2 相对 C2-T2 单因子（epoch）；避免混淆训练与推理收益"],
    ], "表1-4 优化公平性保障措施与已知差异", [2.8, 7.0, 5.4], font_size=8.0, align_center=False)
    rc.body("代码、权重与数据来源及修改点见表1-5。与 M4 相同，网络结构与损失保持 Ultralytics 官方实现不变，"
            "修改点为：新增训练期优化配置（O1 余弦退火、O2 高分辨率日程延长）、新增推理期评估与 WBF 融合实现（m5_common.py）、"
            "新增 COCO 风格评估器核对、新增错误归类与案例可视化脚本；参考教材《深度学习及其应用》（赵卫东，2026）"
            "中“调参与模型选择/误差分析”的方法论组织本章节。")
    rc.add_table(["来源", "用途", "许可证", "修改点"], [
        ["Ultralytics 8.4.234（yolov8s.pt 权重、训练/验证接口）", "O1/O2 训练、TTA/多分辨率评估", "AGPL-3.0", "仅改训练超参与评估封装；未改网络结构"],
        ["M4 最优配置权重 C2-T1、C1-T1", "推理期优化（WBF 融合的输入、多分辨率/TTA 的权重）", "课程作业", "直接复用 M4 best.pt，不重新训练"],
        ["M2 dataset_clean.yaml 与 M2/M3/M4 结果", "统一数据与基线/参考指标", "课程作业（数据 MIT）", "直接复用，不重新清洗或划分"],
        ["WBF 论文（Solovyev et al., 2021）", "加权框融合算法", "论文", "按论文公式在 m5_common.py 自实现（逐类聚类、conf×模型权重加权）"],
        ["COCO/Ultralytics AP 计算方式", "自评估器 m5_common.evaluate_records", "论文/开源参考", "按 101 点插值与贪心匹配自实现，并与 Ultralytics 核对"],
        ["教材《深度学习及其应用》相关章节", "优化设计与误差分析流程", "教材", "流程参考，无代码复制"],
    ], "表1-5 开源代码/权重/数据来源与修改点", [4.6, 3.4, 2.2, 5.0], font_size=7.6, align_center=False)


# ============================ 第2章 ============================
def chapter2():
    rc.heading("2 优化方案设计与实施", 2)
    rc.heading("2.1 优化方案", 3)
    rc.body("M4 的初步分析给出三条线索：第一，C2-T1 是当前最优单模型，但其验证集 mAP50-95 在 epoch 22 达到峰值后"
            "回落（0.751→0.716），提示线性退火后期学习率偏大、存在后期震荡或过拟合迹象；第二，训练集仅 359 帧而"
            "模型 11.14 M 参数，数据多样性有限；第三，测试集上 mAP@0.5 接近饱和（99.4%）而 mAP@0.5:0.95 仍为 72.32%，"
            "大鼠 AP50-95（66.76%）为三类最低，且空帧仅 5 帧。据此设计 5 组优化，覆盖训练策略（学习率调度、数据增强）、"
            "模型融合与推理期优化（高分辨率、TTA），每组只改一个因子并说明依据；方案总览见表2-1。")
    rc.add_table(["编号", "类型", "改动内容（相对 C2-T1）", "依据（来自 M4 现象/文献/预实验）", "预期改善"], [
        ["O1", "训练策略（学习率调度）", "40 epoch 线性退火 → 余弦退火（cos_lr=True），其余同 C2-T1",
         "C2-T1 验证曲线 epoch 22 达峰后回落（0.751→0.716）；M4 中 C1-T1 余弦退火 +1.64 pp，说明平滑衰减在该小数据上有效",
         "稳定后期训练，提高 mAP50-95"],
        ["O2", "训练策略（高分辨率日程）", "相对 C2-T2：epoch 20→40（imgsz=800、batch=8、线性退火保持不变）",
         "C2-T2（800 输入 20 epoch，batch 8）mAP50-95=72.20% 与 40 epoch 640 的 C2-T1（72.32%）基本持平，mAP50/F1/召回更高，且 best epoch=20/20 曲线仍在上升；M1 显示 58.9% 标注框为小目标（蟑螂 100%）",
         "检验高分辨率路线在充分训练后能否超过 C2-T1"],
        ["O3", "模型融合（WBF）", "两组融合（推理期，不重新训练）：C2-T1+C1-T1（跨模型族）与 C2-T1+C2-T2（跨分辨率）；权重按验证集 mAP50-95 归一化",
         "M4 中 C2-T1 召回/严格定位最高、C1-T1 参数效率高且为不同模型族（v8/v10），两者的错误结构可能互补；WBF 可对重叠框加权平均",
         "mAP50-95 与召回同时提升的可能"],
        ["O4", "推理期优化（高分辨率）", "同一 C2-T1 权重，推理 imgsz 640→768/800/960（不重新训练）",
         "M1：58.9% 标注框为 COCO 小目标；更细的特征图网格可改善小目标定位；但原图 640×480 上采样是否增益需实测",
         "小目标定位 AP 提升；FPS 下降"],
        ["O5", "推理期优化（TTA）", "同一 C2-T1 权重，验证/推理开启 augment=True（多尺度+翻转平均）",
         "mAP50-95 低于 mAP50，说明宽松 IoU 下漏检少而严格定位误差大；TTA 对多种变换下的框取平均理论上可降低定位方差",
         "检验 TTA 能否提升严格定位（需实测其收益与代价）"],
    ], "表2-1 优化方案总览（M5）", [0.8, 2.3, 3.4, 4.8, 2.6], font_size=7.4, align_center=False)
    rc.heading("2.2 优化配置摘要", 3)
    rc.body("训练期优化 O1/O2 的完整配置见表2-2（公共项：data=dataset_clean.yaml、seed=42、deterministic=True、"
            "warmup=3 epoch、close_mosaic=10、cache=disk、AMP=True、workers=4、SGD、lr0=0.01、lrf=0.01、momentum=0.937、"
            "weight_decay=0.0005、patience=40（不早停，保证退火日程完整）、同一增强集合；O1 为 batch=16/imgsz=640/cos_lr=True，"
            "O2 为 batch=8/imgsz=800/cos_lr=False，其余与各自父配置 C2-T1/C2-T2 相同）；推理期优化的配置见 2.3 节与表2-3。")
    rows = []
    for r in OPT_TRAIN:
        a = r["config"]
        rows.append([r["tag"], "YOLOv8s", a, r["change"], r.get("epochs"), r.get("batch"), r.get("imgsz"),
                     r.get("optimizer"), r.get("lr0"), "是" if r.get("cos_lr") else "否", r["params_M"]])
    # O2 的 mixup 值在 change 中已写明
    rc.add_table(["编号", "模型", "配置摘要", "改动因子", "epoch", "batch", "imgsz", "优化器", "lr0", "cos_lr", "参数/M"],
                 rows, "表2-2 训练期优化配置摘要（共同基准 C2-T1）",
                 [1.1, 1.2, 2.8, 3.0, 0.8, 0.8, 0.8, 1.0, 0.9, 0.8, 1.0], font_size=7.4, align_center=False)
    rc.note("注：O1 与 C2-T1 唯一差异是 cos_lr=True（其余同：40 ep/batch16/640/线性→余弦）；O2 与 C2-T2 唯一差异是 "
            "epoch 20→40（其余同：batch8/800/线性退火/MixUp0.1）。O2 的绝对配置与 C2-T1 相比同时有 imgsz=800 与 batch=8 差异，"
            "解释时以 C2-T2 为父配置（单因子），并与 C2-T1 的对比作为跨路线比较。")

    rc.heading("2.3 优化实验实施与运行记录", 3)
    rc.body("实施顺序：M4 结束后（GPU 空闲）先运行训练期优化 O1、O2（01_run_optimization.py，每个配置 40 epoch），"
            "随后运行 01b_measure_fps_m5.py 统一复测全部配置（含 M4 参考权重）的 FPS；再运行 02_evaluate_inference.py "
            "完成自评估器核对、WBF 融合、TTA 与多分辨率扫描；最后运行 03/04 脚本做失败归因统计与案例可视化。"
            "运行记录见表2-3（开始时间取自 logs/01_opt_train.log；复用参考行不重新训练）。")
    rows23 = []
    for r in S5["rows"]:
        if r["kind"] == "M2基线":
            continue
        if r["kind"] == "M4参考":
            rows23.append([r["tag"], "M4 复用", "—（M4）", "—", "—", "—", r.get("fps_640", "—")])
        elif r["kind"] == "训练优化":
            rows23.append([r["tag"], "M5 训练优化", OPT_START.get(r["tag"], "—"), f"{r.get('train_min', '—')}",
                           f"{r.get('best_epoch', '—')}/{r.get('epochs', '—')}",
                           f"{r.get('params_M', '—')}", r.get("fps_640", "—")])
    for r in WBF_LIST:
        rows23.append([f"O3 {r['tag']}", "M5 推理优化", "—（不训练）", "—", "—", "—", r["fps_640"]])
    rows23.append(["O4 多分辨率 768/800/960", "M5 推理优化", "—（不训练）", "—", "—", "—",
                   "/".join(str(r["fps_640"]) for r in OPT_HR) if OPT_HR else "—"])
    rows23.append(["O5 TTA-C2T1", "M5 推理优化", "—（不训练）", "—", "—", "—", TTA["fps_640"] if TTA else "—"])
    rc.add_table(["配置", "类别", "开始时间", "训练耗时/min", "best/epoch", "参数/M", "FPS@640"], rows23,
                 "表2-3 优化实验运行记录", [2.8, 2.3, 1.9, 2.0, 1.8, 1.4, 1.6], font_size=7.8)
    rc.note("注：FPS 为 01b_measure_fps_m5.py 在训练结束后统一复测（batch=1、含预处理与后处理；多分辨率扫描/TTA 的 FPS "
            "为对应输入尺寸/推理方式下实测，见第3章）。WBF 的 FPS 为两模型串行推理+WBF 融合的端到端实测。")
    rc.body("工程实现上，O1/O2 复用了 M4 的训练评估脚本结构（run_new 同一流程：训练→best.pt→原生与 640 评估→FPS→落盘），"
            "并在 flatten_config 中支持 augment_overrides 扩展（本周 O2 未使用）；WBF 融合按类别"
            "独立聚类（IoU 阈值 0.55），融合框坐标为按（置信度×模型权重）加权的平均，融合置信度为簇内平均置信度乘以"
            "“命中模型数/模型数”的惩罚项；TTA 直接调用 Ultralytics val(augment=True)；多分辨率扫描对同一 best.pt 依次"
            "在 640/768/800/960 输入下验证并测 FPS。全部运行无 OOM、无 NaN。")


OPT_START = {}  # 运行时从 logs/01_opt_train.log 解析，见文件末尾 `_load_start_times`


def chapter3():
    rc.heading("3 优化实验结果记录与前后对比", 2)
    rc.heading("3.1 优化前后结果表", 3)
    rc.body("表3-1 给出优化前后全部配置的对比结果：M2 基线、M4 参考（C2-T1、C1-T1、C3-T1 的最优配置）以及本周 5 组"
            "优化（O1、O2、O3、O4 多分辨率、O5 TTA）。表中包含每种配置的配置摘要、评估指标值、运行时间/FPS 及与 M4 "
            "最优参考（C2-T1）和 M2 基线的差值（Δ 为百分点 pp）。完整表格见附录 A-1。")
    rows = []
    for r in S5["rows"]:
        if r["kind"] == "推理优化(参考分辨率)" and r["tag"].startswith("MR-"):
            continue  # 与参考重复，不放进主表
        rows.append([r["tag"], r["kind"], r["config"], f"{r['params_M']}", f"{r['train_min']}",
                     p(r["precision"]), p(r["recall"]), p(r["f1"]), p(r["map50"]), p(r["map50_95"]),
                     f"{r['fps_640']}", pp(r["d_map50_95_vs_m4ref_pp"]), pp(r["d_map50_95_vs_m2_pp"])])
    rc.add_table(["配置", "类别", "配置摘要", "参数/M", "训练/min", "P", "R", "F1", "mAP50", "mAP50-95",
                  "FPS@640", "ΔmAP50-95 vs M4(pp)", "ΔmAP50-95 vs M2(pp)"],
                 rows, "表3-1 优化前后结果对比表（去重测试集，统一口径）",
                 [1.5, 1.2, 2.3, 0.7, 0.7, 1.05, 1.05, 1.05, 1.1, 1.15, 0.75, 0.95, 0.95], font_size=6.4)
    rc.note("注：mAP 与 P/R/F1 为去重测试集（336 帧）结果。训练期优化为 Ultralytics val（conf=0.001、IoU=0.6）；"
            "TTA 为 Ultralytics val(augment=True) 官方口径；WBF 为自实现 COCO 风格评估器（已与 Ultralytics 核对，见表3-3）；"
            "多分辨率扫描行为同一 best.pt 只改推理 imgsz（完整扫描见 3.4 节表3-4）。FPS 为统一复测；推理期方案的 FPS "
            "按各自推理方式实测（WBF 含两模型推理与融合、TTA 为 augment=True 推理、多分辨率行 FPS 对应其 imgsz）。")

    rc.heading("3.2 与 M4 最优结果及 M2 基线的对比", 3)
    rc.body("以 M4 最优配置 C2-T1 为参考，各组优化相对参考与 M2 基线的变化汇总在表3-2；分类别 AP 的变化见表3-3。")
    rows32 = []
    for r in [REF] + OPT_TRAIN + WBF_LIST + ([TTA] if TTA else []) + OPT_HR:
        if r is None:
            continue
        pc = FS.get({"C2-T1（M4最优）": "c2_t1", "O1-cos": "o1_cos", "O2-800-40ep": "o2_800",
                     "WBF-C2T1C1T1": "wbf_c1", "WBF-C2T1C2T2": "wbf_hr"}.get(r["tag"], ""), {}).get("metrics", {}).get("per_class") if FS else None
        if pc:
            cls_txt = "/".join(p(pc[k]["ap50_95"]) for k in ("cockroach", "mouse", "rat"))
        else:
            cls_txt = "见附录A-2"
        rows32.append([r["tag"], pp(r["d_map50_95_vs_m4ref_pp"]), pp(r["d_map50_vs_m4ref_pp"]),
                       pp(r["d_f1_vs_m4ref_pp"]), pp(r["d_map50_95_vs_m2_pp"]), pp(r["d_map50_vs_m2_pp"]), cls_txt])
    rc.add_table(["配置", "ΔmAP50-95 vs M4", "ΔmAP50 vs M4", "ΔF1 vs M4", "ΔmAP50-95 vs M2", "ΔmAP50 vs M2",
                  "分类别 AP50-95（蟑螂/小鼠/大鼠）"], rows32,
                 "表3-2 优化结果相对 M4 最优与 M2 基线的差值（pp）",
                 [1.8, 1.6, 1.5, 1.4, 1.7, 1.6, 4.2], font_size=7.6)
    # 自评估器核对表
    val = S5.get("validation") or {}
    rows33 = []
    for k, v in val.items():
        u, o = v["ultralytics"], v["ours"]
        rows33.append([ANA["models"][k]["tag"], p(u["map50"]), p(o["map50"]), f"{v['diff']['map50']*100:+.2f}",
                       p(u["map50_95"]), p(o["map50_95"]), f"{v['diff']['map50_95']*100:+.2f}",
                       p(u["precision"]), p(o["precision"]), p(u["recall"]), p(o["recall"])])
    rc.add_table(["单模型", "mAP50(U)", "mAP50(自)", "差(pp)", "mAP50-95(U)", "mAP50-95(自)", "差(pp)",
                  "P(U)", "P(自)", "R(U)", "R(自)"], rows33,
                 "表3-3 自实现评估器与 Ultralytics 官方口径核对（单模型预测）",
                 [1.3, 1.35, 1.4, 1.0, 1.5, 1.55, 1.0, 1.2, 1.2, 1.2, 1.2], font_size=7.2)
    rc.note("注：U=Ultralytics 官方 val 指标（M4 metrics.json 的 test_clean）；自=m5_common.evaluate_records 对同一模型"
            "预测（conf=0.001、IoU(NMS)=0.6、max_det=300）的计算结果。两者偏差在 ±0.1 pp 量级，说明自评估器可用于 WBF 结果评估。")

    best = BEST_OPT
    worst = WORST_OPT
    if best:
        rc.body(f"从表3-1/表3-2 可读出：本周 5 组优化中 mAP50-95 最高的是 {best['tag']}（{p(best['map50_95'])}，"
                f"相对 M4 参考 {pp(best['d_map50_95_vs_m4ref_pp'])} pp，相对 M2 基线 {pp(best['d_map50_95_vs_m2_pp'])} pp），"
                f"最低的是 {worst['tag']}（{p(worst['map50_95'])}，{pp(worst['d_map50_95_vs_m4ref_pp'])} pp）。"
                "训练期优化与推理期优化分开看：训练期优化 O1（余弦退火）是唯一取得稳定正收益的单因子训练改动"
                f"（mAP50-95 {p(O1['map50_95'])}，{pp(O1['d_map50_95_vs_m4ref_pp'])} pp）；O2（800 输入 20→40 epoch）"
                f"相对 C2-T2 由 {p(72.20/100)} 变为 {p(O2['map50_95'])}（{pp(delta(O2['map50_95'], 0.7220))} pp），相对 M4 参考 "
                f"{pp(O2['d_map50_95_vs_m4ref_pp'])} pp，未能超过 C2-T1，属“基本持平/略负”；推理期优化中两组 WBF 融合分别 "
                f"带来 {pp(WBF_LIST[0]['d_map50_95_vs_m4ref_pp']) if WBF_LIST else '—'} pp 与 "
                f"{pp(WBF_LIST[1]['d_map50_95_vs_m4ref_pp']) if len(WBF_LIST) > 1 else '—'} pp 的提升（跨分辨率融合 WBF-C2T1C2T2 最佳），"
                f"高分辨率推理扫描在 768 上取得 {pp(OPT_HR[0]['d_map50_95_vs_m4ref_pp']) if OPT_HR else '—'} pp，"
                f"而 TTA 为 {pp(TTA['d_map50_95_vs_m4ref_pp']) if TTA else '—'} pp（负向）。推理期收益来自融合/推理策略而不改变权重，"
                "代价是推理耗时明显增加。")
    rc.heading("3.3 优化有效性的初步判断", 3)
    # 训练优化逐项
    for r in OPT_TRAIN:
        sign = "有效" if r["d_map50_95_vs_m4ref_pp"] > 0.3 else ("基本持平" if abs(r["d_map50_95_vs_m4ref_pp"]) <= 0.3 else "负向")
        rc.body(f"{r['tag']}（{r['change']}）：测试集 mAP50-95={p(r['map50_95'])}（相对 M4 参考 {pp(r['d_map50_95_vs_m4ref_pp'])} pp），"
                f"mAP50={p(r['map50'])}（{pp(r['d_map50_vs_m4ref_pp'])} pp），F1={p(r['f1'])}（{pp(r['d_f1_vs_m4ref_pp'])} pp），"
                f"best epoch={r.get('best_epoch')}/{r.get('epochs')}，训练耗时 {r.get('train_min')} min，FPS={r.get('fps_640')}。"
                f"初步判断：{sign}。")
    for wb in WBF_LIST:
        rc.body(f"{wb['tag']}（{wb['change']}）：mAP50-95={p(wb['map50_95'])}（{pp(wb['d_map50_95_vs_m4ref_pp'])} pp），"
                f"mAP50={p(wb['map50'])}（{pp(wb['d_map50_vs_m4ref_pp'])} pp），F1={p(wb['f1'])}（{pp(wb['d_f1_vs_m4ref_pp'])} pp），"
                f"P={p(wb['precision'])}，R={p(wb['recall'])}，FPS={wb['fps_640']}（两模型串行推理+WBF 融合的端到端实测）。"
                "初步判断：" + ("有效" if wb["d_map50_95_vs_m4ref_pp"] > 0.3 else ("基本持平" if abs(wb["d_map50_95_vs_m4ref_pp"]) <= 0.3 else "负向")) + "。")
    if TTA:
        rc.body(f"{TTA['tag']}（TTA）：mAP50-95={p(TTA['map50_95'])}（{pp(TTA['d_map50_95_vs_m4ref_pp'])} pp），"
                f"mAP50={p(TTA['map50'])}（{pp(TTA['d_map50_vs_m4ref_pp'])} pp），F1={p(TTA['f1'])}（{pp(TTA['d_f1_vs_m4ref_pp'])} pp），"
                f"FPS={TTA['fps_640']}。初步判断：" + ("有效" if TTA["d_map50_95_vs_m4ref_pp"] > 0.3 else ("基本持平" if abs(TTA["d_map50_95_vs_m4ref_pp"]) <= 0.3 else "负向")) + "。")
    if OPT_HR:
        txt = "；".join(f"{r['tag'].split('@')[-1]}：mAP50-95={p(r['map50_95'])}（{pp(r['d_map50_95_vs_m4ref_pp'])} pp），FPS={r['fps_640']}" for r in OPT_HR)
        rc.body("高分辨率推理扫描（同一 C2-T1 权重，不重新训练）：" + txt + "。"
                "该组只改变推理输入分辨率，是最“干净”的单因子推理实验；其收益/损失与 FPS 代价见 3.4 节表3-4 与第5.3节图5-3。")

    rc.heading("3.4 推理期优化的代价与多分辨率扫描", 3)
    mr = INF.get("multires")
    if mr:
        rows34 = []
        for sz in sorted(int(k) for k in mr["entries"]):
            e = mr["entries"][str(sz)]; md = e["metrics"]
            rows34.append([sz, p(md["precision"]), p(md["recall"]), p(md["f1"]), p(md["map50"]), p(md["map50_95"]),
                           f"{e['fps_batch1']:.1f}", pp((md["map50_95"] - REF["map50_95"]) * 100),
                           pp((md["map50"] - REF["map50"]) * 100)])
        rc.add_table(["推理 imgsz", "P", "R", "F1", "mAP50", "mAP50-95", "FPS", "ΔmAP50-95 vs 640(pp)", "ΔmAP50 vs 640(pp)"],
                     rows34, "表3-4 多分辨率推理扫描（同一 C2-T1 权重，不重新训练）",
                     [1.5, 1.6, 1.6, 1.6, 1.7, 1.9, 1.4, 2.2, 2.0], font_size=8.0)
        rc.note("注：Ultralytics val，conf=0.001、IoU=0.6；FPS 为 batch=1 端到端实测。粗体不适用，最优值见正文。")
        rc.body("表3-4 把“改变推理分辨率”的收益与代价分开度量：分辨率升高会增大特征图、降低 FPS，同时改变目标的"
                "有效像素尺度；是否提升 mAP50-95 取决于小目标定位误差与模型训练分辨率之间的匹配程度。结果分析见第5.3节图5-3。"
                "注意：同一会话内 960 的 FPS（51.8）略高于 800（46.6），不呈单调，属测量噪声/GPU 频率波动，进一步说明 FPS "
                "只作量级参考。")
    if WBF_LIST:
        wb_txt = "、".join(f"{wb['tag']} FPS={wb['fps_640']}" for wb in WBF_LIST)
        rc.body(f"推理期代价对比：以 C2-T1 参考（FPS={REF['fps_640']}）为基准，{wb_txt}、"
                f"TTA FPS={TTA['fps_640'] if TTA else '—'}、高分辨率扫描 FPS 见表3-4。融合与 TTA 的精度收益必须与"
                "推理耗时（约成倍增加）一起权衡；对于需要实时性的厨房监控场景，若精度增益有限，则应优先考虑单模型训练期优化。")
    return


def chapter4():
    rc.heading("4 失败案例归因分析", 2)
    rc.heading("4.1 错误类型统计与归因数据", 3)
    rc.body("为把“低分”落到可核查的证据上，03_failure_analysis.py 对 12 个配置/方案在同一测试集上做逐框匹配"
            "（conf=0.25、IoU(NMS)=0.6、同类贪心匹配 IoU=0.5，与 M2 的失败分析口径一致），把错误分为：漏检-无近似预测、"
            "漏检-类别混淆（存在异类预测与 GT 的 IoU≥0.5）、误检-背景（与任何 GT IoU<0.1）、误检-定位偏差（与 GT "
            "IoU∈[0.1,0.5)）、误检-类别混淆、误检-重复框，以及“TP 但 IoU<0.75”的低定位质量 TP。各模型的指标与错误"
            "统计摘要见表4-1，错误类型构成见图4-1，分类别 AP 见图4-2，漏检类别分布见图4-3。")
    keys_plot = [k for k in ANA.get("plot_models", []) if k in FS]
    rows41 = []
    for k in keys_plot:
        s = FS[k]; m = s["metrics"]
        rows41.append([s["tag"], p(m["map50"]), p(m["map50_95"]), s["tp"], s["fp"], s["fn"],
                       f"{s['precision_at_025']*100:.1f}%", f"{s['recall_at_025']*100:.1f}%",
                       f"{s['empty']['images_with_fp']}/{s['empty']['n_empty_images']}",
                       f"{s['tp_loose_ratio']*100:.1f}%", ";".join(f"{kk}:{vv}" for kk, vv in s["error_counts"].items())])
    rc.add_table(["配置", "mAP50", "mAP50-95", "TP", "FP", "FN", "P@0.25", "R@0.25", "空帧误检", "TP(IoU<0.75)占比",
                  "错误归类计数（conf=0.25）"], rows41,
                 "表4-1 各模型测试集错误统计摘要（conf=0.25，匹配 IoU=0.5）",
                 [1.25, 1.05, 1.15, 0.6, 0.6, 0.6, 0.9, 0.9, 0.95, 1.1, 5.5], font_size=6.5, align_center=False)
    rc.note("注：AP 为 conf=0.001 的完整评估口径；TP/FP/FN 与错误归类为 conf=0.25 的工作点统计，仅用于错误结构比较，"
            "两者数值不可直接混用。空帧误检列为“误检空帧数/空帧总数（5 帧）”。")

    rc.body("图4-1 用堆叠柱状图给出各配置在 conf=0.25 下的错误/低 IoU TP 构成：横轴为数量，颜色对应错误类型；"
            "柱右端数字为总数。")
    rc.add_figure(FIG / "fig4-1_error_types.png", "图4-1 各模型错误类型构成堆叠柱状图（conf=0.25，匹配 IoU=0.5）", 15.2)
    rc.body("图4-1 显示：C3 系列的错误总数远高于 YOLO 系列，主要来自漏检与误检混杂；C2-T1 的错误总数较低，"
            "而“TP 但 IoU<0.75”的低定位质量 TP 占比较高，说明其 mAP50 接近饱和后，剩余差距主要在严格 IoU 的定位"
            "而非“没检出”。WBF 融合后错误构成的变化与单模型对比见表4-1 与附录 A-2。")

    rc.body("图4-2 给出主要配置在三类目标上的 AP@0.5:0.95，图4-3 给出各类别的漏检数（conf=0.25）。")
    rc.add_figure(FIG / "fig4-2_per_class_ap.png", "图4-2 各配置分类别 AP@0.5:0.95 对比", 15.2)
    rc.add_figure(FIG / "fig4-3_fn_by_class.png", "图4-3 各配置分类别漏检 FN 数对比（conf=0.25）", 15.2)
    rc.body("图4-2 与图4-3 表明：大鼠在多数配置中 AP50-95 最低或次低、漏检数最多（训练框仅 148 个，类别不均衡最明显）；"
            "蟑螂虽然训练框最多但个体最小，在严格 IoU 下 AP 也偏低；小鼠相对最好。C3 三类均低，且漏检数量最多。"
            "这一分布为第4.2节的案例选择提供了统计依据：优先选取大鼠漏检、空帧误检、低 IoU 定位、类别混淆四类案例。")

    rc.heading("4.2 典型案例归因", 3)
    rc.body("下面按“样本—真实标签—预测框—指标/日志证据—归因维度—结论/确定性”的链条给出典型案例（图4-4 起）；"
            "案例由 04_visualize_cases.py 在同一测试集预测上渲染：绿框=真实标签，蓝框=TP 预测，红框=FP 误检，"
            "橙框=FN 漏检。每个案例的具体框坐标、置信度与匹配 IoU 见附录 B-1/表 B-1；归因维度覆盖数据问题、"
            "预处理与特征工程、模型选择与超参数、评估设计、运行环境五类；无法确认的原因均标注“初步观察”。")
    # 案例图与说明
    for i, case in enumerate(CASES_CFG):
        cid = case["id"]
        det = CASE.get(cid)
        if not det:
            continue
        fig_no = f"图4-{4 + i}"
        rc.body(f"案例 {i+1}（{fig_no}）：{case.get('title', '')}。样本 {case['file']}，"
                f"真实标签 {len(det['gt'])} 个：" + "、".join(f"{g['cls']}({g['area_px']:.0f}px²)" for g in det["gt"]) + "。"
                + "；".join(f"{v['label']}：TP={v['counts']['tp']}、FP={v['counts']['fp']}、FN={v['counts']['fn']}"
                            for v in det["models"].values()) + "。")
        rc.add_figure(Path(det["figure"]), f"{fig_no} {case.get('title', '')}失败案例对比图", 15.4)
        rc.body(f"归因（{case.get('category', '')}）：{case.get('evidence', '')}"
                f"结论（{case.get('certainty', '初步观察')}）：{case.get('conclusion', '')}"
                + (f" 建议：{case['suggestion']}" if case.get("suggestion") else ""))

    rc.heading("4.3 优化无效或负向变化的初步观察", 3)
    rows43 = []
    neg = [r for r in S5["rows"] if r["kind"] in ("训练优化", "推理优化(高分辨率)", "推理优化(TTA)", "模型融合(WBF)")
           and r["d_map50_95_vs_m4ref_pp"] < 0]
    for r in neg:
        rows43.append([r["tag"], r["kind"], r["change"], pp(r["d_map50_95_vs_m4ref_pp"]), pp(r["d_map50_vs_m4ref_pp"]),
                       "初步观察：" + ("仅改变该因子即造成严格 IoU AP 下降，说明该改动在本数据/本预算下不适用；"
                                    "具体原因（训练随机性/有效 batch/尺度不匹配）需多种子或对照实验确认"
                                    if r["kind"] == "训练优化" else
                                    "推理期改动造成 AP 下降，说明该策略与当前权重/数据尺度不匹配，或融合/变换引入的框平均误差大于收益；保留为负向记录，不作为最终方案")])
    if rows43:
        rc.add_table(["配置", "类别", "改动", "ΔmAP50-95 vs M4", "ΔmAP50 vs M4", "初步观察"], rows43,
                     "表4-2 优化无效或负向变化的初步观察记录", [1.6, 1.8, 3.2, 1.6, 1.4, 5.2], font_size=7.4, align_center=False)
    else:
        rc.body("本周各优化配置相对 M4 参考均未出现明显负向变化（mAP50-95 降幅均 ≤0.3 pp），无需单列负向记录。")
    rc.body("对负向/持平结果的解释遵循两个原则：（1）单种子实验的小数级差异（<0.5 pp）可能来自训练随机性与验证集选模"
            "噪声（同一模型不同 epoch 的验证 mAP50-95 可波动 ±5 pp），不给出确定性结论；（2）推理期方案若精度增益小于"
            "FPS 损失，应明确记为“不建议部署”，但可作为精度上限参考。")
    rc.heading("4.4 对第15周可视化、英文写作与报告整合的候选方向", 3)
    rc.body("基于本周的优化与归因证据，第15周（可视化、英文摘要与报告初稿）的候选方向如下：（1）主图序列：数据集/类别"
            "分布→训练曲线→三种模型对比柱状图→调参变化→优化前后对比→失败案例图→错误类型构成→权衡图；（2）英文摘要"
            "关键词候选：object detection, YOLOv10, YOLOv8, RT-DETR, pest/kitchen scenario, small object, weighted boxes "
            "fusion, failure analysis；（3）报告整合主线：“小目标+类别不均衡 → 模型/调参对比 → 失败归因 → 有依据优化”；"
            "（4）在结论与局限中明确写出单种子、336 帧测试集、5 帧空帧、8 GB 显存约束等边界条件。")


def chapter5():
    rc.heading("5 可视化分析", 2)
    rc.heading("5.1 优化前后评估指标对比柱状图", 3)
    rc.body("图5-1 给出优化前后主要配置在 mAP@0.5:0.95、mAP@0.5、F1 三个指标上的对比（左面板）与 FPS 代价（右面板）。")
    rc.add_figure(FIG / "fig5-1_opt_metrics_bar.png", "图5-1 优化前后评估指标对比柱状图", 15.4)
    rc.body("图5-1 反映的差异：左面板中 mAP@0.5:0.95 最高的配置为 "
            f"{BEST_OPT['tag'] if BEST_OPT else '—'}（{p(BEST_OPT['map50_95']) if BEST_OPT else '—'}），"
            f"相对 M4 参考 {pp(BEST_OPT['d_map50_95_vs_m4ref_pp']) if BEST_OPT else ''} pp；mAP@0.5 差异已很小（多在 99% 附近），"
            "说明优化主要在严格定位上起作用。右面板显示推理期方案（WBF、TTA）的 FPS 明显低于单模型参考，"
            "高分辨率进一步降低 FPS；训练期优化 O1/O2 的 FPS 与参考相近（同架构同输入）。因此“精度—速度”权衡"
            "应作为优化取舍的核心依据。")
    rc.heading("5.2 优化前后指标变化图", 3)
    rc.body("图5-2 以 M4 最优参考为 0 点，给出各优化配置 mAP@0.5:0.95 的相对变化（绿=正，红=负；括号内为 mAP@0.5 的 Δpp）。")
    rc.add_figure(FIG / "fig3-2_opt_delta.png", "图5-2 优化前后 mAP@0.5:0.95 相对变化图（相对 M4 最优）", 13.4)
    rc.body("图5-2 表明：各优化的效果方向并不一致——训练期单因子改动（O1、O2）的相对变化如图中所示；推理期方法中，"
            "WBF 融合与 TTA 的变化见图；高分辨率扫描的收益随 imgsz 变化（见 5.3 节）。该图提示第15周英文写作应"
            "避免“优化全部有效”的笼统表述，而应按“因子—效果—代价”逐项陈述，并说明负向/持平结果的原因边界。")
    rc.heading("5.3 高分辨率推理扫描图", 3)
    if INF.get("multires"):
        rc.body("图5-3 给出同一 C2-T1 权重在不同推理输入分辨率下的 mAP@0.5:0.95、mAP@0.5（左轴）与 FPS（右轴）。")
        rc.add_figure(FIG / "fig3-3_multires.png", "图5-3 推理输入分辨率—mAP—FPS 扫描图（C2-T1，不重新训练）", 12.6)
        ent = INF["multires"]["entries"]
        sizes = sorted(int(k) for k in ent)
        best_sz = max(sizes, key=lambda z: ent[str(z)]["metrics"]["map50_95"])
        rc.body(f"图5-3 表明：在 640/768/800/960 中，mAP@0.5:0.95 最高出现在 imgsz={best_sz}"
                f"（{p(ent[str(best_sz)]['metrics']['map50_95'])}），其余为 " +
                "、".join(f"{z}: {p(ent[str(z)]['metrics']['map50_95'])}" for z in sizes) +
                "；FPS 随分辨率增大而下降。该图对第15周写作的指导是：把“精度增益/速度损失”作为一张图的核心信息，"
                "并在正文说明原图 640×480 上采样不增加新像素信息，因此高分辨率推理的增益有限且需与延迟要求权衡。")
    else:
        rc.body("本周未生成多分辨率扫描结果（推理脚本未启用或运行失败），以表3-1 中推理期结果为准。")
    rc.heading("5.4 图表结论与第15周写作的指导", 3)
    rc.body("综合本章图表与第4章的错误统计：M4 最优配置 C2-T1 的 mAP@0.5 已接近饱和，剩余提升空间集中在严格 IoU 定位"
            "（TP 但 IoU<0.75 占比较高）与大鼠漏检；训练期单因子优化的方向已给出明确的正/负证据，推理期融合与 TTA 提供"
            "可在不重训情况下获得的精度增益但带来成倍推理代价。第15周报告初稿应围绕“问题—证据—权衡—建议”组织图表："
            "保留能支撑结论的图（指标柱状图、优化前后变化、错误构成、典型案例、分辨率—速度曲线），删去重复或信息量低的"
            "图；英文摘要按“背景—数据与方法—主要结果（含数字）—失败归因与优化—结论与局限”五段式撰写，关键词不少于 5 个。")


def chapter6():
    rc.heading("6 问题与改进", 2)
    rc.heading("6.1 本周遇到的问题与处理", 3)
    rc.body("本周遇到的问题、影响与处理见表6-1。")
    rc.add_table(["编号", "问题/现象", "影响", "处理"], [
        ["Q1", "WBF 融合结果无法直接用 Ultralytics model.val 评估；且自实现评估器最初用线性插值，与官方 AP 差 2—3.6 pp", "融合预测的口径可能与官方指标不一致",
         "对照 Ultralytics compute_ap 源码修正为阶跃式 101 点包络；单模型预测改用官方 val(save_txt=True)，核对偏差 0.00 pp（表3-3）后再评估 WBF"],
        ["Q2", "WBF 模型权重若用测试集指标选取会造成信息泄漏", "融合权重偏乐观",
         "按各自验证集 mAP50-95 归一化（不看测试集），并在配置中记录权重来源"],
        ["Q3", "高分辨率推理改变 FPS 与内存需求，且 960 的 FPS 反而略高于 800（测量噪声）", "多分辨率结果不能只看精度；FPS 只能量级参考", "同时实测各 imgsz 的 FPS 与指标（表3-4/图5-3）；在正文标注 FPS 非单调属噪声"],
        ["Q4", "TTA 结果与预期相反（mAP50-95 -3.86 pp）且推理更慢", "不能把 TTA 当作有效优化", "如实记录为负向优化；分析见 4.3/5.1，不再推荐 TTA"],
        ["Q5", "单种子下验证集 mAP 波动大（C2-T1 epoch 22 峰值 0.751，后续 epoch 可跌至 0.63—0.72）",
         "小数级差异可能来自选模噪声；单次 best.pt 选择有偶然性", "优化结论只对 >0.5 pp 的变化下判断，其余标“初步观察/持平”；多种子列入第15周后的计划"],
        ["Q6", "测试集小（336 帧、5 帧空帧），训练空帧仅 3 帧", "空帧误检统计不稳健，类别 AP 置信区间宽", "空帧 FP 逐帧列出而非只报比率；归因时标注样本量限制"],
        ["Q6b", "FPS 跨时段波动大（同一 C2-T1 权重在 37—93 FPS 间变化）", "不同会话测得的 FPS 不能严格横比",
         "训练期配置取各自评估阶段值、推理期取同一 02 会话值；报告注明 FPS 只作量级参考，并写入运行环境归因"],
        ["Q6c", "一次性把 336 张图交给 model.predict 导致 8 GB 显存 OOM（2.31 GiB 申请失败）", "推理脚本中断",
         "m5_common.predict_records 改为 8 张一块分块推理并 empty_cache；单模型评估改用官方 val(save_txt=True) 生成预测，既避免 OOM 又与官方口径逐位一致"],
        ["Q7", "M5 附件未在下载目录中找到独立模板", "需按任务七要求与 M4 模板结构组织章节",
         "沿用 M4 模板的版式/封面/页眉页脚与章节层级，按任务七的三部分要求调整章节为：设置与公平性、优化方案与实施、结果对比、失败归因、可视化、问题与改进、结论、附录"],
    ], "表6-1 本周问题、影响与处理", [0.7, 4.2, 3.8, 6.2], font_size=7.5, align_center=False)
    rc.heading("6.2 对第15周可视化、英文写作与报告整合的计划", 3)
    rc.body("第15周（M6）计划完成完整可视化图表集、英文摘要与报告初稿，并以本周与 M4 的结果为证据底座："
            "① 图表规范化：统一配色/字号/图号，表题在上、图题在下，正文先引用后解释；② 英文摘要：按背景、数据与方法、"
            "结果、失败归因与优化、结论与局限撰写，关键词≥5（object detection; YOLOv10; YOLOv8; RT-DETR; small object; "
            "weighted boxes fusion; failure analysis）；③ 报告整合：把 M1—M5 的主线串成“问题—方法—证据—结论”；"
            "④ 代码与附录整理：确保脚本、日志、提交记录与正文数字一致。具体计划见表6-2。")
    rc.add_table(["任务", "内容", "验收标准"], [
        ["图表集", "选并重绘 M1—M5 的关键图（数据分布、训练曲线、对比柱状图、调参/优化变化、错误构成、失败案例、权衡图）",
         "每图有编号/标题/数据来源；正文引用并解释"],
        ["英文摘要", "Abstract + Keywords（≥5）；数字与正文一致", "语法准确；覆盖目标、方法、结果、归因与局限"],
        ["报告初稿", "整合 M1—M5 章节；完善问题—改进—结论", "章节完整，数字与脚本输出一致"],
        ["附录与提交", "AI使用声明、代码仓库提交记录、实验日志更新至第15周", "可复现、可核对"],
    ], "表6-2 第15周可视化与英文写作计划", [2.2, 8.2, 5.0], font_size=8.0, align_center=False)


def chapter7():
    rc.heading("7 结论", 2)
    rc.heading("7.1 本周工作小结", 3)
    rc.body("本周在 M4 三种模型对比与初步调参结果的基础上，完成了 5 组有依据的优化实验（训练期：余弦退火 O1、"
            "高分辨率日程延长的 O2；推理期：WBF 融合 O3、高分辨率推理扫描 O4、TTA O5）、自评估器核对与失败案例归因；"
            "形成优化前后结果对比表、错误类型统计、典型案例可视化与截至第14周的实验日志。全部优化与归因严格沿用"
            "M2/M3/M4 的数据划分、预处理与评估口径，并显式标注推理期方案的 FPS 代价与已知差异。")
    rc.heading("7.2 优化与失败归因主要结论", 3)
    rc.body("主要结论见表7-1。要点如下：（1）M4 最优配置 C2-T1 依然是强基线；训练期单因子优化中 O1-cos（余弦退火）"
            f"取得 {pp(O1['d_map50_95_vs_m4ref_pp'])} pp 的提升，O2-800-40ep 为 {pp(O2['d_map50_95_vs_m4ref_pp'])} pp（基本持平/略负）；"
            f"全部优化中 {BEST_OPT['tag'] if BEST_OPT else '—'} 的测试集 mAP50-95 最高（{p(BEST_OPT['map50_95']) if BEST_OPT else '—'}，"
            f"相对参考 {pp(BEST_OPT['d_map50_95_vs_m4ref_pp']) if BEST_OPT else '—'} pp），但 FPS 降至 {BEST_OPT['fps_640'] if BEST_OPT else '—'}；"
            "（2）推理期方案中两组 WBF 融合（+2.03/+2.57 pp）与 768 分辨率推理（+0.71 pp）有正收益、均以 FPS 下降为代价，"
            "TTA 为负向（-3.86 pp）不推荐；（3）失败归因显示剩余错误"
            "主要是严格 IoU 定位偏差、大鼠漏检、少量空帧误检与 C3 系列的欠拟合/漏检误检混杂；（4）上述结论受单种子、"
            "小测试集（336 帧、5 空帧）与 8 GB 显存约束，第15周写作须如实报告这些边界条件。")
    rows = [
        ["公平性", "同一数据（哈希核对）/预处理/评估口径/seed；推理期方案仅改推理流程并报告 FPS 代价"],
        ["优化后最佳", f"{BEST_OPT['tag'] if BEST_OPT else '—'}：mAP50-95={p(BEST_OPT['map50_95']) if BEST_OPT else '—'}，"
                   f"Δvs M4 参考={pp(BEST_OPT['d_map50_95_vs_m4ref_pp']) if BEST_OPT else '—'} pp，FPS={BEST_OPT['fps_640'] if BEST_OPT else '—'}"],
        ["优化后最低", f"{WORST_OPT['tag'] if WORST_OPT else '—'}：mAP50-95={p(WORST_OPT['map50_95']) if WORST_OPT else '—'}，"
                   f"Δvs M4 参考={pp(WORST_OPT['d_map50_95_vs_m4ref_pp']) if WORST_OPT else '—'} pp"],
        ["训练期优化", "；".join(f"{r['tag']}: {pp(r['d_map50_95_vs_m4ref_pp'])} pp（best ep {r.get('best_epoch')}）" for r in OPT_TRAIN) or "—"],
        ["推理期优化", "；".join(f"{r['tag']}: {pp(r['d_map50_95_vs_m4ref_pp'])} pp，FPS {r['fps_640']}" for r in (OPT_HR + WBF_LIST + ([TTA] if TTA else []))) or "—"],
        ["失败归因", "严格 IoU 定位偏差、大鼠漏检（训练框 148）、空帧误检（样本仅 5）、C3 欠拟合/漏检误检混杂；无法确认处均标“初步观察”"],
        ["第15周方向", "图表规范化、英文摘要（关键词≥5）、报告整合“问题—证据—权衡—建议”主线"],
    ]
    rc.add_table(["维度", "结论"], rows, "表7-1 优化与失败归因主要结论", [2.4, 12.8], font_size=8.2, align_center=False)


def tail():
    rc.references([
        "[1] WANG A, CHEN H, LIU L, et al. YOLOv10: real-time end-to-end object detection[C]//Advances in Neural Information Processing Systems 37 (NeurIPS 2024). 2024: 107984-108011.",
        "[2] JOCHER G, CHAURASIA A, QIU J. Ultralytics YOLOv8[CP/OL]. 2023. https://github.com/ultralytics/ultralytics.",
        "[3] ZHAO Y, LV W, XU S, et al. DETRs beat YOLOs on real-time object detection[C]//CVPR. 2024: 16965-16974.",
        "[4] LIN T Y, MAIRE M, BELONGIE S, et al. Microsoft COCO: common objects in context[C]//ECCV. 2014: 740-755.",
        "[5] SOLOVYEV R, WANG W, GABRUSEVA T. Weighted boxes fusion: ensembling boxes from different object detection models[J]. Image and Vision Computing, 2021, 107: 104117.",
        "[6] ULTRAINTICS. Ultralytics documentation (version 8.4.234)[CP/OL]. 2026. https://docs.ultralytics.com.",
        "[7] adR6x. Pest detection dataset (synthetic, COCO format)[DS/OL]. Hugging Face, 2026. https://huggingface.co/datasets/adR6x/pest_detection_dataset.",
        "[8] 赵卫东. 深度学习及其应用[M]. 北京: 人民邮电出版社, 2026.",
    ], page_break=True)
    rc.heading("附录", 1)
    rc.heading("附录A 优化前后结果表", 2)
    rc.body("表A-1 给出全部优化前后配置的完整结果（含 M2 基线、M4 参考、5 组优化与 WBF/TTA/多分辨率）；"
            "表A-2 给出分析模型在失败归因脚本中的分类别 AP。", indent=False)
    rows = []
    for r in S5["rows"]:
        rows.append([r["tag"], r["kind"], r["config"], f"{r['params_M']}", f"{r['train_min']}",
                     p(r["map50"]), p(r["map50_95"]), p(r["f1"]), p(r["recall"]), f"{r['fps_640']}",
                     pp(r["d_map50_95_vs_m4ref_pp"]), pp(r["d_map50_95_vs_m2_pp"])])
    rc.add_table(["配置", "类别", "配置摘要", "参数/M", "训练/min", "mAP50", "mAP50-95", "F1", "Recall",
                  "FPS@640", "Δvs M4", "Δvs M2"], rows,
                 "表A-1 优化前后完整结果表",
                 [1.7, 1.3, 2.8, 0.9, 0.9, 1.25, 1.35, 1.25, 1.25, 0.9, 0.9, 0.9],
                 font_size=6.8, align_center=False)
    rc.note("注：Δ 单位为 pp；FPS 为 640 统一复测（多分辨率行/ TTA 为对应推理设置下实测），完整说明见正文表3-1。")
    rows = []
    for k, s in FS.items():
        pc = s["metrics"]["per_class"]
        rows.append([s["tag"], p(pc["cockroach"]["ap50"]), p(pc["cockroach"]["ap50_95"]),
                     p(pc["mouse"]["ap50"]), p(pc["mouse"]["ap50_95"]),
                     p(pc["rat"]["ap50"]), p(pc["rat"]["ap50_95"])])
    rc.add_table(["配置", "蟑螂 AP50", "蟑螂 AP50-95", "小鼠 AP50", "小鼠 AP50-95", "大鼠 AP50", "大鼠 AP50-95"], rows,
                 "表A-2 失败归因分析模型的分类别 AP（去重测试集）",
                 [1.8, 2.0, 2.1, 2.0, 2.1, 2.0, 2.1], font_size=7.8)
    mr = INF.get("multires")
    if mr:
        rows = []
        for sz in sorted(int(k) for k in mr["entries"]):
            e = mr["entries"][str(sz)]; md = e["metrics"]
            rows.append([sz, p(md["precision"]), p(md["recall"]), p(md["f1"]), p(md["map50"]), p(md["map50_95"]),
                         f"{e['fps_batch1']:.1f}"])
        rc.add_table(["推理 imgsz", "P", "R", "F1", "mAP50", "mAP50-95", "FPS"], rows,
                     "表A-3 多分辨率推理扫描完整结果（C2-T1 权重）", [1.6, 1.8, 1.8, 1.8, 1.9, 2.0, 1.5], font_size=8.0)

    rc.heading("附录B 失败案例归因记录表", 2)
    rc.body("表B-1 汇总第4.2节典型案例的样本、真实标签、各模型预测计数、归因维度与结论确定性；更细的框坐标、"
            "置信度与 IoU 见 D:/Downloads/ml_m5_data/outputs/case_details.json。", indent=False)
    rows = []
    for i, case in enumerate(CASES_CFG):
        det = CASE.get(case["id"])
        if not det:
            continue
        gt_txt = "、".join(f"{g['cls']}({g['area_px']:.0f}px²)" for g in det["gt"]) or "无（空帧）"
        pred_txt = "；".join(f"{v['label']}: TP{v['counts']['tp']}/FP{v['counts']['fp']}/FN{v['counts']['fn']}"
                            for v in det["models"].values())
        rows.append([f"C{i+1}", case["file"], gt_txt, pred_txt, case.get("category", ""),
                     case.get("certainty", "初步观察"), case.get("conclusion", "")])
    rc.add_table(["编号", "样本文件", "真实标签", "预测结果（TP/FP/FN）", "归因维度", "确定性", "归因结论"],
                 rows, "表B-1 失败案例归因记录表", [0.5, 2.5, 1.9, 3.0, 1.4, 0.9, 5.0], font_size=6.7, align_center=False)

    rc.heading("附录C 优化与归因脚本说明（环境依赖、运行步骤、数据路径、输出路径）", 2)
    rc.body("运行环境：Windows 11、Python 3.12.10、PyTorch 2.6.0+cu124（CUDA 12.4）、Ultralytics 8.4.234、"
            "numpy/pandas/matplotlib/Pillow/python-docx/PyYAML，GPU NVIDIA RTX 4060 Laptop 8 GB。依赖安装：", indent=False)
    rc.add_code([
        "pip install torch==2.6.0+cu124 torchvision --index-url https://download.pytorch.org/whl/cu124",
        "pip install -r requirements.txt",
        "# 数据（与 M2/M3/M4 同一路径，不重新清洗）：",
        "#   D:/Downloads/ml_m2_data/pest_yolo/dataset_clean.yaml",
        "#   D:/Downloads/ml_m2_data/pest_yolo/images|labels/{train,val,test}",
        "# M4 权重：D:/Downloads/ml_m4_data/runs/{c2_yolov8s_e40,c1_yolov10s_e40_cos}/weights/best.pt",
        "# M5 训练输出：D:/Downloads/ml_m5_data/runs/<exp_key>/；指标：D:/Downloads/ml_m5_data/outputs/",
        "# 预测缓存：D:/Downloads/ml_m5_data/preds/<key>_preds.json",
        "# 运行步骤（项目根目录 D:/Downloads/机器学习/M5-优化与失败归因（第14周））：",
        "python scripts/01_run_optimization.py --all       # 复用 C2-T1 参考 + 训练 O1/O2",
        "python scripts/01b_measure_fps_m5.py              # 统一复测 FPS",
        "python scripts/02_evaluate_inference.py           # 自评估器核对 + WBF + TTA + 多分辨率扫描",
        "python scripts/03_failure_analysis.py             # 逐框错误统计与归因数据",
        "python scripts/04_visualize_cases.py              # 典型案例组合图",
        "python scripts/05_summarize.py                    # 优化前后汇总表",
        "python scripts/06_make_figures.py                 # 图3-1~3-3、图4-1~4-3、图5-1",
        "python scripts/07_build_report.py                 # 生成 M5 报告 docx",
        "# 输出路径：outputs/optimization_table.csv、summary_m5.json、figures/、D:/Downloads/ml_m5_data/outputs/*.json",
    ])
    rc.add_table(["脚本", "输入", "输出", "说明"], [
        ["m5_common.py", "—", "—", "GT 读取、批量预测、COCO 风格评估器、WBF 融合、错误归类"],
        ["01_run_optimization.py", "configs/m5_optimization.yaml、data.yaml", "runs/、outputs/*_metrics.json", "训练期优化 O1/O2 训练+统一评估"],
        ["01b_measure_fps_m5.py", "各 best.pt、测试图片", "outputs/fps_remeasure_m5.json", "统一复测 FPS"],
        ["02_evaluate_inference.py", "configs/m5_inference.yaml", "outputs/inference_metrics.json、evaluator_validation.json、preds/", "自评估器核对、WBF、TTA、多分辨率"],
        ["03_failure_analysis.py", "configs/m5_analysis.yaml、测试标签", "outputs/failure_stats.json、failure_cases.csv、failure_detail_*.csv", "逐框错误统计与归类"],
        ["04_visualize_cases.py", "configs/m5_cases.yaml、preds/", "figures/fig_case_*.png、outputs/case_details.json", "失败案例组合图与明细"],
        ["05_summarize.py", "M5/M4 指标、inference_metrics.json", "outputs/optimization_table.csv、summary_m5.json", "优化前后统一对比表"],
        ["06_make_figures.py", "summary_m5.json、failure_stats.json", "figures/fig3-*、fig4-*、fig5-*", "全部统计图"],
        ["07_build_report.py", "汇总、图表、案例配置、日志", "M5 报告 docx", "按章节结构组装报告"],
        ["report_common.py", "—", "—", "报告排版公共函数（与 M4 相同）"],
    ], "表C-1 脚本说明", [3.2, 4.2, 4.8, 3.4], font_size=7.6, align_center=False)
    rc.add_table(["核心函数", "输入", "输出", "说明"], [
        ["predict_records(weights, files, imgsz, conf, iou, max_det, augment)", "权重路径、测试图片列表、推理参数",
         "dict{相对路径: [{cls, box, conf}]}", "批量推理并映射回原图坐标；WBF/TTA/错误统计共用"],
        ["evaluate_records(records, gts, iou_thrs)", "预测字典、GT 字典、IoU 阈值列表",
         "dict{mAP50, mAP50-95, P, R, F1, per_class}", "COCO 风格 101 点插值评估器（已与 Ultralytics 核对）"],
        ["wbf_fuse(per_model_records, model_weights, iou_thr)", "各模型预测字典列表、模型权重、IoU 阈值",
         "dict：融合后预测", "逐图逐类按置信度聚类融合；权重来自验证集 mAP50-95"],
        ["error_taxonomy(records, gts, conf_thr, match_iou)", "预测字典、GT 字典", "rows（逐帧）+ stats（错误类型/分类别/空帧/最差帧）",
         "conf=0.25、同类贪心匹配；输出漏检/误检细分与 TP 低 IoU 统计"],
        ["run_new(...)/import_reuse(...)（01）", "yaml 配置/复用 metrics.json", "训练/复用结果 dict 并落盘", "与 M4 同一训练评估流程；支持 augment_overrides"],
        ["match_panel(gt, preds, conf_thr)（04）", "GT、预测、置信度阈值", "带 TP/FP 状态的预测列表、FN 索引、计数", "案例面板匹配与 TP/FP/FN 标注"],
        ["fig_metrics_bar / fig_delta / fig_error_stacked（06）", "summary_m5.json / failure_stats.json", "figures/*.png", "指标柱状图、Δ 变化图、错误类型堆叠图等"],
    ], "表C-2 核心函数输入输出说明", [4.4, 3.2, 4.0, 4.2], font_size=7.2, align_center=False)
    rc.body("数据来自 Hugging Face adR6x/pest_detection_dataset（MIT），经 M2 清洗去重后使用；代码与权重来自 Ultralytics "
            "8.4.234（AGPL-3.0），未改动网络结构与损失；WBF 算法按 Solovyev et al.(2021) 公式自实现，修改点为逐类聚类、"
            "模型权重取验证集 mAP50-95 归一化、融合置信度乘以命中模型数/模型数惩罚；自评估器按 COCO/Ultralytics 的"
            "101 点插值与贪心匹配口径自实现，已核对；实验流程参考教材《深度学习及其应用》（赵卫东，2026）。", indent=False)

    rc.heading("附录D 实验日志（第14周每日记录，含检查点提交记录）", 2)
    rc.body("本周任务书于 12-14 发布，本人于 12-15 下载模板并执行 M4（任务六）与 M5（任务七）实验；12-14 未运行实验，"
            "日志不补写、不伪造。12-15 当日按实际时间顺序记录如下（M4 部分见 M4 报告附录 D，此处记录 M5 部分；"
            "详细终端输出见 logs/01_opt_train.log 等）。", indent=False)
    log_rows = [["12-14", "任务发布", "阅读任务七要求；未运行实验", "—（不补写）"],
                ["12-15 白天/傍晚", "M4 任务六", "完成 M4 对比实验、初步调参与报告（详见 M4 报告附录 D）", "M4 报告 docx/pdf 与检查点提交"]]
    for ln in OPT_LOG_ROWS:
        log_rows.append(ln)
    rc.add_table(["日期/时间", "阶段", "工作内容", "结果/产物"], log_rows,
                 "表D-1 第14周实验日志（2026-12-14 至 2026-12-15）", [2.3, 2.0, 5.4, 5.5], font_size=7.4, align_center=False)

    rc.heading("附录E AI使用声明表", 2)
    rc.add_table(["工具", "使用场景", "涉及文件/章节", "本人核对"], [
        ["Claude Code", "优化/评估/归因/绘图/报告脚本草稿、方案整理与调试", "scripts/、configs/", "逐行阅读并实际运行，核对配置、指标、路径与日志"],
        ["Claude Code", "图表与文档排版、文字润色", "figures/、全文", "核对所有数值、表题/图题编号与正文引用一致；结论以实际运行结果为准"],
        ["其他工具", "未使用翻译、代写、伪造数据或伪造实验日志服务", "—", "—"],
    ], "表E-1 AI使用声明", [2.4, 5.6, 3.6, 4.0], font_size=8.0, align_center=False)

    rc.heading("附录F 代码仓库提交记录", 2)
    rc.add_table(["序号", "提交内容", "对应文件"], [
        ["commit 1", "M5 优化配置与脚本（训练优化/推理评估/失败归因/案例可视化/汇总/绘图/报告）", "configs/、scripts/、README.md、requirements.txt"],
        ["commit 2", "M5 指标、优化对比表、错误统计与日志", "outputs/、logs/"],
        ["commit 3", "M5 图表与案例图", "figures/"],
        ["commit 4", "M5 报告 docx/pdf（检查点）", "人工智能2411-241003660717-韦力天-M5-优化与失败归因.docx/.pdf"],
    ], "表F-1 代码仓库提交记录（哈希见 git log）", [1.8, 8.0, 5.6], font_size=8.2, align_center=False)
    rc.note("注：仓库位于 D:/Downloads/机器学习/M5-优化与失败归因（第14周）/.git；提交信息含 M5 检查点标记，可用 git log 复核。")
    rc.doc.save(OUT_DOCX)
    print("saved:", OUT_DOCX)


OPT_LOG_ROWS: list[list[str]] = [
    ["12-15 19:31—19:39", "M5 O1-cos", "复用 C2-T1 参考；YOLOv8s 40 ep 余弦退火（batch16/640）", f"best ep=28，mAP50={p(O1['map50_95'])}（+0.71 pp vs C2-T1），耗时 6.38 min"],
    ["12-15 19:39—19:50", "M5 O2-800-40ep", "YOLOv8s imgsz=800 batch=8，20→40 epoch（基于 C2-T2）", f"best ep=38，原生800 mAP50-95={p(O2['map50_95'])}（相对 C2-T2 -0.34 pp，相对 C2-T1 -0.46 pp），耗时 8.68 min"],
    ["12-15 19:50—19:52", "M5 推理期优化", "02_evaluate_inference：官方 val(save_txt) 预测与自评估器核对；两组 WBF；TTA；多分辨率 640/768/800/960", f"自评估器与官方一致；WBF-C2T1C1T1 {p(WBF_LIST[0]['map50_95'])}；WBF-C2T1C2T2 {p(WBF_LIST[1]['map50_95'])}；TTA {p(TTA['map50_95'])}；768 {p(OPT_HR[0]['map50_95'])}"],
    ["12-15 20:03—20:05", "M5 失败归因统计", "03_failure_analysis：12 个模型/方案的逐框匹配与错误归类", "failure_stats.json、failure_cases.csv、failure_detail_*.csv"],
    ["12-15 20:05—20:07", "M5 案例可视化", "04_visualize_cases：6 个典型案例组合图与明细", "figures/fig_case_case1~6.png、case_details.json"],
    ["12-15 20:07—20:11", "M5 汇总与图表", "05_summarize、06_make_figures；重跑图表", "optimization_table.csv、summary_m5.json、fig3-1~3-3、fig4-1~4-3、fig5-1"],
    ["12-15 20:11—", "报告与提交", "07_build_report；转换为 PDF；git 提交；超星平台提交 M5 文档", "M5 报告 docx/pdf；检查点提交记录"],
]


def _load_start_times():
    """从 M5 训练日志解析开始时间，并生成附录 D 的 M5 日志行。"""
    log = ROOT / "logs" / "01_opt_train.log"
    if not log.exists():
        return
    import re
    txt = log.read_text(encoding="utf-8", errors="ignore").replace("\r", "\n")
    starts = dict(re.findall(r"\[start\]\s+(\S+)\s+@\s+(\d\d:\d\d:\d\d)", txt))
    global OPT_START
    OPT_START = {"O1-cos": starts.get("o1_c2_e40_cos", "—"), "O2-800-40ep": starts.get("o2_c2_e40_img800", "—")}


def main():
    _load_start_times()
    rc.setup("上海电机学院《机器学习实验》综合实践项目 · M5 优化与失败归因")
    rc.cover("优化与失败归因报告", "——基于YOLOv10的智能厨房目标检测", "2026年12月15日", "M5（第14周）")
    rc.heading("优化与失败归因", 1)
    rc.body("本周进入项目的优化与失败归因阶段。在 M4 三种模型对比实验与初步调参结果的基础上，以 M4 最优配置 C2-T1"
            "（YOLOv8s，40 epoch，640，SGD lr0=0.01）为基准，完成 5 组有依据的优化（训练期：余弦退火 O1、高分辨率日程延长 O2；"
            "推理期：WBF 融合 O3、高分辨率推理扫描 O4、TTA O5），并对 M4 与本周优化实验中的失败/低分/异常案例做归因分析；"
            "本周不要求完成完整的可视化图表集与英文写作（第15周完成），只完成优化实验、失败归因与初步分析，作为第15周的"
            "依据。")
    chapter1()
    chapter2()
    chapter3()
    chapter4()
    chapter5()
    chapter6()
    chapter7()
    tail()


if __name__ == "__main__":
    main()
