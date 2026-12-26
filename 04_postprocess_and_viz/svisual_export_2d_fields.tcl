# ==============================================================================
# svisual_export_2d_fields.tcl
# Sentaurus Visual W-2024.09 Headless 2D Cutplane Field Export Template
# Rules codified from DEBUG_LOG #32 & #36:
#   - Run via: svisual -bx -m svisual_export_2d_fields.tcl (NEVER -b alone)
#   - Always put windows_style -style max BEFORE zoom_plot
#   - Keep fixed -resolution 1200x900 across a single session
#   - Do NOT call remove_plots before export_view (prevents Mesa/Xvfb SIGSEGV)
#   - Use -scale log / -scale linear with -levels 24 -min/-max -min_fixed -max_fixed
#   - Current density scalar name: "Abs(TotalCurrentDensity-V)"
#   - Process doping names: NetActive / BActive / AsActive
# ==============================================================================

set tdr_file   "/path/to/n601_des.tdr"
set out_dir    "/tmp/monograph_viz"
set cut_type   "y"
set cut_at     0.0205
set field_name "eDensity"
set field_min  1e10
set field_max  1e20
set out_png    "${out_dir}/xz_edensity.png"

file mkdir $out_dir

# Load 3D TDR and create 2D cutplane
set d3d [load_file $tdr_file]
set p3d [create_plot -dataset $d3d]
set d2d [create_cutplane -plot $p3d -type $cut_type -at $cut_at]
set p2d [create_plot -dataset $d2d -ref_plot $p3d]

# Maximize window BEFORE zoom_plot
windows_style -style max

# Clean white background, hide built-in mini legend (re-drawn in Matplotlib)
set_plot_prop -plot $p2d -bg_solid -color_bg #ffffff -color_fg #111827 -hide_legend -show_axes

# Configure 24-level native rainbow field scale
set_field_prop $field_name -plot $p2d -show_bands -levels 24 -scale log \
    -min $field_min -max $field_max -min_fixed -max_fixed

# Zoom to active fin/channel region (XZ: Drain left X=0.135, Source right X=0.000)
zoom_plot -plot $p2d -window {0.000 -0.065 0.135 0.015}

# Export high-res PNG
export_view $out_png -plots [list $p2d] -format PNG -resolution 1200x900 -overwrite

exit
