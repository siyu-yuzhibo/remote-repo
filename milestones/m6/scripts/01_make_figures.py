# -*- coding: utf-8 -*-
"""
M6 图表集生成脚本（报告初稿编号）
====================================
输入
----
D:/Downloads/ml_m2_data/pest_yolo/{images,labels}/{train,val,test}   清洗后的固定数据集
D:/Downloads/机器学习/M2-清洗与基线（第12周）/outputs/cleaning/cleaning_stats.json  清洗统计
D:/Downloads/ml_m5_data/preds/wbf_hr_preds.json                     WBF-C2T1C2T2 在测试集的预测（conf>=0.001）
D:/Downloads/机器学习/M4-对比实验（第14周）/figures/*.png           已生成的对比/调参图
D:/Downloads/机器学习/M5-优化与失败归因（第14周）/figures/*.png     已生成的优化/归因/案例图
输出
----
figures/fig1-1_roadmap.png           技术路线图（新绘制）
figures/fig2-1_class_split.png       类别分布与数据划分（新绘制）
figures/fig2-2_samples.png           测试集样本示例（新绘制，GT 框）
figures/fig2-3_box_size.png          标注框尺寸分布与 COCO 小/中目标占比（新绘制）
figures/fig2-4_cleaning.png          数据清洗前后对比（新绘制）
figures/fig4-1_metrics_bar.png       三种模型调参后最优与基线指标对比柱状图（复用 M4 图5-1）
figures/fig4-2_tradeoff.png          参数量—mAP—FPS 权衡图（复用 M4 图4-1）
figures/fig4-3_tuning_change.png     调参前后 mAP50-95 变化图（复用 M4 图5-2）
figures/fig4-4_opt_delta.png         优化前后 mAP50-95 相对变化图（复用 M5 图3-2）
figures/fig4-5_multires.png          高分辨率推理扫描图（复用 M5 图3-3）
figures/fig4-6_error_types.png       各模型错误类型构成堆叠柱状图（复用 M5 图4-1）
figures/fig4-7_per_class_ap.png      分类别 AP50-95 对比图（复用 M5 图4-2）
figures/fig4-8_opt_metrics_bar.png   优化前后评估指标对比柱状图（复用 M5 图5-1）
figures/fig5-1_detection_examples.png 检测结果示例（新绘制，WBF-C2T1C2T2 预测）
figures/fig5-2_case_class_confusion.png 失败案例：大鼠误判为小鼠（复用 M5 案例1）
figures/fig5-3_case_c3_duplicates.png   失败案例：C3-T1 重复框爆炸（复用 M5 案例5）
figures/fig5-4_case_low_iou.png         失败案例：大鼠低 IoU 定位与 WBF 改善（复用 M5 案例6）
outputs/figure_manifest.csv          图表集清单（编号/文件/标题/来源/对应实验）

运行：python scripts/01_make_figures.py
"""
from __future__ import annotations

import csv
import json
import shutil
import yaml
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from PIL import Image, ImageDraw, ImageFont

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["savefig.dpi"] = 300
plt.rcParams["axes.spines.top"] = False
plt.rcParams["axes.spines.right"] = False
plt.rcParams["font.size"] = 8.0

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "figures"
OUT = ROOT / "outputs"
FIG.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)

DATA = Path(r"D:/Downloads/ml_m2_data/pest_yolo")
IMG_DIR, LBL_DIR = DATA / "images", DATA / "labels"
M2_ROOT = Path(r"D:/Downloads/机器学习/M2-清洗与基线（第12周）")
M4_FIG = Path(r"D:/Downloads/机器学习/M4-对比实验（第14周）/figures")
M5_FIG = Path(r"D:/Downloads/机器学习/M5-优化与失败归因（第14周）/figures")
WBF_PRED = Path(r"D:/Downloads/ml_m5_data/preds/wbf_hr_preds.json")

CN = ["蟑螂", "小鼠", "大鼠"]
COLORS = ["#3B6EA8", "#D18B47", "#5C8F63"]
FONT = r"C:/Windows/Fonts/msyh.ttc"


def load_gt(label_path: Path, w=640, h=480):
    out = []
    if not label_path.exists():
        return out
    for line in label_path.read_text(encoding="utf-8").splitlines():
        p = line.split()
        if len(p) != 5:
            continue
        c = int(p[0]); cx, cy, bw, bh = map(float, p[1:])
        out.append({"cls": c, "box": [(cx - bw / 2) * w, (cy - bh / 2) * h,
                                      (cx + bw / 2) * w, (cy + bh / 2) * h]})
    return out


