# =====================================================================
# Standard 7-Stage 2D Sentaurus Process (SProcess) Template (Runnable EN)
# Target  : Synopsys Sentaurus TCAD vW-2024.09 (SWB SProcess)
# Syntax  : 100% Pure 7-bit ASCII + Unix LF
# Check   : Run `sprocess -n sprocess_template_runnable_en.cmd` on Linux
# Note    : Static / Adaptive dual-mode mesh via SWB @mesh_type@
#           and full REMESH + !Gas !interfaces export for SDevice
# =====================================================================

# -------------------- Stage 1: SWB Header, Coords & Persistence -------
#header
  set Tsi    5.0
  set Ymin   0.0
  set Ymax   7.0
  set Tmetal 0.3
  set DEBUG  0
  set CNode  @node@
#endheader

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

math coord.ucs
math numThreads= 4
pdbSet InfoDefault 1

# -------------------- Stage 2: Initial Grid, Region & Substrate -------
line x location= 0.0<um>   spacing= 0.01<um>     tag= top
line x location= $Tsi<um>  spacing= $Tsi/5.0<um> tag= bottom
line y location= $Ymin<um> spacing= 0.1<um>      tag= left
line y location= $Ymax<um> spacing= 0.1<um>      tag= right

region Silicon substrate xlo= top xhi= bottom ylo= left yhi= right

init concentration= 5.0e15<cm-3> field= Boron wafer.orient= { 0 0 1 } \
  flat.orient= { 1 1 0 } slice.angle= -90<degree> !DelayFullD

# -------------------- Stage 3: Calibration, MGOALS & Dual-Mode Mesh ---
AdvancedCalibration
pdbSet Oxide_Silicon Boundary BoundaryCondition ThreePhaseSegregation
pdbSet ImplantData ResistSkip 1
pdbSet ImplantData LeftBoundary  Reflect
pdbSet ImplantData RightBoundary Reflect

grid set.min.normal.size= 0.01<um> set.normal.growth.ratio.2d= 1.4 \
  set.min.edge= 2.0e-4<um>
mgoals accuracy= 1.0e-5<um> resolution= 1.0/4.0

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

grid remesh

# -------------------- Stage 4: STI Etch & Oxide Fill ------------------
#split STI
mask name= ACTIVE segments= { 1.0 2.0 3.5 6.0 } negative
photo mask= ACTIVE thickness= 1.0<um>
if { $DEBUG } { WriteTdr photo_active }

etch material= { Silicon } type= trapezoidal rate= 0.35<um/min> \
  time= 1.0<min> angle= 80<degree>
strip Resist
deposit material= { Oxide } type= fill coord= 0.0
if { $DEBUG } { WriteTdr fill_oxide }

# -------------------- Stage 5: Well & S/D Implantation ----------------
#split WELL
mask name= NWELL segments= { 2.75 6.5 }
photo mask= NWELL thickness= 1.0<um>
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

# -------------------- Stage 6: Thermal Drive-in, S/D & RTA ------------
#split ANNEAL
gas_flow clear
gas_flow name= O2_1_N2_1 pressure= 1.0<atm> flowO2= 1.2<l/min> flowN2= 1.0<l/min>
diffuse temperature= 1030<C> time= 10.0<min> gas.flow= O2_1_N2_1
grid remesh

set OxThick [interface Oxide thickness]
puts "DOE: Tox_nm [format %.3f [expr 1.0e3*$OxThick]]"
select z= "NetActive"
set Xj [interpolate Silicon y= 5.0 value= 0.0]
puts "DOE: Xj [format %.3f $Xj]"

#split SD
mask name= Pplus segments= { 1.0 2.0 }
photo mask= Pplus thickness= 1.0<um>
implant Boron dose= 3.0e13<cm-2> energy= 15<keV> tilt= 7<degree> rotation= -90<degree>
strip Resist

mask name= Nplus segments= { 3.5 6.0 }
photo mask= Nplus thickness= 1.0<um>
implant Arsenic dose= 5.3e15<cm-2> energy= 60<keV> tilt= 7<degree> rotation= -90<degree>
strip Resist

SetPlxList { NetActive AsActive BActive AsTotal BTotal }
WritePlx n@node@_pn.plx y= 5.0 silicon

diffuse temperature= 1030<C> time= 10.0<s> N2

# -------------------- Stage 7: Metallization, REMESH & SDevice Export -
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
line clear
refinebox clear

pdbSet Grid SnMesh DelaunayType boxmethod
pdbSet Grid sMesh 1
pdbSet Grid SnMesh DelaunayTolerance 0.0

refinebox name= Interface_REMESH interface.mat.pairs= { Silicon Oxide } \
  min.normal.size= 0.01<um> normal.growth.ratio= 1.5
refinebox Adaptive name= Remesh refine.fields= { NetActive } \
  def.max.asinhdiff= 0.8 refine.min.edge= "0.03 0.03" \
  refine.max.edge= "0.4 0.4" materials= { Silicon }
grid remesh

contact name= N         point x= -0.35<um> y= 4.7<um> replace
contact name= P         point x= -0.35<um> y= 1.5<um> replace
contact name= substrate bottom

struct tdr= n@node@ !Gas !interfaces
