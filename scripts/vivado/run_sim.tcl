# run_sim.tcl: Vivado xsim 行为仿真 (H05 补跑入口)。
# 用法 (仓库根目录):
#   vivado -mode batch -source scripts/vivado/run_sim.tcl -tclargs <tb32|tb64|mult|bfly>
# 各 TB 自检并打印 PASS/FAIL; 存在 FAIL 时以非零码退出。
source scripts/vivado/common.tcl
check_repo_root

if {$argc < 1} {
    puts "用法: -tclargs <tb32|tb64|mult|bfly>"
    exit 1
}
set sel [lindex $argv 0]
set TOPMAP {tb32 tb_fft32 tb64 tb_fft64 mult tb_dsp_mult3 bfly tb_bfly2}
if {[dict exists $TOPMAP $sel]} {
    set TOP [dict get $TOPMAP $sel]
} else {
    puts "未知用例: $sel"
    exit 1
}

if {![file exists [file join build vivado dspcma.xpr]]} {
    source scripts/vivado/create_project.tcl
}
open_project [file join build vivado dspcma.xpr]
set_property top $TOP [get_filesets sim_1]
set_property -name {xsim.simulate.runtime} -value {0ns} -objects [get_filesets sim_1]
update_compile_order -fileset sim_1

# xsim 运行目录非仓库根: 通过 plusarg 传入向量目录 (TB 支持 +vectors=)。
# file normalize 在 Windows 下输出正斜杠路径, Verilog $fopen 与 xsim 均兼容。
set VDIR [file normalize [file join [pwd] rtl tb vectors]]
set_property -name {xsim.simulate.xsim.more_options} \
    -value "-testplusarg vectors=$VDIR" -objects [get_filesets sim_1]

launch_simulation
run -all

# Vivado xsim 默认日志名为 simulate.log (兼容旧名 xsim.log)
set SIMDIR [get_property DIRECTORY [current_simulation]]
set LOG ""
foreach cand {simulate.log xsim.log elaborate.log xelab.log} {
    set p [file join $SIMDIR $cand]
    if {[file exists $p]} {
        set LOG $p
        break
    }
}

# 保存一份日志到 results/vivado_sim/ 便于带回存档
set SIM_OUT [file join results vivado_sim]
file mkdir $SIM_OUT
if {$LOG ne "" && [file exists $LOG]} {
    file copy -force $LOG [file join $SIM_OUT "${sel}.log"]
}

set pass 0
if {$LOG ne "" && [file exists $LOG]} {
    set fh [open $LOG r]
    set content [read $fh]
    close $fh
    if {[string first "PASS" $content] >= 0 && [string first "FAIL" $content] < 0} {
        set pass 1
    }
}
close_sim -force
close_project
if {$pass} {
    puts "VIVADO_SIM PASS ($TOP) — 日志已保存至 $SIM_OUT/${sel}.log"
} else {
    puts "VIVADO_SIM FAIL ($TOP): 详见 $LOG"
    exit 1
}
