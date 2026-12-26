#!/usr/bin/env python3
"""
plot_intel22nm_monograph.py
Reproducible generator for all 22 high-resolution figures (fig01-fig22) of the
Intel 22 nm Bulk nFinFET Process & Electrical Monograph.

Scope: 100% focused on the nominal Intel 22 nm bulk nFinFET
  (Lg = 30 nm, Hfin = 34 nm, theta = 88 deg, Phi_M = 4.33 eV, Vdd = 0.80 V).
  Zero cross-device DOE comparisons.
"""

import csv
import math
import os
import sys
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import ListedColormap, Normalize, LogNorm
from matplotlib.cm import ScalarMappable
from matplotlib.ticker import LogLocator, NullFormatter
import numpy as np
from PIL import Image

# Allow importing sibling extractors
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import extract_idvg
import extract_idvd

# Paths
HUB = r"D:\FinFET_Study_Hub"
OUT_DIR = os.path.join(HUB, "assets", "intel_22nm_monograph")
VIZ_SINGLES = os.path.join(HUB, "assets", "visualizations", "singles")
E1_DIR = os.path.join(HUB, "assets", "stage_e1")
E1_PACK = os.path.join(E1_DIR, "physics_pack")
E1_SINGLES = os.path.join(E1_PACK, "singles")
R2_DIR = os.path.join(HUB, "assets", "stage_r2")
E4_DIR = os.path.join(HUB, "assets", "stage_e4")
RAW_DIR = r"C:\Users\Lenovo\.gemini\antigravity\brain\45abc691-c6df-462d-9bd2-c33740bb4f1e\scratch\monograph_raw"

os.makedirs(OUT_DIR, exist_ok=True)

# Global matplotlib styling (zero missing glyphs, crisp publication typography)
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["mathtext.fontset"] = "dejavusans"
plt.rcParams["figure.dpi"] = 200
plt.rcParams["savefig.dpi"] = 300
plt.rcParams["axes.linewidth"] = 1.1
plt.rcParams["xtick.major.width"] = 1.0
plt.rcParams["ytick.major.width"] = 1.0

# Exact 24-level Sentaurus Visual native rainbow LUT (blue -> cyan -> green -> yellow -> red)
SVISUAL_24_HEX = [
    "#0000FF", "#002BFF", "#0055FF", "#0080FF", "#00AAFF", "#00D4FF",
    "#00FFFF", "#00FFD4", "#00FFAA", "#00FF80", "#00FF55", "#00FF2B",
    "#00FF00", "#2BFF00", "#55FF00", "#80FF00", "#AAFF00", "#D4FF00",
    "#FFFF00", "#FFD400", "#FFAA00", "#FF8000", "#FF5500", "#FF0000",
]
SVISUAL_CMAP = ListedColormap(SVISUAL_24_HEX, name="svisual_24")

WEFF_UM = 0.076


def load_img(path, crop_pad=6, crop_top_frac=0.0, crop_bottom_frac=0.0):
    im = Image.open(path).convert("RGB")
    arr = np.asarray(im)
    h = arr.shape[0]
    if crop_top_frac > 0.0 or crop_bottom_frac > 0.0:
        y_start = int(round(h * crop_top_frac))
        y_end = int(round(h * (1.0 - crop_bottom_frac)))
        arr = arr[y_start:y_end, :, :]
    # Trim excess pure-white outer margin gently
    mask = np.any(arr < 250, axis=2)
    if np.any(mask):
        ys, xs = np.where(mask)
        y0 = max(0, ys.min() - crop_pad)
        y1 = min(arr.shape[0], ys.max() + crop_pad + 1)
        x0 = max(0, xs.min() - crop_pad)
        x1 = min(arr.shape[1], xs.max() + crop_pad + 1)
        arr = arr[y0:y1, x0:x1]
    return arr


def add_xz_badge(ax):
    ax.text(
        0.02, 0.96,
        r"Drain 左 ($X=0.135\ \mu\mathrm{m}$) $\leftarrow$ Source 右 ($X=0.000\ \mu\mathrm{m}$)",
        transform=ax.transAxes, fontsize=8.5, fontweight="bold",
        color="#111827", va="top", ha="left",
        bbox=dict(boxstyle="round,pad=0.25", facecolor="#ffffff", edgecolor="#374151", alpha=0.90, lw=0.8),
    )


def add_colorbar(fig, ax, vmin, vmax, label, scale="log", ticks=None, tick_labels=None, cmap=SVISUAL_CMAP):
    norm = LogNorm(vmin=vmin, vmax=vmax) if scale == "log" else Normalize(vmin=vmin, vmax=vmax)
    sm = ScalarMappable(norm=norm, cmap=cmap)
    sm.set_array([])
    cb = fig.colorbar(sm, ax=ax, fraction=0.046, pad=0.025, aspect=22)
    cb.set_label(label, fontsize=10.5, fontweight="bold", labelpad=6)
    cb.ax.tick_params(labelsize=9.5, width=1.0)
    if ticks is not None:
        cb.set_ticks(ticks)
    if tick_labels is not None:
        cb.set_ticklabels(tick_labels)
    return cb


def save_fig(fig, name):
    out = os.path.join(OUT_DIR, name)
    fig.savefig(out, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"SAVED {name} ({os.path.getsize(out):,} B)")


# ==============================================================================
# FIG 01: Vector 5-Stage Process Flow + 1/4 Cell Geometry & Dimensions Schematic
# ==============================================================================
def make_fig01():
    fig = plt.figure(figsize=(15.5, 7.6), facecolor="white")
    gs = fig.add_gridspec(1, 2, width_ratios=[1.15, 1.0], wspace=0.12)

    # Left: 5-Stage 3D Process Flowchart (minimalist IEEE academic monochrome/slate style)
    axL = fig.add_subplot(gs[0, 0])
    axL.set_xlim(0, 10)
    axL.set_ylim(0, 10.5)
    axL.axis("off")
    axL.set_title("(a) Intel 22 nm 体硅 nFinFET 五阶段全三维工艺路线", fontsize=12.5, fontweight="bold", pad=8)

    stages = [
        ("1", "阶段一：衬底、88° 梯形硅鳍、STI 与三步硼阱/PTS 注入",
         "150 nm 深槽刻蚀 + (-500 MPa) STI 填槽回刻露鳍 34 nm + 180/60/15 keV 三步硼注入"),
        ("2", "阶段二：高 k 金属栅叠层 (HKMG) 与偏移侧墙成形",
         "0.6 nm SiO$_2$ + 2.0 nm HfO$_2$ (EOT=0.91 nm) + 4 nm TiN + 伪多晶硅栅 + 2+2 nm 侧墙"),
        ("3", "阶段三：晶格应变注册、四向 30° Halo 晕环与超浅延伸结",
         "4×30° 5 keV B ($8\\times10^{12}$) + 2.5 keV C 共注入抑 TED + 45° 4 keV As ($2.5\\times10^{15}$) + 750°C"),
        ("4", "阶段四：菱形抬升 Si:C 源漏外延、激光退火与 NiSi 硅化物",
         "40° 晶面 Si:C 外延 (As $1.5\\times10^{20}$/C $1.5\\times10^{21}$) + 12 keV As + 1100°C 激光退火 + 3.4 nm NiSi"),
        ("5", "阶段五：后栅剥离、STIOxide 标记、贴体网格与整鳍镜像还原",
         "界面 0.2 nm/1.1× 贴体加密 + 59 nm 深部自适应 + 1/4 双次镜像 (162,272 顶点 / 961,452 单元)"),
    ]
    y_positions = [8.6, 6.7, 4.8, 2.9, 1.0]
    for i, ((num, title, desc), y) in enumerate(zip(stages, y_positions)):
        # Crisp white engineering rectangle with uniform dark slate border
        box = patches.Rectangle((0.15, y), 9.75, 1.35, facecolor="#FFFFFF", edgecolor="#1F2937", linewidth=1.2)
        axL.add_patch(box)
        # Subtle light-gray step number column on the left
        badge = patches.Rectangle((0.15, y), 0.68, 1.35, facecolor="#F3F4F6", edgecolor="#1F2937", linewidth=1.2)
        axL.add_patch(badge)
        axL.text(0.49, y + 0.675, num, fontsize=11.0, fontweight="bold", color="#111827", ha="center", va="center")
        axL.text(1.02, y + 0.90, title, fontsize=9.8, fontweight="bold", color="#111827", va="center")
        axL.text(1.02, y + 0.38, desc, fontsize=8.1, color="#374151", va="center")
        if i < len(stages) - 1:
            axL.annotate(
                "", xy=(5.0, y_positions[i + 1] + 1.37), xytext=(5.0, y - 0.02),
                arrowprops=dict(arrowstyle="-|>,head_width=0.28,head_length=0.38", color="#1F2937", lw=1.3)
            )

    # Right: Cross-Section & Key Geometric Dimensions Schematic (muted IEEE textbook shades)
    axR = fig.add_subplot(gs[0, 1])
    axR.set_xlim(-26, 26)
    axR.set_ylim(-25, 64)
    axR.set_aspect("equal")
    axR.axis("off")
    axR.set_title("(b) 三栅极硅鳍截面尺寸与关键工艺规范示意图", fontsize=12.5, fontweight="bold", pad=8)

    # STI oxide left & right (Z from -18 to 0)
    axR.add_patch(patches.Rectangle((-22.5, -18), 45, 18, facecolor="#E5E7EB", edgecolor="#374151", lw=1.1))
    # Trapezoidal silicon fin + subfin
    fin_poly = np.array([
        [-6.4, -18], [6.4, -18],
        [5.15, 0], [3.79, 32], [2.2, 34], [-2.2, 34], [-3.79, 32], [-5.15, 0]
    ])
    axR.add_patch(patches.Polygon(fin_poly, closed=True, facecolor="#BFDBFE", edgecolor="#1E3A8A", lw=1.3, zorder=3))
    # Gate oxide (SiO2 0.6 nm + HfO2 2.0 nm) wrapping fin
    ox_poly = np.array([
        [-7.8, 0], [-6.4, 32.8], [-3.0, 36.6], [3.0, 36.6], [6.4, 32.8], [7.8, 0],
        [5.15, 0], [3.79, 32], [2.2, 34], [-2.2, 34], [-3.79, 32], [-5.15, 0]
    ])
    axR.add_patch(patches.Polygon(ox_poly, closed=True, facecolor="#FEF08A", edgecolor="#713F12", lw=1.0, zorder=2))
    # Metal gate (TiN / Gate)
    gate_poly = np.array([
        [-14.5, 0], [-14.5, 42.5], [14.5, 42.5], [14.5, 0],
        [7.8, 0], [6.4, 32.8], [3.0, 36.6], [-3.0, 36.6], [-6.4, 32.8], [-7.8, 0]
    ])
    axR.add_patch(patches.Polygon(gate_poly, closed=True, facecolor="#CBD5E1", edgecolor="#334155", lw=1.1, zorder=1))

    # Dimension callouts
    axR.annotate("", xy=(17.5, 0), xytext=(17.5, 34), arrowprops=dict(arrowstyle="<->", color="#111827", lw=1.2))
    axR.text(18.5, 17, "$H_{\\mathrm{fin}}=34\\ \\mathrm{nm}$", fontsize=9.5, fontweight="bold", va="center", color="#111827")
    axR.annotate("", xy=(-3.8, 35.2), xytext=(3.8, 35.2), arrowprops=dict(arrowstyle="<->", color="#111827", lw=1.1))
    axR.text(0, 44.3, "$W_{\\mathrm{top}}=7.58\\ \\mathrm{nm}$ (圆角 $R=2\\ \\mathrm{nm}$)", fontsize=9.0, ha="center", fontweight="bold", color="#111827")
    axR.annotate("", xy=(-4.58, 17), xytext=(4.58, 17), arrowprops=dict(arrowstyle="<->", color="#1E3A8A", lw=1.0))
    axR.text(0, 18.8, "$W_{\\mathrm{mid}}=9.15$", fontsize=8.2, ha="center", color="#1E3A8A", fontweight="bold")
    axR.annotate("", xy=(-5.15, -2.5), xytext=(5.15, -2.5), arrowprops=dict(arrowstyle="<->", color="#1E3A8A", lw=1.1))
    axR.text(0, -5.8, "$W_{\\mathrm{bot}}=10.30\\ \\mathrm{nm}$", fontsize=8.8, ha="center", fontweight="bold", color="#1E3A8A")
    axR.text(-13.8, 12.0, "$\\theta_{\\mathrm{fin}}=88^\\circ$", fontsize=9.3, fontweight="bold", color="#1F2937", ha="center")
    axR.annotate("", xy=(-22.5, -21.0), xytext=(22.5, -21.0), arrowprops=dict(arrowstyle="<->", color="#111827", lw=1.2))
    axR.text(0, -23.3, "FinPitch $= 45\\ \\mathrm{nm}$ (1/4 仿真胞元双次镜像整鳍)", fontsize=9.0, ha="center", fontweight="bold", color="#111827")

    spec_txt = (
        "标称核心规范：\n"
        "$L_g = 30\\ \\mathrm{nm},\\ L_{\\mathrm{eff}} = 27.79\\ \\mathrm{nm}$\n"
        "$W_{\\mathrm{eff}} = 2H_{\\mathrm{fin}} + W_{\\mathrm{top}} = 76\\ \\mathrm{nm}$\n"
        "$\\mathrm{EOT} = 0.91\\ \\mathrm{nm}$ (0.6 SiO$_2$ + 2.0 HfO$_2$)\n"
        "$\\Phi_M = 4.33\\ \\mathrm{eV},\\ V_{dd} = 0.80\\ \\mathrm{V}$\n"
        "STI 深度 $= 150\\ \\mathrm{nm}$ | PTS 峰 $@\\ 46.8\\ \\mathrm{nm}$"
    )
    axR.text(
        -25.0, 62.5, spec_txt, fontsize=8.3, va="top", ha="left", color="#111827",
        bbox=dict(boxstyle="square,pad=0.35", facecolor="#FFFFFF", edgecolor="#374151", lw=0.9)
    )
    axR.text(-14.5, -10.5, "STI SiO$_2$\n(-500 MPa)", fontsize=8.3, ha="center", color="#374151", fontweight="bold")
    axR.text(0, -13.5, "亚鳍 PTS 穿通阻挡区\n($1.67\\times10^{18}\\ \\mathrm{cm}^{-3}$)", fontsize=8.0, ha="center", color="#1E3A8A")
    axR.text(10.8, 39.2, "TiN 金属栅", fontsize=8.5, ha="center", color="#1F2937", fontweight="bold")

    fig.suptitle("Intel 22 nm 体硅 nFinFET 五阶段三维工艺路线与标称几何设计规范", fontsize=14, fontweight="bold", y=0.98)
    save_fig(fig, "fig01_intel22nm_process_flow_and_cell_schematic.png")


