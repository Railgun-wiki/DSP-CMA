import { readFile } from 'node:fs/promises';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import PptxGenJS from 'pptxgenjs';
import { slidesData } from '../src/slides-data.js';
import { tokenizeCode, TOKEN_COLORS } from '../src/code-highlight.js';
import { buildEquations } from './build-equations.mjs';

const __dirname = dirname(fileURLToPath(import.meta.url));
const PROJECT_DIR = resolve(__dirname, '..');
const MEDIA_DIR = join(PROJECT_DIR, 'public', 'media');
const OUT_PPTX = join(PROJECT_DIR, 'DSP-CMA-课程答辩.pptx');

const C = {
  green: '00561F',
  greenDeep: '003817',
  greenDark: '092519',
  greenLight: 'F2C94C',
  greenWash: 'F2F4F6',
  greenLine: 'CFD7DF',
  ink: '1D1D1F',
  ink80: '333333',
  muted: '4B5258',
  darkMuted: 'E4ECE7',
  darkLine: '3A5648',
  paper: 'F7F8F9',
  white: 'FFFFFF',
  line: 'DCE1E6',
};

const FONT = 'Noto Sans CJK SC';

function pngSize(buf) {
  return { w: buf.readUInt32BE(16), h: buf.readUInt32BE(20) };
}

async function loadEquations() {
  await buildEquations();
  const out = new Map();
  for (const s of slidesData) {
    if (s.formulaFile) {
      const buf = await readFile(join(MEDIA_DIR, s.formulaFile));
      out.set(s.id, { buf, ...pngSize(buf) });
    }
  }
  return out;
}

function fitBox(x, y, w, h, iw, ih) {
  const aspect = iw / ih;
  let fw = w;
  let fh = w / aspect;
  if (fh > h) {
    fh = h;
    fw = h * aspect;
  }
  return { x: x + (w - fw) / 2, y: y + (h - fh) / 2, w: fw, h: fh };
}

function addRule(slide, x, y, w, h = 0.026, color = C.greenLine) {
  slide.addShape('rect', { x, y, w, h, fill: { color }, line: { color, width: 0 } });
}

function addHeader(slide, item, pageNum, total) {
  const isDark = item.theme === 'dark';
  slide.addText(item.section, {
    x: 0.62, y: 0.36, w: 10.8, h: 0.28,
    fontFace: FONT, fontSize: 13, bold: true,
    color: isDark ? C.greenLight : C.green, margin: 0,
  });
  slide.addText(`${pageNum} / ${total}`, {
    x: 11.5, y: 0.36, w: 1.2, h: 0.28,
    fontFace: FONT, fontSize: 12,
    color: isDark ? C.darkMuted : C.muted, align: 'right', margin: 0,
  });
  slide.addText(item.title, {
    x: 0.62, y: 0.66, w: 12.10, h: 0.56,
    fontFace: FONT, fontSize: 28, bold: true,
    color: isDark ? C.white : C.ink, margin: 0,
  });
}

function addFormulaBox(slide, eqMap, key, fallbackText, x, y, w, h) {
  slide.addShape('roundRect', {
    x, y, w, h, rectRadius: 0.14,
    fill: { color: C.greenWash }, line: { color: C.greenWash, width: 0 },
  });
  const eq = eqMap.get(key);
  if (eq) {
    const natW = eq.w / 288;
    const natH = eq.h / 288;
    const scale = Math.min(1.0, (w - 0.36) / natW, (h - 0.16) / natH);
    const fw = natW * scale;
    const fh = natH * scale;
    slide.addImage({
      data: 'image/png;base64,' + eq.buf.toString('base64'),
      x: x + (w - fw) / 2, y: y + (h - fh) / 2, w: fw, h: fh,
    });
  } else {
    slide.addText(fallbackText, {
      x: x + 0.16, y: y + 0.04, w: w - 0.32, h: h - 0.08,
      fontFace: FONT, fontSize: 14, bold: true, color: C.greenDeep,
      align: 'center', valign: 'middle', margin: 0,
    });
  }
}

