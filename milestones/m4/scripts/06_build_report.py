# -*- coding: utf-8 -*-
"""
M4 对比实验报告生成（按 M4 模板章节结构）
=========================================
输入：outputs/comparison_table.csv、per_class_table.csv、summary.json、error_stats_m4.json、
      fps_remeasure.json、figures/*.png、logs/实验日志.md（人工整理）
输出：人工智能2411-241003660717-韦力天-M4-对比实验.docx
运行：python scripts/06_build_report.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import report_common as rc  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "figures"
ART = ROOT / "outputs"
OUT_DOCX = ROOT / "人工智能2411-241003660717-韦力天-M4-对比实验.docx"

S = json.loads((ART / "summary.json").read_text(encoding="utf-8"))
DF = pd.read_csv(ART / "comparison_table.csv")
PC = pd.read_csv(ART / "per_class_table.csv")
ERR = json.loads((ART / "error_stats_m4.json").read_text(encoding="utf-8"))
BY = {r["exp_key"]: r for r in S["rows"]}
PCT = {r["tag"]: r for r in S["rows"]}
PCC = {r["tag"]: r for r in S["per_class"]}
BASE = S["baseline_m2"]
B020 = S["b0_same_budget"]
BEST = S["best_per_model"]
INIT = S["init_per_model"]
OV_BEST = S["best_overall"]
OV_WORST = S["worst_overall"]
BEST50 = S["best_map50"]
C1I, C1T1, C1T2 = PCT["C1-init"], PCT["C1-T1"], PCT["C1-T2"]
C2I, C2T1, C2T2 = PCT["C2-init"], PCT["C2-T1"], PCT["C2-T2"]
C3I, C3T1 = PCT["C3-init"], PCT["C3-T1"]
B0M2, B020 = PCT["B0-M2"], PCT["B0-20"]
C1B, C2B, C3B = BEST["YOLOv10s"], BEST["YOLOv8s"], BEST["RT-DETR-L"]

# 运行开始时间（取自 logs/01_train_all.log 的 [start] 行）
START = {"B0-20": "18:19:18", "C1-T1": "18:21:49", "C1-T2": "18:27:39",
         "C2-T1": "18:32:08", "C2-T2": "18:39:22", "C3-T1": "18:45:37"}


def p(x):
    return f"{x * 100:.2f}%"


def pp(x):
    return f"{x:+.2f}"


def delta(a, b):
    return (a - b) * 100


def g(tag, col):
    return PCT[tag][col]


def build():
    rc.setup("上海电机学院《机器学习实验》综合实践项目 · M4 对比实验")
    rc.cover("对比实验报告", "——基于YOLOv10的智能厨房目标检测", "2026年12月15日", "M4（第14周）")
    rc.heading("对比实验", 1)
    rc.body("本周进入对比实验阶段。在 M2 基线（YOLOv10n，60 epoch）与 M3 三种候选模型（C1 YOLOv10s、"
            "C2 YOLOv8s、C3 RT-DETR-L，20 epoch 初步训练）的基础上，本周在完全相同的数据划分、预处理流程和评估口径下，"
            "补充同预算基线对照、完成三种模型的对比实验与逐模型初步调参，并对结果做初步分析；"
            "深入的优化实验与失败归因留待任务七（M5）完成。")

    # ================= 1 =================
    rc.heading("1 实验设置与公平性控制", 2)
    rc.heading("1.1 数据划分、预处理与评估指标的一致性核对", 3)
    rc.body("本周不重新清洗数据、不重新划分、不修改增强参数。数据仍为 M2 生成的 dataset_clean.yaml："
            "训练 359 帧、验证 364 帧、测试 336 帧，三个划分按采集任务（厨房场景哈希目录）隔离；"
            "类别顺序 0=蟑螂、1=小鼠、2=大鼠。测试集只在最终评估时使用，不参与选模或调参。"
            "为证明与 M2、M3 使用的是同一份数据，对 dataset_clean.yaml 计算了 SHA256，"
            "并对待核对的文件清单（三个划分全部 1,059 张图片的相对路径+文件头 64 字节）计算指纹："
            "YAML 哈希 387501ea…aa43df，文件清单指纹 36d27e76188e3426，与 M2/M3 记录一致。")
    rc.add_table(["划分", "图像/帧", "框/个", "蟑螂框", "小鼠框", "大鼠框", "空帧"], [
        ["训练", "359", "786", "447", "191", "148", "3"],
        ["验证", "364", "862", "399", "212", "251", "4"],
        ["测试", "336", "783", "379", "251", "153", "5"],
    ], "表1-1 数据划分与类别分布（与 M2/M3 完全一致）", [2.4, 2.2, 2.0, 2.1, 2.1, 2.1, 1.8], font_size=8.6)
    rc.body("预处理流程逐项核对如下：所有模型读取同一 dataset_clean.yaml；训练输入经 RGB→letterbox 到 640×640"
            "（默认实验）并 /255 归一化；训练增强统一为 Mosaic 1.0、MixUp 0.1、HSV(h=0.015,s=0.5,v=0.35)、"
            "平移 0.1、缩放 0.5、透视 0.0005、水平翻转 0.5，最后 10 个 epoch 关闭 Mosaic；验证/测试分支不做增强、"
            "不做 TTA；best.pt 一律按验证集 mAP@0.5:0.95 选择。唯一显式改变的预处理项是 C2-T2 的输入尺寸 640→800"
            "（调参因子本身），其影响在第4章单独讨论。")
    rc.add_table(["契约项", "M2/M3 固定值", "M4 核对结果", "是否一致"], [
        ["数据配置", "dataset_clean.yaml", "同一文件，SHA256 一致", "一致"],
        ["类别顺序", "0蟑螂/1小鼠/2大鼠", "同一 YAML，names 未改", "一致"],
        ["输入尺寸", "640×640 letterbox，填充114", "除 C2-T2（800）外均为 640", "一致（C2-T2 为调参因子）"],
        ["训练增强", "Mosaic1.0/MixUp0.1/HSV/平移0.1/缩放0.5/翻转0.5", "逐项相同，close_mosaic=10", "一致"],
        ["验证/测试预处理", "仅 letterbox+归一化，无增强", "同一 val 接口，无 TTA", "一致"],
        ["评估参数", "conf=0.001，IoU=0.6，split=test", "逐项相同", "一致"],
        ["选模规则", "验证集 mAP50-95 最高", "同一规则（best.pt）", "一致"],
        ["随机种子", "seed=42，deterministic=True", "逐项相同", "一致"],
    ], "表1-2 数据与预处理一致性核对表", [2.6, 5.2, 4.6, 2.8], font_size=8.2, align_center=False)

    rc.heading("1.2 评估指标选择理由", 3)
    rc.body("本任务是三类别目标检测，输出是“框的位置+类别+置信度”，不能使用分类任务的 Accuracy。"
            "主指标沿用 M2 基线与 M3 初步训练的同一口径：mAP@0.5 与 mAP@0.5:0.95（COCO 风格 101 点插值，"
            "Ultralytics val 计算，conf=0.001、IoU=0.6）。mAP@0.5 衡量“框大致盖住目标”的检出能力；"
            "mAP@0.5:0.95 在 0.50—0.95 十个 IoU 阈值上取平均，能区分定位精度，是本项目排序的主指标，"
            "也对应 M2 的关键限制“mAP@0.5:0.95 只有 67.84%”。Precision/Recall/F1 取各类别 F1 最大工作点后平均"
            "（Ultralytics 的 mp/mr 口径），用于观察误检与漏检的偏向；分类别 AP 用于暴露类别不均衡"
            "（大鼠训练框仅 148 个）；FPS（batch=1、640 输入、含预处理与后处理）与参数量、训练时间、显存峰值"
            "用于评价部署代价与实验代价。指标定义与选择理由见表1-3。")
    rc.add_table(["指标", "定义/口径", "选择理由", "与 M2/M3 是否同口径"], [
        ["mAP@0.5", "IoU=0.5 时三类 AP 平均，101 点插值", "检验目标是否被检出，宽松定位", "是"],
        ["mAP@0.5:0.95", "IoU=0.50:0.05:0.95 的 AP 平均", "主排序指标；反映小目标与严格定位精度", "是"],
        ["P / R / F1", "各类 F1 最大点处的 P、R 后求平均", "误检/漏检偏向；与 mAP 互补", "是"],
        ["分类别 AP", "蟑螂/小鼠/大鼠 的 AP50 与 AP50-95", "暴露类别不均衡与大鼠召回问题", "是"],
        ["FPS", "batch=1、640 输入、测 60 帧", "部署可行性；速度—精度权衡", "是（本周统一复测）"],
        ["参数量/训练时间/显存", "模型参数、墙钟训练耗时、峰值显存", "评价代价与可复现性", "是"],
    ], "表1-3 评估指标定义、选择理由与口径来源", [2.6, 5.0, 5.6, 2.2], font_size=8.0, align_center=False)

    rc.heading("1.3 运行环境与对比公平性保障措施", 3)
    rc.body("全部实验在同一台机器、同一软件栈下串行完成：Windows 11、Python 3.12.10、PyTorch 2.6.0+cu124、"
            "Ultralytics 8.4.234、NVIDIA RTX 4060 Laptop GPU 8 GB，CPU 为 Intel64 Family 6 Model 183。"
            "M2 基线、M3 初始配置与本周调参实验的 GPU 型号、驱动、CUDA、框架版本一致；"
            "M2/M3 结果直接复用（不重复训练），复用项在 provenance 字段中记录了来源 JSON；"
            "所有新训练均为 M4 当日同一会话串行执行，没有并行占用显存。")
    rc.body("公平性从六个层面保障：（1）数据层：同一 YAML、同一文件清单（哈希核对）、测试集不参与训练/选模；"
            "（2）预处理层：同一 letterbox/增强/close_mosaic；（3）评价层：同一指标实现（metrics_dict 与 M2/M3 相同）、"
            "同一 conf=0.001/IoU=0.6、同一测试集；（4）随机性：seed=42、deterministic=True、同一预训练权重；"
            "（5）运行环境：同一 GPU 与软件版本，串行执行；（6）测量层：FPS 在全部训练结束后于 GPU 空闲时段"
            "在同一进程内按固定顺序复测（scripts/05_measure_fps.py），避免笔记本 GPU 频率/热状态导致的跨时段偏差。"
            "同时把“不能完全统一的变量”显式记录在表1-4：B0-M2 为 60 epoch；C3 因 8 GB 显存 batch=4、AMP=False、"
            "AdamW/lr0=1e-4；C2-T2 因 800 输入显存 batch=8；调参实验的 epoch 数按调参因子而不同。"
            "这些差异在结果解释时保留，不作为结构优劣的唯一依据。")
    rc.add_table(["公平性措施", "具体做法", "目的/已知例外"], [
        ["同一数据划分", "dataset_clean.yaml，359/364/336；YAML 与文件清单哈希核对", "避免划分差异；无例外"],
        ["同一预处理", "640 letterbox、同一增强参数、close_mosaic=10", "避免输入差异；例外：C2-T2 imgsz=800（调参因子）"],
        ["同一评估", "conf=0.001、IoU=0.6、同一 metrics_dict、同一测试集", "避免口径差异；无例外"],
        ["同一选模", "验证集 mAP50-95 选 best.pt，测试集只看一次", "避免测试集调参；无例外"],
        ["同一随机性", "seed=42、deterministic=True、同一预训练权重", "避免初始化差异；单种子（无误差棒）"],
        ["同一环境与时段", "同一机器软件栈，GPU 串行；FPS 统一复测", "避免硬件差异；训练墙钟仍受笔记本热状态影响"],
        ["差异显式记录", "B0-M2 60ep；C3 batch4/AMP关；C2-T2 batch8", "防止把预算/显存差异误归因于结构"],
    ], "表1-4 对比公平性保障措施与已知非同一变量", [2.8, 7.0, 5.4], font_size=8.2, align_center=False)
    rc.body("本周使用的开源代码、权重和数据来源及修改点见表1-5。网络结构、损失和标签分配均使用 Ultralytics "
            "官方实现，未改动模型定义；参考教材《深度学习及其应用》（赵卫东，人民邮电出版社，2026）第3章"
            "目标检测实验的组织流程（数据配置→预训练微调→验证集选模→测试集评估），将教材的 MindSpore 流程"
            "迁移到本机 PyTorch/Ultralytics 实现，具体修改点为：数据配置替换、统一 seed/deterministic、"
            "统一增强与评估封装、增加 FPS 与显存记录。")
    rc.add_table(["来源", "用途", "许可证", "修改点"], [
        ["Ultralytics 8.4.234（YOLOv10s/YOLOv8s/RT-DETR-L/YOLOv10n 权重与训练/验证接口）",
         "全部模型的训练、验证与推理", "AGPL-3.0", "仅改 data、超参、增强、训练包装与评估输出；未改网络结构"],
        ["M2 dataset_clean.yaml 与清洗数据", "统一数据划分", "课程作业（数据 MIT）", "直接复用，不重新清洗或划分"],
        ["M2 基线结果 baseline_metrics.json、M3 初始结果 *_metrics.json", "复用为对比起点/对照", "课程作业", "映射为 M4 统一 schema，保留 provenance"],
        ["教材《深度学习及其应用》第3章目标检测实验", "实验流程参考", "教材", "MindSpore/ModelArts 流程迁移到本机 PyTorch/Ultralytics"],
        ["YOLOv10/YOLOv8/RT-DETR 论文与 Ultralytics 文档", "模型原理与配方依据", "论文/文档引用", "无代码修改"],
    ], "表1-5 开源代码/权重/数据来源与修改点", [5.4, 3.4, 2.2, 4.2], font_size=7.8, align_center=False)

    # ================= 2 =================
    rc.heading("2 对比实验设计与实施", 2)
    rc.heading("2.1 对比实验方案", 3)
    rc.body("对比实验沿用 M3 确定的三条路线：C1 YOLOv10s（同族放大 CNN，无 NMS）、C2 YOLOv8s（上一代成熟 CNN，"
            "带 NMS）、C3 RT-DETR-L（Transformer 集合预测，无 NMS）；M2 的 YOLOv10n 作为基线 B0，并补充同预算对照 "
            "B0-20（20 epoch）。在方案设计上，每个候选只改变一个调参因子，其余继承 M3 初始配置："
            "C1 调“训练日程+余弦退火（C1-T1）”与“初始学习率（C1-T2）”；C2 调“训练日程（C2-T1）”与"
            "“输入分辨率（C2-T2）”；C3 调“训练日程（C3-T1）”。全部对比实验（含复用项共 10 个配置）的矩阵见表2-1。")
    rows21 = []
    for key in ["b0_yolov10n_e60_m2", "b0_yolov10n_e20", "c1_yolov10s_e20_init", "c1_yolov10s_e40_cos",
                "c1_yolov10s_e20_lr002", "c2_yolov8s_e20_init", "c2_yolov8s_e40", "c2_yolov8s_e20_img800",
                "c3_rtdetr_l_e20_init", "c3_rtdetr_l_e40"]:
        r = BY[key]
        rows21.append([r["tag"], r["model"], r["group"], r["parent"], r["change"],
                       f"{r['epochs']}/{r['batch']}/{r['imgsz']}", f"{r['optimizer']} lr={r['lr0']}",
                       "是" if r["cos_lr"] else "否"])
    rc.add_table(["编号", "模型", "组别", "父配置", "改动因子", "epoch/batch/imgsz", "优化器/lr0", "cos_lr"],
                 rows21, "表2-1 对比实验方案与实验矩阵（共 10 个配置）",
                 [1.5, 1.9, 1.0, 1.6, 3.7, 1.9, 1.9, 1.1], font_size=7.4, align_center=False)
    rc.note("注：组别“基线”为 M2 原始结果（60 epoch）；“对照”为同预算补训的 YOLOv10n（20 epoch）；"
            "“初始”为 M3 已完成的 20 epoch 结果（复用）；“调参”为本周新训练（M4）。")

    rc.heading("2.1.1 模型一：C1 YOLOv10s（同族放大，主候选）", 4)
    rc.body("YOLOv10s 与基线 YOLOv10n 同属 YOLOv10 家族，保留一致的双方分配（one-to-one 与 one-to-many）与"
            "无需 NMS 的端到端结构，仅放大宽度/深度：参数量由 2.74 M 增至 8.07 M。选它回答“基线容量是否不足”："
            "在数据、增强、输入尺寸不变时，容量提升能否改善 mAP@0.5:0.95。本周在 20 epoch 初始配置上做了两组"
            "单因子调参：C1-T1 将 epoch 20→40 并开启余弦退火（依据：M3 中 best epoch=18/20，mAP50-95 仍有上升趋势，"
            "359 帧小数据需要更长日程，余弦退火使末期学习率平滑衰减）；C1-T2 将 lr0 0.01→0.02（依据：20 epoch "
            "短预算下线性衰减前期步长偏小，尝试加倍初始学习率以加快收敛，保留 3 epoch warmup）。")
    rc.heading("2.1.2 模型二：C2 YOLOv8s（跨代 CNN 强对照）", 4)
    rc.body("YOLOv8s 是上一代成熟 CNN 检测器：CSPDarknet/C2f 骨干、PAN-FPN 颈部、anchor-free 解耦头，"
            "使用 DFL/CIoU 类损失，推理保留 NMS；参数量 11.14 M。它是同数据、同输入下的强 CNN 参照，"
            "用来判断“成熟 v8 配方”相对“v10 端到端结构”的收益。本周两组单因子调参：C2-T1 将 epoch 20→40"
            "（依据：M3 中 best epoch=20/20，20 epoch 尚未走完退火日程）；C2-T2 将 imgsz 640→800、batch 16→8"
            "（依据：M1 抽样显示 58.9% 标注框为 COCO 小目标、蟑螂 100% 为小目标，原图 640×480 经 letterbox 后"
            "小目标像素很少，提高输入分辨率可保留更多细节；8 GB 显存下 batch 减半是伴随变量）。")
    rc.heading("2.1.3 模型三：C3 RT-DETR-L（Transformer 跨范式探索）", 4)
    rc.body("RT-DETR-L 以 HGNetv2 为骨干，编码器用 AIFI 做多尺度特征交互，解码器用可学习 query 做集合预测，"
            "匈牙利匹配训练，推理无 NMS；参数量 32.81 M。它代表与 YOLO 不同的建模范式，用来检验全局注意力"
            "是否更适合杂乱厨房背景。M3 中其 20 epoch 结果明显未收敛（mAP50 53.55%）。本周单因子调参 C3-T1："
            "epoch 20→40，其余保持 AdamW、lr0=1e-4、batch=4、AMP=False（依据：RT-DETR 官方配方为 72 epoch，"
            "1e-4 已是官方学习率；在不改优化器前提下先加倍日程，检验低分是否主要来自训练不足）。")

    rc.heading("2.2 各模型配置摘要", 3)
    rc.body("三种候选模型的结构与角色见表2-2，M3 初始配置摘要见表2-3；本周各调参配置的完整参数见附录 A-1。"
            "表中 batch、优化器、AMP、workers 为各自显存/官方配方约束下的设置，其余（数据、输入 640、增强、seed）统一。")
    rc.add_table(["模型", "参数量/M", "骨干", "颈部/头部", "NMS", "主要损失", "在对比中的角色"], [
        ["YOLOv10n（B0）", "2.738", "CSP/CIB", "PAN + v10Detect", "否", "box+cls+DFL", "M2 基线/速度下限"],
        ["YOLOv10s（C1）", "8.069", "CSP/CIB", "PAN + v10Detect", "否", "box+cls+DFL", "同族放大，主候选"],
        ["YOLOv8s（C2）", "11.137", "CSPDarknet/C2f", "PAN + 解耦头", "是", "box+cls+DFL", "跨代 CNN 强对照"],
        ["RT-DETR-L（C3）", "32.812", "HGNetv2", "AIFI + Transformer 解码器", "否", "GIoU+cls+L1", "Transformer 探索"],
    ], "表2-2 三种候选模型与基线的结构对比及角色", [2.7, 1.5, 2.3, 3.2, 1.1, 1.9, 2.6], font_size=7.8)
    rc.add_table(["模型（初始配置）", "预训练权重", "batch", "epoch", "优化器", "lr0 / lrf", "weight_decay", "AMP",
                  "workers", "输入", "增强摘要"], [
        ["C1 YOLOv10s", "yolov10s.pt", "16", "20", "SGD", "0.01 / 0.01", "0.0005", "是", "4", "640",
         "Mosaic1.0/MixUp0.1/HSV/平移0.1/缩放0.5/翻转0.5，close_mosaic=10"],
        ["C2 YOLOv8s", "yolov8s.pt", "16", "20", "SGD", "0.01 / 0.01", "0.0005", "是", "4", "640", "同上"],
        ["C3 RT-DETR-L", "rtdetr-l.pt", "4", "20", "AdamW", "1e-4 / 0.01", "0.0001", "否", "2", "640", "同上"],
    ], "表2-3 各模型基线配置摘要（M3 初始配置，M4 复用）",
        [1.9, 1.5, 0.9, 0.8, 1.1, 1.4, 1.4, 0.8, 0.8, 0.8, 3.4], font_size=7.2, align_center=False)
    rc.note("注：C3 的 batch=4、AMP=False 是 8 GB 显存与 RT-DETR 数值稳定性的约束；C1/C2 为 batch=16、AMP=True；"
            "三者 warmup=3 epoch、momentum(C1/C2)=0.937、seed=42、deterministic=True、cache=disk。")
    rc.heading("2.2.1 C1 YOLOv10s 配置摘要", 4)
    rc.body(f"C1 初始配置（C1-init）：SGD，lr0=0.01，momentum=0.937，weight_decay=0.0005，batch=16，epoch=20，"
            f"imgsz=640，AMP 开，workers=4，训练耗时 {C1I['train_min']:.2f} min，峰值显存 {C1I['peak_gb']:.2f} GB。"
            f"调参配置 C1-T1：epoch=40、cos_lr=True，其余不变，耗时 {C1T1['train_min']:.2f} min；"
            f"C1-T2：lr0=0.02，其余同 C1-init，耗时 {C1T2['train_min']:.2f} min。")
    rc.heading("2.2.2 C2 YOLOv8s 配置摘要", 4)
    rc.body(f"C2 初始配置（C2-init）：SGD，lr0=0.01，momentum=0.937，weight_decay=0.0005，batch=16，epoch=20，"
            f"imgsz=640，AMP 开，workers=4，训练耗时 {C2I['train_min']:.2f} min，峰值显存 {C2I['peak_gb']:.2f} GB。"
            f"调参配置 C2-T1：epoch=40，其余不变，耗时 {C2T1['train_min']:.2f} min；"
            f"C2-T2：imgsz=800、batch=8，其余同 C2-init，耗时 {C2T2['train_min']:.2f} min，峰值显存 {C2T2['peak_gb']:.2f} GB。")
    rc.heading("2.2.3 C3 RT-DETR-L 配置摘要", 4)
    rc.body(f"C3 初始配置（C3-init）：AdamW，lr0=1e-4，momentum=0.9，weight_decay=1e-4，batch=4，epoch=20，"
            f"imgsz=640，AMP 关，workers=2，训练耗时 {C3I['train_min']:.2f} min，峰值显存 {C3I['peak_gb']:.2f} GB。"
            f"调参配置 C3-T1：epoch=40，其余不变，耗时 {C3T1['train_min']:.2f} min，峰值显存 {C3T1['peak_gb']:.2f} GB。")

    rc.heading("2.3 对比实验运行过程与记录", 3)
    rc.body("全部实验由 scripts/01_run_experiment.py 执行并落盘：读取 configs/m4_experiments.yaml，"
            "按 --exp-key 训练单个配置（或 --all-new 顺序执行全部新训练），训练完成后加载 best.pt，"
            "在测试集上做原生分辨率与 640 交叉两次评估，再测 batch=1 FPS，结果写入 "
            "D:/Downloads/ml_m4_data/outputs/<exp_key>_metrics.json。复用项（B0-M2、C1-init、C2-init、C3-init）"
            "由同一脚本的 import_reuse() 读取 M2/M3 结果并映射为统一 schema，不重复训练。"
            "运行记录（开始时间、耗时、完成 epoch、best epoch、产物）见表2-4；完整终端输出见 logs/01_train_all.log。")
    rows24 = []
    for key in ["b0_yolov10n_e60_m2", "b0_yolov10n_e20", "c1_yolov10s_e20_init", "c1_yolov10s_e40_cos",
                "c1_yolov10s_e20_lr002", "c2_yolov8s_e20_init", "c2_yolov8s_e40", "c2_yolov8s_e20_img800",
                "c3_rtdetr_l_e20_init", "c3_rtdetr_l_e40"]:
        r = BY[key]
        prov = "M4 新训练" if r["provenance"].startswith("M4") else ("M2 复用" if "M2" in r["provenance"] else "M3 复用")
        t = START.get(r["tag"], "—（M3 12-12）" if prov == "M3 复用" else "—（M2 12-12）")
        rows24.append([r["tag"], prov, t, f"{r['train_min']:.2f}", f"{r['epochs_ran']}/{r['epochs']}",
                       r["best_epoch"], f"{r['peak_gb']:.2f}", "metrics.json + runs/ 目录"])
    rc.add_table(["编号", "来源", "开始时间", "耗时/min", "完成epoch", "best epoch", "显存峰值/GB", "产物"],
                 rows24, "表2-4 对比实验运行记录（2026-12-15，GPU 串行）",
                 [1.6, 1.9, 1.9, 1.5, 1.6, 1.5, 1.8, 3.4], font_size=7.8)
    rc.note("注：训练耗时为墙钟时间；同一配置在共享笔记本 GPU 上可能因热状态/后台占用波动（如 C1 20 epoch "
            "在 3.8—4.9 min 之间），耗时不用于结构优劣判断；FPS 以训练结束后的统一复测为准（见 3.4）。")
    rc.body("运行中需要注意的工程细节：（1）Windows 下 DataLoader 使用 spawn，脚本保留 main guard 与 "
            "freeze_support()，避免多进程重复导入；（2）四个预训练权重均已缓存在本地，训练过程不依赖网络；"
            "（3）patience 设置为等于 epoch 数，保证线性/余弦退火日程不被早停截断（M3 的 patience=15 在 20 epoch "
            "下从未触发）；（4）C3 的 40 epoch 训练约需 40 分钟量级，是本周耗时最长的单项，其余实验在 10 分钟以内；"
            "（5）所有运行无 OOM、无 NaN，峰值显存最高为 C3（约 5.7 GB）。")

    build_ch3_to_7()
    build_tail()


def build_ch3_to_7():
    rc.heading("3 初步调参与结果记录", 2)
    rc.heading("3.1 初步调参方案与依据", 3)
    rc.body("调参遵循“每次只改一个有依据的因子”，不盲目试凑。依据来自三处：M3 训练曲线（best epoch 位置与"
            "是否仍上升）、M1 数据分析结论（小目标占比 58.9%、类别不均衡 2.64:1）、以及官方配方/文献"
            "（Ultralytics 默认 SGD 配方、RT-DETR 论文 72 epoch 日程）。每种模型至少做一组调参，C1/C2 各两组；"
            "调参方案、依据与参考来源见表3-1。")
    rc.add_table(["编号", "模型", "调参因子", "初始→调参", "依据（现象/文献/预实验）", "参考来源"], [
        ["C1-T1", "YOLOv10s", "迭代轮数+学习率调度", "20 ep 线性 → 40 ep 余弦",
         "M3 中 best epoch=18/20，mAP50-95 仍在上升；359 帧小数据需更长日程；余弦退火平滑末期学习率",
         "Ultralytics 训练配置；M3 曲线"],
        ["C1-T2", "YOLOv10s", "初始学习率", "lr0 0.01 → 0.02",
         "20 epoch 短预算下线性衰减前期有效步长偏小；加倍 lr0 尝试加速收敛，保留 3 epoch warmup 防发散",
         "Ultralytics 默认 lr0=0.01；短日程调参经验"],
        ["C2-T1", "YOLOv8s", "迭代轮数", "20 ep → 40 ep",
         "M3 中 best epoch=20/20，20 epoch 尚未走完退火日程；延长使学习率完整退火",
         "M3 曲线；Ultralytics 默认 100 ep 日程（小数据按比例缩短）"],
        ["C2-T2", "YOLOv8s", "输入分辨率（伴随 batch 调整）", "640/batch16 → 800/batch8",
         "M1 抽样：58.9% 标注框为 COCO 小目标、蟑螂 100% 为小目标；原图 640×480 经 letterbox 后小目标像素有限；8 GB 显存下 batch 减半",
         "M1 EDA；YOLO 多尺度/高分辨率训练实践"],
        ["C3-T1", "RT-DETR-L", "迭代轮数", "20 ep → 40 ep",
         "M3 中 C3 明显未收敛（mAP50 53.55%），曲线仍上升；RT-DETR 官方配方 72 epoch，1e-4/AdamW 已是官方值，先加倍日程",
         "RT-DETR 论文（CVPR 2024）；M3 曲线"],
    ], "表3-1 初步调参方案与依据", [1.2, 1.9, 1.9, 2.4, 4.7, 2.3], font_size=7.4, align_center=False)

    rc.heading("3.2 各模型调参过程与结果变化", 3)
    rc.body("各模型调参前后在去重测试集上的指标变化见表3-2，表内同时列出与父配置的差值（Δ 为 调参−初始，单位 pp）。")
    rows32 = []
    for tag, base_tag in [("C1-T1", "C1-init"), ("C1-T2", "C1-init"), ("C2-T1", "C2-init"),
                          ("C2-T2", "C2-init"), ("C3-T1", "C3-init")]:
        r, b = PCT[tag], PCT[base_tag]
        rows32.append([tag, r["model"], r["change"], f"{r['best_epoch']}/{r['epochs_ran']}",
                       f"{p(b['map50'])} → {p(r['map50'])} ({pp(delta(r['map50'], b['map50']))})",
                       f"{p(b['map50_95'])} → {p(r['map50_95'])} ({pp(delta(r['map50_95'], b['map50_95']))})",
                       f"{p(b['f1'])} → {p(r['f1'])} ({pp(delta(r['f1'], b['f1']))})",
                       f"{r['train_min']:.2f} min"])
    rc.add_table(["编号", "模型", "调参内容", "best/epoch", "mAP50（Δpp）", "mAP50-95（Δpp）", "F1（Δpp）", "耗时"],
                 rows32, "表3-2 各模型调参过程与结果变化（去重测试集）",
                 [1.1, 1.7, 2.7, 1.2, 2.4, 2.4, 2.3, 1.4], font_size=7.4, align_center=False)

    # C1
    rc.body(f"C1 YOLOv10s：C1-T1（40 epoch + 余弦退火）把 mAP50-95 从 {p(C1I['map50_95'])} 提到 {p(C1T1['map50_95'])}"
            f"（{pp(delta(C1T1['map50_95'], C1I['map50_95']))} pp），mAP50 为 {p(C1T1['map50'])}（{pp(delta(C1T1['map50'], C1I['map50']))} pp），"
            f"是 C1 两组调参中有正收益的配置；best epoch={C1T1['best_epoch']}/40，说明 40 epoch 的日程用满后才达到最佳，"
            f"M3 的 20 epoch 确实截断了收敛。但需注意 C1-T1 的 F1 由 {p(C1I['f1'])} 变为 {p(C1T1['f1'])}"
            f"（{pp(delta(C1T1['f1'], C1I['f1']))} pp），P={p(C1T1['precision'])}、R={p(C1T1['recall'])}，"
            f"即“严格 IoU 下的 AP 提高，但最大 F1 工作点的召回下降”，二者并不矛盾：mAP 由全置信度排序曲线决定，"
            f"F1 只取一个工作点，具体原因作为异常观察记录在 4.2 节，留待 M5 用逐框证据归因。"
            f"C1-T2（lr0=0.02）则出现负向变化：mAP50 {p(C1T2['map50'])}（{pp(delta(C1T2['map50'], C1I['map50']))} pp），"
            f"mAP50-95 {p(C1T2['map50_95'])}（{pp(delta(C1T2['map50_95'], C1I['map50_95']))} pp），"
            f"说明 20 epoch 短日程下加倍学习率造成优化震荡，未能加速有效收敛；")
    # C2
    rc.body(f"C2 YOLOv8s：C2-T1（40 epoch）的 mAP50-95 由 {p(C2I['map50_95'])} 变为 {p(C2T1['map50_95'])}"
            f"（{pp(delta(C2T1['map50_95'], C2I['map50_95']))} pp），mAP50 由 {p(C2I['map50'])} 变为 {p(C2T1['map50'])}"
            f"（{pp(delta(C2T1['map50'], C2I['map50']))} pp），F1 由 {p(C2I['f1'])} 变为 {p(C2T1['f1'])}"
            f"（{pp(delta(C2T1['f1'], C2I['f1']))} pp），best epoch={C2T1['best_epoch']}/40。"
            f"C2-T2（imgsz=800、batch=8）的 mAP50-95 为 {p(C2T2['map50_95'])}（相对 C2-init {pp(delta(C2T2['map50_95'], C2I['map50_95']))} pp），"
            f"mAP50 {p(C2T2['map50'])}（{pp(delta(C2T2['map50'], C2I['map50']))} pp）；"
            f"在固定 640 输入下交叉评估的 mAP50-95 为 {p(C2T2['map50_95_640cross'])}（{pp(delta(C2T2['map50_95_640cross'], C2I['map50_95']))} pp）。"
            f"其 F1={p(C2T2['f1'])}、R={p(C2T2['recall'])}、P={p(C2T2['precision'])}，best epoch={C2T2['best_epoch']}/{C2T2['epochs']}。"
            f"值得注意的是：C2-T2 的 mAP50-95 与 C2-T1 仅差 {abs(delta(C2T2['map50_95'], C2T1['map50_95'])):.2f} pp（在单种子噪声量级内），"
            f"却只用了 20 epoch（C2-T1 为 40 epoch），且 mAP50/F1/召回更高；但它的原生 800 推理 FPS 为 {C2T2['fps_native']:.1f}"
            f"（640 下为 {C2T2['fps_640']:.1f}），换回 640 输入时 mAP50-95 只有 {p(C2T2['map50_95_640cross'])}，说明模型高度依赖训练分辨率。"
            f"该配置同时改变了输入分辨率和有效 batch（16→8），两者对结果的贡献在本周无法拆开，只能记为“初步观察”；"
            f"由于 C2-T2 的 best epoch=20/20 仍在上升，M5 值得延续“高分辨率+更长日程”的方向（并显式记录 batch 差异）。")
    # C3
    rc.body(f"C3 RT-DETR-L：C3-T1（40 epoch）的 mAP50-95 由 {p(C3I['map50_95'])} 变为 {p(C3T1['map50_95'])}"
            f"（{pp(delta(C3T1['map50_95'], C3I['map50_95']))} pp），mAP50 由 {p(C3I['map50'])} 变为 {p(C3T1['map50'])}"
            f"（{pp(delta(C3T1['map50'], C3I['map50']))} pp），F1 由 {p(C3I['f1'])} 变为 {p(C3T1['f1'])}"
            f"（{pp(delta(C3T1['f1'], C3I['f1']))} pp），best epoch={C3T1['best_epoch']}/40。"
            f"需要注意 C3-T1 是一个“混合/异常”结果：mAP50-95 虽比初始提高 {pp(delta(C3T1['map50_95'], C3I['map50_95']))} pp，"
            f"但 mAP50 由 {p(C3I['map50'])} 降到 {p(C3T1['map50'])}（{pp(delta(C3T1['map50'], C3I['map50']))} pp），"
            f"F1 由 {p(C3I['f1'])} 降到 {p(C3T1['f1'])}（{pp(delta(C3T1['f1'], C3I['f1']))} pp），P 由 {p(C3I['precision'])} 降到 "
            f"{p(C3T1['precision'])}、R 由 {p(C3I['recall'])} 升到 {p(C3T1['recall'])}——模型变成“高召回、低精度”的过度预测状态。"
            f"从 runs/c3_rtdetr_l_e40/results.csv 看，前 20 个 epoch 验证 mAP50 长期低于 16%、mAP50-95 低于 12%，epoch 21 之后才缓慢恢复，"
            f"best epoch={C3T1['best_epoch']}/40 恰在日程末尾。初步观察（留待 M5 归因）：把总日程 20→40 epoch 同时拉长了线性退火的"
            f"前期高学习率阶段，RT-DETR 对日程/学习率轨迹更敏感，出现训练不稳定（batch=4、AMP 关闭可能加重），不能据此判断结构上限，"
            f"也不能把 C3 的低分简单归因于“Transformer 不适合”。")

    rc.heading("3.3 对比实验结果表", 3)
    rc.body("表3-3 给出最终对比实验主表：每个模型取调参后最优配置（按 mAP50-95 最高），同时保留 M2 基线 B0-M2 "
            "与同预算对照 B0-20；配置摘要、评估指标、运行时间及与基线的对比均列在同一张表中。全部 10 个配置的"
            "完整结果见附录 A-1。")
    rows33 = []
    for r in [B0M2, B020, C1B, C2B, C3B]:
        rows33.append([
            r["tag"], r["model"],
            f"{r['epochs']}ep/b{r['batch']}/{r['imgsz']}/{r['optimizer']}/{r['lr0']}" + ("/cos" if r["cos_lr"] else ""),
            f"{r['params_M']:.2f}", f"{r['train_min']:.2f}", f"{r['best_epoch']}",
            f"{p(r['precision'])}/{p(r['recall'])}/{p(r['f1'])}",
            f"{p(r['map50'])}/{p(r['map50_95'])}",
            f"{r['fps_640']:.1f}",
            f"{pp(r['d_map50_95_vs_m2_pp'])}/{pp(r['d_map50_vs_m2_pp'])}",
        ])
    rc.add_table(["编号", "模型", "配置摘要（epoch/batch/imgsz/优化器/lr0）", "参数/M", "训练/min", "best ep",
                  "P/R/F1", "mAP50/mAP50-95", "FPS@640", "ΔmAP50-95/ΔmAP50 vs M2(pp)"],
                 rows33, "表3-3 三种模型对比实验结果表（去重测试集，最优调参配置）",
                 [1.1, 1.4, 2.7, 0.9, 1.0, 1.0, 2.1, 2.1, 1.0, 1.8], font_size=7.0)
    rc.note("注：B0-M2 为 M2 原始 60 epoch 结果（基线）；B0-20 为同预算对照；C1/C2/C3 行为各模型各配置中 mAP50-95 最高者"
            "（C3 行取 C3-T1=31.03%，但其 mAP50/F1 明显低于 C3-init，属训练不稳定异常，详见 3.2 节）。"
            "FPS 为训练结束后统一复测（batch=1、640 输入、含预处理与后处理）。Δ 为相对 M2 基线 B0-M2 的百分点差。")
    rc.body("表3-3 先给全貌：调参后 C1、C2 的 mAP50-95 均高于 M2 基线；在全部候选配置中最高的是 "
            f"{OV_BEST['tag']}（{p(OV_BEST['map50_95'])}），最低的是 {OV_WORST['tag']}（{p(OV_WORST['map50_95'])}）；"
            f"mAP50 最高的是 {BEST50['tag']}（{p(BEST50['map50'])}）。"
            "具体解释放在第4章。")
    rc.heading("3.4 与M2基线结果的对比", 3)
    rc.body("与 M2 基线（YOLOv10n，60 epoch）逐项对比如表3-4。注意 M2 基线 60 epoch、候选初始 20 epoch 预算不同，"
            "因此表中同时给出 B0-20（20 epoch 同预算对照）来分离“预算效应”和“模型结构效应”。"
            "FPS 采用统一复测值（scripts/05_measure_fps.py）；原始评估阶段测得值列在附录 A-1 供核对。")
    rows34 = []
    for r in [B0M2, B020, C1B, C2B, C3B]:
        rows34.append([r["tag"], r["model"], f"{r['epochs']} ep", p(r["precision"]), p(r["recall"]), p(r["f1"]),
                       p(r["map50"]), p(r["map50_95"]), pp(r["d_map50_95_vs_m2_pp"]),
                       f"{r['train_min']:.2f}", f"{r['fps_640']:.1f}", f"{r['params_M']:.2f}"])
    rc.add_table(["编号", "模型", "预算", "P", "R", "F1", "mAP50", "mAP50-95", "ΔmAP50-95 vs M2(pp)",
                  "训练/min", "FPS@640", "参数/M"], rows34,
                 "表3-4 与 M2 基线结果对比表（去重测试集，统一口径）",
                 [1.2, 1.7, 0.9, 1.2, 1.2, 1.2, 1.3, 1.5, 1.7, 1.2, 1.1, 1.1], font_size=7.4)
    budget_gain = delta(B0M2["map50_95"], B020["map50_95"])
    c1_gain = delta(C1T1["map50_95"], B020["map50_95"])
    rc.body(f"从表3-4 可以读出三点。第一，预算效应：同一 YOLOv10n 从 20 epoch 增到 60 epoch，mAP50-95 由 "
            f"{p(B020['map50_95'])} 升到 {p(B0M2['map50_95'])}（{pp(budget_gain)} pp），mAP50 反而由 {p(B020['map50'])} "
            f"降到 {p(B0M2['map50'])}（{pp(delta(B0M2['map50'], B020['map50']))} pp），P 升、R 降，说明更长训练把分类/定位"
            f"的置信度分布推向更保守的高精度端；因此不能把“候选 20 epoch 与基线 60 epoch”的差值直接当作结构差异。"
            f"第二，同预算结构效应：在 20 epoch 下，C1-init 的 mAP50-95 比 B0-20 高 {pp(delta(C1I['map50_95'], B020['map50_95']))} pp，"
            f"C2-init 高 {pp(delta(C2I['map50_95'], B020['map50_95']))} pp，说明容量放大/跨代 CNN 在小目标严格定位上确有收益；"
            f"同时 C1-init 的训练耗时与 B0-20 接近（同为分钟量级），参数由 2.74 M 增至 8.07 M。"
            f"第三，调参后主表：{OV_BEST['tag']} 的 mAP50-95 比 M2 基线高 {pp(delta(OV_BEST['map50_95'], B0M2['map50_95']))} pp，"
            f"比同预算 B0-20 高 {pp(delta(OV_BEST['map50_95'], B020['map50_95']))} pp；但训练耗时约为 B0-20 的 "
            f"{OV_BEST['train_min'] / B020['train_min']:.1f} 倍，FPS 约为 B0 基线的 {OV_BEST['fps_640'] / B0M2['fps_640']:.2f} 倍，"
            f"精度提升以推理速度与训练代价为代价。")
    rows35 = []
    for r in [B0M2, C1I, C1B, C2I, C2B, C3I, C3B]:
        pc = PCC[r["tag"]]
        rows35.append([r["tag"], r["model"],
                       f"{p(pc['蟑螂_ap50'])}/{p(pc['蟑螂_ap50_95'])}",
                       f"{p(pc['小鼠_ap50'])}/{p(pc['小鼠_ap50_95'])}",
                       f"{p(pc['大鼠_ap50'])}/{p(pc['大鼠_ap50_95'])}"])
    rc.add_table(["编号", "模型", "蟑螂 AP50/AP50-95", "小鼠 AP50/AP50-95", "大鼠 AP50/AP50-95"], rows35,
                 "表3-5 分类别 AP 对比（初始与调参后最优，去重测试集）",
                 [1.3, 1.9, 3.6, 3.6, 3.6], font_size=8.0)
    rc.body(f"表3-5 显示三类中“大鼠”始终最难：M2 基线大鼠 AP50-95 为 {p(PCC['B0-M2']['大鼠_ap50_95'])}，"
            f"低于蟑螂（{p(PCC['B0-M2']['蟑螂_ap50_95'])}）与小鼠（{p(PCC['B0-M2']['小鼠_ap50_95'])}）；"
            f"调参后最优的 C1/C2 大鼠 AP50-95 分别为 {p(PCC[C1B['tag']]['大鼠_ap50_95'])} 与 {p(PCC[C2B['tag']]['大鼠_ap50_95'])}，"
            f"仍是三类中最低或次低。大鼠训练框只有 148 个（蟑螂 447 个），类别不均衡是初步分析中最直接的数据侧线索；"
            f"C3 的大鼠 AP 最低（{p(PCC[C3B['tag']]['大鼠_ap50_95'])}），与其整体未充分训练一致。")

    # ================= 4 =================
    rc.heading("4 结果初步分析", 2)
    rc.heading("4.1 各方法优劣及原因初步分析", 3)
    rc.body("结合表3-3、表3-4、表3-5 与统一复测 FPS，各方法的优劣与初步原因归纳如表4-1。"
            "这里的“原因”只到可观察的证据层（曲线、显存、参数量、分类别 AP），更深入的逐案例归因留到 M5。")
    e = ERR

    def es(tag, key):
        for k, v in e.items():
            if v.get("tag") == tag:
                return v.get(key)
        return None

    rc.add_table(["模型/配置", "优势（证据）", "劣势（证据）", "初步原因"], [
        ["B0 YOLOv10n（M2 基线 60ep）",
         f"参数最小（{B0M2['params_M']:.2f} M），FPS 最高（{B0M2['fps_640']:.1f}），mAP50-95 {p(B0M2['map50_95'])} 高于同预算 B0-20",
         f"R={p(B0M2['recall'])} 偏低；mAP50={p(B0M2['map50'])} 低于 C1/C2 最优配置",
         "轻量模型容量有限，严格定位与召回上限较低；60 epoch 使工作点偏向高精度；适合作为速度下限"],
        ["B0-20（YOLOv10n 20ep，同预算对照）",
         f"20 epoch 下 mAP50={p(B020['map50'])}、R={p(B020['recall'])}，训练 {B020['train_min']:.2f} min、FPS {B020['fps_640']:.1f}",
         f"mAP50-95={p(B020['map50_95'])}，低于 C1-init（{p(C1I['map50_95'])}）与 C2-init（{p(C2I['map50_95'])}）",
         "同预算下 2.74 M 容量不足以同时学好小目标定位；与 B0-M2 的差主要来自预算效应（见 3.4 节）"],
        ["C1 YOLOv10s",
         f"最优 {C1B['tag']}：mAP50-95={p(C1B['map50_95'])}（第二），参数 {C1B['params_M']:.2f} M 少于 C2，FPS {C1B['fps_640']:.1f} 高于 C2；无 NMS",
         f"最优配置 R={p(C1B['recall'])}、F1={p(C1B['f1'])} 低于 C2 最优（R={p(C2B['recall'])}/F1={p(C2B['f1'])}）；mAP50-95 低于 C2 {pp(delta(C2B['map50_95'], C1B['map50_95']))} pp",
         "同族容量放大提升严格定位、参数效率较好；余弦退火提高全曲线 AP 但使置信度分布偏保守（初步观察）"],
        ["C2 YOLOv8s",
         f"最优 {C2B['tag']}：mAP50-95={p(C2B['map50_95'])}（最高，与 C2-T2 的 {p(C2T2['map50_95'])} 基本持平）、mAP50={p(C2B['map50'])}、F1={p(C2B['f1'])}、R={p(C2B['recall'])} 为候选前列",
         f"参数 {C2B['params_M']:.2f} M 最多；FPS {C2B['fps_640']:.1f} 低于 C1/B0；带 NMS；best epoch={C2B['best_epoch']}/{C2B['epochs']}，后期验证精度回落；C2-T2 以一半 epoch 达到几乎相同 mAP50-95 且 F1 更高",
         "成熟 CNN 配方+更大容量在 40 epoch 日程下取得最高严格定位；800 输入路线（C2-T2）以更高推理代价换来同等精度与更高召回；后期回落提示过拟合或选模噪声（初步观察）"],
        ["C3 RT-DETR-L",
         f"最优 {C3B['tag']} 的 mAP50-95={p(C3B['map50_95'])}（较 C3-init +{delta(C3B['map50_95'], C3I['map50_95']):.2f} pp），R={p(C3B['recall'])} 较高",
         f"mAP50-95={p(C3B['map50_95'])} 仍最低；C3-T1 的 mAP50={p(C3T1['map50'])}、F1={p(C3T1['f1'])}、P={p(C3T1['precision'])} 明显下滑（高召回低精度）；FPS {C3B['fps_640']:.1f}；参数 {C3B['params_M']:.2f} M；训练 45 min 量级",
         "40 epoch 仍远少于 DETR 所需日程；拉长日程使线性退火前期高 LR 阶段变长，训练在 epoch 1—20 退化、epoch 21 后才恢复（初步观察）；batch=4/AMP 关是显存约束；不能据此判断结构上限"],
    ], "表4-1 各方法优劣及原因初步分析", [1.9, 3.6, 3.2, 4.3], font_size=7.3, align_center=False)
    rc.body("图4-1 把全部 10 个配置放在“参数量—mAP@0.5:0.95—FPS（气泡大小）”同一坐标系中，用于直观展示精度与部署代价的权衡。")
    rc.add_figure(FIG / "fig4-1_tradeoff.png", "图4-1 参数量—mAP@0.5:0.95—FPS 权衡图（全部对比实验）", 14.0)
    rc.body("图4-1 表明：B0 系列位于最左侧（2.74 M、FPS 最高、气泡最大），是速度锚点；C1 与 C2 聚集在 8—11 M 的"
            "中间带，调参后（实心点）mAP50-95 明显上移，其中 C2-T1 位于中间带最高处；C3 位于最右侧（32.8 M）、"
            "纵轴最低且气泡最小（FPS 最低）。这说明本周的精度提升主要来自“在 C1/C2 容量带内改进训练日程”，"
            "继续增大参数到 Transformer 级别并没有带来精度收益，反而显著增加训练与推理代价。该图对下一阶段优化"
            "的指导是：在 C1/C2 中间带做优化（训练策略、融合、推理期方法）比换更大模型更划算。")
    rc.body(f"综上：按调参后最优配置比较，表现最好的是 {C2B['tag']}（mAP50-95={p(C2B['map50_95'])}，mAP50={p(C2B['map50'])}，"
            f"F1={p(C2B['f1'])}），表现最差的是 {C3B['tag']}（mAP50-95={p(C3B['map50_95'])}，mAP50={p(C3B['map50'])}）；"
            f"全部 10 个配置中最低的是 {OV_WORST['tag']}（mAP50-95={p(OV_WORST['map50_95'])}）。"
            f"若以 mAP50-95 为主指标，C2-T1 是主候选（高召回+最高严格定位），C1-T1 是参数效率更高的备选"
            f"（{C1B['params_M']:.2f} M、FPS {C1B['fps_640']:.1f}）；若以边缘部署速度为先，B0（{B0M2['fps_640']:.1f} FPS）仍是最快选择；"
            "C3 的低分更可能与训练不充分和显存约束有关，而不是已证明的结构劣势。")
    rc.heading("4.2 异常与低分结果的初步观察", 3)
    rc.body("本周对以下异常/低分结果做了记录；按任务要求，本周只做初步观察，不给出未经证据支持的结论，"
            "逐案例归因放在 M5。异常记录见表4-2。")
    empty_lines = []
    for tag in ["B0-M2", "C1-init", "C1-T1", "C2-init", "C2-T1", "C3-init", "C3-T1"]:
        v = es(tag, None)
    # 汇总错误统计（conf=0.25）
    err_rows_txt = []
    for k, v in ERR.items():
        err_rows_txt.append(f"{v['tag']}：FP={v['fp']}、FN={v['fn']}、空帧误检 {v['empty']['images_with_fp']}/{v['empty']['n_empty_images']}")
    rc.add_table(["编号", "异常/低分现象", "证据（指标/日志）", "初步观察（标注“初步观察”）", "M5 处理"], [
        ["O1", "C3 RT-DETR-L 远低于 YOLO 系列；40 epoch 出现“前期退化—后期恢复”的异常轨迹",
         f"mAP50 {p(C3I['map50'])}→{p(C3T1['map50'])}（{pp(delta(C3T1['map50'], C3I['map50']))} pp），mAP50-95 {p(C3I['map50_95'])}→{p(C3T1['map50_95'])}（{pp(delta(C3T1['map50_95'], C3I['map50_95']))} pp），P {p(C3I['precision'])}→{p(C3T1['precision'])}，R {p(C3I['recall'])}→{p(C3T1['recall'])}；best epoch=39/40",
         "初步观察：总日程 20→40 改变线性退火轨迹（前期 LR 偏高阶段变长），RT-DETR 训练在 epoch 1—20 处于高召回低精度退化状态、epoch 21 后才恢复；batch=4/AMP 关可能加重不稳定性；是训练不稳定而非简单“训练不足”，需 M5 逐案例复核",
         "M5 对 C3 逐帧错误类型与训练曲线归因；不据此否定 Transformer 结构"],
        ["O2", "C1-T2（lr0=0.02）负向变化",
         f"mAP50-95 {p(C1I['map50_95'])}→{p(C1T2['map50_95'])}；mAP50 {p(C1I['map50'])}→{p(C1T2['map50'])}",
         "初步观察：20 epoch 短日程 + 加倍学习率导致后期震荡，错过最佳点；不是“学习率越大越好”",
         "不纳入优化方向；作为失败调参记录写入归因"],
        ["O3", f"{C2T2['tag']}（800 输入 + batch 8，20 ep）与 C2-T1 几乎持平但工作点不同",
         f"mAP50-95 {p(C2T2['map50_95'])}（vs C2-T1 {p(C2T1['map50_95'])}）；F1 {p(C2T2['f1'])}、R {p(C2T2['recall'])} 高于 C2-T1；640 交叉评估 mAP50-95 {p(C2T2['map50_95_640cross'])}；原生 800 FPS {C2T2['fps_native']:.1f}",
         "初步观察：20 epoch 即接近 40 epoch 640 的水平，best epoch=20/20 仍在上升，高分辨率路线可能有效；但分辨率与有效 batch 同时变化，且模型对输入分辨率高度敏感（换回 640 明显掉点）",
         "M5 延续高分辨率路线：C2-T2 日程 20→40 epoch，检验能否超过 C2-T1"],
        ["O4", f"{C1T1['tag']} 的 R={p(C1T1['recall'])} 低于初始 {p(C1I['recall'])}，但在 C1 各配置中 mAP50-95 最高（{p(C1T1['map50_95'])}）",
         f"F1 {p(C1I['f1'])}→{p(C1T1['f1'])}；P={p(C1T1['precision'])}、R={p(C1T1['recall'])}",
         "初步观察：余弦退火末期低学习率使置信度更保守（高置信、低召回），mAP 的全曲线排序仍提高；最大 F1 工作点不等同于 mAP",
         "M5 用逐框匹配核对 TP/FP/FN 与置信度分布"],
        ["O5", "大鼠类别 AP 最低、漏检最多",
         f"大鼠 AP50-95：B0 {p(PCC['B0-M2']['大鼠_ap50_95'])}、C1B {p(PCC[C1B['tag']]['大鼠_ap50_95'])}、C2B {p(PCC[C2B['tag']]['大鼠_ap50_95'])}",
         "初步观察：训练框 148 个（蟑螂 447）类别不均衡 + 大鼠与小鼠外形相近；需看是否混淆或漏检",
         "M5 分类别 FN/FP 归因与案例可视化"],
        ["O6", "mAP50 接近饱和（98%—100%）而 mAP50-95 只有 66%—72%",
         "各模型 AP50 与 AP50-95 差距约 27—34 pp",
         "初步观察：检出容易、严格定位难；小目标（COCO 小目标占 58.9%）和边界框回归误差是主要疑点",
         "M5 统计 IoU∈[0.5,0.75) 的 TP 占比与低 IoU 案例"],
        ["O7", "空帧误检与 test 集极小样本",
         "测试集 336 帧仅 5 帧空帧；训练空帧仅 3 帧；" + "；".join(err_rows_txt[:4]),
         "初步观察：背景误检率受样本量限制，统计不稳健；训练负样本不足可能让模型在空帧上过于敏感",
         "M5 列出空帧 FP 的具体位置与置信度"],
    ], "表4-2 异常与低分结果的初步观察记录", [0.8, 3.0, 3.7, 4.7, 2.4], font_size=7.1, align_center=False)
    rc.body("图4-2 给出三个模型初始配置与调参配置的验证集 mAP@0.5:0.95 随 epoch 变化曲线，用来判断“是否还在涨”"
            "以及调参是否改变了收敛过程；图4-3 给出分类别 AP@0.5:0.95 对比，用来定位共同短板。")
    rc.add_figure(FIG / "fig4-2_val_curves.png", "图4-2 三种模型初始与调参配置的验证集 mAP@0.5:0.95 曲线", 15.4)
    rc.body("图4-2 表明：C1-T1 的曲线在前 20 epoch 与初始配置相近（略低），但在关闭 Mosaic 后的后段继续上升并稳定在"
            "更高位置，best epoch=39，验证了“20 epoch 截断了收敛”的判断；C1-T2 前期上升更猛但后期震荡、未能达到"
            "初始配置的高度，与 3.2 节的负向结果一致；C2 的 40 epoch 曲线在 20 epoch 之后仍有一段上升，best epoch=22"
            "（验证 mAP50-95=0.751），之后震荡回落；C2-T2（800 输入，20 ep）的验证曲线在 epoch 20 达到最高（0.738），"
            "高于 C2-init（0.718）但低于 C2-T1（0.751），与测试集上“C2-T2 与 C2-T1 基本持平、高于 C2-init”的结论一致；"
            "C3 的两条曲线都远低于 YOLO 系列：C3-init（20 ep）的验证曲线在 epoch 18 达到 0.273 后趋于平台；C3-T1（40 ep）"
            "在前 20 个 epoch 仅 0.01—0.12，之后缓慢上升、在 epoch 39 才达到 0.349，呈“前期退化—后期恢复”的不稳定轨迹"
            "（初步观察），不能简单解读为“训练不足”。该图为 M5 选择“日程/调度优化”与“高分辨率日程延长”作为主要优化"
            "方向提供依据，也提示 M5 需要把 C3 的异常轨迹纳入失败归因。")
    rc.add_figure(FIG / "fig4-3_per_class.png", "图4-3 初始与调参后最优配置的分类别 AP@0.5:0.95 对比", 15.4)
    rc.body("图4-3 表明：蟑螂与小鼠的 AP@0.5:0.95 在 C1/C2 上普遍高于大鼠；大鼠在三类中最低或次低（B0、C2 均为最低），"
            "C3 三类均低（大鼠接近于零）。蟑螂训练框最多（447 个）但个头最小，小鼠居中，大鼠训练框只有 148 个且与小鼠"
            "外形相近；因此下一阶段失败归因应优先检查大鼠的漏检与鼠类混淆，以及蟑螂在严格 IoU 下的定位误差。")
    rc.body("以上异常只说明“需要归因”，不作为结论。例如 C3 低分不能直接推出“RT-DETR 不适合本任务”，"
            "C1-T2 负向也不能推出“学习率与精度单调负相关”；这些都需要在 M5 中结合逐帧预测、真实标签、"
            "训练曲线与运行日志逐项核对。")
    rc.heading("4.3 优化方向建议", 3)
    rc.body("基于表3-3 与表4-1、表4-2，面向 M5 的优化候选方向按优先级排列如下：")
    rc.add_table(["优先级", "优化方向", "依据（本周证据）", "预期改进点", "风险/约束"], [
        ["高", "最优单模型的训练策略优化（更长日程/余弦退火/分组学习率）",
         f"{C1B['tag']} 与 {C2B['tag']} 在严格定位上最优；C1-T1 在 40ep 末尾仍达最佳；C3 对日程敏感",
         "mAP50-95、大鼠召回", "训练时间增加；需保持同一测试与选模规则"],
        ["高", "模型融合（WBF 加权框融合 C1+C2）",
         "C1 mAP50-95 更高、C2 的 mAP50/F1/召回更高，错误结构可能互补；两者均无需改动训练",
         "mAP50-95 与召回同时提升的可能", "推理耗时约 2 倍；需按验证集权重，不能看测试集调参"],
        ["中", "推理期 TTA（翻转/多尺度）",
         "mAP50 饱和而 AP50-95 偏低，TTA 可对边框回归取平均",
         "严格 IoU AP", "推理速度下降；需实测 FPS 代价"],
        ["中", "高分辨率/小目标专项优化",
         "M1：58.9% 小目标；C2-T2 提示分辨率与 batch 混杂",
         "蟑螂等小目标 AP", "8 GB 显存；须用梯度累积对齐有效 batch"],
        ["中", "失败案例归因（大鼠漏检、空帧误检、低 IoU 定位）",
         "表4-2 O5/O6/O7；大鼠训练框仅 148",
         "为优化提供方向；指导可视化与英文写作", "本周不展开，M5 完成"],
    ], "表4-3 面向 M5 的优化与失败归因候选方向", [0.9, 3.2, 4.4, 2.5, 3.0], font_size=7.4, align_center=False)

    # ================= 5 可视化分析 =================
    rc.heading("5 可视化分析", 2)
    rc.heading("5.1 模型评估指标对比柱状图", 3)
    rc.body("图5-1 给出 M2 基线、同预算对照 B0-20 与三种模型调参后最优配置在 P、R、F1、mAP@0.5、mAP@0.5:0.95 五个"
            "指标上的对比（柱子越接近 100% 越高；虚线为 M2 基线 mAP50-95）。")
    rc.add_figure(FIG / "fig5-1_metrics_bar.png", "图5-1 调参后各模型与基线评估指标对比柱状图", 15.4)
    rc.body(f"图5-1 反映的差异：在宽松 IoU 口径下三种候选最优配置的 mAP@0.5 都在 99% 上下"
            f"（C2-T1 {p(C2B['map50'])}、C1-T1 {p(C1B['map50'])}），差距已进入“天花板”区域；真正拉开差距的是 "
            f"mAP@0.5:0.95：{OV_BEST['tag']} 最高（{p(OV_BEST['map50_95'])}），其次是 {C1B['tag']}（{p(C1B['map50_95'])}），"
            f"{OV_WORST['tag']} 最低（{p(OV_WORST['map50_95'])}）；F1 上 {C2B['tag']}（{p(C2B['f1'])}）明显高于 "
            f"{C1B['tag']}（{p(C1B['f1'])}），源于 C1-T1 最大 F1 点的召回偏低（{p(C1B['recall'])}）。"
            f"同预算对照 B0-20 的 mAP50-95 为 {p(B020['map50_95'])}，在同预算 YOLO 配置中最低：20 epoch 下 C1-init/C2-init "
            f"分别高出 {pp(delta(C1I['map50_95'], B020['map50_95']))}/{pp(delta(C2I['map50_95'], B020['map50_95']))} pp，"
            f"调参后的 C2-T1 比 B0-20 高 {pp(delta(C2B['map50_95'], B020['map50_95']))} pp；而 M2 的 60 epoch 基线靠更多训练"
            f"把 mAP50-95 提到 {p(B0M2['map50_95'])}——说明“预算”与“结构/调参”必须分开看（见 3.4 节）。"
            "对下一阶段优化的指导：继续追 mAP@0.5 的空间很小，优化应聚焦 mAP@0.5:0.95（定位）与大鼠召回，"
            "并以 C2-T1 为优化基准。")
    rc.heading("5.2 调参前后指标变化图", 3)
    rc.body("图5-2 按模型给出调参前后 mAP@0.5:0.95 的变化（空心点=初始配置，实心点=调参配置；点旁数字为指标值与"
            "相对初始的 Δpp）。")
    rc.add_figure(FIG / "fig5-2_tuning_change.png", "图5-2 各模型调参前后 mAP@0.5:0.95 变化图", 15.2)
    rc.body(f"图5-2 表明：C1 的 40 epoch+余弦退火（C1-T1）带来 {pp(delta(C1T1['map50_95'], C1I['map50_95']))} pp 提升，"
            f"而加倍学习率（C1-T2）为 {pp(delta(C1T2['map50_95'], C1I['map50_95']))} pp；"
            f"C2 的 40 epoch（C2-T1）为 {pp(delta(C2T1['map50_95'], C2I['map50_95']))} pp，高分辨率 800（C2-T2，20 ep）为 "
            f"{pp(delta(C2T2['map50_95'], C2I['map50_95']))} pp；C3 的 40 epoch 为 {pp(delta(C3T1['map50_95'], C3I['map50_95']))} pp。"
            "结论是：延长训练日程在 C1/C2 上有效、在 C3 上只带来 mAP50-95 的微弱上升而 mAP50/F1 大幅下降（高召回低精度"
            "的异常工作点，训练前期退化后期恢复），不能视为有效优化；提高输入分辨率到 800 在 C2 上带来与 40 epoch 640 "
            "几乎相同的 mAP50-95 提升、且 F1/召回更高（但原生推理更慢、对分辨率高度敏感）；唯一明确负向的调参是加倍学习率"
            "（C1-T2 与 C2 曲线后期震荡）。对下一阶段优化的指导是：在最优配置 C2-T1 上继续“日程/调度”优化，延续 C2-T2 "
            "的高分辨率 20→40 epoch 路线，并尝试模型融合以利用 C2 与 C1、C2-T1 与 C2-T2 的互补性。")
    rc.heading("5.3 图表结论与优化的指导", 3)
    rc.body("本章两张图与第4章的图4-1（参数量—mAP—FPS 权衡）、图4-2（验证集 mAP50-95 曲线）、图4-3（分类别 AP50-95）"
            "相互印证：精度—参数—速度之间存在明显权衡（图4-1 中 B0 位于左上角高 FPS 区域，C1/C2 位于中部，C3 在右下角"
            "高参数低精度区）；调参曲线（图4-2）显示 C1-T1 在 40 epoch 末尾才达到最佳，C2-T1 在 epoch 22 达峰后验证精度"
            "回落，C3-T1 呈“前 20 epoch 退化、后 20 epoch 恢复”的不稳定轨迹；分类别 AP（图4-3）显示大鼠是共同短板。"
            "综合图表，M5 的优化优先级为：① 在 {best} 基础上做训练策略优化；"
            "② 用 WBF 融合 C1 与 C2；③ 用 TTA 作为推理期增益与代价对照；④ 对大鼠漏检/空帧误检/低 IoU 做失败归因。".format(
                best=OV_BEST["tag"]))

    # ================= 6 =================
    rc.heading("6 问题与改进", 2)
    rc.heading("6.1 本周遇到的问题与处理", 3)
    rc.body("本周运行整体顺利，没有出现 OOM/NaN；遇到的问题集中在“公平性与环境波动”，处理办法见表6-1。")
    rc.add_table(["编号", "问题/现象", "影响", "处理"], [
        ["P1", "M2 基线 60 epoch、M3 候选 20 epoch，预算不一致", "直接把候选与基线比较会混淆预算与结构",
         "补训同预算 B0-20（20 epoch）作对照；主表同时列出 B0-M2 与 B0-20，并在 3.4 节拆分预算效应"],
        ["P2", "C3 在 8 GB 显存上只能 batch=4、AMP 关闭", "C3 与其他模型的有效 batch/数值策略不同",
         "在配置与表1-4 显式标注；C3 结果仅作探索性对比，不据此否定结构；M5 若继续需对齐有效 batch"],
        ["P3", "FPS 跨时段波动（如 C1 在 M3 记录 65.1 FPS，本周复测更高）", "训练评估阶段的 FPS 受笔记本 GPU 频率/热状态影响",
         "训练全部结束后用 scripts/05_measure_fps.py 在同一进程、GPU 空闲时统一复测；原值保留在附录 A-1"],
        ["P4", "训练墙钟时间波动（同配置 20 epoch 在 3.8—4.9 min）", "训练耗时不能精确到秒比较",
         "报告只做量级比较；训练耗时与显存峰值同时列出，不用于结构优劣排序"],
        ["P5", "C1-T2 为负向结果、C2-T2 为混杂结果（分辨率+batch）", "调参并非都有效；800 配置混杂 batch 变化，且对推理分辨率敏感",
         "如实记录在表3-2 与表4-2；不把无效调参当成结论；M5 延续高分辨率路线并显式记录 batch 差异"],
        ["P6", "Windows DataLoader spawn 与早停截断退火的隐患", "子进程导入错误；早停可能截断余弦退火末期",
         "脚本保留 main guard + freeze_support()；新训练 patience=epochs（不早停）保证日程完整"],
        ["P7", "测试集小（336 帧、5 空帧），单种子", "小数级差异（<0.5 pp）不稳定；空帧统计不稳健",
         "报告避免过度解释小数差；M5 对空帧/大鼠做逐帧归因；多种子验证列为后续计划"],
    ], "表6-1 本周问题、影响与处理", [0.8, 4.4, 4.0, 5.6], font_size=7.6, align_center=False)
    rc.heading("6.2 优化与失败归因的计划", 3)
    rc.body("M5（任务七：优化与失败归因）计划在 M4 结果基础上完成三部分工作：其一，至少一次有依据的优化并与 M4 "
            "同一口径对比（优先：最优单模型的训练策略优化、WBF 模型融合 C1+C2、TTA 推理优化）；其二，选取 M4 与优化"
            "实验中的明显失败/低分案例，从数据、预处理、模型与超参数、评估设计、运行环境五方面做归因，"
            "对无法确认的原因标注“初步观察”；其三，形成优化前后结果表、失败案例记录与截至第14周的实验日志。"
            "具体计划见表6-2。")
    rc.add_table(["任务", "具体内容", "验收标准"], [
        ["优化方案设计", "在最优 M4 配置上延长/调整训练日程；WBF 融合 C1+C2；TTA 推理；核对同一数据/预处理/指标",
         "每个优化只改一个因子或有明确依据；同一测试集与评估口径"],
        ["优化实验实施", "训练期优化 + 推理期优化；记录配置、指标、耗时、FPS、Δvs M4/M2",
         "优化前后结果表、参数量/耗时/FPS 对比；自评估器与 Ultralytics 偏差核对"],
        ["失败案例归因", "大鼠漏检、空帧误检、低 IoU 定位、类别混淆、C3/负向调参案例；样本+GT+预测+指标+日志+可视化",
         "错误类型统计表、代表性案例图、归因记录（不确定处标“初步观察”）"],
        ["可视化与第15周衔接", "优化前后对比图、失败案例图、训练曲线；英文摘要与图表集的候选方向",
         "图表规范（表题在上、图题在下、先引用后解释）；提出第15周候选方向"],
    ], "表6-2 M5 优化与失败归因计划", [2.6, 8.0, 4.8], font_size=8.0, align_center=False)

    # ================= 7 =================
    rc.heading("7 结论", 2)
    rc.heading("7.1 本周工作小结", 3)
    rc.body("本周在 M2/M3 同一数据划分、预处理与评估口径下，完成了三种候选模型（C1 YOLOv10s、C2 YOLOv8s、"
            "C3 RT-DETR-L）与 M2 基线（YOLOv10n）的对比实验与初步调参：补充同预算基线 B0-20；对每个模型实施"
            "有依据的单因子调参（共 6 个新训练配置、4 个复用配置，合计 10 个配置）；形成对比实验表、调参记录表、"
            "分类别 AP 表、误差统计与 5 张图；全部结果由脚本落盘，配置、指标、运行时间、FPS 与日志可复核。")
    rc.heading("7.2 对比实验主要结论", 3)
    rc.body(f"主要结论见表7-1。总体而言：在去重测试集上，调参后表现最好的是 {OV_BEST['tag']}"
            f"（mAP50-95 {p(OV_BEST['map50_95'])}，mAP50 {p(OV_BEST['map50'])}），最差的是 {OV_WORST['tag']}"
            f"（mAP50-95 {p(OV_WORST['map50_95'])}，mAP50 {p(OV_WORST['map50'])}）；"
            "延长训练日程在 C1/C2 上有效，但 C3-T1 只带来 mAP50-95 微升而 mAP50/F1 大幅下降（训练不稳定，判为异常工作点）；"
            "提高到 800 输入在 C2 上以一半 epoch 达到与 40 epoch 640 几乎相同的 mAP50-95 且召回/F1 更高（代价是原生推理"
            "更慢与分辨率敏感）；加大学习率为负向；精度提升（约 1—4 pp mAP50-95）的代价是更大的参数量与更低的推理速度。大鼠类别、小目标"
            "严格定位与空帧误检是下一阶段优化与失败归因的重点方向。")
    rc.add_table(["维度", "结论"], [
        ["公平性", "同一 dataset_clean.yaml（哈希核对）、同一 640 letterbox/增强、同一 conf=0.001/IoU=0.6、seed=42；FPS 统一复测"],
        ["最佳配置", f"{OV_BEST['tag']}：mAP50-95={p(OV_BEST['map50_95'])}，mAP50={p(OV_BEST['map50'])}，F1={p(OV_BEST['f1'])}"],
        ["最差配置", f"{OV_WORST['tag']}：mAP50-95={p(OV_WORST['map50_95'])}，mAP50={p(OV_WORST['map50'])}（训练不充分/显存约束，见 4.2）"],
        ["调参有效性", f"有效：C1-T1 {pp(delta(C1T1['map50_95'], C1I['map50_95']))} pp、C2-T1 {pp(delta(C2T1['map50_95'], C2I['map50_95']))} pp、C2-T2 {pp(delta(C2T2['map50_95'], C2I['map50_95']))} pp（20ep/800 与 40ep/640 基本持平）；负向：C1-T2 {pp(delta(C1T2['map50_95'], C1I['map50_95']))} pp；异常：C3-T1 mAP50-95 {pp(delta(C3T1['map50_95'], C3I['map50_95']))} pp 但 mAP50 {pp(delta(C3T1['map50'], C3I['map50']))} pp、F1 {pp(delta(C3T1['f1'], C3I['f1']))} pp（高召回低精度，训练不稳定）"],
        ["与 M2 基线", f"最佳 {OV_BEST['tag']} 较 M2 基线 mAP50-95 {pp(delta(OV_BEST['map50_95'], B0M2['map50_95']))} pp；同预算 B0-20 为 {p(B020['map50_95'])}"],
        ["M5 方向", "最优单模型训练策略优化、WBF 融合 C1+C2、TTA 推理优化；大鼠漏检/空帧误检/低 IoU 定位/类别混淆归因"],
    ], "表7-1 对比实验主要结论", [2.4, 12.8], font_size=8.2, align_center=False)


def build_tail():
    rc.references([
        "[1] WANG A, CHEN H, LIU L, et al. YOLOv10: real-time end-to-end object detection[C]//Advances in Neural Information Processing Systems 37 (NeurIPS 2024). 2024: 107984-108011.",
        "[2] JOCHER G, CHAURASIA A, QIU J. Ultralytics YOLOv8[CP/OL]. 2023. https://github.com/ultralytics/ultralytics.",
        "[3] ZHAO Y, LV W, XU S, et al. DETRs beat YOLOs on real-time object detection[C]//CVPR. 2024: 16965-16974.",
        "[4] LIN T Y, MAIRE M, BELONGIE S, et al. Microsoft COCO: common objects in context[C]//ECCV. 2014: 740-755.",
        "[5] ULTRAINTICS. Ultralytics documentation (version 8.4.234)[CP/OL]. 2026. https://docs.ultralytics.com.",
        "[6] adR6x. Pest detection dataset (synthetic, COCO format)[DS/OL]. Hugging Face, 2026. https://huggingface.co/datasets/adR6x/pest_detection_dataset.",
        "[7] 赵卫东. 深度学习及其应用[M]. 北京: 人民邮电出版社, 2026.",
    ], page_break=True)
    rc.heading("附录", 1)
    rc.heading("附录A 对比实验结果表", 2)
    rc.body("表A-1 给出全部 10 个配置的完整结果（配置摘要、评估指标、运行时间、FPS 及与基线的对比）；"
            "表A-2 为对应的分类别 AP。", indent=False)
    rows = []
    for key in ["b0_yolov10n_e60_m2", "b0_yolov10n_e20", "c1_yolov10s_e20_init", "c1_yolov10s_e40_cos",
                "c1_yolov10s_e20_lr002", "c2_yolov8s_e20_init", "c2_yolov8s_e40", "c2_yolov8s_e20_img800",
                "c3_rtdetr_l_e20_init", "c3_rtdetr_l_e40"]:
        r = BY[key]
        rows.append([r["tag"], r["model"],
                     f"{r['epochs']}/{r['batch']}/{r['imgsz']}/{r['optimizer']}/{r['lr0']}" + ("/cos" if r["cos_lr"] else ""),
                     r["best_epoch"], f"{r['params_M']:.3f}", f"{r['train_min']:.2f}", f"{r['peak_gb']:.2f}",
                     p(r["precision"]), p(r["recall"]), p(r["f1"]), p(r["map50"]), p(r["map50_95"]),
                     f"{r['fps_640']:.1f}/{r['fps_native']:.1f}",
                     pp(r["d_map50_95_vs_m2_pp"])])
    rc.add_table(["编号", "模型", "配置 ep/batch/imgsz/opt/lr0", "best ep", "参数/M", "耗时/min", "显存/GB",
                  "P", "R", "F1", "mAP50", "mAP50-95", "FPS复测@640/原生", "ΔmAP50-95 vs M2"],
                 rows, "表A-1 全部对比实验完整结果表", [1.2, 1.5, 2.6, 0.9, 0.9, 1.0, 0.9, 1.25, 1.25, 1.25, 1.25, 1.35, 1.5, 1.2],
                 font_size=6.5)
    rc.note("注：mAP 与 P/R/F1 为去重测试集（336 帧）结果，conf=0.001、IoU=0.6；FPS复测列为 batch=1、640/原生输入、"
            "含预处理与后处理、训练结束后的统一复测值；C2-T2 原生输入 800，FPS@640/原生分别列出。")
    rows_pc = []
    for key in ["b0_yolov10n_e60_m2", "b0_yolov10n_e20", "c1_yolov10s_e20_init", "c1_yolov10s_e40_cos",
                "c1_yolov10s_e20_lr002", "c2_yolov8s_e20_init", "c2_yolov8s_e40", "c2_yolov8s_e20_img800",
                "c3_rtdetr_l_e20_init", "c3_rtdetr_l_e40"]:
        r = BY[key]; pc = PCC[r["tag"]]
        rows_pc.append([r["tag"], r["model"],
                        f"{p(pc['蟑螂_ap50'])}/{p(pc['蟑螂_ap50_95'])}", f"{p(pc['小鼠_ap50'])}/{p(pc['小鼠_ap50_95'])}",
                        f"{p(pc['大鼠_ap50'])}/{p(pc['大鼠_ap50_95'])}"])
    rc.add_table(["编号", "模型", "蟑螂 AP50/AP50-95", "小鼠 AP50/AP50-95", "大鼠 AP50/AP50-95"], rows_pc,
                 "表A-2 全部实验分类别 AP", [1.5, 2.2, 3.8, 3.8, 3.8], font_size=8.0)
    rows_fps = []
    for key in ["b0_yolov10n_e60_m2", "b0_yolov10n_e20", "c1_yolov10s_e20_init", "c1_yolov10s_e40_cos",
                "c1_yolov10s_e20_lr002", "c2_yolov8s_e20_init", "c2_yolov8s_e40", "c2_yolov8s_e20_img800",
                "c3_rtdetr_l_e20_init", "c3_rtdetr_l_e40"]:
        r = BY[key]
        rows_fps.append([r["tag"], r["model"], r["imgsz"], f"{r['fps_640_orig']:.1f}", f"{r['fps_640']:.1f}",
                         f"{r['fps_native']:.1f}", f"{(r['fps_640'] / r['fps_640_orig'] - 1) * 100:+.1f}%"])
    rc.add_table(["编号", "模型", "原生imgsz", "原评估阶段FPS", "统一复测FPS@640", "统一复测FPS@原生", "复测相对原值"],
                 rows_fps, "表A-3 统一复测 FPS 与原评估阶段 FPS 对照",
                 [1.6, 2.0, 1.4, 2.2, 2.4, 2.4, 2.2], font_size=8.0)
    rc.note("注：FPS 用于速度量级比较，受笔记本 GPU 频率/后台占用影响存在时段波动；M4 主表采用统一复测值。")

    rc.heading("附录B 初步调参记录表", 2)
    rc.body("表B-1 记录每个调参配置的改动因子、依据、运行结果与结论；运行时间取自 logs/01_train_all.log 与 metrics.json。", indent=False)
    rows_b = []
    for tag, base_tag, basis, concl in [
        ("C1-T1", "C1-init", "best epoch=18/20 仍上升；余弦退火平滑末期", "有效：严格定位提升，但最大 F1 点召回下降"),
        ("C1-T2", "C1-init", "短日程下加倍 lr0 加速收敛", "负向：优化震荡，不保留"),
        ("C2-T1", "C2-init", "best epoch=20/20，日程未走完", "有效：+4.47 pp，成为 M4 最优配置"),
        ("C2-T2", "C2-init", "M1：58.9% 小目标；提高输入分辨率", "有效（+4.35 pp，与 C2-T1 基本持平），F1/召回更高；分辨率与 batch 混杂，原生 FPS 更低"),
        ("C3-T1", "C3-init", "20 epoch 未收敛；官方 72 epoch；加倍日程", "异常/不稳定：mAP50-95 +2.77pp 但 mAP50 -10.69pp、F1 -10.33pp（前期退化后期恢复）；不作为有效调参"),
    ]:
        r = PCT[tag]
        rows_b.append([tag, r["model"], r["change"], basis, f"{r['epochs']} ep / batch {r['batch']} / imgsz {r['imgsz']}",
                       f"{r['best_epoch']}/{r['epochs_ran']}", p(r["map50"]), p(r["map50_95"]),
                       f"{r['d_map50_95_vs_parent_pp']:+.2f}", f"{r['train_min']:.2f}", concl])
    rc.add_table(["编号", "模型", "改动因子", "依据", "配置", "best/epoch", "mAP50", "mAP50-95", "Δvs父(pp)", "耗时/min", "结论"],
                 rows_b, "表B-1 初步调参记录表", [1.0, 1.3, 1.9, 2.2, 1.5, 0.9, 1.1, 1.2, 1.0, 1.0, 2.0],
                 font_size=6.9, align_center=False)

    rc.heading("附录C 对比实验脚本说明（环境依赖、运行步骤、数据路径、输出路径）", 2)
    rc.body("运行环境：Windows 11、Python 3.12.10、PyTorch 2.6.0+cu124（CUDA 12.4）、Ultralytics 8.4.234、"
            "numpy/pandas/matplotlib/python-docx/PyYAML，GPU 为 NVIDIA RTX 4060 Laptop 8 GB。依赖安装：", indent=False)
    rc.add_code([
        "pip install torch==2.6.0+cu124 torchvision --index-url https://download.pytorch.org/whl/cu124",
        "pip install -r requirements.txt",
        "# 数据放置（沿用 M2，不重新清洗）：",
        "#   D:/Downloads/ml_m2_data/pest_yolo/dataset_clean.yaml",
        "#   D:/Downloads/ml_m2_data/pest_yolo/images|labels/{train,val,test}",
        "# 权重放置：D:/Downloads/ml_m3_data/weights/{yolov10s,yolov8s,rtdetr-l}.pt、M2 目录 yolov10n.pt",
        "# 运行步骤（项目根目录 D:/Downloads/机器学习/M4-对比实验（第14周））：",
        "python scripts/01_run_experiment.py --all        # 复用 M2/M3 + 训练全部 M4 新实验",
        "python scripts/02_summarize.py                   # 对比表 / 分类别表 / summary.json",
        "python scripts/05_measure_fps.py                 # 统一复测 FPS",
        "python scripts/02_summarize.py                   # 用复测 FPS 重新汇总",
        "python scripts/03_quick_error_stats.py           # 轻量错误统计",
        "python scripts/04_make_figures.py                # 图4-1~4-3、图5-1~5-2",
        "python scripts/06_build_report.py                # 生成本报告 docx",
        "# 输出路径：",
        "#   训练产物 D:/Downloads/ml_m4_data/runs/<exp_key>/（best.pt、results.csv、曲线图）",
        "#   指标    D:/Downloads/ml_m4_data/outputs/<exp_key>_metrics.json、_config.json",
        "#   汇总    outputs/comparison_table.csv、per_class_table.csv、summary.json、error_stats_m4.json",
        "#   图表    figures/fig4-1~4-3、fig5-1~5-2；日志 logs/01_train_all.log、logs/实验日志.md",
    ])
    rc.add_table(["脚本", "输入", "输出", "说明"], [
        ["01_run_experiment.py", "configs/m4_experiments.yaml、data.yaml", "runs/、outputs/*_metrics.json", "单实验训练+统一评估+FPS；复用 M2/M3"],
        ["02_summarize.py", "*_metrics.json、fps_remeasure.json", "comparison_table.csv、per_class_table.csv、summary.json", "汇总配置、指标、耗时、Δvs父/基线"],
        ["03_quick_error_stats.py", "best.pt、测试标签", "error_stats_m4.json、failure_cases_m4.csv", "conf=0.25、IoU=0.5 的 TP/FP/FN 统计"],
        ["04_make_figures.py", "汇总表、各 run results.csv", "figures/fig4-*.png、fig5-*.png", "权衡图、曲线、分类别 AP、柱状图、变化图"],
        ["05_measure_fps.py", "各 best.pt、测试图片", "outputs/fps_remeasure.json", "统一时段同进程复测 FPS"],
        ["06_build_report.py", "汇总、图表、日志", "M4 报告 docx", "按模板章节组装报告"],
        ["report_common.py", "—", "—", "报告排版公共函数"],
    ], "表C-1 脚本说明", [3.0, 4.2, 4.6, 3.6], font_size=7.8, align_center=False)
    rc.add_table(["核心函数", "输入", "输出", "说明"], [
        ["metrics_dict(m, split)", "Ultralytics DetMetrics、split 名", "dict：P/R/F1/mAP50/mAP50-95/per_class", "与 M2/M3 同一指标转换实现"],
        ["measure_fps(model, files, imgsz, device, n=60, warmup=10)", "YOLO 模型、图片路径列表、输入尺寸", "float：端到端 FPS", "batch=1，预热 10 帧后计时 60 帧（含预处理/后处理）"],
        ["run_new(exp_key, exp, common, project, out)", "实验键与配置字典、输出目录", "dict：完整指标并写 metrics/config json", "训练→best.pt→测试评估（原生+640）→FPS→落盘"],
        ["import_reuse(exp_key, exp, common, out)", "复用路径（M2/M3 metrics.json）", "dict：统一 schema 的结果", "不重复训练，provenance 记录来源，补 best epoch/显存"],
        ["flatten_config(exp_key, exp, common)", "yaml 中实验项与 common", "dict：扁平配置（含增强与评估参数）", "保证配置落盘可复核"],
        ["measure(model, files, imgsz)（05）", "模型、测试文件、输入尺寸", "float：统一的复测 FPS", "GPU 空闲时段同进程按固定顺序测量"],
        ["analyze(model, files, imgsz, conf=0.25, nms_iou=0.6, match_iou=0.5)（03）", "模型、测试文件", "rows+stats：逐帧与总体 TP/FP/FN、空帧误检、分类别", "与 M2 失败分析同一贪心匹配口径"],
    ], "表C-2 核心函数输入输出说明", [4.0, 3.0, 4.2, 4.2], font_size=7.4, align_center=False)
    rc.body("参考来源与修改点：代码与权重来自 Ultralytics 8.4.234（AGPL-3.0），未改动网络结构与损失；"
            "训练/验证接口按官方 API 调用，修改点为数据配置、训练超参封装、统一评估与落盘（metrics_dict 与 M2/M3 相同）、"
            "FPS 复测与汇总脚本。数据来自 Hugging Face adR6x/pest_detection_dataset（MIT），经 M2 清洗去重后使用。"
            "实验流程参考教材《深度学习及其应用》（赵卫东，2026）第3章目标检测实验，由 MindSpore/ModelArts 迁移至本机实现。", indent=False)

    rc.heading("附录D 实验日志（第14周每日记录，含检查点提交记录）", 2)
    rc.body("本周任务书于 12-14 发布，本人于 12-15 下载模板并执行实验；12-14 未运行实验，日志不补写、不伪造。"
            "12-15 当日按实际时间顺序记录如下（详细终端输出见 logs/01_train_all.log 等）。", indent=False)
    rc.add_table(["日期/时间", "阶段", "工作内容", "结果/产物"], [
        ["12-14", "任务发布", "阅读任务六要求；未运行实验", "—（不补写）"],
        ["12-15 18:14", "准备", "下载 M4 模板；核对 M2/M3 数据契约（YAML 哈希、1,059 帧清单指纹、类别分布）", "哈希与计数一致；建立 M4 目录与 git 仓库"],
        ["12-15 18:18", "复用落盘", "from M2/M3 metrics.json 导入 B0-M2、C1-init、C2-init、C3-init 四个配置", "4 个 *_metrics.json（provenance 标注）"],
        ["12-15 18:19—18:21", "同预算对照", "训练 B0-20（YOLOv10n，20 ep，batch16，SGD 0.01）", f"mAP50={p(B020['map50'])}，mAP50-95={p(B020['map50_95'])}，2.17 min"],
        ["12-15 18:21—18:27", "C1-T1", "YOLOv10s 40 ep + 余弦退火", f"mAP50-95 {p(C1I['map50_95'])}→{p(C1T1['map50_95'])}"],
        ["12-15 18:27—18:32", "C1-T2", "YOLOv10s lr0=0.02（20 ep）", f"mAP50-95 {p(C1T2['map50_95'])}（负向）"],
        ["12-15 18:32—18:39", "C2-T1", "YOLOv8s 40 ep（batch16，640，SGD 0.01 线性退火）", f"best ep=22，mAP50={p(C2T1['map50'])}，mAP50-95={p(C2T1['map50_95'])}，F1={p(C2T1['f1'])}（最优）"],
        ["12-15 18:39—18:45", "C2-T2", "YOLOv8s imgsz=800 batch=8（20 ep）", f"best ep=20，原生800 mAP50={p(C2T2['map50'])}，mAP50-95={p(C2T2['map50_95'])}，F1={p(C2T2['f1'])}；640交叉 mAP50-95={p(C2T2['map50_95_640cross'])}"],
        ["12-15 18:45—19:31", "C3-T1", "RT-DETR-L 40 ep（AdamW 1e-4，batch4，AMP 关，单 epoch 约 65—98 s）", f"best ep=39，mAP50={p(C3T1['map50'])}，mAP50-95={p(C3T1['map50_95'])}，F1={p(C3T1['f1'])}（高召回低精度异常，见 3.2/4.2）"],
        ["12-15 20:06—20:09", "汇总/复测/错误统计", "05_measure_fps 统一复测 FPS；03_quick_error_stats 逐框错误统计；02_summarize 汇总", "comparison_table.csv、per_class_table.csv、summary.json、fps_remeasure.json、error_stats_m4.json、failure_cases_m4.csv"],
        ["12-15 20:09—20:12", "图表与报告", "04_make_figures（修正权衡图布局）、06_build_report；LibreOffice 转 PDF 并逐页预览核对", "fig4-1~4-3、fig5-1~5-2；M4 报告 docx/pdf（32 页）"],
        ["12-15 20:12 起", "检查点提交材料", "git 提交代码、配置、结果、图表、日志与报告；打包 docx+pdf 检查点材料（超星平台提交由本人完成）", "commit 记录见附录 F"],
    ], "表D-1 第14周实验日志（2026-12-14 至 2026-12-15）", [2.3, 2.0, 5.4, 5.5], font_size=7.4, align_center=False)

    rc.heading("附录E AI使用声明表", 2)
    rc.add_table(["工具", "使用场景", "涉及文件/章节", "本人核对"], [
        ["Claude Code", "训练/汇总/绘图/报告脚本草稿、调参方案整理与调试", "scripts/01—06、configs/", "逐行阅读并实际运行，核对配置、指标、路径与日志"],
        ["Claude Code", "图表与文档排版、文字润色", "figures/、全文", "核对所有数值、表题/图题编号与正文引用一致；结论以实际运行结果为准"],
        ["其他工具", "未使用翻译、代写、伪造数据或伪造实验日志服务", "—", "—"],
    ], "表E-1 AI使用声明", [2.4, 5.6, 3.6, 4.0], font_size=8.0, align_center=False)

    rc.heading("附录F 代码仓库提交记录", 2)
    rc.add_table(["序号", "提交内容", "对应文件"], [
        ["commit 1", "M4 配置与实验脚本（训练/评估/汇总/复测/错误统计/绘图/报告）", "configs/、scripts/、README.md、requirements.txt"],
        ["commit 2", "M4 指标、对比表、错误统计与日志", "outputs/、logs/"],
        ["commit 3", "M4 图表", "figures/"],
        ["commit 4", "M4 报告 docx/pdf（检查点）", "人工智能2411-241003660717-韦力天-M4-对比实验.docx/.pdf"],
    ], "表F-1 代码仓库提交记录（哈希见 git log）", [1.8, 8.0, 5.6], font_size=8.2, align_center=False)
    rc.note("注：仓库位于 D:/Downloads/机器学习/M4-对比实验（第14周）/.git；提交信息含 M4 检查点标记，可用 git log 复核。")
    rc.doc.save(OUT_DOCX)
    print("saved:", OUT_DOCX)


if __name__ == "__main__":
    build()