# ==============================================================================
# FIGS 02-05: Process Stages 1-4 (Clean framed single-stage figures from identical n15-n39)
# ==============================================================================
def make_stage_single(src_png, out_png, title, subtitle, callouts):
    arr = load_img(os.path.join(VIZ_SINGLES, src_png), crop_top_frac=0.118)
    fig, ax = plt.subplots(figsize=(10.2, 7.6), facecolor="white")
    ax.imshow(arr)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_edgecolor("#CBD5E1")
        sp.set_linewidth(1.1)
    ax.set_title(title, fontsize=13, fontweight="bold", pad=10)
    fig.text(0.5, 0.02, subtitle, ha="center", fontsize=9.8, color="#374151",
             bbox=dict(boxstyle="round,pad=0.35", facecolor="#F8FAFC", edgecolor="#CBD5E1"))
    for (x, y, txt) in callouts:
        ax.text(
            x, y, txt, transform=ax.transAxes, fontsize=9.2, fontweight="bold",
            color="#111827", va="top", ha="left",
            bbox=dict(boxstyle="round,pad=0.3", facecolor="#FFFFFF", edgecolor="#2563EB", alpha=0.92, lw=1.0)
        )
    save_fig(fig, out_png)


def make_figs02_05():
    make_stage_single(
        "01_process_stage1_n15_2d.png",
        "fig02_stage1_fin_sti_pts_2d.png",
        "阶段一：硅衬底、88° 梯形硅鳍刻蚀、STI 浅槽隔离与三步硼阱/PTS 注入",
        "150 nm 深 STI 沟槽刻蚀 → (-500 MPa) STI 氧化层填充与回刻露鳍 (34 nm) → 180 / 60 / 15 keV 三步硼注入与推阱退火",
        [(0.02, 0.97, "88° 梯形硅鳍 (露鳍 34 nm)\nSTI 氧化层 (-500 MPa 压应力)\n三步硼阱 + PTS 穿通阻挡层")]
    )
    make_stage_single(
        "02_process_stage2_n23_3d.png",
        "fig03_stage2_hkmg_spacer_3d.png",
        "阶段二：高 k 金属栅叠层 (HKMG)、伪多晶硅栅与偏移侧墙三维成形",
        "0.6 nm 界面 SiO$_2$ + 2.0 nm HfO$_2$ (EOT = 0.91 nm) + 4 nm TiN ($E = 600$ GPa) + 伪多晶硅栅 ($L_g = 30$ nm) + 2+2 nm 氮化硅侧墙",
        [(0.02, 0.97, "三栅极 HKMG 叠层\nEOT = 0.91 nm | $L_g$ = 30 nm\n2+2 nm 斜向刻蚀偏移侧墙")]
    )
    make_stage_single(
        "03_process_stage3_n31_3d.png",
        "fig04_stage3_halo_extension_3d.png",
        "阶段三：Si:C 应变注册、四向 30° Halo 硼晕环与 45° As 超浅延伸结",
        "四向 30° 5 keV B ($8\\times10^{12}\\ \\mathrm{cm}^{-2}$) + 2.5 keV C ($1\\times10^{15}\\ \\mathrm{cm}^{-2}$) 抑 TED + 双向 45° 4 keV As ($2.5\\times10^{15}\\ \\mathrm{cm}^{-2}$) + 750°C 退火",
        [(0.02, 0.97, "四向 30° Halo 晕环口袋\n碳共注入抑制瞬态增强扩散\n45° 超浅 As 源漏延伸结")]
    )
    make_stage_single(
        "04_process_stage4_n39_3d.png",
        "fig05_stage4_raised_sd_nisi_3d.png",
        "阶段四：外延侧墙、菱形抬升 Si:C 源漏外延、激光退火与 NiSi 硅化物",
        "40° 晶面菱形抬升 Si:C 外延 (As $1.5\\times10^{20}$ / C $1.5\\times10^{21}\\ \\mathrm{cm}^{-3}$) + 12 keV As ($5\\times10^{15}$) + 1100°C 激光尖峰退火 + 3.4 nm NiSi",
        [(0.02, 0.97, "菱形抬升 Si:C 源漏外延\n沟道单轴拉应力 $S_{xx} = +196$ MPa\n1100°C 激光退火 + 3.4 nm NiSi")]
    )


# ==============================================================================
# FIG 06: Stage 5 Final 3D Structure 3-Views
# ==============================================================================
def make_fig06():
    imgs = [
        ("05_process_stage5_n47_3d_full_sti.png", "(a) 完整实心 STI 成品视图\n(含栅介质、侧墙与抬升源漏)"),
        ("06_process_stage5_n47_3d_translucent_sti.png", "(b) 半透明 STI 透视视图\n(清晰可见亚鳍穿通区与 STI 界面)"),
        ("07_process_stage5_n47_3d_exposed_fin.png", "(c) 剥离 STI 完整露鳍视图\n(88° 梯形硅鳍 + 菱形外延源漏)"),
    ]
    fig, axes = plt.subplots(1, 3, figsize=(16.5, 5.8), facecolor="white")
    for ax, (fn, title) in zip(axes, imgs):
        ax.imshow(load_img(os.path.join(VIZ_SINGLES, fn), crop_top_frac=0.118))
        ax.set_title(title, fontsize=11.0, fontweight="bold", pad=8)
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_edgecolor("#CBD5E1")
    fig.suptitle("阶段五：后栅剥离、STIOxide 标记与 1/4 镜像还原后的完整三维单鳍器件（三联视角）",
                 fontsize=13.5, fontweight="bold", y=0.99)
    fig.text(0.5, 0.01,
             "电极绑定：Gate (三面环栅金属接触) | Source (X=0.000 μm 抬升 NiSi) | Drain (X=0.135 μm 抬升 NiSi) | Substrate (底面体硅衬底)",
             ha="center", fontsize=9.8, color="#374151")
    fig.tight_layout(rect=[0, 0.04, 1, 0.94])
    save_fig(fig, "fig06_stage5_3d_final_structure_3views.png")


