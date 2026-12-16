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
      { tag: '第一部分 · 基础算法', title: 'FFT / 快速卷积 / 频域 CMA', desc: '自编并行蝶形 · OLA/OLS · 2×2 频域均衡与梯度截断' },
      { tag: '第二部分 · 实测实验', title: '星座图 / DD-EVM / 抽头对比', desc: '圆环原因分析 · 独立段校准 · 5–65 抽头效果对比' },
      { tag: '第三部分 · 硬件实现', title: '模块层级 / Q10 优化 / 250 MHz 实测', desc: '3 拍 DSP48E2 · 18 bit 防溢出 · 96 帧双层验证' },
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
    section: '并行 FFT 与旋转因子',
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
    section: '快速卷积',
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
    section: '双偏振频域 CMA',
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
    section: '核心代码实现',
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
    section: '实测星座分析',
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
    section: '评估流程设计',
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
    section: '抽头长度对比',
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
    section: '核心代码实现',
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
    id: 'rtl-arch',
    layout: 'fig-code-left-list-right',
    theme: 'paper',
    speaker: '成员 3',
    section: '硬件结构',
    title: 'Verilog 全并行 FFT 硬件结构',
    figureKey: 'fig3',
    figureFile: 'fig3_fpga_hardware_schematic.png',
    figureAlt: 'FPGA 全并行基-2 DIT FFT 硬件原理框图与 bfly2 流水线',
    codeBlock: {
      file: 'rtl/fft/fft_radix2_core.v（循环展开蝶形布线）',
      lang: 'verilog',
      code: `generate
  for (gs = 0; gs < S; gs = gs + 1) begin : g_stage
    localparam integer HALF = (1 << gs), MB = (1 << (gs + 1));
    for (gb = 0; gb < N/MB; gb = gb + 1) begin : g_blk
      for (gj = 0; gj < HALF; gj = gj + 1) begin : g_bf
        localparam [34:0] TW = (N == 32) ? fft_tw32(gs, gj) : fft_tw64(gs, gj);
        bfly2 #(.SPEC(TW[34:32]), .WRE(TW[31:16]), .WIM(TW[15:0])) u_bf (
          .clk(clk), .rst(rst), .en(1'b1), .a_re(a_r), .a_im(a_i),
          .b_re(b_r), .b_im(b_i), .u_re(stg_re[OP]), .u_im(stg_im[OP]),
          .v_re(stg_re[OQ]), .v_im(stg_im[OQ]));
      end
    end
  end
endgenerate`,
    },
    columns: [
      { title: '1. DSP 配置为 3 拍', desc: 'dsp_mult3 例化 DSP48E2，打开输入、乘积和输出三级寄存器，单次乘法固定 3 拍，不用 * 运算符。' },
      { title: '2. ±1、±j 旁路补时序', desc: '±1、±j 旋转因子不进乘法器，通过 3 级寄存器补齐拍数，再由输出寄存器合并，单级蝶形共 4 拍。' },
      { title: '3. 循环展开蝶形布线', desc: '左下代码用三层 generate for 展开全部 S 级 × N/2 个蝶形与位倒序连线，无时分复用。' },
      { title: '4. 总拍数', desc: '入口 1 拍 + S 级 × 4 拍 + 出口 1 拍，总延迟 L = 4S+2（32 点 22 拍 / 64 点 26 拍，II = 1 拍）。' },
    ],
    notes: [
      '照着左侧框图和展开代码依次讲四点：DSP 配置 3 拍 → ±1/±j 走 3 级寄存器补时序并合并 → generate for 展开蝶形布线 → 总延迟 22/26 拍。',
    ],
    source: 'rtl/common/ · rtl/fft/',
  },
  {
    id: 'fixedpoint',
    layout: 'opt-with-code',
    theme: 'white',
    speaker: '成员 3',
    section: '硬件优化',
    title: 'DSP 用量、精度与边界条件优化',
    stages: [
      { tag: '输入总线', bits: '8 bit / 分量', detail: '512 / 1024 bit' },
      { tag: '低位补零', bits: '18 bit (Q10)', detail: '直连 DSP B 口' },
      { tag: '旋转因子', bits: '16 bit (Q15)', detail: '前两级 0 DSP' },
      { tag: '级间位移', bits: '×1/2 + RNE', detail: '防溢出不截 8b' },
      { tag: '输出截位', bits: '8 bit 饱和', detail: 'sat_cnt = 0' },
    ],
    columns: [
      {
        title: 'DSP 用量优化',
        desc: '±1、±j 旋转因子不用 DSP；前两级只有 +1 和 −j、前两级 0 DSP；32 点仅 136 颗（−57.5%），64 点仅 392 颗（−49.0%），0 BRAM。',
      },
      {
        title: '精度优化',
        desc: '入口低位补 10 个 0 扩至 18 位（Q10）直连 DSP48E2 18 bit B 口（0 额外 DSP）；中间全程 18 位不截回，仅在输出截回 8 位。',
      },
      {
        title: '边界条件保护',
        desc: '独立 valid 校验位随数据同步推进，防止空拍脏数据流出；每级右移 1 位（/2）+ 半偶舍入防溢出，sat_cnt = 0。',
      },
    ],
    codeBlock: {
      file: 'dsp_mult3.v & fft_radix2_core.v（18b 直连 + 校验位链）',
      lang: 'verilog',
      code: `// 16b 旋转因子符号扩展进 A 口，18b Q10 数据直连 B 口，3 拍流水
wire signed [29:0] a_ext = {{14{a[15]}}, a};
DSP48E2 #(.AREG(1), .BREG(1), .MREG(1), .PREG(1), .USE_MULT("MULTIPLY"))
u_dsp (.CLK(clk), .A(a_ext), .B(b), .C(48'd0),
       .ALUMODE(4'b0000), .OPMODE(9'b000000101), .P(p48));

// 独立 valid 校验位延迟链（防空拍脏数据流出）
reg [4*S+2:1] v_shift;
always @(posedge clk) begin
  if (rst) v_shift <= {(4*S+2){1'b0}};
  else     v_shift <= {v_shift[4*S+1:1], in_valid};
end`,
    },
    formulaKey: 'eqFixedpoint',
    formulaFile: 'eq_fixedpoint.png',
    formulaLatex: String.raw`y_{\mathrm{out}}[k] = \mathrm{round}_{\mathrm{even}}\!\left(\frac{\mathrm{FFT}(x)[k]}{N}\right),\qquad \mathrm{DSP48E2}:\; A\,(16\mathrm{b}) \times B\,(18\mathrm{b}) \to P`,
    formulaText: 'y_out[k] = round_even(FFT(x)[k] / N), DSP48E2: A(16b) × B(18b) → P',
    notes: [
      '从三个维度讲优化并结合右侧代码：DSP 用量（±1/±j 与前两级 0 DSP）、精度（补零至 18 位直连 B 口仅末级截回 8 位）、边界条件（valid 校验位防脏数据 + 位移防溢出）。',
    ],
    source: 'rtl/common/dsp_mult3.v · docs/architecture.md §6',
  },
  {
    id: 'verify-acc',
    layout: 'acc-verify-split',
    theme: 'paper',
    speaker: '成员 3',
    section: '精度验证',
    title: '6 类测试集构造与双层定点精度验证',
    datasets: [
      { name: 'impulse0', label: '首点冲激 e0', desc: '检验幅值定标与各级蝶形连通性' },
      { name: 'impulsel', label: '末点冲激 e(N-1)', desc: '覆盖最高频相位旋转与位倒序边界' },
      { name: 'constant', label: '常数 100(1+1j)', desc: '检验直流分量累加与 /N 缩放精度' },
      { name: 'toneq000', label: '1/4 频点单音', desc: '验证单频能量集中与虚实部符号' },
      { name: 'random00', label: '均匀随机整数', desc: '覆盖一般随机输入下的统计量化误差' },
      { name: 'extreme0', label: '满幅极值 +127/−128', desc: '压力测试最坏动态范围与防溢出能力', highlight: true },
    ],
    metrics: [
      { tag: 'MATLAB 定点模型比对', value: '0 误差', desc: '6 类 × 8 帧 × 2 点数 = 96 帧，xsim 4/4 全 PASS，100% 逐位一致' },
      { tag: 'MATLAB 浮点比对', value: '0.500011 LSB', desc: '单分量最大误差逼近 0.5 LSB 理论下限，全程 sat_cnt = 0' },
    ],
    codeBlock: {
      file: 'matlab/+dspcma/+fixedpoint/gen_fft_vectors.m',
      lang: 'matlab',
      code: `rng(cfg.rng_seed, 'twister');
defs = {
  'impulse0', '冲激 e0',        @() case_impulse(N, 1)
  'impulsel', '末位冲激',       @() case_impulse(N, N)
  'constant', '常数 100(1+1j)', @() 100*(ones(N,1)+1j*ones(N,1))
  'toneq000', '1/4 频点单音',   @() case_tone(N)
  'random00', '均匀随机整数',   @() case_random(N, 2)
  'extreme0', '极值 +127/-128', @() case_extreme(N)
};
for f = 1:8  % 6 场景 × 8 帧 × 2 点数 = 96 帧
    [Xexp(:, f), st] = dspcma.fixedpoint.fft_fixed_model(Xin(:, f), N);
end
write_frames(sprintf('fft%d_in_%s.mem',  N, name), Xin,  N);
write_frames(sprintf('fft%d_exp_%s.mem', N, name), Xexp, N);`,
    },
    notes: [
      '介绍 6 类场景 × 8 帧共 96 帧测试集（含 extreme0 满幅极值），以及与 MATLAB 定点 0 误差逐位一致、与浮点最大误差 0.500011 LSB、sat_cnt = 0 的双层验证结果。',
    ],
    source: 'matlab/+dspcma/+fixedpoint/gen_fft_vectors.m',
  },
  {
    id: 'verify-timing',
    layout: 'timing-verify-split',
    theme: 'white',
    speaker: '成员 3',
    section: '时序验证',
    title: '250 MHz 时序验证、资源统计与时序优化',
    figureKey: 'fig4',
    figureFile: 'fig4_fpga_timing_res.png',
    figureAlt: '250 MHz 时钟周期组成、时序裕量与布局布线资源消耗',
    columns: [
      { title: '250 MHz 实测 WNS 全正、0 违例', desc: 'OOC 布局布线 32 点 WNS +0.181 ns（261.85 MHz）、64 点 +0.100 ns（256.41 MHz），0 BRAM、0 Latch。' },
      { title: '流水切分与单 SLR 约束优化', desc: 'DSP48E2 内部 3 拍硬核流水 + 第 4 拍独立加减舍入切短关键路径；xcvu13p 配单 SLR Pblock 避免跨片布线延迟。' },
      { title: '三相位时序控制仿真全通过', desc: 'tb_fft32/64 覆盖连续流、随机空拍气泡与中途复位三相位，延迟恒定 22/26 拍、无丢帧乱序。' },
    ],
    codeBlock: {
      file: 'rtl/tb/tb_fft32.v（三相位时序与逐位断言）',
      lang: 'verilog',
      code: `// 相位 A: 连续 8 帧背靠背 | 相位 B: 随机空拍气泡 | 相位 C: 中途复位
read_file({vdir, "/fft32_in_",  n8, ".mem"}, 0);
read_file({vdir, "/fft32_exp_", n8, ".mem"}, 1);
for (f = 0; f < FRAMES; f = f + 1) begin
  @(negedge clk);
  din = pack_in(f * BYTES);
  in_valid = 1'b1;
end
if (out_valid && dout !== pack_exp(out_frames * BYTES))
  errors = errors + 1;  // xsim 4/4 全 PASS, errors == 0`,
    },
    notes: [
      '结合左侧资源/时序双联图与右侧要点及 tb_fft32 代码，说明 250 MHz OOC 实现 WNS 全正零违例、关键路径切分与单 SLR 约束优化，以及连续流/气泡/中途复位三相位仿真结果。',
    ],
    source: 'rtl/tb/tb_fft32.v · results/vivado_xcku5p_8b/',
  },
  {
    id: 'summary',
    layout: 'summary-split',
    theme: 'dark',
    speaker: '成员 3',
    section: '总结与复现',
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
