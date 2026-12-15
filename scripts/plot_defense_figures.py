#!/usr/bin/env python3
"""DSP-CMA 课程大作业 · 成员 3（FPGA 全并行 FFT）答辩可视化生成脚本。

设计规范：
  - 视觉体系：Apple Design 极简画廊风（纯白/羊皮纸双浅底、1px 细线、大圆角卡片、无渐变无阴影、高留白）
  - 配色方案：深靛蓝 #465EA6 / 矢车菊蓝 #84A7E8 / 冰浅蓝 #CEE1F2 / 浅丁香粉 #FAE3F6 / 烟霞紫粉 #D59CC2
  - 输出内容（300 DPI）：
      1. fig1_fft_pipeline_arch.png       — 全并行基-2 FFT 流水线、DSP48E2 3 拍与旁路对齐、4S+2 延迟及 valid 链架构图
      2. fig2_fpga_impl_verification.png  — DSP48E2 旁路节省、布局布线资源、250 MHz OOC 时序收敛与对拍闭环总览图

用法（仓库根目录）：
  python3 scripts/plot_defense_figures.py
  python3 scripts/plot_defense_figures.py --out-dir results/defense_figures --dpi 300
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
from datetime import datetime, timezone, timedelta
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # 无界面批处理模式（AGENTS 6.1）

import matplotlib.font_manager as fm
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.gridspec import GridSpec
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

REPO_ROOT = Path(__file__).resolve().parent.parent
TZ_SG = timezone(timedelta(hours=8))

# =============================================================================
# 视觉 Token：用户指定 5 色主调 + Apple Design 中性色与排版体系
# =============================================================================
# 主色板（来自指定配色图）
C_INDIGO = "#465EA6"     # RGB (70, 94, 166)   — 主强调 / fft32_top / DSP48E2 核心通路
C_CORNFLOWER = "#84A7E8" # RGB (132, 167, 232) — 次级蓝 / WNS 正裕量 / 辅助高亮
C_ICE = "#CEE1F2"        # RGB (206, 225, 242) — 冰浅蓝底 / DSP 卡片填充 / 基线对比
C_BLUSH = "#FAE3F6"      # RGB (250, 227, 246) — 浅粉紫底 / valid 链与工程要点卡片
C_ORCHID = "#D59CC2"     # RGB (213, 156, 194) — 烟霞紫粉 / fft64_top / 控制链强调

# Apple Design 中性色（apple-DESIGN.md）
C_CANVAS = "#FFFFFF"     # Pure White 主画布
C_PARCHMENT = "#F5F5F7"  # Apple Parchment 卡片/分节浅灰底
C_PEARL = "#FAFAFC"      # Apple Pearl 柔白表面
C_INK = "#1D1D1F"        # Near-Black Ink 主标题与正文
C_INK_80 = "#333333"     # Ink Muted 80 次级正文
C_INK_48 = "#7A7A7A"     # Ink Muted 48 注释与辅助刻度
C_HAIRLINE = "#E0E0E0"   # 1px Hairline 卡片细边框
C_DIVIDER = "#F0F0F0"    # Divider Soft 轻量网格与分隔线


def setup_apple_typography() -> None:
    """配置 Apple 风格无衬线中英字体（优先 PingFang SC / Inter / Noto Sans CJK SC）。"""
    font_candidates = [
        "/usr/share/fonts/pingFang/pingFangSC/PingFangSC-Regular.otf",
        "/usr/share/fonts/pingFang/pingFangSC/PingFangSC-Semibold.otf",
        "/usr/share/fonts/pingFang/pingFangSC/PingFangSC-Light.otf",
        "/usr/share/fonts/inter/InterVariable.ttf",
        "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    ]
    loaded_names: list[str] = []
    for path in font_candidates:
        if os.path.exists(path):
            try:
                fm.fontManager.addfont(path)
                loaded_names.append(fm.FontProperties(fname=path).get_name())
            except Exception:
                pass

    sys_name = platform.system()
    if sys_name == "Windows":
        preferred = ["PingFang SC", "Microsoft YaHei", "Inter", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
    else:
        preferred = ["PingFang SC", "Inter", "Hiragino Sans GB", "Noto Sans CJK SC", "Noto Sans CJK JP", "DejaVu Sans"]

    seen: set[str] = set()
    font_list = [f for f in (loaded_names + preferred) if not (f in seen or seen.add(f))]

    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": font_list,
        "mathtext.fontset": "dejavusans",
        "axes.unicode_minus": False,
        "figure.facecolor": C_CANVAS,
        "axes.facecolor": C_CANVAS,
        "axes.edgecolor": C_HAIRLINE,
        "axes.linewidth": 0.9,
        "xtick.color": C_INK_48,
        "ytick.color": C_INK_80,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
        "text.color": C_INK,
        "grid.color": C_DIVIDER,
        "grid.linewidth": 0.9,
        "grid.linestyle": "-",
    })


def draw_card(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str = "",
    subtitle: str = "",
    facecolor: str = C_CANVAS,
    edgecolor: str = C_HAIRLINE,
    title_color: str = C_INK,
    sub_color: str = C_INK_80,
    title_size: float = 9.4,
    sub_size: float = 7.9,
    lw: float = 0.9,
    radius: float = 0.14,
    zorder: int = 3,
) -> None:
    """绘制 Apple 风格圆角卡片（扁平无阴影，1px 细描边或表面色差分隔）。"""
    rect = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle=f"round,pad=0.0,rounding_size={radius}",
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=lw,
        zorder=zorder,
    )
    ax.add_patch(rect)
    if title and subtitle:
        ax.text(
            x + w / 2,
            y + h * 0.66,
            title,
            ha="center",
            va="center",
            fontsize=title_size,
            fontweight="semibold",
            color=title_color,
            zorder=zorder + 1,
        )
        ax.text(
            x + w / 2,
            y + h * 0.30,
            subtitle,
            ha="center",
            va="center",
            fontsize=sub_size,
            color=sub_color,
            linespacing=1.35,
            zorder=zorder + 1,
        )
    elif title:
        ax.text(
            x + w / 2,
            y + h / 2,
            title,
            ha="center",
            va="center",
            fontsize=title_size,
            fontweight="semibold",
            color=title_color,
            zorder=zorder + 1,
        )


def draw_pill(
    ax: plt.Axes,
    x: float,
    y: float,
    text: str,
    facecolor: str = C_INDIGO,
    textcolor: str = C_CANVAS,
    edgecolor: str = "none",
    fontsize: float = 8.0,
    pad: float = 0.32,
    ha: str = "center",
    va: str = "center",
    transform=None,
    zorder: int = 6,
) -> None:
    """绘制 Apple 标志性全圆角胶囊标签（rounded.pill）。"""
    kw = {"transform": transform} if transform is not None else {}
    ax.text(
        x,
        y,
        text,
        ha=ha,
        va=va,
        fontsize=fontsize,
        fontweight="semibold",
        color=textcolor,
        bbox=dict(
            boxstyle=f"round,pad={pad},rounding_size=0.8",
            facecolor=facecolor,
            edgecolor=edgecolor,
            linewidth=0.8 if edgecolor != "none" else 0.0,
        ),
        zorder=zorder,
        **kw,
    )


def draw_arrow(
    ax: plt.Axes,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    color: str = C_INDIGO,
    lw: float = 1.25,
    style: str = "-|>",
    ls: str = "-",
    zorder: int = 4,
) -> None:
    """绘制简洁细箭头。"""
    arr = FancyArrowPatch(
        (x1, y1),
        (x2, y2),
        arrowstyle=style,
        mutation_scale=11,
        color=color,
        linewidth=lw,
        linestyle=ls,
        zorder=zorder,
    )
    ax.add_patch(arr)


def load_verified_metrics() -> dict:
    """读取仓库内已验证结果（缺失时回退到已归档的实测常量，不硬编码绝对路径）。"""
    metrics = {
        "dsp_raw": [320, 768],
        "dsp_opt": [136, 392],
        "res_labels": ["BRAM", "DSP48E2", "CARRY8", "CLB FF", "CLB LUT"],
        "cnt_32": [0, 136, 3416, 12154, 24090],
        "cnt_64": [0, 392, 8792, 25863, 60883],
        "t_clk_ns": 4.000,
        "wns_ns": [0.181, 0.100],
        "whs_ns": [0.045, 0.042],
        "latency": [22, 26],
        "endpoints": ["30,545", "87,390"],
        "max_comp_lsb": 0.500,
        "max_mag_lsb": 0.699,
        "sat_cnt": 0,
        "sources": [],
    }

    q10_json = REPO_ROOT / "results" / "20261214T171500_q10_verify" / "metrics_fixedpoint.json"
    if q10_json.exists():
        try:
            data = json.loads(q10_json.read_text(encoding="utf-8"))
            comp_vals = []
            mag_vals = []
            sat_total = 0
            for key in ("N32", "N64"):
                for item in data.get(key, {}).values():
                    if isinstance(item, dict):
                        if "max_abs_comp_err_lsb" in item:
                            comp_vals.append(float(item["max_abs_comp_err_lsb"]))
                        if "max_abs_err_lsb" in item:
                            mag_vals.append(float(item["max_abs_err_lsb"]))
                        sat_total += int(item.get("sat_cnt", 0))
            if comp_vals:
                metrics["max_comp_lsb"] = max(comp_vals)
            if mag_vals:
                metrics["max_mag_lsb"] = max(mag_vals)
            metrics["sat_cnt"] = sat_total
            metrics["sources"].append(str(q10_json.relative_to(REPO_ROOT)))
        except Exception:
            pass

    vivado_meta = REPO_ROOT / "results" / "vivado_xcku5p_8b" / "run_meta.json"
    if vivado_meta.exists():
        metrics["sources"].append(str(vivado_meta.relative_to(REPO_ROOT)))

    return metrics


# =============================================================================
# 图 1：全并行基-2 DIT FFT 流水线与单级蝶形通路结构图（纯结构视图，不含结论性文字）
# =============================================================================
def make_fig1(out_dir: Path, dpi: int) -> Path:
    fig, ax = plt.subplots(figsize=(14.4, 6.2), dpi=dpi)
    ax.set_xlim(0, 14.4)
    ax.set_ylim(0, 6.2)
    ax.axis("off")

    # -------------------------------------------------------------------------
    # Section (a)：顶层全并行流水线结构
    # -------------------------------------------------------------------------
    sec_a = FancyBboxPatch(
        (0.24, 3.16),
        13.92,
        2.82,
        boxstyle="round,pad=0.0,rounding_size=0.18",
        facecolor=C_PARCHMENT,
        edgecolor=C_HAIRLINE,
        linewidth=0.8,
        zorder=1,
    )
    ax.add_patch(sec_a)
    ax.text(
        0.48,
        5.70,
        "(a) 顶层全并行流水线结构",
        fontsize=10.6,
        fontweight="semibold",
        color=C_INK,
        va="center",
    )
    ax.text(
        13.92,
        5.70,
        "L = 4S + 2",
        fontsize=9.2,
        fontweight="semibold",
        color=C_INDIGO,
        ha="right",
        va="center",
    )

    # 拍数标尺
    ruler_y = 5.30
    ax.plot([0.48, 13.92], [ruler_y, ruler_y], color=C_HAIRLINE, lw=1.0, zorder=2)
    ticks = [
        (1.44, "1 拍"),
        (3.64, "4 拍"),
        (5.84, "4 拍"),
        (8.98, "4(S−2) 拍"),
        (12.84, "1 拍"),
    ]
    for tx, tlabel in ticks:
        ax.text(
            tx,
            ruler_y + 0.04,
            tlabel,
            ha="center",
            va="bottom",
            fontsize=8.2,
            color=C_INK_48,
            fontweight="semibold",
            bbox=dict(boxstyle="round,pad=0.14,rounding_size=0.3", facecolor=C_PARCHMENT, edgecolor="none"),
            zorder=3,
        )

    # 主数据通路模块卡片
    y_main = 4.10
    h_main = 1.02
    draw_card(
        ax, 0.48, y_main, 1.92, h_main,
        "输入寄存 / 位倒序",
        "8b×2×N → Q10 (18b)",
        facecolor=C_CANVAS, edgecolor=C_HAIRLINE, title_color=C_INK, sub_color=C_INK_48,
        title_size=9.1, sub_size=7.9,
    )
    draw_card(
        ax, 2.74, y_main, 1.80, h_main,
        "Stage 0",
        "W = +1（0 DSP）",
        facecolor=C_ICE, edgecolor=C_CORNFLOWER, title_color=C_INDIGO, sub_color=C_INK_80,
        title_size=9.2, sub_size=7.9, lw=1.0,
    )
    draw_card(
        ax, 4.94, y_main, 1.80, h_main,
        "Stage 1",
        "W ∈ {+1, −j}（0 DSP）",
        facecolor=C_ICE, edgecolor=C_CORNFLOWER, title_color=C_INDIGO, sub_color=C_INK_80,
        title_size=9.2, sub_size=7.9, lw=1.0,
    )
    draw_card(
        ax, 7.14, y_main, 3.68, h_main,
        "Stage 2 … Stage S−1",
        "N/2 并行蝶形 / 级 · DSP48E2",
        facecolor=C_INDIGO, edgecolor=C_INDIGO, title_color=C_CANVAS, sub_color=C_ICE,
        title_size=9.4, sub_size=8.0, lw=1.1,
    )
    draw_card(
        ax, 11.76, y_main, 2.16, h_main,
        "舍入 / 饱和输出",
        "Q10 → 8b×2×N",
        facecolor=C_CANVAS, edgecolor=C_HAIRLINE, title_color=C_INK, sub_color=C_INK_48,
        title_size=9.1, sub_size=7.9,
    )

    # 主通路箭头
    draw_arrow(ax, 2.40, y_main + h_main / 2, 2.74, y_main + h_main / 2, color=C_INDIGO)
    draw_arrow(ax, 4.54, y_main + h_main / 2, 4.94, y_main + h_main / 2, color=C_INDIGO)
    draw_arrow(ax, 6.74, y_main + h_main / 2, 7.14, y_main + h_main / 2, color=C_INDIGO)
    draw_arrow(ax, 10.82, y_main + h_main / 2, 11.76, y_main + h_main / 2, color=C_INDIGO)
    ax.text(
        11.29,
        y_main + h_main / 2 + 0.14,
        "×1/2 / 级",
        ha="center",
        va="bottom",
        fontsize=7.9,
        color=C_INK_48,
    )

    # 独立 valid 移位链
    y_val = 3.36
    h_val = 0.50
    draw_card(
        ax, 0.48, y_val, 1.92, h_val,
        "in_valid / rst", "",
        facecolor=C_CANVAS, edgecolor=C_ORCHID, title_color=C_INK, title_size=8.8, lw=1.0, radius=0.13,
    )
    draw_card(
        ax, 2.74, y_val, 8.08, h_val,
        "独立 valid 移位寄存器链（4S + 2 拍）", "",
        facecolor=C_BLUSH, edgecolor=C_ORCHID, title_color=C_INK, title_size=8.8, lw=1.0, radius=0.13,
    )
    draw_card(
        ax, 11.76, y_val, 2.16, h_val,
        "out_valid", "",
        facecolor=C_CANVAS, edgecolor=C_ORCHID, title_color=C_INK, title_size=8.8, lw=1.0, radius=0.13,
    )
    draw_arrow(ax, 2.40, y_val + h_val / 2, 2.74, y_val + h_val / 2, color=C_ORCHID, lw=1.25)
    draw_arrow(ax, 10.82, y_val + h_val / 2, 11.76, y_val + h_val / 2, color=C_ORCHID, lw=1.25)

    # -------------------------------------------------------------------------
    # Section (b)：单级蝶形单元 bfly2 内部通路（4 拍 / 级）
    # -------------------------------------------------------------------------
    ax.text(
        0.34,
        2.82,
        "(b) 单级蝶形单元 bfly2 内部通路（4 拍 / 级）",
        fontsize=10.6,
        fontweight="semibold",
        color=C_INK,
        va="center",
    )

    # 左卡：普通旋转因子通路
    panel_l = FancyBboxPatch(
        (0.24, 0.24),
        6.80,
        2.32,
        boxstyle="round,pad=0.0,rounding_size=0.18",
        facecolor=C_PEARL,
        edgecolor=C_HAIRLINE,
        linewidth=0.9,
        zorder=1,
    )
    ax.add_patch(panel_l)
    ax.text(0.48, 2.30, "普通旋转因子：4 × DSP48E2",
            fontsize=9.4, fontweight="semibold", color=C_INDIGO, va="center")

    dsp_box = FancyBboxPatch(
        (0.48, 0.50),
        3.96,
        1.54,
        boxstyle="round,pad=0.0,rounding_size=0.14",
        facecolor=C_ICE,
        edgecolor=C_CORNFLOWER,
        linewidth=1.0,
        zorder=2,
    )
    ax.add_patch(dsp_box)
    ax.text(2.46, 1.84, "DSP48E2（3 拍 · 16×18 → Q25）",
            ha="center", va="center", fontsize=8.1, fontweight="semibold", color=C_INDIGO, zorder=3)

    draw_card(ax, 0.64, 0.68, 1.06, 0.92, "T1", "AREG\nBREG",
              facecolor=C_CANVAS, edgecolor=C_CORNFLOWER, title_color=C_INDIGO, sub_color=C_INK_80,
              title_size=8.6, sub_size=7.5, radius=0.10)
    draw_card(ax, 1.93, 0.68, 1.06, 0.92, "T2", "MREG\nA × B",
              facecolor=C_CANVAS, edgecolor=C_CORNFLOWER, title_color=C_INDIGO, sub_color=C_INK_80,
              title_size=8.6, sub_size=7.5, radius=0.10)
    draw_card(ax, 3.22, 0.68, 1.06, 0.92, "T3", "PREG\nP 输出",
              facecolor=C_CANVAS, edgecolor=C_CORNFLOWER, title_color=C_INDIGO, sub_color=C_INK_80,
              title_size=8.6, sub_size=7.5, radius=0.10)
    draw_arrow(ax, 1.70, 1.14, 1.93, 1.14, color=C_INDIGO, lw=1.1)
    draw_arrow(ax, 2.99, 1.14, 3.22, 1.14, color=C_INDIGO, lw=1.1)

    draw_card(
        ax, 4.82, 0.58, 1.98, 1.38,
        "T4：蝶形合流",
        "复加 / 复减\n×1/2 缩放 + 舍入\nQ10 (18b)",
        facecolor=C_CANVAS, edgecolor=C_HAIRLINE, title_color=C_INK, sub_color=C_INK_80,
        title_size=8.7, sub_size=7.6, radius=0.13,
    )
    draw_arrow(ax, 4.44, 1.27, 4.82, 1.27, color=C_INDIGO, lw=1.25)

    # 右卡：特殊旋转因子旁路
    panel_r = FancyBboxPatch(
        (7.36, 0.24),
        6.80,
        2.32,
        boxstyle="round,pad=0.0,rounding_size=0.18",
        facecolor=C_PEARL,
        edgecolor=C_HAIRLINE,
        linewidth=0.9,
        zorder=1,
    )
    ax.add_patch(panel_r)
    ax.text(7.60, 2.30, "特殊旋转因子旁路（±1, ±j）：0 DSP",
            fontsize=9.4, fontweight="semibold", color=C_INK, va="center")

    draw_card(
        ax, 7.60, 0.66, 1.74, 1.22,
        "符号 / 实虚变换",
        "±1：直通 / 取反\n±j：实虚交换",
        facecolor=C_BLUSH, edgecolor=C_ORCHID, title_color=C_INK, sub_color=C_INK_80,
        title_size=8.6, sub_size=7.6, lw=1.0, radius=0.13,
    )
    draw_card(
        ax, 9.70, 0.66, 1.88, 1.22,
        "T1–T3：对齐寄存",
        "D1 → D2 → D3\n3 拍延迟",
        facecolor=C_CANVAS, edgecolor=C_ORCHID, title_color=C_INK, sub_color=C_INK_80,
        title_size=8.6, sub_size=7.6, lw=1.0, radius=0.13,
    )
    draw_card(
        ax, 11.94, 0.58, 1.98, 1.38,
        "T4：蝶形合流",
        "复加 / 复减\n×1/2 缩放 + 舍入\nQ10 (18b)",
        facecolor=C_CANVAS, edgecolor=C_HAIRLINE, title_color=C_INK, sub_color=C_INK_80,
        title_size=8.7, sub_size=7.6, radius=0.13,
    )
    draw_arrow(ax, 9.34, 1.27, 9.70, 1.27, color=C_ORCHID, lw=1.25)
    draw_arrow(ax, 11.58, 1.27, 11.94, 1.27, color=C_ORCHID, lw=1.25)

    fig.subplots_adjust(left=0.01, right=0.99, top=0.98, bottom=0.02)
    out_path = out_dir / "fig1_fft_pipeline_arch.png"
    fig.savefig(out_path, dpi=dpi)
    plt.close(fig)
    return out_path


# =============================================================================
# 图 2：DSP48E2 数量对比、布局布线资源消耗与 250 MHz 时钟周期组成（纯数据图）
# =============================================================================
def make_fig2(out_dir: Path, dpi: int, m: dict) -> Path:
    dsp_raw = m["dsp_raw"]
    dsp_opt = m["dsp_opt"]
    dsp_sav = [(1.0 - o / r) * 100.0 for r, o in zip(dsp_raw, dsp_opt)]

    res_labels = m["res_labels"]
    cnt_32 = m["cnt_32"]
    cnt_64 = m["cnt_64"]

    t_clk = m["t_clk_ns"]
    wns = m["wns_ns"]
    whs = m["whs_ns"]
    crit = [t_clk - w for w in wns]
    fmax = [1000.0 / c for c in crit]

    fig = plt.figure(figsize=(14.4, 4.6), dpi=dpi)
    gs = GridSpec(1, 3, figure=fig, width_ratios=[1.0, 1.22, 1.22], wspace=0.28)

    def style_ax(ax: plt.Axes, grid_axis: str = "y") -> None:
        ax.set_facecolor(C_PEARL)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        ax.spines["left"].set_color(C_HAIRLINE)
        ax.spines["bottom"].set_color(C_HAIRLINE)
        ax.set_axisbelow(True)
        ax.grid(axis=grid_axis, color=C_DIVIDER, linewidth=1.0, zorder=0)

    # -------------------------------------------------------------------------
    # Panel (a)：DSP48E2 数量对比
    # -------------------------------------------------------------------------
    ax1 = fig.add_subplot(gs[0, 0])
    style_ax(ax1, "y")

    x = np.arange(2)
    w = 0.34
    bars_raw = ax1.bar(x - w / 2, dsp_raw, w, color=C_ICE, edgecolor=C_CORNFLOWER, lw=0.9, zorder=3)
    bars_opt = ax1.bar(x + w / 2, dsp_opt, w, color=[C_INDIGO, C_ORCHID], edgecolor="none", zorder=3)

    for b in bars_raw:
        h = b.get_height()
        ax1.text(b.get_x() + b.get_width() / 2, h + 16, f"{int(h)}",
                 ha="center", va="bottom", fontsize=9.1, color=C_INK_48, fontweight="semibold")
    for idx, (b, sav) in enumerate(zip(bars_opt, dsp_sav)):
        h = b.get_height()
        ax1.text(b.get_x() + b.get_width() / 2, h + 16, f"{int(h)}",
                 ha="center", va="bottom", fontsize=9.6, color=C_INK, fontweight="semibold")
        pill_bg = C_INDIGO if idx == 0 else C_ORCHID
        pill_fg = C_CANVAS if idx == 0 else C_INK
        draw_pill(
            ax1,
            b.get_x() + b.get_width() / 2,
            h + 112,
            f"−{sav:.1f}%",
            facecolor=pill_bg,
            textcolor=pill_fg,
            fontsize=8.2,
            pad=0.26,
        )

    ax1.set_title("(a) DSP48E2 数量对比", fontsize=10.8, fontweight="semibold", pad=12, loc="left", color=C_INK)
    ax1.set_xticks(x)
    ax1.set_xticklabels(["fft32_top\n(32 点, 5 级)", "fft64_top\n(64 点, 6 级)"], fontsize=9.0, color=C_INK_80)
    ax1.set_ylabel("DSP48E2 数量（个）", fontsize=9.2, color=C_INK_80)
    ax1.set_ylim(0, 920)

    leg1 = [
        mpatches.Patch(facecolor=C_ICE, edgecolor=C_CORNFLOWER, label="无旁路基线"),
        mpatches.Patch(facecolor=C_INDIGO, label="fft32 旁路后"),
        mpatches.Patch(facecolor=C_ORCHID, label="fft64 旁路后"),
    ]
    ax1.legend(handles=leg1, frameon=False, fontsize=8.3, loc="upper left")

    # -------------------------------------------------------------------------
    # Panel (b)：布局布线后资源消耗
    # -------------------------------------------------------------------------
    ax2 = fig.add_subplot(gs[0, 1])
    style_ax(ax2, "x")

    y2 = np.arange(len(res_labels))
    h_b = 0.35
    v32_k = [c / 1000.0 for c in cnt_32]
    v64_k = [c / 1000.0 for c in cnt_64]

    ax2.barh(y2 + h_b / 2, v32_k, h_b, color=C_INDIGO, label="fft32_top", zorder=3)
    ax2.barh(y2 - h_b / 2, v64_k, h_b, color=C_ORCHID, label="fft64_top", zorder=3)

    for i in range(len(res_labels)):
        ax2.text(v32_k[i] + 1.1, y2[i] + h_b / 2, f"{cnt_32[i]:,}",
                 va="center", ha="left", fontsize=8.5, color=C_INDIGO, fontweight="semibold")
        ax2.text(v64_k[i] + 1.1, y2[i] - h_b / 2, f"{cnt_64[i]:,}",
                 va="center", ha="left", fontsize=8.5, color=C_INK_80, fontweight="semibold")

    ax2.set_title("(b) 布局布线资源消耗", fontsize=10.8, fontweight="semibold", pad=12, loc="left", color=C_INK)
    ax2.set_yticks(y2)
    ax2.set_yticklabels(res_labels, fontsize=9.0, fontweight="semibold", color=C_INK)
    ax2.set_xlabel("资源数量（×10³ 个）", fontsize=9.2, color=C_INK_80)
    ax2.set_xlim(0, 76)
    ax2.legend(frameon=False, fontsize=8.5, loc="lower right")

    # -------------------------------------------------------------------------
    # Panel (c)：250 MHz 时钟周期组成
    # -------------------------------------------------------------------------
    ax3 = fig.add_subplot(gs[0, 2])
    style_ax(ax3, "x")

    y3 = np.array([0.0, 1.05])
    ax3.barh(y3, crit, height=0.38, color=[C_INDIGO, C_ORCHID], zorder=3)
    ax3.barh(y3, wns, left=crit, height=0.38, color=C_CORNFLOWER, zorder=3)
    ax3.axvline(t_clk, color=C_INK, linestyle="--", linewidth=1.1, zorder=4)
    ax3.text(t_clk - 0.06, -0.64, "目标周期 4.000 ns (250 MHz)",
             ha="right", va="top", fontsize=8.2, color=C_INK_80, fontweight="semibold")

    for i in range(2):
        bar_txt_color = C_CANVAS if i == 0 else C_INK
        ax3.text(crit[i] / 2, y3[i], f"{crit[i]:.3f} ns",
                 ha="center", va="center", fontsize=9.4, color=bar_txt_color, fontweight="semibold", zorder=5)
        ax3.text(
            0.04,
            y3[i] - 0.25,
            f"Fmax = {fmax[i]:.2f} MHz  |  WNS +{wns[i]:.3f} ns  |  WHS +{whs[i]:.3f} ns",
            ha="left",
            va="bottom",
            fontsize=8.1,
            color=C_INK_80,
            fontweight="semibold",
        )

    ax3.set_title("(c) 250 MHz 时钟周期组成", fontsize=10.8, fontweight="semibold", pad=12, loc="left", color=C_INK)
    ax3.set_yticks(y3)
    ax3.set_yticklabels(["fft32_top", "fft64_top"], fontsize=9.2, fontweight="semibold", color=C_INK)
    ax3.set_xlabel("时间（ns）", fontsize=9.2, color=C_INK_80)
    ax3.set_xlim(0, 4.35)
    ax3.set_ylim(1.88, -0.74)

    leg3 = [
        mpatches.Patch(facecolor=C_INDIGO, label="fft32 关键路径"),
        mpatches.Patch(facecolor=C_ORCHID, label="fft64 关键路径"),
        mpatches.Patch(facecolor=C_CORNFLOWER, label="WNS 裕量"),
    ]
    ax3.legend(handles=leg3, frameon=False, fontsize=8.2, loc="lower left", ncol=2, columnspacing=1.0)

    fig.subplots_adjust(left=0.055, right=0.985, top=0.88, bottom=0.15)
    out_path = out_dir / "fig2_fpga_impl_verification.png"
    fig.savefig(out_path, dpi=dpi)
    plt.close(fig)
    return out_path


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def write_meta(out_dir: Path, outputs: list[Path], metrics: dict, dpi: int) -> None:
    """在输出目录落盘可追溯元数据（含 SHA-256 与 Asia/Singapore 时间戳）。"""
    meta = {
        "script": "scripts/plot_defense_figures.py",
        "generated_at": datetime.now(TZ_SG).isoformat(),
        "timezone": "Asia/Singapore",
        "dpi": dpi,
        "palette": {
            "indigo": C_INDIGO,
            "cornflower": C_CORNFLOWER,
            "ice": C_ICE,
            "blush": C_BLUSH,
            "orchid": C_ORCHID,
        },
        "sources": metrics.get("sources", []),
        "files_sha256": {p.name: sha256_file(p) for p in outputs},
    }
    (out_dir / "run_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="生成 DSP-CMA 成员 3 答辩可视化附图（Apple 风格 + 指定 5 色配色）。")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=REPO_ROOT / "results" / "defense_figures",
        help="图片输出目录（默认：results/defense_figures）",
    )
    parser.add_argument("--dpi", type=int, default=300, help="导出分辨率 DPI（默认：300）")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    out_dir = args.out_dir if args.out_dir.is_absolute() else (REPO_ROOT / args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    setup_apple_typography()
    metrics = load_verified_metrics()
    p1 = make_fig1(out_dir, args.dpi)
    p2 = make_fig2(out_dir, args.dpi, metrics)
    write_meta(out_dir, [p1, p2], metrics, args.dpi)
    print(f"Saved: {p1}")
    print(f"Saved: {p2}")


if __name__ == "__main__":
    main()