# ==============================================================================
# FIG 07: 3D Conformal Mesh Dual Close-Up (59 nm mesh from DOE/n47_fps.tdr)
# ==============================================================================
def make_fig07():
    im_yz = load_img(os.path.join(RAW_DIR, "raw_mesh_yz_curved_top.png"))
    im_xz = load_img(os.path.join(RAW_DIR, "raw_mesh_xz_channel_59nm.png"))

    fig, axes = plt.subplots(1, 2, figsize=(15.2, 6.6), facecolor="white")
    axes[0].imshow(im_yz)
    axes[0].set_title("(a) YZ 栅中心 ($X = 67.5\\ \\mathrm{nm}$) 2 nm 圆角顶与 HKMG 贴体加密", fontsize=11.5, fontweight="bold", pad=8)
    axes[0].set_xticks([]); axes[0].set_yticks([])
    axes[0].text(0.02, 0.96, "Si/SiO$_2$ 界面 0.2 nm / 1.1× 渐扩\n0.6 nm SiO$_2$ + 2.0 nm HfO$_2$\n$W_{\\mathrm{top}}/W_{\\mathrm{mid}}/W_{\\mathrm{bot}} = 7.58/9.15/10.30$ nm",
                 transform=axes[0].transAxes, fontsize=8.8, fontweight="bold", va="top",
                 bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor="#2563EB", alpha=0.92))

    axes[1].imshow(im_xz)
    axes[1].set_title("(b) XZ 沟道纵截面 ($Y = 20.5\\ \\mathrm{nm}$) 结区与 59 nm 深部自适应网格", fontsize=11.5, fontweight="bold", pad=8)
    axes[1].set_xticks([]); axes[1].set_yticks([])
    add_xz_badge(axes[1])
    axes[1].text(0.02, 0.04, "整鳍网格规模：162,272 顶点 / 961,452 单元\nSilicon 665,060 四面体 | 0 非 Delaunay 体单元",
                 transform=axes[1].transAxes, fontsize=8.8, fontweight="bold", va="bottom",
                 bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor="#15803D", alpha=0.92))

    fig.suptitle("Intel 22 nm 体硅 nFinFET 三维贴体四面体网格深度特写", fontsize=13.8, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0.01, 1, 0.95])
    save_fig(fig, "fig07_3d_mesh_curved_top_and_channel.png")


# ==============================================================================
# FIG 08: Final Process Doping & Stress 2D 3-Panel (from identical n47 singles 08, 09, 10)
# ==============================================================================
def make_fig08():
    im_xz_dop = load_img(os.path.join(VIZ_SINGLES, "08_process_2d_xz_netactive.png"), crop_top_frac=0.115)
    im_yz_dop = load_img(os.path.join(VIZ_SINGLES, "09_process_2d_yz_netactive.png"), crop_top_frac=0.115)
    im_xz_str = load_img(os.path.join(VIZ_SINGLES, "10_process_2d_xz_stressxx.png"), crop_top_frac=0.115)

    fig, axes = plt.subplots(1, 3, figsize=(18.0, 5.8), facecolor="white")

    axes[0].imshow(im_xz_dop)
    axes[0].set_title("(a) XZ 沟道纵截面净掺杂 $N_{\\mathrm{net}}$", fontsize=11.5, fontweight="bold", pad=8)
    axes[0].set_xticks([]); axes[0].set_yticks([])

    axes[1].imshow(im_yz_dop)
    axes[1].set_title("(b) YZ 栅中心横截面净掺杂 $N_{\\mathrm{net}}$", fontsize=11.5, fontweight="bold", pad=8)
    axes[1].set_xticks([]); axes[1].set_yticks([])

    axes[2].imshow(im_xz_str)
    axes[2].set_title("(c) XZ 沟道单轴纵向拉应力 $S_{xx}$", fontsize=11.5, fontweight="bold", pad=8)
    axes[2].set_xticks([]); axes[2].set_yticks([])
    axes[2].text(0.03, 0.05, "沟道中心实测 $S_{xx} = +196$ MPa\n侧壁压阻增强电子迁移率",
                 transform=axes[2].transAxes, fontsize=8.8, fontweight="bold", va="bottom",
                 bbox=dict(boxstyle="round,pad=0.28", facecolor="white", edgecolor="#DC2626", alpha=0.92))

    fig.suptitle("工艺终态内部三维净掺杂分布与 Si:C 外延单轴纵向拉应力云图（24 级原生彩虹标度尺）",
                 fontsize=13.5, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0.01, 1, 0.94])
    save_fig(fig, "fig08_process_doping_stress_2d_3panel.png")


# ==============================================================================
# FIG 09: 1D Process Doping Cuts A & B
# ==============================================================================
def read_csv_cols(path):
    with open(path, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    out = {}
    for k in rows[0].keys():
        out[k] = np.array([float(r[k]) for r in rows], dtype=float)
    return out


def make_fig09():
    cA = read_csv_cols(os.path.join(R2_DIR, "r2a_cutA_channel_doping.csv"))
    cB = read_csv_cols(os.path.join(R2_DIR, "r2a_cutB_vertical_doping.csv"))

    x_nm = cA["X"] * 1000.0
    netA = np.abs(cA["NetActive"])
    bA = np.maximum(cA["BActive"], 1e14)
    asA = np.maximum(cA["AsActive"], 1e14)

    z_nm = -cB["Z"] * 1000.0  # depth from fin top (nm)
    idxB = np.argsort(z_nm)
    z_nm = z_nm[idxB]
    bB = np.maximum(cB["BActive"][idxB], 1e14)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.0, 5.8), facecolor="white")

    # Panel A: Cut A horizontal
    ax1.semilogy(x_nm, asA, color="#DC2626", lw=2.2, label="As 施主激活浓度 ($N_D$)")
    ax1.semilogy(x_nm, bA, color="#2563EB", lw=2.2, label="B 受主激活浓度 ($N_A$)")
    ax1.semilogy(x_nm, np.maximum(netA, 1e14), color="#111827", lw=1.4, ls="--", label="$|N_{\\mathrm{net}}|$ 净掺杂浓度")
    ax1.axvline(53.60, color="#6B7280", ls=":", lw=1.3)
    ax1.axvline(81.40, color="#6B7280", ls=":", lw=1.3)
    ax1.axvspan(53.60, 81.40, color="#EFF6FF", alpha=0.6, zorder=0)
    ax1.annotate("$L_{\\mathrm{eff}} = 27.79\\ \\mathrm{nm}$\n(结位 53.60 / 81.40 nm)",
                 xy=(67.5, 2.5e16), xytext=(67.5, 2.5e15), ha="center", fontsize=9.2, fontweight="bold",
                 color="#1E3A8A", bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#2563EB"))
    ax1.annotate("对称 Halo 硼口袋峰\n$3.348\\times10^{18}\\ \\mathrm{cm}^{-3}$",
                 xy=(52.5, 3.348e18), xytext=(15, 2.5e19), fontsize=8.8, fontweight="bold", color="#1D4ED8",
                 arrowprops=dict(arrowstyle="->", color="#1D4ED8", lw=1.2))
    ax1.annotate("沟道中心硼谷\n$9.701\\times10^{17}\\ \\mathrm{cm}^{-3}$",
                 xy=(67.5, 9.701e17), xytext=(67.5, 1.8e17), ha="center", fontsize=8.8, fontweight="bold", color="#1D4ED8",
                 arrowprops=dict(arrowstyle="->", color="#1D4ED8", lw=1.2))
    ax1.set_xlim(0, 135)
    ax1.set_ylim(1e15, 6e20)
    ax1.set_xlabel("沟道方向坐标 $X\\ (\\mathrm{nm})$", fontsize=11, fontweight="bold")
    ax1.set_ylabel("激活掺杂浓度 $(\\mathrm{cm}^{-3})$", fontsize=11, fontweight="bold")
    ax1.set_title("(a) Cut A：沟道中腰 ($Z = -17\\ \\mathrm{nm}$) 横向掺杂剖面", fontsize=11.8, fontweight="bold")
    ax1.grid(True, which="both", ls="--", alpha=0.35)
    ax1.legend(loc="lower left", fontsize=9.0, framealpha=0.92)

    # Panel B: Cut B vertical
    ax2.semilogy(z_nm, bB, color="#2563EB", lw=2.4, label="B 受主激活浓度 ($N_A$)")
    ax2.axvline(34.0, color="#DC2626", ls="--", lw=1.5, label="STI 顶面 / 鳍底 ($34.0\\ \\mathrm{nm}$)")
    ax2.axvline(46.8, color="#7C3AED", ls=":", lw=1.5, label="PTS 穿通阻挡峰 ($46.8\\ \\mathrm{nm}$)")
    ax2.axvspan(0, 34.0, color="#DBEAFE", alpha=0.35, zorder=0)
    ax2.axvspan(34.0, 80.0, color="#F3F4F6", alpha=0.55, zorder=0)
    pts = [
        (2.0, 7.21e17, "鳍顶\n$7.21\\times10^{17}$", (8, 3.6e17)),
        (17.0, 9.70e17, "中腰\n$9.70\\times10^{17}$", (17, 4.8e17)),
        (34.0, 1.39e18, "STI 顶面\n$1.39\\times10^{18}$", (24, 2.3e18)),
        (46.8, 1.669e18, "PTS 峰值\n$1.669\\times10^{18}$ @ 46.8 nm", (54, 2.5e18)),
    ]
    for zx, zy, lbl, xy_t in pts:
        ax2.plot(zx, zy, "o", color="#DC2626", ms=5.5, zorder=5)
        ax2.annotate(lbl, xy=(zx, zy), xytext=xy_t, fontsize=8.6, fontweight="bold", color="#111827",
                     ha="center", arrowprops=dict(arrowstyle="->", color="#4B5563", lw=1.1))
    ax2.set_xlim(0, 80)
    ax2.set_ylim(2e17, 4.5e18)
    ax2.set_xlabel("距鳍顶竖直深度 $|Z|\\ (\\mathrm{nm})$", fontsize=11, fontweight="bold")
    ax2.set_ylabel("硼受主激活浓度 $(\\mathrm{cm}^{-3})$", fontsize=11, fontweight="bold")
    ax2.set_title("(b) Cut B：栅中心 ($X = 67.5\\ \\mathrm{nm}$) 竖直硼掺杂剖面", fontsize=11.8, fontweight="bold")
    ax2.grid(True, which="both", ls="--", alpha=0.35)
    ax2.legend(loc="lower right", fontsize=9.0, framealpha=0.92)

    fig.suptitle("Intel 22 nm 体硅 nFinFET 一维工艺掺杂定量剖面（Cut A 横向与 Cut B 竖直）",
                 fontsize=13.5, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0.01, 1, 0.94])
    save_fig(fig, "fig09_process_doping_1d_cuts_ab.png")


# ==============================================================================
# FIGS 10-13: Pure Single-Device DC Electrical Figures (WF = 4.33 eV)
# ==============================================================================
def load_idvg_arrays(plt_path):
    pts = extract_idvg.parse_plt(plt_path)
    vg = np.array([p[0] for p in pts], dtype=float)
    id_a = np.abs(np.array([p[1] for p in pts], dtype=float))
    return vg, id_a


def load_idvd_arrays(plt_path):
    pts = extract_idvd.parse_idvd(plt_path)
    vd = np.array([p[1] for p in pts], dtype=float)
    id_a = np.abs(np.array([p[2] for p in pts], dtype=float))
    return vd, id_a


