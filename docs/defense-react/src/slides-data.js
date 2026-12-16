export const slidesData = [
  {
    id: 'cover',
    layout: 'cover',
    theme: 'dark',
    speaker: '成员 1',
    section: '数字信号处理课程大作业 · 结题答辩',
    title: '双偏振频域 CMA 均衡与全并行硬件 FFT',
    lead: 'MATLAB 独立实现（80%） · Verilog 250 MHz 硬件 FFT（20%）',
    roadmap: [
      { tag: '成员 1 · 基础算法', title: 'FFT / 快速卷积 / 频域 CMA', desc: '自编并行蝶形 · OLA/OLS · 2×2 频域均衡与梯度截断' },
      { tag: '成员 2 · 实测实验', title: '星座图 / DD-EVM / 抽头对比', desc: '圆环原因分析 · 独立段校准 · 5–65 抽头效果对比' },
      { tag: '成员 3 · 硬件实现', title: '定点位宽 / Verilog / 布局布线', desc: 'Q10 18 bit · DSP48E2 3 拍流水 · 250 MHz 时序验证' },
    ],
    credit: ['三人分工汇报', '2026 年 12 月'],
    notes: [
      '说明三人分工主线：算法架构实现 → 实测机理诊断 → 定点与 FPGA 实现。',
      '点出硬约束：MATLAB 零内置 FFT，Verilog 零 FFT IP 与零 * 数据乘法。',
    ],
    source: 'docs/requirements.md',
  },
  {
    id: 'fft-twiddle',
    layout: 'fig-top-2col',
    theme: 'white',
    speaker: '成员 1',
    section: '成员 1 · 并行 FFT 与旋转因子（B01 / B02）',
    title: '基-2 DIT 并行蝶形与旋转因子对称复用',
    figureKey: 'figP2',
    figureFile: 'fig_p2_fft_twiddle.png',
    figureAlt: '旋转因子单位圆对称复用与自编 FFT 精度对比',
    columns: [
      {
        title: '按级向量化蝶形 + 定义式 DFT 验证',
        desc: '输入位倒序、输出自然序，同级 N/2 个蝶形一起算；和手写 O(N²) DFT 误差 ≤ 3.5×10⁻¹⁴。',
      },
      {
        title: '1/4 周期旋转因子对称优化',
        desc: '只算前 1/4 周期基础角，其余用共轭对称和半周期取反推出来；±1、±j 直接赋精确值。',
      },
    ],
    notes: [
      '讲清 fft_stage_map(N) 按级展开如何与 Verilog 全并行一一对应。',
      '指图 (a) 讲 1/4 周期基础角如何推导全圆及 ±1/±j 精确赋值，图 (b) 说明不依赖内置 fft。',
    ],
    source: 'matlab/+dspcma/+fft/',
  },
  {
    id: 'fast-conv',
    layout: 'top-2col-fig-bottom',
    theme: 'paper',
    speaker: '成员 1',
    section: '成员 1 · 快速卷积（B03 / B04）',
    title: '基于自编 FFT 的 OLA / OLS 分段快速卷积',
    figureKey: 'figP3',
    figureFile: 'fig_p3_conv_ola_ols.png',
    figureAlt: 'OLA 与 OLS 分块结构及边界用例误差对比',
    columns: [
      {
        title: 'OLA：输入不重叠，尾部 L-1 点累加',
        desc: '满足 N ≥ B+L-1 才不会混叠；OLA 把每块算出的末尾 L-1 点加到下一块开头。',
        accent: false,
      },
      {
        title: 'OLS：带 L-1 点历史输入（CMA 选用）',
        desc: '每块带上前 L-1 个原始输入、丢掉混叠前段；CMA 换抽头时不会混进旧抽头的尾部。',
        accent: true,
      },
    ],
    notes: [
      '对比 OLA 与 OLS 边界处理：一个是输出尾部叠加，一个是输入历史拼接+丢弃混叠区。',
      '强调 CMA 每 4 段更新抽头，选 OLS 避免旧抽头尾部混入；下图标明 25 项边界用例误差 10⁻¹⁶。',
    ],
    source: 'matlab/+dspcma/+convolution/',
  },
  {
    id: 'freq-cma',
    layout: 'fig-top-arrow3',
    theme: 'white',
    speaker: '成员 1',
    section: '成员 1 · 双偏振频域 CMA（B05 实现）',
    title: '2×2 蝶形频域 CMA 滤波与梯度截断',
    figureKey: 'figP4',
    figureFile: 'fig_p4_freq_cma_arch.png',
    figureAlt: '2×2 蝶形双偏振频域 CMA 架构与 OLS 缓冲排布',
    flowSteps: [
      { step: '① OLS 缓冲排布', desc: '[当前 32 点 | 中间补零 | 末尾 L-1 历史]，有效输出直接落在 1..32' },
      { step: '② 2×2 频域滤波', desc: '四支路抽头不共轭直接相乘，IFFT 取前 32 点算误差 e = R - |z|²' },
      { step: '③ 回时域截断梯度', desc: '误差补零做 FFT 乘 X* 后 IFFT，只留前 L 点累加，每 4 段更新一次' },
    ],
    notes: [
      '顺着图 (a)(b) 串讲前向 2×2 蝶形滤波和反馈频域梯度相关，强调回时域截断前 L 点再补零 FFT 的梯度约束。',
      '说明 L=33 时 N=64、L=65 时历史区同步扩至 64 且 N=128；全量 63.96 万点比对误差 4.7e-16，衔接成员 2。',
    ],
    source: 'matlab/+dspcma/+equalizer/cma_freq_run.m',
  },
  {
    id: 'code-m1',
    layout: 'code-2col',
    theme: 'paper',
    speaker: '成员 1',
    section: '成员 1 · 核心代码实现（B01 / B05）',
    title: '自编按级并行 FFT 与 2×2 频域 CMA 核心代码',
    blocks: [
      {
        file: 'matlab/+dspcma/+fft/my_fft.m',
        lang: 'matlab',
        code: `y = x(bit_reverse_index(n) + 1);
stages = log2(n);
for s = 0:stages-1
    half = 2^s;
    M = 2 * half;
    W = dspcma.fft.twiddle_table(M);
    for j = 1:half
        w = W(j);
        idx_top = j:M:n;
        idx_bot = idx_top + half;
        t = w .* y(idx_bot);
        y(idx_bot) = y(idx_top) - t;
        y(idx_top) = y(idx_top) + t;
    end
end`,
      },
      {
        file: 'matlab/+dspcma/+equalizer/cma_freq_run.m',
        lang: 'matlab',
        code: `X = dspcma.fft.my_fft([xs; zeros(N_fft-seg_len-hist_len, 1); hist_x]);
Y = dspcma.fft.my_fft([ys; zeros(N_fft-seg_len-hist_len, 1); hist_y]);
Zx = dspcma.fft.my_ifft(Hxx .* X + Hxy .* Y);
zx_seg = Zx(1:seg_len);
ex = Rx - abs(zx_seg).^2;
ax = step .* ex .* zx_seg;
Ax = dspcma.fft.my_fft([ax; zeros(N_fft - seg_len, 1)]);
Gxx = dspcma.fft.my_ifft(Ax .* conj(X));
accxx = accxx + Gxx(1:tap_len);  % 时域截断约束
if seg_in_clk == par_num
    hxx = hxx + accxx / par_num;
end`,
      },
    ],
    notes: ['展示零内置 FFT 的核心按级蝶形与 OLS 频域 CMA 梯度截断约束代码。'],
    source: 'matlab/+dspcma/+fft/ · +equalizer/',
  },
  {
    id: 'constellation',
    layout: 'fig-top-diag',
    theme: 'paper',
    speaker: '成员 2',
    section: '成员 2 · 实测星座分析（B05）',
    title: '实测均衡结果与星座圆环原因分析',
    figureKey: 'figP5',
    figureFile: 'fig_p5_constellation_diag.png',
    figureAlt: '均衡前后星座对比及 z^4 滞后自相关诊断',
    leadTitle: '为什么均衡后是圆环而不是 4 个点',
    leadSub: 'CMA 只管模长 |z|² ≈ R，不管载波相位；数据本身带有时变相位旋转。',
    checks: [
      { label: '偏振分离', desc: 'X/Y 零延迟和 ±64 拍互相关都小于 0.015，两路没有混成一路。' },
      { label: '相位检验', desc: '对输出取 z⁴ 消掉 4QAM 调制后自相关 > 0.72（打乱 < 0.01），说明相位在随时间转。' },
    ],
    notes: [
      '直接回应为何均衡后呈圆环而非 4 点：两项检验排除未收敛和偏振退化，证实存在时变相位旋转。',
    ],
    source: 'matlab/+dspcma/+metrics/',
  },
  {
    id: 'dd-evm',
    layout: 'pipeline-4step',
    theme: 'white',
    speaker: '成员 2',
    section: '成员 2 · 评估流程设计（B05 指标）',
    title: '独立校准冻结与判决导向 DD-EVM 评估流程',
    steps: [
      { num: '01', title: '前段独立校准', desc: '取评估窗前 131,072 点，只估标量增益和公共相位' },
      { num: '02', title: '固定参数后段评估', desc: '把估好的增益和相位直接用到末尾 131,072 点，不做逐点旋转' },
      { num: '03', title: '4QAM 硬判决算 EVM', desc: '按勘误不算 BER，判到最近 4QAM 点算 DD-EVM，前后口径一致' },
      { num: '04', title: '圆环极限说明', desc: '理想等模圆环直接硬判决理论 EVM 就是 44.65%，聚成 4 点需要后级载波恢复' },
    ],
    summaryCards: [
      { tag: '均衡前 → 均衡后（33 抽头）', value: '55.0% → 45.7%', desc: 'X/Y 双偏振均改善约 9 pp（≈ 1.6 dB）' },
      { tag: '等模均匀相位理论参考', value: '≈ 44.65%', desc: '实测 45.7% 已紧贴无载波恢复下的圆环参考水平' },
    ],
    formulaKey: 'eqDdEvm',
    formulaFile: 'eq_dd-evm.png',
    formulaLatex: String.raw`\mathrm{EVM}_{\mathrm{rms}} = \sqrt{\frac{\sum |s_k - r_k|^2}{\sum |r_k|^2}},\qquad \mathrm{EVM}_{\mathrm{ring}} = \sqrt{2 - \frac{4\sqrt{2}}{\pi}} \approx 44.65\%`,
    formulaText: 'EVM_rms = sqrt(Σ|s_k - r_k|² / Σ|r_k|²), EVM_ring = sqrt(2 - 4√2 / π) ≈ 44.65%',
    notes: [
      '顺着顶部 4 步讲清楚无先验符号时的公平评估设计，再带过下方前后对照与 44.65% 理论参考。',
    ],
    source: 'matlab/+dspcma/+metrics/compute_dd_evm.m',
  },
  {
    id: 'tap-sweep',
    layout: 'top-tiers-fig-bottom',
    theme: 'paper',
    speaker: '成员 2',
    section: '成员 2 · 抽头长度对比（B06）',
    title: '5–65 抽头同条件对比与 U 型变化原因',
    figureKey: 'figP67',
    figureFile: 'fig_p6_p7_evm_tapsweep.png',
    figureAlt: '均衡前后 DD-EVM、5–65 抽头 U 型曲线与 CMA 收敛过程',
    tiers: [
      { badge: '5 / 9 抽头 · 太短', desc: '重叠 4/8，N_fft=64；盖不住色散拖尾，残余 ISI 偏高', highlight: false },
      { badge: '★ 17 / 33 抽头 · 最合适', desc: '重叠 16/32，N_fft=64；覆盖信道记忆且噪声小，耗时 ~23 s', highlight: true },
      { badge: '65 抽头 · 太长', desc: '重叠同步扩到 64，N_fft 升到 128；多余抽头带入梯度噪声，耗时翻倍', highlight: false },
    ],
    notes: [
      '顶部三档点出 U 型权衡本质，底部满宽三子图清晰展示 EVM、代价 U 型曲线和收敛过程，衔接成员 3。',
    ],
    source: 'docs/report.md §6',
  },
  {
    id: 'code-m2',
    layout: 'code-2col',
    theme: 'white',
    speaker: '成员 2',
    section: '成员 2 · 核心代码实现（B04 / B05）',
    title: 'OLS 重叠保留卷积与独立校准 DD-EVM 评估',
    blocks: [
      {
        file: 'matlab/+dspcma/+convolution/ols_conv.m',
        lang: 'matlab',
        code: `H = dspcma.fft.my_fft([h; zeros(N - L, 1)]);
x_ext = [x; zeros(L - 1, 1)];
hist = zeros(L - 1, 1);
while n0 <= numel(x_ext)
    cur = x_ext(n0:min(n0 + B - 1, end));
    buf = [hist; cur; zeros(N - L + 1 - numel(cur), 1)];
    Y = dspcma.fft.my_ifft(H .* dspcma.fft.my_fft(buf));
    keep = min(B, Ly - n0 + 1);
    y(n0:n0 + keep - 1) = Y(L:L + keep - 1);
    tail = x_ext(max(1, n0 + numel(cur) - L + 1):end);
    hist = [zeros(L - 1 - numel(tail), 1); tail];
    n0 = n0 + B;
end`,
      },
      {
        file: 'matlab/+dspcma/+metrics/dd_evm.m',
        lang: 'matlab',
        code: `% 施加独立校准段冻结的标量相位与增益
s = z * exp(-1j * cal.phase) / cal.gain;
% 4QAM 硬判决参考点
[r, bits] = dspcma.metrics.demod_4qam(s);
% RMS EVM 计算与 dB 转换
res.evmm = dspcma.metrics.evm_rms(s, r);
res.evm_pct = 100 * res.evmm;
if res.evmm == 0
    res.evm_db = -Inf;
else
    res.evm_db = 20 * log10(res.evmm);
end`,
      },
    ],
    notes: ['展示 OLS 历史拼接与无先验符号时的独立校准 DD-EVM 实现。'],
    source: 'matlab/+dspcma/+convolution/ · +metrics/',
  },
  {
    id: 'fixedpoint',
    layout: 'bitwidth-arch',
    theme: 'white',
    speaker: '成员 3',
    section: '成员 3 · 定点架构设计（H02）',
    title: '8 bit 全并行接口与匹配 DSP48E2 的 Q10 定点架构',
    stages: [
      { tag: '输入总线', bits: '8 bit / 分量', detail: '512 / 1024 bit' },
      { tag: '内部数据', bits: '18 bit (Q10)', detail: '对齐 DSP B 口' },
      { tag: '旋转因子', bits: '16 bit (Q15)', detail: '对齐 DSP A 口' },
      { tag: '级间处理', bits: '×1/2 + RNE', detail: '防溢出无偏置' },
      { tag: '输出总线', bits: '8 bit 饱和', detail: '饱和计数 = 0' },
    ],
    columns: [
      {
        title: '中间保留 18 bit (Q10) 不截回 8 bit',
        desc: '如果每级都截回 8 bit，5/6 级下来误差会累积好几个 LSB；用 DSP48E2 的 18 bit B 口，入口补 10 个 0 扩成 Q10 全程算，只在最后出口截回 8 bit，单分量最大误差只有 0.500 LSB。',
      },
      {
        title: '每级除以 2 防溢出 + 96 帧验证',
        desc: '每级蝶形加减后右移 1 位（输出对应 FFT(x)/N），配合最近偶数舍入消除直流偏置；含 +127/-128 极值的 96 帧向量全程饱和计数为 0。',
      },
    ],
    formulaKey: 'eqFixedpoint',
    formulaFile: 'eq_fixedpoint.png',
    formulaLatex: String.raw`y_{\mathrm{out}}[k] = \mathrm{round}_{\mathrm{even}}\!\left(\frac{\mathrm{FFT}(x)[k]}{N}\right),\qquad \mathrm{DSP48E2}:\; A\,(16\mathrm{b}) \times B\,(18\mathrm{b}) \to P`,
    formulaText: 'y_out[k] = round_even(FFT(x)[k] / N), DSP48E2: A(16b) × B(18b) → P',
    notes: [
      '沿着 5 级大胶囊讲清位宽流，突出两件事：8 bit 接口每级 1/2 防溢出、利用 DSP48E2 原生端口零成本提精度。',
    ],
    source: 'docs/architecture.md §6',
  },
  {
    id: 'rtl-arch',
    layout: 'fig-top-4col',
    theme: 'paper',
    speaker: '成员 3',
    section: '成员 3 · Verilog 硬件架构（H01–H05）',
    title: '全并行展开、3 拍 DSP48E2 流水线与旁路对齐',
    figureKey: 'fig3',
    figureFile: 'fig3_fpga_hardware_schematic.png',
    figureAlt: 'FPGA 全并行基-2 DIT FFT 硬件原理框图与 bfly2 流水线',
    columns: [
      { title: '1. 4 层模块拆分', desc: 'dsp_mult3 → bfly2 → core → top，不用 FFT IP 和 * 乘法' },
      { title: '2. 3 层 generate for', desc: '自动展开 S 级×N/2 个蝶形，满载后每拍出 1 帧' },
      { title: '3. 3 拍乘法与旁路', desc: 'DSP 开 A/B/M/PREG=1；前两级 0 DSP，±1/±j 补 3 拍对齐' },
      { title: '4. 独立 v_shift 链', desc: '总延迟 L = 4S+2（22/26 拍），气泡期数据不停顿不丢帧' },
    ],
    notes: [
      '顺着图 1 从上到下串讲 4 个实现要点：模块化层次、全并行吞吐、DSP 3 拍硬核流水与旁路对齐、独立 valid 链。',
    ],
    source: 'rtl/common/ · rtl/fft/',
  },
  {
    id: 'fpga-impl',
    layout: 'top-3col-fig-bottom',
    theme: 'white',
    speaker: '成员 3',
    section: '成员 3 · 硬件验证与实现（H05 / H06）',
    title: '逐位仿真、250 MHz 时序收敛与器件部署',
    figureKey: 'fig2',
    figureFile: 'fig2_fpga_impl_verification.png',
    figureAlt: 'DSP 节省、布局布线资源占用与 250 MHz 时序裕量',
    columns: [
      { title: '特殊角旁路省一半 DSP', desc: '32 点 136 颗（省 57.5%），64 点 392 颗，0 BRAM' },
      { title: 'xcku5p 实测 250 MHz 通过', desc: 'WNS +0.181 / +0.100 ns，xsim 4 项仿真逐位 0 误差' },
      { title: 'xcvu13p 单 SLR Pblock', desc: '同属 UltraScale+ -2-i，单 SLR 放得下 64 点，脚本已备齐' },
    ],
    notes: [
      '顶部三句点明实现机理，底部满宽图 2 清晰展示资源与时序；评委追问 xcvu13p 时如实说明脚本与约束已齐备。',
    ],
    source: 'scripts/vivado/ · results/vivado_xcku5p_8b/',
  },
  {
    id: 'code-m3',
    layout: 'code-2col',
    theme: 'paper',
    speaker: '成员 3',
    section: '成员 3 · 核心代码实现（H01–H04）',
    title: 'Verilog 全并行展开与 3 拍 DSP48E2 实例化',
    blocks: [
      {
        file: 'rtl/fft/fft_radix2_core.v',
        lang: 'verilog',
        code: `generate
  for (gs = 0; gs < S; gs = gs + 1) begin : g_stage
    localparam integer HALF = (1 << gs);
    localparam integer MB   = (1 << (gs + 1));
    for (gb = 0; gb < N/MB; gb = gb + 1) begin : g_blk
      for (gj = 0; gj < HALF; gj = gj + 1) begin : g_bf
        localparam [34:0] TW = (N == 32) ?
            fft_tw32(gs, gj) : fft_tw64(gs, gj);
        bfly2 #(
          .SPEC(TW[34:32]), .WRE(TW[31:16]), .WIM(TW[15:0])
        ) u_bf (
          .clk(clk), .rst(rst), .en(1'b1),
          .a_re(a_r), .a_im(a_i), .b_re(b_r), .b_im(b_i),
          .u_re(stg_re[OP]), .u_im(stg_im[OP]),
          .v_re(stg_re[OQ]), .v_im(stg_im[OQ])
        );
      end
    end
  end
endgenerate`,
      },
      {
        file: 'rtl/common/dsp_mult3.v',
        lang: 'verilog',
        code: `wire signed [29:0] a_ext = {{14{a[15]}}, a};
DSP48E2 #(
  .AREG(1), .BREG(1), .MREG(1), .PREG(1),
  .CREG(0), .DREG(0), .OPMODEREG(0),
  .USE_MULT("MULTIPLY")
) u_dsp48e2 (
  .CLK(clk), .CEA1(en), .CEA2(en), .CEB1(en),
  .CEB2(en), .CEM(en), .CEP(en),
  .RSTA(rst), .RSTB(rst), .RSTM(rst), .RSTP(rst),
  .A(a_ext), .B(b), .C(48'd0),
  .ALUMODE(4'b0000),
  .OPMODE(9'b000000101), // P = A * B
  .P(p48)
);`,
      },
    ],
    notes: ['展示 3 层 generate for 全并行展开与 DSP48E2 3 拍流水线硬核例化。'],
    source: 'rtl/fft/fft_radix2_core.v · rtl/common/dsp_mult3.v',
  },
  {
    id: 'code-tb',
    layout: 'code-2col',
    theme: 'white',
    speaker: '成员 3',
    section: '成员 3 · 硬件验证代码（H05）',
    title: '96 帧定点测试向量构造与 Verilog 逐位比对',
    blocks: [
      {
        file: 'matlab/+dspcma/+fixedpoint/gen_fft_vectors.m',
        lang: 'matlab',
        code: `rng(cfg.rng_seed, 'twister');
defs = {
  'impulse0', '冲激 e0',       @() case_impulse(N, 1)
  'impulsel', '末位冲激',      @() case_impulse(N, N)
  'constant', '常数 100(1+1j)', @() 100*(ones(N,1)+1j*ones(N,1))
  'toneq000', '1/4 频点单音',  @() case_tone(N)
  'random00', '均匀随机整数',  @() case_random(N, 2)
  'extreme0', '极值 +127/-128', @() case_extreme(N)
};
for f = 1:8  % 6 场景 × 8 帧 × 2 点数 = 96 帧
    [Xexp(:, f), st] = dspcma.fixedpoint.fft_fixed_model(Xin(:, f), N);
end
write_frames(sprintf('fft%d_in_%s.mem', N, name), Xin, N);
write_frames(sprintf('fft%d_exp_%s.mem', N, name), Xexp, N);`,
      },
      {
        file: 'rtl/tb/tb_fft32.v',
        lang: 'verilog',
        code: `function [511:0] pack_in(input integer base);
  for (kk = 0; kk < N; kk = kk + 1) begin
    pack_in[16*kk +: 8]     = vin[base + 2*kk];     // Re
    pack_in[16*kk + 8 +: 8] = vin[base + 2*kk + 1]; // Im
  end
endfunction
// 相位 A: 连续流 8 帧背靠背 + 相位 B: 随机空拍气泡 + 相位 C: 中途复位
read_file({vdir, "/fft32_in_",  n8, ".mem"}, 0);
read_file({vdir, "/fft32_exp_", n8, ".mem"}, 1);
for (f = 0; f < FRAMES; f = f + 1) begin
  @(negedge clk);
  din = pack_in(f * BYTES);
  in_valid = 1;
end
if (out_valid && dout !== pack_exp(out_frames * BYTES)) errors = errors + 1;`,
      },
    ],
    notes: ['展示 6 类场景（含 +127/-128 极值）96 帧向量生成与 Testbench 三相位逐位对照。'],
    source: 'matlab/+dspcma/+fixedpoint/gen_fft_vectors.m · rtl/tb/tb_fft32.v',
  },
  {
    id: 'summary',
    layout: 'summary-split',
    theme: 'dark',
    speaker: '成员 3',
    section: '总结与复现 · B01–H06',
    title: '从 MATLAB 算法到 250 MHz 全并行硬件',
    pillars: [
      { tag: '基础任务 · 80%', title: 'MATLAB 算法与实测分析', desc: '并行 FFT · 1/4 周期旋转因子 · OLA/OLS · 2×2 频域 CMA · 5–65 抽头 DD-EVM 对比' },
      { tag: '进阶任务 · 20%', title: 'Verilog 全并行 FFT 硬件实现', desc: 'Q10 18 bit 定点 · 3 层 generate for 展开 · DSP48E2 3 拍流水 · 250 MHz 时序通过' },
    ],
    commands: [
      'python3 scripts/prepare_data.py',
      'matlab -batch "addpath(\'matlab\'); run_all"',
      'python3 scripts/check_rules.py',
      'scripts/vivado/run_all.sh',
    ],
    commandLabels: ['1. 数据校验', '2. 算法与定点向量', '3. 规范检查 (7/7)', '4. Vivado 仿真与实现'],
    closing: '感谢聆听，欢迎老师同学提问！',
    notes: ['30 秒收尾，回顾算法与硬件两大实现成果及一键复现入口。'],
    source: 'README.md',
  },
];
