#!/usr/bin/env python3
"""DSP-CMA 课程大作业 · 全组（成员 1 / 2 / 3）统一风格答辩可视化生成脚本。

设计规范：
  - 视觉体系：Apple Design 极简画廊风（纯白/羊皮纸双浅底、1px 细线、大圆角卡片、无渐变无阴影、高留白）
  - 配色方案：深靛蓝 #465EA6 / 矢车菊蓝 #84A7E8 / 冰浅蓝 #CEE1F2 / 浅丁香粉 #FAE3F6 / 烟霞紫粉 #D59CC2
  - 图文分工：图内仅展示结构与定量数据，不叠加结论性文字或大段注释
  - 输出内容（300 DPI）：
      成员 1（算法）：
        1. fig_p2_fft_twiddle.png        — 旋转因子对称性与自编 FFT/IFFT 精度验证
        2. fig_p3_conv_ola_ols.png       — OLA/OLS 分段快速卷积排布与边界用例误差
        3. fig_p4_freq_cma_arch.png      — 双偏振 2×2 频域 CMA 结构与 OLS 缓冲排布
      成员 2（实验）：
        4. fig_p5_constellation_diag.png — 均衡前后星座对比（X 偏振）与 z⁴ 滞后自相关
        5. fig_p6_p7_evm_tapsweep.png    — DD-EVM 对比、抽头 U 型曲线与 CMA 收敛曲线
      成员 3（硬件）：
        6. fig1_fft_pipeline_arch.png    — 全并行基-2 DIT FFT 流水线与单级蝶形通路结构
        7. fig2_fpga_impl_verification.png — DSP48E2 对比、资源消耗与 250 MHz 时钟周期组成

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
import shutil
import struct
import subprocess
import tempfile
import zlib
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


def style_ax(ax: plt.Axes, grid_axis: str = "y") -> None:
    """统一 Apple 极简坐标轴样式。"""
    ax.set_facecolor(C_PEARL)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.spines["left"].set_color(C_HAIRLINE)
    ax.spines["bottom"].set_color(C_HAIRLINE)
    ax.set_axisbelow(True)
    if grid_axis:
        ax.grid(axis=grid_axis, color=C_DIVIDER, linewidth=1.0, zorder=0)


def read_mat5_complex(path: Path, target_name: str) -> np.ndarray:
    """纯 Python 解析 MATLAB 5.0 MAT 文件中的复数 double 向量。"""
    data = path.read_bytes()
    pos = 128
    while pos < len(data):
        dtype, nbytes = struct.unpack_from("<II", data, pos)
        pos += 8
        raw = data[pos : pos + nbytes]
        pos += nbytes
        if nbytes % 8:
            pos += 8 - (nbytes % 8)
        if dtype == 15:  # miCOMPRESSED
            raw = zlib.decompress(raw)
            dtype, nbytes = struct.unpack_from("<II", raw, 0)
            raw = raw[8 : 8 + nbytes]
        if dtype != 14:  # miMATRIX
            continue

        def read_el(buf: bytes, p: int) -> tuple[int, bytes, int]:
            t, nb = struct.unpack_from("<II", buf, p)
            if (t >> 16) != 0:
                nb = t >> 16
                t = t & 0xFFFF
                return t, buf[p + 4 : p + 4 + nb], p + 8
            step = 8 + nb + ((8 - nb % 8) % 8)
            return t, buf[p + 8 : p + 8 + nb], p + step

        p = 0
        _, flags, p = read_el(raw, p)
        is_complex = bool((struct.unpack_from("<I", flags, 0)[0] >> 11) & 1)
        _, _, p = read_el(raw, p)  # dims
        _, name_b, p = read_el(raw, p)
        name = name_b.decode("ascii", errors="ignore").strip("\x00")
        if name != target_name:
            continue
        _, re_b, p = read_el(raw, p)
        re = np.frombuffer(re_b, dtype="<f8")
        if is_complex:
            _, im_b, p = read_el(raw, p)
            im = np.frombuffer(im_b, dtype="<f8")
            return re + 1j * im
        return re
    raise KeyError(f"Variable {target_name} not found in {path}")


def load_hdf5_complex(mat_path: Path, dataset: str) -> np.ndarray | None:
    """使用系统 h5dump 读取 MATLAB v7.3 (HDF5) 中的复数 double 向量。"""
    if not mat_path.exists() or shutil.which("h5dump") is None:
        return None
    with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as tf:
        tmp_path = Path(tf.name)
    try:
        subprocess.run(
            ["h5dump", "-d", dataset, "-b", "FILE", "-o", str(tmp_path), str(mat_path)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        arr = np.fromfile(tmp_path, dtype=np.complex128)
        return arr if arr.size > 0 else None
    except Exception:
        return None
    finally:
        tmp_path.unlink(missing_ok=True)


def load_m1_m2_data(metrics: dict) -> dict:
    """读取成员 1 与成员 2 的真实实验 JSON 与星座样本。"""
    full_dir = REPO_ROOT / "results" / "20261212T155025_full"
    q10_dir = REPO_ROOT / "results" / "20261214T171500_q10_verify"
    data: dict = {}

    tests_p = full_dir / "tests_summary.json"
    if tests_p.exists():
        data["tests"] = json.loads(tests_p.read_text(encoding="utf-8"))
        metrics["sources"].append(str(tests_p.relative_to(REPO_ROOT)))

    ts_p = full_dir / "metrics_tapsweep.json"
    if ts_p.exists():
        data["tapsweep"] = json.loads(ts_p.read_text(encoding="utf-8"))
        metrics["sources"].append(str(ts_p.relative_to(REPO_ROOT)))

    pd_p = full_dir / "metrics_phase_diagnosis.json"
    if pd_p.exists():
        data["phase_diag"] = json.loads(pd_p.read_text(encoding="utf-8"))
        metrics["sources"].append(str(pd_p.relative_to(REPO_ROOT)))

    uc_p = q10_dir / "metrics_tapsweep_ucurve.json"
    if uc_p.exists():
        data["ucurve"] = json.loads(uc_p.read_text(encoding="utf-8"))
        metrics["sources"].append(str(uc_p.relative_to(REPO_ROOT)))

    raw_mat = REPO_ROOT / "data" / "reference" / "TD_TRdata.mat"
    if raw_mat.exists():
        try:
            data["rx_raw"] = read_mat5_complex(raw_mat, "RTdataX")
            metrics["sources"].append(str(raw_mat.relative_to(REPO_ROOT)))
        except Exception:
            data["rx_raw"] = None

    cma_mat = full_dir / "cma_outputs.mat"
    if cma_mat.exists():
        data["zx_eq"] = load_hdf5_complex(cma_mat, "/zx_plot")
        if data["zx_eq"] is not None:
            metrics["sources"].append(str(cma_mat.relative_to(REPO_ROOT)))

    return data


# =============================================================================
# 成员 1 · 图 P2：旋转因子对称性与自编 FFT / IFFT 精度验证
# =============================================================================
def make_fig_p2(out_dir: Path, dpi: int, m12: dict) -> Path:
    fig = plt.figure(figsize=(14.4, 4.8), dpi=dpi)
    gs = GridSpec(1, 2, figure=fig, width_ratios=[1.0, 1.38], wspace=0.26)

    # Panel (a)：单位圆旋转因子对称性（M = 16 示意）
    ax1 = fig.add_subplot(gs[0, 0])
    ax1.set_facecolor(C_PEARL)
    for sp in ("top", "right", "left", "bottom"):
        ax1.spines[sp].set_color(C_HAIRLINE)
    ax1.set_aspect("equal")

    theta_c = np.linspace(0, 2 * np.pi, 360)
    ax1.plot(np.cos(theta_c), np.sin(theta_c), color=C_HAIRLINE, lw=1.2, zorder=1)
    ax1.axhline(0, color=C_DIVIDER, lw=1.0, zorder=0)
    ax1.axvline(0, color=C_DIVIDER, lw=1.0, zorder=0)

    M = 16
    m_idx = np.arange(M)
    angles = -2.0 * np.pi * m_idx / M
    xs, ys = np.cos(angles), np.sin(angles)

    # 象限底色扇区（轻透明，区分来源）
    q1_t = np.linspace(0, -np.pi / 2, 60)
    ax1.fill(np.append([0], np.cos(q1_t)), np.append([0], np.sin(q1_t)), color=C_ICE, alpha=0.45, zorder=0)
    q2_t = np.linspace(-np.pi / 2, -np.pi, 60)
    ax1.fill(np.append([0], np.cos(q2_t)), np.append([0], np.sin(q2_t)), color=C_CORNFLOWER, alpha=0.14, zorder=0)
    h2_t = np.linspace(-np.pi, -2 * np.pi, 90)
    ax1.fill(np.append([0], np.cos(h2_t)), np.append([0], np.sin(h2_t)), color=C_BLUSH, alpha=0.45, zorder=0)

    # 对称连线示例（m=1 -> m=7 共轭对称，m=1 -> m=9 反对称）
    ax1.plot([xs[1], xs[7]], [ys[1], ys[7]], color=C_CORNFLOWER, ls="--", lw=1.0, zorder=2)
    ax1.plot([xs[1], xs[9]], [ys[1], ys[9]], color=C_ORCHID, ls="--", lw=1.0, zorder=2)

    special = {0, M // 4, M // 2, 3 * M // 4}
    for k in range(M):
        if k in special:
            c = C_INK
            sz = 54
        elif k <= M // 4:
            c = C_INDIGO
            sz = 46
        elif k < M // 2:
            c = C_CORNFLOWER
            sz = 46
        else:
            c = C_ORCHID
            sz = 46
        ax1.scatter(xs[k], ys[k], s=sz, color=c, edgecolor=C_CANVAS, linewidth=0.9, zorder=4)

    # 四个特殊角标签
    ax1.text(1.13, 0.0, "+1", ha="left", va="center", fontsize=8.6, fontweight="semibold", color=C_INK)
    ax1.text(0.0, -1.14, "−j", ha="center", va="top", fontsize=8.6, fontweight="semibold", color=C_INK)
    ax1.text(-1.13, 0.0, "−1", ha="right", va="center", fontsize=8.6, fontweight="semibold", color=C_INK)
    ax1.text(0.0, 1.14, "+j", ha="center", va="bottom", fontsize=8.6, fontweight="semibold", color=C_INK)

    ax1.text(0.46, -0.58, "基础角\n[0, M/4]", ha="center", va="center", fontsize=8.0, color=C_INDIGO, fontweight="semibold")
    ax1.text(-0.48, -0.58, "共轭对称", ha="center", va="center", fontsize=8.0, color=C_INDIGO)
    ax1.text(0.0, 0.56, "半周期反对称 (−W)", ha="center", va="center", fontsize=8.0, color=C_INK_80)

    ax1.set_xlim(-1.42, 1.42)
    ax1.set_ylim(-1.38, 1.38)
    ax1.set_xticks([-1, 0, 1])
    ax1.set_yticks([-1, 0, 1])
    ax1.set_xlabel("Re(W)", fontsize=9.0, color=C_INK_80)
    ax1.set_ylabel("Im(W)", fontsize=9.0, color=C_INK_80)
    ax1.set_title("(a) 旋转因子单位圆对称性（M = 16）", fontsize=10.6, fontweight="semibold", pad=10, loc="left", color=C_INK)

    # Panel (b)：独立 DFT 参考验证误差（对数坐标）
    ax2 = fig.add_subplot(gs[0, 1])
    style_ax(ax2, "x")

    # 从 tests_summary.json 提取真实误差
    err_map = {
        "32 点 FFT": 4.822e-15,
        "64 点 FFT": 8.864e-15,
        "128 点 FFT": 1.783e-14,
        "256 点 FFT": 3.489e-14,
        "128 点往返 IFFT": 2.741e-16,
        "旋转因子最大误差": 8.006e-16,
    }
    if "tests" in m12:
        lookup = {
            "32点随机vsDFT": "32 点 FFT",
            "64点随机vsDFT": "64 点 FFT",
            "128点随机vsDFT": "128 点 FFT",
            "256点随机vsDFT": "256 点 FFT",
            "128点FFT/IFFT往返": "128 点往返 IFFT",
        }
        for grp in m12["tests"].get("tests", []):
            for chk in grp.get("checks", []):
                w = chk.get("what", "")
                if w in lookup:
                    try:
                        err_map[lookup[w]] = float(chk["value"])
                    except Exception:
                        pass
                elif "max_err=" in str(chk.get("value", "")):
                    try:
                        err_map["旋转因子最大误差"] = float(str(chk["value"]).split("max_err=")[1])
                    except Exception:
                        pass

    labels = list(err_map.keys())
    vals = [err_map[k] for k in labels]
    y_pos = np.arange(len(labels))
    bar_colors = [C_INDIGO, C_INDIGO, C_INDIGO, C_INDIGO, C_CORNFLOWER, C_ORCHID]

    ax2.barh(y_pos, vals, height=0.54, color=bar_colors, zorder=3)
    ax2.set_xscale("log")
    ax2.set_xlim(1e-17, 1e-9)
    ax2.axvline(1e-12, color=C_ORCHID, ls="--", lw=1.0, zorder=4)
    ax2.axvline(1e-10, color=C_INK, ls="--", lw=1.0, zorder=4)
    ax2.text(1e-12 * 1.20, -0.38, r"$10^{-12}$", fontsize=8.1, color=C_INK_80, va="top", fontweight="semibold")
    ax2.text(1e-10 * 1.20, -0.38, r"$10^{-10}$", fontsize=8.1, color=C_INK, va="top", fontweight="semibold")

    for i, v in enumerate(vals):
        ax2.text(v * 1.35, y_pos[i], f"{v:.2e}", va="center", ha="left", fontsize=8.4, color=C_INK_80, fontweight="semibold")

    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(labels, fontsize=9.0, fontweight="semibold", color=C_INK)
    ax2.invert_yaxis()
    ax2.set_xlabel("相对 L2 误差 / 最大绝对误差（对数坐标）", fontsize=9.0, color=C_INK_80)
    ax2.set_title("(b) 与手写 DFT 及定义式误差对比", fontsize=10.6, fontweight="semibold", pad=10, loc="left", color=C_INK)

    fig.subplots_adjust(left=0.06, right=0.98, top=0.88, bottom=0.14)
    out_path = out_dir / "fig_p2_fft_twiddle.png"
    fig.savefig(out_path, dpi=dpi)
    plt.close(fig)
    return out_path


# =============================================================================
# 成员 1 · 图 P3：OLA / OLS 分段快速卷积排布与边界误差
# =============================================================================
def make_fig_p3(out_dir: Path, dpi: int, m12: dict) -> Path:
    fig = plt.figure(figsize=(14.4, 5.2), dpi=dpi)
    gs = GridSpec(1, 2, figure=fig, width_ratios=[1.22, 1.0], wspace=0.26)

    # Panel (a)：OLA 与 OLS 分段排布示意图
    ax1 = fig.add_subplot(gs[0, 0])
    ax1.set_xlim(0, 10.0)
    ax1.set_ylim(0, 6.2)
    ax1.axis("off")

    ax1.text(0.05, 5.95, "(a) OLA 与 OLS 分段排布（N ≥ B + L − 1）", fontsize=10.6, fontweight="semibold", color=C_INK, va="center")

    # OLA 卡片容器
    ola_bg = FancyBboxPatch((0.05, 3.15), 9.85, 2.50, boxstyle="round,pad=0.0,rounding_size=0.18",
                            facecolor=C_PARCHMENT, edgecolor=C_HAIRLINE, lw=0.8, zorder=1)
    ax1.add_patch(ola_bg)
    ax1.text(0.28, 5.38, "OLA · 重叠相加", fontsize=9.2, fontweight="semibold", color=C_INDIGO, va="center")

    # OLA 输入块（不重叠）
    ax1.text(0.28, 4.78, "输入", fontsize=8.3, color=C_INK_48, va="center")
    for idx, (bx, lbl) in enumerate([(1.05, "x₀ (B)"), (3.45, "x₁ (B)"), (5.85, "x₂ (B)")]):
        draw_card(ax1, bx, 4.48, 2.15, 0.56, lbl, "", facecolor=C_ICE, edgecolor=C_CORNFLOWER,
                  title_color=C_INDIGO, title_size=8.4, radius=0.10, lw=0.9)

    # OLA 输出块（带尾部 L-1 重叠相加）
    ax1.text(0.28, 3.74, "输出", fontsize=8.3, color=C_INK_48, va="center")
    draw_card(ax1, 1.05, 3.46, 2.15, 0.56, "y₀ 主段 (B)", "", facecolor=C_INDIGO, edgecolor=C_INDIGO,
              title_color=C_CANVAS, title_size=8.1, radius=0.08)
    draw_card(ax1, 3.22, 3.46, 0.86, 0.56, "L−1", "", facecolor=C_BLUSH, edgecolor=C_ORCHID,
              title_color=C_INK, title_size=7.8, radius=0.08)
    draw_card(ax1, 3.45, 3.46, 2.15, 0.56, "", "", facecolor="none", edgecolor="none")
    draw_card(ax1, 4.10, 3.46, 1.72, 0.56, "y₁ 主段", "", facecolor=C_INDIGO, edgecolor=C_INDIGO,
              title_color=C_CANVAS, title_size=8.1, radius=0.08)
    draw_card(ax1, 5.84, 3.46, 0.86, 0.56, "L−1", "", facecolor=C_BLUSH, edgecolor=C_ORCHID,
              title_color=C_INK, title_size=7.8, radius=0.08)
    draw_card(ax1, 6.72, 3.46, 1.80, 0.56, "y₂ 主段", "", facecolor=C_INDIGO, edgecolor=C_INDIGO,
              title_color=C_CANVAS, title_size=8.1, radius=0.08)
    draw_card(ax1, 8.54, 3.46, 0.90, 0.56, "尾部 L−1", "", facecolor=C_BLUSH, edgecolor=C_ORCHID,
              title_color=C_INK, title_size=7.4, radius=0.08)
    ax1.text(3.65, 4.18, "尾部叠加", fontsize=7.6, color=C_INK_80, ha="center", va="center")
    ax1.text(6.27, 4.18, "尾部叠加", fontsize=7.6, color=C_INK_80, ha="center", va="center")

    # OLS 卡片容器
    ols_bg = FancyBboxPatch((0.05, 0.20), 9.85, 2.66, boxstyle="round,pad=0.0,rounding_size=0.18",
                            facecolor=C_PARCHMENT, edgecolor=C_HAIRLINE, lw=0.8, zorder=1)
    ax1.add_patch(ols_bg)
    ax1.text(0.28, 2.58, "OLS · 重叠保留", fontsize=9.2, fontweight="semibold", color=C_INDIGO, va="center")

    # OLS 输入帧（含 L-1 历史区 + B 当前段）
    ax1.text(0.28, 1.92, "输入帧\n(长 N)", fontsize=8.0, color=C_INK_48, va="center")
    draw_card(ax1, 1.15, 1.62, 1.55, 0.58, "历史 (L−1)", "", facecolor=C_BLUSH, edgecolor=C_ORCHID,
              title_color=C_INK, title_size=8.0, radius=0.09, lw=0.9)
    draw_card(ax1, 2.74, 1.62, 4.30, 0.58, r"当前输入块 $x_k$ (长 B)", "", facecolor=C_ICE, edgecolor=C_CORNFLOWER,
              title_color=C_INDIGO, title_size=8.4, radius=0.09, lw=0.9)
    draw_card(ax1, 7.08, 1.62, 2.40, 0.58, "补零 (N−B−L+1)", "", facecolor=C_CANVAS, edgecolor=C_HAIRLINE,
              title_color=C_INK_48, title_size=7.9, radius=0.09, lw=0.8)

    # OLS 输出帧（丢弃前 L-1，保留有效 B）
    ax1.text(0.28, 0.78, "IFFT\n输出", fontsize=8.0, color=C_INK_48, va="center")
    draw_card(ax1, 1.15, 0.50, 1.55, 0.58, "丢弃 (混叠)", "", facecolor=C_DIVIDER, edgecolor=C_HAIRLINE,
              title_color=C_INK_48, title_size=8.0, radius=0.09, lw=0.9)
    draw_card(ax1, 2.74, 0.50, 4.30, 0.58, r"保留有效输出 $y_k$ (长 B)", "", facecolor=C_INDIGO, edgecolor=C_INDIGO,
              title_color=C_CANVAS, title_size=8.4, radius=0.09, lw=1.0)
    draw_card(ax1, 7.08, 0.50, 2.40, 0.58, "丢弃 (补零区)", "", facecolor=C_DIVIDER, edgecolor=C_HAIRLINE,
              title_color=C_INK_48, title_size=7.9, radius=0.09, lw=0.8)

    draw_arrow(ax1, 4.89, 1.60, 4.89, 1.10, color=C_INDIGO, lw=1.2)
    ax1.text(5.12, 1.35, "FFT → 频域相乘 → IFFT", fontsize=7.8, color=C_INK_80, va="center")

    # Panel (b)：边界用例相对 L2 误差（OLA vs OLS）
    ax2 = fig.add_subplot(gs[0, 1])
    style_ax(ax2, "x")

    cases = [
        ("随机 1000×33", 3.9e-16, 3.9e-16),
        ("随机 65×65", 4.3e-16, 4.4e-16),
        ("非整块 B=7 < L−1", 3.4e-16, 3.2e-16),
        ("单点块 B=1", 3.2e-16, 3.1e-16),
        ("滤波器长于信号", 2.1e-16, 2.3e-16),
        ("实数输入", 3.0e-16, 3.1e-16),
    ]
    y_c = np.arange(len(cases))
    h_c = 0.34
    ola_v = [c[1] for c in cases]
    ols_v = [c[2] for c in cases]

    ax2.barh(y_c - h_c / 2, ola_v, height=h_c, color=C_INDIGO, label="OLA", zorder=3)
    ax2.barh(y_c + h_c / 2, ols_v, height=h_c, color=C_ORCHID, label="OLS", zorder=3)
    ax2.set_xscale("log")
    ax2.set_xlim(1e-17, 1e-9)
    ax2.axvline(1e-10, color=C_INK, ls="--", lw=1.0, zorder=4)
    ax2.text(1e-10 * 1.18, -0.38, r"$10^{-10}$", fontsize=8.1, color=C_INK, va="top", fontweight="semibold")

    for i in range(len(cases)):
        ax2.text(max(ola_v[i], ols_v[i]) * 1.45, y_c[i], f"{ola_v[i]:.1e} / {ols_v[i]:.1e}",
                 va="center", ha="left", fontsize=7.9, color=C_INK_80, fontweight="semibold")

    ax2.set_yticks(y_c)
    ax2.set_yticklabels([c[0] for c in cases], fontsize=8.8, fontweight="semibold", color=C_INK)
    ax2.invert_yaxis()
    ax2.set_xlabel("与直接线性卷积相对 L2 误差（对数坐标）", fontsize=9.0, color=C_INK_80)
    ax2.set_title("(b) 边界测试用例误差对比", fontsize=10.6, fontweight="semibold", pad=10, loc="left", color=C_INK)
    ax2.legend(frameon=False, fontsize=8.4, loc="center right")

    fig.subplots_adjust(left=0.02, right=0.98, top=0.90, bottom=0.14)
    out_path = out_dir / "fig_p3_conv_ola_ols.png"
    fig.savefig(out_path, dpi=dpi)
    plt.close(fig)
    return out_path


# =============================================================================
# 成员 1 · 图 P4：双偏振 2×2 频域 CMA 结构与 OLS 缓冲排布
# =============================================================================
def make_fig_p4(out_dir: Path, dpi: int) -> Path:
    fig, ax = plt.subplots(figsize=(14.4, 5.8), dpi=dpi)
    ax.set_xlim(0, 14.4)
    ax.set_ylim(0, 5.8)
    ax.axis("off")

    # Section (a)：2×2 蝶形频域 CMA 主回路
    sec_a = FancyBboxPatch((0.24, 2.52), 13.92, 3.06, boxstyle="round,pad=0.0,rounding_size=0.18",
                           facecolor=C_PARCHMENT, edgecolor=C_HAIRLINE, lw=0.8, zorder=1)
    ax.add_patch(sec_a)
    ax.text(0.48, 5.32, "(a) 双偏振 2×2 频域 CMA 均衡与更新结构", fontsize=10.6, fontweight="semibold", color=C_INK, va="center")
    ax.text(13.92, 5.32, "B = 32 · par_num = 4 · clk_dly = 1", fontsize=8.8, fontweight="semibold", color=C_INDIGO, ha="right", va="center")

    # 前向滤波通道
    y_fwd = 4.02
    h_fwd = 1.00
    draw_card(ax, 0.48, y_fwd, 1.88, h_fwd, "双偏振输入", "x[n], y[n]\n每段 32 点",
              facecolor=C_CANVAS, edgecolor=C_HAIRLINE, title_color=C_INK, sub_color=C_INK_48, title_size=9.0, sub_size=7.8)
    draw_card(ax, 2.74, y_fwd, 2.18, h_fwd, "OLS 缓冲 + 自编 FFT", "N_fft = 64 / 128\n输出 X[k], Y[k]",
              facecolor=C_ICE, edgecolor=C_CORNFLOWER, title_color=C_INDIGO, sub_color=C_INK_80, title_size=9.0, sub_size=7.8, lw=1.0)
    draw_card(ax, 5.30, y_fwd, 3.24, h_fwd, "2×2 蝶形频域相乘", "Zx = Hxx·X + Hxy·Y\nZy = Hyx·X + Hyy·Y",
              facecolor=C_INDIGO, edgecolor=C_INDIGO, title_color=C_CANVAS, sub_color=C_ICE, title_size=9.2, sub_size=7.9, lw=1.1)
    draw_card(ax, 8.92, y_fwd, 2.30, h_fwd, "自编 IFFT + 截断", "取有效区 bin 1..32\n输出 z_x, z_y",
              facecolor=C_ICE, edgecolor=C_CORNFLOWER, title_color=C_INDIGO, sub_color=C_INK_80, title_size=9.0, sub_size=7.8, lw=1.0)
    draw_card(ax, 11.60, y_fwd, 2.32, h_fwd, "均衡输出 / 误差", "e_x = R − |z_x|²\ne_y = R − |z_y|²",
              facecolor=C_CANVAS, edgecolor=C_HAIRLINE, title_color=C_INK, sub_color=C_INK_48, title_size=9.0, sub_size=7.8)

    draw_arrow(ax, 2.36, y_fwd + h_fwd / 2, 2.74, y_fwd + h_fwd / 2, color=C_INDIGO)
    draw_arrow(ax, 4.92, y_fwd + h_fwd / 2, 5.30, y_fwd + h_fwd / 2, color=C_INDIGO)
    draw_arrow(ax, 8.54, y_fwd + h_fwd / 2, 8.92, y_fwd + h_fwd / 2, color=C_INDIGO)
    draw_arrow(ax, 11.22, y_fwd + h_fwd / 2, 11.60, y_fwd + h_fwd / 2, color=C_INDIGO)

    # 反馈更新通道
    y_fb = 2.76
    h_fb = 0.86
    draw_card(ax, 9.52, y_fb, 4.40, h_fb, "频域梯度相关（补零 FFT）", "Δh = IFFT( FFT(μ·e·z) · conj(X) )[1..L]",
              facecolor=C_BLUSH, edgecolor=C_ORCHID, title_color=C_INK, sub_color=C_INK_80, title_size=8.8, sub_size=7.8, lw=1.0)
    draw_card(ax, 5.30, y_fb, 3.60, h_fb, "4 段累加平均与更新", "h(c+1) = h(c) + (Σ Δh) / 4 → FFT",
              facecolor=C_CANVAS, edgecolor=C_ORCHID, title_color=C_INK, sub_color=C_INK_80, title_size=8.8, sub_size=7.8, lw=1.0)

    # 反馈箭头
    draw_arrow(ax, 12.76, y_fwd, 12.76, y_fb + h_fb, color=C_ORCHID, lw=1.25)
    draw_arrow(ax, 9.52, y_fb + h_fb / 2, 8.90, y_fb + h_fb / 2, color=C_ORCHID, lw=1.25)
    draw_arrow(ax, 6.92, y_fb + h_fb, 6.92, y_fwd, color=C_ORCHID, lw=1.25)
    # X* 旁路连接线
    ax.plot([3.83, 3.83, 9.52], [y_fwd, 3.04, 3.04], color=C_CORNFLOWER, lw=1.0, ls="--", zorder=2)
    ax.text(4.02, 3.16, "conj(X), conj(Y)", fontsize=7.8, color=C_INDIGO, va="bottom")

    # Section (b)：OLS 频域缓冲排布（内存条）
    ax.text(0.34, 2.18, "(b) OLS 频域缓冲排布（以 B = 32, L = 33, N_fft = 64 为例）", fontsize=10.6, fontweight="semibold", color=C_INK, va="center")
    sec_b = FancyBboxPatch((0.24, 0.20), 13.92, 1.76, boxstyle="round,pad=0.0,rounding_size=0.18",
                           facecolor=C_PEARL, edgecolor=C_HAIRLINE, lw=0.8, zorder=1)
    ax.add_patch(sec_b)

    rows = [
        (1.42, "输入缓冲 x_buf", [
            (0.0, 0.50, "1..32：当前段 x[n]", C_INDIGO, C_CANVAS),
            (0.50, 1.00, "33..64：历史样本 (L−1 = 32)", C_CORNFLOWER, C_INK),
        ]),
        (0.90, "误差缓冲 a_buf", [
            (0.0, 0.50, "1..32：μ · e · z", C_ORCHID, C_INK),
            (0.50, 1.00, "33..64：补零区（0）", C_DIVIDER, C_INK_48),
        ]),
        (0.38, "梯度提取 Δh", [
            (0.0, 0.515, "1..L (1..33)：有效梯度", C_ICE, C_INDIGO),
            (0.515, 1.00, "34..64：舍弃区", C_DIVIDER, C_INK_48),
        ]),
    ]
    x0, total_w, bh = 2.38, 11.44, 0.38
    for ry, rlabel, segs in rows:
        ax.text(0.48, ry + bh / 2, rlabel, fontsize=8.8, fontweight="semibold", color=C_INK, va="center")
        for s0, s1, txt, fc, tc in segs:
            sw = (s1 - s0) * total_w
            if sw < 0.05:
                continue
            draw_card(ax, x0 + s0 * total_w, ry, sw - 0.04, bh, txt, "",
                      facecolor=fc, edgecolor=C_HAIRLINE if fc == C_DIVIDER else fc,
                      title_color=tc, title_size=8.2, radius=0.08, lw=0.8)

    fig.subplots_adjust(left=0.01, right=0.99, top=0.98, bottom=0.02)
    out_path = out_dir / "fig_p4_freq_cma_arch.png"
    fig.savefig(out_path, dpi=dpi)
    plt.close(fig)
    return out_path


# =============================================================================
# 成员 2 · 图 P5：均衡前后星座对比（X 偏振）与 z⁴ 滞后自相关
# =============================================================================
def make_fig_p5(out_dir: Path, dpi: int, m12: dict) -> Path:
    fig = plt.figure(figsize=(14.4, 4.6), dpi=dpi)
    gs = GridSpec(1, 3, figure=fig, width_ratios=[1.0, 1.0, 1.15], wspace=0.28)

    # 评估窗末尾 131072 点，按确定步长采样 8192 点展示
    eval_len = 131072
    step = 16
    ideal_pts = np.array([1 + 1j, -1 + 1j, -1 - 1j, 1 - 1j])

    rx_raw = m12.get("rx_raw")
    zx_eq = m12.get("zx_eq")
    ts = m12.get("tapsweep", {})
    rms_raw = ts.get("before", {}).get("rms_eval", 1.052814)
    rms_eval = float(rms_raw[0]) if isinstance(rms_raw, list) else float(rms_raw)

    # Panel (a)：均衡前星座（X 偏振）
    ax1 = fig.add_subplot(gs[0, 0])
    style_ax(ax1, "")
    ax1.grid(True, color=C_DIVIDER, lw=0.9, zorder=0)
    ax1.set_aspect("equal")
    if rx_raw is not None:
        seg = rx_raw[-eval_len::step] / rms_eval * np.sqrt(2.0)
        ax1.scatter(seg.real, seg.imag, s=2.2, color=C_CORNFLOWER, alpha=0.45, edgecolors="none", rasterized=True, zorder=2)
    ax1.scatter(ideal_pts.real, ideal_pts.imag, s=44, marker="x", color=C_INDIGO, linewidths=1.5, zorder=4, label="理想 4QAM")
    ax1.set_xlim(-2.6, 2.6)
    ax1.set_ylim(-2.6, 2.6)
    ax1.set_xticks([-2, -1, 0, 1, 2])
    ax1.set_yticks([-2, -1, 0, 1, 2])
    ax1.set_xlabel("同相分量 I", fontsize=9.0, color=C_INK_80)
    ax1.set_ylabel("正交分量 Q", fontsize=9.0, color=C_INK_80)
    ax1.set_title("(a) 均衡前星座（X 偏振）", fontsize=10.6, fontweight="semibold", pad=10, loc="left", color=C_INK)
    ax1.legend(frameon=False, fontsize=8.0, loc="upper right")

    # Panel (b)：均衡后星座（X 偏振，tap = 33）
    ax2 = fig.add_subplot(gs[0, 1])
    style_ax(ax2, "")
    ax2.grid(True, color=C_DIVIDER, lw=0.9, zorder=0)
    ax2.set_aspect("equal")
    if zx_eq is not None:
        seg_eq = zx_eq[-eval_len::step]
        ax2.scatter(seg_eq.real, seg_eq.imag, s=2.2, color=C_INDIGO, alpha=0.42, edgecolors="none", rasterized=True, zorder=2)
    th = np.linspace(0, 2 * np.pi, 300)
    ax2.plot(np.sqrt(2.0) * np.cos(th), np.sqrt(2.0) * np.sin(th), color=C_ORCHID, ls="--", lw=1.2, zorder=3, label="|z| = √2")
    ax2.scatter(ideal_pts.real, ideal_pts.imag, s=52, marker="x", color=C_INK, linewidths=1.7, zorder=4, label="理想 4QAM")
    ax2.set_xlim(-2.6, 2.6)
    ax2.set_ylim(-2.6, 2.6)
    ax2.set_xticks([-2, -1, 0, 1, 2])
    ax2.set_yticks([-2, -1, 0, 1, 2])
    ax2.set_xlabel("同相分量 I", fontsize=9.0, color=C_INK_80)
    ax2.set_ylabel("正交分量 Q", fontsize=9.0, color=C_INK_80)
    ax2.set_title("(b) 均衡后星座（X 偏振，tap = 33）", fontsize=10.6, fontweight="semibold", pad=10, loc="left", color=C_INK)
    ax2.legend(frameon=False, fontsize=8.0, loc="upper right")

    # Panel (c)：z⁴ 滞后自相关（实测 vs 随机打乱对照）
    ax3 = fig.add_subplot(gs[0, 2])
    style_ax(ax3, "y")
    pd_data = m12.get("phase_diag", {})
    lags = pd_data.get("z4_lags", [1, 64, 256])
    obs = pd_data.get("z4_lag_corr", [0.724, 0.735, 0.731])
    shuf = pd_data.get("z4_lag_corr_shuffled", [0.0014, 0.0029, 0.0011])

    x3 = np.arange(len(lags))
    w3 = 0.34
    b_obs = ax3.bar(x3 - w3 / 2, obs, w3, color=C_INDIGO, label="实测序列", zorder=3)
    b_shf = ax3.bar(x3 + w3 / 2, shuf, w3, color=C_ICE, edgecolor=C_CORNFLOWER, lw=0.9, label="随机打乱对照", zorder=3)

    for b in b_obs:
        h = b.get_height()
        ax3.text(b.get_x() + b.get_width() / 2, h + 0.02, f"{h:.3f}", ha="center", va="bottom",
                 fontsize=8.6, fontweight="semibold", color=C_INDIGO)
    for b in b_shf:
        h = b.get_height()
        ax3.text(b.get_x() + b.get_width() / 2, h + 0.02, f"{h:.3f}", ha="center", va="bottom",
                 fontsize=8.2, color=C_INK_48)

    ax3.set_xticks(x3)
    ax3.set_xticklabels([f"滞后 {k}" for k in lags], fontsize=9.0, color=C_INK_80)
    ax3.set_ylabel("归一化自相关 |R(Δ)|", fontsize=9.0, color=C_INK_80)
    ax3.set_ylim(0, 0.92)
    ax3.set_title("(c) z⁴ 滞后自相关检验", fontsize=10.6, fontweight="semibold", pad=10, loc="left", color=C_INK)
    ax3.legend(frameon=False, fontsize=8.3, loc="upper right")

    fig.subplots_adjust(left=0.055, right=0.985, top=0.88, bottom=0.14)
    out_path = out_dir / "fig_p5_constellation_diag.png"
    fig.savefig(out_path, dpi=dpi)
    plt.close(fig)
    return out_path


# =============================================================================
# 成员 2 · 图 P6/P7：DD-EVM 对比、抽头 U 型曲线与 CMA 收敛曲线
# =============================================================================
def make_fig_p6_p7(out_dir: Path, dpi: int, m12: dict) -> Path:
    fig = plt.figure(figsize=(14.4, 4.6), dpi=dpi)
    gs = GridSpec(1, 3, figure=fig, width_ratios=[1.05, 1.15, 1.12], wspace=0.34)

    ts = m12.get("tapsweep", {})
    uc = m12.get("ucurve", {})
    ring_floor = float(ts.get("ring_floor_evm_pct", 44.6506))

    # Panel (a)：均衡前后 DD-EVM (%) 对比
    ax1 = fig.add_subplot(gs[0, 0])
    style_ax(ax1, "y")

    before_x = float(ts.get("before", {}).get("x", {}).get("evm_pct", 55.04))
    before_y = float(ts.get("before", {}).get("y", {}).get("evm_pct", 54.44))
    tap_entries = ts.get("taps", [])
    labels_a = ["均衡前"]
    ex_a = [before_x]
    ey_a = [before_y]
    if tap_entries:
        for item in tap_entries:
            labels_a.append(f"tap={item['tap_len']}")
            ex_a.append(float(item["after"]["x"]["evm_pct"]))
            ey_a.append(float(item["after"]["y"]["evm_pct"]))
    else:
        labels_a += ["tap=17", "tap=33", "tap=65"]
        ex_a += [45.67, 45.69, 45.94]
        ey_a += [45.65, 45.65, 45.86]

    x1 = np.arange(len(labels_a))
    w1 = 0.36
    b1x = ax1.bar(x1 - w1 / 2 - 0.02, ex_a, w1, color=C_INDIGO, label="X 偏振", zorder=3)
    b1y = ax1.bar(x1 + w1 / 2 + 0.02, ey_a, w1, color=C_ORCHID, label="Y 偏振", zorder=3)
    ax1.axhline(ring_floor, color=C_INK_48, ls="--", lw=1.0, zorder=4)
    ax1.text(
        1.5,
        ring_floor - 1.15,
        f"{ring_floor:.2f}%",
        ha="center",
        va="center",
        fontsize=7.8,
        color=C_INK_80,
        fontweight="semibold",
        bbox=dict(boxstyle="round,pad=0.18,rounding_size=0.3", facecolor=C_PEARL, edgecolor="none"),
        zorder=5,
    )

    for b in b1x:
        h = b.get_height()
        ax1.text(b.get_x() + b.get_width() / 2, h + 0.35, f"{h:.2f}", ha="center", va="bottom",
                 fontsize=7.0, color=C_INDIGO, fontweight="semibold")
    for b in b1y:
        h = b.get_height()
        ax1.text(b.get_x() + b.get_width() / 2, h + 0.35, f"{h:.2f}", ha="center", va="bottom",
                 fontsize=7.0, color=C_INK_80, fontweight="semibold")

    ax1.set_xticks(x1)
    ax1.set_xticklabels(labels_a, fontsize=8.8, color=C_INK_80)
    ax1.set_ylabel("DD-EVM（%）", fontsize=9.0, color=C_INK_80)
    ax1.set_ylim(40, 59.5)
    ax1.set_title("(a) 均衡前后 DD-EVM 对比", fontsize=10.6, fontweight="semibold", pad=10, loc="left", color=C_INK)
    ax1.legend(frameon=False, fontsize=8.2, loc="upper right")

    # Panel (b)：5/9/17/33/65 抽头 U 型曲线（双轴：DD-EVM + 稳态 CMA 代价）
    ax2 = fig.add_subplot(gs[0, 1])
    style_ax(ax2, "y")

    uc_rows = uc.get("taps_ucurve", [
        {"tap_len": 5, "evm_pct_x": 46.19, "evm_pct_y": 46.09, "cost_last": 0.491},
        {"tap_len": 9, "evm_pct_x": 45.80, "evm_pct_y": 45.82, "cost_last": 0.380},
        {"tap_len": 17, "evm_pct_x": 45.67, "evm_pct_y": 45.65, "cost_last": 0.332},
        {"tap_len": 33, "evm_pct_x": 45.69, "evm_pct_y": 45.65, "cost_last": 0.335},
        {"tap_len": 65, "evm_pct_x": 45.94, "evm_pct_y": 45.86, "cost_last": 0.405},
    ])
    x2 = np.arange(len(uc_rows))
    t_lbls = [str(r["tap_len"]) for r in uc_rows]
    ev_x = [float(r["evm_pct_x"]) for r in uc_rows]
    ev_y = [float(r["evm_pct_y"]) for r in uc_rows]
    cost_l = [float(r["cost_last"]) for r in uc_rows]

    l1, = ax2.plot(x2, ev_x, marker="o", ms=5.5, lw=1.8, color=C_INDIGO, label="X DD-EVM", zorder=4)
    l2, = ax2.plot(x2, ev_y, marker="s", ms=5.0, lw=1.5, ls="--", color=C_CORNFLOWER, label="Y DD-EVM", zorder=4)
    ax2.set_xticks(x2)
    ax2.set_xticklabels(t_lbls, fontsize=9.0, color=C_INK_80)
    ax2.set_xlabel("抽头长度 L", fontsize=9.0, color=C_INK_80)
    ax2.set_ylabel("DD-EVM（%）", fontsize=9.0, color=C_INDIGO)
    ax2.set_ylim(45.50, 46.38)
    ax2.tick_params(axis="y", colors=C_INDIGO)

    ax2_r = ax2.twinx()
    ax2_r.spines["top"].set_visible(False)
    ax2_r.spines["left"].set_visible(False)
    ax2_r.spines["bottom"].set_visible(False)
    ax2_r.spines["right"].set_color(C_HAIRLINE)
    l3, = ax2_r.plot(x2, cost_l, marker="^", ms=5.5, lw=1.8, color=C_ORCHID, label="稳态 CMA 代价", zorder=3)
    ax2_r.set_ylabel("稳态 CMA 代价和", fontsize=9.0, color=C_INK_80)
    ax2_r.set_ylim(0.28, 0.56)
    ax2_r.tick_params(axis="y", colors=C_INK_80)

    ax2.set_title("(b) 抽头长度 U 型变化趋势", fontsize=10.6, fontweight="semibold", pad=10, loc="left", color=C_INK)
    ax2.legend(handles=[l1, l2, l3], frameon=False, fontsize=7.9, loc="upper center", ncol=2, columnspacing=0.8)

    # Panel (c)：CMA 收敛曲线（前 1500 更新时钟，滑动平均平滑展示）
    ax3 = fig.add_subplot(gs[0, 2])
    style_ax(ax3, "y")

    cost_dict = ts.get("cost", {})
    n_show = 1500
    win = 25
    kernel = np.ones(win) / win
    series_cfg = [
        ("tap17", "tap = 17", C_CORNFLOWER, 1.5),
        ("tap33", "tap = 33", C_INDIGO, 1.9),
        ("tap65", "tap = 65", C_ORCHID, 1.6),
    ]
    for key, lbl, col, lw in series_cfg:
        arr = cost_dict.get(key, {}).get("cost_total")
        if arr:
            y_raw = np.asarray(arr[:n_show], dtype=float)
            y_sm = np.convolve(y_raw, kernel, mode="valid")
            x_sm = np.arange(win - 1, len(y_raw))
            ax3.plot(x_sm, y_sm, color=col, lw=lw, label=lbl, zorder=3)

    ax3.set_xlim(0, n_show)
    ax3.set_ylim(0.25, 1.35)
    ax3.set_xlabel("更新时钟周期", fontsize=9.0, color=C_INK_80)
    ax3.set_ylabel("CMA 代价和（滑动平均）", fontsize=9.0, color=C_INK_80)
    ax3.set_title("(c) CMA 收敛曲线", fontsize=10.6, fontweight="semibold", pad=10, loc="left", color=C_INK)
    ax3.legend(frameon=False, fontsize=8.3, loc="upper right")

    fig.subplots_adjust(left=0.055, right=0.985, top=0.88, bottom=0.14)
    out_path = out_dir / "fig_p6_p7_evm_tapsweep.png"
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
    parser = argparse.ArgumentParser(description="生成 DSP-CMA 全组答辩统一风格可视化附图（Apple 风格 + 指定 5 色配色）。")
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
    m12 = load_m1_m2_data(metrics)

    outputs = [
        make_fig_p2(out_dir, args.dpi, m12),
        make_fig_p3(out_dir, args.dpi, m12),
        make_fig_p4(out_dir, args.dpi),
        make_fig_p5(out_dir, args.dpi, m12),
        make_fig_p6_p7(out_dir, args.dpi, m12),
        make_fig1(out_dir, args.dpi),
        make_fig2(out_dir, args.dpi, metrics),
    ]
    write_meta(out_dir, outputs, metrics, args.dpi)
    for p in outputs:
        print(f"Saved: {p}")


if __name__ == "__main__":
    main()
