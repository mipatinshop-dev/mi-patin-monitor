// Lighthouse (mobile) for a few representative pages; one run at a time with a pause.
import { execFileSync } from 'child_process';
import fs from 'fs';
const BASE = process.env.BASE || 'https://mi-patin.es', OUT = process.env.OUT || '../site-check-out';
const PAGES = (process.env.LH_PAGES || '/,/fr,/taller-azorin,/ru/blog/elektrosamokat-ne-zaryazhaetsya').split(',');
const rows = [];
for (const [i, p] of PAGES.entries()) {
  if (i) await new Promise(r => setTimeout(r, 8000));
  const f = `/tmp/lh${i}.json`;
  try {
    execFileSync('npx', ['-y', 'lighthouse@13.8.0', BASE + p, '--quiet', '--output=json', '--output-path=' + f,
      '--only-categories=performance,accessibility,best-practices,seo',
      '--blocked-url-patterns=*googletagmanager.com*', '--blocked-url-patterns=*connect.facebook.net*',
      '--chrome-flags=--headless=new --no-sandbox'], { stdio: 'inherit', timeout: 180000 });
    const j = JSON.parse(fs.readFileSync(f, 'utf8')), a = j.audits, c = j.categories;
    const opp = Object.values(a).filter(x => x.details && x.details.type === 'opportunity' && (x.numericValue || 0) > 150)
      .sort((x, y) => y.numericValue - x.numericValue).slice(0, 4).map(x => `${x.id} ~${Math.round(x.numericValue)}ms`);
    const fails = Object.values(a).filter(x => x.score !== null && x.score < 0.9 && x.scoreDisplayMode === 'binary').map(x => x.id).slice(0, 12);
    rows.push({ page: p, perf: Math.round(c.performance.score * 100), a11y: Math.round(c.accessibility.score * 100), bp: Math.round(c['best-practices'].score * 100), seo: Math.round(c.seo.score * 100),
      LCP: a['largest-contentful-paint'].displayValue, CLS: a['cumulative-layout-shift'].displayValue, TBT: a['total-blocking-time'].displayValue, FCP: a['first-contentful-paint'].displayValue,
      weight: a['total-byte-weight'].displayValue, lcpEl: ((a['largest-contentful-paint-element'] || {}).details || {}).items ? JSON.stringify(a['largest-contentful-paint-element'].details.items).slice(0, 220) : '',
      opp, fails, detail: Object.values(a).filter(x => x.score !== null && x.score < 0.9 && x.details && (x.details.items || []).length && /insight|shift|contrast|link-name|aria|heading|landmark|link-text|image|font|render|lcp|largest/.test(x.id))
        .map(x => x.id + ' (' + (x.displayValue || '') + '): ' + x.details.items.slice(0, 4).map(it => { const n = it.node || it; return (n.selector || n.nodeLabel || n.url || it.url || n.snippet || JSON.stringify(it)).toString().slice(0, 110); }).join(' ; ')),
      consoleErr: (((a['errors-in-console'] || {}).details || {}).items || []).map(x => String(x.description || x.source).slice(0, 120)) });
  } catch (e) { rows.push({ page: p, error: String(e.message || e).slice(0, 200) }); }
}
fs.mkdirSync(OUT, { recursive: true });
fs.writeFileSync(OUT + '/lighthouse.json', JSON.stringify(rows, null, 1));
fs.writeFileSync(OUT + '/lighthouse.md', '# Lighthouse (mobile)\n\n' + rows.map(r => r.error ? `- ${r.page}: ERROR ${r.error}` :
  `- ${r.page}: perf ${r.perf}, a11y ${r.a11y}, best ${r.bp}, seo ${r.seo}; LCP ${r.LCP}, CLS ${r.CLS}, TBT ${r.TBT}, FCP ${r.FCP}, ${r.weight}\n  - LCP element: ${r.lcpEl}\n  - savings: ${r.opp.join(', ') || '-'}\n  - failed audits: ${r.fails.join(', ') || '-'}\n  - console errors: ${r.consoleErr.join(' | ') || '-'}\n${(r.detail || []).map(t => '  - ' + t).join('\n')}`).join('\n') + '\n');
console.log(fs.readFileSync(OUT + '/lighthouse.md', 'utf8'));
