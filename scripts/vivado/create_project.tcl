# create_project.tcl: 创建 Vivado 工程 (H05/H06 补跑入口)。
# 用法 (仓库根目录):
#   vivado -mode batch -source scripts/vivado/create_project.tcl
# 工程文件落在 build/vivado/ (gitignore 内); 不提交生成目录。
source scripts/vivado/common.tcl
check_repo_root

set PROJ_DIR [file join build vivado]
file mkdir $PROJ_DIR
if {[file exists [file join $PROJ_DIR dspcma.xpr]]} {
    puts "工程已存在, 跳过创建"
} else {
    create_project dspcma $PROJ_DIR -part $DEVICE -force
    foreach f $SYNTH_SOURCES {
        add_files -fileset sources_1 $f
    }
    set inc_norm {}
    foreach d $INCLUDE_DIRS {
        lappend inc_norm [file normalize $d]
    }
    set_property include_dirs $inc_norm [get_filesets sources_1]
    set_property include_dirs $inc_norm [get_filesets sim_1]
    foreach f $SIM_TB_SOURCES {
        add_files -fileset sim_1 $f
    }
    # 仿真仅启动到 0ns, 由 run_sim.tcl 显式 run -all 避免重复执行
    set_property top tb_fft32 [get_filesets sim_1]
    set_property -name {xsim.simulate.runtime} -value {0ns} -objects [get_filesets sim_1]
    update_compile_order -fileset sources_1
    update_compile_order -fileset sim_1
    close_project
    puts "工程创建完成: $PROJ_DIR/dspcma.xpr (器件 $DEVICE)"
}
