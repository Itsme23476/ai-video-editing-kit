// engine.js: builds the sample's scenes from window.D_ (written by "sample.py build") and gives the renderer seek(t). motion.js, in front of it in the page, draws the things that move.
// The footage is a person talking to the camera ('face'), a screen recording with or without a small camera ('screen'), or both in turn.
// Every time below is in seconds of the finished sample. Camera frames are work/cam/00001.jpg onward, D.tf a second.
const D = window.D_, S = document.getElementById('stage'), F = D.face, C = D.cam; let NOW = 0, pending = [];      // F: the face in a talking-head frame. C: the camera box in a screen-recording frame. Either may be missing
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), lerp = (a, b, p) => a + (b - a) * p, prog = (t, t0, d) => clamp((t - t0) / d);
const easeO = p => 1 - Math.pow(1 - p, 4), back = p => { const q = p - 1; return 1 + q * q * (2.4 * q + 1.4); }, smooth = p => p < .5 ? 4 * p * p * p : 1 - Math.pow(2 - 2 * p, 3) / 2;
const pad = (n, k) => String(n).padStart(k, '0');
window.TOTAL = D.total; window.SFX = []; const snd = (t, k) => SFX.push({ t: +(+t).toFixed(3), k });
function setSrc(img, src) { if (img.getAttribute('src') !== src) { img.src = src; pending.push(img.decode().catch(() => {})); } }
const frame = () => pad(clamp(Math.floor(NOW * D.tf + 1e-6) + 1, 1, D.ncam), 5);
const camSrc = f => `work/cam/${f === undefined ? frame() : pad(f + 1, 5)}.jpg`, maskSrc = () => `work/amask/${frame()}.png`;
// what the footage is at this moment: 'face' (a person talking to the camera) or 'screen' (a screen recording). D.kinds = [[first frame, kind], ...]
// for a window that shows their screen: the frame of now, or the nearest one on which the footage really is a screen (a cut rarely falls exactly on a word). -1 = there is none
const screenFrame = () => { const f = clamp(Math.floor(NOW * D.tf + 1e-6), 0, D.ncam - 1); let best = -1; D.kinds.forEach(([a, k], i) => { if (k !== 'screen') return; const b = (D.kinds[i + 1] || [D.ncam])[0] - 1, g = clamp(f, a, b); if (best < 0 || Math.abs(g - f) < Math.abs(best - f)) best = g; }); return best; };
const kindNow = () => { const f = Math.floor(NOW * D.tf + 1e-6); let k = D.kinds[0][1]; for (const [f0, kk] of D.kinds) { if (f0 > f) break; k = kk; } return k; };
function el(tag, cls, parent, html) { const e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; (parent || S).append(e); return e; }
function place(e, x, y, w, h) { e.style.left = x + 'px'; e.style.top = y + 'px'; if (w != null) e.style.width = w + 'px'; if (h != null) e.style.height = h + 'px'; return e; }
const esc = s => String(s ?? '').replace(/[&<>]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));
const mark = s => esc(s).replace(/\[([^\]]+)\]/g, '<span class="kw">$1</span>');     // [word] = the keyword, in the channel's colour
const width = e => { const r = document.createRange(); r.selectNodeContents(e); return r.getBoundingClientRect().width; };
function fit(e, maxW, min = 22) { let s = parseFloat(getComputedStyle(e).fontSize); while (width(e) > maxW && s > min) { s -= 2; e.style.fontSize = s + 'px'; } return s; }