# ---------------------------------------------------------------- 技术路线图
def fig_roadmap():
    """技术路线图：按最终版面尺寸（14.2 cm 宽）设计，字号在插入文档后保持可读。"""
    fig, ax = plt.subplots(figsize=(5.6, 3.55))
    ax.set_xlim(0, 100); ax.set_ylim(0, 60); ax.axis("off")
    tiers = [("数据层\nM1—M2", 47, "#EAF2FB"), ("模型层\nM2—M5", 26, "#FDF2E3"), ("分析与输出层\nM5—M7", 5, "#EAF4EC")]
    for label, y0, color in tiers:
        ax.add_patch(FancyBboxPatch((1.0, y0), 98.0, 14.5, boxstyle="round,pad=0.2,rounding_size=1.2",
                                    facecolor=color, edgecolor="#B8B8B8", linewidth=0.6, zorder=0))
        ax.text(1.0, y0 + 7.2, label, ha="left", va="center", fontsize=4.8, color="#333333", weight="bold", linespacing=1.25)

    def box(x, y, w, h, title, body):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.2,rounding_size=0.7",
                                    facecolor="white", edgecolor="#4A4A4A", linewidth=0.7, zorder=2))
        ax.text(x + w / 2, y + h * 0.76, title, ha="center", va="center", fontsize=6.3,
                weight="bold", color="#1A1A1A", zorder=3)
        ax.text(x + w / 2, y + h * 0.34, body, ha="center", va="center", fontsize=5.0,
                color="#333333", linespacing=1.28, zorder=3)

    def arrow(x1, y1, x2, y2):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=7,
                                     linewidth=0.8, color="#555555", zorder=4))

    y1, y2, y3 = 49.3, 28.3, 7.3
    h = 10.4
    # 数据层 x: 6.5-27 / 29.5-50.5 / 53-74 / 76.5-97.5
    boxes1 = [
        (6.8, 19.8, "[1] 公开数据集（M1）", "adR6x 合成数据\n52,000帧 / 79,525框\n本地抽样 1,875 帧"),
        (29.4, 21.0, "[2] EDA 与质量检查（M1）", "MD5 重复 43.5%\n小目标 58.9%\n蟑螂 100% 小目标"),
        (53.2, 20.8, "[3] 清洗与划分（M2）", "1,875→1,059 帧\n框 3,050→2,431\n训练/验证/测试 359/364/336"),
        (76.8, 20.6, "[4] 预处理与增强", "640×640 letterbox\nMosaic/MixUp/HSV\n翻转/平移/缩放"),
    ]
    for x, w, t, b in boxes1:
        box(x, y1, w, h, t, b)
    arrow(26.6, y1 + h / 2, 29.4, y1 + h / 2); arrow(50.4, y1 + h / 2, 53.2, y1 + h / 2)
    arrow(74.0, y1 + h / 2, 76.8, y1 + h / 2)
    boxes2 = [
        (6.8, 19.8, "[5] 基线复现（M2）", "YOLOv10n，60 epoch\nmAP50=97.86%\nmAP50-95=67.84%"),
        (29.4, 21.0, "[6] 候选模型设计（M3）", "C1 YOLOv10s 8.07M\nC2 YOLOv8s 11.14M\nC3 RT-DETR-L 32.81M"),
        (53.2, 20.8, "[7] 对比与调参（M4）", "10 配置；同划分/口径\n最优 C2-T1 72.32%\n(+4.48 pp vs 基线)"),
        (76.8, 20.6, "[8] 优化与失败归因（M5）", "O1 73.03%；WBF 74.89%\nO2 71.86%；TTA 68.46%\n错误归类 + 6 案例"),
    ]
    for x, w, t, b in boxes2:
        box(x, y2, w, h, t, b)
    arrow(26.6, y2 + h / 2, 29.4, y2 + h / 2); arrow(50.4, y2 + h / 2, 53.2, y2 + h / 2)
    arrow(74.0, y2 + h / 2, 76.8, y2 + h / 2)
    arrow(63.6, y1, 63.6, y2 + h)
    boxes3 = [
        (8.6, 18.4, "[9] 错误统计与案例（M5）", "C2-T1 FP41 / FN9\nC3 重复框 9,948\n大鼠→小鼠混淆"),
        (29.4, 33.5, "[10] 可视化与英文写作（M6）", "17 张图表集；英文摘要+章节（附中文对照）\n报告初稿：摘要/7章/技术路线/参考文献/学习体会"),
        (65.4, 14.6, "[11] 检查点（第15周）", "图表集、英文、初稿\n实验日志\n2026-12-16"),
        (82.4, 14.6, "[12] 定稿答辩（M7）", "第16周：报告定稿\n代码整理 / PPT\n答辩"),
    ]
    for x, w, t, b in boxes3:
        box(x, y3, w, h, t, b)
    arrow(27.0, y3 + h / 2, 29.4, y3 + h / 2); arrow(62.9, y3 + h / 2, 65.4, y3 + h / 2)
    arrow(80.0, y3 + h / 2, 82.4, y3 + h / 2)
    arrow(17.7, y2, 17.7, y3 + h); arrow(87.0, y2, 87.0, y3 + h)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01)
    fig.savefig(FIG / "fig1-1_roadmap.png", bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- 类别分布与划分
def fig_class_split():
    splits = {"训练": [447, 191, 148, 359, 3], "验证": [399, 212, 251, 364, 4], "测试": [379, 251, 153, 336, 5]}
    x = np.arange(3); w = 0.56
    fig, ax = plt.subplots(figsize=(6.8, 3.8))
    bottom = np.zeros(3)
    for i, cn in enumerate(CN):
        vals = np.array([splits[s][i] for s in splits])
        bars = ax.bar(x, vals, width=w, bottom=bottom, color=COLORS[i], alpha=0.9, label=cn, edgecolor="white", linewidth=0.6)
        for xi, v, b in zip(x, vals, bottom):
            if v >= 40:
                ax.text(xi, b + v / 2, f"{cn} {v}", ha="center", va="center", fontsize=8.5, color="white")
        bottom += vals
    for xi, s in zip(x, splits):
        tot = sum(splits[s][:3])
        ax.text(xi, tot + 18, f"共 {tot} 框\n{splits[s][3]} 帧 / 空帧 {splits[s][4]}", ha="center", va="bottom", fontsize=8.4)
    ax.set_xticks(x)
    ax.set_xticklabels(list(splits), fontsize=9)
    ax.set_ylabel("标注框数 / 个")
    ax.set_ylim(0, 1050)
    ax.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.11), fontsize=8)
    ax.grid(True, axis="y", ls=":", lw=0.45, alpha=0.6)
    fig.tight_layout()
    fig.savefig(FIG / "fig2-1_class_split.png", bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- 样本示例
def fig_samples():
    files = sorted((LBL_DIR / "test").rglob("*.txt"))
    cands = []
    for f in files:
        rel = f.relative_to(LBL_DIR / "test").with_suffix(".png").as_posix()
        gts = load_gt(f)
        if len(gts) < 2:
            continue
        cls_set = {g["cls"] for g in gts}
        cands.append((len(cls_set), len(gts), rel, gts))
    # 优先 3 类齐全，其次 2 类；按 session 去重取 4 张
    cands.sort(key=lambda x: (-x[0], -x[1], x[2]))
    picks, seen = [], set()
    for ncls, nbox, rel, gts in cands:
        sess = rel.split("/")[0]
        if sess in seen:
            continue
        picks.append((rel, gts)); seen.add(sess)
        if len(picks) >= 4:
            break
    F_BIG = ImageFont.truetype(FONT, 24)
    F_SML = ImageFont.truetype(FONT, 19)
    CW, CH, GAP, BAR = 640, 480, 12, 44
    canvas = Image.new("RGB", (2 * CW + GAP, 2 * (CH + BAR) + GAP), "white")
    d = ImageDraw.Draw(canvas)
    for k, (rel, gts) in enumerate(picks):
        im = Image.open(IMG_DIR / "test" / rel).convert("RGB")
        dd = ImageDraw.Draw(im)
        for g in gts:
            x1, y1, x2, y2 = g["box"]
            col = COLORS[g["cls"]]
            dd.rectangle([x1, y1, x2, y2], outline=col, width=3)
            dd.text((x1 + 2, max(0, y1 - 16)), CN[g["cls"]], font=F_BIG,
                    fill="white", stroke_width=3, stroke_fill=tuple(int(c * 0.6) for c in tuple(int(col[i:i+2], 16) for i in (1, 3, 5))))
        r, c = divmod(k, 2)
        x0, y0 = c * (CW + GAP), r * (CH + BAR + GAP)
        canvas.paste(im, (x0, y0))
        cnt = Counter(g["cls"] for g in gts)
        txt = "、".join(f"{CN[j]}×{cnt[j]}" for j in range(3) if cnt[j])
        d.text((x0 + 4, y0 + CH + 4), f"({chr(97 + k)}) {rel}  GT: {txt}", font=F_SML, fill=(35, 35, 35))
    canvas.save(FIG / "fig2-2_samples.png", dpi=(300, 300))
    print("sample picks:", [p[0] for p in picks])


# ---------------------------------------------------------------- 框尺寸分布
def fig_box_size():
    byc = defaultdict(list)
    allboxes = []
    for sp in ["train", "val", "test"]:
        for f in sorted((LBL_DIR / sp).rglob("*.txt")):
            for g in load_gt(f):
                w = g["box"][2] - g["box"][0]; h = g["box"][3] - g["box"][1]
                byc[g["cls"]].append((w, h, w * h)); allboxes.append(w * h)
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.5))
    ax = axes[0]
    bins = np.arange(15, 105, 3)
    for c in range(3):
        ws = [x[0] for x in byc[c]]
        ax.hist(ws, bins=bins, histtype="stepfilled", alpha=0.35, color=COLORS[c], edgecolor=COLORS[c], linewidth=1.4,
                label=f"{CN[c]}（中位 {np.median(ws):.0f}px）")
    ax.axvline(32, color="#666666", ls="--", lw=1.0)
    ax.text(33, ax.get_ylim()[1] * 0.86, "COCO 小目标阈值 32px", fontsize=7.0, color="#555555")
    ax.set_xlabel("标注框宽度 / px（原图 640×480 像素）")
    ax.set_ylabel("框数量 / 个")
    ax.set_title("(a) 各类别框宽度分布", loc="left", fontsize=9.2)
    ax.legend(frameon=False, fontsize=7.8)
    ax2 = axes[1]
    labels = CN
    small = [sum(1 for a in [x[2] for x in byc[c]] if a < 32 * 32) for c in range(3)]
    med = [sum(1 for a in [x[2] for x in byc[c]] if 32 * 32 <= a <= 96 * 96) for c in range(3)]
    large = [len(byc[c]) - small[c] - med[c] for c in range(3)]
    y = np.arange(3); left = np.zeros(3)
    for vals, name, col in [(small, "小目标（<32²）", "#C0504D"), (med, "中目标（32²—96²）", "#9BBB59"), (large, "大目标（>96²）", "#8064A2")]:
        ratios = np.array(vals) / np.array([len(byc[c]) for c in range(3)]) * 100
        ax2.barh(y, ratios, left=left, color=col, alpha=0.88, label=name, height=0.55)
        for yi, r, l in zip(y, ratios, left):
            if r > 5:
                ax2.text(l + r / 2, yi, f"{r:.1f}%", ha="center", va="center", fontsize=8, color="white")
        left += ratios
    ax2.set_yticks(y); ax2.set_yticklabels(CN, fontsize=9)
    ax2.invert_yaxis()
    ax2.set_xlim(0, 100); ax2.set_xlabel("占比 / %")
    ax2.set_title("(b) 各类别 COCO 尺寸分级占比", loc="left", fontsize=10)
    ax2.legend(frameon=False, fontsize=7.4, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=3)
    fig.tight_layout()
    fig.savefig(FIG / "fig2-3_box_size.png", bbox_inches="tight")
    plt.close(fig)
    n = len(allboxes)
    print("all boxes", n, "small%", round(sum(1 for a in allboxes if a < 1024) / n * 100, 1))