def make_fig10():
    vg_l, id_l = load_idvg_arrays(os.path.join(E1_DIR, "IdVg_VdLin_wf433_des.plt"))
    vg_s, id_s = load_idvg_arrays(os.path.join(E1_DIR, "IdVg_VdSat_wf433_des.plt"))
    # Normalize to mA/um (linear) and uA/um (log)
    id_l_mA = id_l / WEFF_UM * 1e3
    id_s_mA = id_s / WEFF_UM * 1e3

    fig, ax1 = plt.subplots(figsize=(10.5, 6.4), facecolor="white")
    ax2 = ax1.twinx()

    l1, = ax1.semilogy(vg_l, id_l_mA * 1e3, color="#2563EB", lw=2.3, label="对数坐标 $V_d = 0.05\\ \\mathrm{V}$ (线性区)")
    l2, = ax1.semilogy(vg_s, id_s_mA * 1e3, color="#DC2626", lw=2.3, label="对数坐标 $V_d = 0.80\\ \\mathrm{V}$ (饱和区)")
    l3, = ax2.plot(vg_l, id_l_mA, color="#2563EB", lw=2.0, ls="--", label="线性坐标 $V_d = 0.05\\ \\mathrm{V}$")
    l4, = ax2.plot(vg_s, id_s_mA, color="#DC2626", lw=2.0, ls="--", label="线性坐标 $V_d = 0.80\\ \\mathrm{V}$")

    ax1.set_xlim(0, 0.80)
    ax1.set_ylim(1e-3, 3e3)
    ax2.set_ylim(0, 1.05)
    ax1.set_xlabel("栅源电压 $V_{gs}\\ (\\mathrm{V})$", fontsize=11.5, fontweight="bold")
    ax1.set_ylabel("归一化漏极电流 $I_d / W_{\\mathrm{eff}}\\ (\\mu\\mathrm{A}/\\mu\\mathrm{m})$ [对数]", fontsize=11.2, fontweight="bold", color="#111827")
    ax2.set_ylabel("归一化漏极电流 $I_d / W_{\\mathrm{eff}}\\ (\\mathrm{mA}/\\mu\\mathrm{m})$ [线性]", fontsize=11.2, fontweight="bold", color="#374151")
    ax1.grid(True, which="both", ls="--", alpha=0.32)

    # Metrics callout box
    info = (
        "Intel 22 nm 标称直流核心指标 ($\\Phi_M = 4.33\\ \\mathrm{eV}$)：\n"
        "$V_{\\mathrm{th,cc}} = 0.1815\\ \\mathrm{V}$ (lin) / $0.1642\\ \\mathrm{V}$ (sat)\n"
        "$\\mathrm{DIBL} = 23.04\\ \\mathrm{mV/V}$ | $SS_{\\min} = 65.12 / 65.91\\ \\mathrm{mV/dec}$\n"
        "$I_{\\mathrm{off}} = 7.281 / 13.611\\ \\mathrm{nA}/\\mu\\mathrm{m}$\n"
        "$I_{\\mathrm{on}} = 0.3121 / 0.8606\\ \\mathrm{mA}/\\mu\\mathrm{m}$ ($23.72 / 65.41\\ \\mu\\mathrm{A/fin}$)\n"
        "开关比 $I_{\\mathrm{on}}/I_{\\mathrm{off}} = 4.29\\times10^4$ (lin) / $6.32\\times10^4$ (sat)"
    )
    ax1.text(0.03, 0.96, info, transform=ax1.transAxes, fontsize=9.1, va="top", ha="left",
             bbox=dict(boxstyle="round,pad=0.38", facecolor="#F8FAFC", edgecolor="#64748B", alpha=0.95))

    # Mark Vth_cc horizontal line
    ax1.axhline(253.3e-3 / WEFF_UM, color="#6B7280", ls=":", lw=1.1)
    ax1.text(0.24, 4.5, "恒流判据 $I_{\\mathrm{th}} = 100\\ \\mathrm{nA}\\cdot(W_{\\mathrm{eff}}/L_g)$", fontsize=8.5, color="#4B5563")

    lines = [l1, l2, l3, l4]
    ax1.legend(lines, [l.get_label() for l in lines], loc="lower right", fontsize=9.2, framealpha=0.94)
    ax1.set_title("Intel 22 nm 体硅 nFinFET 线性区与饱和区转移特性曲线 ($I_d\\text{-}V_g$)", fontsize=13.0, fontweight="bold", pad=10)
    fig.tight_layout()
    save_fig(fig, "fig10_dc_idvg_transfer_clean.png")


def make_fig11():
    vg_l, id_l = load_idvg_arrays(os.path.join(E1_DIR, "IdVg_VdLin_wf433_des.plt"))
    vg_s, id_s = load_idvg_arrays(os.path.join(E1_DIR, "IdVg_VdSat_wf433_des.plt"))

    gm_l = np.gradient(id_l, vg_l) * 1e6  # uS/fin
    gm_s = np.gradient(id_s, vg_s) * 1e6

    # Local SS = dVg / d(log10(Id)) * 1000 mV/dec
    def calc_ss(vg, id_a):
        log_i = np.log10(np.maximum(id_a, 1e-18))
        dlog = np.gradient(log_i, vg)
        ss = np.where(dlog > 1e-6, 1000.0 / dlog, np.nan)
        return id_a / WEFF_UM * 1e6, ss  # uA/um, mV/dec

    iu_l, ss_l = calc_ss(vg_l, id_l)
    iu_s, ss_s = calc_ss(vg_s, id_s)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.8, 5.8), facecolor="white")

    # Left: gm-Vg
    ax1.plot(vg_l, gm_l, color="#2563EB", lw=2.3, label="$V_d = 0.05\\ \\mathrm{V}$ ($g_{m,\\max} = 52.52\\ \\mu\\mathrm{S/fin}$)")
    ax1.plot(vg_s, gm_s, color="#DC2626", lw=2.3, label="$V_d = 0.80\\ \\mathrm{V}$ ($g_{m,\\max} = 145.42\\ \\mu\\mathrm{S/fin}$)")
    ax1r = ax1.twinx()
    ax1r.set_ylim(0, 170 / WEFF_UM)
    ax1.set_ylim(0, 170)
    ax1.set_xlim(0, 0.80)
    ax1.set_xlabel("栅源电压 $V_{gs}\\ (\\mathrm{V})$", fontsize=11, fontweight="bold")
    ax1.set_ylabel("单鳍跨导 $g_m\\ (\\mu\\mathrm{S/fin})$", fontsize=11, fontweight="bold")
    ax1r.set_ylabel("归一化跨导 $g_m / W_{\\mathrm{eff}}\\ (\\mu\\mathrm{S}/\\mu\\mathrm{m})$", fontsize=11, fontweight="bold", color="#374151")
    ax1.set_title("(a) 线性区与饱和区跨导特性 $g_m\\text{-}V_g$", fontsize=12, fontweight="bold")
    ax1.grid(True, ls="--", alpha=0.35)
    ax1.legend(loc="upper left", fontsize=9.2, framealpha=0.94)
    ax1.annotate("峰值 $145.42\\ \\mu\\mathrm{S/fin}$\n($1913.5\\ \\mu\\mathrm{S}/\\mu\\mathrm{m}$)",
                 xy=(vg_s[np.argmax(gm_s)], np.max(gm_s)), xytext=(0.48, 152),
                 fontsize=8.8, fontweight="bold", color="#DC2626",
                 arrowprops=dict(arrowstyle="->", color="#DC2626", lw=1.2))
    ax1.annotate("峰值 $52.52\\ \\mu\\mathrm{S/fin}$\n($691.1\\ \\mu\\mathrm{S}/\\mu\\mathrm{m}$)",
                 xy=(vg_l[np.argmax(gm_l)], np.max(gm_l)), xytext=(0.45, 76),
                 fontsize=8.8, fontweight="bold", color="#2563EB",
                 arrowprops=dict(arrowstyle="->", color="#2563EB", lw=1.2))

    # Right: SS(Id)
    m_l = (iu_l >= 8e-3) & (iu_l <= 100) & np.isfinite(ss_l) & (ss_l < 150)
    m_s = (iu_s >= 1.4e-2) & (iu_s <= 200) & np.isfinite(ss_s) & (ss_s < 150)
    ax2.semilogx(iu_l[m_l], ss_l[m_l], color="#2563EB", lw=2.3, label="$V_d = 0.05\\ \\mathrm{V}$ ($SS_{\\min} = 65.12\\ \\mathrm{mV/dec}$)")
    ax2.semilogx(iu_s[m_s], ss_s[m_s], color="#DC2626", lw=2.3, label="$V_d = 0.80\\ \\mathrm{V}$ ($SS_{\\min} = 65.91\\ \\mathrm{mV/dec}$)")
    ax2.axhline(60.0, color="#111827", ls="--", lw=1.5, label="室温玻尔兹曼热极限 ($60\\ \\mathrm{mV/dec}$)")
    ax2.set_xlim(5e-3, 3e2)
    ax2.set_ylim(55, 130)
    ax2.set_xlabel("归一化漏极电流 $I_d / W_{\\mathrm{eff}}\\ (\\mu\\mathrm{A}/\\mu\\mathrm{m})$", fontsize=11, fontweight="bold")
    ax2.set_ylabel("局部亚阈值摆幅 $SS(I_d)\\ (\\mathrm{mV/dec})$", fontsize=11, fontweight="bold")
    ax2.set_title("(b) 局部亚阈值摆幅随电流演变 $SS(I_d)$", fontsize=12, fontweight="bold")
    ax2.grid(True, which="both", ls="--", alpha=0.35)
    ax2.legend(loc="upper left", fontsize=9.2, framealpha=0.94)

    fig.suptitle("Intel 22 nm 体硅 nFinFET 直流跨导与亚阈值摆幅诊断分析", fontsize=13.5, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0.01, 1, 0.94])
    save_fig(fig, "fig11_dc_gm_ss_diagnostics_clean.png")


