// Tech आसान: any comment on a reel -> follow check -> follower gets the tool link + steps; everyone else: "follow किया?" YES / NO.
// YES -> check again -> link, or "follow first". NO -> "follow first". Same flow as the Rahul Blogs guide bot (2026-12-19).
// Meta rules: one private reply per comment within 7 days; other messages only within 24 h of the person's own message.
// Instagram shows the follow only for people who have written to us before (else error 230), so new people get the question.
// Facebook has no follow check, and Messenger allows only the one private reply, so there the link is in that first DM.
// PRIVACY: names, user ids and message texts are never stored or logged; only comment ids are stored.
const HOUR = 3600e3, DAY = 24 * HOUR;
const MARK = '⚡'; // starts every bot message, so messages typed by the owner can be told apart
const NO = /^\s*(no+|nope|nahi+n?|नहीं|नही|ना)(?![\p{L}\p{M}])/iu;
const SPAM = /(https?:\/\/|www\.|t\.me|crypto|bitcoin|porn)/i;

export const texts = (me) => ({
  ask: (g) => `${MARK} Thank you! ❤️ ${g.tool} की पूरी guide तैयार है।\n\nक्या तुमने ${me} को follow कर लिया? 👇`,
  notYet: () => `${MARK} अभी follow नहीं दिख रहा। पहले ${me} को follow करो, फिर YES दबाओ, मैं तुरंत पूरी guide भेज दूँगा।`,
  guide: (g) => `${MARK} ${g.dm}\n\nDaily ऐसे ही free AI tools मिलेंगे। ❤️`,
  fb: (g) => `${MARK} ${g.dm}\n\nDaily ऐसे ही free AI tools के लिए Page "Tech आसान" को follow कर लो। ❤️`,
});
// public line under the comment, only after the DM really went out; they take turns so it never looks copy-pasted
export const PUBLIC_OK = [
  'DM कर दिया! 📩 Inbox में न दिखे तो Message Requests खोलो ❤️',
  'Thank you! ❤️ Message भेज दिया है, Message Requests भी देखो 📩',
  'Done ✅ DM देखो, Message Requests भी check कर लेना 📩',
  'भेज दिया! 🚀 Inbox या Message Requests में मिलेगा',
  'Thanks for commenting! 🙌 DM और Message Requests check करो 📩',
];
// Error number only: Meta's error texts can contain user ids
const err = (r) => `HTTP ${r.status} code ${r.body?.error?.code ?? '-'}/${r.body?.error?.error_subcode ?? '-'}`;

/** graph(path, params, method) -> {ok,status,body}; store.get(id)/set(id, value) keeps comment ids.
 *  fbTestCode: the same for Facebook alone, so one side can stay in test.
 *  testCode: answer only chats/comments that contain it. maxSend / maxPages keep a run inside free limits. */
