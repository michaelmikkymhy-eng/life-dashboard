// 大六壬 AI 白话解读代理（腾讯云 SCF Web函数版）
// 2026-11-18：EdgeOne 默认域名对大陆强制预览签名（3 小时过期 → 401），改走 SCF 函数 URL。
// v2：上游请求改用 Node 内置 https 模块——Node 16 没有全局 fetch，首版在 Node16 运行时
//     一到上游调用就崩（表现为函数 URL 返回 502）。https 模块 16/18/20 通吃。
// 部署：SCF 控制台新建「Web函数」（Node.js）→ 粘贴本文件全部内容 → 高级配置环境变量
//       GLM_KEY=智谱Key → 创建 → 函数配置里开启「函数URL」（公网访问，无鉴权）→
//       执行超时时间改 90 秒（v3：必须 ≥ 代码里上游 timeout 80s + 余量，30 秒会先砍）→
//       把函数 URL 填进 index.html 的 AI_PROXY。
// 密钥纪律不变：GLM_KEY 只存平台环境变量，不进仓库、不进前端。

const http = require('http');
const https = require('https');

const PORT = 9000; // SCF Web函数约定端口
const GLM_HOST = 'open.bigmodel.cn';
const GLM_PATH = '/api/paas/v4/chat/completions';

function send(res, status, obj) {
  const body = JSON.stringify(obj);
  res.writeHead(status, {
    'Content-Type': 'application/json',
    'Access-Control-Allow-Origin': '*',   // 页面在 santeb.github.io，公开页面公开源
    'Access-Control-Allow-Headers': 'Content-Type',
    'Access-Control-Allow-Methods': 'POST, OPTIONS',
  });
  res.end(body);
}

// 用内置 https 模块 POST 上游（Promise 封装）
// 2026-12-01 双模型分流：deep=true 走 GLM_MODEL_DEEP（默认 glm-4.7-flash 免费档里最强；
// 曾试 glm-4-air 但付费档未充值稳定 429，弃），否则 GLM_MODEL（默认 glm-4-flash，每天 1 次钩子不动）。
// 以后充值可换 glm-4.5-air/更强模型，改环境变量即可。
function callGlmOnce(key, prompt, deep) {
  return new Promise((resolve, reject) => {
    const payload = JSON.stringify({
      model: deep
        ? (process.env.GLM_MODEL_DEEP || 'glm-4.7-flash')
        : (process.env.GLM_MODEL || 'glm-4-flash'),
      messages: [{ role: 'user', content: prompt }],
      temperature: 0.7,
      // 2026-12-01：glm-4.7-flash 默认开「动态思考」，思考 token 计入输出预算，
      // 3072 会把 900-1400 字正文截断在半句（实测）。提到 8192 给思考+正文留足余量。
      max_tokens: deep ? 8192 : 2048,
    });
    const req = https.request({
      hostname: GLM_HOST,
      path: GLM_PATH,
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer ' + key,
        'Content-Length': Buffer.byteLength(payload),
      },
      timeout: 80000,   // v3（2026-11-25）：25s→80s。实测 glm-4-flash 生成 600-900 字解读常超 25s（长 prompt 3/3 稳定超时），
                        // 25s 硬限是「上游超时」根因。需同步把 SCF 函数「执行超时时间」改到 90 秒，否则函数层先砍。
    }, (up) => {
      let data = '';
      up.on('data', (c) => { data += c; });
      up.on('end', () => {
        if (up.statusCode !== 200) { reject(new Error('上游 ' + up.statusCode)); return; }
        try {
          const uj = JSON.parse(data);
          const text = (uj.choices && uj.choices[0] && uj.choices[0].message && uj.choices[0].message.content) || '';
          resolve(text);
        } catch (e) { reject(new Error('上游响应解析失败')); }
      });
    });
    req.on('timeout', () => { req.destroy(new Error('上游超时')); });
    req.on('error', (e) => reject(e));
    req.write(payload);
    req.end();
  });
}

// 2026-12-01 429 退避重试：GLM-4.7-Flash 免费档限流为概率触发（实测约 1/3 概率 429，
// 间隔几秒重试大多通过；测试密集期撞率会显著升高）。429 是上游立即返回、不耗时长连接，
// 四发退避 5s/10s/20s（累计 35s）+ 一次成功生成 15-25s，SCF 90s 执行超时内可容纳。
// 只对 429 重试，超时/5xx/4xx 一律照抛不掩盖。
async function callGlm(key, prompt, deep) {
  var waits = [5000, 10000, 20000];
  for (let attempt = 0; attempt < 4; attempt++) {
    try {
      return await callGlmOnce(key, prompt, deep);
    } catch (e) {
      if (attempt < 3 && e && /上游 429/.test(e.message)) {
        await new Promise((r) => setTimeout(r, waits[attempt]));
        continue;
      }
      throw e;
    }
  }
}

const server = http.createServer((req, res) => {
  if (req.method === 'OPTIONS') { send(res, 204, {}); return; }
  if (req.method !== 'POST') { send(res, 405, { error: 'POST only' }); return; }

  const key = process.env.GLM_KEY;
  if (!key) { send(res, 500, { error: 'GLM_KEY 未配置' }); return; }

  let body = '';
  req.on('data', (c) => { body += c; if (body.length > 64 * 1024) req.destroy(); });
  req.on('end', async () => {
    let j;
    try { j = JSON.parse(body); } catch (e) { send(res, 400, { error: 'bad json' }); return; }
    const prompt = j && typeof j.prompt === 'string' ? j.prompt : '';
    // 2026-12-06 上限 4000→8000：高级版(deep) prompt 实测 4071-4122 字符，4000 上限
    // 导致高级解读全部被拒（前端显示「prompt 非法或超长」）。GLM 上下文 128k，8000 仍有巨大余量。
    if (!prompt || prompt.length > 8000) {
      send(res, 400, { error: 'prompt 非法或超长' }); return;
    }
    const deep = !!(j && j.deep);   // 2026-12-01：高级版标志，分流强模型；旧前端不带此字段照常走免费档
    try {
      const text = await callGlm(key, prompt, deep);
      send(res, 200, { text });
    } catch (e) {
      send(res, 502, { error: '上游请求失败: ' + e.message });
    }
  });
});

server.listen(PORT, () => {
  console.log('daliuren ai proxy listening on ' + PORT);
});