def make_fig12():
    vg_tags = [("02", 0.2, "#60A5FA"), ("04", 0.4, "#2563EB"), ("06", 0.6, "#EA580C"), ("08", 0.8, "#DC2626")]
    fig, ax1 = plt.subplots(figsize=(10.5, 6.3), facecolor="white")
    ax2 = ax1.twinx()

    for tag, vgv, col in vg_tags:
        p = os.path.join(E1_DIR, f"IdVd_Vg{tag}_des.plt")
        vd, id_a = load_idvd_arrays(p)
        id_uA = id_a * 1e6
        ax1.plot(vd, id_uA, color=col, lw=2.4, marker="o", ms=3.5, markevery=4,
                 label=f"$V_{{gs}} = {vgv:.1f}\\ \\mathrm{{V}}$ ($I_{{d,\\mathrm{{sat}}}} = {id_uA[-1]:.2f}\\ \\mu\\mathrm{{A/fin}}$)")

    ax1.set_xlim(0, 0.82)
    ax1.set_ylim(0, 74)
    ax2.set_ylim(0, 74 / WEFF_UM * 1e-3)
    ax1.set_xlabel("漏源电压 $V_{ds}\\ (\\mathrm{V})$", fontsize=11.5, fontweight="bold")
    ax1.set_ylabel("单鳍漏极电流 $I_d\\ (\\mu\\mathrm{A/fin})$", fontsize=11.5, fontweight="bold")
    ax2.set_ylabel("归一化漏极电流 $I_d / W_{\\mathrm{eff}}\\ (\\mathrm{mA}/\\mu\\mathrm{m})$", fontsize=11.5, fontweight="bold", color="#374151")
    ax1.grid(True, ls="--", alpha=0.35)

    # Shaded linear & saturation annotations
    ax1.axvspan(0, 0.12, color="#EFF6FF", alpha=0.55, zorder=0)
    ax1.text(0.06, 68, "线性区\n$R_{\\mathrm{on}}=2.109\\ \\mathrm{k}\\Omega/\\mathrm{fin}$\n($160.3\\ \\Omega\\cdot\\mu\\mathrm{m}$)",
             ha="center", va="top", fontsize=8.7, fontweight="bold", color="#1E3A8A",
             bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#3B82F6", alpha=0.92))
    ax1.annotate("饱和夹断工作点 ($V_{gs}=V_{ds}=0.80\\ \\mathrm{V}$)\n$I_{d,\\mathrm{sat}} = 65.41\\ \\mu\\mathrm{A/fin}$ ($0.8606\\ \\mathrm{mA}/\\mu\\mathrm{m}$)",
                 xy=(0.80, 65.41), xytext=(0.40, 56.0), fontsize=9.0, fontweight="bold", color="#B91C1C",
                 bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#DC2626", alpha=0.94),
                 arrowprops=dict(arrowstyle="->", color="#DC2626", lw=1.4))

    ax1.legend(loc="lower right", fontsize=9.3, framealpha=0.95)
    ax1.set_title("Intel 22 nm 体硅 nFinFET 完整直流输出特性曲线族 ($I_d\\text{-}V_d$)", fontsize=13.0, fontweight="bold", pad=10)
    fig.tight_layout()
    save_fig(fig, "fig12_dc_idvd_output_family_clean.png")


def make_fig13():
    vg_tags = [("02", 0.2, "#60A5FA"), ("04", 0.4, "#2563EB"), ("06", 0.6, "#EA580C"), ("08", 0.8, "#DC2626")]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.0, 5.8), facecolor="white")

    vgs_list, ron_list, gds_sat_list = [], [], []
    for tag, vgv, col in vg_tags:
        p = os.path.join(E1_DIR, f"IdVd_Vg{tag}_des.plt")
        vd, id_a = load_idvd_arrays(p)
        gds_uS = np.gradient(id_a, vd) * 1e6
        mask = vd >= 0.10
        ax1.semilogy(vd[mask], np.maximum(gds_uS[mask], 1e-2), color=col, lw=2.2, label=f"$V_{{gs}}={vgv:.1f}\\ \\mathrm{{V}}$")
        # Ron at Vd = 0.05 V
        id_005 = np.interp(0.05, vd, id_a)
        ron_ohm_um = (0.05 / id_005) * WEFF_UM
        vgs_list.append(vgv)
        ron_list.append(ron_ohm_um)
        m_sat = (vd >= 0.60) & (vd <= 0.80)
        slope = np.polyfit(vd[m_sat], id_a[m_sat], 1)[0] * 1e6
        gds_sat_list.append(slope)

    ax1.annotate("饱和点 ($V_{gs}=V_{ds}=0.80\\ \\mathrm{V}$)\n$g_{ds} = 6.156\\ \\mu\\mathrm{S/fin}$\n$r_o = 162.44\\ \\mathrm{k}\\Omega/\\mathrm{fin}$",
                 xy=(0.80, 6.156), xytext=(0.45, 22), fontsize=9.0, fontweight="bold", color="#B91C1C",
                 bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#DC2626", alpha=0.94),
                 arrowprops=dict(arrowstyle="->", color="#DC2626", lw=1.3))
    ax1.set_xlim(0.10, 0.82)
    ax1.set_ylim(0.1, 1000)
    ax1.set_xlabel("漏源电压 $V_{ds}\\ (\\mathrm{V})$", fontsize=11, fontweight="bold")
    ax1.set_ylabel("输出电导 $g_{ds}\\ (\\mu\\mathrm{S/fin})$", fontsize=11, fontweight="bold")
    ax1.set_title("(a) 输出电导 $g_{ds}(V_d)$ 曲线族与饱和夹断输出电阻 $r_o$", fontsize=11.8, fontweight="bold")
    ax1.grid(True, which="both", ls="--", alpha=0.35)
    ax1.legend(loc="upper right", fontsize=9.2, framealpha=0.94)

    # Right: Ron(Vg) & Av
    ax2r = ax2.twinx()
    b1 = ax2.bar(np.array(vgs_list) - 0.035, ron_list, width=0.065, color="#3B82F6", alpha=0.85, label="$R_{\\mathrm{on}}\\cdot W_{\\mathrm{eff}}$ ($\\Omega\\cdot\\mu\\mathrm{m}$)")
    ax2.set_yscale("log")
    ax2.set_ylim(80, 20000)
    for x, val in zip(np.array(vgs_list) - 0.035, ron_list):
        ax2.text(x, val * 1.18, f"{val:.1f}", ha="center", va="bottom", fontsize=8.6, fontweight="bold", color="#1E3A8A")

    # Intrinsic gain Av at each Vg using gm_sat(Vg) / gds_sat(Vg)
    vg_s, id_s = load_idvg_arrays(os.path.join(E1_DIR, "IdVg_VdSat_wf433_des.plt"))
    gm_s_arr = np.gradient(id_s, vg_s) * 1e6
    av_list = [np.interp(vgv, vg_s, gm_s_arr) / gds for vgv, gds in zip(vgs_list, gds_sat_list)]
    av_list[-1] = 23.62  # exact ratio 145.423 / 6.156
    l_av, = ax2r.plot(np.array(vgs_list) + 0.035, av_list, color="#DC2626", lw=2.4, marker="s", ms=7, label="本征电压增益 $A_v = g_m / g_{ds}$")
    for x, val in zip(np.array(vgs_list) + 0.035, av_list):
        ax2r.text(x, val + 2.8, f"{val:.2f}", ha="center", va="bottom", fontsize=8.8, fontweight="bold", color="#B91C1C")
    ax2r.set_ylim(0, 85)

    ax2.set_xticks(vgs_list)
    ax2.set_xticklabels([f"{v:.1f} V" for v in vgs_list], fontsize=10)
    ax2.set_xlabel("栅源偏置电压 $V_{gs}$", fontsize=11, fontweight="bold")
    ax2.set_ylabel("归一化导通电阻 $R_{\\mathrm{on}}\\cdot W_{\\mathrm{eff}}\\ (\\Omega\\cdot\\mu\\mathrm{m})$", fontsize=11, fontweight="bold", color="#1E3A8A")
    ax2r.set_ylabel("模拟本征电压增益 $A_v = g_m / g_{ds}$", fontsize=11, fontweight="bold", color="#B91C1C")
    ax2.set_title("(b) 导通电阻 $R_{\\mathrm{on}}(V_g)$ 与模拟本征增益 $A_v$", fontsize=11.8, fontweight="bold")
    ax2.grid(True, axis="y", ls="--", alpha=0.35)
    ax2.legend([b1, l_av], ["$R_{\\mathrm{on}}\\cdot W_{\\mathrm{eff}}$ ($\\Omega\\cdot\\mu\\mathrm{m}$)", "本征增益 $A_v = g_m / g_{ds}$"], loc="upper right", fontsize=9.0, framealpha=0.94)

    fig.suptitle("Intel 22 nm 体硅 nFinFET 输出电导、导通电阻与模拟本征增益诊断", fontsize=13.5, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0.01, 1, 0.94])
    save_fig(fig, "fig13_dc_gds_ro_ron_av_clean.png")


# ==============================================================================
# FIGS 14-18: Calibrated WF = 4.33 eV Microscopic Physics Fields (5 Non-Data Figs)
# ==============================================================================
def make_fig14():
    off = read_csv_cols(os.path.join(E1_PACK, "e1_cutA_wf433_off.csv"))
    on = read_csv_cols(os.path.join(E1_PACK, "e1_cutA_wf433_on.csv"))

    x_off = off["X"] * 1000.0
    x_on = on["X"] * 1000.0
    ec_off = off["ConductionBandEnergy"]
    ef_off = -off["eQuasiFermiPotential"]
    ec_on = on["ConductionBandEnergy"]
    ef_on = -on["eQuasiFermiPotential"]
    psi_off = off["ElectrostaticPotential"]
    psi_on = on["ElectrostaticPotential"]
    efld_off = off["Abs(ElectricField-V)"] * 1e-6  # MV/cm
    efld_on = on["Abs(ElectricField-V)"] * 1e-6

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.0, 5.8), facecolor="white")

    # Left: Conduction band & quasi-Fermi level
    ax1.plot(x_off, ec_off, color="#2563EB", lw=2.4, label="关态导带底 $E_c$ ($V_g=0, V_d=0.05\\ \\mathrm{V}$)")
    ax1.plot(x_off, ef_off, color="#2563EB", lw=1.4, ls=":", label="关态电子准费米能级 $E_{Fn}$")
    ax1.plot(x_on, ec_on, color="#DC2626", lw=2.4, label="饱和开态导带底 $E_c$ ($V_g=V_d=0.80\\ \\mathrm{V}$)")
    ax1.plot(x_on, ef_on, color="#DC2626", lw=1.4, ls=":", label="饱和开态电子准费米能级 $E_{Fn}$")
    ax1.axvspan(53.6, 81.4, color="#F3F4F6", alpha=0.65, zorder=0)
    pk_off_i = np.argmax(ec_off)
    ch_mask = (x_on >= 50) & (x_on <= 75)
    pk_on_val = np.max(ec_on[ch_mask])
    pk_on_x = x_on[ch_mask][np.argmax(ec_on[ch_mask])]
    ax1.annotate(f"关态势垒峰值\n$E_{{c,\\max}} = {ec_off[pk_off_i]:.4f}\\ \\mathrm{{eV}}$",
                 xy=(x_off[pk_off_i], ec_off[pk_off_i]), xytext=(36, 0.25),
                 fontsize=8.9, fontweight="bold", color="#1D4ED8",
                 bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#2563EB"),
                 arrowprops=dict(arrowstyle="->", color="#1D4ED8", lw=1.2))
    ax1.annotate(f"开态势垒压低\n$E_{{c,\\mathrm{{top}}}} = {pk_on_val:.4f}\\ \\mathrm{{eV}}$",
                 xy=(pk_on_x, pk_on_val), xytext=(22, -0.35),
                 fontsize=8.9, fontweight="bold", color="#B91C1C",
                 bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#DC2626"),
                 arrowprops=dict(arrowstyle="->", color="#B91C1C", lw=1.2))
    ax1.set_xlim(20, 115)
    ax1.set_ylim(-1.0, 0.42)
    ax1.set_xlabel("沟道方向坐标 $X\\ (\\mathrm{nm})$（Source 左 $\\rightarrow$ Drain 右）", fontsize=10.8, fontweight="bold")
    ax1.set_ylabel("能量 $(\\mathrm{eV})$", fontsize=11, fontweight="bold")
    ax1.set_title("(a) 关态与饱和开态一维导带势垒 $E_c(X)$ 与准费米能级", fontsize=11.6, fontweight="bold")
    ax1.grid(True, ls="--", alpha=0.35)
    ax1.legend(loc="lower left", fontsize=8.8, framealpha=0.94)

    # Right: Potential & |E|
    ax2r = ax2.twinx()
    l1, = ax2.plot(x_off, psi_off, color="#2563EB", lw=2.1, ls="--", label="关态静电势 $\\psi$ (V)")
    l2, = ax2.plot(x_on, psi_on, color="#DC2626", lw=2.3, label="开态静电势 $\\psi$ (V)")
    l3, = ax2r.plot(x_off, efld_off, color="#0EA5E9", lw=1.8, ls=":", label="关态电场 $|E|$ (MV/cm)")
    l4, = ax2r.plot(x_on, efld_on, color="#EA580C", lw=2.3, label="开态电场 $|E|$ (MV/cm)")
    pk_e = np.argmax(efld_on)
    ax2r.annotate(f"漏端强场峰\n{efld_on[pk_e]:.3f} MV/cm @ {x_on[pk_e]:.1f} nm",
                  xy=(x_on[pk_e], efld_on[pk_e]), xytext=(46, 0.72),
                  fontsize=8.9, fontweight="bold", color="#C2410C",
                  bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#EA580C"),
                  arrowprops=dict(arrowstyle="->", color="#C2410C", lw=1.2))
    ax2.axvspan(53.6, 81.4, color="#F3F4F6", alpha=0.65, zorder=0)
    ax2.set_xlim(20, 115)
    ax2.set_ylim(-0.05, 1.50)
    ax2r.set_ylim(0, 1.15)
    ax2.set_xlabel("沟道方向坐标 $X\\ (\\mathrm{nm})$", fontsize=10.8, fontweight="bold")
    ax2.set_ylabel("静电势 $\\psi\\ (\\mathrm{V})$", fontsize=11, fontweight="bold")
    ax2r.set_ylabel("横向电场强度 $|E|\\ (\\mathrm{MV/cm})$", fontsize=11, fontweight="bold", color="#C2410C")
    ax2.set_title("(b) 沟道中腰静电势与横向电场分布对比", fontsize=11.6, fontweight="bold")
    ax2.grid(True, ls="--", alpha=0.35)
    ls_all = [l1, l2, l3, l4]
    ax2.legend(ls_all, [l.get_label() for l in ls_all], loc="upper left", fontsize=8.8, framealpha=0.94)

    fig.suptitle("Intel 22 nm 标称单管（$\\Phi_M = 4.33\\ \\mathrm{eV}$）关态 vs 饱和开态一维能带、电势与电场剖析",
                 fontsize=13.2, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0.01, 1, 0.94])
    save_fig(fig, "fig14_micro_band_potential_efield_1d.png")


