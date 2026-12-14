// dsp_mult3: 16x18 有符号乘法器, 3 拍数据延迟 (AGENTS H04)。
// 综合实现: DSP48E2 原语 (原生 27x18 有符号乘法, 单次实乘仅占 1 个 DSP48E2)。
// 流水线配置 AREG=BREG=MREG=PREG=1 => 3 拍全收在 DSP48E2 内部
// (与 rtl/sim/dsp_mult3_sim.v 口径一致, 关键路径收在 DSP 内部)。
// OPMODE = 9'b000000101 (W=0, Z=0, Y=M, X=M -> P = A*B, UG579)。
// 控制/未用通道寄存器设为 0 (输入接常量), 避免复位首拍控制信号未锁存。
// 仿真实现: Vivado xsim 直接调用官方 unisims_ver 中的 DSP48E2 仿真本文件;
// 开源仿真器无 Xilinx 单元库时使用 rtl/sim/dsp_mult3_sim.v。
module dsp_mult3 (
    input  wire               clk,
    input  wire               rst,     // 同步高有效: 清空本原语全部流水级
    input  wire               en,      // 流水线使能, 低时冻结
    input  wire signed [15:0] a,       // Q15 旋转因子 (16 bit)
    input  wire signed [17:0] b,       // Q10 内部数据 (18 bit)
    output wire signed [32:0] p        // = a*b (Q25, 33 bit), 恰 3 个 en 有效拍后有效
);
    // 乘法器 27x18 有符号: A 高位符号扩展至 30 bit, B 直接满宽接入 18 bit
    wire signed [29:0] a_ext = {{14{a[15]}}, a};
    wire signed [17:0] b_ext = b;
    wire [47:0] p48;

    DSP48E2 #(
        .AREG(1),
        .ACASCREG(1),
        .BREG(1),
        .BCASCREG(1),
        .MREG(1),
        .PREG(1),            // A/B(1) -> M(2) -> P(3), 恰 3 拍
        .CREG(0),
        .DREG(0),
        .ADREG(0),
        .ALUMODEREG(0),
        .CARRYINREG(0),
        .CARRYINSELREG(0),
        .INMODEREG(0),
        .OPMODEREG(0),
        .USE_MULT("MULTIPLY")
    ) u_dsp48e2 (
        .CLK          (clk),
        .CEA1         (en),
        .CEA2         (en),
        .CEAD         (en),
        .CEALUMODE    (en),
        .CEB1         (en),
        .CEB2         (en),
        .CEC          (en),
        .CECARRYIN    (en),
        .CECTRL       (en),
        .CED          (en),
        .CEINMODE     (en),
        .CEM          (en),
        .CEP          (en),
        .RSTA         (rst),
        .RSTB         (rst),
        .RSTM         (rst),
        .RSTP         (rst),
        .RSTC         (rst),
        .RSTD         (rst),
        .RSTCTRL      (rst),
        .RSTALUMODE   (rst),
        .RSTALLCARRYIN(rst),
        .RSTINMODE    (rst),
        .A            (a_ext),
        .B            (b_ext),
        .C            (48'd0),
        .D            (27'd0),
        .ALUMODE      (4'b0000),      // P = Z + W + X + Y + CIN
        .OPMODE       (9'b000000101), // W=0, Z=0, Y=01(M), X=01(M) -> A*B
        .CARRYIN      (1'b0),
        .CARRYINSEL   (3'b000),
        .INMODE       (5'b00000),
        .ACIN         (30'd0),
        .BCIN         (18'd0),
        .PCIN         (48'd0),
        .CARRYCASCIN  (1'b0),
        .MULTSIGNIN   (1'b0),
        .P            (p48),
        .ACOUT        (),
        .BCOUT        (),
        .CARRYCASCOUT (),
        .CARRYOUT     (),
        .MULTSIGNOUT  (),
        .OVERFLOW     (),
        .PATTERNDETECT(),
        .PATTERNBDETECT(),
        .PCOUT        (),
        .UNDERFLOW    (),
        .XOROUT       ()
    );

    assign p = p48[32:0];
endmodule
