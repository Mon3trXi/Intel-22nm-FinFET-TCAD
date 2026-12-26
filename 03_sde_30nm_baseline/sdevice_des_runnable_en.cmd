* =====================================================================
* Stage 5: 3D 30nm NMOS FinFET - Linear Id-Vg Simulation (SWB SDevice)
* Device: n@node|sde@_msh.tdr (290,989 elements, full-interface Offset)
* Bias  : Vds = 0.05 V, Vgs = 0.00 -> 1.00 V
* Param : SWB @UseQuantum@ (0 = Classical DD, 1 = Density-Gradient)
* =====================================================================

* -------------------- 1. Centralized Parameters ----------------------
#define _Vds_         0.05     /* Drain bias for linear regime (V)    */
#define _VgsStart_    0.00     /* Initial gate bias (V)               */
#define _VgsEnd_      1.00     /* Final gate bias (V)                 */
#define _GateWF_      4.55     /* Metal gate workfunction (eV)        */
#define _Temp_        300.0    /* Lattice temperature (K)             */
#define _Threads_     4        /* CPU threads (sweet spot for 16 vCPU)*/

* -------------------- 2. File I/O (SWB Macros) -----------------------
File {
  Grid    = "@tdr@"
  Plot    = "@tdrdat@"
  Current = "@plot@"
  Output  = "@log@"
}

* -------------------- 3. Electrodes (Match SDE Names) ----------------
Electrode {
  { Name="source"    Voltage=0.0 }
  { Name="drain"     Voltage=0.0 }
  { Name="substrate" Voltage=0.0 }
  { Name="gate"      Voltage=0.0 Workfunction=_GateWF_ }
}

* -------------------- 4. Physics Models ------------------------------
Physics {
  Temperature = _Temp_
  Fermi
  EffectiveIntrinsicDensity( OldSlotboom )
#if @UseQuantum@ == 1
  eQuantumPotential
#endif
}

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

* -------------------- 5. Output Field Variables ----------------------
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

* -------------------- 6. 3D Iterative Solver Settings ----------------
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

* -------------------- 7. Bias Ramp & Vgs Sweep -----------------------
Solve {
  * Step 1: Zero-bias equilibrium cold start
  Coupled (Iterations=100 LineSearchDamping=1e-4) { Poisson }
#if @UseQuantum@ == 1
  Coupled (Iterations=100 LineSearchDamping=1e-4) { Poisson eQuantumPotential }
  Coupled { Poisson Electron Hole eQuantumPotential }
#else
  Coupled { Poisson Electron Hole }
#endif

  * Step 2: Ramp to Vds = 0.05 V and initial Vgs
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

  * Step 3: Sweep gate bias Vgs: _VgsStart_ -> _VgsEnd_ (clean PLT prefix)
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
    * Save 3D TDR snapshots at Vgs = 0.50 V and 1.00 V
    Plot ( FilePrefix="n@node@_snap" Time=(0.5; 1.0) NoOverwrite )
  }
}