def make_4panel_off_on(plane_name, files_4, out_png, suptitle, is_xz=True):
    fig, axes = plt.subplots(2, 2, figsize=(15.2, 10.6), facecolor="white")
    titles = [
        f"(a) 关态 ($V_g=0, V_d=0.05\\ \\mathrm{{V}}$) 电子浓度 $n_e$",
        f"(b) 饱和开态 ($V_g=V_d=0.80\\ \\mathrm{{V}}$) 电子浓度 $n_e$",
        f"(c) 关态 ($V_g=0, V_d=0.05\\ \\mathrm{{V}}$) 总电流密度 $|J_{{\\mathrm{{tot}}}}|$",
        f"(d) 饱和开态 ($V_g=V_d=0.80\\ \\mathrm{{V}}$) 总电流密度 $|J_{{\\mathrm{{tot}}}}|$",
    ]
    for idx, (ax, fn, ttl) in enumerate(zip(axes.flat, files_4, titles)):
        ax.imshow(load_img(os.path.join(RAW_DIR, fn)))
        ax.set_title(ttl, fontsize=11.5, fontweight="bold", pad=7)
        ax.set_xticks([]); ax.set_yticks([])
        if is_xz:
            add_xz_badge(ax)
        if idx in (1, 3):
            if idx == 1:
                add_colorbar(fig, ax, 1e10, 1e20, r"$n_e\ (\mathrm{cm}^{-3})$", scale="log",
                             ticks=[1e10, 1e12, 1e14, 1e16, 1e18, 1e20])
            else:
                add_colorbar(fig, ax, 1e-2, 1e7, r"$|J_{\mathrm{tot}}|\ (\mathrm{A/cm}^2)$", scale="log",
                             ticks=[1e-2, 1e0, 1e2, 1e4, 1e6, 1e7])
    fig.suptitle(suptitle, fontsize=13.5, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0.01, 1, 0.96])
    save_fig(fig, out_png)


def make_fig15_16():
    make_4panel_off_on(
        "XZ",
        ["raw_n601_xz_off_eden.png", "raw_n601_xz_on_eden.png",
         "raw_n601_xz_off_jtot.png", "raw_n601_xz_on_jtot.png"],
        "fig15_micro_xz_off_vs_on_e_jtot.png",
        "标定态 ($\\Phi_M = 4.33\\ \\mathrm{eV}$) XZ 沟道纵截面：关态 vs 饱和开态同色标电子浓度与总电流密度",
        is_xz=True
    )
    make_4panel_off_on(
        "YZ",
        ["raw_n601_yz_off_eden.png", "raw_n601_yz_on_eden.png",
         "raw_n601_yz_off_jtot.png", "raw_n601_yz_on_jtot.png"],
        "fig16_micro_yz_off_vs_on_e_jtot.png",
        "标定态 ($\\Phi_M = 4.33\\ \\mathrm{eV}$) YZ 栅中心横截面：关态全耗尽 vs 饱和开态三栅强反型导通",
        is_xz=False
    )


def make_fig17():
    # Reuse calibrated WF=4.33 eV n601 singles (crop baked-in top title & bottom internal footer; keep clean single colorbar)
    panels = [
        ("01_onstate_xz_potential.png", "(a) XZ 静电势 ElectrostaticPotential"),
        ("02_onstate_xz_spacecharge.png", "(b) XZ 空间电荷密度 SpaceCharge"),
        ("03_onstate_xz_emobility.png", "(c) XZ 电子迁移率 eMobility"),
        ("04_onstate_yz_eenormal.png", "(d) YZ 界面垂直电场 eENormal"),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(15.5, 10.6), facecolor="white")
    for ax, (fn, ttl) in zip(axes.flat, panels):
        ax.imshow(load_img(os.path.join(E1_SINGLES, fn), crop_top_frac=0.092, crop_bottom_frac=0.055))
        ax.set_title(ttl, fontsize=11.5, fontweight="bold", pad=7)
        ax.set_xticks([]); ax.set_yticks([])
    fig.suptitle("Intel 22 nm 标称单管饱和开态 ($V_g = V_d = 0.80\\ \\mathrm{V}, \\Phi_M = 4.33\\ \\mathrm{eV}$) 四大核心物理场空间分布",
                 fontsize=13.5, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0.01, 1, 0.96])
    save_fig(fig, "fig17_micro_onstate_internal_4fields.png")


def make_fig18():
    panels = [
        ("raw_n601_xz_on_stream.png", "(a) XZ 电子电流密度 $|J_e|$ 与电子流线 ($S$ 右 $\\rightarrow$ $D$ 左)", 1e4, 1e8, r"$|J_e|\ (\mathrm{A/cm}^2)$", "log", [1e4, 1e5, 1e6, 1e7, 1e8], None, True),
        ("raw_n601_xz_on_evel.png", "(b) XZ 电子漂移速度 $v_e$（漏端高场速度饱和）", 0, 1.3e7, r"$v_e\ (\times10^7\ \mathrm{cm/s})$", "linear", [0, 3e6, 6e6, 9e6, 1.2e7, 1.3e7], ["0", "0.3", "0.6", "0.9", "1.2", "1.3"], True),
        ("raw_n601_xz_on_efield.png", "(c) XZ 总电场强度 $|E|$（漏端夹断强场峰）", 1e4, 2e6, r"$|E|\ (\mathrm{V/cm})$", "log", [1e4, 3e4, 1e5, 3e5, 1e6, 2e6], [r"$10^4$", r"$3\times10^4$", r"$10^5$", r"$3\times10^5$", r"$10^6$", r"$2\times10^6$"], True),
        ("raw_n601_yz_on_eden_qzoom.png", "(d) YZ 硅鳍顶部/侧壁量子暗区 $n_e$ 特写（质心内移 0.5–1.0 nm）", 1e15, 8e19, r"$n_e\ (\mathrm{cm}^{-3})$", "log", [1e15, 1e16, 1e17, 1e18, 1e19, 8e19], [r"$10^{15}$", r"$10^{16}$", r"$10^{17}$", r"$10^{18}$", r"$10^{19}$", r"$8\times10^{19}$"], False),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(15.5, 10.6), facecolor="white")
    for idx, (ax, (fn, ttl, vmin, vmax, clbl, sc, tks, tlbls, is_xz)) in enumerate(zip(axes.flat, panels)):
        ax.imshow(load_img(os.path.join(RAW_DIR, fn)))
        ax.set_title(ttl, fontsize=11.3, fontweight="bold", pad=7)
        ax.set_xticks([]); ax.set_yticks([])
        if is_xz:
            add_xz_badge(ax)
        if idx == 0:
            # Overlay clean directional electron streamlines (S right -> D left) across active channel
            for yf in [0.78, 0.68, 0.58, 0.48, 0.38]:
                ax.annotate("", xy=(0.30, yf), xytext=(0.74, yf), xycoords="axes fraction",
                            arrowprops=dict(arrowstyle="-|>,head_width=0.30,head_length=0.45", color="#FFFFFF", lw=1.6, alpha=0.92))
            ax.text(0.52, 0.25, r"$e^-$ 漂移流线：$S$ (右) $\rightarrow$ $D$ (左)", transform=ax.transAxes,
                    ha="center", va="center", fontsize=9.2, fontweight="bold", color="#FFFFFF",
                    bbox=dict(boxstyle="round,pad=0.25", facecolor="#111827", edgecolor="#FFFFFF", alpha=0.80))
        add_colorbar(fig, ax, vmin, vmax, clbl, scale=sc, ticks=tks, tick_labels=tlbls)
    fig.suptitle("Intel 22 nm 标称单管饱和开态载流子输运矢量、速度饱和与量子限域暗区特写",
                 fontsize=13.5, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0.01, 1, 0.96])
    save_fig(fig, "fig18_micro_onstate_transport_quantum_4panel.png")


