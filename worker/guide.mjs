// One reel's guide as a phone page. Everything from the JSON is escaped; no scripts on the page.
const e = (t) => String(t ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export function guidePage(g) {
  const url = /^https:\/\//.test(g.url || '') ? g.url : '';
  return `<!DOCTYPE html><html lang="hi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>${e(g.tool)}: पूरी guide | Tech आसान</title><style>
*{box-sizing:border-box;margin:0}body{font-family:system-ui,"Noto Sans Devanagari",sans-serif;background:#f3f6ff;color:#0a0f24;line-height:1.65;font-size:17px}main{max-width:680px;margin:auto;padding:0 16px 40px}
header{background:linear-gradient(135deg,#1c3a9a,#0a0f24);color:#fff;padding:32px 16px}header div{max-width:680px;margin:auto}header b{color:#ffd21f}h1{font-size:28px;line-height:1.3;margin:10px 0}h2{font-size:22px;margin:30px 0 12px}
.c{background:#fff;border:1px solid #dbe3fb;border-radius:16px;padding:16px;margin:12px 0}.s{display:flex;gap:14px}.n{flex:0 0 38px;height:38px;border-radius:12px;background:#ffd21f;font-weight:800;display:grid;place-items:center}
h3{font-size:18px}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#0a0f24;color:#fff;border-radius:12px;padding:14px;margin-top:10px;font:15px/1.6 inherit;font-family:inherit;user-select:all;-webkit-user-select:all}
a.b{display:block;text-align:center;background:#1c3a9a;color:#fff;font-weight:700;border-radius:14px;padding:14px;text-decoration:none;margin:16px 0;overflow-wrap:anywhere}li{margin:8px 0}small{color:#44506f}</style></head><body>
<header><div>Tech <b>आसान</b><h1>${e(g.tool)}: पूरी guide</h1><p>${e(g.intro)}</p></div></header><main>
${g.note ? `<div class="c">ℹ️ ${e(g.note)}</div>` : ''}${url ? `<a class="b" href="${e(url)}" rel="noopener">Official page खोलो</a>` : ''}
<h2>Step by step</h2>${(g.steps || []).map((s, i) => `<div class="c s"><div class="n">${i + 1}</div><div><h3>${e(s.title)}</h3><p>${e(s.text)}</p></div></div>`).join('')}
<h2>Ready prompts</h2><small>Prompt पर tap करके copy करो, और [ ] में अपनी बात लिखो।</small>${(g.prompts || []).map((p) => `<div class="c"><h3>${e(p.use)}</h3><pre>${e(p.text)}</pre></div>`).join('')}
<h2>Tips</h2><div class="c"><ul style="padding-left:20px">${(g.tips || []).map((t) => `<li>${e(t)}</li>`).join('')}</ul></div>
<a class="b" href="https://www.instagram.com/techaasan.ai/" rel="noopener">रोज़ नए AI tools: @techaasan.ai को follow करो</a><small>यह guide AI की मदद से official page से बनी है। Tool में बदलाव हो सकते हैं।</small></main></body></html>`;
}
