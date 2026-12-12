function [sym, bits] = demod_4qam(s)
%DEMOD_4QAM 4QAM 硬判决解调（符号判决 + Gray 比特映射，B05）。
%
% 对应课程要求“完成 4QAM 信号的均衡与解调”。对输入复数样本（通常已经过
% 标量增益与公共相位校准）执行确定性硬判决，映射到理想 4QAM 星座点
% {1+1j, -1+1j, -1-1j, 1-1j}，并输出对应 2-bit Gray 映射比特流：
%   1+1j  -> [0; 0]   (Re >= 0, Im >= 0)
%   1-1j  -> [0; 1]   (Re >= 0, Im <  0)
%  -1+1j  -> [1; 0]   (Re <  0, Im >= 0)
%  -1-1j  -> [1; 1]   (Re <  0, Im <  0)
%
% 注意: 实测数据 TD_TRdata.mat 不含已知发送比特，因此本解调输出仅用于
% 判决导向 DD-EVM 与解调演示，按课程勘误不计算 BER。
%
% 输入:
%   s    -- 复数样本向量（非空、有限）。
% 输出:
%   sym  -- 判决后的理想 4QAM 符号列向量，长度 N。
%   bits -- Gray 映射比特列向量（uint8，0/1），长度 2*N，每符号占 [bI; bQ]。

if ~isvector(s) || isempty(s)
    error('DSPCMA:metrics:badShape', 's 必须为非空向量');
end
if ~isnumeric(s)
    error('DSPCMA:metrics:badType', 's 必须为数值类型');
end
s = complex(double(s(:)));
if any(~isfinite(s))
    error('DSPCMA:metrics:notFinite', 's 含 NaN/Inf');
end

re_neg = real(s) < 0;
im_neg = imag(s) < 0;
sym = (1 - 2 * double(re_neg)) + 1j * (1 - 2 * double(im_neg));

% Gray 编码: bI = (Re < 0), bQ = (Im < 0)，相邻星座点汉明距离恒为 1
bits = zeros(2 * numel(s), 1, 'uint8');
bits(1:2:end) = uint8(re_neg);
bits(2:2:end) = uint8(im_neg);
end
