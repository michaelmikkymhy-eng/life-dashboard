// 大六壬 AI 解读兑换码生成器（2026-12-01 MVP；2026-12-03 规格参数化 1/5/20 次）
// ─────────────────────────────────────────────
// 用法：  node tools/gen_codes.js [数量] [批次名] [次数]
//   次数=1 → 单次码（¥1），打印 REDEEM_HASHES_1 数组
//   次数=5 → 5 次装码（¥5，爱发电最低定价档），打印 REDEEM_HASHES_5 数组
//   缺省  → 次数包码（20 次 · ¥9.9），打印 REDEEM_HASHES 数组
// 示例：  node tools/gen_codes.js 20 first        （20 次/9.9 元批次）
//         node tools/gen_codes.js 30 singles 1    （单次/1 元批次）
//         node tools/gen_codes.js 30 fives 5      （5 次装/5 元批次）
// 输出：
//   ① cases/redeem/<批次名>-<日期>.json —— 完整码表（含批次/规格/生成时间/明文码）
//      cases/ 整目录从不进仓库，码表只留本地（微信发货时从这里取码）
//   ② 控制台打印 var REDEEM_HASHES[_1]=[...] —— SHA-256 哈希数组，复制粘贴进 index.html
//      （单向哈希，页面里只有哈希不泄码；换批次就重跑一次、替换数组）
// 规格口径：DR-XXXXX-XXXXX，31 字符集（剔除易混 0/O/1/I/L），有效期 60 天自激活日
// 前端校验逻辑见 index.html「兑换码」段（redeemNorm/sha256Hex/paidLeft）。

const crypto = require('crypto');
const fs = require('fs');
const path = require('path');

const COUNT = parseInt(process.argv[2], 10) || 20;
const BATCH = (process.argv[3] || 'batch').replace(/[^a-zA-Z0-9_-]/g, '');
const TIMES = [1, 5, 20].includes(parseInt(process.argv[4], 10)) ? parseInt(process.argv[4], 10) : 20;
const PRICE = { 1: '1 元', 5: '5 元', 20: '9.9 元' };
const SUFFIX = { 1: '_1', 5: '_5', 20: '' };
const ALPH = '23456789ABCDEFGHJKMNPQRSTUVWXYZ'; // 31 chars, 无易混字符
const CODE_LEN = 10; // 5+5，31^10 ≈ 8.2e14 种，批量生成撞不上

function makeCode() {
  const bytes = crypto.randomBytes(CODE_LEN);
  let s = '';
  for (let i = 0; i < CODE_LEN; i++) s += ALPH[bytes[i] % ALPH.length];
  return 'DR-' + s.slice(0, 5) + '-' + s.slice(5);
}

function normalize(s) {
  return String(s).toUpperCase().replace(/[^0-9A-Z]/g, '');
}

function sha256Hex(s) {
  return crypto.createHash('sha256').update(s, 'utf8').digest('hex');
}

// 生成 + 查重（同批次内绝不重码）
const seen = new Set();
const codes = [];
while (codes.length < COUNT) {
  const c = makeCode();
  if (seen.has(c)) continue;
  seen.add(c);
  codes.push(c);
}

const batch = {
  batch: BATCH,
  created: new Date().toISOString(),
  spec: TIMES + ' 次 AI 解读 / 60 天有效（自激活日起）',
  price: PRICE[TIMES] + '（微信收款/爱发电下单）',
  codes: codes,
};

const outDir = path.join(__dirname, '..', 'cases', 'redeem');
if (!fs.existsSync(outDir)) fs.mkdirSync(outDir, { recursive: true });
const d = new Date();
const ds = d.getFullYear() + String(d.getMonth() + 1).padStart(2, '0') + String(d.getDate()).padStart(2, '0');
const outFile = path.join(outDir, `${BATCH}-${ds}.json`);
fs.writeFileSync(outFile, JSON.stringify(batch, null, 2), 'utf8');

const hashes = codes.map((c) => sha256Hex(normalize(c)));
console.log('✅ 码表已写入: ' + outFile + '  （' + COUNT + ' 个码，只留本地，勿进仓库）');
console.log('');
console.log('===== 把下面整段复制进 index.html，替换 REDEEM_HASHES' + SUFFIX[TIMES] + ' 数组 =====');
console.log('var REDEEM_HASHES' + SUFFIX[TIMES] + '=[');
for (const h of hashes) console.log("  '" + h + "',");
console.log('];');
console.log('===============================================================');
