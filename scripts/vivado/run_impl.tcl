source scripts/vivado/common.tcl
check_repo_root

set JOBS 2
if {[info exists ::env(VIVADO_JOBS)] && $::env(VIVADO_JOBS) ne ""} {
    set JOBS $::env(VIVADO_JOBS)
}

if {$argc < 1} {
    puts "Usage: -tclargs <fft32_top|fft64_top>"
    exit 1
}
set TOP [lindex $argv 0]
if {$TOP ne "fft32_top" && $TOP ne "fft64_top"} {
    puts "Unknown top: $TOP"
    exit 1
}

if {![file exists [file join build vivado dspcma.xpr]]} {
    source scripts/vivado/create_project.tcl
}
open_project [file join build vivado dspcma.xpr]
set_property top $TOP [get_filesets sources_1]
update_compile_order -fileset sources_1

file mkdir [file join build vivado constraints]
foreach old [get_files -quiet -of_objects [get_filesets constrs_1]] {
    remove_files -fileset [get_filesets constrs_1] $old
}
set XDC [file join [file normalize [file join build vivado constraints]] "${TOP}.xdc"]
make_ooc_constraints $TOP $XDC
add_files -fileset constrs_1 $XDC
set_property USED_IN {synthesis implementation out_of_context} [get_files $XDC]

set_property -name {STEPS.SYNTH_DESIGN.ARGS.MORE OPTIONS} \
    -value {-mode out_of_context} -objects [get_runs synth_1]

reset_run synth_1
launch_runs synth_1 -jobs $JOBS
wait_on_run synth_1
set synth_prog [get_property PROGRESS [get_runs synth_1]]
set synth_stat [get_property STATUS [get_runs synth_1]]
if {$synth_prog ne "100%" || ![string match "*Complete*" $synth_stat]} {
    puts "SYNTH FAIL: $synth_stat ($synth_prog)"
    close_project
    exit 1
}

reset_run impl_1
launch_runs impl_1 -to_step route_design -jobs $JOBS
wait_on_run impl_1
set impl_prog [get_property PROGRESS [get_runs impl_1]]
set impl_stat [get_property STATUS [get_runs impl_1]]
if {$impl_prog ne "100%" || ![string match "*Complete*" $impl_stat]} {
    puts "IMPL FAIL: $impl_stat ($impl_prog)"
    close_project
    exit 1
}

open_run impl_1
set setup_paths [get_timing_paths -max_paths 1 -setup]
set hold_paths  [get_timing_paths -max_paths 1 -hold]
if {[llength $setup_paths] == 0 || [llength $hold_paths] == 0} {
    puts "TIMING FAIL: no setup/hold timing paths found"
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
    puts "TIMING FAIL: setup/hold violation at 250 MHz, see $OUTDIR/timing_summary.rpt"
    close_project
    exit 1
}
puts "IMPL PASS: $TOP reports saved to $OUTDIR"
close_project
