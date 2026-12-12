# run_impl.tcl: 综合 + Implementation + 报告 (H06 补跑入口)。
# 用法 (仓库根目录):
#   vivado -mode batch -source scripts/vivado/run_impl.tcl -tclargs <fft32_top|fft64_top>
# 时序未满足或实现失败时以非零码退出; 报告写入 results/vivado_impl_<top>/。

source scripts/vivado/common.tcl
check_repo_root

if {$argc < 1} {
    puts "用法: -tclargs <fft32_top|fft64_top>"
    exit 1
}
set TOP [lindex $argv 0]
if {$TOP ne "fft32_top" && $TOP ne "fft64_top"} {
    puts "未知顶层: $TOP"
    exit 1
}

if {![file exists [file join build vivado dspcma.xpr]]} {
    source scripts/vivado/create_project.tcl
}
open_project [file join build vivado dspcma.xpr]
set_property top $TOP [get_filesets sources_1]
update_compile_order -fileset sources_1

# 清理其他顶层遗留的约束文件, 生成 OOC 250 MHz 时钟约束
file mkdir [file join build vivado constraints]
foreach old [get_files -quiet -of_objects [get_filesets constrs_1]] {
    remove_files -fileset [get_filesets constrs_1] $old
}
set XDC [file join [file normalize [file join build vivado constraints]] "${TOP}.xdc"]
make_ooc_constraints $TOP $XDC
add_files -fileset constrs_1 $XDC
set_property USED_IN {synthesis implementation out_of_context} [get_files $XDC]

# 启用 Out-of-Context (OOC) 综合: 宽总线子模块不插入 IBUF/OBUF,
# 直接在 xcvu13p 上完成 opt_design -> place_design -> route_design。
set_property -name {STEPS.SYNTH_DESIGN.ARGS.MORE OPTIONS} \
    -value {-mode out_of_context} -objects [get_runs synth_1]

# 综合
reset_run synth_1
launch_runs synth_1 -jobs 8
wait_on_run synth_1
set synth_prog [get_property PROGRESS [get_runs synth_1]]
set synth_stat [get_property STATUS [get_runs synth_1]]
if {$synth_prog ne "100%" || ![string match "*Complete*" $synth_stat]} {
    puts "SYNTH FAIL: $synth_stat ($synth_prog)"
    close_project
    exit 1
}

# Implementation (执行到 route_design; 课程不要求生成 bitstream)
reset_run impl_1
launch_runs impl_1 -to_step route_design -jobs 8
wait_on_run impl_1
set impl_prog [get_property PROGRESS [get_runs impl_1]]
set impl_stat [get_property STATUS [get_runs impl_1]]
if {$impl_prog ne "100%" || ![string match "*Complete*" $impl_stat]} {
    puts "IMPL FAIL: $impl_stat ($impl_prog)"
    close_project
    exit 1
}

# 时序与资源报告
open_run impl_1
set setup_paths [get_timing_paths -max_paths 1 -setup]
set hold_paths  [get_timing_paths -max_paths 1 -hold]
if {[llength $setup_paths] == 0 || [llength $hold_paths] == 0} {
    puts "TIMING FAIL: 未找到 setup/hold 时序路径 (请检查时钟约束)"
    close_project
    exit 1
}
set WNS [get_property SLACK [lindex $setup_paths 0]]
set WHS [get_property SLACK [lindex $hold_paths 0]]
puts "Setup WNS: $WNS ns, Hold WHS: $WHS ns"

set OUTDIR [file join results "vivado_impl_$TOP"]
file mkdir $OUTDIR
report_utilization -file [file join $OUTDIR utilization.rpt]
report_timing_summary -file [file join $OUTDIR timing_summary.rpt]
report_clocks -file [file join $OUTDIR clocks.rpt]
write_checkpoint -force [file join $OUTDIR "${TOP}_routed.dcp"]
set sf [open [file join $OUTDIR summary.txt] w]
puts $sf "top=$TOP"
puts $sf "device=$DEVICE"
puts $sf "clock_period_ns=$CLK_PERIOD_NS"
puts $sf "mode=out_of_context"
puts $sf "WNS_ns=$WNS"
puts $sf "WHS_ns=$WHS"
close $sf

if {$WNS < 0 || $WHS < 0} {
    puts "TIMING FAIL: setup/hold 未满足约束 (250 MHz), 详见 $OUTDIR/timing_summary.rpt"
    close_project
    exit 1
}
puts "IMPL PASS: $TOP 资源与时序报告见 $OUTDIR"
close_project
