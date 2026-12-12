function [y, N] = fast_conv(x, h, N)
%FAST_CONV 短数据流单块快速线性卷积（FFT -> 频域相乘 -> IFFT，B03）。
%
% 对应课程要求“短数据流的快速卷积（FFT->频域相乘->IFFT）”。仅调用自编
% dspcma.fft.my_fft 与 dspcma.fft.my_ifft，将 x、h 补零至同一 2 次幂长度
% N >= length(x)+length(h)-1 后在频域相乘并做逆变换，截取前
% length(x)+length(h)-1 点作为完整线性卷积结果。
%
% 输入:
%   x -- 输入信号向量（可为复数）。
%   h -- 滤波器向量（可为复数）。
%   N -- 可选，FFT 长度（2 的幂，须满足 N >= length(x)+length(h)-1）；
%        省略或为空时自动取满足约束的最小 2 的幂（至少为 2）。
% 输出:
%   y -- 完整线性卷积结果（复数列向量，长度 length(x)+length(h)-1）。
%   N -- 实际使用的 FFT 长度。
%
% 错误条件（DSPCMA:conv:*）: 空输入、非向量、非数值、含 NaN/Inf、
% N 非 2 的幂或 N < length(x)+length(h)-1。

if ~isvector(x) || ~isvector(h) || isempty(x) || isempty(h)
    error('DSPCMA:conv:badShape', 'x 与 h 必须为非空向量');
end
if ~isnumeric(x) || ~isnumeric(h)
    error('DSPCMA:conv:badType', 'x 与 h 必须为数值类型');
end
if any(~isfinite(x(:))) || any(~isfinite(h(:)))
    error('DSPCMA:conv:notFinite', '输入含 NaN/Inf');
end

x = complex(double(x(:)));
h = complex(double(h(:)));
Ly = numel(x) + numel(h) - 1;

if nargin < 3 || isempty(N)
    N = max(2, 2^nextpow2(Ly));
else
    if ~isscalar(N) || N < 2 || N ~= floor(N) || bitand(N, N - 1) ~= 0
        error('DSPCMA:conv:badN', 'N 必须为 >= 2 的 2 的幂');
    end
    if N < Ly
        error('DSPCMA:conv:badN', ...
            'N=%d 不满足 N >= length(x)+length(h)-1 = %d（循环卷积污染）', N, Ly);
    end
end

X = dspcma.fft.my_fft([x; zeros(N - numel(x), 1)]);
H = dspcma.fft.my_fft([h; zeros(N - numel(h), 1)]);
Y = dspcma.fft.my_ifft(X .* H);
y = Y(1:Ly);
end