async function addFigure(slide, file, x, y, w, h) {
  const buf = await readFile(join(MEDIA_DIR, file));
  const { w: iw, h: ih } = pngSize(buf);
  const box = fitBox(x, y, w, h, iw, ih);
  slide.addImage({
    data: 'image/png;base64,' + buf.toString('base64'),
    x: box.x, y: box.y, w: box.w, h: box.h,
  });
}

async function main() {
  let eqMap = new Map();
  try {
    eqMap = await loadEquations();
    console.log(`Loaded ${eqMap.size} Latin Modern Math equations.`);
  } catch (err) {
    console.warn('XeLaTeX fallback to text:', err.message);
  }

  const pptx = new PptxGenJS();
  pptx.layout = 'LAYOUT_WIDE';
  pptx.author = 'DSP-CMA Team';
  pptx.title = '双偏振频域 CMA 均衡与全并行硬件 FFT｜课程答辩';

  const total = slidesData.length;

  for (let idx = 0; idx < total; idx++) {
    const item = slidesData[idx];
    const slide = pptx.addSlide();
    const isDark = item.theme === 'dark';
    slide.background = {
      color: isDark ? C.greenDark : item.theme === 'paper' ? C.paper : C.white,
    };
    const notesLines = item.notes.map((n, i) => `${i + 1}. ${n}`).join('\n');
    slide.addNotes(`[${item.speaker} · 第 ${idx + 1} 页 讲述提示]\n${notesLines}\n\n参考模块：${item.source}`);

    // P1: COVER
    if (item.layout === 'cover') {
      slide.addText(item.section, {
        x: 0.7, y: 1.05, w: 11.93, h: 0.36,
        fontFace: FONT, fontSize: 15, bold: true, color: C.greenLight, align: 'center', margin: 0,
      });
      slide.addText(item.title, {
        x: 0.7, y: 1.56, w: 11.93, h: 1.0,
        fontFace: FONT, fontSize: 40, bold: true, color: C.white, align: 'center', margin: 0,
      });
      slide.addText(item.lead, {
        x: 0.9, y: 2.62, w: 11.53, h: 0.48,
        fontFace: FONT, fontSize: 19, color: C.darkMuted, align: 'center', margin: 0,
      });
      const colW = 3.74, gap = 0.40, startX = 0.65;
      item.roadmap.forEach((r, i) => {
        const cx = startX + i * (colW + gap);
        addRule(slide, cx, 3.74, colW, 0.028, C.darkLine);
        slide.addText(r.tag, { x: cx, y: 3.90, w: colW, h: 0.30, fontFace: FONT, fontSize: 13, bold: true, color: C.greenLight, margin: 0 });
        slide.addText(r.title, { x: cx, y: 4.24, w: colW, h: 0.40, fontFace: FONT, fontSize: 19, bold: true, color: C.white, margin: 0 });
        slide.addText(r.desc, { x: cx, y: 4.68, w: colW, h: 0.80, fontFace: FONT, fontSize: 14.5, color: C.darkMuted, lineSpacingMultiple: 1.35, margin: 0 });
      });
      slide.addText(item.credit.join('　·　'), {
        x: 0.7, y: 6.38, w: 11.93, h: 0.36,
        fontFace: FONT, fontSize: 14, color: C.darkMuted, align: 'center', margin: 0,
      });
      continue;
    }

    addHeader(slide, item, idx + 1, total);

    // P2: FULL-WIDTH FIGURE TOP + 2 LARGE COLUMNS BOTTOM
    if (item.layout === 'fig-top-2col') {
      await addFigure(slide, item.figureFile, 0.56, 1.36, 12.21, 4.18);
      const colW = 5.84, gap = 0.42;
      item.columns.forEach((c, i) => {
        const cx = 0.62 + i * (colW + gap);
        addRule(slide, cx, 5.70, colW, 0.026, C.greenLine);
        slide.addText(c.title, { x: cx, y: 5.82, w: colW, h: 0.36, fontFace: FONT, fontSize: 16.5, bold: true, color: C.green, margin: 0 });
        slide.addText(c.desc, { x: cx, y: 6.20, w: colW, h: 0.86, fontFace: FONT, fontSize: 14, color: C.ink80, lineSpacingMultiple: 1.32, margin: 0 });
      });
      continue;
    }

    // P3: 2 LARGE COLUMNS TOP + FULL-WIDTH FIGURE BOTTOM
    if (item.layout === 'top-2col-fig-bottom') {
      const colW = 5.84, gap = 0.42;
      item.columns.forEach((c, i) => {
        const cx = 0.62 + i * (colW + gap);
        if (c.accent) {
          slide.addShape('roundRect', { x: cx, y: 1.38, w: colW, h: 1.28, rectRadius: 0.12, fill: { color: C.greenWash }, line: { color: C.greenWash, width: 0 } });
          addRule(slide, cx, 1.38, colW, 0.042, C.green);
        } else {
          addRule(slide, cx, 1.38, colW, 0.026, C.greenLine);
        }
        const pad = c.accent ? 0.18 : 0;
        slide.addText(c.title, { x: cx + pad, y: 1.50, w: colW - pad * 2, h: 0.36, fontFace: FONT, fontSize: 16.5, bold: true, color: C.green, margin: 0 });
        slide.addText(c.desc, { x: cx + pad, y: 1.88, w: colW - pad * 2, h: 0.72, fontFace: FONT, fontSize: 14, color: C.ink80, lineSpacingMultiple: 1.3, margin: 0 });
      });
      await addFigure(slide, item.figureFile, 0.56, 2.82, 12.21, 4.30);
      continue;
    }

    // P4: FULL-WIDTH FIGURE TOP + 3-STEP LARGE ARROW STRIP
    if (item.layout === 'fig-top-arrow3') {
      await addFigure(slide, item.figureFile, 0.56, 1.36, 12.21, 4.22);
      addRule(slide, 0.62, 5.74, 12.10, 0.026, C.greenLine);
      const colW = 3.80, gap = 0.35;
      item.flowSteps.forEach((s, i) => {
        const cx = 0.62 + i * (colW + gap);
        slide.addText(s.step, { x: cx, y: 5.88, w: colW - 0.12, h: 0.36, fontFace: FONT, fontSize: 16.5, bold: true, color: C.green, margin: 0 });
        slide.addText(s.desc, { x: cx, y: 6.28, w: colW - 0.12, h: 0.76, fontFace: FONT, fontSize: 14, color: C.ink80, lineSpacingMultiple: 1.3, margin: 0 });
        if (i < 2) {
          slide.addText('→', { x: cx + colW - 0.04, y: 5.86, w: 0.38, h: 0.38, fontFace: FONT, fontSize: 18, bold: true, color: C.green, align: 'center', margin: 0 });
        }
      });
      continue;
    }

    // P5: FULL-WIDTH FIGURE TOP + ASYMMETRIC DIAGNOSIS BOTTOM
    if (item.layout === 'fig-top-diag') {
      await addFigure(slide, item.figureFile, 0.56, 1.36, 12.21, 4.06);
      addRule(slide, 0.62, 5.56, 12.10, 0.026, C.greenLine);
      slide.addText(item.leadTitle, { x: 0.62, y: 5.72, w: 4.1, h: 0.58, fontFace: FONT, fontSize: 28, bold: true, color: C.green, margin: 0 });
      slide.addText(item.leadSub, { x: 0.62, y: 6.34, w: 4.1, h: 0.66, fontFace: FONT, fontSize: 14, color: C.muted, lineSpacingMultiple: 1.3, margin: 0 });
      addRule(slide, 4.92, 5.72, 0.024, 1.24, C.greenLine);
      item.checks.forEach((c, i) => {
        const cy = 5.76 + i * 0.64;
        slide.addShape('roundRect', { x: 5.18, y: cy + 0.02, w: 1.18, h: 0.36, rectRadius: 0.5, fill: { color: C.greenWash }, line: { color: C.greenWash, width: 0 } });
        slide.addText(c.label, { x: 5.18, y: cy + 0.02, w: 1.18, h: 0.36, fontFace: FONT, fontSize: 12.5, bold: true, color: C.green, align: 'center', valign: 'middle', margin: 0 });
        slide.addText(c.desc, { x: 6.54, y: cy, w: 6.18, h: 0.44, fontFace: FONT, fontSize: 14.5, color: C.ink, valign: 'middle', margin: 0 });
      });
      continue;
    }

    // P6: 4-STEP PIPELINE + 2 METRIC BANDS + FORMULA
    if (item.layout === 'pipeline-4step') {
      const sW = 2.82, sGap = 0.27;
      item.steps.forEach((s, i) => {
        const sx = 0.62 + i * (sW + sGap);
        addRule(slide, sx, 1.54, sW, 0.03, C.greenLine);
        slide.addText(s.num, { x: sx, y: 1.66, w: 0.6, h: 0.26, fontFace: FONT, fontSize: 13, bold: true, color: C.green, margin: 0 });
        slide.addText(s.title, { x: sx, y: 1.94, w: sW - 0.1, h: 0.36, fontFace: FONT, fontSize: 17, bold: true, color: C.ink, margin: 0 });
        slide.addText(s.desc, { x: sx, y: 2.34, w: sW - 0.1, h: 0.78, fontFace: FONT, fontSize: 14, color: C.muted, lineSpacingMultiple: 1.3, margin: 0 });
        if (i < 3) {
          slide.addText('→', { x: sx + sW, y: 1.90, w: 0.28, h: 0.36, fontFace: FONT, fontSize: 17, bold: true, color: C.green, align: 'center', margin: 0 });
        }
      });

      const cW = 5.84, cGap = 0.42;
      item.summaryCards.forEach((c, i) => {
        const cx = 0.62 + i * (cW + cGap);
        slide.addShape('roundRect', { x: cx, y: 3.44, w: cW, h: 1.96, rectRadius: 0.14, fill: { color: C.greenWash }, line: { color: C.greenWash, width: 0 } });
        addRule(slide, cx, 3.44, 0.06, 1.96, C.green);
        slide.addText(c.tag, { x: cx + 0.28, y: 3.62, w: cW - 0.44, h: 0.30, fontFace: FONT, fontSize: 13, bold: true, color: C.muted, margin: 0 });
        slide.addText(c.value, { x: cx + 0.28, y: 3.96, w: cW - 0.44, h: 0.62, fontFace: FONT, fontSize: 29, bold: true, color: C.green, margin: 0 });
        slide.addText(c.desc, { x: cx + 0.28, y: 4.66, w: cW - 0.44, h: 0.56, fontFace: FONT, fontSize: 14, color: C.ink80, margin: 0 });
      });

      addFormulaBox(slide, eqMap, item.id, item.formulaText, 0.62, 5.76, 12.10, 1.04);
      continue;
    }

    // P7: TOP 3 TIERS + FULL-WIDTH FIGURE BOTTOM
    if (item.layout === 'top-tiers-fig-bottom') {
      const colW = 3.84, gap = 0.29;
      item.tiers.forEach((t, i) => {
        const cx = 0.62 + i * (colW + gap);
        if (t.highlight) {
          slide.addShape('roundRect', { x: cx, y: 1.36, w: colW, h: 1.18, rectRadius: 0.12, fill: { color: C.greenWash }, line: { color: C.greenWash, width: 0 } });
          addRule(slide, cx, 1.36, colW, 0.045, C.green);
        } else {
          addRule(slide, cx, 1.36, colW, 0.026, C.greenLine);
        }
        const pad = t.highlight ? 0.16 : 0;
        slide.addText(t.badge, { x: cx + pad, y: 1.48, w: colW - pad * 2, h: 0.34, fontFace: FONT, fontSize: 16, bold: true, color: C.green, margin: 0 });
        slide.addText(t.desc, { x: cx + pad, y: 1.86, w: colW - pad * 2, h: 0.60, fontFace: FONT, fontSize: 13.8, color: C.ink80, lineSpacingMultiple: 1.28, margin: 0 });
      });
      await addFigure(slide, item.figureFile, 0.56, 2.70, 12.21, 4.42);
      continue;
    }

    // P8: 5-STAGE LARGE BITWIDTH PIPELINE + 2 COLUMNS + FORMULA
    if (item.layout === 'bitwidth-arch') {
      const bW = 2.22, bGap = 0.25;
      item.stages.forEach((st, i) => {
        const bx = 0.62 + i * (bW + bGap);
        slide.addShape('roundRect', { x: bx, y: 1.54, w: bW, h: 1.54, rectRadius: 0.14, fill: { color: C.greenWash }, line: { color: C.greenLine, width: 0.8 } });
        slide.addText(st.tag, { x: bx + 0.16, y: 1.68, w: bW - 0.32, h: 0.26, fontFace: FONT, fontSize: 12, bold: true, color: C.muted, margin: 0 });
        slide.addText(st.bits, { x: bx + 0.16, y: 1.98, w: bW - 0.32, h: 0.44, fontFace: FONT, fontSize: 18, bold: true, color: C.green, margin: 0 });
        slide.addText(st.detail, { x: bx + 0.16, y: 2.48, w: bW - 0.32, h: 0.44, fontFace: FONT, fontSize: 13, color: C.ink80, margin: 0 });
        if (i < 4) {
          slide.addText('→', { x: bx + bW + 0.01, y: 2.12, w: 0.24, h: 0.34, fontFace: FONT, fontSize: 16, bold: true, color: C.green, align: 'center', margin: 0 });
        }
      });

      const colW = 5.84, gap = 0.42;
      item.columns.forEach((c, i) => {
        const cx = 0.62 + i * (colW + gap);
        addRule(slide, cx, 3.52, colW, 0.028, C.greenLine);
        slide.addText(c.title, { x: cx, y: 3.68, w: colW, h: 0.38, fontFace: FONT, fontSize: 17, bold: true, color: C.green, margin: 0 });
        slide.addText(c.desc, { x: cx, y: 4.12, w: colW, h: 1.12, fontFace: FONT, fontSize: 14.5, color: C.ink80, lineSpacingMultiple: 1.38, margin: 0 });
      });

      addFormulaBox(slide, eqMap, item.id, item.formulaText, 0.62, 5.74, 12.10, 1.04);
      continue;
    }

    // P9: FULL-WIDTH FIGURE TOP + 4 COMPACT LARGE COLUMNS
    if (item.layout === 'fig-top-4col') {
      await addFigure(slide, item.figureFile, 0.56, 1.36, 12.21, 4.22);
      const colW = 2.84, gap = 0.245;
      item.columns.forEach((col, i) => {
        const cx = 0.62 + i * (colW + gap);
        addRule(slide, cx, 5.72, colW, 0.026, C.greenLine);
        slide.addText(col.title, { x: cx, y: 5.84, w: colW, h: 0.34, fontFace: FONT, fontSize: 15, bold: true, color: C.green, margin: 0 });
        slide.addText(col.desc, { x: cx, y: 6.20, w: colW, h: 0.88, fontFace: FONT, fontSize: 13.2, color: C.ink80, lineSpacingMultiple: 1.3, margin: 0 });
      });
      continue;
    }

    // P10: TOP 3 LARGE POINTS + FULL-WIDTH FIGURE BOTTOM
    if (item.layout === 'top-3col-fig-bottom') {
      const colW = 3.84, gap = 0.29;
      item.columns.forEach((col, i) => {
        const cx = 0.62 + i * (colW + gap);
        addRule(slide, cx, 1.36, colW, 0.026, C.greenLine);
        slide.addText(col.title, { x: cx, y: 1.48, w: colW, h: 0.34, fontFace: FONT, fontSize: 16, bold: true, color: C.green, margin: 0 });
        slide.addText(col.desc, { x: cx, y: 1.86, w: colW, h: 0.60, fontFace: FONT, fontSize: 13.8, color: C.ink80, lineSpacingMultiple: 1.28, margin: 0 });
      });
      await addFigure(slide, item.figureFile, 0.56, 2.66, 12.21, 4.48);
      continue;
    }

    // CODE-2COL: LSP-STYLE SYNTAX HIGHLIGHTED CODE PANELS
    if (item.layout === 'code-2col') {
      const boxW = 5.90, gap = 0.30, boxY = 1.36, boxH = 5.74;
      item.blocks.forEach((b, i) => {
        const bx = 0.62 + i * (boxW + gap);
        slide.addShape('roundRect', { x: bx, y: boxY, w: boxW, h: boxH, rectRadius: 0.10, fill: { color: 'FFFFFF' }, line: { color: 'D0D7DE', width: 1 } });
        slide.addShape('rect', { x: bx, y: boxY, w: boxW, h: 0.42, fill: { color: 'F6F8FA' }, line: { color: 'D0D7DE', width: 0.5 } });
        slide.addText(b.file, { x: bx + 0.16, y: boxY + 0.08, w: 4.50, h: 0.26, fontFace: 'DejaVu Sans Mono', fontSize: 10.5, bold: true, color: '1F2328', margin: 0 });
        slide.addText(b.lang.toUpperCase(), { x: bx + boxW - 1.15, y: boxY + 0.08, w: 1.00, h: 0.26, fontFace: 'DejaVu Sans Mono', fontSize: 9.5, bold: true, color: '57606A', align: 'right', margin: 0 });

        const lines = tokenizeCode(b.code, b.lang);
        const runs = [];
        lines.forEach((toks, lineIdx) => {
          runs.push({ text: String(lineIdx + 1).padStart(2, ' ') + '  ', options: { fontFace: 'DejaVu Sans Mono', fontSize: 10.2, color: '8C959F' } });
          toks.forEach((t) => {
            runs.push({
              text: t.text,
              options: {
                fontFace: 'DejaVu Sans Mono',
                fontSize: 10.2,
                color: TOKEN_COLORS[t.type] || '1F2328',
                bold: t.type === 'kw',
                italic: t.type === 'cmt',
              },
            });
          });
          if (lineIdx < lines.length - 1) {
            runs.push({ text: '\n', options: { fontFace: 'DejaVu Sans Mono', fontSize: 10.2 } });
          }
        });
        slide.addText(runs, { x: bx + 0.16, y: boxY + 0.52, w: boxW - 0.32, h: boxH - 0.64, valign: 'top', lineSpacingMultiple: 1.24, margin: 0 });
      });
      continue;
    }

    // P11: ASYMMETRIC SUMMARY
    if (item.layout === 'summary-split') {
      item.pillars.forEach((p, i) => {
        const py = 1.66 + i * 2.12;
        addRule(slide, 0.62, py, 5.88, 0.028, C.darkLine);
        slide.addText(p.tag, { x: 0.62, y: py + 0.14, w: 5.88, h: 0.28, fontFace: FONT, fontSize: 13.5, bold: true, color: C.greenLight, margin: 0 });
        slide.addText(p.title, { x: 0.62, y: py + 0.46, w: 5.88, h: 0.44, fontFace: FONT, fontSize: 21, bold: true, color: C.white, margin: 0 });
        slide.addText(p.desc, { x: 0.62, y: py + 0.96, w: 5.88, h: 0.92, fontFace: FONT, fontSize: 15, color: C.darkMuted, lineSpacingMultiple: 1.38, margin: 0 });
      });

      const cx = 6.96, cw = 5.76;
      slide.addShape('roundRect', { x: cx, y: 1.66, w: cw, h: 4.18, rectRadius: 0.14, fill: { color: '113624' }, line: { color: C.darkLine, width: 1 } });
      slide.addText('完整实验复现步骤', { x: cx + 0.30, y: 1.88, w: cw - 0.60, h: 0.36, fontFace: FONT, fontSize: 16, bold: true, color: C.greenLight, margin: 0 });
      item.commands.forEach((cmd, i) => {
        const cy = 2.40 + i * 0.82;
        slide.addText(item.commandLabels[i], { x: cx + 0.30, y: cy, w: cw - 0.60, h: 0.24, fontFace: FONT, fontSize: 12.5, color: C.darkMuted, margin: 0 });
        slide.addText(cmd, { x: cx + 0.30, y: cy + 0.28, w: cw - 0.60, h: 0.36, fontFace: 'DejaVu Sans Mono', fontSize: 12, color: C.white, margin: 0 });
      });

      addRule(slide, 0.62, 6.24, 12.10, 0.016, C.darkLine);
      slide.addText(item.closing, { x: 0.62, y: 6.40, w: 8.2, h: 0.44, fontFace: FONT, fontSize: 20, bold: true, color: C.greenLight, margin: 0 });
      slide.addText(`DSP-CMA · ${slidesData.length} 页答辩演示文稿`, { x: 8.9, y: 6.48, w: 3.82, h: 0.32, fontFace: FONT, fontSize: 13, color: C.darkMuted, align: 'right', margin: 0 });
    }
  }

  await pptx.writeFile({ fileName: OUT_PPTX });
  console.log('Generated editable PowerPoint:', OUT_PPTX);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
