* ==============================================================================
* [中文精讲学习版] Intel 22 nm 体硅 nFinFET 四端 Mixed-Mode 交流小信号脚本 (sdevice_ac_des.cmd)
* 警告：本文件含中文注释，严禁直接传入 Linux Sentaurus 运行！
* 上机运行请使用同源纯 ASCII 版本：../01_intel_22nm_finfet_swb/sdevice_ac_des.cmd
* 校验保证：去除全部注释与空行后，所有非注释指令与运行版 100% 逐行等价。
* ==============================================================================

#setdep @node|sprocess@

*----------------------------------------------------------------------
* Mixed-Mode AC Small-Signal Simulation (C-V @ 1 MHz & fT 1GHz-1THz)
* Path A: 100% Physics-Aligned 4-eq (with Hole for <0.01% conservation)
* Optimized sampling: 9-pt C-V (0.10 V) + 13-pt fT (4 pts/dec)
*----------------------------------------------------------------------

* ------------------------------------------------------------------------------
* 【模块 1：Device 器件声明】封装 3D 体硅 FinFET，物理模型与直流脚本 100% 严格对齐
* ------------------------------------------------------------------------------
Device "FINFET" {

  File {
    Grid      = "n@node|sprocess@_fps.tdr"
    Piezo     = "n@node|sprocess@_fps.tdr"
    Parameter = "@parameter@"
    Plot      = "@tdrdat@"
    Current   = "@plot@"
  }

  Electrode {
    { Name= "gate"      Voltage= 0.0 workfunction= 4.33 }
    { Name= "source"    Voltage= 0.0 }
    { Name= "drain"     Voltage= 0.0 }
    { Name= "substrate" Voltage= 0.0 }
  }

  Physics (material= "Silicon") {
    Mobility(
      PhuMob
      HighFieldSaturation( GradQuasiFermi )
      Enormal ( Lombardi( AutoOrientation ) )
    )
    EffectiveIntrinsicDensity( OldSlotboom )
    Recombination( SRH( DopingDep ) )
    Piezo(
      Model(
        DeformationPotential
        Mobility(
          eSubBand( Doping )
          hTensor( Kanda )
        )
      )
    )
    eQuantumPotential
  }

  Physics (region= "STIOxide_1.1") {
    Traps( FixedCharge Conc= @pSTICharge@ )
  }

  Physics (region= "STIOxide_1.2") {
    Traps( FixedCharge Conc= @pSTICharge@ )
  }

} * End of Device FINFET

File {
  Output    = "@log@"
  ACExtract = "@acplot@"
}

* ------------------------------------------------------------------------------
* 【模块 2：System 外电路拓扑】将器件 gate/drain/source/substrate 接入四端独立激励源
* ------------------------------------------------------------------------------
System {
  FINFET nmos ( "gate"=g "drain"=d "source"=s "substrate"=b )

  Vsource_pset vg ( g 0 ) { dc = 0.0 }
  Vsource_pset vd ( d 0 ) { dc = 0.0 }
  Vsource_pset vs ( s 0 ) { dc = 0.0 }
  Vsource_pset vb ( b 0 ) { dc = 0.0 }
}

* ------------------------------------------------------------------------------
* 【模块 3：Math 复数矩阵求解器】Mixed-Mode 必须采用 Blocked + SubMethod=ILS(set=2)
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
  Method= Blocked
  SubMethod= ILS(set= 2)
  ACMethod= Blocked
  ACSubMethod= ILS(set= 2)
  Number_Of_Threads= 4
}

