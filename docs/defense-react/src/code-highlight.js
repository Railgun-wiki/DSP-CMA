// 轻量级 MATLAB / Verilog LSP 风格词法高亮器（同时服务 React HTML 与 PptxGenJS 导出）

const MATLAB_KW = new Set([
  'function', 'end', 'for', 'while', 'if', 'else', 'elseif', 'switch',
  'case', 'otherwise', 'return', 'break', 'continue', 'try', 'catch',
]);

const MATLAB_BUILTIN = new Set([
  'complex', 'double', 'zeros', 'ones', 'conj', 'abs', 'numel', 'size',
  'log2', 'log10', 'sqrt', 'min', 'max', 'bitand', 'reshape', 'isvector',
  'isempty', 'isfinite', 'isfield', 'nargin', 'error', 'exp', 'Inf', 'pi',
]);

const VERILOG_KW = new Set([
  'module', 'endmodule', 'input', 'output', 'inout', 'wire', 'reg',
  'signed', 'parameter', 'localparam', 'integer', 'genvar', 'generate',
  'endgenerate', 'for', 'if', 'else', 'begin', 'end', 'always', 'assign',
  'posedge', 'negedge', 'case', 'endcase', 'default', 'function', 'endfunction',
]);

const VERILOG_TYPE = new Set([
  'DSP48E2', 'bfly2', 'dsp_mult3', 'fft_radix2_core', 'fft32_top', 'fft64_top',
]);

// GitHub Light Markdown 风格 LSP 配色（白底高对比度）
export const TOKEN_COLORS = {
  kw: 'CF222E',
  type: '953800',
  fn: '8250DF',
  num: '0550AE',
  str: '0A3069',
  cmt: '6E7781',
  port: '116329',
  op: '0550AE',
  id: '1F2328',
  ws: '1F2328',
};

function tokenizeLine(line, lang) {
  const tokens = [];
  const isVerilog = lang === 'verilog';
  const kwSet = isVerilog ? VERILOG_KW : MATLAB_KW;
  let i = 0;

  while (i < line.length) {
    // 注释
    if ((isVerilog && line.startsWith('//', i)) || (!isVerilog && line[i] === '%')) {
      tokens.push({ text: line.slice(i), type: 'cmt' });
      break;
    }

    // 空白
    if (/\s/.test(line[i])) {
      let j = i + 1;
      while (j < line.length && /\s/.test(line[j])) j++;
      tokens.push({ text: line.slice(i, j), type: 'ws' });
      i = j;
      continue;
    }

    // 字符串
    if (line[i] === '"' || (!isVerilog && line[i] === "'")) {
      const q = line[i];
      // MATLAB 转置运算符 ' 与字符串区分：前一个非空 token 若为标识符/]/)/数字则视为转置
      if (!isVerilog && q === "'" && i > 0 && /[A-Za-z0-9_\)\].]/.test(line[i - 1])) {
        tokens.push({ text: "'", type: 'op' });
        i++;
        continue;
      }
      let j = i + 1;
      while (j < line.length && line[j] !== q) j++;
      if (j < line.length) j++;
      tokens.push({ text: line.slice(i, j), type: 'str' });
      i = j;
      continue;
    }

    // Verilog 带位宽字面量 (如 18'sd0, 9'b000000101, 10'b0)
    if (isVerilog) {
      const m = line.slice(i).match(/^\d+'[sS]?[bBdDhHoO][0-9a-fA-F_xXzZ]+/);
      if (m) {
        tokens.push({ text: m[0], type: 'num' });
        i += m[0].length;
        continue;
      }
    }

    // 数字
    const numMatch = line.slice(i).match(/^(?:\d+(?:\.\d+)?(?:[eE][+-]?\d+)?[ij]?)/);
    if (numMatch && (i === 0 || !/[A-Za-z0-9_]/.test(line[i - 1]))) {
      tokens.push({ text: numMatch[0], type: 'num' });
      i += numMatch[0].length;
      continue;
    }

    // Verilog 命名端口 .CLK / .AREG
    if (isVerilog && line[i] === '.' && /[A-Za-z_]/.test(line[i + 1] || '')) {
      const pm = line.slice(i).match(/^\.[A-Za-z_][A-Za-z0-9_]*/);
      if (pm) {
        tokens.push({ text: pm[0], type: 'port' });
        i += pm[0].length;
        continue;
      }
    }

    // 标识符 / 关键字 / 函数名
    if (/[A-Za-z_]/.test(line[i])) {
      let j = i + 1;
      while (j < line.length && /[A-Za-z0-9_]/.test(line[j])) j++;
      const word = line.slice(i, j);
      let type = 'id';
      if (kwSet.has(word)) {
        type = 'kw';
      } else if (isVerilog && VERILOG_TYPE.has(word)) {
        type = 'type';
      } else if (!isVerilog && MATLAB_BUILTIN.has(word)) {
        type = 'type';
      } else if (line[j] === '(') {
        type = 'fn';
      }
      tokens.push({ text: word, type });
      i = j;
      continue;
    }

    // 多字符运算符
    const two = line.slice(i, i + 3);
    if (two === '>>>' || two === '<<<') {
      tokens.push({ text: two, type: 'op' });
      i += 3;
      continue;
    }
    const two2 = line.slice(i, i + 2);
    if (['<=', '>=', '==', '!=', '~=', '.*', './', '.^', ".'", '<<', '>>'].includes(two2)) {
      tokens.push({ text: two2, type: 'op' });
      i += 2;
      continue;
    }

    tokens.push({ text: line[i], type: 'op' });
    i++;
  }

  return tokens;
}

export function tokenizeCode(code, lang) {
  return code.split('\n').map((line) => tokenizeLine(line, lang));
}
