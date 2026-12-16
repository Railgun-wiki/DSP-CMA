import React from 'react';
import { slidesData } from './slides-data.js';
import { tokenizeCode } from './code-highlight.js';

const mediaRoot = import.meta.env.BASE_URL + 'media/';
const mediaSrc = (key, file) => window.defenseMedia?.[key] ?? mediaRoot + file;

function renderBody(item) {
  if (item.layout === 'cover') {
    return <>
      <p className="lead">{item.lead}</p>
      <div className="cover-grid">
        {item.roadmap.map((r) => (
          <div key={r.tag}>
            <span className="tag">{r.tag}</span>
            <b>{r.title}</b>
            <p>{r.desc}</p>
          </div>
        ))}
      </div>
      <div className="credit">
        {item.credit.map((c, idx) => (idx === 0 ? c : <span key={c}>{c}</span>))}
      </div>
    </>;
  }

  if (item.layout === 'fig-top-2col') {
    return <>
      <figure className="figure-wide">
        <img src={mediaSrc(item.figureKey, item.figureFile)} alt={item.figureAlt} />
      </figure>
      <div className="cols-2">
        {item.columns.map((c) => (
          <div key={c.title}>
            <b>{c.title}</b>
            <p>{c.desc}</p>
          </div>
        ))}
      </div>
    </>;
  }

  if (item.layout === 'top-2col-fig-bottom') {
    return <>
      <div className="cols-2 cols-top">
        {item.columns.map((c) => (
          <div key={c.title} className={c.accent ? 'col-accent' : ''}>
            <b>{c.title}</b>
            <p>{c.desc}</p>
          </div>
        ))}
      </div>
      <figure className="figure-wide">
        <img src={mediaSrc(item.figureKey, item.figureFile)} alt={item.figureAlt} />
      </figure>
    </>;
  }

  if (item.layout === 'fig-top-arrow3') {
    return <>
      <figure className="figure-wide">
        <img src={mediaSrc(item.figureKey, item.figureFile)} alt={item.figureAlt} />
      </figure>
      <ol className="arrow-strip">
        {item.flowSteps.map((s) => (
          <li key={s.step}>
            <b>{s.step}</b>
            <p>{s.desc}</p>
          </li>
        ))}
      </ol>
    </>;
  }

  if (item.layout === 'fig-top-diag') {
    return <>
      <figure className="figure-wide">
        <img src={mediaSrc(item.figureKey, item.figureFile)} alt={item.figureAlt} />
      </figure>
      <div className="diag-bottom">
        <div className="diag-lead">
          <strong>{item.leadTitle}</strong>
          <p>{item.leadSub}</p>
        </div>
        <div className="diag-checks">
          {item.checks.map((c) => (
            <div key={c.label} className="diag-check-row">
              <span className="diag-tag">{c.label}</span>
              <p>{c.desc}</p>
            </div>
          ))}
        </div>
      </div>
    </>;
  }

  if (item.layout === 'pipeline-4step') {
    return <>
      <ol className="flow-steps">
        {item.steps.map((s) => (
          <li key={s.num}>
            <span className="step-num">{s.num}</span>
            <b>{s.title}</b>
            <p>{s.desc}</p>
          </li>
        ))}
      </ol>
      <div className="summary-cards">
        {item.summaryCards.map((c) => (
          <div key={c.tag} className="metric-band">
            <span className="band-tag">{c.tag}</span>
            <strong>{c.value}</strong>
            <p>{c.desc}</p>
          </div>
        ))}
      </div>
      {item.formulaFile && (
        <div className="formula">
          <img className="formula-img" src={mediaSrc(item.formulaKey, item.formulaFile)} alt={item.formulaText} />
        </div>
      )}
    </>;
  }

  if (item.layout === 'top-tiers-fig-bottom') {
    return <>
      <div className="tier-row">
        {item.tiers.map((t) => (
          <div key={t.badge} className={t.highlight ? 'tier-card tier-best' : 'tier-card'}>
            <b>{t.badge}</b>
            <p>{t.desc}</p>
          </div>
        ))}
      </div>
      <figure className="figure-wide">
        <img src={mediaSrc(item.figureKey, item.figureFile)} alt={item.figureAlt} />
      </figure>
    </>;
  }

  if (item.layout === 'bitwidth-arch') {
    return <>
      <ol className="bit-pipeline">
        {item.stages.map((st) => (
          <li key={st.tag}>
            <span className="bit-tag">{st.tag}</span>
            <strong>{st.bits}</strong>
            <p>{st.detail}</p>
          </li>
        ))}
      </ol>
      <div className="cols-2" style={{ marginTop: 28 }}>
        {item.columns.map((c) => (
          <div key={c.title}>
            <b>{c.title}</b>
            <p>{c.desc}</p>
          </div>
        ))}
      </div>
      {item.formulaFile && (
        <div className="formula">
          <img className="formula-img" src={mediaSrc(item.formulaKey, item.formulaFile)} alt={item.formulaText} />
        </div>
      )}
    </>;
  }

  if (item.layout === 'fig-top-4col') {
    return <>
      <figure className="figure-wide">
        <img src={mediaSrc(item.figureKey, item.figureFile)} alt={item.figureAlt} />
      </figure>
      <div className="cols-4">
        {item.columns.map((col) => (
          <div key={col.title}>
            <b>{col.title}</b>
            <p>{col.desc}</p>
          </div>
        ))}
      </div>
    </>;
  }

  if (item.layout === 'top-3col-fig-bottom') {
    return <>
      <div className="cols-3 cols-top">
        {item.columns.map((col) => (
          <div key={col.title}>
            <b>{col.title}</b>
            <p>{col.desc}</p>
          </div>
        ))}
      </div>
      <figure className="figure-wide">
        <img src={mediaSrc(item.figureKey, item.figureFile)} alt={item.figureAlt} />
      </figure>
    </>;
  }

  if (item.layout === 'code-2col') {
    return <>
      <div className="code-grid-2">
        {item.blocks.map((b) => {
          const lines = tokenizeCode(b.code, b.lang);
          return (
            <div key={b.file} className="code-panel">
              <div className="code-header">
                <span className="code-file">{b.file}</span>
                <span className="code-lang">{b.lang.toUpperCase()}</span>
              </div>
              <pre className="code-body">
                {lines.map((toks, idx) => (
                  <div key={idx} className="code-line">
                    <span className="ln">{idx + 1}</span>
                    <span className="lc">
                      {toks.map((t, j) => (
                        <span key={j} className={'tok-' + t.type}>{t.text}</span>
                      ))}
                    </span>
                  </div>
                ))}
              </pre>
            </div>
          );
        })}
      </div>
    </>;
  }

  if (item.layout === 'summary-split') {
    return <>
      <div className="summary-grid">
        <div className="pillar-stack">
          {item.pillars.map((p) => (
            <div key={p.tag} className="pillar-item">
              <span className="tag">{p.tag}</span>
              <b>{p.title}</b>
              <p>{p.desc}</p>
            </div>
          ))}
        </div>
        <div className="cmd-panel">
          <h3>完整实验复现步骤</h3>
          <ol className="cmd-list">
            {item.commands.map((cmd, idx) => (
              <li key={cmd}>
                <span className="cmd-label">{item.commandLabels[idx]}</span>
                <code>{cmd}</code>
              </li>
            ))}
          </ol>
        </div>
      </div>
      <div className="thank-you">
        <strong>{item.closing}</strong>
        <span>DSP-CMA · {slidesData.length} 页答辩演示</span>
      </div>
    </>;
  }

  return null;
}

export const slides = slidesData.map((item) => ({
  ...item,
  cover: item.layout === 'cover',
  body: renderBody(item),
}));