// the cut footage inside a box. A talking-head frame is cropped around the face (fw = the share of the box width the face takes, cy = where it sits: 0 top, 1 bottom);
// a screen-recording frame is cropped to its camera box, a little inside its edge. kind: fixed for the box, or left out to follow the footage
function live(parent, w, h, { fw = .3, cy = .42 } = {}, kind) {
  const i = el('img', 'live', parent), r0 = parseFloat(getComputedStyle(parent).borderTopLeftRadius) || 0; let last = '';
  return () => { const k = kind || kindNow(); setSrc(i, camSrc()); if (k === last) return; last = k;
    if (k === 'screen') { const sc = Math.max(w / (C.w * .9), h / (C.h * .9));
      i.style.transform = `translate(${w / 2 - (C.x + C.w / 2) * sc}px,${h / 2 - (C.y + C.h / 2) * sc}px) scale(${sc})`; parent.style.borderRadius = Math.min(w / 2, Math.max(r0, (C.r || 0) * sc)) + 'px'; }
    else { const sc = Math.max(w / 1920, h / 1080, (w * fw) / F.w);
      i.style.transform = `translate(${clamp(w / 2 - F.x * sc, w - 1920 * sc, 0)}px,${clamp(h * cy - F.y * sc, h - 1080 * sc, 0)}px) scale(${sc})`; parent.style.borderRadius = ''; } };
}
// a card or tile arriving: a little larger, settles, a ring fades around it
function pop(e, t, t0, from = 1.22) {
  const p = prog(t, t0, .3), ring = prog(t, t0 + .1, .45); e.style.opacity = clamp(p * 4); e.style.transform = `scale(${lerp(from, 1, easeO(p)).toFixed(4)})`;
  e.style.boxShadow = (ring > 0 && ring < 1 ? `0 0 0 ${(4 + 22 * ring).toFixed(1)}px color-mix(in srgb,var(--accent) ${Math.round(40 * (1 - ring))}%,transparent),` : '') + '0 24px 70px rgba(0,0,0,.35)';
}
// a headline: its words rise in one after the other
function title(r, up, txt, t0, cls = 'ttl') {
  if (!txt) return null; const h = el('div', cls, r), ws = [];
  String(txt).split(/(\[[^\]]+\])/).filter(Boolean).forEach(part => { const kw = part[0] === '[';
    (kw ? part.slice(1, -1) : part).split(/(\s+)/).filter(Boolean).forEach(w => { if (/^\s+$/.test(w)) h.append(' '); else ws.push(el('span', 'w' + (kw ? ' kw' : ''), h, esc(w))); }); });
  up(t => ws.forEach((w, i) => { const p = easeO(prog(t, t0 + i * .05, .38)); w.style.opacity = clamp(p * 1.5); w.style.transform = `translateY(${((1 - p) * 26).toFixed(1)}px)`; w.style.filter = p < .99 ? `blur(${((1 - p) * 6).toFixed(1)}px)` : 'none'; }));
  return h;
}
const mkCaps = (s, r, cls, maxW) => (s.caps || []).map(([tc, txt], i, arr) => { const c = el('div', cls, r, mark(txt)); fit(c, maxW, 48); snd(tc, 'pop'); return { c, tc, end: arr[i + 1] ? arr[i + 1][0] : 1e9 }; });
const showCaps = (caps, t) => caps.forEach(({ c, tc, end }) => { const on = t >= tc && t < end; c.style.display = on ? 'block' : 'none'; if (on) { c.style.opacity = clamp(prog(t, tc, .1) * 1.2); c.style.transform = `translateX(-50%) scale(${lerp(1.18, 1, easeO(prog(t, tc, .22))).toFixed(4)})`; } });
function mkTag(s, r, right) { if (!s.tag) return () => {}; const tag = el('div', 'tag', r, mark(s.tag[1])); if (right) { tag.style.left = 'auto'; tag.style.right = '64px'; } snd(s.tag[0], 'pop');
  return t => { const p = easeO(prog(t, s.tag[0], .35)); tag.style.opacity = clamp(p * 2); tag.style.transform = `translateX(${((1 - p) * (right ? 90 : -90)).toFixed(1)}px)`; }; }
