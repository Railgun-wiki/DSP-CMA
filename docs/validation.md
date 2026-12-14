# 验证记录

状态口径：`PASS / FAIL / BLOCKED / NOT_RUN`。所有命令在仓库根目录执行。基线全量 MATLAB 运行目录：`results/20261212T155025_full/`（亚洲/新加坡时间 2026-12-12 15:50，MATLAB R2026b Update 1，数据 SHA-256 `120c34e1…78ce`）；Q10（18 bit）内部位宽升级与 `5/9/17/33/65` 完整抽头 U 型曲线复核目录：`results/20261214T171500_q10_verify/`（亚洲/新加坡时间 2026-12-14 17:15）。

## 0. 验收意见（docs/acceptance.md）整改状态

独立验收（2026-11-14）给出 8 项发现；整改情况：

| 发现 | 整改 | 验证 |
| --- | --- | --- |
| F01 / R01 DSP48E2 包装与 OPMODE | 按 unisim 官方声明配置端口与参数（`AREG=BREG=MREG=PREG=1` 恰 3 拍，`USE_MULT="MULTIPLY"`，`OPMODE=9'b000000101` 选 `X=M, Y=M -> P=A*B`，见 `3c401a1`） | `python3 scripts/check_dsp_interface.py`：50 端口/15 参数与官方声明一致；`rtl/ip/DSP48E2_unisim_decl.v` 联合 lint PASS |
| F02 / R02 Vivado Tcl 与端口约束 | 改为标准 Out-of-Context（OOC）综合/实现流程（`make_ooc_constraints`，因 1060/2084 bit 并行总线超过封装物理 IO 数）；xsim 向量路径真实展开；支持 `VIVADO_DEVICE` 环境变量覆盖；补充 Linux/Win11 批处理入口（见 `65089b8`、`b48165a`） | 已在 Windows Vivado 2019.1 + `xcku5p-ffvb676-2-i` 上实测跑通 xsim 4/4 PASS 与 32/64 点 OOC Implementation（250 MHz 时序全收敛）；目标器件 `xcvu13p-flga2577-2-i` 及 Q10 复跑待补 |
| F03 save_json 结构体数组截断 | with_subs 对 numel>1 的结构体数组转 cell of structs；新增 load_json；补 test_io | 3 元素含嵌套/复实混合的往返断言；manifest 12 用例哈希与文件一致断言 |
| F04 报告因果解释超出证据 | 报告/README/架构/汇报稿改写：信道模型降级为待验证假设；44.65% 标注为条件计算；z⁴ 滞后相关（≈0.72 vs 打乱对照 <0.01）与 ±64 拍互相关搜索（≈0.014）作为证据纳入诊断 | `metrics_phase_diagnosis.json` 新增 z4_lag_corr/z4_lag_corr_shuffled/xcorr 字段 |
| F05 运行材料不全/引用缺失产物 | run_all 调用 channel_diagnosis（双偏振）；保存 config.json 快照与 cma_outputs.mat（未经校准输出）；detect_git 以仓库路径检测 | 正式运行目录含 phase_diagnosis.png、metrics_phase_diagnosis.json、config.json、cma_outputs.mat；run_meta.data_sha256 非 unavailable |
| F06 CMA 行向量/短输入边界 | check_pair 两路均转列并返回；不足一段显式报错 `DSPCMA:cma:tooShort`；seg_len/tap_len(奇)/par_num/step/Rx,Ry 配置校验 | `test_cma_kernel` 17/17（新增行向量一致性、短输入拒绝、非法配置拒绝） |
| F07 正式 RTL 未达 Verilog-2001 | `$clog2` → 常量函数 clog2p；舍入函数去掉输出形参（返回 {sat,q} 拼接） | `verilator --lint-only --language 1364-2001`（含官方声明参考件联合）0 错误 0 警告 |
| F08 批处理失败无退出门槛 | run_all 在证据落盘后显式抛错：测试 9 组全过、定点导出成功、两路 EVM 改善、输出有限、ρ<0.9（工程默认）共 6 项门槛，动态计数显示 `6/6 PASS` | 正式运行 `summary.gates_all_pass = true`（6/6 PASS） |

## 1. 单元测试（正式运行内执行）

命令：`matlab -batch "addpath('matlab'); run_all"`（含 `run_tests`）→ **9/9 组、116/116 项 PASS**（`results/20261212T155025_full/tests_summary.json`）。

