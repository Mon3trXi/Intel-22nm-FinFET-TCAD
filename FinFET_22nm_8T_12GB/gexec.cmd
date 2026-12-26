# project name
name FinFET_22nm_8T_12GB
# execution graph
job 4   -post {  extract_vars "$wdir" n4_fps.out 4; catch {os_cp "$wdir/n4_mdr.cmd" "$wdir/n4_msh.cmd"}; catch {os_cp "$wdir/n4_mdr.bnd" "$wdir/n4_msh.bnd"} }  -o n4_fps "sprocess -u -b n4_fps.cmd"
job 6 -d "4"  -post {  extract_vars "$wdir" n6_fps.out 6; catch {os_cp "$wdir/n6_mdr.cmd" "$wdir/n6_msh.cmd"}; catch {os_cp "$wdir/n6_mdr.bnd" "$wdir/n6_msh.bnd"} }  -o n6_fps "sprocess -u -b n6_fps.cmd"
job 8 -d "6"  -post {  extract_vars "$wdir" n8_fps.out 8; catch {os_cp "$wdir/n8_mdr.cmd" "$wdir/n8_msh.cmd"}; catch {os_cp "$wdir/n8_mdr.bnd" "$wdir/n8_msh.bnd"} }  -o n8_fps "sprocess -u -b n8_fps.cmd"
job 10 -d "8"  -post {  extract_vars "$wdir" n10_fps.out 10; catch {os_cp "$wdir/n10_mdr.cmd" "$wdir/n10_msh.cmd"}; catch {os_cp "$wdir/n10_mdr.bnd" "$wdir/n10_msh.bnd"} }  -o n10_fps "sprocess -u -b n10_fps.cmd"
job 12 -d "10"  -post {  extract_vars "$wdir" n12_fps.out 12; catch {os_cp "$wdir/n12_mdr.cmd" "$wdir/n12_msh.cmd"}; catch {os_cp "$wdir/n12_mdr.bnd" "$wdir/n12_msh.bnd"} }  -o n12_fps "sprocess -u -b n12_fps.cmd"
job 16 -d "12"  -post { extract_vars "$wdir" n16_des.out 16 }  -o n16_des "sdevice pp16_des.cmd"
job 18 -d "16"  -post { extract_vars "$wdir" n18_vis.out 18 }  -o n18_vis "svisual -b n18_vis.tcl"
job 5   -post {  extract_vars "$wdir" n5_fps.out 5; catch {os_cp "$wdir/n5_mdr.cmd" "$wdir/n5_msh.cmd"}; catch {os_cp "$wdir/n5_mdr.bnd" "$wdir/n5_msh.bnd"} }  -o n5_fps "sprocess -u -b n5_fps.cmd"
job 7 -d "5"  -post {  extract_vars "$wdir" n7_fps.out 7; catch {os_cp "$wdir/n7_mdr.cmd" "$wdir/n7_msh.cmd"}; catch {os_cp "$wdir/n7_mdr.bnd" "$wdir/n7_msh.bnd"} }  -o n7_fps "sprocess -u -b n7_fps.cmd"
job 9 -d "7"  -post {  extract_vars "$wdir" n9_fps.out 9; catch {os_cp "$wdir/n9_mdr.cmd" "$wdir/n9_msh.cmd"}; catch {os_cp "$wdir/n9_mdr.bnd" "$wdir/n9_msh.bnd"} }  -o n9_fps "sprocess -u -b n9_fps.cmd"
job 11 -d "9"  -post {  extract_vars "$wdir" n11_fps.out 11; catch {os_cp "$wdir/n11_mdr.cmd" "$wdir/n11_msh.cmd"}; catch {os_cp "$wdir/n11_mdr.bnd" "$wdir/n11_msh.bnd"} }  -o n11_fps "sprocess -u -b n11_fps.cmd"
job 13 -d "11"  -post {  extract_vars "$wdir" n13_fps.out 13; catch {os_cp "$wdir/n13_mdr.cmd" "$wdir/n13_msh.cmd"}; catch {os_cp "$wdir/n13_mdr.bnd" "$wdir/n13_msh.bnd"} }  -o n13_fps "sprocess -u -b n13_fps.cmd"
job 17 -d "13"  -post { extract_vars "$wdir" n17_des.out 17 }  -o n17_des "sdevice pp17_des.cmd"
job 19 -d "17"  -post { extract_vars "$wdir" n19_vis.out 19 }  -o n19_vis "svisual -b n19_vis.tcl"
check sprocess_fps.cmd 1798293721
check IdVg_des.cmd 1798293721
check sdevice.par 1798293721
check PlotIdVg_vis.tcl 1798293721
check global_tooldb 1540558826
check gtree.dat 1798293721
check gtooldb.tcl 1798293721
# included files
