# common.tcl: Vivado 工程公共配置 (AGENTS 5/8.3)。
# 器件与约束按需求截图录入; 路径一律相对仓库根, 由调用方先 cd 到仓库根。
# 工具版本: Vivado 2022.1+ (xcvu13p 支持)。

set DEVICE    "xcvu13p-flga2577-2-i"
set CLK_PERIOD_NS 4.0        ;# 250 MHz (需求: 在 250 MHz 时钟下运行 Implementation)
set CLK_PORT      "clk"

# 综合源清单 (不含任何 IP; 乘法为 DSP48E2 原语包装, H04)
set SYNTH_SOURCES {
    rtl/common/dsp_mult3.v
    rtl/common/bfly2.v
    rtl/fft/fft_radix2_core.v
    rtl/fft/fft32_top.v
    rtl/fft/fft64_top.v
}
set INCLUDE_DIRS { rtl/fft }

# 仿真附加源清单: 仅放 testbench。
# Vivado sim_1 会自动继承 sources_1 (含 rtl/common/dsp_mult3.v 的真实
# DSP48E2 原语, 由 Vivado 内置 unisims_ver 库仿真), 不重复加入 RTL 源码,
# 也不加入 rtl/sim/dsp_mult3_sim.v (避免 VRFC 10-2063 模块重复定义)。
set SIM_TB_SOURCES {
    rtl/tb/tb_dsp_mult3.v
    rtl/tb/tb_bfly2.v
    rtl/tb/tb_fft32.v
    rtl/tb/tb_fft64.v
}

proc check_repo_root {} {
    if {![file exists [file join [pwd] AGENTS.md]]} {
        puts "ERROR: 请在仓库根目录运行 (未找到 AGENTS.md)"
        exit 1
    }
}

# 生成 Out-of-Context (OOC) 时钟约束。
# 说明: fft32_top / fft64_top 为 1060 / 2084 bit 超宽全并行总线子模块,
# 超过 xcvu13p-flga2577 封装物理 IO 总数; 采用标准 OOC 模式评估内部
# LUT/FF/DSP/BRAM 资源占用与 250 MHz (4.0 ns) 布局布线后时序。
proc make_ooc_constraints {top_name xdc_path} {
    set f [open $xdc_path w]
    puts $f "# 自动生成: scripts/vivado/run_impl.tcl (OOC 时钟约束, $top_name)"
    puts $f "create_clock -period $::CLK_PERIOD_NS -name sys_clk \[get_ports {$::CLK_PORT}\]"
    close $f
    puts "OOC 时钟约束已生成: $xdc_path (period = $::CLK_PERIOD_NS ns)"
}
