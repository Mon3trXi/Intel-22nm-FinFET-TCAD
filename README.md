# Intel 22 nm Bulk nFinFET — Sentaurus TCAD (`vW-2024.09`) Reproducible Source Repository

本仓库为 **Intel 22 nm 体硅 nFinFET 全三维工艺建模、直流电学标定、掺杂/几何参数化优化与四端 Mixed-Mode 交流小信号仿真** 的完整、自包含、可复现工程源码库（Sentaurus TCAD `vW-2024.09`）。

> **学术溯源与致谢**：22 nm 工艺基准骨架溯源于 Auth et al. (*VLSI Technology* 2012)、Jan et al. (*IEDM* 2012) 及 University of Southampton 公开基准数据集 Chatzikyriakou et al. (*NIMB* 2017 / PhD Thesis / DOI: `10.5258/SOTON/400301`)，本仓库在其基础上完成了 `vH-2013.03 → vW-2024.09` 全链路迁移修复、`[100]` 晶向参数统一、`59 nm` 深部网格优化、$\Phi_M = 4.33\text{ eV}$ HP 标定、4 方程 Mixed-Mode 交流小信号建模以及 14 行 88 节点原生 SWB 参数树扩展。

---

## 核心结果图解（Visual Highlights）

### 1. 五阶段三维工艺路线与标称几何设计规范
采用 1/4 对称胞元完成 88° 梯形硅鳍、$-500\text{ MPa}$ STI 浅槽隔离、三步硼阱/PTS 注入、$\text{EOT}=0.91\text{ nm}$ 高 $k$ 金属栅、四向 $30^\circ$ Halo 晕环与菱形抬升 Si:C 源漏外延（沟道单轴拉应力 $S_{xx}=+196\text{ MPa}$）全流程建模：

![Intel 22 nm 工艺路线与几何规范](./docs/figures/fig01_intel22nm_process_flow_and_cell_schematic.png)

### 2. 阶段五三维成品结构（实心 STI / 半透明 STI / 剥离露鳍三联视角）
双次镜像还原完整单鳍三维体硅 FinFET，清晰呈现三面环栅、偏移/主侧墙、菱形抬升源漏与亚鳍穿通阻挡区：

![三维成品三联视角](./docs/figures/fig06_stage5_3d_final_structure_3views.png)

### 3. 三维贴体四面体网格深度特写
整鳍网格含 `162,272` 顶点 / `961,452` 单元（`0` 非 Delaunay 体单元），硅/栅氧界面实施 `0.2 nm / 1.1×` 渐扩加密，亚鳍自适应下界延伸至 `59 nm`：

![三维贴体网格特写](./docs/figures/fig07_3d_mesh_curved_top_and_channel.png)

### 4. Intel 22 nm 标称直流转移特性（$\Phi_M = 4.33\text{ eV}$）
精准对齐 Intel 22 nm HP 关态漏电窗口：$V_{\text{th,cc}} = 0.1815 / 0.1642\text{ V}$、$\text{DIBL} = 23.04\text{ mV/V}$、$SS_{\min} = 65.12 / 65.91\text{ mV/dec}$、$I_{\text{off}} = 7.281 / 13.611\text{ nA/}\mu\text{m}$、$I_{\text{on,sat}} = 0.8606\text{ mA/}\mu\text{m}$（开关比 $6.32\times 10^4$）：

![直流转移特性](./docs/figures/fig10_dc_idvg_transfer_clean.png)

### 5. 饱和开态载流子输运矢量、速度饱和与密度梯度量子暗区
XZ 纵截面展示源→漏电子流线、漏端速度饱和与 $0.945\text{ MV/cm}$ 强场峰；YZ 露鳍放大直观呈现 Density-Gradient 量子势诱导的 `0.5–1.0 nm` 界面量子暗区与电荷质心内移：

![饱和开态输运与量子暗区](./docs/figures/fig18_micro_onstate_transport_quantum_4panel.png)