# ---------------------------------------------------------------- 清洗前后
def fig_cleaning():
    st = json.loads((M2_ROOT / "outputs" / "cleaning" / "cleaning_stats.json").read_text(encoding="utf-8"))
    split_names = ["train", "val", "test"]; labels = ["训练", "验证", "测试"]
    before_img = [st["splits"][s]["local_before"] for s in split_names]
    after_img = [st["splits"][s]["local_after"] for s in split_names]
    before_box = [st["splits"][s]["boxes_before"] for s in split_names]
    after_box = [st["splits"][s]["boxes_after"] for s in split_names]
    before_emp = [st["splits"][s]["empty_before"] for s in split_names]
    after_emp = [st["splits"][s]["empty_after"] for s in split_names]
    fig, axes = plt.subplots(1, 3, figsize=(7.8, 3.1))
    specs = [("(a) 图像帧数", before_img, after_img, "帧"), ("(b) 标注框数", before_box, after_box, "框"), ("(c) 空帧数", before_emp, after_emp, "帧")]
    cols_b = ["#9DB7D5", "#D9B382", "#9DB7D5"]
    for ax, (title, b, a, unit) in zip(axes, specs):
        x = np.arange(3)
        ax.bar(x - 0.18, b, width=0.36, color="#B7B7B7", label="清洗前", alpha=0.9)
        ax.bar(x + 0.18, a, width=0.36, color="#3B6EA8", label="清洗后", alpha=0.9)
        for xi, v in zip(x - 0.18, b):
            ax.text(xi, v + max(b) * 0.02, str(v), ha="center", fontsize=7.6)
        for xi, v in zip(x + 0.18, a):
            ax.text(xi, v + max(b) * 0.02, str(v), ha="center", fontsize=7.6)
        ax.set_xticks(x); ax.set_xticklabels(["训练", "验证", "测试"], fontsize=8.6)
        ax.set_title(title, loc="left", fontsize=9.8)
        ax.set_ylabel(f"{unit} / 个")
        ax.legend(frameon=False, fontsize=7.2, loc="upper right")
        ax.set_ylim(0, max(b) * 1.28)
        ax.grid(True, axis="y", ls=":", lw=0.45, alpha=0.6)
    fig.tight_layout()
    fig.savefig(FIG / "fig2-4_cleaning.png", bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- 检测结果示例
def fig_detection_examples():
    preds = json.loads(WBF_PRED.read_text(encoding="utf-8"))
    files = sorted((LBL_DIR / "test").rglob("*.txt"))
    cands = []
    for f in files:
        rel = f.relative_to(LBL_DIR / "test").with_suffix(".png").as_posix()
        gts = load_gt(f)
        if len(gts) < 2:
            continue
        ps = [p for p in preds.get(rel, []) if p["conf"] >= 0.25]
        if len(ps) != len(gts):
            continue
        # 所有 GT 在 IoU>=0.5 同类匹配且置信度较高者优先
        def iou(a, b):
            ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
            inter = ix * iy; ua = (a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - inter
            return inter / ua if ua > 0 else 0
        used = set(); ok = True; minconf = 1.0
        for p in ps:
            best = None
            for j, g in enumerate(gts):
                if j in used or g["cls"] != p["cls"]:
                    continue
                v = iou(p["box"], g["box"])
                if v >= 0.5 and (best is None or v > best[0]):
                    best = (v, j)
            if best is None:
                ok = False; break
            used.add(best[1]); minconf = min(minconf, p["conf"])
        if ok and len(used) == len(gts):
            ncls = len({g["cls"] for g in gts})
            cands.append((ncls, minconf, rel, gts, ps))
    cands.sort(key=lambda x: (-x[0], -x[1], x[2]))
    picks, seen = [], set()
    for ncls, mc, rel, gts, ps in cands:
        sess = rel.split("/")[0]
        if sess in seen:
            continue
        picks.append((rel, gts, ps)); seen.add(sess)
        if len(picks) >= 4:
            break
    print("detection example picks:", [p[0] for p in picks])
    F_MID = ImageFont.truetype(FONT, 20); F_SML = ImageFont.truetype(FONT, 19)
    CW, CH, GAP, BAR = 640, 480, 12, 44
    canvas = Image.new("RGB", (2 * CW + GAP, 2 * (CH + BAR) + GAP), "white")
    d = ImageDraw.Draw(canvas)
    for k, (rel, gts, ps) in enumerate(picks):
        im = Image.open(IMG_DIR / "test" / rel).convert("RGB")
        dd = ImageDraw.Draw(im)
        for g in gts:
            x1, y1, x2, y2 = g["box"]
            dd.rectangle([x1 - 2, y1 - 2, x2 + 2, y2 + 2], outline=(0, 150, 60), width=2)
            dd.text((x1 + 2, max(0, y1 - 30)), f"GT:{CN[g['cls']]}", font=F_SML, fill="white", stroke_width=3, stroke_fill=(0, 95, 35))
        for p in ps:
            x1, y1, x2, y2 = p["box"]
            col = COLORS[p["cls"]]
            dd.rectangle([x1, y1, x2, y2], outline=col, width=4)
            dd.text((x1 + 2, min(CH - 16, y2 + 2)), f"{CN[p['cls']]} {p['conf']:.2f}", font=F_SML, fill="white",
                    stroke_width=3, stroke_fill=tuple(int(int(col[i:i+2], 16) * 0.6) for i in (1, 3, 5)))
        r, c = divmod(k, 2)
        x0, y0 = c * (CW + GAP), r * (CH + BAR + GAP)
        canvas.paste(im, (x0, y0))
        cnt = Counter(g["cls"] for g in gts)
        txt = "、".join(f"{CN[j]}×{cnt[j]}" for j in range(3) if cnt[j])
        d.text((x0 + 4, y0 + CH + 4), f"({chr(97 + k)}) {rel}  GT {len(gts)} 框：{txt}；TP={len(ps)}，FP=0，FN=0", font=F_SML, fill=(35, 35, 35))
    canvas.save(FIG / "fig5-1_detection_examples.png", dpi=(300, 300))


def copy_reused():
    pairs = [
        (M4_FIG / "fig5-1_metrics_bar.png", "fig4-1_metrics_bar.png"),
        (M4_FIG / "fig4-1_tradeoff.png", "fig4-2_tradeoff.png"),
        (M4_FIG / "fig5-2_tuning_change.png", "fig4-3_tuning_change.png"),
        (M5_FIG / "fig3-2_opt_delta.png", "fig4-4_opt_delta.png"),
        (M5_FIG / "fig3-3_multires.png", "fig4-5_multires.png"),
        (M5_FIG / "fig4-1_error_types.png", "fig4-6_error_types.png"),
        (M5_FIG / "fig4-2_per_class_ap.png", "fig4-7_per_class_ap.png"),
        (M5_FIG / "fig5-1_opt_metrics_bar.png", "fig4-8_opt_metrics_bar.png"),
        (M5_FIG / "fig_case_case1.png", "fig5-2_case_class_confusion.png"),
        (M5_FIG / "fig_case_case5.png", "fig5-3_case_c3_duplicates.png"),
        (M5_FIG / "fig_case_case6.png", "fig5-4_case_low_iou.png"),
    ]
    for src, dst in pairs:
        if not src.exists():
            print("[warn] missing", src)
            continue
        shutil.copy2(src, FIG / dst)



# ================================================================ 报告版面可读版（紧凑尺寸/较大字号）
M4_ART = Path(r"D:/Downloads/机器学习/M4-对比实验（第14周）/outputs")
M5_ART = Path(r"D:/Downloads/机器学习/M5-优化与失败归因（第14周）/outputs")
M5_RAW = Path(r"D:/Downloads/ml_m5_data/outputs")


def _m4_rows():
    d = json.loads((M4_ART / "summary.json").read_text(encoding="utf-8"))
    return {r["tag"]: r for r in d["rows"]}


def _m5_rows():
    d = json.loads((M5_ART / "summary_m5.json").read_text(encoding="utf-8"))
    return {r["tag"]: r for r in d["rows"]}


def fig_metrics_bar_compact():
    rows = _m4_rows()
    items = [("B0-M2", "B0-M2\n(YOLOv10n 60ep)"), ("B0-20", "B0-20\n(20ep对照)"),
             ("C1-T1", "C1-T1\n(YOLOv10s)"), ("C2-T1", "C2-T1\n(YOLOv8s 最优)"), ("C3-T1", "C3-T1\n(RT-DETR-L)")]
    metrics = [("map50_95", "mAP@0.5:0.95", "#2F5597"), ("map50", "mAP@0.5", "#8FAADC"), ("f1", "F1", "#F4B183")]
    fig, ax = plt.subplots(figsize=(7.0, 3.6))
    y = np.arange(len(items)); hh = 0.26
    for j, (mk, lab, col) in enumerate(metrics):
        vals = [rows[t][mk] * 100 for t, _ in items]
        ax.barh(y + (j - 1) * hh, vals, height=hh, color=col, label=lab, alpha=0.95)
        for yi, v in zip(y + (j - 1) * hh, vals):
            ax.text(v + 0.6, yi, f"{v:.1f}", va="center", fontsize=6.8)
    ax.set_yticks(y); ax.set_yticklabels([lab for _, lab in items], fontsize=7.6)
    ax.invert_yaxis(); ax.set_xlim(0, 112); ax.set_xlabel("指标值 / %")
    ax.legend(frameon=False, ncol=3, loc="lower right", fontsize=7.2)
    ax.grid(True, axis="x", ls=":", lw=0.45, alpha=0.6)
    fig.tight_layout(); fig.savefig(FIG / "fig4-1_metrics_bar.png", bbox_inches="tight"); plt.close(fig)


def fig_tradeoff_compact():
    with (M4_ART / "comparison_table.csv").open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    color = {"YOLOv10n": "#8C8C8C", "YOLOv10s": "#3B6EA8", "YOLOv8s": "#D18B47", "RT-DETR-L": "#5C8F63"}
    dx = {"B0-M2": 0.93, "B0-20": 1.07, "C1-init": 0.93, "C1-T2": 1.08, "C1-T1": 1.0,
          "C2-T1": 1.06, "C2-T2": 0.94, "C2-init": 1.0, "C3-T1": 1.0, "C3-init": 1.0}
    off = {"B0-M2": (16, 4), "B0-20": (16, -11), "C1-T1": (18, 5), "C1-init": (-20, 7),
           "C1-T2": (12, -12), "C2-T2": (-2, 9), "C2-T1": (26, 1), "C2-init": (20, -12),
           "C3-T1": (-8, 10), "C3-init": (8, -12)}
    fig, ax = plt.subplots(figsize=(7.0, 4.4))
    for r in rows:
        tag = r["tag"]; col = color[r["model"]]
        grp = r["group"]
        fc, alpha = ("white", 1.0) if grp == "初始" else (col, 0.85 if grp == "调参" else 0.45)
        x = float(r["params_M"]) * dx.get(tag, 1.0); yv = float(r["map50_95"]) * 100
        size = max(18, float(r["fps_640"]) * 2.6)
        ax.scatter(x, yv, s=size, c=[fc], edgecolors=[col], linewidths=1.2, alpha=alpha, zorder=3)
        ox, oy = off.get(tag, (0, 9))
        ax.annotate(tag, (x, yv), xytext=(ox, oy), textcoords="offset points", ha="center", fontsize=6.9, color="#222222")
    ax.set_xscale("log"); ax.set_xticks([2.74, 8.07, 11.14, 32.81])
    ax.set_xticklabels(["2.74", "8.07", "11.14", "32.81"]); ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_xlim(2.0, 50); ax.set_ylim(24, 80)
    ax.set_xlabel("参数量 / M（对数刻度）"); ax.set_ylabel("mAP@0.5:0.95 / %")
    ax.grid(True, ls=":", lw=0.45, alpha=0.6)
    handles = [plt.Line2D([], [], marker="o", ls="", color=color[m], label=m) for m in ("YOLOv10n", "YOLOv10s", "YOLOv8s", "RT-DETR-L")]
    handles.append(plt.Line2D([], [], marker="o", ls="", markerfacecolor="white", markeredgecolor="#555555", label="空心=初始，实心=调参，半透明=基线"))
    ax.legend(handles=handles, frameon=False, fontsize=6.9, loc="lower left", labelspacing=0.3)
    fig.tight_layout(); fig.savefig(FIG / "fig4-2_tradeoff.png", bbox_inches="tight"); plt.close(fig)


def fig_tuning_compact():
    rows = _m4_rows()
    fig, axes = plt.subplots(1, 3, figsize=(7.4, 3.1))
    groups = [("YOLOv10s", ["C1-init", "C1-T1", "C1-T2"], "#3B6EA8"),
              ("YOLOv8s", ["C2-init", "C2-T1", "C2-T2"], "#D18B47"),
              ("RT-DETR-L", ["C3-init", "C3-T1"], "#5C8F63")]
    for ax, (model, tags, col) in zip(axes, groups):
        vals = [rows[t]["map50_95"] * 100 for t in tags]
        xs = np.arange(len(tags))
        ax.plot(xs, vals, color=col, lw=1.2, ls=":", zorder=1)
        for i, v in enumerate(vals):
            ax.scatter(i, v, s=38, color=col if i else "white", edgecolors=col, linewidths=1.4, zorder=3)
            d = v - vals[0]
            ax.annotate(f"{v:.2f}" + ("" if i == 0 else f"\n({d:+.2f})"), (i, v),
                        xytext=(0, 7 if d >= 0 or i == 0 else -17), textcoords="offset points", ha="center", fontsize=6.6)
        ax.set_xticks(xs); ax.set_xticklabels(tags, fontsize=7.0)
        ax.set_title(model, fontsize=8.6)
        pad = max(0.8, (max(vals) - min(vals)) * 0.55)
        ax.set_ylim(min(vals) - pad, max(vals) + pad * 1.15)
        ax.set_ylabel("mAP@0.5:0.95 / %", fontsize=7.4)
        ax.tick_params(axis="y", labelsize=7.0)
        ax.grid(True, axis="y", ls=":", lw=0.4, alpha=0.6)
    fig.tight_layout(); fig.savefig(FIG / "fig4-3_tuning_change.png", bbox_inches="tight"); plt.close(fig)


def fig_opt_delta_compact():
    rows = _m5_rows()
    sel = [r for r in rows.values() if r["kind"] in ("训练优化", "推理优化(高分辨率)", "推理优化(TTA)", "模型融合(WBF)")]
    sel = sorted(sel, key=lambda r: r["d_map50_95_vs_m4ref_pp"])
    tags = [r["tag"] for r in sel]; d95 = [r["d_map50_95_vs_m4ref_pp"] for r in sel]; d50 = [r["d_map50_vs_m4ref_pp"] for r in sel]
    fig, ax = plt.subplots(figsize=(7.0, 3.7))
    y = np.arange(len(sel))
    ax.barh(y, d95, color=["#2E7D32" if v >= 0 else "#B03A2E" for v in d95], alpha=0.85, height=0.6)
    for yi, v, v50 in zip(y, d95, d50):
        ax.text(v + (0.08 if v >= 0 else -0.08), yi, f"{v:+.2f} ({v50:+.2f})", va="center",
                ha="left" if v >= 0 else "right", fontsize=6.8)
    ax.axvline(0, color="#333333", lw=0.8)
    ax.set_yticks(y); ax.set_yticklabels(tags, fontsize=7.2)
    lim = max(abs(min(d95)), abs(max(d95))) * 1.55 + 0.4
    ax.set_xlim(-lim, lim); ax.set_xlabel("相对 M4 最优 C2-T1 的 ΔmAP / 百分点（括号内为 mAP@0.5）", fontsize=7.2)
    ax.tick_params(axis="x", labelsize=7.0)
    ax.grid(True, axis="x", ls=":", lw=0.4, alpha=0.6)
    fig.tight_layout(); fig.savefig(FIG / "fig4-4_opt_delta.png", bbox_inches="tight"); plt.close(fig)


def fig_multires_compact():
    inf = json.loads((M5_RAW / "inference_metrics.json").read_text(encoding="utf-8"))
    mr = inf["multires"]["entries"]
    sizes = sorted(int(k) for k in mr)
    m95 = [mr[str(z)]["metrics"]["map50_95"] * 100 for z in sizes]
    m50 = [mr[str(z)]["metrics"]["map50"] * 100 for z in sizes]
    fps = [mr[str(z)]["fps_batch1"] for z in sizes]
    fig, ax = plt.subplots(figsize=(6.6, 3.5))
    ax.plot(sizes, m95, "o-", color="#3B6EA8", lw=1.4, ms=4, label="mAP@0.5:0.95")
    ax.plot(sizes, m50, "s--", color="#D18B47", lw=1.1, ms=3.5, label="mAP@0.5")
    for z, v in zip(sizes, m95):
        ax.annotate(f"{v:.2f}", (z, v), xytext=(0, 6), textcoords="offset points", ha="center", fontsize=6.8)
    ax.set_xlabel("推理输入分辨率 imgsz", fontsize=7.8); ax.set_ylabel("测试集指标 / %", fontsize=7.8)
    ax.set_xticks(sizes); ax.tick_params(labelsize=7.4); ax.grid(True, ls=":", lw=0.4, alpha=0.6)
    ax2 = ax.twinx()
    ax2.plot(sizes, fps, "^-.", color="#5C8F63", lw=1.1, ms=4, label="FPS")
    ax2.set_ylabel("FPS（batch=1）", fontsize=7.8); ax2.tick_params(labelsize=7.4)
    ax2.spines["top"].set_visible(False)
    lines = ax.get_lines() + ax2.get_lines()
    ax.legend(lines, [l.get_label() for l in lines], frameon=False, fontsize=6.8, loc="lower left")
    fig.tight_layout(); fig.savefig(FIG / "fig4-5_multires.png", bbox_inches="tight"); plt.close(fig)


ERR_ORDER = ["无近似预测漏检", "类别混淆漏检", "定位偏差", "类别混淆", "重复框", "背景误检", "tp_loose_iou"]
ERR_LABEL = {"无近似预测漏检": "漏检-无近似", "类别混淆漏检": "漏检-类别混淆", "定位偏差": "误检-定位偏差",
             "类别混淆": "误检-类别混淆", "重复框": "误检-重复框", "背景误检": "误检-背景", "tp_loose_iou": "TP但IoU<0.75"}
ERR_COLOR = {"无近似预测漏检": "#D9A441", "类别混淆漏检": "#8A3B3B", "定位偏差": "#5B8DB8", "类别混淆": "#7B5EA7",
             "重复框": "#9C9C9C", "背景误检": "#B03A2E", "tp_loose_iou": "#A9C9A4"}


def fig_error_types_compact():
    fs = json.loads((M5_RAW / "failure_stats.json").read_text(encoding="utf-8"))
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.9), gridspec_kw={"width_ratios": [2.6, 1.0]})
    panels = [(axes[0], ["b0_m2", "c1_t1", "c2_t1", "c2_t2", "o1_cos", "o2_800", "wbf_c1", "wbf_hr"], "(a) YOLO 系列与融合配置"),
              (axes[1], ["c3_init", "c3_t1"], "(b) RT-DETR-L（注意量级）")]
    handles = None
    for ax, keys, title in panels:
        labels = [fs[k]["tag"] for k in keys]
        y = np.arange(len(keys)); left = np.zeros(len(keys))
        totals = [sum(fs[k]["error_counts"].get(c, 0) for c in ERR_ORDER) for k in keys]
        for c in ERR_ORDER:
            vals = np.array([fs[k]["error_counts"].get(c, 0) for k in keys], dtype=float)
            ax.barh(y, vals, left=left, color=ERR_COLOR[c], label=ERR_LABEL[c], height=0.66, edgecolor="white", linewidth=0.3)
            left += vals
        for yi, tot in zip(y, totals):
            ax.text(tot + max(totals) * 0.015, yi, f"{int(tot)}", va="center", fontsize=6.6)
        ax.set_yticks(y); ax.set_yticklabels(labels, fontsize=7.2); ax.invert_yaxis()
        ax.set_title(title, loc="left", fontsize=8.0)
        ax.set_xlim(0, max(totals) * 1.18)
        ax.tick_params(axis="x", labelsize=6.8)
        ax.grid(True, axis="x", ls=":", lw=0.4, alpha=0.6)
    axes[0].set_xlabel("错误 / 低IoU TP 数量（conf=0.25，匹配 IoU=0.5）", fontsize=7.2)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, fontsize=6.4, ncol=4, loc="lower center", bbox_to_anchor=(0.5, -0.06), columnspacing=0.8, handlelength=1.2)
    fig.tight_layout(rect=(0, 0.08, 1, 1)); fig.savefig(FIG / "fig4-6_error_types.png", bbox_inches="tight"); plt.close(fig)


