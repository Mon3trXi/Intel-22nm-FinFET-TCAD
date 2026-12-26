# ==============================================================================
# svisual_export_3d_structure.tcl
# Sentaurus Visual W-2024.09 Headless 3D Structure / Translucent STI Template
# Rules codified from DEBUG_LOG #32 & #37:
#   - Run in a dedicated 3D-only svisual -bx -m session (never mix 3D & 2D)
#   - Always put windows_style -style max BEFORE set_camera_prop
#   - 3D set_plot_prop does NOT accept -show_axes or -hide_mesh
#   - Use set_camera_prop -position / -focal_point / -view_up (NOT -zoom)
# ==============================================================================

set tdr_file "/path/to/n47_fps.tdr"
set out_dir  "/tmp/monograph_viz"
set out_png  "${out_dir}/n47_3d_translucent_sti.png"

file mkdir $out_dir

set d3d [load_file $tdr_file]
set p3d [create_plot -dataset $d3d]

windows_style -style max
set_plot_prop -plot $p3d -bg_solid -color_bg #ffffff -color_fg #111827 -hide_legend

# Optional: make STIOxide translucent or hidden to reveal embedded silicon fin
catch { set_region_prop {STIOxide_1.1 STIOxide_1.2} -plot $p3d -transparency 0.75 }
catch { set_region_prop {Oxide_1} -plot $p3d -transparency 0.65 }

# Set explicit 3D camera viewpoint
set_camera_prop -plot $p3d \
    -position {0.26 0.16 0.14} \
    -focal_point {0.0675 0.0 -0.020} \
    -view_up {0.0 0.0 1.0}

export_view $out_png -plots [list $p3d] -format PNG -resolution 1200x900 -overwrite

exit
