/**
 * santeb 引擎 ↔ Python 实现 跨语言回测（node 侧）
 * 运行：node cross_check.js <samples.json> <out.json>
 * 复用 test.js 的 DOM 桩方案，直接执行 index.html 里的引擎代码。
 */
const fs = require('fs');
const vm = require('vm');
const path = require('path');

const [samplesPath, outPath] = process.argv.slice(2);
const samples = JSON.parse(fs.readFileSync(samplesPath, 'utf8'));

function stub() {
  const f = function () { return stub(); };
  return new Proxy(f, {
    get(t, k) {
      if (k === 'value' || k === 'innerHTML' || k === 'textContent') return '';
      if (k === 'checked') return false;
      if (k === 'length') return 0;
      if (typeof k === 'symbol') return undefined;
      return stub();
    },
    set() { return true; },
    apply() { return stub(); },
    construct() { return stub(); }
  });
}

const HTML = path.join(__dirname, 'santeb-daliuren', 'index.html');
const allScripts = fs.readFileSync(HTML, 'utf8').match(/<script>([\s\S]*?)<\/script>/g) || [];
let code = allScripts.reduce((a, b) => (b && b.length > (a ? a.length : 0)) ? b : a, null);
code = code.replace(/^<script>/, '').replace(/<\/script>$/, '');
const ctx = vm.createContext({
  document: stub(), window: stub(), console,
  location: { search: '', origin: 'http://localhost', pathname: '/index.html' },
  navigator: {}
});
vm.runInContext(code, ctx);
// 引擎导出对象（index.html 尾部 window.DLR = {...}；此处经 ctx.window 取）
const DLR = ctx.DLR;
if (!DLR || !DLR.calc) { console.error('未取得 DLR.calc'); process.exit(1); }

const out = samples.map(s => {
  let r;
  if (s.lng !== null && s.lng !== undefined) {
    const ts = DLR.trueSolar(s.y, s.m, s.d, s.hour, s.minute, s.lng);
    r = DLR.calc(ts.y, ts.m, ts.d, ts.hb, { solarHour: ts.hour });
  } else {
    const hb = Math.floor(((s.hour + 1) % 24) / 2);
    r = DLR.calc(s.y, s.m, s.d, hb);
  }
  // yingqi 的「太岁发用」分支依赖 r.raw（页面由 divine 注入）；测试环境须手动补，否则 y 恒为默认 0
  r.raw = { y: s.y, m: s.m, d: s.d };
  const q1 = { key: 'cai', l: '财运' };
  const p1 = DLR.panding(r, q1, null);
  const y1 = DLR.yingqi(r, q1, null);
  const q2 = { key: 'hun', l: '感情' };
  const y2 = DLR.yingqi(r, q2, null);
  return {
    ysb: [r.ysb.stem, r.ysb.branch], msb: [r.msb.stem, r.msb.branch],
    dsb: [r.dsb.stem, r.dsb.branch], hsb: [r.hsb.stem, r.hsb.branch],
    moonBr: r.moonBr, heavenMap: r.heavenMap,
    lessons: r.lessons.map(l => [l.u, l.l, l.ke === '上克下' ? 'u' : (l.ke === '下贼上' ? 'd' : null)]),
    san: [r.chu, r.zhang, r.mo], zongmen: r.zongmen,
    grBr: r.grBr, grEarth: r.grEarth, shun: r.shun,
    generals: Object.values(r.generals).map(g => g.jiang),
    kvm: r.kvmWang,
    pan1: { verdict: p1.verdict, net: p1.net, hard: p1.hard, item0: (p1.items && p1.items[0]) ? p1.items[0].v : '' },
    yq1: [y1.win, y1.speed], yq2: [y2.win, y2.speed],
    bifa: DLR.bifaHits(r).map(h => h.n),
    csc: (() => { const c = DLR.classSanChuan(r, 'cai'); return c ? [c.chu, c.zhang, c.mo, c.fb, c.offKT] : null; })()
  };
});
fs.writeFileSync(outPath, JSON.stringify(out));
console.log('done ' + out.length);
