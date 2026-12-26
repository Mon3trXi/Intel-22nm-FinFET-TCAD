# ==============================================================================
# svisual_export_1d_cuts.tcl
# Sentaurus Visual W-2024.09 Headless 1D Cutline CSV Export Template
# Rules codified from DEBUG_LOG #31:
#   - Always run create_cutline -type free directly on the 3D plot
#   - Pass -regions {Silicon_1} to create_cutline (NOT to get_variable_data)
#   - Use export_variables to dump clean CSV tables
# ==============================================================================

set tdr_proc "/path/to/n47_fps.tdr"
set tdr_dev  "/path/to/n601_des.tdr"
set out_dir  "/tmp/monograph_viz"

file mkdir $out_dir

# --- Part A: Process doping cuts (Cut A horizontal mid-fin, Cut B vertical gate-center) ---
set d1 [load_file $tdr_proc]
set p1 [create_plot -dataset $d1]

set cutA [create_cutline -plot $p1 -type free \
    -points {0.0 0.0205 -0.017 0.135 0.0205 -0.017} -regions {Silicon_1}]
export_variables -dataset $cutA -filename "${out_dir}/cutA_doping.csv" -overwrite \
    {X NetActive BActive AsActive}

set cutB [create_cutline -plot $p1 -type free \
    -points {0.0675 0.0205 0.0 0.0675 0.0205 -0.080} -regions {Silicon_1}]
export_variables -dataset $cutB -filename "${out_dir}/cutB_doping.csv" -overwrite \
    {Z NetActive BActive AsActive}

# --- Part B: Device band/potential/field cut (Cut A mid-fin horizontal) ---
set d2 [load_file $tdr_dev]
set p2 [create_plot -dataset $d2]

set cutBand [create_cutline -plot $p2 -type free \
    -points {0.0 0.0205 -0.017 0.135 0.0205 -0.017} -regions {Silicon_1}]
export_variables -dataset $cutBand -filename "${out_dir}/cutA_band_on.csv" -overwrite \
    {X ConductionBandEnergy eQuasiFermiPotential ElectrostaticPotential ElectricField-X ElectricField-Z Abs(ElectricField-V) eDensity}

exit
