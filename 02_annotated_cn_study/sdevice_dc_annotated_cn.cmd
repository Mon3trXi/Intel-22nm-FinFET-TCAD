* ==============================================================================
* [中文精讲学习版] Intel 22 nm 体硅 nFinFET 直流电学仿真脚本 (sdevice_des.cmd)
* 警告：本文件含中文注释，严禁直接传入 Linux Sentaurus 运行！
* 上机运行请使用同源纯 ASCII 版本：../01_intel_22nm_finfet_swb/sdevice_des.cmd
* 校验保证：去除全部注释与空行后，所有非注释指令与运行版 100% 逐行等价。
* ==============================================================================

#setdep @node|sprocess@

#if @[string match @Domain@ "TN"]@
#-- NMOS Specification
#define _Vgg_    @Vgg@	
#define _VdLin_  0.05
#define _VdSat_  0.8
#define _QC_     eQuantumPotential
#define _CAR_    Electron
#elif @[string match @Domain@ "TP"]@
#-- PMOS Specification
#define _Vgg_    @Vgg@	
#define _VdLin_  -0.05
#define _VdSat_  -0.8
#define _QC_     hQuantumPotential
#define _CAR_    Hole

#endif

* ------------------------------------------------------------------------------
* 【模块 1：File 文件接口】直连阶段五均匀 59 nm 网格与力学应力数据 (n@node|sprocess@_fps.tdr)
* ------------------------------------------------------------------------------
File {
  Grid      = "n@node|sprocess@_fps.tdr"
  Piezo     = "n@node|sprocess@_fps.tdr"
  Parameter = "@parameter@"
  Plot      = "@tdrdat@"
  Current   = "@plot@"
  Output    = "@log@"
}

* ------------------------------------------------------------------------------
* 【模块 2：Electrode 电极定义】NMOS 栅功函数标定为 4.33 eV（对齐 Intel 22 nm HP 关态漏电靶标）
* ------------------------------------------------------------------------------
Electrode {
  
#if @[string match @Domain@ "TN"]@
  { Name= "gate"      Voltage= 0.0 workfunction= 4.33 }

#elif @[string match @Domain@ "TP"]@
  { Name= "gate"      Voltage= 0.0 workfunction= 4.9 }
  
#endif
  { Name= "source"    Voltage= 0.0 }
  { Name= "drain"     Voltage= 0.0 }
  { Name= "substrate" Voltage= 0.0 }
}

* ------------------------------------------------------------------------------
* 【模块 3：Physics 硅区输运物理模型】
*   - Mobility: PhuMob 统一载流子散射 + GradQuasiFermi 高场速度饱和 + [100] Lombardi 界面散射
*   - EffectiveIntrinsicDensity(OldSlotboom): 重掺杂禁带变窄效应
*   - Recombination(SRH(DopingDep)): 掺杂相关肖克莱-里德-霍尔复合
*   - Piezo(DeformationPotential + eSubBand/hTensor): Si:C 单轴拉应力压阻迁移率增强
*   - _QC_ (eQuantumPotential): 密度梯度 (Density-Gradient) 电子量子限域修正
* ------------------------------------------------------------------------------
Physics (material= "Silicon") {
  Mobility(
    PhuMob
    HighFieldSaturation( GradQuasiFermi )
    Enormal ( Lombardi( AutoOrientation ) )
    )
  EffectiveIntrinsicDensity( OldSlotboom )
  Recombination(SRH(DopingDep))
  Piezo(
    Model(
      DeformationPotential
      Mobility(
         eSubBand(Doping)
         hTensor(Kanda)
      	      )
         )
       )
       _QC_
}

##Physics (material= "Silicon") {
##      _QC_
##}

Physics (region= "STIOxide_1.1") {
	Traps(FixedCharge Conc=@pSTICharge@)
}

Physics (region= "STIOxide_1.2") {
	Traps(FixedCharge Conc=@pSTICharge@)
}