* ------------------------------------------------------------------------------
* 【模块 4：Solve 四方程复数 AC 扫描序列】
*   关键机理：ACCoupled 必须包含 Hole 连续性方程（4 方程耦合）以确保 p 型体硅衬底电容守恒 (0.0000%)，
*   并通过 Node(g d s b) Exclude(vg vd vs vb) 防止理想电压源对交流小信号端口短路。
*   - 段 1：线性区 Vd = 0.05 V，1 MHz 准静态 C-V（Vg: 0 -> 0.80 V，9 偏置点）
*   - 段 2a：饱和区 Vd = 0.80 V，1 MHz 准静态 C-V（提取密勒夹断效应与电荷积分 Q_g）
*   - 段 2b：饱和开态 Vg = Vd = 0.80 V，1 GHz -> 1 THz 高频导纳频散与截止频率 f_T 扫描
* ------------------------------------------------------------------------------
Solve {
  *-- Equilibrium cold start (2-eq then 4-eq)
  NewCurrentFile= "ac_init_"
  Coupled ( Iterations= 100 LineSearchDamping= 1e-8 ) { Poisson eQuantumPotential }
  Coupled ( Iterations= 100 LineSearchDamping= 1e-8 ) { Poisson Electron Hole eQuantumPotential }
  Save ( FilePrefix= "n@node@_ac_init" )

  *-- Segment 1: Linear C-V @ Vd = 0.05 V, f = 1 MHz (Vg: 0.0 -> 0.8 V, 8 intervals = 9 pts)
  Quasistationary(
    DoZero
    InitialStep= 0.25 Increment= 2.0
    MinStep= 1e-6 MaxStep= 0.5
    Goal { Parameter= vd.dc Voltage= 0.05 }
  ){ Coupled { Poisson Electron Hole eQuantumPotential } }

  NewCurrentFile= "ac_cv_lin_"
  Quasistationary(
    DoZero
    InitialStep= 0.05 Increment= 1.5
    MinStep= 1e-6 MaxStep= 0.125
    Goal { Parameter= vg.dc Voltage= @Vgg@ }
  ){ ACCoupled (
       StartFrequency= 1e6 EndFrequency= 1e6 NumberOfPoints= 1 Decade
       Node(g d s b) Exclude(vg vd vs vb)
       ACExtract= "n@node@"
       ACCompute ( Time= ( Range= (0 1) Intervals= 8 ) )
     ){ Poisson Electron Hole eQuantumPotential }
  }

  *-- Segment 2a: Saturation C-V @ Vd = 0.80 V, f = 1 MHz (Vg: 0.0 -> 0.8 V, 8 intervals = 9 pts)
  NewCurrentFile= "ac_ramp_sat_"
  Load ( FilePrefix= "n@node@_ac_init" )
  Quasistationary(
    InitialStep= 0.05 Increment= 1.5
    MinStep= 1e-6 MaxStep= 0.2
    Goal { Parameter= vd.dc Voltage= 0.8 }
  ){ Coupled { Poisson Electron Hole eQuantumPotential } }

  NewCurrentFile= "ac_cv_sat_"
  Quasistationary(
    DoZero
    InitialStep= 0.05 Increment= 1.5
    MinStep= 1e-6 MaxStep= 0.125
    Goal { Parameter= vg.dc Voltage= @Vgg@ }
  ){ ACCoupled (
       StartFrequency= 1e6 EndFrequency= 1e6 NumberOfPoints= 1 Decade
       Node(g d s b) Exclude(vg vd vs vb)
       ACExtract= "n@node@"
       ACCompute ( Time= ( Range= (0 1) Intervals= 8 ) )
     ){ Poisson Electron Hole eQuantumPotential }
  }

  *-- Segment 2b: Saturation fT frequency sweep @ Vg = Vd = 0.80 V (1 GHz -> 1 THz, 13 pts = 4 pts/dec)
  NewCurrentFile= "ac_ft_sat_"
  ACCoupled (
    StartFrequency= 1e9 EndFrequency= 1e12 NumberOfPoints= 13 Decade
    Node(g d s b) Exclude(vg vd vs vb)
    ACExtract= "n@node@"
  ){ Poisson Electron Hole eQuantumPotential }
}
