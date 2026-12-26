# 05_migration_diffs — `vH-2013.03` → `vW-2024.09` 可审计迁移补丁说明

本目录保存原始 `SOTON/400301`（`22nm_FinFET_Id_Vg.gzp`，面向 Sentaurus TCAD `vH-2013.03`）与本工程 `vW-2024.09` 定版源码之间的标准 Unified Diff 补丁，确保每一处工程改动均有据可查、可审计、可复现。

## 补丁文件与修改对照表

| 补丁文件 | Hunk 数 | 核心变更摘要 | 物理依据与排坑出处 |
| :--- | :---: | :--- | :--- |
| `sprocess_fps_2013_to_2024.diff` | 17 | ① `n39` 刻蚀/CMP/侧墙局部关闭 `EtchDepoRelax` 并在全部 `Mechanics` 完成后开启 `boxmethod`/`CoplanarityAngle 179`/`SliverAngle 170`；② 将 `Domain=TN` 下无用的 `TP` 光刻与去胶块包入 `#if @[ string match @Domain@ "TP" ]@`；③ `n47` 废弃语法 `struct bndfile=` 替换为 `struct tdr.bnd=`；④ `Device_FINS` 深部自适应下界由 `$HFin+0.01`（`44 nm`）放宽至 `$HFin+0.025`（`59 nm`）；⑤ `math numThreads` 规整（2D 段 `1`、3D 段 `4`）；⑥ 支持 `HaloDose=0` 条件编译、动态 `STI_3D min=`、高鳍 `HexaPrism` 宽厚比保护、`TopRelaxedNodeCoord` 动态联动与 `SiliconAngle=90°` `type=anisotropic` 垂直刻蚀防奇点 | `DEBUG_LOG` 问题 23、24、30、34、36、37、38 |
| `sdevice_des_2013_to_2024.diff` | 4 | ① `Grid`/`Piezo` 直连均匀 `n@node|sprocess@_fps.tdr`；② 栅功函数标定由 `4.20 eV` 调整为 `4.33 eV`（对齐 Intel 22 nm HP 关态漏电靶标）；③ 已合并的 `Physics (region= "SMTPocket_1")` 修正为 `Physics (material= "Silicon")`；④ 求解器锁定 `method= ILS`、`Number_Of_Threads= 4` | `DEBUG_LOG` 问题 25、26、33、36 |
| `Si_par_2013_to_2024.diff` | 1 | 按博士论文 §6.1（p. 78 & Table C.7）在 `Si.par` 末尾补齐 `vW-2024.09` `Lombardi(AutoOrientation)` 必需的 `EnormalDependence "100"` / `"110"` / `"111"` 参数集，且全晶向统一采用原作者标定的 `[100]` 迁移率参数 | `DEBUG_LOG` 问题 25、26 |

## 审计方法

可在 Linux 或 Git Bash 中使用以下命令查看任意补丁详情：

```bash
git diff --no-index --stat a/2013_orig b/2024_final
less 05_migration_diffs/sprocess_fps_2013_to_2024.diff
```