const SC = [];
function scene(s, cls, pip, build) { const root = el('div', 'scene ' + cls), o = { from: s.from, to: s.to, root, ups: [], pip, z: 1, face: s.type === 'face', screen: s.type === 'screen' }; SC.push(o); if (s.from > 0) snd(s.from, 'swipe'); build(root, f => o.ups.push(f), o); }
// a smooth zoom toward a point: zoom z about the point (x, y) = scale z, then move by (1 - z) * (x, y)
function glide(zs, t, d = .5) { let z = 1, tx = 0, ty = 0; zs.forEach(([tz, zz, x, y]) => { const p = smooth(prog(t, tz, d)), z2 = Math.max(1, zz); z = lerp(z, z2, p); tx = lerp(tx, (1 - z2) * x, p); ty = lerp(ty, (1 - z2) * y, p); }); return [z, `translate(${tx.toFixed(2)}px,${ty.toFixed(2)}px) scale(${z.toFixed(4)})`]; }
const inOrder = zs => (zs || []).slice().sort((a, b) => a[0] - b[0]);
// a board in the channel's colours: it settles in and keeps drifting, the speaker stays in the bubble
function board(s, build) {
  scene(s, 'board', true, (r, up) => { const g = el('div', 'grp', r);
    up(t => { g.style.transform = `scale(${(lerp(1.05, 1, easeO(prog(t, s.from, .35))) * (1 + .025 * prog(t, s.from, s.to - s.from))).toFixed(4)})`; });
    title(g, up, s.title, s.from + .05); build(g, up); });
}
function counter(e, up, val, t0, pre = '', suf = '', d = .8) {
  if (typeof val !== 'number') { e.innerHTML = `<i>${esc(pre)}</i>${esc(val)}<i>${esc(suf)}</i>`; return; }
  const dec = Number.isInteger(val) ? 0 : 1;
  up(t => { e.innerHTML = `<i>${esc(pre)}</i>${(val * easeO(prog(t, t0, d))).toLocaleString('en-US', { minimumFractionDigits: dec, maximumFractionDigits: dec })}<i>${esc(suf)}</i>`; });
}

