set DEVICE "xcvu13p-flga2577-2-i"
if {[info exists ::env(VIVADO_DEVICE)] && $::env(VIVADO_DEVICE) ne ""} {
    set DEVICE $::env(VIVADO_DEVICE)
}
set CLK_PERIOD_NS 4.0
set CLK_PORT      "clk"

set SYNTH_SOURCES {
    rtl/common/dsp_mult3.v
    rtl/common/bfly2.v
    rtl/fft/fft_radix2_core.v
    rtl/fft/fft32_top.v
    rtl/fft/fft64_top.v
}
set INCLUDE_DIRS { rtl/fft }

set SIM_TB_SOURCES {
    rtl/tb/tb_dsp_mult3.v
    rtl/tb/tb_bfly2.v
    rtl/tb/tb_fft32.v
    rtl/tb/tb_fft64.v
}

proc check_repo_root {} {
    if {![file exists [file join [pwd] AGENTS.md]]} {
        puts "ERROR: run from repo root (AGENTS.md not found)"
        exit 1
    }
}

proc make_ooc_constraints {top_name xdc_path} {
    set f [open $xdc_path w]
    puts $f "# Auto-generated OOC clock constraint for $top_name"
    puts $f "create_clock -period $::CLK_PERIOD_NS -name sys_clk \[get_ports {$::CLK_PORT}\]"
    close $f
    puts "OOC constraint generated: $xdc_path (period = $::CLK_PERIOD_NS ns)"
}
