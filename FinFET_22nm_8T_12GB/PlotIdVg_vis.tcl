
#set Vtgm   x
#set VtiLin x
#set IdLin  x
#set SSlin  x
#set gmLin  x
#set IdSat  x
#set Ioff   x
#set VtiSat x
#set SSsat  x
#set gmSat  x


#----------------------------------------------------------------------#
load_library extract
lib::SetInfoDef 1
#----------------------------------------------------------------------#

set N     @node@
set i     @node:index@
set Lg    0.025
set Wfin  [expr (0.017/2.0)]
set Hfin  0.04
set Weff  [expr ($Hfin+$Wfin)]
set Vd    1.0
set Vg    @Vgg@

if { [string match @Domain@ "TN"] } {
  set Type nFinFET
} else {
  set Type pFinFET
}

puts "Gate Length: $Lg um"
set ID "$Type"
set N   ${Type}_${N}

#- Automatic alternating color assignment tied to node index
#----------------------------------------------------------------------#
set COLORS  [list green blue red orange magenta violet brown]
set NCOLORS [llength $COLORS]
set color   [lindex  $COLORS [expr $i%$NCOLORS]]

#- Plotting IdVg
#----------------------------------------------------------------------#
echo "#########################################"
echo "Plotting Id-Vg (lin) curve"
echo "#########################################"
load_file IdVg_VdLin_@plot@ -name PLT_Lin($N)

if {[lsearch [list_plots] Plot_IdVg] == -1} {
	create_plot -1d -name Plot_IdVg
	## Axis	 Modification
	set_plot_prop -title "I<sub>d</sub>-V<sub>gs</sub> Curve" -title_font_size 16 -show_legend
	set_axis_prop -axis x -title {Gate Voltage [V]} \
		-title_font_size 16 -scale_font_size 14 -type linear 
	set_axis_prop -axis y -title {Drain Current [A]} \
		-title_font_size 16 -scale_font_size 14 -type log
	set_legend_prop -font_size 12 -location bottom_right -font_att bold	
}
select_plots Plot_IdVg

set Vgs [get_variable_data "gate OuterVoltage" -dataset PLT_Lin($N)]
set Ids [get_variable_data "drain TotalCurrent" -dataset PLT_Lin($N)]
ext::AbsList -out absIds -x $Ids ;# Compute absolute value of drain currents
create_variable -name absId -dataset PLT_Lin($N) -values $absIds

create_curve -name IdVgLin($N) -dataset PLT_Lin($N) \
	-axisX "gate OuterVoltage" -axisY "absId"
	
set_curve_prop IdVgLin($N) -label "IdVg(Lin) ($ID Lg=$Lg Vd=0.05)" \
	-color blue -line_style solid -line_width 3

#- Extraction
#----------------------------------------------------------------------#
echo "#########################################"
echo "Extracting parameters from Id-Vg (lin) curve"
echo "#########################################"

#- Defining current level for Vti extraction
#----------------------------------------------------------------------#
set Io    [expr 100e-9*($Weff/$Lg)] ; # [A]
if { $Type == "nFinFET" } { set SIGN 1.0 } else { set SIGN -1.0 }

ext::LinTransList 	 -out scaledIds -x $absIds -m [expr 1./$Weff]
ext::ExtractVtgm 	 -out Vt 	-name Vtgm 		-v $Vgs -i $absIds
ext::ExtractVti 	 -out Vti 	-name VtiLin 	-v $Vgs -i $absIds -io $Io
ext::ExtractExtremum -out Idmax -name IdLin 	-x $Vgs -y $scaledIds -type max
ext::ExtractSS 		 -out SS 	-name SSlin 	-v $Vgs -i $absIds -vo [expr $SIGN*1e-2]
ext::ExtractGm 		 -out gm 	-name gmLin 	-v $Vgs -i $absIds

echo "Vt (Max gm method) is [format %.3g $Vt] V"
echo "Vti (Vg at Io= [format %.3e $Io] A) is [format %.3f $Vti] V"
echo "Max IdLin is [format %.3e $Idmax] A"
echo "SSlin is [format %.3f $SS] mV/dec"

echo "#########################################"
echo "Plotting Id-Vg (sat) curve"
echo "#########################################"
load_file IdVg_VdSat_n@node|IdVg@_des.plt -name PLT_Sat($N)

if {[lsearch [list_plots] Plot_IdVg] == -1} {
	create_plot -1d -name Plot_IdVg
}
select_plots Plot_IdVg

set Vgs [get_variable_data "gate OuterVoltage" -dataset PLT_Sat($N)]
set Ids [get_variable_data "drain TotalCurrent" -dataset PLT_Sat($N)]
ext::AbsList -out absIds -x $Ids ;# Compute absolute value of drain currents
create_variable -name absId -dataset PLT_Sat($N) -values $absIds


create_curve -name IdVgSat($N) -dataset PLT_Sat($N) \
	-axisX "gate OuterVoltage" -axisY "absId"
	
set_curve_prop IdVgSat($N) -label "IdVg(Sat) ($ID Lg=$Lg Vd=$Vd)" \
	-color red -line_style solid -line_width 3

#- Extraction
#----------------------------------------------------------------------#
echo "#########################################"
echo "Extracting parameters from Id-Vg (sat) curve"
echo "#########################################"

#- Defining current level for Vti extraction
#----------------------------------------------------------------------#
set Io    [expr 100e-9*($Weff/$Lg)] ; # [A]
if { $Type == "nFinFET" } { set SIGN 1.0 } else { set SIGN -1.0 }

ext::LinTransList 	 -out scaledIds -x $absIds -m [expr 1./$Weff]
ext::ExtractVti 	 -out Vti 	-name VtiSat  -v $Vgs -i $absIds -io $Io
ext::ExtractExtremum -out Idmax -name IdSat   -x $Vgs -y $scaledIds -type max
ext::ExtractIoff 	 -out Ioff 	-name Ioff    -v $Vgs -i $absIds -vo [expr $SIGN*1e-4]
ext::ExtractSS 	 	 -out SS 	-name SSsat   -v $Vgs -i $absIds -vo [expr $SIGN*1e-2]
ext::ExtractGm 		 -out gm 	-name gmSat   -v $Vgs -i $absIds

echo "Vti (Vg at Io= [format %.3e $Io] A) is [format %.3f $Vti] V"
echo "Max IdSat is [format %.3e $Idmax] A"
echo "Ioff is [format %.3e $Ioff] A"
echo "SSsat is [format %.3f $SS] mV/dec"
