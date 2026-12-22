// Comment -> DM bot of Tech आसान on Cloudflare (free plan). Meta's webhook only WAKES the bot: the payload is never trusted or read, the bot
// asks Meta itself what is new. So a forged call can at most cause one extra check. A cron wakes it too, as a backstop.
// One Durable Object runs everything one after another, so nobody is messaged twice.
// Switch: MODE = off | test | on, FB_MODE = test | on for Facebook (wrangler.jsonc). Secrets: PAGE_TOKEN, HOOK_PATH.
import { DurableObject } from 'cloudflare:workers';
import { runDm } from './dm-core.mjs';
import privacy from './privacy.html';
import home from './home.html';
import terms from './terms.html';
import { guidePage } from './guide.mjs';

const GRAPH = 'https://graph.facebook.com/v26.0';
const POSTED = 'https://raw.githubusercontent.com/storywala108-cmd/tech-aasan-reels/main/state/posted.json';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const plain = (text, status = 200) => new Response(text, { status, headers: { 'content-type': 'text/plain; charset=utf-8',
  'x-content-type-options': 'nosniff', 'referrer-policy': 'no-referrer', 'cache-control': 'no-store', 'x-robots-tag': 'noindex',
  'strict-transport-security': 'max-age=31536000' } });
const same = (a, b) => {
  const x = new TextEncoder().encode(a || ''), y = new TextEncoder().encode(b || '');
  return x.length === y.length && x.length > 0 && crypto.subtle.timingSafeEqual(x, y);
};
// the posted reels with the text each one sends; the Instagram number of a reel is looked up by its link
export async function loadReels(get, graph, igId, log) {
  let posted; try { posted = await get(POSTED); } catch { log('posted.json not reachable'); return []; }
  const m = await graph(`${igId}/media`, { fields: 'id,permalink', limit: '50' }, 'GET');
  if (!m.ok) log(`ig media list failed: HTTP ${m.status}`);
  const code = (u) => /\/(?:reel|reels|p)\/([\w-]+)/.exec(u || '')?.[1];
  const ids = new Map((m.body?.data || []).map((x) => [code(x.permalink), x.id]));
  return posted.filter((p) => p.url).map((p) => ({ tool: p.tool || p.title, link: p.url, dm: p.dm || `${p.title}\n${p.url}`,
    ig_media_id: ids.get(code(p.ig_reel)) || '', fb_post_id: code(p.fb_reel) || '' }));
}
const bot = (env) => env.BOT.get(env.BOT.idFromName('bot'));

export default {
  async fetch(req, env) {
    const u = new URL(req.url);
    const page = { '/': home, '/privacy': privacy, '/terms': terms }[u.pathname];
    if (req.method === 'GET' && page) return new Response(page, { headers: { 'content-type': 'text/html; charset=utf-8',
      'x-content-type-options': 'nosniff', 'referrer-policy': 'no-referrer', 'strict-transport-security': 'max-age=31536000',
      'content-security-policy': "default-src 'none'; style-src 'unsafe-inline'; img-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'" } });
    const g = /^\/g\/([\w-]{1,40})$/.exec(u.pathname);          // the full guide of one reel, promised in its ending
    if (req.method === 'GET' && g) {
      const r = await fetch(`https://raw.githubusercontent.com/${REPO}/main/state/guides/${g[1]}.json`, { cf: { cacheTtl: 120, cacheEverything: true } });
      if (!r.ok) return plain('यह guide अभी नहीं मिली, थोड़ी देर बाद फिर खोलो।', 404);
      return new Response(guidePage(await r.json()), { headers: { 'content-type': 'text/html; charset=utf-8', 'x-content-type-options': 'nosniff', 'referrer-policy': 'no-referrer',
        'x-robots-tag': 'noindex', 'cache-control': 'public, max-age=300', 'strict-transport-security': 'max-age=31536000',
        'content-security-policy': "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'" } });
    }
    if (!same(u.pathname.slice(1), env.HOOK_PATH)) return plain('Not found', 404);
    if (req.method === 'GET') {
      const q = u.searchParams;
      return q.get('hub.mode') === 'subscribe' && same(q.get('hub.verify_token'), env.VERIFY_WORD)
        ? plain(q.get('hub.challenge') || '') : plain('Forbidden', 403);
    }
    if (req.method !== 'POST') return plain('Method not allowed', 405);
    if (env.MODE !== 'off') await bot(env).wake(1500);
    return plain('ok');
  },
  async scheduled(e, env, ctx) {
    ctx.waitUntil(timer(env, e.scheduledTime).catch(() => {}));
    if (env.MODE !== 'off') await bot(env).wake(0);
  },
};

