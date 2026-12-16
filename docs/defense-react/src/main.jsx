import React, { useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { slides } from './slides.jsx';
import './styles.css';

function currentPage() {
  const match = slides.findIndex((slide) => '#' + slide.id === location.hash);
  return Math.max(match, 0);
}

function App() {
  const [page, setPage] = useState(currentPage);
  const [panel, setPanel] = useState(null);

  function go(index) {
    const next = Math.min(slides.length - 1, Math.max(0, index));
    if (next !== page) location.hash = slides[next].id;
    setPanel(null);
  }

  useEffect(() => {
    const syncPage = () => {
      setPage(currentPage());
      setPanel(null);
    };
    window.addEventListener('hashchange', syncPage);
    return () => window.removeEventListener('hashchange', syncPage);
  }, []);

  useEffect(() => {
    function onKey(event) {
      if (event.ctrlKey || event.metaKey || event.altKey || event.defaultPrevented) return;
      if (event.key === 'Escape') { setPanel(null); return; }
      if (event.target instanceof HTMLElement) {
        if (event.target.closest('input, textarea, select, [contenteditable="true"]')) return;
        if (event.key === ' ' && event.target.closest('button, a, summary')) return;
      }

      const keys = {
        ArrowLeft: page - 1,
        ArrowRight: page + 1,
        PageUp: page - 1,
        PageDown: page + 1,
        ' ': page + 1,
        Home: 0,
        End: slides.length - 1,
      };
      if (!Object.hasOwn(keys, event.key)) return;
      event.preventDefault();
      go(keys[event.key]);
    }
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [page]);

  const slide = slides[page];
  return <>
    <header className="toolbar">
      <button className="brand" onClick={() => go(0)}>DSP-CMA · 课程答辩</button>
      <nav aria-label="演示控制">
        <button aria-expanded={panel === 'contents'} aria-controls="slide-contents"
          onClick={() => setPanel(panel === 'contents' ? null : 'contents')}>目录</button>
        <button aria-expanded={panel === 'notes'} aria-controls="speaker-notes"
          onClick={() => setPanel(panel === 'notes' ? null : 'notes')}>提示</button>
        <button className="primary" onClick={() => window.print()}>打印</button>
      </nav>
    </header>
    {panel === 'contents' && <aside id="slide-contents" className="panel" aria-label="目录">
      <h2>汇报目录（共 {slides.length} 页）</h2>
      <ol>{slides.map((item, index) => <li key={item.id}>
        <button aria-current={index === page ? 'page' : undefined} onClick={() => go(index)}>
          {item.title}
        </button>
      </li>)}</ol>
    </aside>}
    {panel === 'notes' && <aside id="speaker-notes" className="panel notes" aria-label="讲述要点">
      <span className="speaker-tag">{slide.speaker} · 第 {page + 1} 页</span>
      <h2>{slide.title}</h2>
      <ul className="note-bullets">
        {slide.notes.map((n) => <li key={n}>{n}</li>)}
      </ul>
      <p className="caption">参考模块：{slide.source}</p>
    </aside>}
    <main aria-label="答辩演示">
      {slides.map((item, index) => (
        <section key={item.id} aria-labelledby={'title-' + item.id}
          className={['slide', item.theme ?? 'white', item.cover ? 'cover' : '', index === page ? 'visible' : ''].join(' ')}>
          <div className="slide-inner">
            {item.cover && <div className="kicker">{item.section}</div>}
            <h1 id={'title-' + item.id}>{item.title}</h1>
            <div className="slide-content">{item.body}</div>
          </div>
        </section>
      ))}
    </main>
    <footer className="controls">
      <button className="secondary" disabled={page === 0} onClick={() => go(page - 1)}>上一页</button>
      <span className="page" aria-live="polite" aria-label={`第 ${page + 1} 页，共 ${slides.length} 页`}>
        {page + 1} / {slides.length}
      </span>
      <button className="primary" disabled={page === slides.length - 1} onClick={() => go(page + 1)}>下一页</button>
    </footer>
  </>;
}

createRoot(document.getElementById('root')).render(<App />);
