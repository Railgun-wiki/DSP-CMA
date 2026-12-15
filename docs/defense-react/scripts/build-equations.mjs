import { execFile } from 'node:child_process';
import { copyFile, mkdir, mkdtemp, readdir, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { promisify } from 'node:util';
import { slidesData } from '../src/slides-data.js';

const exec = promisify(execFile);
const __dirname = dirname(fileURLToPath(import.meta.url));
const PROJECT_DIR = resolve(__dirname, '..');
const MEDIA_DIR = join(PROJECT_DIR, 'public', 'media');

export async function buildEquations() {
  const specs = slidesData
    .filter((s) => s.formulaLatex && s.formulaFile)
    .map((s) => ({ key: s.id, file: s.formulaFile, latex: s.formulaLatex, pt: 17 }));

  if (!specs.length) return [];

  await mkdir(MEDIA_DIR, { recursive: true });
  const dir = await mkdtemp(join(tmpdir(), 'dsp-cma-eq-'));
  try {
    const header = String.raw`\documentclass{article}
\usepackage{amsmath,amssymb,xcolor,xeCJK,unicode-math}
\setCJKmainfont{Noto Sans CJK SC}
\setmathfont{latinmodern-math.otf}
\usepackage[active,tightpage,xetex]{preview}
\setlength{\PreviewBorder}{2pt}
\definecolor{sysugreen}{HTML}{00561F}
\begin{document}`;

    const body = specs
      .map(
        ({ latex, pt }) =>
          `\\begin{preview}\n\\color{sysugreen}\\fontsize{${pt}}{${(pt * 1.15).toFixed(2)}}\\selectfont\n\\hbox{\\(\\displaystyle ${latex}\\)}\n\\end{preview}`
      )
      .join('\n');

    await writeFile(join(dir, 'equations.tex'), `${header}\n${body}\n\\end{document}\n`, 'utf8');
    await exec('xelatex', ['-halt-on-error', '-interaction=nonstopmode', 'equations.tex'], { cwd: dir });
    await exec('pdftocairo', ['-png', '-transp', '-r', '288', 'equations.pdf', 'eq'], { cwd: dir });

    const files = (await readdir(dir))
      .filter((f) => /^eq-\d+\.png$/.test(f))
      .sort((a, b) => Number(a.match(/\d+/)[0]) - Number(b.match(/\d+/)[0]));

    if (files.length !== specs.length) {
      throw new Error(`Expected ${specs.length} equation PNGs, got ${files.length}`);
    }

    for (let i = 0; i < specs.length; i++) {
      await copyFile(join(dir, files[i]), join(MEDIA_DIR, specs[i].file));
    }
    console.log(`Built ${specs.length} Latin Modern Math equation PNGs into public/media/.`);
    return specs.map((s) => s.file);
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  buildEquations().catch((err) => {
    console.error(err);
    process.exit(1);
  });
}