### 6. 四端 Mixed-Mode 交流高频特性与动态开关 FoM 总览
含空穴 4 方程复数 AC 求解实现 `0.0000%` 电容守恒，实测寄生占比 `40.58%`、饱和密勒比 `18.32%`、$\tau_{\text{CV/I}} = 0.7642\text{ ps}$、$\tau_Q = 0.5556\text{ ps}$、$E_{\text{dyn}} = 19.993\text{ aJ/fin}$、全频实测截止频率 $f_T = 415.94\text{ GHz}$：

![高频截止频率与动态 FoM 总览](./docs/figures/fig22_ac_h21_bode_ft_and_fom_summary.png)

---

## 目录树总览

```text
source_repo/
├── README.md                                  # 本说明文档：总览、复现指南、SWB 索引与编码铁律
├── MANIFEST.json                              # 全库文件清单（字节数、SHA-256、编码/ASCII/LF 校验标记）
├── .gitignore                                 # 忽略二进制大文件 (.tdr/.plt/.sav) 与运行时临时文件
├── .gitattributes                             # 强制所有 TCAD/Python/Markdown 文本使用 Unix LF
├── 01_intel_22nm_finfet_swb/                  # 【核心可运行版】100% 7-bit ASCII + LF，与远端工程 SHA-256 逐字节一致
│   ├── README.md                              # 两种 Linux 上机复现指南（单管主链 vs 全 14 行 DOE）
│   ├── sprocess_fps.cmd                       # 五阶段全三维体硅 FinFET 工艺定版源码
│   ├── sdevice_des.cmd                        # 直流 Id-Vg 定版源码（WF=4.33 eV、DG 量子修正、Piezo、4 线程 ILS）
│   ├── sdevice_ac_des.cmd                     # 四端 Mixed-Mode 4 方程交流小信号源码（C-V + 1 GHz–1 THz fT）
│   ├── gtree.dat / gvars.dat / gexec.cmd / gscens.dat  # 原生 SWB 14 行 88 节点拓扑与执行配置
│   ├── datexcodes.txt                         # 项目级 DATEX 定义（含 STIOxide）
│   ├── FinSRAM.gds / FinSRAM_lyt.mac / FinSRAM_mkp.mac # 1/4 对称胞元版图与掩模投影宏
│   └── sdevice.par / Si.par / Ox.par / HfO2.par        # 平铺材料参数库（保持 #include 相对路径开箱即用）
├── 02_annotated_cn_study/                     # 【中文精讲学习版】严禁直接上机运行；去注释后与运行版 100% 逐行等价
│   ├── sprocess_fps_annotated_cn.cmd
│   ├── sdevice_dc_annotated_cn.cmd
│   └── sdevice_ac_annotated_cn.cmd
├── 03_sde_30nm_baseline/                      # 【先验 30 nm SDE/SDevice 基线与 2D SProcess 模板镜像】
│   ├── sde_dvs_runnable_en.cmd / sde_dvs_annotated_cn.cmd
│   ├── sdevice_des_runnable_en.cmd / sdevice_des_annotated_cn.cmd
│   └── sprocess_template_runnable_en.cmd / sprocess_template_annotated_cn.cmd
├── 04_postprocess_and_viz/                    # 【纯标准库提取、SVisual 无头 Tcl 模板与专著绘图工具箱】
│   ├── extract_idvg.py                        # DF-ISE .plt 转移特性与等漏电电流提取
│   ├── extract_idvd.py                        # 输出特性族提取（自动过滤链式升压尾段）
│   ├── extract_ac.py                          # 四端 Mixed-Mode AC 电容守恒、τ_CV/I、τ_Q、EDP 与 fT 提取
│   ├── svisual_export_2d_fields.tcl           # SVisual W-2024.09 无头 2D 物理场导出模板（纯 ASCII+LF）
│   ├── svisual_export_3d_structure.tcl        # SVisual W-2024.09 无头 3D 结构/半透明 STI 模板（纯 ASCII+LF）
│   ├── svisual_export_1d_cuts.tcl             # SVisual W-2024.09 无头 1D Cut A/B 导出模板（纯 ASCII+LF）
│   └── plot_intel22nm_monograph.py            # 一键复现 Intel 22 nm 单管专著报告全部 22 幅高清图
└── 05_migration_diffs/                        # 【vH-2013.03 → vW-2024.09 可审计补丁】
    ├── README.md
    ├── sprocess_fps_2013_to_2024.diff
    ├── sdevice_des_2013_to_2024.diff
    └── Si_par_2013_to_2024.diff
```

