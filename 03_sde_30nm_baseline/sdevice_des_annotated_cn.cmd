* =====================================================================
* 【重要提示】本文件仅作学习阅读使用，请勿直接导入 Linux SDevice 运行
* （避免中文编码与全角字符问题）；上机运行请使用同目录 sdevice_des_runnable_en.cmd
* =====================================================================
* Stage 5A: 3D 30nm NMOS FinFET 线性区 Id-Vg 仿真中文精讲版（SWB SDevice）
* 输入网格：n@node|sde@_msh.tdr（290,989 单元，~5.3 万顶点，全界面保形 Offset）
* 偏置条件：Vds = 0.05 V，Vgs = 0.00 -> 1.00 V
* 控参分支：SWB 参数 @UseQuantum@（0 = 经典漂移-扩散基线，1 = Density-Gradient 量子限制）
* 语法铁律：SDevice 注释行首必须用 '*'（不可误用 '-'），保存前核对括号与 #if/#endif 配对
* =====================================================================

* -------------------- 第 1 段：集中参数区（Preprocessor） ------------
* 【工程规范】将偏压、功函数、温度与线程数集中置顶定义，便于统一微调。
* 【重要避坑】C 风格 #define 宏仅用于文本数值替换；若要在 #if 条件中按 SWB 分支切换，
* 必须使用 SWB 宏参数 @UseQuantum@（不可用 #define _UseQuantum_，SWB 预处理器不识别）。
#define _Vds_         0.05     /* 线性区漏极固定偏压 Vds (V) */
#define _VgsStart_    0.00     /* 栅极扫描起始偏压 (V) */
#define _VgsEnd_      1.00     /* 栅极扫描终止偏压 (V) */
#define _GateWF_      4.55     /* 金属栅功函数 (eV)，调节阈值电压 Vth */
#define _Temp_        300.0    /* 晶格环境温度 (K)，对应等温仿真 */
#define _Threads_     4        /* 并行线程数：16 vCPU / 11 GB RAM 实测甜点区，避免 16 核同步开销与 license 限制 */

* -------------------- 第 2 段：文件 I/O（SWB 宏自动接力） ------------
* 通过 SWB 占位宏自动关联上下游节点文件，无需手写 n1_msh.tdr 等硬编码路径：
*   Grid    : 读取上一级 SDE 节点输出的三维网格与掺杂文件（如 n1_msh.tdr）
*   Plot    : 输出器件内部三维场分布文件（n@node@_des.tdr）
*   Current : 输出默认阶段端口电压-电流曲线文件（*_des.plt）
*   Output  : 输出牛顿迭代与 ILS 收敛日志（n@node@_des.log / .out）
File {
  Grid    = "@tdr@"
  Plot    = "@tdrdat@"
  Current = "@plot@"
  Output  = "@log@"
}

* -------------------- 第 3 段：电极边界条件（与 SDE 名称严格一致） ----
* 电极名必须与 sde_dvs.cmd 中绑定的 4 个 contact 名称逐字母一致；
* 初始全部置 0.0 V，确保 Step 1 在零偏热平衡下完成冷启动收敛。
Electrode {
  { Name="source"    Voltage=0.0 }
  { Name="drain"     Voltage=0.0 }
  { Name="substrate" Voltage=0.0 }
  { Name="gate"      Voltage=0.0 Workfunction=_GateWF_ }
}

* -------------------- 第 4 段：物理模型区（全局 + 分材料） ------------
* [4.1] 全局物理模型：作用于整个器件域
*   Temperature               : 设定全局晶格温度 300 K（等温漂移-扩散基准）
*   Fermi                     : 开启费米-狄拉克统计（源漏掺杂 1e20 cm^-3 > 1e19 cm^-3 必开）
*   EffectiveIntrinsicDensity : 开启 OldSlotboom 带隙变窄（BGN），适配 n+/p 掺杂与 Fermi 修正
*   #if @UseQuantum@ == 1     : SWB 预处理分支，当参数树 UseQuantum=1 时注入电子密度梯度量子势方程
Physics {
  Temperature = _Temp_
  Fermi
  EffectiveIntrinsicDensity( OldSlotboom )
#if @UseQuantum@ == 1
  eQuantumPotential
#endif
}

* [4.2] 硅材料专属物理模型：仅作用于 Silicon（不会对 HfO2/SiO2 绝缘层误加载输运模型）
*   Mobility:
*     PhuMob              : 飞利浦统一体迁移率（已内置声子、杂质与载流子间散射，严禁再与 DopingDependence 或 CarrierCarrierScattering 并列）
*     Enormal             : 垂直界面电场散射（默认 Lombardi，不可直接与 Enormal(IALMob) 或 PhuMob+IALMob 重复叠加）
*     HighFieldSaturation : 高场速度饱和模型（默认 Canali + GradQuasiFermi 驱动力）
*   Recombination:
*     SRH ( DopingDep )   : 间接复合，寿命采用默认 Scharfetter 掺杂依赖模型
*     Auger               : 俄歇复合（高注入/重掺杂源漏区不可忽略）
Physics (Material="Silicon") {
  Mobility (
    PhuMob
    Enormal
    HighFieldSaturation
  )
  Recombination (
    SRH ( DopingDep )
    Auger
  )
}