def fig_per_class_compact():
    fs = json.loads((M5_RAW / "failure_stats.json").read_text(encoding="utf-8"))
    keys = ["b0_m2", "c1_t1", "c2_t1", "c2_t2", "c3_t1", "o1_cos", "wbf_hr"]
    labels = [fs[k]["tag"] for k in keys]
    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    x = np.arange(len(keys)); w = 0.26
    for i, (cn, en) in enumerate(zip(CN, ["cockroach", "mouse", "rat"])):
        vals = [fs[k]["metrics"]["per_class"][en]["ap50_95"] * 100 for k in keys]
        ax.bar(x + (i - 1) * w, vals, width=w, label=cn, color=COLORS[i], alpha=0.86)
        for xi, v in zip(x + (i - 1) * w, vals):
            ax.text(xi, v + 0.7, f"{v:.0f}", ha="center", fontsize=5.9)
    ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=7.0)
    ax.set_ylabel("AP@0.5:0.95 / %", fontsize=7.6); ax.set_ylim(0, 95); ax.tick_params(axis="y", labelsize=7.0)
    ax.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.10), fontsize=7.2)
    ax.grid(True, axis="y", ls=":", lw=0.4, alpha=0.6)
    fig.tight_layout(); fig.savefig(FIG / "fig4-7_per_class_ap.png", bbox_inches="tight"); plt.close(fig)