export async function runDm({ graph, guides, all = guides, store, log, sleep, pageId, igId, igName, since, testCode = '', fbTestCode = testCode, dry = false,
  maxSend = 40, maxPages = 10, chats = 50 }) {
  const latest = all[all.length - 1];
  if (!latest) { log('no reels yet'); return { sent: 0, failed: 0, more: false }; }
  const T = texts(`@${igName}`), code = testCode.toLowerCase(), name = String(igName || '').toLowerCase();
  const coded = (t, c = code) => !c || String(t || '').toLowerCase().includes(c.toLowerCase());
  // newest reel first, so a tool shown twice gives the latest link
  const byText = (t) => [...all].reverse().find((g) => g.tool && String(t || '').toLowerCase().includes(g.tool.toLowerCase()));
  let sent = 0, failed = 0, turn = Math.floor(Math.random() * PUBLIC_OK.length);
  const stop = () => sent >= maxSend || failed >= 5;

  const send = async (ch, recipient, message) => {
    if (dry) { sent++; return true; }
    // Instagram too goes through the PAGE id: <IG id>/messages refuses with 200/2534066 (tested 2026-12-19)
    const r = await graph(`${pageId}/messages`, { recipient, message, ...(ch.fb ? { messaging_type: 'RESPONSE' } : {}) }, 'POST');
    if (!r.ok) { failed++; log(`${ch.name} message failed: ${err(r)}`); return false; }
    sent++; await sleep(1000); return true;
  };
  const channels = [
    { name: 'ig', fb: false, id: igId, post: 'ig_media_id', fields: 'id,text,username,timestamp,from{id}', replyPath: 'replies' },
    { name: 'fb', fb: true, id: pageId, post: 'fb_post_id', fields: 'id,message,from{id},created_time', replyPath: 'comments' },
  ].filter((c) => c.id);
  const mine = (ch, m) => m.from?.id === ch.id || (!ch.fb && !!name && m.from?.username?.toLowerCase() === name);
  const yesNo = [{ content_type: 'text', title: 'YES ✅', payload: 'YES' }, { content_type: 'text', title: 'NO ❌', payload: 'NO' }];
  const follows = async (id) => (id ? graph(id, { fields: 'is_user_follow_business' }, 'GET') : { ok: false, status: 0 });

  for (const ch of channels) {
    // 1) comments on the reels -> one private reply + one public line
    let blocked = false;
    for (const g of guides) {
      if (blocked) break;
      if (!g[ch.post]) continue;
      let after = null;
      for (let page = 0; page < maxPages && !stop(); page++) {
        const r = await graph(`${g[ch.post]}/comments`, { fields: ch.fields, limit: '50',
          ...(ch.fb ? { filter: 'stream', order: 'reverse_chronological' } : {}), ...(after ? { after } : {}) }, 'GET');
        if (!r.ok) { log(`${ch.name} comments failed: ${err(r)}`); break; }
        let fresh = 0;
        for (const c of r.body.data || []) {
          if (stop()) break;
          const own = ch.fb ? c.from?.id === ch.id : c.username?.toLowerCase() === name;
          if (own || !coded(c.text || c.message, ch.fb ? fbTestCode : code) || await store.get(c.id)) continue;
          fresh++;
          const age = Date.now() - Date.parse(c.timestamp || c.created_time);
          if (age > 6.8 * DAY || SPAM.test(c.text || c.message || '')) { await store.set(c.id, 'skip'); continue; }
          // Error 200 = Meta hides this person's chat from our app (app outside the Page's business portfolio, 2026-12-20).
          // Their YES would never reach us, so ask nothing and leave the comment unmarked: it is answered once access works.
          const f = ch.fb ? null : await follows(c.from?.id);
          if (f && !f.ok && f.body?.error?.code === 200) { blocked = true; break; }
          // marked before sending: a crash must never lead to a second message
          await store.set(c.id, 'tried');
          const known = f?.body?.is_user_follow_business === true;
          const ok = await send(ch, { comment_id: c.id }, ch.fb ? { text: T.fb(g) } : known ? { text: T.guide(g) } : { text: T.ask(g), quick_replies: yesNo });
          await store.set(c.id, ok ? 'sent' : 'failed');
          if (ok && !dry) {
            const p = await graph(`${c.id}/${ch.replyPath}`, { message: PUBLIC_OK[turn++ % PUBLIC_OK.length] }, 'POST');
            if (!p.ok) log(`${ch.name} public reply failed: ${err(p)}`);
          }
        }
        if (blocked) break;
        after = r.body.paging?.next ? r.body.paging.cursors?.after : null;
        if (!after || !fresh) break; // newest first: a page without anything new means the rest is done
      }
    }
    if (blocked) { failed++; log(`${ch.name} BLOCKED: the app cannot read this person's chat (error 200), nothing sent`); }
    // 2) messages: follow check -> link. Instagram only: Messenger chats are the owner's to answer (see the top)
    if (ch.fb) continue;
    const conv = await graph(`${pageId}/conversations`, { platform: 'instagram', limit: String(chats),
      fields: 'updated_time,messages.limit(20){id,created_time,from,message}' }, 'GET');
    if (!conv.ok) { log(`${ch.name} conversations failed: ${err(conv)}`); continue; }
    for (const cv of conv.body.data || []) {
      if (stop()) break;
      const msgs = (cv.messages?.data || []).slice().sort((a, b) => Date.parse(b.created_time) - Date.parse(a.created_time));
      const last = msgs[0];
      if (!last || mine(ch, last)) continue; // nothing new from the person
      const t = Date.parse(last.created_time);
      const ours = msgs.filter((m) => mine(ch, m)), bot = ours.filter((m) => (m.message || '').startsWith(MARK));
      if (!bot.length) continue; // the bot only goes on with chats it began from a comment; all other DMs are the owner's
      if ((!code && t < since) || Date.now() - t > 23 * HOUR) continue;
      // the owner is chatting with this person himself -> stay out of it
      if (!code && ours.some((m) => m.message && !m.message.startsWith(MARK) && Date.now() - Date.parse(m.created_time) < 3 * DAY)) continue;
      const lastBot = bot[0]?.message;
      const guide = bot.map((m) => byText(m.message)).find(Boolean) || latest;
      if (lastBot?.includes(guide.link)) continue; // just got this link (a newer comment asks again, so then it is sent again)
      const to = { id: last.from.id };
      if (NO.test(last.message || '')) { await send(ch, to, { text: T.notYet(), quick_replies: yesNo }); continue; }
      const u = await follows(to.id);
      if (!u.ok) { failed++; log(`ig follow check failed: ${err(u)}`); continue; }
      if (u.body.is_user_follow_business !== true) {
        await send(ch, to, { text: T.notYet(), quick_replies: yesNo });
        continue;
      }
      await send(ch, to, { text: T.guide(guide) });
    }
  }
  return { sent, failed, more: sent >= maxSend };
}