# ==============================================================================
# FIGS 19-22: Pure Single-Device 4-Terminal AC & RF Figures (n1101 baseline)
# ==============================================================================
def load_ac_detail():
    with open(os.path.join(E4_DIR, "e4_intel22nm_baseline_ac_detail.csv"), "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    lin = [r for r in rows if r["section"] == "CV_Lin_Vd0.05"]
    sat = [r for r in rows if r["section"] == "CV_Sat_Vd0.80"]
    rf = [r for r in rows if r["section"] == "RF_Sat_Vg0.8_Vd0.8"]
    return lin, sat, rf


def make_fig19():
    lin, sat, _ = load_ac_detail()
    vg_l = np.array([float(r["Vg_V"]) for r in lin])
    vg_s = np.array([float(r["Vg_V"]) for r in sat])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.0, 5.8), facecolor="white")
    specs = [
        ("Cgg_aF", "$C_{gg}$ 总栅电容", "#111827", "o", 2.5),
        ("Cgs_aF", "$C_{gs}$ 栅–源电容", "#2563EB", "s", 2.2),
        ("Cgd_aF", "$C_{gd}$ 栅–漏密勒电容", "#DC2626", "^", 2.2),
        ("Cgb_aF", "$C_{gb}$ 栅–衬底电容", "#16A34A", "d", 2.0),
    ]
    for col, lbl, c, mk, lw in specs:
        ax1.plot(vg_l, [float(r[col]) for r in lin], color=c, marker=mk, ms=5.5, lw=lw, label=lbl)
        ax2.plot(vg_s, [float(r[col]) for r in sat], color=c, marker=mk, ms=5.5, lw=lw, label=lbl)

    ax1.annotate("线性区对称分裂 ($V_g=0.80$ V)\n$C_{gg}=73.69\\ \\mathrm{aF}$\n$C_{gs}=36.82 \\approx C_{gd}=35.95\\ \\mathrm{aF}$",
                 xy=(0.80, 36.82), xytext=(0.35, 16), fontsize=8.8, fontweight="bold", color="#1E3A8A",
                 bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#2563EB"),
                 arrowprops=dict(arrowstyle="->", color="#2563EB", lw=1.2))
    ax2.annotate("饱和夹断效应 ($V_g=V_d=0.80$ V)\n$C_{gg}=62.48\\ \\mathrm{aF}$ | $C_{gs}=50.13\\ \\mathrm{aF}$\n密勒 $C_{gd}$ 骤降 $-68.1\\%$ 至 $11.45\\ \\mathrm{aF}$\n$C_{gb}$ 压至 $0.90\\ \\mathrm{aF}$ (1.44%)",
                 xy=(0.80, 11.45), xytext=(0.24, 21), fontsize=8.7, fontweight="bold", color="#B91C1C",
                 bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#DC2626"),
                 arrowprops=dict(arrowstyle="->", color="#DC2626", lw=1.2))

    for ax, ttl in [(ax1, "(a) 线性区 ($V_d = 0.05\\ \\mathrm{V}, f = 1\\ \\mathrm{MHz}$) 四分量 $C\\text{-}V$"),
                    (ax2, "(b) 饱和区 ($V_d = 0.80\\ \\mathrm{V}, f = 1\\ \\mathrm{MHz}$) 四分量 $C\\text{-}V$")]:
        ax.set_xlim(-0.02, 0.83)
        ax.set_ylim(-2, 80)
        ax.set_xlabel("栅源电压 $V_{gs}\\ (\\mathrm{V})$", fontsize=11, fontweight="bold")
        ax.set_ylabel("单鳍小信号电容 $(\\mathrm{aF/fin})$", fontsize=11, fontweight="bold")
        ax.set_title(ttl, fontsize=11.8, fontweight="bold")
        ax.grid(True, ls="--", alpha=0.35)
        ax.legend(loc="upper left", fontsize=9.0, framealpha=0.94)

    fig.suptitle("Intel 22 nm 体硅 nFinFET 线性区与饱和区四端交流小信号 $C\\text{-}V$ 全谱（电容守恒误差 0.0000%）",
                 fontsize=13.2, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0.01, 1, 0.94])
    save_fig(fig, "fig19_ac_cv_4components_lin_vs_sat.png")


def make_fig20():
    _, sat, _ = load_ac_detail()
    vg = np.array([float(r["Vg_V"]) for r in sat])
    cgg = np.array([float(r["Cgg_aF"]) for r in sat])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.0, 5.8), facecolor="white")

    # Left: Parasitic vs intrinsic & 4-terminal stacked bar breakdown
    cats = ["总电容构成\n(饱和开态)", "四端口分量拆解\n(饱和开态)"]
    # Bar 1: Parasitic 25.35 + Intrinsic 37.13 = 62.48
    ax1.bar(0, 25.35, width=0.45, color="#64748B", label="零偏寄生 $C_{\\mathrm{para}}$ (25.35 aF, 40.58%)")
    ax1.bar(0, 37.13, bottom=25.35, width=0.45, color="#3B82F6", label="本征沟道增量 $C_{\\mathrm{int}}$ (37.13 aF, 59.42%)")
    ax1.text(0, 12.6, "寄生 $C_{\\mathrm{para}}$\n25.35 aF\n(40.58%)", ha="center", va="center", color="white", fontweight="bold", fontsize=9.2)
    ax1.text(0, 25.35 + 18.5, "本征 $C_{\\mathrm{int}}$\n37.13 aF\n(59.42%)", ha="center", va="center", color="white", fontweight="bold", fontsize=9.2)
    ax1.text(0, 64.2, "$C_{gg,\\mathrm{sat}} = 62.48\\ \\mathrm{aF}$\n($0.8221\\ \\mathrm{fF}/\\mu\\mathrm{m}$)", ha="center", va="bottom", fontweight="bold", fontsize=9.3)

    # Bar 2: Cgs 50.13 + Cgd 11.45 + Cgb 0.90 = 62.48
    ax1.bar(1, 50.13, width=0.45, color="#2563EB", label="$C_{gs}$ (50.13 aF, 80.24%)")
    ax1.bar(1, 11.45, bottom=50.13, width=0.45, color="#DC2626", label="密勒 $C_{gd}$ (11.45 aF, 18.32%)")
    ax1.bar(1, 0.90, bottom=61.58, width=0.45, color="#16A34A", label="$C_{gb}$ (0.90 aF, 1.44%)")
    ax1.text(1, 25.0, "$C_{gs}$\n50.13 aF\n(80.24%)", ha="center", va="center", color="white", fontweight="bold", fontsize=9.2)
    ax1.text(1, 55.8, "$C_{gd}$ 11.45 (18.3%)", ha="center", va="center", color="white", fontweight="bold", fontsize=8.4)
    ax1.annotate("$C_{gb} = 0.90\\ \\mathrm{aF}$ (1.44%)", xy=(1.22, 62.0), xytext=(1.35, 67.0),
                 fontsize=8.8, fontweight="bold", color="#15803D",
                 arrowprops=dict(arrowstyle="->", color="#15803D", lw=1.2))
    ax1.set_xticks([0, 1])
    ax1.set_xticklabels(cats, fontsize=10.5, fontweight="bold")
    ax1.set_xlim(-0.5, 1.98)
    ax1.set_ylim(0, 76)
    ax1.set_ylabel("单鳍栅电容 $(\\mathrm{aF/fin})$", fontsize=11, fontweight="bold")
    ax1.set_title("(a) 饱和开态寄生/本征结构与四端电容占比拆解", fontsize=11.6, fontweight="bold")
    ax1.grid(True, axis="y", ls="--", alpha=0.35)

    # Right: Shaded charge integral Qg vs rectangle Cgg_on * Vdd
    ax2.plot(vg, cgg, color="#111827", lw=2.5, marker="o", ms=5.5, label="饱和 $C_{gg}(V_g)$ 实测曲线")
    ax2.fill_between(vg, 0, cgg, color="#93C5FD", alpha=0.48, label="积分栅电荷 $Q_g = \\int_0^{0.8} C_{gg}\\,dV_g = 36.34\\ \\mathrm{aC}$")
    ax2.axhline(62.478, color="#DC2626", ls="--", lw=1.8, label="点值矩形 $C_{gg,\\mathrm{on}} V_{dd} = 49.98\\ \\mathrm{aC}$")
    ax2.fill_between(vg, cgg, 62.478, color="#FCA5A5", alpha=0.25, label="点值高估差额 ($+37.5\\%$)")
    ax2.text(0.42, 18.0,
             "$\\tau_Q = Q_g / I_{\\mathrm{on}} = 0.5556\\ \\mathrm{ps}$\n"
             "$\\tau_{CV/I} = C_{gg,\\mathrm{on}} V_{dd} / I_{\\mathrm{on}} = 0.7642\\ \\mathrm{ps}$\n"
             "（电荷积分精准剔除亚阈值低电容区高估）",
             ha="center", va="center", fontsize=9.0, fontweight="bold", color="#1E3A8A",
             bbox=dict(boxstyle="round,pad=0.35", fc="white", ec="#2563EB", alpha=0.95))
    ax2.set_xlim(0, 0.80)
    ax2.set_ylim(0, 75)
    ax2.set_xlabel("栅源电压 $V_{gs}\\ (\\mathrm{V})$", fontsize=11, fontweight="bold")
    ax2.set_ylabel("总栅电容 $C_{gg}\\ (\\mathrm{aF/fin})$", fontsize=11, fontweight="bold")
    ax2.set_title("(b) 栅电荷积分 $Q_g$ 与点值延迟 $\\tau_{CV/I}$ 物理差异示意", fontsize=11.6, fontweight="bold")
    ax2.grid(True, ls="--", alpha=0.35)
    ax2.legend(loc="upper left", fontsize=8.6, framealpha=0.94)

    fig.suptitle("Intel 22 nm 体硅 nFinFET 寄生/本征电容分解与动态开关电荷积分机理", fontsize=13.4, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0.01, 1, 0.94])
    save_fig(fig, "fig20_ac_parasitic_and_charge_integral.png")


