source scripts/vivado/common.tcl
check_repo_root

if {$argc < 1} {
    puts "Usage: -tclargs <tb32|tb64|mult|bfly>"
    exit 1
}
set sel [lindex $argv 0]
set TOPMAP {tb32 tb_fft32 tb64 tb_fft64 mult tb_dsp_mult3 bfly tb_bfly2}
if {[dict exists $TOPMAP $sel]} {
    set TOP [dict get $TOPMAP $sel]
} else {
    puts "Unknown case: $sel"
    exit 1
}

if {![file exists [file join build vivado dspcma.xpr]]} {
    source scripts/vivado/create_project.tcl
}
open_project [file join build vivado dspcma.xpr]
set_property top $TOP [get_filesets sim_1]
set_property -name {xsim.simulate.runtime} -value {0ns} -objects [get_filesets sim_1]
update_compile_order -fileset sim_1

set VDIR [file normalize [file join [pwd] rtl tb vectors]]
set_property -name {xsim.simulate.xsim.more_options} \
    -value "-testplusarg vectors=$VDIR" -objects [get_filesets sim_1]

launch_simulation
run -all
catch {close_sim -force}

set SIMDIR [file join [pwd] build vivado dspcma.sim sim_1 behav xsim]
set LOG ""
foreach cand {simulate.log xsim.log elaborate.log xelab.log} {
    set p [file join $SIMDIR $cand]
    if {[file exists $p]} {
        set LOG $p
        break
    }
}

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
close_project
if {$pass} {
    puts "VIVADO_SIM PASS ($TOP) -> $SIM_OUT/${sel}.log"
} else {
    puts "VIVADO_SIM FAIL ($TOP): see $LOG"
    exit 1
}