| 测试 | 检查项 | 结果 | 关键数字 |
| --- | --- | --- | --- |
| test_smoke | 配置/基本调用 | PASS 5/5 | — |
| test_fft | 冲激/常数/单频/随机 vs 手写 DFT、IFFT 往返、形状、错误标识、级结构 | PASS 31/31 | 相对 L2 ≤ 3.5e-14（阈值 1e-10） |
| test_twiddle | 全索引/反对称/倍角递推/共轭/特殊因子/调用次数 | PASS 4/4 | 最大误差 8.0e-16（阈值 1e-12） |
| test_convolution | 短流 `fast_conv` + 长流 OLA/OLS（复数/非整块/B<L-1/单点/稀疏跨块/长滤波器/尾部冲刷/错误标识） | PASS 25/25 | 相对 L2 ≤ 4.4e-16（阈值 1e-10） |
| test_evm | 公式解析值/零参考报错/校准恢复/解析 DD-EVM/4QAM 硬判决与 Gray 解调 | PASS 11/11 | 校准后 EVM ≈ 1.1e-15 |
| test_cma_kernel | 固定抽头/单次更新/20 时钟快照/更新时序/非整组/17、65 抽头/行向量/短输入/非法配置/clk_dly 拒绝 | PASS 17/17 | 频域 vs 时域 ≤ 7e-16（阈值 1e-8） |
| test_cma_reference_parity | 与原版 CMA_reference.m 全量 639616 点对照 | PASS 6/6 | 输出与最终抽头误差 **0.00e+00** |
| test_fixedpoint | 缩放口径/DC/谱线/随机 vs 浮点（复数模+单分量）/极值/Q15 量化/表生成 | PASS 16/16 | 复数模 0.699 LSB / 单分量 0.500 LSB |
| test_io | JSON 结构体数组往返、向量 manifest 完整性、正式运行工件完整性 | PASS 3/3 | 12 用例哈希与文件一致 |

日志：`results/20261212T155025_full/tests_summary.json`。失败实验（保留）：`results/20261114T054257_full`（首次执行在卷积演示处因工具箱 `sinc` 缺失中断，已改显式实现重跑）、`results/20261114T054534_full`/`20261114T054829_full`/`20261114T055101_full`/`20261114T055558_full`（JSON 序列化与元数据修复的中间运行：struct 数组→JSON 数组、数据 SHA-256 取第三输出、tests_summary 保存修复后的 summary 对象）。

## 2. 全量 CMA 实验（B05/B06）

命令：同上（run_all 第 3 步，`dspcma.equalizer.run_tap_sweep` + `channel_diagnosis`）→ **PASS**。

- 输出：`metrics_tapsweep.json`、`metrics_phase_diagnosis.json`、`constellation_before.png`、`constellation_tap33.png`、`convergence.png`、`tapsweep_evm.png`（以及含 `5/9` 短抽头补充对照的 `tapsweep_ucurve.png`）。
- 核心数字：均衡前 DD-EVM 55.04%/54.44%；主表均衡后 tap=17/33/65 → 45.67/45.65%、45.69/45.65%、45.94/45.86%；补充短抽头 tap=5/9 → 46.19/46.09%（代价 0.491）、45.80/45.82%（代价 0.380），形成完整 U 型曲线；条件圆环参考值 44.65%；|z|² ≈ 1.93；ρ ≈ 0.007；频域 vs 时域全长自适应后 4.7e-16；数据丢弃 0。
- 检查项：无 NaN/Inf、两偏振未退化（ρ 远小于 1）、两路均改善——工程验收目标（AGENTS 4.4）满足。

## 3. 定点模型与向量（H02/H05 前置，Q10 18-bit 零 DSP 增量升级）

命令：run_all 第 4 步（`dspcma.fixedpoint.export_all`）→ **PASS**。

- 向量：`rtl/tb/vectors/`（32/64 点 × 6 用例 × 8 帧，内部 Q10 18 bit 口径），`manifest.json` 含逐文件 SHA-256。
- 定点 vs 浮点双口径最大绝对误差（`results/20261214T171500_q10_verify/metrics_fixedpoint.json`）：
  - **复数模值最大误差** $\max|Y_e - Y_f|$：**0.699 LSB**（0.6989 LSB，逼近 8-bit 整数取整理论下界 $\sqrt{2}/2 \approx 0.707$ LSB）；
  - **单分量最大绝对误差** $\max(\max|\text{Re}|, \max|\text{Im}|)$：由升级前 Q8（16 bit）的 **0.502 LSB**（0.5016 LSB）压降至升级后 Q10（18 bit）的 **0.500 LSB**（随机用例精确 0.500000 LSB，含极值全用例 0.500011 LSB，贴合理论下界 0.500 LSB）；
  - 全 12 用例 96 帧 `saturations = 0`。

## 4. RTL 功能仿真（H04/H05 功能部分）

命令：`bash scripts/run_verilator.sh`（Verilator 5.054）→ **4/4 PASS**（并额外使用 Xilinx `DSP48E2` 二态原语模型在 Icarus Verilog 13.0 下对综合版 `rtl/common/dsp_mult3.v` + `bfly2.v` + `fft32_top.v` + `fft64_top.v` 完成 4/4 原语级交叉仿真 PASS）。

