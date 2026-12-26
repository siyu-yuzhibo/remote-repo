# -*- coding: utf-8 -*-
"""
M7 甘特图生成（第10—16周计划 vs 实际）
=====================================
输入：无外部数据；计划周次来自第11周《文献与技术路线》表3，实际完成日期来自 M1—M6 实验日志与
      本周 M7 材料完成日期（2026-12-26）。
输出：figures/figB-1_gantt.png（300 dpi）；outputs/gantt_data.csv（绘图数据，便于核对）。

图例：浅蓝空心条 = 计划；绿色实心条 = 按期/提前实际；橙色实心条 = 延期实际；菱形 = 里程碑完成日。
运行：python scripts/01_make_gantt.py
"""
from __future__ import annotations

import csv
from datetime import date, timedelta
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib import font_manager

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "figures"
OUT = ROOT / "outputs"
FONT = r"C:/Windows/Fonts/msyh.ttc"
font_manager.fontManager.addfont(FONT)
plt.rcParams["font.family"] = "Microsoft YaHei"
plt.rcParams["axes.unicode_minus"] = False

WEEK_STARTS = [date(2026, 11, 16) + timedelta(days=7 * i) for i in range(7)]  # W10..W16

# (任务, 计划起, 计划止, 实际起, 实际止, 状态, 备注)
TASKS = [
    ("选题志愿表与阅读疑问", date(2026, 11, 16), date(2026, 11, 22), date(2026, 11, 16), date(2026, 11, 22), "按期", "第10周"),
    ("英文文献清单、笔记与技术路线", date(2026, 11, 23), date(2026, 11, 29), date(2026, 11, 23), date(2026, 11, 28), "提前", "第11周"),
    ("M1 数据获取、EDA与数据字典", date(2026, 11, 30), date(2026, 12, 6), date(2026, 12, 1), date(2026, 12, 5), "按期", "12-05"),
    ("M2 数据清洗与基线", date(2026, 11, 30), date(2026, 12, 6), date(2026, 12, 12), date(2026, 12, 12), "延期", "模板12-12下发，+1周"),
    ("M3 模型设计与初步训练", date(2026, 12, 7), date(2026, 12, 13), date(2026, 12, 12), date(2026, 12, 12), "按期", "12-12"),
    ("M4 对比实验与初步调参", date(2026, 12, 14), date(2026, 12, 20), date(2026, 12, 15), date(2026, 12, 15), "按期", "12-15"),
    ("M5 优化与失败归因", date(2026, 12, 14), date(2026, 12, 20), date(2026, 12, 15), date(2026, 12, 15), "按期", "12-15"),
    ("M6 图表集、英文写作与初稿", date(2026, 12, 21), date(2026, 12, 27), date(2026, 12, 16), date(2026, 12, 16), "提前", "12-16，提前1周"),
    ("M7 定稿、代码仓库、PPT与答辩", date(2026, 12, 28), date(2027, 1, 3), date(2026, 12, 26), date(2026, 12, 26), "提前", "12-26，截止01-03"),
]


def main():
    FIG.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    n = len(TASKS)
    fig, ax = plt.subplots(figsize=(7.4, 4.9), dpi=300)
    yticks, ylabels = [], []
    for i, (name, ps, pe, as_, ae, status, note) in enumerate(TASKS):
        y = n - 1 - i
        yticks.append(y); ylabels.append(name)
        # 计划条（含结束日，画到次日零点）
        ax.barh(y + 0.17, (pe - ps).days + 1, left=ps, height=0.30,
                color="#DCE6F1", edgecolor="#4F81BD", linewidth=0.7, zorder=2)
        # 实际条（单日也至少 0.8 天可见）
        width = max((ae - as_).days + 1, 0.8)
        color = {"按期": "#4F9D69", "提前": "#2E7D5B", "延期": "#D9822B"}[status]
        ax.barh(y - 0.17, width, left=as_, height=0.30, color=color,
                edgecolor="white", linewidth=0.4, zorder=3)
        # 里程碑完成菱形
        ax.plot([ae + timedelta(hours=12)], [y - 0.17], marker="D", markersize=4.2,
                color=color, markeredgecolor="white", markeredgewidth=0.5, zorder=4)
        ax.text(ae + timedelta(days=1.4), y - 0.17, note, va="center", ha="left",
                fontsize=6.9, color="#333333", zorder=5)

    # 周网格与周标签
    for i, ws in enumerate(WEEK_STARTS):
        ax.axvline(ws, color="#BBBBBB", linewidth=0.45, linestyle=":", zorder=1)
        ax.text(ws + timedelta(days=3.5), n - 0.35, f"第{10 + i}周",
                ha="center", va="bottom", fontsize=8.2, color="#1F3864", fontweight="bold")
    end = date(2027, 1, 4)
    ax.axvline(end, color="#BBBBBB", linewidth=0.45, linestyle=":", zorder=1)

    # 当前完成日与截止日
    ax.axvline(date(2026, 12, 26), color="#C0392B", linewidth=0.9, linestyle="--", zorder=5)
    ax.text(date(2026, 12, 26) - timedelta(days=0.5), 4.3, "材料完成 12-26", color="#C0392B",
            fontsize=7.2, ha="center", va="center", rotation=90,
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85), zorder=6)
    ax.axvline(date(2027, 1, 3), color="#7F6000", linewidth=0.9, linestyle="-.", zorder=5)
    ax.text(date(2027, 1, 3) - timedelta(days=0.5), 4.3, "提交截止 01-03", color="#7F6000",
            fontsize=7.2, ha="center", va="center", rotation=90,
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85), zorder=6)

    ax.set_yticks(yticks); ax.set_yticklabels(ylabels, fontsize=8.6)
    ax.set_xlim(date(2026, 11, 15), end)
    ax.set_ylim(-1.25, n - 0.15)
    ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=mdates.MO))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%m-%d"))
    ax.tick_params(axis="x", labelsize=8.0)
    ax.grid(axis="x", color="#E6E6E6", linewidth=0.5, zorder=0)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.set_xlabel("2026-11-16 至 2027-01-03（按周推进）", fontsize=8.6)

    handles = [
        Patch(facecolor="#DCE6F1", edgecolor="#4F81BD", label="计划安排"),
        Patch(facecolor="#4F9D69", label="实际执行（按期/提前）"),
        Patch(facecolor="#D9822B", label="实际执行（延期）"),
        plt.Line2D([], [], marker="D", color="#4F9D69", linestyle="None", markersize=4.5, label="里程碑完成日"),
        plt.Line2D([], [], color="#C0392B", linestyle="--", linewidth=0.9, label="材料完成日"),
        plt.Line2D([], [], color="#7F6000", linestyle="-.", linewidth=0.9, label="提交截止日"),
    ]
    ax.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.0, -0.30), ncol=3,
              fontsize=7.2, frameon=False, handlelength=1.8, columnspacing=1.0)
    ax.set_title("", fontsize=10.5, pad=16)
    fig.tight_layout()
    out_png = FIG / "figB-1_gantt.png"
    fig.savefig(out_png, dpi=300, bbox_inches="tight")
    plt.close(fig)

    # 绘图数据表
    with open(OUT / "gantt_data.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["任务", "计划开始", "计划结束", "实际开始", "实际结束", "状态", "备注"])
        for row in TASKS:
            w.writerow([row[0], row[1].isoformat(), row[2].isoformat(), row[3].isoformat(),
                        row[4].isoformat(), row[5], row[6]])
    print("saved:", out_png)


if __name__ == "__main__":
    main()
