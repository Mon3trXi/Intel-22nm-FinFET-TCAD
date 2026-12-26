# =====================================================================
# 【重要提示】本文件仅作本地学习阅读使用，严禁直接导入 Linux SProcess 运行
# （避免中文注释与全角字符导致 Tcl 解析异常）；
# 上机语法检查与运行请使用同目录 sprocess_template_runnable_en.cmd
# 说明：去除全部 # 中文注释行与空行后，本文件非注释指令行与英文运行版 100% 逐行一致
# =====================================================================
# 标准七段式 2D Sentaurus Process (SProcess) 工艺仿真模板（中文精讲版）
# 适用版本：Synopsys Sentaurus TCAD vW-2024.09（SWB SProcess）
# 来源依据：懒小木第四章 DAY26_PN_DIODE_2D / DAY29_BJT / Sentaurus_TCAD软件学习指南
# =====================================================================

# -------------------- 第 1 阶段：#header 参数声明、UCS 坐标系与持久化 ----
# 【红线 1】SWB 按 #split 拆分节点时，普通 Tcl set 变量不会随 TDR 传入后续节点。
# 凡在 #split 之后需要读取的固定尺寸或控制标志，必须置于 #header ... #endheader 中。
#header
  set Tsi    5.0
  set Ymin   0.0
  set Ymax   7.0
  set Tmetal 0.3
  set DEBUG  0
  set CNode  @node@
#endheader

# 【红线 2】动态递增变量与公共函数（如自动编号截图）必须改用持久化命令 fset / fproc，
# 才能写入 TDR 并跨越 #split 断点。
fset count 0
fproc WriteTdr { Name } {
  global count CNode
  if { $count < 10 } {
    struct tdr= n${CNode}_0${count}_${Name}
  } else {
    struct tdr= n${CNode}_${count}_${Name}
  }
  fset count [expr $count + 1]
}

# 启用 UCS 统一坐标系（与 SVisual / SDevice 默认坐标对齐）：x 垂直衬底向下，y/z 平行表面；
# numThreads 设为 4（适配 16 vCPU 虚拟机甜点区）；InfoDefault=1 开启适度过程日志。
math coord.ucs
math numThreads= 4
pdbSet InfoDefault 1

# -------------------- 第 2 阶段：初始张量网格、区域与晶圆初始化 --------
# 沿深度 x（0 -> 5 um）及横向 y（0 -> 7 um）铺设初始线网格；
# 注意改良 Tcl 中可直接写 `$Tsi/5.0<um>` 算术表达式，无需 [expr ...]。
line x location= 0.0<um>   spacing= 0.01<um>     tag= top
line x location= $Tsi<um>  spacing= $Tsi/5.0<um> tag= bottom
line y location= $Ymin<um> spacing= 0.1<um>      tag= left
line y location= $Ymax<um> spacing= 0.1<um>      tag= right

# 按 tag 范围创建衬底硅区域（substrate 标记底层基准硅）。
region Silicon substrate xlo= top xhi= bottom ylo= left yhi= right

# 【红线 3】SProcess 默认在首个 mask 之前按 1D 快速执行，必须加 !DelayFullD 强制全维展开；
# 【红线 4】改良 Tcl 要求 `=` 与 `{` 之间必须留空格，`\` 续行符前面也必须留空格！
init concentration= 5.0e15<cm-3> field= Boron wafer.orient= { 0 0 1 } \
  flat.orient= { 1 1 0 } slice.angle= -90<degree> !DelayFullD

# -------------------- 第 3 阶段：物理校准、MGOALS 与双模网格切换 --------
# 加载深亚微米官方高级校准集，必须在自定义 PDB 开关之前调用以免覆盖后设参数；
# 设置氧化硅/硅三相分凝边界条件，并配置解析注入跳过光刻胶（ResistSkip 1）与左右对称反射边界。
AdvancedCalibration
pdbSet Oxide_Silicon Boundary BoundaryCondition ThreePhaseSegregation
pdbSet ImplantData ResistSkip 1
pdbSet ImplantData LeftBoundary  Reflect
pdbSet ImplantData RightBoundary Reflect