def fig_opt_bar_compact():
    rows = _m5_rows()
    picks = ["B0-M2", "C2-T1", "O1-cos", "O2-800-40ep", "MR-C2T1@768", "TTA-C2T1", "WBF-C2T1C1T1", "WBF-C2T1C2T2"]
    short = ["B0-M2", "C2-T1", "O1-cos", "O2-800", "MR@768", "TTA", "WBF-C1", "WBF-C2"]
    sel_rows = []
    for t in picks:
        if t in rows:
            sel_rows.append(rows[t])
        else:
            cand = [v for k, v in rows.items() if k.startswith(t)]
            sel_rows.append(cand[0])
    metrics = [("map50_95", "mAP@0.5:0.95", "#2F5597"), ("map50", "mAP@0.5", "#8FAADC"), ("f1", "F1", "#F4B183")]
    fig, ax = plt.subplots(figsize=(7.4, 3.7))
    x = np.arange(len(picks)); w = 0.26
    for j, (mk, lab, col) in enumerate(metrics):
        vals = [float(r[mk]) * 100 for r in sel_rows]
        ax.bar(x + (j - 1) * w, vals, width=w, color=col, label=lab, alpha=0.94)
        for xi, v in zip(x + (j - 1) * w, vals):
            ax.text(xi, v + 0.4, f"{v:.1f}", ha="center", va="bottom", fontsize=5.6, rotation=90)
    ax.set_xticks(x); ax.set_xticklabels(short, fontsize=7.0)
    ax.set_ylabel("指标值 / %", fontsize=7.6); ax.set_ylim(55, 108); ax.tick_params(axis="y", labelsize=7.0)
    ax.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.10), fontsize=7.0)
    ax.grid(True, axis="y", ls=":", lw=0.4, alpha=0.6)
    fig.tight_layout(); fig.savefig(FIG / "fig4-8_opt_metrics_bar.png", bbox_inches="tight"); plt.close(fig)