* -------------------- 第 5 段：三维场变量输出配置（Plot） ------------
* 指定写入 .tdr / snap.tdr 文件的内部物理场，供 SVisual 三维可视化与切片分析：
*   eDensity / hDensity                   : 电子/空穴浓度（对比 n2 与 n4 沟道质心向内偏移的“量子暗区”）
*   TotalCurrent / eCurrent / hCurrent    : 总电流及电子/空穴电流密度矢量
*   eMobility / hMobility / eVelocity     : 迁移率与载流子漂移速度
*   ElectricField / Potential / SpaceCharge : 电场矢量、静电势与空间电荷密度
*   eQuasiFermi / hQuasiFermi             : 电子与空穴准费米势
*   Doping / Donor... / Acceptor...       : 净掺杂、施主与受主浓度分布
*   SRH... / Auger... / TotalRecombination: 各类产生复合率
*   ConductionBandEnergy / ValenceBand / BandGap : 能带剖面与有效禁带宽度
*   eQuantumPotential                     : 仅在量子分支输出电子量子势修正项 Lambda_n
Plot {
  eDensity hDensity
  TotalCurrent/Vector eCurrent/Vector hCurrent/Vector
  eMobility hMobility eVelocity
  ElectricField/Vector Potential SpaceCharge
  eQuasiFermi hQuasiFermi
  Doping DonorConcentration AcceptorConcentration
  SRHRecombination AugerRecombination TotalRecombination
  ConductionBandEnergy ValenceBand BandGap
#if @UseQuantum@ == 1
  eQuantumPotential
#endif
}

* -------------------- 第 6 段：3D 迭代求解器设置（Math） ------------
* 【关键实战经验】2D 例程常用的直接求解器 Method = Super 在 5.3 万顶点（15万~20万自由度）3D 网格上
* 极易内存爆炸或慢到无法收敛；必须升级为迭代线性求解器 Method = ILS(set=11)。
*   Number_of_Threads = 4 : 16 vCPU 甜点并发度（11 GB RAM 安全可控，避免线程同步开销与 license 冲突）
*   Method = ILS(set=11)  : Sentaurus 针对三维耦合偏微分方程优化的预条件迭代线性求解器预设
*   Extrapolate           : 利用前两步收敛解外推下一步初值，加速牛顿迭代
*   Derivatives           : 解析计算迁移率/模型导数，改善雅可比矩阵收敛性
*   RelErrControl         : 启用相对误差控制
*   Digits = 5            : 相对容差精度设 1e-5（对应 Error ~ 1e-5 量级标准）
*   Error(Electron/Hole)  : 载流子密度绝对误差参考基准 1e8 cm^-3（防止低浓度亚阈值区死卡容差）
*   Iterations = 20       : 每步最大牛顿迭代次数（实测 n2 末步仅需 3 次牛顿 + 18 次 ILS 即可收敛）
*   Notdamped = 100       : 允许前 100 次牛顿步不触发强阻尼（配合稳健线搜索）
*   ExitOnFailure         : 步长缩至 MinStep 仍不收敛时立即退出，避免空耗算力
Math {
  Number_of_Threads = _Threads_
  Method            = ILS(set=11)
  Extrapolate
  Derivatives
  RelErrControl
  Digits            = 5
  Error(Electron)   = 1e8
  Error(Hole)       = 1e8
  Iterations        = 20
  Notdamped         = 100
  ExitOnFailure
}

* -------------------- 第 7 段：偏压爬坡与栅压扫描（Solve） ----------
Solve {
  * [Step 1] 零偏热平衡冷启动：先单独解 Poisson 获得静电场初值，再逐步引入连续性方程与量子势
  Coupled (Iterations=100 LineSearchDamping=1e-4) { Poisson }
#if @UseQuantum@ == 1
  * 【量子分支关键避坑】必须先在零偏下用弱阻尼联立 Poisson 与 eQuantumPotential 求出量子势初值，
  * 否则直接四方程强耦合极易在表面反型初态发散！
  Coupled (Iterations=100 LineSearchDamping=1e-4) { Poisson eQuantumPotential }
  Coupled { Poisson Electron Hole eQuantumPotential }
#else
  Coupled { Poisson Electron Hole }
#endif

  * [Step 2] 漏压预抬升：Vds 从 0 V 爬升至 0.05 V，同时保持 Vgs = _VgsStart_ (0.00 V)
  * 本步结果仍写入默认 @plot@，不会混入后续 Id-Vg 扫描的干净曲线文件
  Quasistationary (
    InitialStep = 0.05  MinStep = 1e-6  MaxStep = 0.25
    Increment   = 1.4   Decrement = 2.0
    Goal { Name="drain" Voltage=_Vds_ }
    Goal { Name="gate"  Voltage=_VgsStart_ }
  ) {
#if @UseQuantum@ == 1
    Coupled { Poisson Electron Hole eQuantumPotential }
#else
    Coupled { Poisson Electron Hole }
#endif
  }

  * [Step 3] 线性区栅压扫描：Vgs 从 0.00 V 扫至 1.00 V
  * NewCurrentPrefix = "IdVg_lin_" 将扫描数据独立导出为 IdVg_lin_n2_des.plt / IdVg_lin_n4_des.plt，
  * 彻底隔离 Step 2 升漏压过程的数据点，方便 SVisual 与 extract_idvg.py 直接读取
  * MaxStep = 0.025（对应 25 mV 步长，兼顾精度与 3D 耗时；后续可局部加密亚阈值区以进一步细化 SS）
  NewCurrentPrefix = "IdVg_lin_"
  Quasistationary (
    InitialStep = 0.01  MinStep = 1e-6  MaxStep = 0.025
    Increment   = 1.4   Decrement = 2.0
    Goal { Name="gate" Voltage=_VgsEnd_ }
  ) {
#if @UseQuantum@ == 1
    Coupled { Poisson Electron Hole eQuantumPotential }
#else
    Coupled { Poisson Electron Hole }
#endif
    * 在 t = 0.5（Vgs = 0.50 V）与 t = 1.0（Vgs = 1.00 V）抓取 3D TDR 内部场快照供切片对比
    Plot ( FilePrefix="n@node@_snap" Time=(0.5; 1.0) NoOverwrite )
  }
}
