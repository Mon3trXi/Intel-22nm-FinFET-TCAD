#setdep @node|sprocess@

*----------------------------------------------------------------------
* Mixed-Mode AC Small-Signal Simulation (C-V @ 1 MHz & fT 1GHz-1THz)
* Path A: 100% Physics-Aligned 4-eq (with Hole for <0.01% conservation)
* Optimized sampling: 9-pt C-V (0.10 V) + 13-pt fT (4 pts/dec)
*----------------------------------------------------------------------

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

System {
  FINFET nmos ( "gate"=g "drain"=d "source"=s "substrate"=b )

  Vsource_pset vg ( g 0 ) { dc = 0.0 }
  Vsource_pset vd ( d 0 ) { dc = 0.0 }
  Vsource_pset vs ( s 0 ) { dc = 0.0 }
  Vsource_pset vb ( b 0 ) { dc = 0.0 }
}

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
