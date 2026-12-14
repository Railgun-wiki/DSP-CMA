`timescale 1ns/1ps
// tb_bfly2: butterfly verification (Q10 18-bit data, Q15 16-bit twiddle, round-half-even + bypass).
module tb_bfly2;
    reg clk = 0, rst = 1, en = 0;
    reg signed [17:0] a_re = 0, a_im = 0, b_re = 0, b_im = 0;
    reg signed [17:0] b3_re = 1024, b3_im = 2048;
    reg signed [17:0] a5_re = 0, a5_im = 0, b5_re = 1024, b5_im = 1024;
    reg signed [17:0] a6_re = 0, a6_im = 0, b6_re = 3, b6_im = -1;

    wire signed [17:0] u1_re, u1_im, v1_re, v1_im; wire sat1;
    wire signed [17:0] u2_re, u2_im, v2_re, v2_im; wire sat2;
    wire signed [17:0] u3_re, u3_im, v3_re, v3_im; wire sat3;
    wire signed [17:0] u4_re, u4_im, v4_re, v4_im; wire sat4;
    wire signed [17:0] u5_re, u5_im, v5_re, v5_im; wire sat5;
    wire signed [17:0] u6_re, u6_im, v6_re, v6_im; wire sat6;
    integer errors;

    always #5 clk = ~clk;

    task wait4;
        begin
            repeat (4) @(negedge clk);
        end
    endtask

    task chk_fail(input [255:0] name, input signed [17:0] w_re, input signed [17:0] w_im,
                  input signed [17:0] x_re, input signed [17:0] x_im,
                  input signed [17:0] eu_re, input signed [17:0] eu_im,
                  input signed [17:0] ev_re, input signed [17:0] ev_im);
        begin
            if (w_re !== eu_re || w_im !== eu_im || x_re !== ev_re || x_im !== ev_im) begin
                errors = errors + 1;
                $display("FAIL %0s: u=(%0d,%0d) v=(%0d,%0d) exp u=(%0d,%0d) v=(%0d,%0d)",
                    name, w_re, w_im, x_re, x_im, eu_re, eu_im, ev_re, ev_im);
            end
        end
    endtask

    bfly2 #(.SPEC(1)) dut1 (.clk(clk), .rst(rst), .en(en),
        .a_re(a_re), .a_im(a_im), .b_re(b_re), .b_im(b_im),
        .u_re(u1_re), .u_im(u1_im), .v_re(v1_re), .v_im(v1_im), .sat(sat1));
    bfly2 #(.SPEC(2)) dut2 (.clk(clk), .rst(rst), .en(en),
        .a_re(a_re), .a_im(a_im), .b_re(b_re), .b_im(b_im),
        .u_re(u2_re), .u_im(u2_im), .v_re(v2_re), .v_im(v2_im), .sat(sat2));
    bfly2 #(.SPEC(3)) dut3 (.clk(clk), .rst(rst), .en(en),
        .a_re(a_re), .a_im(a_im), .b_re(b3_re), .b_im(b3_im),
        .u_re(u3_re), .u_im(u3_im), .v_re(v3_re), .v_im(v3_im), .sat(sat3));
    bfly2 #(.SPEC(4)) dut4 (.clk(clk), .rst(rst), .en(en),
        .a_re(a_re), .a_im(a_im), .b_re(b3_re), .b_im(b3_im),
        .u_re(u4_re), .u_im(u4_im), .v_re(v4_re), .v_im(v4_im), .sat(sat4));
    bfly2 #(.SPEC(0), .WRE(-23170), .WIM(-23170)) dut5 (
        .clk(clk), .rst(rst), .en(en),
        .a_re(a5_re), .a_im(a5_im), .b_re(b5_re), .b_im(b5_im),
        .u_re(u5_re), .u_im(u5_im), .v_re(v5_re), .v_im(v5_im), .sat(sat5));
    bfly2 #(.SPEC(1)) dut6 (.clk(clk), .rst(rst), .en(en),
        .a_re(a6_re), .a_im(a6_im), .b_re(b6_re), .b_im(b6_im),
        .u_re(u6_re), .u_im(u6_im), .v_re(v6_re), .v_im(v6_im), .sat(sat6));

    initial begin
        errors = 0;
        rst = 1; en = 0;
        a_re = 1024; a_im = 1024; b_re = 2048; b_im = 0;
        b3_re = 1024; b3_im = 2048;
        a5_re = 0; a5_im = 0; b5_re = 1024; b5_im = 1024;
        a6_re = 0; a6_im = 0; b6_re = 3; b6_im = -1;
        repeat (12) @(negedge clk);
        rst = 0; en = 1;
        @(negedge clk);

        wait4;
        chk_fail("spec1 +1", u1_re, u1_im, v1_re, v1_im, 1536, 512, -512, 512);
        chk_fail("spec2 -1", u2_re, u2_im, v2_re, v2_im, -512, 512, 1536, 512);
        wait4;
        chk_fail("spec3 -1j", u3_re, u3_im, v3_re, v3_im, 1536, 0, -512, 1024);
        chk_fail("spec4 +1j", u4_re, u4_im, v4_re, v4_im, -512, 1024, 1536, 0);
        wait4;
        chk_fail("general_mult", u5_re, u5_im, v5_re, v5_im, 0, -724, 0, 724);
        wait4;
        chk_fail("round_half_even", u6_re, u6_im, v6_re, v6_im, 2, 0, -2, 0);

        a_re = 1024; a_im = 1024; b_re = 2048; b_im = 0;
        en = 0;
        repeat (3) @(negedge clk);
        if (u1_re !== 1536 || u1_im !== 512) begin
            errors = errors + 1;
            $display("FAIL freeze u1=(%0d,%0d)", u1_re, u1_im);
        end

        if (errors == 0)
            $display("TB_BFLY2 PASS");
        else
            $display("TB_BFLY2 FAIL errors=%0d", errors);
        $finish;
    end
endmodule