# 配置全局法向网格初始尺寸、增长率与 MGOALS 精度（accuracy 控制 Brep，resolution 控制 Cartesian 推演步）。
grid set.min.normal.size= 0.01<um> set.normal.growth.ratio.2d= 1.4 \
  set.min.edge= 2.0e-4<um>
mgoals accuracy= 1.0e-5<um> resolution= 1.0/4.0

# SWB 参数双模切换：若 @mesh_type@ 含 adaptive 则开启自适应网格（自动按 NetActive 对数梯度密化）；
# 否则保持 adaptive_flag = 0，在后文关键掩模窗口手工放置静态 refinebox。
#if [string match "*adaptive*" "@mesh_type@"]
  fset adaptive_flag 1
  pdbSet Grid Adaptive 1
  pdbSet Grid SnMesh UseLines 1
  pdbSet Diffuse Growth.Regrid.Steps  -1
  pdbSet Diffuse Epi.Regrid.Steps     -1
  pdbSet Diffuse Compute.Regrid.Steps 5
  pdbSet Grid Min.Adaptive.Temp 600
  pdbSet Grid Refine.Percent    0.1
  pdbSet Grid Unrefine.Percent  75
  pdbSet Grid AdaptiveField Refine.Abs.Error     1e37
  pdbSet Grid AdaptiveField Refine.Rel.Error     1e10
  pdbSet Grid AdaptiveField Refine.Target.Length 100
  refinebox Adaptive
  refinebox Adaptive name= AdpMesh refine.fields= { NetActive } \
    def.max.asinhdiff= 0.8 refine.min.edge= "0.03 0.03" \
    refine.max.edge= "1 1" materials= { Silicon }
#else
  fset adaptive_flag 0
#endif

# 首次初始化/配置完自适应框后手动执行一次重网格化。
grid remesh

# -------------------- 第 4 阶段：STI 浅槽刻蚀与氧化硅平坦填充 ----------
#split STI
# negative 极性反转：保留 [1.0, 2.0] 与 [3.5, 6.0] 有源区不被刻蚀，对其余槽区开窗刻蚀；
# trapezoidal 搭配 80 度侧壁倾角模拟真实 RIE 倾斜浅槽；刻完立即 strip Resist 并 fill 氧化硅到 coord=0.0。
mask name= ACTIVE segments= { 1.0 2.0 3.5 6.0 } negative
photo mask= ACTIVE thickness= 1.0<um>
if { $DEBUG } { WriteTdr photo_active }

etch material= { Silicon } type= trapezoidal rate= 0.35<um/min> \
  time= 1.0<min> angle= 80<degree>
strip Resist
deposit material= { Oxide } type= fill coord= 0.0
if { $DEBUG } { WriteTdr fill_oxide }

# -------------------- 第 5 阶段：N/P 双阱多能级注入 --------------------
#split WELL
mask name= NWELL segments= { 2.75 6.5 }
photo mask= NWELL thickness= 1.0<um>
# 静态网格模式下，利用掩模跟随 refinebox mask= 对 N 阱区加密，并紧跟 grid remesh 使其生效。
if { $adaptive_flag == 0 } {
  refinebox name= NwellBox mask= NWELL extend= 0.25<um> \
    xrefine= { 0.05 } extrusion.min= 0.0<um> extrusion.max= 1.5<um>
  grid remesh
}
implant Phosphorus dose= 5.2e12<cm-2> energy= 150<keV> tilt= 0<degree>
implant Arsenic    dose= 1.4e13<cm-2> energy= 150<keV> tilt= 0<degree>
strip Resist

mask name= PWELL segments= { 2.75 6.5 } negative
photo mask= PWELL thickness= 1.0<um>
implant Boron  dose= 1.1e13<cm-2> energy= 150<keV> tilt= 0<degree>
implant Boron  dose= 5.3e12<cm-2> energy= 26<keV>  tilt= 0<degree>
implant Indium dose= 7.2e12<cm-2> energy= 140<keV> tilt= 0<degree>
strip Resist

