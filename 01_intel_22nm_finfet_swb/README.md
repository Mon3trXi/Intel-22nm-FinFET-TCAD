# 01_intel_22nm_finfet_swb — Intel 22 nm Bulk nFinFET Runnable SWB Source (`vW-2024.09`)

本目录包含从已验证闭环的 `/home/tcad/STDB/FinFET_22nm_DOE` 只读提取的完整、纯净、可直接在 Linux Sentaurus TCAD `vW-2024.09` 上机运行的 SWB 工程源码（不含大体积二进制 `.tdr`/`.plt` 输出）。

> **编码与目录结构铁律**：
> 1. 目录内全部 14 个纯文本工程文件均为 **100% 7-bit ASCII + Unix LF (`\n`)**，与远端仿真工程逐字节 SHA-256 一致；
> 2. 全部材料参数文件（`sdevice.par`、`Si.par`、`Ox.par`、`HfO2.par`）严格保持**平铺同级目录**，与 `sdevice.par` 中的 `#include "Si.par"` / `#include "Ox.par"` / `#include "HfO2.par"` 相对路径 100% 一致，切勿挪入子目录破坏预处理引用。

## 文件清单

| 文件名 | 角色说明 |
| :--- | :--- |
| `sprocess_fps.cmd` | 五阶段全三维体硅 FinFET 工艺脚本（`Domain → Poly → Ext → SD → DeviceMesh`，含 `59 nm` 深部自适应网格、`TP` 分支门控、`STI_3D` 动态化与 `90°` 垂直刻蚀兼容） |
| `sdevice_des.cmd` | 直流电学仿真脚本（$\Phi_M = 4.33\text{ eV}$、Density-Gradient 电子量子势、PhuMob + `[100]` Lombardi + Piezo、4 线程 ILS） |
| `sdevice_ac_des.cmd` | 四端 Mixed-Mode 复数交流小信号脚本（`Device` + `System` + `Node/Exclude` + `Blocked/ILS(set=2)` + 4 方程含 `Hole` 保证体硅电容守恒） |
| `gtree.dat` / `gvars.dat` / `gexec.cmd` / `gscens.dat` | 原生 SWB 14 行 88 节点参数树拓扑与执行映射定义 |
| `datexcodes.txt` | 项目级 DATEX 自定义材料定义（包含 `STIOxide`） |
| `FinSRAM.gds` / `FinSRAM_lyt.mac` / `FinSRAM_mkp.mac` | 22 nm 1/4 对称胞元版图 GDS 及 ICWBEV 掩模投影宏 |
| `sdevice.par` / `Si.par` / `Ox.par` / `HfO2.par` | 器件材料参数库（`Si.par` 已按博士论文 §6.1 统一为 `[100]`-only `EnormalDependence`） |

## Linux 上机复现方式

### 方式一：仅运行 Intel 22 nm 原版标称单管主链（推荐快速复现）
标称参数：`SiliconAngle = 88°`、`HFin = 0.034 μm`、`HaloDose = 8e12 cm^-2`、`VtDose = 1e13 cm^-2`、`WF = 4.33 eV`。

```bash
# 1. 将本目录整体拷贝至 Linux $STDB 下（目录名勿含空格或中文）
mkdir -p $STDB/FinFET_22nm_Repro
cp -a 01_intel_22nm_finfet_swb/* $STDB/FinFET_22nm_Repro/
cd $STDB/FinFET_22nm_Repro

# 2. SWB 预处理并做纯语法预检（注意：纯语法校验必须用 -s，严禁使用 -n！）
spp -i
sprocess -s pp15_fps.cmd

# 3. 严格单节点串行运行行 1 标称工艺 + 直流 Id-Vg + 交流 AC 主链
gsub -n "15 23 31 39 47"
gsub -n "601"
gsub -n "1101"
```

### 方式二：完整 14 行 88 节点 SWB DOE 树导入
将目录拷贝至 `$STDB/FinFET_22nm_DOE_Repro` 后执行 `spp -i`，随后启动 `swb &` 打开工程即可在 GUI 中查看完整 14 行参数树，并按需右键或 `gsub -n <node_list>` 串行执行目标行。

> **算力与内存建议**：整鳍镜像后标称网格为 `162,272` 顶点 / `961,452` 单元，`sdevice_des.cmd` 与 `sdevice_ac_des.cmd` 已默认锁定 `Number_Of_Threads = 4`。建议单节点严格串行执行，避免并行争抢内存。