export class Bot extends DurableObject {
  // many webhooks close together become one run
  async wake(ms) {
    const s = this.ctx.storage;
    if ((await s.getAlarm()) === null) await s.setAlarm(Date.now() + ms);
  }
  async alarm() {
    const { env } = this, s = this.ctx.storage;
    if (env.MODE === 'off') return;
    const test = env.MODE !== 'on';
    const log = (m) => console.log(m);
    // conversations from before the switch-on are never touched
    let since = await s.get('since');
    if (!test && !since) { since = Date.now(); await s.put('since', since); }
    const graph = async (path, params, method) => {
      const get = method === 'GET';
      const url = `${GRAPH}/${path}${get ? '?' + new URLSearchParams(params) : ''}`;
      try {
        const r = await fetch(url, { method, signal: AbortSignal.timeout(20000), headers: { authorization: `Bearer ${env.PAGE_TOKEN}`,
          ...(get ? {} : { 'content-type': 'application/json' }) }, ...(get ? {} : { body: JSON.stringify(params) }) });
        return { ok: r.ok, status: r.status, body: await r.json().catch(() => ({})) };
      } catch { return { ok: false, status: 0, body: {} }; }
    };
    let guides = await loadReels(async (u) => { const r = await fetch(u, { cf: { cacheTtl: 120 } }); if (!r.ok) throw 0; return r.json(); }, graph, env.IG_ID, log);
    const all = guides;
    // free plan: 50 outside calls per run, so the 5 newest reels every time and the older ones in turn
    if (guides.length > 6) {
      const old = guides.slice(0, -5), n = (await s.get('turn')) || 0;
      await s.put('turn', n + 1);
      guides = [old[n % old.length], ...guides.slice(-5)];
    }
    const pre = test ? 'test:' : 'c:';  // a comment answered during the test counts as answered
    const r = await runDm({ graph, guides, all, log, sleep, testCode: test ? env.TEST_CODE || 'no-code-set' : '',
      fbTestCode: test || env.FB_MODE !== 'on' ? env.TEST_CODE || 'no-code-set' : '',
      store: { get: async (k) => (await s.get(pre + k)) ?? s.get('test:' + k), set: (k, v) => s.put(pre + k, v) },
      pageId: env.PAGE_ID, igId: env.IG_ID, igName: env.IG_NAME, since: since || 0, maxSend: 8, maxPages: 1, chats: 20 });
    log(`run done (${env.MODE}): ${r.sent} sent, ${r.failed} failed`);
    if (r.more) await s.setAlarm(Date.now() + 5000);
  }
}


// GitHub's own schedule starts late (often hours). This 5-minute cron starts the jobs on time instead.
// Posting: at each slot and twice more as backup; the workflow itself posts at most once per slot.
// YouTube replies: every 30 min (the workflow does nothing while YT_REPLY is off).
const REPO = 'storywala108-cmd/tech-aasan-reels';
async function dispatch(env, wf) {
  if (!env.GH_DISPATCH_TOKEN) return;
  await fetch(`https://api.github.com/repos/${REPO}/actions/workflows/${wf}/dispatches`, {
    method: 'POST', body: JSON.stringify({ ref: 'main' }),
    headers: { authorization: `Bearer ${env.GH_DISPATCH_TOKEN}`, accept: 'application/vnd.github+json', 'user-agent': 'tech-aasan-timer' } });
}
export function due(ms, slots = '13:00,19:00') {
  const ist = new Date(ms + 330 * 60000), m = ist.getUTCHours() * 60 + ist.getUTCMinutes();
  const post = slots.split(',').some(s => { const [h, mi] = s.split(':').map(Number), d = m - (h * 60 + mi); return [0, 30, 90].some(x => d >= x && d < x + 5); });
  // a new reel right after the free AI limit resets (13:30 IST) and four more times; a full stock ends the run at once
  const make = ['02:05', '06:05', '10:05', '14:05', '20:05'].some(s => { const [h, mi] = s.split(':').map(Number), d = m - (h * 60 + mi); return d >= 0 && d < 5; });
  return { post, make, replies: m % 30 >= 15 && m % 30 < 20 };
}
async function timer(env, ms) {
  const d = due(ms, env.POST_SLOTS || '13:00,19:00');
  if (d.post) await dispatch(env, 'publish.yml');
  if (d.make) await dispatch(env, 'make.yml');
  if (d.replies) await dispatch(env, 'yt_replies.yml');
}