const TYPES = {
  // the speaker full screen: punch-in zooms, captions landing on words, a tag, one big word behind the head
  face(s) { scene(s, 'full', false, (r, up, me) => {
    const box = el('div', 'fshot', r), im = el('img', '', box), zs = inOrder(s.zoom); zs.forEach(z => snd(z[0], 'pop'));
    box.style.transformOrigin = `${F.x}px ${F.y}px`; let big = null, cv = null, g = null; const camI = new Image(), mI = new Image();
    // things with back=True fly behind the head. With no person mask they fade out around it instead
    const backs = (s.things || []).filter(d => d.back), tb0 = Math.min(s.big ? s.big[0] : 1e9, ...backs.map(d => d.on)), backL = backs.length ? el('div', 'backl', box) : null, front = el('div', 'frontl', r);
    if (backL && !s.mask) backL.style.maskImage = backL.style.webkitMaskImage = `radial-gradient(${F.w * .95}px ${F.w * 1.150}px at ${F.x}px ${F.y}px,transparent 82%,#000 100%),radial-gradient(${F.w * 1.9}px ${F.w * 1.5}px at ${F.x}px ${F.y + F.w * 2.2}px,transparent 82%,#000 100%)`, backL.style.maskComposite = 'intersect', backL.style.webkitMaskComposite = 'source-in';      // the head, and the shoulders under it
    if (s.big) { const [tb, word] = s.big, parts = String(word).split('|'), holder = el('div', 'bigw' + (s.mask ? '' : ' front'), s.mask ? box : r); snd(tb, 'pop');
      const cnt = parts.length === 2 && /^[\d,|]+$/.test(word) ? +word.replace(/\D/g, '') : 0;                      // '10,|000': digits count up around the head
      if (parts.length === 2) {                                 // 'EX|ACT': the head sits in the gap
        const gap = F.w * 1.5, L = el('span', '', holder, esc(parts[0])), R = el('span', '', holder, esc(parts[1])); let size = 400;
        const zm = s.mask ? 1.04 * Math.max(1, ...zs.map(z => z[1])) : 1;           // the word zooms with the picture when it sits behind the head
        const ok = () => width(L) <= (F.x - gap / 2) / zm - 70 && width(R) <= (1920 - F.x - gap / 2) / zm - 70;
        do { size -= 6; L.style.fontSize = R.style.fontSize = size + 'px'; } while (!ok() && size > 90);
        const top = clamp(F.y - 10, 300, 640) - size / 2; L.style.right = (1920 - F.x + gap / 2) + 'px'; R.style.left = (F.x + gap / 2) + 'px'; L.style.top = R.style.top = top + 'px';
        if (cnt) up(t => { const q = Math.round(cnt * easeO(prog(t, tb, .9))).toLocaleString('en-US'), k = parts[1].length; L.textContent = q.slice(0, -k); R.textContent = q.slice(-k); });
      } else { const sp = el('span', '', holder, esc(word)); sp.style.fontSize = (s.mask ? 420 : 250) + 'px'; const size = fit(sp, 1740, 90);
        sp.style.left = (960 - width(sp) / 2) + 'px'; sp.style.top = ((s.mask ? clamp(F.y - F.w * .2, 280, 560) : 850) - size / 2) + 'px'; }
      big = t => { const p = easeO(prog(t, tb, .4)); holder.style.opacity = clamp(prog(t, tb, .25)); holder.style.transform = `translateY(${((1 - p) * 150).toFixed(1)}px) scale(${lerp(.95, 1, p).toFixed(4)})`; };
    }
    if (s.mask && tb0 < 1e9) { cv = el('canvas', '', box); cv.width = 1920; cv.height = 1080; g = cv.getContext('2d'); }
    me.things = stageThings(s, up, front, backL);
    const caps = mkCaps(s, r, 'cap', 1700), tag = mkTag(s, r);
    const zoomAt = t => { let z = 1; zs.forEach(([tz, zz]) => { z = lerp(z, Math.max(1, zz), easeO(prog(t, tz, .14))); }); return z * (1 + .03 * prog(t, s.from, s.to - s.from)); }; me.zoomNow = zoomAt;
    up(t => { setSrc(im, camSrc()); box.style.transform = `scale(${zoomAt(t).toFixed(4)})`;
      if (big) big(t);
      if (cv) cv.style.display = t >= tb0 - .1 ? 'block' : 'none';
      if (cv && t >= tb0 - .1) { setSrc(camI, camSrc()); setSrc(mI, maskSrc());                 // the person again, on top of the word
        pending.push(Promise.all([camI.decode().catch(() => {}), mI.decode().catch(() => {})]).then(() => { g.globalCompositeOperation = 'source-over'; g.clearRect(0, 0, 1920, 1080);
          g.drawImage(mI, 0, 0, 1920, 1080); g.globalCompositeOperation = 'source-in'; g.drawImage(camI, 0, 0, 1920, 1080); })); }
      showCaps(caps, t); tag(t);
    }); }); },
  // a screen recording as it is, screen and camera: a smooth zoom toward a point of the screen, captions on a plate that never sits on the camera box (D.spot), a tag.
  // The camera stays where it is while the screen zooms under it: a still copy of its box lies on top, and in the zoomed picture the box is painted over with the screen next to it
  screen(s) { scene(s, 'full', false, (r, up, me) => {
    const box = el('div', 'fshot', r), im = el('img', '', box), zs = inOrder(s.zoom), P = D.spot; box.style.transformOrigin = '0 0'; zs.forEach(z => snd(z[0], 'swipe'));
    const caps = mkCaps(s, r, 'cap plate', P.w - 90), tag = mkTag(s, r, P.tag === 'right'); caps.forEach(({ c }) => { c.style.left = P.cx + 'px'; c.style.top = P.top + 'px'; });
    let still = () => {};
    if (C && zs.some(z => z[1] > 1)) { const m = 8, x = Math.max(0, C.x - m), y = Math.max(0, C.y - m), w = Math.min(1920, C.x + C.w + m) - x, h = Math.min(1080, C.y + C.h + m) - y;
      const hole = place(el('div', 'patch', box), x, y, w, h), cv = place(el('canvas', '', hole), -.2 * w, -.2 * h, 1.4 * w, 1.4 * h), g = cv.getContext('2d'), sx = C.x + C.w / 2 < 960 ? Math.min(1912, x + w + 4) : Math.max(0, x - 12); cv.width = 8; cv.height = h;      // 8 px of screen beside the box, stretched over it and blurred
      const top = place(el('div', 'camfix', r), x, y, w, h), ti = el('img', '', top); ti.style.transform = `translate(${-x}px,${-y}px)`; if (C.r) top.style.borderRadius = hole.style.borderRadius = (C.r + m) + 'px';
      still = () => { setSrc(ti, camSrc()); pending.push(im.decode().catch(() => {}).then(() => g.drawImage(im, sx, y, 8, h, 0, 0, 8, h))); }; }
    me.things = stageThings(s, up, el('div', 'frontl', r), null);
    up(t => { setSrc(im, camSrc()); still(); box.style.transform = glide(zs, t)[1]; showCaps(caps, t); tag(t);
    }); }); },
  // a board where things happen: they land on their words, fly, go into each other, get cabled together, open, turn red. The camera may glide in on them
  motion(s) { scene(s, 'board mo', true, (r, up, me) => { const dots = el('div', 'dots', r), g = el('div', 'grp', r), zs = inOrder(s.zoom); g.style.transformOrigin = '0 0'; zs.forEach(z => snd(z[0], 'swipe'));
    up(t => { const [z, tf] = glide(zs, t, .6); me.z = z; g.style.transform = tf; dots.style.backgroundPosition = `${(-t * 9).toFixed(1)}px ${(-t * 14).toFixed(1)}px`; dots.style.transform = `scale(${(1 + (z - 1) * .4).toFixed(4)})`; });
    title(g, up, s.title, s.from + .05); me.things = stageThings(s, up, g, null); }); },
  // the speaker in a window on one side, a headline and up to four points (or one number) on the other. From a screen recording the window is the camera box, at most 1.8 times its size
  split(s) { scene(s, 'board', false, (r, up) => { const left = s.side !== 'right', g = el('div', 'grp', r), cx = left ? 960 : 90, cw = 870, scr = s.kind === 'screen';
    const k = scr ? Math.min(1.8, 800 / (C.w * .9), 860 / (C.h * .9)) : 1, ww = scr ? C.w * .9 * k : 800, wh = scr ? C.h * .9 * k : 860;
    const win = place(el('div', 'win', g), (left ? 80 : 1040) + (800 - ww) / 2, 110 + (860 - wh) / 2, ww, wh), lv = live(win, ww, wh, { fw: .36, cy: .4 }, s.kind);
    up(t => { lv(); win.style.transform = `translateX(${((1 - easeO(prog(t, s.from, .4))) * (left ? -70 : 70)).toFixed(1)}px) scale(${(1 + .02 * prog(t, s.from, s.to - s.from)).toFixed(4)})`; });
    const ttl = title(g, up, s.title, s.from + .05, 'ttl side'); let y = 190; if (ttl) { place(ttl, cx, 120, cw); y = 120 + ttl.offsetHeight + 60; }
    if (scr) { const n = (s.items || []).length, bh = y - 120 + (n ? n * 168 - 24 : 420), dy = Math.max(0, 540 - bh / 2 - 120); y += dy; if (ttl) ttl.style.top = (120 + dy) + 'px'; }      // beside the smaller window the list sits at mid-height
    const items = (s.items || []).map(([ti, txt], i) => { const row = place(el('div', 'row', g, `<b>${i + 1}</b><span>${mark(txt)}</span>`), cx, y + i * 168, cw); fit(row.querySelector('span'), cw - 180, 26); snd(ti, 'pop'); return [row, ti]; });
    up(t => items.forEach(([row, ti], i) => { const p = easeO(prog(t, ti, .32)); row.style.opacity = clamp(p * 2); row.style.transform = `translateX(${((1 - p) * 90).toFixed(1)}px)`; row.classList.toggle('on', t >= ti && (!items[i + 1] || t < items[i + 1][1])); }));
    if (s.number) { const [tn, val, pre, suf] = s.number, v = place(el('div', 'num side', g), cx, y + 10, cw); counter(v, up, val, tn, pre, suf); snd(tn, 'pop'); v.innerHTML = `<i>${esc(pre || '')}</i>${typeof val === 'number' ? val.toLocaleString('en-US') : esc(val)}<i>${esc(suf || '')}</i>`; fit(v, cw, 90);
      const lb = s.label ? place(el('div', 'lbl side', g, mark(s.label)), cx, y + 30 + parseFloat(getComputedStyle(v).fontSize), cw) : null;
      up(t => { const p = prog(t, tn, .3); v.style.opacity = clamp(p * 3); v.style.transform = `scale(${(p <= 0 ? .7 : back(p)).toFixed(4)})`; if (lb) lb.style.opacity = clamp(prog(t, tn + .15, .3)); }); }
  }); },
  // two to four cards in a row, each arriving on its word. A card: [word, 'BIG', 'small', flag] with flag 'hot', 'good' or 'bad'
  cards(s) { board(s, (g, up) => { const n = s.cards.length, gap = 48, w = Math.min(640, (1720 - (n - 1) * gap) / n), h = 380, x0 = 960 - (n * w + (n - 1) * gap) / 2, y = s.title ? 286 : 250;
    s.cards.forEach(([tc, bigT, small, flag], i) => { const c = place(el('div', 'card ' + (flag || ''), g, `<b>${mark(bigT)}</b>${small ? `<small>${mark(small)}</small>` : ''}`), x0 + i * (w + gap), y, w, h), b = c.querySelector('b'); fit(b, w - 64, 36); snd(tc, 'pop'); const slot = place(el('div', 'slot', g), x0 + i * (w + gap), y, w, h);
      const bd = flag === 'good' || flag === 'bad' ? el('div', 'badge ' + (flag === 'good' ? 'ok' : 'no'), c, flag === 'good' ? '&#10003;' : '&#10005;') : null, st = flag === 'bad' ? el('div', 'strike', b) : null;
      up(t => { pop(c, t, tc); slot.style.opacity = t < tc ? clamp(prog(t, s.from + .1 + i * .08, .3)) : 0; if (bd) { const q = prog(t, tc + .18, .3); bd.style.transform = `scale(${(q <= 0 ? 0 : back(q)).toFixed(4)})`; } if (st) st.style.transform = `scaleX(${easeO(prog(t, tc + .3, .3)).toFixed(4)})`; }); }); }); },
  // one giant number that counts up on its word: [word, 600, '$', 'K'], a label under it, a pill that arrives later
  number(s) { board(s, (g, up) => { const [tn, val, pre, suf] = s.number, v = el('div', 'num', g); snd(tn, 'pop');
    v.innerHTML = `<i>${esc(pre || '')}</i>${typeof val === 'number' ? val.toLocaleString('en-US') : esc(val)}<i>${esc(suf || '')}</i>`; fit(v, 1560, 120); counter(v, up, val, tn, pre, suf);
    const lb = s.label ? el('div', 'lbl', g, mark(s.label)) : null, sb = s.sub ? el('div', 'sub', g, mark(s.sub[1])) : null; if (sb) { fit(sb, 1100, 26); snd(s.sub[0], 'pop'); }
    up(t => { const p = prog(t, tn, .3); v.style.opacity = clamp(p * 3); v.style.transform = `scale(${(p <= 0 ? .7 : back(p)).toFixed(4)})`; if (lb) { const q = easeO(prog(t, s.from + .25, .35)); lb.style.opacity = q; lb.style.transform = `translateY(${((1 - q) * 24).toFixed(1)}px)`; }
      if (sb) { const q = prog(t, s.sub[0], .3); sb.style.opacity = clamp(q * 3); sb.style.transform = `translateX(-50%) scale(${(q <= 0 ? .7 : back(q)).toFixed(4)})`; } }); }); },
  // two to four bars growing on their words: [word, 'label', value, 'text shown']
  bars(s) { board(s, (g, up) => { const n = s.bars.length, bw = n <= 2 ? 330 : n === 3 ? 280 : 230, gap = 120, W0 = n * bw + (n - 1) * gap, x0 = 820 - W0 / 2, base = 850, maxH = 420, mx = Math.max(...s.bars.map(b => +b[2] || 0)) || 1;
    place(el('div', 'base', g), x0 - 60, base, W0 + 120);
    s.bars.forEach(([tb, label, val, shown], i) => { const hgt = Math.max(40, maxH * val / mx), x = x0 + i * (bw + gap), bar = place(el('div', 'bar' + (val === mx ? ' hot' : ''), g), x, base - hgt, bw, hgt);
      place(el('div', 'ghost', g), x, base - hgt, bw, hgt); const vl = place(el('div', 'bval', g, esc(shown ?? '')), x - 80, base - hgt - 96, bw + 160), lb = place(el('div', 'blab', g, mark(label)), x - 60, base + 24, bw + 120); snd(tb, 'pop');
      up(t => { const p = easeO(prog(t, tb, .6)); bar.style.opacity = p > 0 ? 1 : 0; bar.style.transform = `scaleY(${p.toFixed(4)})`; vl.style.opacity = lb.style.opacity = clamp(prog(t, tb, .2)); vl.style.transform = `translateY(${((1 - p) * hgt).toFixed(1)}px)`;
        if (shown == null) vl.textContent = Math.round(val * p).toLocaleString('en-US'); }); }); }); },
  // three to five numbered steps on a line, each lighting up on its word: [word, 'label']
  steps(s) { board(s, (g, up) => { const n = s.steps.length, x0 = 270, x1 = 1650, y = 500, dx = n > 1 ? (x1 - x0) / (n - 1) : 0, line = place(el('div', 'sline', g), x0, y - 3, x1 - x0, 6), fill = el('i', '', line);
    s.steps.forEach(([ts, label], i) => { const x = n > 1 ? x0 + i * dx : 960, nd = place(el('div', 'node', g, String(i + 1)), x - 105, y - 105, 210, 210), lb = place(el('div', 'nlab', g, mark(label)), x - 190, y + 128, 380); snd(ts, 'pop');
      up(t => { const p = prog(t, ts, .3); nd.classList.toggle('on', t >= ts); nd.style.transform = `scale(${(p <= 0 || p >= 1 ? 1 : lerp(1.3, 1, easeO(p))).toFixed(4)})`; lb.style.opacity = lerp(.4, 1, clamp(p * 3)); }); });
    up(t => { let f = 0; s.steps.forEach(([ts], i) => { if (i) f = Math.max(f, (i - 1 + easeO(prog(t, ts - .3, .3))) / (n - 1) * (t >= ts - .3 ? 1 : 0)); }); fill.style.width = (f * 100).toFixed(2) + '%'; }); }); },
};
D.scenes.forEach(s => TYPES[s.type](s));
const pip = el('div', '', S); pip.id = 'pip'; const pipLive = live(pip, 336, 336, { fw: .56, cy: .5 });
window.seek = async t => { NOW = t; pending = []; let showPip = false;
  for (const s of SC) { const on = t >= s.from && t < s.to; s.root.style.display = on ? 'block' : 'none'; if (on) { s.ups.forEach(f => f(t)); showPip = s.pip; } }
  if (showPip && !(kindNow() === 'screen' ? C : F)) showPip = false;                               // a screen recording without a camera: no bubble
  pip.style.display = showPip ? 'block' : 'none'; if (showPip) pipLive();
  await Promise.race([Promise.all(pending), new Promise(r => setTimeout(r, 3000))]); };
window.ready = Promise.resolve().then(() => seek(0)).then(() => ({}));
