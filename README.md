# DSP-CMA 课程大作业

MATLAB 自编 FFT/快速卷积/双偏振频域 CMA + Verilog 全并行 FFT 的课程大作业完整实现。需求原文、勘误与验收映射见 [docs/requirements.md](docs/requirements.md)；设计公式、定点方案与决策记录见 [docs/architecture.md](docs/architecture.md)；实验结果见 [docs/report.md](docs/report.md)；逐步验证状态见 [docs/validation.md](docs/validation.md)。

## 环境

| 工具 | 版本 | 用途 |
| --- | --- | --- |
| MATLAB | R2026b Update 1（`~/matlab`） | 全部算法、定点模型、向量与表格生成 |
| Verilator | 5.054 | RTL 功能仿真回归（H05 功能仿真证据） |
| Vivado | 2019.1（Windows 实验室机，实测 `xcku5p-ffvb676-2-i`） | xsim 4/4 PASS + 250 MHz OOC Implementation PASS（`xcvu13p` 器件库待补跑） |
| Python 3 + numpy | 仅辅助 | 数据准备脚本、规则检查器 |

核心算法不依赖任何 MATLAB 工具箱。

## 数据准备

原始材料在 `docs/requirement/`（只读保留）。以下命令从压缩包提取参考代码与数据到 `data/reference/`（不覆盖已存在文件）并生成 SHA-256 清单：

```bash
python3 scripts/prepare_data.py
```

## 运行命令

```bash
# 1) 全量批处理：单元测试(8 组) + 卷积演示 + 17/33/65 抽头 CMA 实验
#    + 定点向量/RTL 表生成 + 结果元数据（约 10 分钟）
matlab -batch "addpath('matlab'); run_all"

# 2) 仅单元测试
matlab -batch "addpath('matlab'); dspcma_setup; run_tests"

# 3) RTL 功能仿真回归（Verilator；4 个 testbench，约 1 分钟）
bash scripts/run_verilator.sh

# 4) 规则检查（禁用 API/数据通路乘法/绝对路径/交付完整性）
python3 scripts/check_rules.py

# 4b) DSP48E2 包装与官方 unisim 声明的接口一致性
python3 scripts/check_dsp_interface.py

# 5) Vivado 补跑（需已安装 Vivado；xsim 4 个 TB + Implementation）
bash scripts/vivado/run_all.sh fft32_top fft64_top
```

开发期可缩小数据量：`matlab -batch "addpath('matlab'); run_all('quick')"`；正式交付必须用完整模式（默认）。

## 输出位置

- `results/<run_id>/`：`run_meta.json`（时间 Asia/Singapore、种子、工具版本、数据 SHA-256、代码版本）、`tests_summary.json`、`metrics_tapsweep.json`、`metrics_phase_diagnosis.json`、`metrics_fixedpoint.json`、星座图/收敛曲线 PNG。
- `rtl/tb/vectors/`：定点测试向量（`.mem`，每行一帧）与 `manifest.json`。
- `rtl/fft/fft_twiddle_tables.vh`：RTL 旋转因子表（`gen_rtl_tables.m` 生成，勿手改）。
- Vivado 产物落在 `build/vivado/` 与 `results/vivado_impl_<top>/`（gitignore 内）。

## 完成状态

| 需求 | 状态 | 证据 |
| --- | --- | --- |
| B01 32/128 点 FFT（模拟硬件并行结构） | PASS | `tests_summary.json`（vs 手写 DFT 相对 L2 ≤ 3.5e-14） |
| B02 手写旋转因子 + 对称/周期优化 | PASS | 同上（误差 8e-16，特殊角 isequal） |
| B03 快速卷积（用户指定信号/滤波器） | PASS | 同上 + `metrics_conv_demo.json`（OLA/OLS vs 直接 ≈ 4e-16） |
| B04 重叠相加/保留边界 | PASS | 18 项边界用例（非整块/单点/长滤波器/尾部冲刷） |
| B05 双偏振 4QAM 频域 CMA + DD-EVM | PASS | `metrics_tapsweep.json`、星座图/收敛曲线、`cma_outputs.mat`、`metrics_phase_diagnosis.json` |
| B06 抽头长度 17/33/65 对照（含 5/9 短抽头 U 型补充） | PASS | 同上（5/9 过短退化 → 17/33 适中最优 → 65 过长失调） |
| H01–H03 全并行 32/64 点 RTL（内部 Q10 18-bit + 特殊因子旁路） | PASS（功能仿真） | Verilator 5.054 回归 4 TB 全 PASS（136 / 392 DSP，旁路节省 57.5% / 49.0%） |
| H04 3 拍乘法器原语（DSP48E2 内部 AREG=BREG=MREG=PREG=1） | PASS（功能仿真） | `tb_dsp_mult3`（16×18→33 bit，延迟=3 拍，2000 组随机+极值逐位） |
| H05 与 MATLAB 参考结果对比 | PASS（Verilator Q10 + Vivado xsim Q8） | 逐位一致（复数模 0.699 LSB / 单分量 0.500 LSB）；Vivado 2019.1 真实 `DSP48E2` xsim 4/4 PASS（`results/vivado_xcku5p_8b/vivado_sim/`） |
| H06 xcvu13p 250 MHz Implementation | PARTIAL（`xcku5p` PASS / `xcvu13p` 待补） | `xcku5p-ffvb676-2-i` 250 MHz OOC 全收敛（32 点 24,090 LUT / 12,154 FF / 136 DSP / WNS +0.181 ns；64 点 60,883 LUT / 25,863 FF / 392 DSP / WNS +0.100 ns）；`xcvu13p` 补跑脚本已交付 |
| D01 中文报告与汇报材料 | PASS | `docs/report.md`、`docs/presentation.md` |

## 限制

- 数据集的信道模型待认定：全局四次方相干度 ≈ 0.01，且均衡输出四次方序列存在滞后相关（滞后 1/64/256 ≈ 0.72，打乱对照 < 0.01），与"逐符号独立均匀相位"假设矛盾（见 `docs/report.md` §6）。"等模圆环+均匀相位"口径下的 44.65% 是**条件计算**而非数据集下限；实测 45.7% 与其接近是描述性观测。
- Vivado 2019.1 已在同族 UltraScale+ 器件 `xcku5p-ffvb676-2-i`（Q8 内部快照）上完成 xsim 4/4 真实原语仿真与 250 MHz OOC Implementation（详见 `results/vivado_xcku5p_8b/` 与 `docs/validation.md` §5）；因该机器缺少 `xcvu13p-flga2577-2-i` 器件库，按规范如实标注器件差异，原器件及 Q10 最终 RTL 补跑脚本已交付。
- CMA 抽头更新延迟仅承诺 `clk_dly=1`（与参考代码一致），其他值显式拒绝。