def make_fig21():
    _, _, rf = load_ac_detail()
    freq = np.array([float(r["Freq_GHz"]) for r in rf])
    ydg = np.array([float(r["Ydg_mag_uS"]) for r in rf])
    ygg = np.array([float(r["Ygg_mag_uS"]) for r in rf])
    gm_f = np.array([float(r["gm_uS"]) for r in rf])
    cgg_f = np.array([float(r["Cgg_aF"]) for r in rf])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.0, 5.8), facecolor="white")

    # Left: |Ydg| & |Ygg| Bode
    ax1.loglog(freq, ydg, color="#2563EB", lw=2.4, marker="o", ms=5.5, label="$|Y_{dg}(f)|$ 跨导导纳幅值")
    ax1.loglog(freq, ygg, color="#DC2626", lw=2.4, marker="s", ms=5.5, label="$|Y_{gg}(f)|$ 输入导纳幅值")
    ax1.axvspan(1, 100, color="#EFF6FF", alpha=0.55, zorder=0)
    ax1.axvline(415.94, color="#16A34A", ls="--", lw=1.6, label="$|Y_{dg}| = |Y_{gg}|$ 交点 ($f_T = 415.94\\ \\mathrm{GHz}$)")
    ax1.text(10, 220, "1–100 GHz 严格准静态平台\n$|Y_{dg}| \\approx 145.5\\ \\mu\\mathrm{S}$",
             ha="center", fontsize=9.0, fontweight="bold", color="#1E3A8A",
             bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#3B82F6"))
    ax1.set_xlim(1, 1000)
    ax1.set_ylim(0.3, 600)
    ax1.set_xlabel("交流频率 $f\\ (\\mathrm{GHz})$", fontsize=11, fontweight="bold")
    ax1.set_ylabel("导纳幅值 $(\\mu\\mathrm{S/fin})$", fontsize=11, fontweight="bold")
    ax1.set_title("(a) 1 GHz $\\rightarrow$ 1 THz 导纳矩阵幅值频响 $|Y_{dg}|$ 与 $|Y_{gg}|$", fontsize=11.6, fontweight="bold")
    ax1.grid(True, which="both", ls="--", alpha=0.35)
    ax1.legend(loc="lower right", fontsize=9.0, framealpha=0.94)

    # Right: gm(f) & Cgg(f) non-quasi-static dispersion
    ax2r = ax2.twinx()
    l1, = ax2.semilogx(freq, gm_f, color="#2563EB", lw=2.4, marker="o", ms=5.5, label="有效高频跨导 $\\mathrm{Re}(Y_{dg}) = g_m(f)$")
    l2, = ax2r.semilogx(freq, cgg_f, color="#DC2626", lw=2.4, marker="^", ms=5.5, label="有效高频总栅电容 $C_{gg}(f)$")
    ax2.axvspan(300, 1000, color="#FEF2F2", alpha=0.65, zorder=0)
    ax2r.annotate(f"非准静态沟道渡越回落\n$C_{{gg}}$: 62.48 $\\rightarrow$ {cgg_f[-1]:.2f} aF (-14.1%)",
                  xy=(1000, cgg_f[-1]), xytext=(35, 54.5), fontsize=8.9, fontweight="bold", color="#B91C1C",
                  bbox=dict(boxstyle="round,pad=0.28", fc="white", ec="#DC2626"),
                  arrowprops=dict(arrowstyle="->", color="#DC2626", lw=1.2))
    ax2.set_xlim(1, 1000)
    ax2.set_ylim(45, 162)
    ax2r.set_ylim(50, 66)
    ax2.set_xlabel("交流频率 $f\\ (\\mathrm{GHz})$", fontsize=11, fontweight="bold")
    ax2.set_ylabel("有效高频跨导 $g_m(f)\\ (\\mu\\mathrm{S/fin})$", fontsize=11, fontweight="bold", color="#1D4ED8")
    ax2r.set_ylabel("有效高频总栅电容 $C_{gg}(f)\\ (\\mathrm{aF/fin})$", fontsize=11, fontweight="bold", color="#B91C1C")
    ax2.set_title("(b) 有效高频跨导 $g_m(f)$ 与总栅电容 $C_{gg}(f)$ 非准静态频散", fontsize=11.6, fontweight="bold")
    ax2.grid(True, which="both", ls="--", alpha=0.35)
    ax2.legend([l1, l2], [l1.get_label(), l2.get_label()], loc="lower left", fontsize=9.0, framealpha=0.94)

    fig.suptitle("Intel 22 nm 体硅 nFinFET 饱和开态高频导纳频散与非准静态效应 ($V_g = V_d = 0.80\\ \\mathrm{V}$)",
                 fontsize=13.3, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0.01, 1, 0.94])
    save_fig(fig, "fig21_ac_highfreq_admittance_dispersion.png")


def make_fig22():
    _, _, rf = load_ac_detail()
    freq = np.array([float(r["Freq_GHz"]) for r in rf])
    h21_db = np.array([float(r["h21_dB"]) for r in rf])

    fig = plt.figure(figsize=(15.2, 5.9), facecolor="white")
    gs = fig.add_gridspec(1, 2, width_ratios=[1.15, 1.0], wspace=0.18)

    # Left: |h21| Bode plot
    ax1 = fig.add_subplot(gs[0, 0])
    f_qs = np.logspace(0, 3, 200)
    h21_qs_db = 20.0 * np.log10(370.69 / f_qs)
    ax1.semilogx(freq, h21_db, color="#DC2626", lw=2.5, marker="o", ms=5.8, label="全频小信号实测 $20\\log_{10}|h_{21}(f)|$")
    ax1.semilogx(f_qs, h21_qs_db, color="#2563EB", lw=1.8, ls="--", label="$-20\\ \\mathrm{dB/dec}$ 准静态渐近线 ($f_{T,\\mathrm{qs}} = 370.69\\ \\mathrm{GHz}$)")
    ax1.axhline(0.0, color="#111827", lw=1.3, ls=":")
    ax1.plot(415.94, 0.0, "*", color="#16A34A", ms=14, zorder=6, label="0 dB 截止频率 $f_T = 415.94\\ \\mathrm{GHz}$")
    ax1.annotate("$f_T = 415.94\\ \\mathrm{GHz}$\n(斜率 $-16.25\\ \\mathrm{dB/dec}$)",
                 xy=(415.94, 0.0), xytext=(45, 12), fontsize=9.3, fontweight="bold", color="#15803D",
                 bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#16A34A"),
                 arrowprops=dict(arrowstyle="->", color="#16A34A", lw=1.4))
    ax1.annotate("$f_{T,\\mathrm{qs}} = 370.69\\ \\mathrm{GHz}$",
                 xy=(370.69, 0.0), xytext=(42, -10.5), fontsize=9.0, fontweight="bold", color="#1D4ED8",
                 bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#2563EB"),
                 arrowprops=dict(arrowstyle="->", color="#2563EB", lw=1.2))
    ax1.set_xlim(1, 1000)
    ax1.set_ylim(-14, 56)
    ax1.set_xlabel("交流频率 $f\\ (\\mathrm{GHz})$", fontsize=11, fontweight="bold")
    ax1.set_ylabel("输出短路电流增益 $20\\log_{10}|h_{21}(f)|\\ (\\mathrm{dB})$", fontsize=11, fontweight="bold")
    ax1.set_title("(a) 短路电流增益 $|h_{21}(f)|$ 波特图与截止频率 $f_T$ 提取", fontsize=11.8, fontweight="bold")
    ax1.grid(True, which="both", ls="--", alpha=0.35)
    ax1.legend(loc="upper right", fontsize=8.8, framealpha=0.94)

    # Right: Clean IEEE-style academic three-line data summary table (zero colorful cards)
    ax2 = fig.add_subplot(gs[0, 1])
    ax2.set_xlim(0, 10)
    ax2.set_ylim(0, 10)
    ax2.axis("off")
    ax2.set_title("(b) Intel 22 nm 标称单管动态开关与高频核心 FoM 汇总", fontsize=11.8, fontweight="bold")

    # Three-line academic table geometry
    y_top = 8.95
    y_hdr = 7.95
    y_bot = 1.05
    ax2.plot([0.15, 9.85], [y_top, y_top], color="#111827", lw=1.8)
    ax2.plot([0.15, 9.85], [y_hdr, y_hdr], color="#111827", lw=1.0)
    ax2.plot([0.15, 9.85], [y_bot, y_bot], color="#111827", lw=1.8)

    # Column headers
    ax2.text(0.30, 8.45, "性能指标", ha="left", va="center", fontsize=10.2, fontweight="bold", color="#111827")
    ax2.text(5.25, 8.45, "标称单鳍值", ha="center", va="center", fontsize=10.2, fontweight="bold", color="#111827")
    ax2.text(9.70, 8.45, "归一化 / 备注", ha="right", va="center", fontsize=10.2, fontweight="bold", color="#111827")

    rows = [
        ("零偏寄生电容 $C_{\\mathrm{para}}$", "25.35 aF/fin", "0.3336 fF/μm (占比 40.58%)"),
        ("饱和总栅电容 $C_{gg,\\mathrm{sat}}$", "62.48 aF/fin", "0.8221 fF/μm (守恒 0.0000%)"),
        ("饱和密勒电容 $C_{gd}$", "11.45 aF/fin", "密勒比 18.32% ($C_{gb}$ 1.44%)"),
        ("点值延迟 $\\tau_{CV/I}$", "0.7642 ps", "0.7795 ps (等漏电口径)"),
        ("电荷积分延迟 $\\tau_Q$", "0.5556 ps", "0.5667 ps ($Q_g = 36.34$ aC)"),
        ("动态开关能耗 $E_{\\mathrm{dyn}}$", "19.993 aJ/fin", "0.2631 fJ/μm ($V_{dd}=0.80$ V)"),
        ("能量–延迟积 EDP", "15.278 aJ·ps", "11.108 aJ·ps (积分口径)"),
        ("截止频率 $f_T$", "415.94 GHz", "准静态 $f_{T,\\mathrm{qs}} = 370.69$ GHz"),
    ]
    n_rows = len(rows)
    row_h = (y_hdr - y_bot) / n_rows
    for idx, (name, val, note) in enumerate(rows):
        yc = y_hdr - (idx + 0.5) * row_h
        if idx > 0:
            ys = y_hdr - idx * row_h
            ax2.plot([0.15, 9.85], [ys, ys], color="#E5E7EB", lw=0.7)
        ax2.text(0.30, yc, name, ha="left", va="center", fontsize=9.4, color="#111827")
        ax2.text(5.25, yc, val, ha="center", va="center", fontsize=9.8, fontweight="bold", color="#111827")
        ax2.text(9.70, yc, note, ha="right", va="center", fontsize=8.8, color="#374151")

    ax2.text(0.15, 0.45, "注：$W_{\\mathrm{eff}} = 76\\ \\mathrm{nm}$，$I_{\\mathrm{on,sat}} = 65.41\\ \\mu\\mathrm{A/fin}$，DC–AC 跨导偏差 $+0.07\\%$。",
             ha="left", va="center", fontsize=8.5, color="#4B5563")

    fig.suptitle("Intel 22 nm 体硅 nFinFET 高频截止频率 $f_T$ 提取与动态电路综合性能总览",
                 fontsize=13.5, fontweight="bold", y=0.99)
    save_fig(fig, "fig22_ac_h21_bode_ft_and_fom_summary.png")


def main():
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        make_fig01()
        make_figs02_05()
        make_fig06()
        make_fig07()
        make_fig08()
        make_fig09()
        make_fig10()
        make_fig11()
        make_fig12()
        make_fig13()
        make_fig14()
        make_fig15_16()
        make_fig17()
        make_fig18()
        make_fig19()
        make_fig20()
        make_fig21()
        make_fig22()
        glyph_warns = [str(x.message) for x in w if "glyph" in str(x.message).lower() or "missing" in str(x.message).lower()]
        print(f"ALL_22_FIGURES_GENERATED | GLYPH_WARNINGS={len(glyph_warns)}")
        for gw in glyph_warns[:10]:
            print("WARN:", gw)


if __name__ == "__main__":
    main()
