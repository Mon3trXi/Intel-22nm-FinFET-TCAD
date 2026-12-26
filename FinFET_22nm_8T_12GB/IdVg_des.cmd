#setdep @node|sprocess@

#define _HFin_  @HFin@
#define _Ymax_  @<2*Ymax>@
#define _Zmax_  @Zmax@
#define _Xtop_  @<-0.25*HFin>@

#if @[string match @Domain@ "TN"]@

#define _SIGN_    1.0
#define _QP_     eQuantumPotential(AutoOrientation density)
#define _DG_     eQuantumPotential
#define _CAR_    Electron
#define _WF_     4.2

#elif @[string match @Domain@ "TP"]@
#-- PMOS Specification

#define _SIGN_  -1.0
#define _QP_     hQuantumPotential(AutoOrientation density)
#define _DG_     hQuantumPotential
#define _CAR_    Hole
#define _WF_     4.9

#endif

File {
  Grid      = "n@node|sprocess@_full_fps.tdr"
  Piezo     = "n@node|sprocess@_full_fps.tdr"
  Parameter = "@parameter@"  
  Plot      = "@tdrdat@"
  Current   = "@plot@"
  Output    = "@log@"
    
}

Electrode {
  { Name= "gate"      Voltage= 0.0 workfunction= _WF_ }
  { Name= "source"    Voltage= 0.0 }
  { Name= "drain"     Voltage= 0.0 }
  { Name= "substrate" Voltage= 0.0 }
}

Physics {Fermi}
#if @[string match @Domain@ "TN"]@        
 Physics (Material="Silicon") {
	_QP_
	Mobility (
		Enormal (
			IALMob(AutoOrientation)
			RPS     # Used for remote phonon scattering (RPS)
			NegInterfaceCharge (SurfaceName="s1")  # Used for remote Coulomb scattering (RCS) and remote dipole scattering (RDS)
			PosInterfaceCharge (SurfaceName="s1")  # Used for RCS and RDS
		)
		HighFieldSaturation
	)

	EffectiveIntrinsicDensity(OldSlotboom)
	Recombination(SRH)
	eMultivalley(MLDA kpDOS -density)

	Piezo ( Model (
		Mobility (
			saturationfactor=0.2
			eSubband(Fermi EffectiveMass Scattering(MLDA))
		)
		DOS(eMass hMass)
		DeformationPotential(Minimum ekp hkp)
	) )
 }
#elif @[string match @Domain@ "TP"]@
 Physics (Material="SiliconGermanium") {
	_QP_
	Mobility (
		Enormal (
			IALMob(AutoOrientation PhononCombination=2)
			RPS     # Used for remote phonon scattering (RPS)
			NegInterfaceCharge (SurfaceName="s1")  # Used for remote Coulomb scattering (RCS) and remote dipole scattering (RDS)
			PosInterfaceCharge (SurfaceName="s1")  # Used for RCS and RDS
		)
		HighFieldSaturation
	)

	EffectiveIntrinsicDensity(OldSlotboom)
	Recombination(SRH)
	hMultivalley(MLDA kpDOS parfile -density)
	
	Piezo (Model (
		Mobility (
			saturationfactor=0.2
			hSubband(Doping EffectiveMass Scattering(MLDA))
		)
		DOS(eMass hMass)
		DeformationPotential(Minimum ekp hkp)
	) )
}
#endif
   
Plot {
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
  eQDDGamma hQDDGamma
  *--Stress related data
  StressXX StressYY StressZZ StressXY StressXZ StressYZ
}

Math {
 #if @[string match @Domain@ "TN"]@ 
   eQPBox({MinX=_Xtop_ MaxX=_HFin_ MinY=0.0 MaxY=_Ymax_ MinZ=0.0 MaxZ=_Zmax_ Attenuation_Length=1e-3})

 #elif @[string match @Domain@ "TP"]@
   hQPBox({MinX=_Xtop_ MaxX=_HFin_ MinY=0.0 MaxY=_Ymax_ MinZ=0.0 MaxZ=_Zmax_ Attenuation_Length=2e-3})

 #endif

  Extrapolate
  Derivatives
  RelErrControl
  Digits= 5
  RHSmin= 1e-10
  Notdamped= 50
  Iterations= 20
  ExitOnFailure
  method= ILS
  TensorGridAniso
  StressMobilityDependence= TensorFactor
  Surface "s1" (
  MaterialInterface= "HfO2/Oxide"
  )
  
  * Please uncomment if you have 8 CPUs or more
  Number_Of_Threads= 8
}

Solve {
  Coupled ( Iterations= 1000 LineSearchDamping= 1e-4 ){ Poisson _DG_ }
    Save ( FilePrefix= "n@node@_init" )
  Quasistationary(
    DoZero
    InitialStep= 1e-3 Increment= 1.5 
    MinStep= 1e-6 MaxStep= 0.025
    Goal { Name= "drain" Voltage= @[expr _SIGN_*0.05]@ }

  ){ Coupled { Poisson _CAR_ _DG_ } }
  Save ( FilePrefix= "n@node@_VdLin" )

#-- Ramp drain to VdSat
  Load ( FilePreFix= "n@node@_init" )
  Quasistationary( 
    InitialStep= 1e-3 Increment= 1.5 
    MinStep= 1e-6 MaxStep= 0.025
    Goal { Name= "drain" Voltage= @[expr _SIGN_*1.0]@ }   

  ){ Coupled { Poisson _CAR_ _DG_ } }
    Save ( FilePrefix= "n@node@_VdSat" )

#-- Vg sweep for Vd=VdLin
  NewCurrentFile= "IdVg_VdLin_" 
  Load ( FilePrefix= "n@node@_VdLin" )
  Quasistationary( 
    DoZero 
    InitialStep= 1e-3 Increment= 1.45 
    MinStep= 1e-6 MaxStep= 0.025
    Goal { Name= "gate" Voltage= @[expr _SIGN_*@Vgg@]@ }
    
  ){ Coupled { Poisson _CAR_ _DG_ } }
  
#-- Vg sweep for Vd=VdSat
  NewCurrentFile= "IdVg_VdSat_" 
  Load ( FilePrefix= "n@node@_VdSat" )
  Quasistationary( 
    DoZero 
    InitialStep= 1e-2 Increment= 1.45 
    MinStep= 1e-6 MaxStep= 0.025
    Goal { Name= "gate" Voltage= @[expr _SIGN_*@Vgg@]@ }

  ){ Coupled { Poisson _CAR_ _DG_ } }
}