# -------------------- 第 6 阶段：热氧化/退火推阱、源漏注入与 RTA --------
#split ANNEAL
# 定义混合气体配方 O2 + N2，注意在 diffuse 中引用关键字为 gas.flow=（带点号）；
# 【红线 5】热氧化 diffuse 之后必须手动补写 grid remesh，以在新生成氧化层中刷新网格。
gas_flow clear
gas_flow name= O2_1_N2_1 pressure= 1.0<atm> flowO2= 1.2<l/min> flowN2= 1.0<l/min>
diffuse temperature= 1030<C> time= 10.0<min> gas.flow= O2_1_N2_1
grid remesh

# 过程中提取氧化层厚度与 y=5.0 um 处 NWELL 结深，以 DOE: 前缀直接回写到 SWB 表格列。
set OxThick [interface Oxide thickness]
puts "DOE: Tox_nm [format %.3f [expr 1.0e3*$OxThick]]"
select z= "NetActive"
set Xj [interpolate Silicon y= 5.0 value= 0.0]
puts "DOE: Xj [format %.3f $Xj]"

#split SD
# 2D 源漏防沟道注入采用 tilt=7<degree> rotation=-90<degree>，使束流倾角沿垂直 2D 截面方向偏转，
# 从而在抑制沟道效应的同时保持 2D 平面内 tilt2D = 0 度（源漏完全对称）。
mask name= Pplus segments= { 1.0 2.0 }
photo mask= Pplus thickness= 1.0<um>
implant Boron dose= 3.0e13<cm-2> energy= 15<keV> tilt= 7<degree> rotation= -90<degree>
strip Resist

mask name= Nplus segments= { 3.5 6.0 }
photo mask= Nplus thickness= 1.0<um>
implant Arsenic dose= 5.3e15<cm-2> energy= 60<keV> tilt= 7<degree> rotation= -90<degree>
strip Resist

# 退火前沿 y=5.0 um 切线导出 1D .plx 掺杂曲线（可对比退火前后电激活率差异）。
SetPlxList { NetActive AsActive BActive AsTotal BTotal }
WritePlx n@node@_pn.plx y= 5.0 silicon

# 秒级尖峰/RTA 退火：diffuse 默认时间单位为 min，故秒级退火必须显式写出 <s> 单位！
diffuse temperature= 1030<C> time= 10.0<s> N2

# -------------------- 第 7 阶段：金属化、REMESH 重划、电极与 !Gas 导出 ---
#split METAL
deposit material= { Oxide } thickness= 0.2<um> type= isotropic
mask name= CNT segments= { 1.1 1.9 4.2 5.2 }
photo mask= CNT thickness= 1.0<um>
etch material= { Oxide } thickness= 0.21<um> type= anisotropic
strip Resist

deposit material= { Aluminum } thickness= $Tmetal<um> type= isotropic
mask name= METAL1 segments= { 2.5 3.5 } negative
etch mask= METAL1 material= { Aluminum } thickness= $Tmetal*2.0<um> type= anisotropic

#split REMESH
# 【红线 6】进入面向 SDevice 的最终重划前，必须清空全部历史 line 与 refinebox，防止残框致网格爆炸！
line clear
refinebox clear

# 开启 SnMesh 严格 Delaunay boxmethod（容差设为 0.0），确保 SDevice CVFEM 通量守恒。
pdbSet Grid SnMesh DelaunayType boxmethod
pdbSet Grid sMesh 1
pdbSet Grid SnMesh DelaunayTolerance 0.0

refinebox name= Interface_REMESH interface.mat.pairs= { Silicon Oxide } \
  min.normal.size= 0.01<um> normal.growth.ratio= 1.5
refinebox Adaptive name= Remesh refine.fields= { NetActive } \
  def.max.asinhdiff= 0.8 refine.min.edge= "0.03 0.03" \
  refine.max.edge= "0.4 0.4" materials= { Silicon }
grid remesh

# 绑定电学电极（point ... replace 将铝金属块替换为理想接触边界条件），名称需与 SDevice Electrode{} 一致。
contact name= N         point x= -0.35<um> y= 4.7<um> replace
contact name= P         point x= -0.35<um> y= 1.5<um> replace
contact name= substrate bottom

# 【红线 7】移交 SDevice 必须加 !Gas !interfaces 剥离空气域与多余工艺虚拟界面。
struct tdr= n@node@ !Gas !interfaces