---

## Linux 一键复现指南（Intel 22 nm 标称单管）

```bash
# 1. 复制纯净运行版源码至 $STDB
mkdir -p "$STDB/FinFET_22nm_Repro"
cp -a 01_intel_22nm_finfet_swb/* "$STDB/FinFET_22nm_Repro/"
cd "$STDB/FinFET_22nm_Repro"

# 2. 预处理与纯语法校验（注意：SProcess 纯语法检查必须用 -s，禁用 -n）
spp -i
sprocess -s pp15_fps.cmd

# 3. 串行执行行 1 Intel 22 nm 原版标称单管（工艺 5 段 → 直流 → 交流）
gsub -n "15 23 31 39 47"
gsub -n "601"
gsub -n "1101"

# 4. 本地 Python 后处理提取（纯标准库，无需额外第三方依赖）
python3 extract_idvg.py --weff 0.076 --lgate 0.030 --iso-ioff 10 --vov 0.6 \
    IdVg_VdLin_n601_des.plt IdVg_VdSat_n601_des.plt
python3 extract_ac.py --weff 0.076 --vdd 0.80 \
    --cv-lin ac_cv_lin_n1101_ac_des.plt \
    --cv-sat ac_cv_sat_n1101_ac_des.plt \
    --ft-sat ac_ft_sat_n1101_ac_des.plt \
    --idvg-sat IdVg_VdSat_n601_des.plt
```

---

## 原生 SWB 14 行 88 节点参数树索引

| 行号 | 构型说明 | `SiliconAngle` (`°`) | `HFin` (`μm`) | `HaloDose` (`cm^-2`) | `VtDose` (`cm^-2`) | `sprocess` 节点链 | DC 节点 | AC 节点 |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | Intel 22 nm 原版标称基线 | `88` | `0.034` | `8e12` | `1e13` | `n15→n23→n31→n39→n47` | `n601`, `n602` | `n1101` |
| 2–4 | `VtDose` 阱/PTS 扫描 | `88` | `0.034` | `8e12` | `3e12 / 2e13 / 5e13` | `n611–615`, `n621–625`, `n631–635` | `n619`, `n629`, `n639` | `--` |
| 5–7 | `HaloDose` 晕环扫描 | `88` | `0.034` | `0 / 4e12 / 1.6e13` | `1e13` | `n711–715`, `n721–725`, `n731–735` | `n719`, `n729`, `n739` | `--` |
| 8–10 | `HFin` 鳍高扫描 | `88` | `0.026 / 0.042 / 0.050` | `8e12` | `1e13` | `n811–815`, `n821–825`, `n831–835` | `n819`, `n829`, `n839` | `--` |
| 11–13 | `SiliconAngle` 倾角扫描 | `84 / 86 / 90` | `0.034` | `8e12` | `1e13` | `n911–915`, `n921–925`, `n931–935` | `n919`, `n929`, `n939` | `n1113` (行 13) |
| 14 | 协同最优构型 | `90` | `0.042` | `4e12` | `1e13` | `n1011→n1015` | `n1019` | `n1114` |

---

## 编码与维护铁律

1. **纯 ASCII + LF 上机铁律**：`01_intel_22nm_finfet_swb/` 全部运行脚本与配置文件、`03_sde_30nm_baseline/*_runnable_en.cmd`、`04_postprocess_and_viz/*.tcl` 均严格保持 **100% 7-bit ASCII + Unix LF (`\n`)**；
2. **中英文双版本严格隔离**：`02_annotated_cn_study/` 仅供本地精读学习，严禁直接传入 Linux Sentaurus 运行；其非注释指令行经程序化去注释校验与运行版 **100% 逐行等价**；
3. **可审计校验**：全库所有文件的真实字节数、SHA-256 哈希与编码标记均记录于 [`MANIFEST.json`](./MANIFEST.json)。