def compact_all():
    fig_metrics_bar_compact()
    fig_tradeoff_compact()
    fig_tuning_compact()
    fig_opt_delta_compact()
    fig_multires_compact()
    fig_error_types_compact()
    fig_per_class_compact()
    fig_opt_bar_compact()



# ================================================================ 失败案例图（大字号重绘，内容同 M5 案例1/5/6）
M5_ROOT = Path(r"D:/Downloads/机器学习/M5-优化与失败归因（第14周）")
M5_PRED = Path(r"D:/Downloads/ml_m5_data/preds")


def _iou(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy; ua = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / ua if ua > 0 else 0.0


def _match_panel(gt, preds, thr=0.25):
    ps = sorted([p for p in preds if p["conf"] >= thr], key=lambda x: -x["conf"])
    used, status = set(), []
    tp = fp = 0
    for p in ps:
        bj, bi = -1, 0.0
        for j, g in enumerate(gt):
            if j in used or g["cls"] != p["cls"]:
                continue
            v = _iou(p["box"], g["box"])
            if v > bi:
                bi, bj = v, j
        if bi >= 0.5 and bj >= 0:
            used.add(bj); tp += 1; status.append((p, "TP", round(bi, 3)))
        else:
            fp += 1; status.append((p, "FP", round(bi, 3)))
    fn = [j for j in range(len(gt)) if j not in used]
    return status, fn, (tp, fp, len(fn))


def _draw_panel(img, gt, status, fn_idx, title):
    from PIL import ImageDraw, ImageFont
    F_T = ImageFont.truetype(FONT, 21); F_L = ImageFont.truetype(FONT, 19)
    im = img.copy().convert("RGB"); d = ImageDraw.Draw(im)
    for g in gt:
        x1, y1, x2, y2 = g["box"]
        d.rectangle([x1, y1, x2, y2], outline=(0, 150, 60), width=2)
        d.text((x1 + 2, max(0, y1 - 24)), f"GT:{CN[g['cls']]}", font=F_L, fill="white", stroke_width=3, stroke_fill=(0, 95, 35))
    if status is not None:
        for p, st, iou in status:
            x1, y1, x2, y2 = p["box"]
            if st == "TP":
                col, lab = (30, 90, 220), f"TP {CN[p['cls']]} {p['conf']:.2f} IoU={iou:.2f}"
            else:
                col, lab = (220, 45, 45), f"FP {CN[p['cls']]} {p['conf']:.2f}"
            d.rectangle([x1, y1, x2, y2], outline=col, width=4)
            ty = y2 + 2 if y2 + 24 < 480 else max(0, y1 - 48)
            d.text((x1 + 2, ty), lab, font=F_L, fill="white", stroke_width=3, stroke_fill=tuple(int(c * 0.55) for c in col))
        for j in fn_idx or []:
            g = gt[j]; x1, y1, x2, y2 = g["box"]
            d.rectangle([x1 - 3, y1 - 3, x2 + 3, y2 + 3], outline=(255, 140, 0), width=3)
            d.text((x1 + 2, min(456, y2 + 24)), f"FN {CN[g['cls']]}", font=F_L, fill="white", stroke_width=3, stroke_fill=(150, 75, 0))
    bar_h = 34
    dm = ImageDraw.Draw(im)
    dm.rectangle([0, 0, 640, bar_h], fill=(245, 245, 245))
    dm.text((6, 4), title, font=F_T, fill=(25, 25, 25))
    return im


def rerender_cases():
    cases = yaml.safe_load((M5_ROOT / "configs" / "m5_cases.yaml").read_text(encoding="utf-8"))["cases"]
    mapping = {"case1": "fig5-2_case_class_confusion.png", "case5": "fig5-3_case_c3_duplicates.png", "case6": "fig5-4_case_low_iou.png"}
    for case in cases:
        cid = case["id"]
        if cid not in mapping:
            continue
        rel = case["file"]
        gt = load_gt(LBL_DIR / "test" / Path(rel).with_suffix(".txt"))
        img = Image.open(IMG_DIR / "test" / rel).convert("RGB")
        panels = [_draw_panel(img, gt, None, None, f"(a) 真实标签（{len(gt)} 个框）")]
        for i, mk in enumerate(case["models"]):
            key = mk["key"]
            preds = json.loads((M5_PRED / f"{key}_preds.json").read_text(encoding="utf-8")).get(rel, [])
            status, fn_idx, (tp, fp, fn) = _match_panel(gt, preds, 0.25)
            letter = chr(98 + i)
            panels.append(_draw_panel(img, gt, status, fn_idx,
                                      f"({letter}) {mk['label']}  TP={tp} FP={fp} FN={fn}"))
        n = len(panels); cols = n if n <= 3 else 2; rows_n = (n + cols - 1) // cols
        gap = 10
        canvas = Image.new("RGB", (cols * 640 + (cols - 1) * gap, rows_n * 480 + (rows_n - 1) * gap), "white")
        for k, pnl in enumerate(panels):
            r, c = divmod(k, cols)
            canvas.paste(pnl, (c * 650, r * 490))
        canvas.save(FIG / mapping[cid], dpi=(300, 300))
    print("cases rerendered")


def manifest():
    rows = [
        ("图1-1", "fig1-1_roadmap.png", "技术路线图", "01_make_figures.py（新绘制）", "M1—M6"),
        ("图2-1", "fig2-1_class_split.png", "类别分布与数据划分", "01_make_figures.py；数据：ml_m2_data/pest_yolo/labels", "M2"),
        ("图2-2", "fig2-2_samples.png", "测试集样本示例（GT 框）", "01_make_figures.py；数据：images/test + labels/test", "M2"),
        ("图2-3", "fig2-3_box_size.png", "标注框宽度分布与 COCO 尺寸分级", "01_make_figures.py；数据：labels/{train,val,test}", "M1/M2"),
        ("图2-4", "fig2-4_cleaning.png", "数据清洗前后对比", "01_make_figures.py；数据：M2 cleaning_stats.json", "M2"),
        ("图4-1", "fig4-1_metrics_bar.png", "调参后各模型与基线评估指标对比柱状图", "复用 M4 图5-1（scripts/04_make_figures.py）", "M4"),
        ("图4-2", "fig4-2_tradeoff.png", "参数量—mAP@0.5:0.95—FPS 权衡图", "复用 M4 图4-1（scripts/04_make_figures.py）", "M4"),
        ("图4-3", "fig4-3_tuning_change.png", "各模型调参前后 mAP@0.5:0.95 变化图", "复用 M4 图5-2（scripts/04_make_figures.py）", "M4"),
        ("图4-4", "fig4-4_opt_delta.png", "优化前后 mAP@0.5:0.95 相对变化图", "复用 M5 图3-2（scripts/06_make_figures.py）", "M5"),
        ("图4-5", "fig4-5_multires.png", "高分辨率推理扫描图（imgsz—mAP—FPS）", "复用 M5 图3-3（scripts/06_make_figures.py）", "M5"),
        ("图4-6", "fig4-6_error_types.png", "各模型错误类型构成堆叠柱状图", "复用 M5 图4-1（scripts/06_make_figures.py）", "M5"),
        ("图4-7", "fig4-7_per_class_ap.png", "各配置分类别 AP@0.5:0.95 对比图", "复用 M5 图4-2（scripts/06_make_figures.py）", "M5"),
        ("图4-8", "fig4-8_opt_metrics_bar.png", "优化前后评估指标对比柱状图", "复用 M5 图5-1（scripts/06_make_figures.py）", "M5"),
        ("图5-1", "fig5-1_detection_examples.png", "检测结果示例（WBF-C2T1C2T2，全部 TP）", "01_make_figures.py；数据：wbf_hr_preds.json + labels/test", "M5/M6"),
        ("图5-2", "fig5-2_case_class_confusion.png", "失败案例：大鼠被误判为小鼠（类别混淆）", "复用 M5 案例1（scripts/04_visualize_cases.py）", "M4/M5"),
        ("图5-3", "fig5-3_case_c3_duplicates.png", "失败案例：C3-T1 重复框爆炸", "复用 M5 案例5（scripts/04_visualize_cases.py）", "M4/M5"),
        ("图5-4", "fig5-4_case_low_iou.png", "失败案例：大鼠低 IoU 定位与 WBF 改善", "复用 M5 案例6（scripts/04_visualize_cases.py）", "M5"),
    ]
    with (OUT / "figure_manifest.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f); w.writerow(["编号", "文件", "标题", "生成方式/数据来源", "对应实验"]); w.writerows(rows)
    print("manifest:", len(rows), "figures")


def main():
    fig_roadmap()
    fig_class_split()
    fig_samples()
    fig_box_size()
    fig_cleaning()
    fig_detection_examples()
    copy_reused()
    compact_all()
    rerender_cases()
    manifest()
    print("figures written to", FIG)
    for p in sorted(FIG.glob("*.png")):
        print(" -", p.name)


if __name__ == "__main__":
    main()