* ------------------------------------------------------------------------------
* 【模块 4：Plot 内部物理场输出】导出载流子密度、电流矢量、迁移率、漂移速度、电势、电场与能带
* ------------------------------------------------------------------------------
Plot{
  eDensity hDensity
  TotalCurrent/Vector eCurrent/Vector hCurrent/Vector
  eMobility hMobility
  eVelocity hVelocity
  eQuasiFermi hQuasiFermi
  eTemperature Temperature * hTemperature
  ElectricField/Vector Potential SpaceCharge
  Doping DonorConcentration AcceptorConcentration
  SRH Band2Band * Auger
  AvalancheGeneration eAvalancheGeneration hAvalancheGeneration
  eGradQuasiFermi/Vector hGradQuasiFermi/Vector
  eEparallel hEparallel eENormal hENormal
  BandGap 
  BandGapNarrowing
  Affinity
  ConductionBand ValenceBand
  eBarrierTunneling hBarrierTunneling * BarrierTunneling
  eTrappedCharge  hTrappedCharge
  eGapStatesRecombination hGapStatesRecombination
  eDirectTunnel hDirectTunnel
}

* ------------------------------------------------------------------------------
* 【模块 5：Math 数值求解器配置】ILS 迭代线性求解器 + 4 线程锁定 + RelErrControl (Digits=5)
* ------------------------------------------------------------------------------
Math {
  Extrapolate
  Derivatives
  Avalderivatives
  RelErrControl
  Digits= 5
  RHSmin= 1e-10
  Notdamped= 50
  Iterations= 20
  ExitOnFailure
  method= ILS
  Number_Of_Threads= 4
}

* ------------------------------------------------------------------------------
* 【模块 6：Solve 直流偏置求解序列】
*   1) 零偏量子冷启动（先 2 方程 Poisson+eQP，再 4 方程耦合）并保存平衡态快照
*   2) 漏极升压至线性区 Vd = 0.05 V 与饱和区 Vd = 0.80 V 并分别存档
*   3) 依次扫描线性区与饱和区转移特性 Id-Vg（Vg: 0 -> 0.80 V）
* ------------------------------------------------------------------------------
Solve {
  Coupled ( Iterations= 100 LineSearchDamping= 1e-8 ){ Poisson _QC_}
  Coupled ( Iterations= 100 LineSearchDamping= 1e-8 ){ Poisson Electron Hole _QC_}
  Save ( FilePrefix= "n@node@_init" )
    
  Plot ( FilePrefix= "n@node@_PEH" )
            
  Quasistationary(
    DoZero
    InitialStep= 1e-3 Increment= 1.5 
    MinStep= 1e-6 MaxStep= 0.025
    
#if @[string match @Domain@ "TP"]@
	Goal { Name= "drain"  Voltage= _VdLin_ }
#elif @[string match @Domain@ "TN"]@
    	Goal { Name= "drain" Voltage= _VdLin_ }
#endif

  ){ Coupled { Poisson _CAR_ _QC_} }
  Save ( FilePrefix= "n@node@_VdLin" )
  Plot ( FilePrefix= "n@node@_VdLin" )

#-- Ramp drain to VdSat
  Load ( FilePreFix= "n@node@_init" )
  Quasistationary( 
    InitialStep= 1e-3 Increment= 1.5 
    MinStep= 1e-6 MaxStep= 0.025
    
#if @[string match @Domain@ "TP"]@
    Goal { Name= "drain"  Voltage= _VdSat_ }
#elif @[string match @Domain@ "TN"]@
    Goal { Name= "drain" Voltage= _VdSat_ }   
#endif

  ){ Coupled { Poisson _CAR_ _QC_} }
    Save ( FilePrefix= "n@node@_VdSat" )

#-- Vg sweep for Vd=VdLin
  NewCurrentFile= "IdVg_VdLin_" 
  Load ( FilePrefix= "n@node@_VdLin" )
  Quasistationary( 
    DoZero 
    InitialStep= 1e-3 Increment= 1.35 
    MinStep= 1e-6 MaxStep= 0.025
    Goal { Name= "gate" Voltage= _Vgg_ }
    
  ){ Coupled { Poisson _CAR_ _QC_} }
  
#-- Vg sweep for Vd=VdSat
  NewCurrentFile= "IdVg_VdSat_" 
  Load ( FilePrefix= "n@node@_VdSat" )
  Quasistationary( 
    DoZero 
    InitialStep= 1e-2 Increment= 1.35 
    MinStep= 1e-6 MaxStep= 0.025
    Goal { Name= "gate" Voltage= _Vgg_ }

  ){ Coupled { Poisson _CAR_ _QC_} }
}



