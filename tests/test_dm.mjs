// The whole comment -> DM flow against a pretend Instagram/Facebook. Nothing is sent. Run: node tests/test_dm.mjs
import assert from 'node:assert/strict';
import { runDm, PUBLIC_OK } from '../worker/dm-core.mjs';
const PAGE = 'P', IG = 'I', now = () => new Date().toISOString();
const reels = ['OldTool', 'VoiceStudio', 'OpenShorts'].map((t, i) => ({ tool: t, link: `https://x.y/${t}`, dm: `${t} का link:\nhttps://x.y/${t}`, ig_media_id: 'm' + i, fb_post_id: 'f' + i }));
const W = { follow: new Set(), wrote: new Set(), com: {}, chat: {}, log: [], pub: 0, fail: false, seen: new Map() };
const ok = (body) => ({ ok: true, status: 200, body }), no = (code) => ({ ok: false, status: 400, body: { error: { code } } });
const who = {};
async function graph(p, q, m) {
  if (p.endsWith('/comments') && m === 'GET') return ok({ data: (W.com[p.split('/')[0]] || []) });
  if (p.endsWith('/replies') || p.endsWith('/comments')) { W.pub++; assert(PUBLIC_OK.includes(q.message)); return ok({ id: 'r' }); }
  if (p === `${PAGE}/conversations`) return ok({ data: Object.entries(W.chat).map(([, ms]) => ({ messages: { data: [...ms].reverse() } })) });
  if (p === `${PAGE}/messages`) {
    if (W.fail) return no(1);
    const u = q.recipient.id || who[q.recipient.comment_id];
    const t = q.message.text; assert(Buffer.byteLength(t) <= 1000, 'too long for Instagram'); assert(t.startsWith('⚡'));
    W.log.push([u, t, !!q.message.quick_replies]); (W.chat[u] ||= []).push({ from: { id: IG }, message: t, created_time: now(), id: 'b' }); return ok({});
  }
  if (W.noAccess) return no(200);
  return W.wrote.has(p) ? ok({ is_user_follow_business: W.follow.has(p) }) : no(230);
}
let n = 0;
const comment = (post, u, text, age = 0) => { const id = 'c' + n++; who[id] = u; (W.com[post] ||= []).unshift({ id, text, message: text, username: u, from: { id: u }, timestamp: new Date(Date.now() - age).toISOString(), created_time: new Date(Date.now() - age).toISOString() }); };
const say = (u, t) => { W.wrote.add(u); (W.chat[u] ||= []).push({ from: { id: u }, message: t, created_time: now(), id: 'u' }); };
const run = async (o = {}) => { W.log = []; await new Promise((r) => setTimeout(r, 3)); return runDm({ graph, guides: reels, store: { get: async (k) => W.seen.get(k), set: async (k, v) => W.seen.set(k, v) }, log() {}, sleep: async () => {}, pageId: PAGE, igId: IG, igName: 'techaasan.ai', since: 0, ...o }); };
const last = () => W.log.at(-1);

comment('m1', 'asha', '🔥'); await run();                                          // any comment, even an emoji
assert.equal(W.log.length, 1); assert(last()[2] && last()[1].includes('VoiceStudio') && !last()[1].includes('https'), 'a new person gets the question, not the link'); assert.equal(W.pub, 1);
await run(); assert.equal(W.log.length, 0, 'nobody is messaged twice');
say('asha', 'YES ✅'); await run(); assert(last()[1].includes('follow नहीं दिख रहा') && !last()[1].includes('https'), 'no follow, no link');
say('asha', 'NO ❌'); await run(); assert(!last()[1].includes('https'));
W.follow.add('asha'); say('asha', 'YES ✅'); await run({ guides: [reels[2]], all: reels }); assert(last()[1].includes('https://x.y/VoiceStudio'), 'follower gets the link of the reel under which the comment was');
say('asha', 'thanks'); await run(); assert.equal(W.log.length, 0, 'no more messages after the link');
comment('m2', 'asha', 'wow'); await run(); assert(last()[1].includes('https://x.y/OpenShorts') && !last()[2], 'a known follower gets it at once');
comment('f2', 'ravi', 'hi'); await run(); assert(last()[1].includes('https://x.y/OpenShorts'), 'Facebook: link in the first DM');
say('brand', 'collab?'); await run(); assert.equal(W.log.length, 0, "other DMs are the owner's");
comment('m2', 'techaasan.ai', 'ours'); comment('m2', 'spam', 'buy crypto https://a.b'); comment('m2', 'old', 'x', 8 * 864e5); await run(); assert.equal(W.log.length, 0, 'own, spam and old comments are skipped');
const pub = W.pub; W.fail = true; comment('m2', 'zoya', 'ok'); await run(); W.fail = false; await run(); assert.equal(W.log.length, 0, 'never a second try'); assert.equal(W.pub, pub, 'no public line when the DM failed');
for (let i = 0; i < 12; i++) comment('m2', 'u' + i, 'x'); const r = await run({ maxSend: 8 }); assert(r.more && W.log.length === 8); await run({ maxSend: 8 }); assert.equal(W.log.length, 4);
const pub2 = W.pub; W.noAccess = true; comment('m2', 'neha', 'hi'); const b = await run(); assert.equal(W.log.length, 0, 'no chat access: never ask a question whose answer we cannot read');
assert.equal(W.pub, pub2); assert(b.failed === 1 && !b.more); W.noAccess = false; await run(); assert.equal(last()[0], 'neha', 'answered as soon as access works');
comment('m2', 'x1', 'hello'); await run({ testCode: 'aasan5208' }); assert.equal(W.log.length, 0, 'test mode answers only the test word');
comment('f1', 'fb1', 'hello'); comment('m1', 'ig1', 'hello'); await run({ fbTestCode: 'aasan5208' }); assert.deepEqual(W.log.map((x) => x[0]).sort(), ['ig1', 'x1'], 'Instagram live, Facebook still in test');
assert(PUBLIC_OK.every((t) => t.includes('Message Requests')));
console.log('DM flow holds');