| TB | 覆盖 | 结果 |
| --- | --- | --- |
| tb_dsp_mult3 | 2000 组随机 + 18 bit 极值边界 16×18→33 bit 乘积逐位、延迟恰 3 拍（`AREG=BREG=MREG=PREG=1`）、en 门控、复位 | PASS |
| tb_bfly2 | Q10 18 bit 特殊因子旁路（`±1/±1j`）、普通复乘、半偶舍入恰半、顶/底臂、延迟 4 拍、冻结 | PASS |
| tb_fft32 | 6 用例 × 8 帧逐位（连续/气泡/中途复位）、延迟 22 拍、无陈旧输出、sat_cnt=0 | PASS |
| tb_fft64 | 6 用例 × 8 帧逐位（连续/气泡/中途复位）、延迟 26 拍、无陈旧输出、sat_cnt=0 | PASS |

日志：`$TMPDIR/dspcma_verilator/*.run.log`。说明：仿真文件集用 `rtl/sim/dsp_mult3_sim.v` 行为乘法模型；综合版 DSP48E2 原语文件仅进入 Vivado 文件集（Verilator 无 Xilinx 单元库，lint 该文件时仅报 DSP48E2 未定义，属预期）。

## 5. Vivado 仿真 / 综合 / Implementation（H05 / H06）—— **xcku5p PASS / xcvu13p 待补跑**

### 5.1 已有实测结果（Vivado 2019.1，`xcku5p-ffvb676-2-i`，Q8 16-bit 内部快照）

- **运行环境与口径说明**：在 Windows Vivado v2019.1（64-bit，2026-12-14 16:17–16:43）使用 `VIVADO_DEVICE=xcku5p-ffvb676-2-i`（Kintex UltraScale+，同属 UltraScale+ 架构、`DSP48E2` 原语与 `-2-i` 速度等级，因该机器 Vivado 2019.1 器件库未包含 `xcvu13p-flga2577-2-i`）对 Q8 16-bit 内部 / 8-bit IO RTL 快照完成全套 xsim 仿真与 OOC Implementation，报告已归档至 `results/vivado_xcku5p_8b/`。
- **重要边界声明（AGENTS §5）**：`xcku5p-ffvb676-2-i` 为同族替代器件实测结果，**不冒充**课程要求的 `xcvu13p-flga2577-2-i`；且本次实测对应 Q8 内部位宽快照（后续 Q10 18-bit 内部升级保持完全相同的 `DSP48E2` 数量 136/392 与 22/26 拍延迟，已通过 Verilator 4/4 回归）。

#### Vivado xsim 功能仿真（官方 `unisims_ver` 真实 `DSP48E2` 原语，4/4 PASS）

| TB | 结果 | 关键输出 | 证据日志 |
| --- | --- | --- | --- |
| `tb_dsp_mult3` | **PASS** | `延迟=3拍, 乘积逐位, en 门控, 复位清零`（20260 ns） | `results/vivado_xcku5p_8b/vivado_sim/mult.log` |
| `tb_bfly2` | **PASS** | `TB_BFLY2 PASS`（320 ns） | `results/vivado_xcku5p_8b/vivado_sim/bfly.log` |
| `tb_fft32` | **PASS** | `逐位一致, 延迟=22 拍, 气泡, 中途复位, sat_cnt=0`（1490 ns） | `results/vivado_xcku5p_8b/vivado_sim/tb32.log` |
| `tb_fft64` | **PASS** | `逐位一致, 延迟=26 拍, 气泡, 中途复位, sat_cnt=0`（9420 ns） | `results/vivado_xcku5p_8b/vivado_sim/tb64.log` |

#### Vivado OOC Implementation（`xcku5p-ffvb676-2-i`，`sys_clk = 4.000 ns / 250 MHz`）

