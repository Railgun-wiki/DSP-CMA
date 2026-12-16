import { readFile, writeFile } from 'node:fs/promises';

const dist = new URL('../dist/', import.meta.url);
const read = (path, encoding) => readFile(new URL(path, dist), encoding);
let html = await read('index.html', 'utf8');
const script = html.match(/<script\b[^>]*\bsrc="([^"]+)"[^>]*><\/script>/);
const styles = html.match(/<link\b[^>]*\bhref="([^"]+\.css)"[^>]*>/);
if (!script || !styles) throw new Error('Vite entry assets are missing');

const code = await read(script[1], 'utf8');
const css = await read(styles[1], 'utf8');

const figureFiles = {
  figP2: 'media/fig_p2_fft_twiddle.png',
  figP3: 'media/fig_p3_conv_ola_ols.png',
  figP4: 'media/fig_p4_freq_cma_arch.png',
  figP5: 'media/fig_p5_constellation_diag.png',
  figP67: 'media/fig_p6_p7_evm_tapsweep.png',
  fig1: 'media/fig1_fft_pipeline_arch.png',
  fig2: 'media/fig2_fpga_impl_verification.png',
  fig3: 'media/fig3_fpga_hardware_schematic.png',
  fig4: 'media/fig4_fpga_timing_res.png',
  fig5: 'media/fig5_fpga_opt_flow.png',
  fig6: 'media/fig6_fft_test_cases.png',
  eqDdEvm: 'media/eq_dd-evm.png',
  eqFixedpoint: 'media/eq_fixedpoint.png',
};

const media = {};
for (const [key, relPath] of Object.entries(figureFiles)) {
  const buf = await read(relPath);
  media[key] = 'data:image/png;base64,' + buf.toString('base64');
}

html = html
  .replace(script[0], () => '<script type="module">' + code.replaceAll('</script', '<\\/script') + '</script>')
  .replace(styles[0], () => '<style>' + css + '</style>')
  .replace('</head>', () => '<script>window.defenseMedia = ' + JSON.stringify(media) + '</script></head>');

await writeFile(new URL('../DSP-CMA-课程答辩.html', dist), html);
console.log('Packed standalone HTML: docs/defense-react/DSP-CMA-课程答辩.html');