| 指标 | `fft32_top`（32 点） | `fft64_top`（64 点） |
| --- | --- | --- |
| 实测器件 / 模式 | `xcku5p-ffvb676-2-i` / OOC | `xcku5p-ffvb676-2-i` / OOC |
| CLB LUTs（逻辑 + 移位寄存器） | **24,090** / 216,960（11.10%；20,953 + 3,137） | **60,883** / 216,960（28.06%；52,780 + 8,103） |
| CLB Registers（FF / Latch） | **12,154** / 433,920（2.80%；Latch = 0） | **25,863** / 433,920（5.96%；Latch = 0） |
| CARRY8 | 3,416 / 27,120（12.60%） | 8,792 / 27,120（32.42%） |
| Block RAM / URAM | **0** / 480（0.00%） | **0** / 480（0.00%） |
| `DSP48E2` | **136** / 1,824（7.46%，与理论值 136 一致） | **392** / 1,824（21.49%，与理论值 392 一致） |
| WNS / TNS（Setup，4.0 ns） | **+0.181 ns** / 0.000 ns（0 / 30,545 违例） | **+0.100 ns** / 0.000 ns（0 / 87,390 违例） |
| WHS / THS（Hold） | **+0.045 ns** / 0.000 ns（0 / 30,545 违例） | **+0.042 ns** / 0.000 ns（0 / 87,390 违例） |
| WPWS / TPWS（脉宽） | +1.468 ns / 0.000 ns | +1.468 ns / 0.000 ns |
| 估算最高频率 $F_{\max}$ | **261.85 MHz** | **256.41 MHz** |
| 时序结论 | **All user specified timing constraints are met** | **All user specified timing constraints are met** |
| 证据报告 | `results/vivado_xcku5p_8b/vivado_impl_fft32_top/` | `results/vivado_xcku5p_8b/vivado_impl_fft64_top/` |

### 5.2 目标器件 `xcvu13p-flga2577-2-i`（含 Q10 RTL）补跑命令 —— **BLOCKED**

- 原因：本机未安装 Vivado，实验室 Windows 机器的 Vivado 2019.1 未包含 `xcvu13p-flga2577-2-i` 器件库；在目标器件与 Q10 最终 RTL 补跑完成前，**不宣称 H06 原器件完整验收完成**。
- 已交付：`scripts/vivado/create_project.tcl`、`run_sim.tcl`、`run_impl.tcl`、`run_all.sh`、`run_all.bat`（默认器件 `xcvu13p-flga2577-2-i`、4 ns OOC 时钟约束、综合/仿真文件集分离、WNS/WHS 非零退出）。
- **补跑命令**：

```bash
bash scripts/vivado/run_all.sh fft32_top fft64_top
```

或分步：

```bash
vivado -mode batch -source scripts/vivado/run_sim.tcl  -tclargs tb32
vivado -mode batch -source scripts/vivado/run_sim.tcl  -tclargs tb64
vivado -mode batch -source scripts/vivado/run_impl.tcl -tclargs fft32_top
vivado -mode batch -source scripts/vivado/run_impl.tcl -tclargs fft64_top
```

- 补跑后应核对：`results/vivado_sim/` 下 4 份 xsim 日志 PASS；`results/vivado_impl_<top>/utilization.rpt`、`timing_summary.rpt`、`summary.txt`；setup/hold 均满足 4 ns（250 MHz），并严格按 `summary.txt` 的 `device=` 字段如实记录实际器件型号。

## 6. 规则检查（AGENTS 7）

命令：`python3 scripts/check_rules.py` → **7/7 PASS**；`python3 scripts/check_dsp_interface.py` → **PASS（50 端口 / 15 参数）**；`verilator --lint-only --language 1364-2001` → **0 错误 0 警告**。覆盖：MATLAB 禁用 API（fft/ifft/dftmtx/cconv/fftfilt/工具箱均衡器）、核心模块 clear/clc/close all、绝对路径、综合源数据通路乘法 `*`（常量上下文放行）、仿真构造（initial/#/real/$任务）、交付完整性、结果元数据。

## 7. Octave 交叉检查 —— **PASS**

在 GNU Octave 11.3.0 下执行核心单元测试套件（`test_smoke` 5/5、`test_fft` 31/31、`test_twiddle` 4/4、`test_convolution` 25/25、`test_evm` 11/11、`test_cma_kernel` 17/17、`test_fixedpoint` 16/16、`test_io` 3/3 全通过）、Q10 定点模型 96 帧向量逐帧一致性核对（0 差异）及 `5/9/17/33/65` 全量 639,616 点抽头 U 型曲线复核（17/33/65 抽头结果与 MATLAB R2026b 逐位一致）。

## 8. 待办汇总

| 事项 | 状态 | 责任命令 / 证据 |
| --- | --- | --- |
| Vivado xsim 4 TB（真实 `DSP48E2` 原语） | PASS（`xcku5p` Q8 快照）/ Q10 待复跑 | `results/vivado_xcku5p_8b/vivado_sim/`；`bash scripts/vivado/run_all.sh` |
| Vivado 综合 + Implementation（`xcku5p-ffvb676-2-i`，250 MHz OOC） | PASS（WNS +0.181 / +0.100 ns） | `results/vivado_xcku5p_8b/vivado_impl_fft{32,64}_top/` |
| Vivado 综合 + Implementation（目标器件 `xcvu13p-flga2577-2-i` + Q10） | BLOCKED（缺目标器件库） | `bash scripts/vivado/run_all.sh fft32_top fft64_top` |
| 规则检查 7/7 | PASS | `python3 scripts/check_rules.py` |
