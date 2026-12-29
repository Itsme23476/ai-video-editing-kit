// motion.js: the things that move. A 'motion', 'face' or 'screen' scene may hold  things  (a folder, a page, an icon tile, a window, words, a number, a swarm, a lens)
// and  moves  (what happens to them on a later word: fly somewhere, go into another thing, get cabled to it, open, turn red, get a tick).
// Everything is drawn here with code and is a pure function of the time t, so every frame renders the same. No picture files, no logos.
const rnd = (i, k = 0) => { const x = Math.sin(i * 127.1 + k * 311.7 + 17.3) * 43758.5453; return x - Math.floor(x); };
const spr = s => s <= 0 ? 0 : 1 - Math.exp(-9 * s) * Math.cos(15 * s);                                    // a spring: overshoots a little, settles in half a second
const slide = s => s <= 0 ? 0 : 1 - Math.exp(-11 * s) * Math.cos(8 * s);                                 // for long ways: the same feel, hardly past the mark, so nothing slides behind its neighbour
const easeI = p => p * p * p;
const DUR = { to: .55, into: .5, out: .35, link: .45, flip: .4 };
const ICONS = {
  robot: '<rect x="4" y="8" width="16" height="12" rx="3.4"/><path d="M12 8V5M9 13.2v1.6M15 13.2v1.6M2 12.6v3.4M22 12.6v3.4M10 17.4h4"/><circle cx="12" cy="3.8" r="1.2"/>',
  question: '<path d="M8.4 9.2a3.7 3.7 0 1 1 5.6 3.2c-1.3.8-2 1.5-2 3"/><path d="M12 19v.1"/>', warning: '<path d="M12 4 2.8 19.6h18.4zM12 10v4.4M12 17.2v.1"/>',
  bug: '<rect x="7.6" y="8" width="8.8" height="11.4" rx="4.4"/><path d="M12 12v7M9 8a3 3 0 0 1 6 0M7.6 12H4M7.6 16H4.4M16.4 12H20M16.4 16h3.2M8.6 5.6 7 4M15.4 5.6 17 4"/>',
  code: '<path d="m8.4 7-5 5 5 5M15.6 7l5 5-5 5M13.4 4.8l-2.8 14.4"/>', terminal: '<rect x="2.8" y="4.4" width="18.4" height="15.2" rx="2.6"/><path d="m6.8 9 3 3-3 3M12.4 15h4.4"/>',
  globe: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3.8 6 3.8 9s-.8 6-3.8 9c-3-3-3.8-6-3.8-9s.8-6 3.8-9"/>', video: '<rect x="2.8" y="5.4" width="18.4" height="13.2" rx="2.8"/><path d="m10 9.2 5 2.8-5 2.8z"/>',
  image: '<rect x="3" y="4.4" width="18" height="15.2" rx="2.6"/><circle cx="8.6" cy="9.6" r="1.7"/><path d="m3.6 17 5-4.4 3.6 3 3.6-4 4.8 5"/>', search: '<circle cx="10.6" cy="10.6" r="6.6"/><path d="m15.6 15.6 5 5"/>',
  play: '<path d="M7.4 4.8v14.4L19 12z"/>', check: '<path d="m4.6 12.6 5 5L19.6 7"/>', cross: '<path d="M6 6l12 12M18 6 6 18"/>', plus: '<path d="M12 5v14M5 12h14"/>', bolt: '<path d="M13 2.8 4.8 13.6h6L10 21.2l8.4-11h-6z"/>',
  star: '<path d="m12 3 2.8 5.8 6.2.9-4.5 4.4 1 6.3L12 17.4l-5.5 3 1-6.3L3 9.7l6.2-.9z"/>', heart: '<path d="M12 20.4S3.4 15.4 3.4 9.4A4.5 4.5 0 0 1 12 7.4a4.5 4.5 0 0 1 8.6 2c0 6-8.6 11-8.6 11z"/>',
  user: '<circle cx="12" cy="8" r="4.2"/><path d="M4 20.6c.6-4.2 3.8-6.4 8-6.4s7.400 2.200 8 6.400"/>', users: '<circle cx="9" cy="8.400" r="3.600"/><path d="M2.400 19.600c.5-3.600 3-5.600 6.600-5.600s6.100 2 6.600 5.600M15.400 5.200a3.600 3.600 0 0 1 0 6.500M17.800 14.600c2.100.7 3.400 2.400 3.800 5"/>',
  lock: '<rect x="4.800" y="10.400" width="14.400" height="10" rx="2.600"/><path d="M8 10.400V7.600a4 4 0 0 1 8 0v2.800M12 14.400v2.200"/>', key: '<circle cx="8" cy="15.600" r="4.200"/><path d="m11 12.600 8.600-8.600M16 7.600l3 3"/>', shield: '<path d="M12 3 4.400 5.800v5.600c0 4.800 3.200 7.800 7.600 9.600 4.400-1.800 7.600-4.800 7.600-9.600V5.800z"/>',
  eye: '<path d="M2.400 12S6 5.600 12 5.600 21.600 12 21.600 12 18 18.400 12 18.400 2.400 12 2.400 12z"/><circle cx="12" cy="12" r="2.800"/>', brain: '<path d="M12 5.200a3 3 0 0 0-5.600-.8A3.400 3.400 0 0 0 4 9.600a3.600 3.600 0 0 0 .4 5.400 3.400 3.400 0 0 0 4.200 4.200A2.600 2.600 0 0 0 12 18zM12 5.200a3 3 0 0 1 5.600-.8A3.400 3.400 0 0 1 20 9.600a3.600 3.600 0 0 1-.4 5.400 3.400 3.400 0 0 1-4.200 4.200A2.600 2.600 0 0 1 12 18z"/>',
  money: '<path d="M12 3v18M16.600 7.400C16 5.800 14.200 5 12 5c-2.600 0-4.600 1.200-4.600 3.300 0 4.800 9.600 2.400 9.600 7.200 0 2.200-2.200 3.500-5 3.500-2.600 0-4.600-1-5.200-3"/>', chart: '<path d="M4 20V4M4 20h16.600M8.400 16v-4M12.800 16V8M17.200 16v-6"/>', growth: '<path d="m3.400 17 6-6 4 4 7.200-8M15.400 7h5.200v5.200"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 6.800V12l3.600 2.200"/>', calendar: '<rect x="3.600" y="5" width="16.800" height="15.400" rx="2.600"/><path d="M3.600 10h16.800M8 3v4M16 3v4"/>', mail: '<rect x="2.800" y="5" width="18.400" height="14" rx="2.600"/><path d="m3.600 7 8.400 6.400L20.400 7"/>',
  chat: '<path d="M4 5h16a1.400 1.400 0 0 1 1.400 1.400v9a1.400 1.400 0 0 1-1.400 1.400h-8.400L7 20.600v-3.800H4a1.400 1.400 0 0 1-1.400-1.400v-9A1.400 1.400 0 0 1 4 5z"/>', phone: '<rect x="6.800" y="2.600" width="10.400" height="18.800" rx="2.600"/><path d="M10.800 18.400h2.400"/>', house: '<path d="m3 11.400 9-7.800 9 7.800M5.400 9.800v10.600h13.200V9.800M10 20.400v-5.600h4v5.600"/>',
  book: '<path d="M12 6.400C10 5 7 4.600 3.400 4.800v13.600c3.600-.2 6.600.2 8.600 1.600 2-1.400 5-1.800 8.600-1.600V4.800C17 4.600 14 5 12 6.400zM12 6.400V20"/>', gear: '<circle cx="12" cy="12" r="3"/><path d="M12 2.800v3M12 18.200v3M2.800 12h3M18.200 12h3M5.500 5.500l2.100 2.100M16.400 16.400l2.100 2.100M18.500 5.500l-2.100 2.100M7.600 16.400l-2.100 2.100"/>',
  cart: '<path d="M2.800 4h2.800l2.600 11h10l2.400-8H6.400"/><circle cx="9.400" cy="19" r="1.500"/><circle cx="16.800" cy="19" r="1.500"/>', box: '<path d="M12 3 3.600 7.200v9.600L12 21l8.400-4.200V7.200zM3.600 7.200 12 11.400l8.400-4.200M12 11.400V21"/>', gift: '<rect x="3.600" y="9" width="16.800" height="11.600" rx="1.800"/><path d="M12 9v11.600M3.600 13.400h16.800M12 9C8 9 6.600 7.600 6.600 6S9.800 3.400 12 9c2.200-5.600 5.400-4.600 5.400-3S16 9 12 9"/>',
  target: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.200"/>', flag: '<path d="M5.400 21V3.800M5.400 4.600h12.800l-2.600 4.200 2.600 4.200H5.400"/>', pen: '<path d="m4 20 1-4.600L16.200 4.200a2 2 0 0 1 2.800 0l.8.800a2 2 0 0 1 0 2.800L8.600 19zM14 6.400l3.600 3.600"/>',
  camera: '<path d="M3 8.400A1.600 1.600 0 0 1 4.600 6.800h3L9.200 4.400h5.600l1.600 2.400h3A1.600 1.600 0 0 1 21 8.400v9.200a1.600 1.600 0 0 1-1.600 1.600H4.600A1.600 1.600 0 0 1 3 17.600z"/><circle cx="12" cy="12.800" r="3.600"/>', mic: '<rect x="9" y="2.800" width="6" height="11.400" rx="3"/><path d="M5.400 11.400a6.600 6.600 0 0 0 13.200 0M12 18v3.200"/>',
  music: '<path d="M8.600 18V5.400l11-2v12.200"/><circle cx="6" cy="18" r="2.600"/><circle cx="17" cy="15.600" r="2.600"/>', cloud: '<path d="M7 18.600a4.600 4.600 0 0 1-.4-9.200 6 6 0 0 1 11.500 1.200A4 4 0 0 1 17.600 18.600z"/>', download: '<path d="M12 3.600v11M7.600 10.400l4.400 4.400 4.400-4.400M4 19.800h16"/>', upload: '<path d="M12 15V4M7.600 8.400 12 4l4.400 4.400M4 19.800h16"/>',
  link: '<path d="M10 14a4 4 0 0 0 5.700 0l3.300-3.300a4 4 0 0 0-5.700-5.700l-1.300 1.300M14 10a4 4 0 0 0-5.700 0L5 13.300A4 4 0 0 0 10.700 19l1.300-1.300"/>', trash: '<path d="M4 6.600h16M9 6.600V4h6v2.600M6 6.600l1 14h10l1-14M10 10.600v6M14 10.600v6"/>', bulb: '<path d="M9 17.400c0-2-2.800-3.600-2.800-7.400a5.800 5.800 0 0 1 11.600 0c0 3.800-2.800 5.400-2.800 7.400zM9.600 20.800h4.800"/>',
  fire: '<path d="M12 21c-4 0-6.800-2.600-6.800-6.400 0-3 1.800-4.800 3.200-6.600.4 1.600 1.200 2.400 2 2.600C10 7 11 4.600 13.600 3c-.2 3 5.200 5.400 5.200 11.200 0 4-2.800 6.800-6.800 6.800z"/>', leaf: '<path d="M5 19C4 10 9 4.600 20 4.400 20.400 15 15 20 7.400 17.600M5 20.600c1.400-5 4.200-8 8.600-10"/>', dumbbell: '<path d="M3 9.600v4.800M6 7v10M18 7v10M21 9.600v4.800M6 12h12"/>',
  plate: '<circle cx="13" cy="12" r="7.600"/><circle cx="13" cy="12" r="4"/><path d="M3 4v5.400M3 9.400V20"/>', car: '<path d="M4.600 11 6.400 6.200h11.200l1.800 4.800M3.400 11h17.200v6H3.400zM6 17v2.200M18 17v2.200M6.600 14h1.200M16.200 14h1.200"/>', plane: '<path d="M21 3 3 10.600l6.400 2.800L12.200 20zM21 3 9.400 13.400"/>', health: '<path d="M9 3.600h6V9h5.400v6H15v5.400H9V15H3.600V9H9z"/>', hammer: '<path d="m13.400 8.600-9.200 9.200 2.200 2.200 9.200-9.200M11.400 5.200l3-2.200 6 6-2.200 3z"/>',
};
const COL = { accent: 'var(--accent)', accent2: 'var(--accent2)', good: 'var(--good)', bad: 'var(--bad)', plain: 'var(--text)' };
const svgIc = (n, w = 1.7) => `<svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round">${ICONS[n]}</svg>`;
const mvs = (T, ...k) => T.mv.filter(m => k.includes(m.do));

// what each kind looks like: fills its box, returns its height (or its measured size) and what changes in it over time
const ART = {
  folder(T, b) { const z = T.size, h = z * .78; b.innerHTML = '<svg class="fob" viewBox="0 0 100 78" preserveAspectRatio="none"><path d="M0 9q0-7 7-7h25q4.500 0 7 4l3.500 5.500H93q7 0 7 7V71q0 7-7 7H7q-7 0-7-7z"/></svg>';
    const sh = [0, 1, 2].map(() => el('div', 'fos', b)), f = el('div', 'fof', b, T.icon ? svgIc(T.icon, 1.9) : ''), ev = mvs(T, 'open', 'close'); f.style.borderRadius = z * .055 + 'px';
    return { h, draw: t => { let o = 0; ev.forEach(m => { if (t >= m.t) o = lerp(o, m.do === 'open' ? 1 : 0, spr(t - m.t)); });
      f.style.transform = `perspective(${z * 2}px) rotateX(${(-46 * o).toFixed(2)}deg)`; sh.forEach((e, i) => { e.style.transform = `translateY(${(-4 * i - o * (14 + 9 * i)).toFixed(2)}%) rotate(${((i - 1) * 3.500 * o).toFixed(2)}deg)`; }); } }; },
  // a sheet that writes itself: grey lines, or coloured lines of code (code=True). text= is its heading
  page(T, b) { const z = T.size, h = z * 1.26, n = T.text ? 6 : 8, rows = []; b.classList.add('pg'); if (T.code) b.classList.add('code'); b.style.borderRadius = z * .06 + 'px';
    if (T.text) { const hd = el('b', '', b, mark(T.text)); place(hd, z * .1, z * .1); hd.style.fontSize = z * .15 + 'px'; fit(hd, z * .8, 14); }
    const y0 = z * (T.text ? .34 : .14), dy = (h - y0 - z * .1) / n;
    for (let i = 0; i < n; i++) { let x = z * .1 + (T.code ? z * .07 * [0, 1, 1, 2, 2, 1, 1, 0][i % 8] : 0); const seg = T.code ? 1 + Math.floor(rnd(i, T.n) * 3) : 1;
      for (let j = 0; j < seg; j++) { const w = T.code ? z * (.1 + .2 * rnd(i * 5 + j, T.n)) : z * (.42 + .38 * rnd(i, T.n)); if (x + w > z * .92) break; const l = place(el('i', T.code ? 'c' + Math.floor(rnd(i * 7 + j, 3) * 4) : '', b), x, y0 + i * dy, w, z * .052); rows.push([l, i * .07 + j * .03]); x += w + z * .035; } }
    return { h, draw: t => rows.forEach(([l, d]) => { l.style.transform = `scaleX(${T.how === 'cut' ? 1 : easeO(prog(t, T.t0 + (T.code ? .08 : .2) + d * (T.code ? .5 : 1), .2)).toFixed(3)})`; }) }; },
  icon(T, b) { b.classList.add('tile'); if (T.fill) b.classList.add('fill'); b.style.borderRadius = T.size * .24 + 'px'; b.innerHTML = svgIc(T.icon || 'star'); return { h: T.size, draw() {} }; },
  // a browser window. show = 'site' (a page that builds itself), 'video' (an edit being cut), 'screen' (their own footage, live, cropped to crop=(x,y,w,h)). text= is typed in the address bar
  window(T, b) { const z = T.size, bar = z * .062, crop = T.crop || [0, 0, 1920, 1080], h = bar + (T.show === 'screen' ? z * crop[3] / crop[2] : z * .56), t1 = T.t0 + (T.how === 'cut' ? -3 : .12); b.classList.add('wd'); b.style.borderRadius = z * .026 + 'px';
    b.classList.add('w-' + (T.show || 'site')); const top = el('div', 'wb', b, '<i></i><i></i><i></i>'), ad = el('span', '', top), bd = place(el('div', 'wv', b), 0, bar, z, h - bar), H = h - bar, D1 = []; top.style.height = bar + 'px'; ad.style.fontSize = bar * .5 + 'px';
    const ty = mvs(T, 'type')[0], txt = String(T.text || (ty && ty.arg[0]) || ''), tt = ty ? ty.t : t1; if (txt) D1.push(t => { const k = Math.floor(clamp((t - tt) / .045 + 1, 0, txt.length)); ad.innerHTML = t >= tt ? esc(txt.slice(0, k)) + (k < txt.length ? '|' : '') : ''; });
    const bit = (cls, x, y, w, hh, d, how = 'up') => { const e = place(el('div', cls, bd), x * z, y * H, w * z, hh * H); D1.push(t => { const s = t - t1 - d, p = how === 'wipe' ? easeO(clamp(s / .3)) : spr(s); e.style.opacity = s > 0 ? 1 : 0; e.style.transform = how === 'wipe' ? `scaleX(${p.toFixed(3)})` : `translateY(${((1 - p) * 40).toFixed(1)}px) scale(${lerp(.7, 1, p).toFixed(3)})`; }); return e; };
    if (T.show === 'screen') { const i = el('img', 'live', bd), sc = z / crop[2]; i.style.transform = `translate(${-crop[0] * sc}px,${-crop[1] * sc}px) scale(${sc})`; D1.push(() => { const f = screenFrame(); i.style.opacity = f < 0 ? 0 : 1; if (f >= 0) setSrc(i, camSrc(f)); }); }
    else if (T.show === 'video') {                                    // a preview, and a timeline whose loose clips are pushed together while effects drop on the track above
      const pv = bit('vp', .23, .06, .54, .52, 0); pv.innerHTML = '<u></u><s></s>' + svgIc('play'); el('div', 'tl', bd); const cw = [.2, .13, .24, .11, .16], gp = [.03, .055, .03, .05, .02]; let x = .04, gx = 0;
      cw.forEach((w, i) => { gx += gp[i]; const x0 = x + gx, x1 = x, e = place(el('div', 'cl k' + i % 3, bd), 0, .8 * H, w * z - 4, .13 * H); x += w; D1.push(t => { const a = spr(t - t1 - .08 * i), p = smooth(prog(t, t1 + .75 + .05 * i, .4)); e.style.opacity = t > t1 + .08 * i ? 1 : 0; e.style.transform = `translate(${(lerp(x0, x1, p) * z).toFixed(1)}px,${((1 - a) * 60).toFixed(1)}px)`; }); });
      [[.09, .12], [.33, .09], [.52, .15]].forEach(([x2, w], i) => bit('fx', x2, .665, w, .095, .95 + .13 * i)); const ph = el('div', 'ph', bd); D1.push(t => { ph.style.opacity = t > t1 ? 1 : 0; ph.style.left = (.04 + .8 * ((Math.max(0, t - t1) * .3) % 1)) * z + 'px'; });
    } else { bit('s1', .04, .05, .14, .045, 0, 'wipe'); [.62, .74, .86].forEach((x, i) => bit('s2', x, .055, .09, .035, .08 + i * .05, 'wipe')); bit('s3', .04, .15, .92, .4, .18); bit('s4', .09, .23, .4, .075, .38, 'wipe'); bit('s5', .09, .335, .3, .035, .48, 'wipe'); bit('s6', .09, .42, .14, .085, .6);
      [0, 1, 2].forEach(i => { bit('s7', .04 + .315 * i, .61, .29, .32, .74 + .13 * i); bit('s8', .06 + .315 * i, .82, .17, .03, .9 + .13 * i, 'wipe'); });
      const cu = el('div', 'cu', bd, '<svg viewBox="0 0 24 24"><path d="M4 2.500 20 11.500l-7.200 1.800L9.200 20z"/></svg>'), pts = [[.95, .95], [.15, .09], [.5, .33], [.17, .47], [.2, .78], [.52, .78], [.84, .78]]; D1.push(t => { const q = clamp((t - t1) / 1.15) * (pts.length - 1), k = Math.min(pts.length - 2, Math.floor(q)), p = smooth(q - k); place(cu, lerp(pts[k][0], pts[k + 1][0], p) * z, lerp(pts[k][1], pts[k + 1][1], p) * H, z * .045); }); }
    return { h, draw: t => D1.forEach(f => f(t)) }; },
  // words in the air: size = letter height. typed=True types them
  text(T, b) { b.classList.add('tx'); b.style.fontSize = T.size + 'px'; const tx = String(T.text), ls = [], t0 = T.t0 - (T.how === 'cut' ? 3 : 0);      // 'cut' = already there
    tx.split(/(\[[^\]]+\])/).filter(Boolean).forEach(p => { const kw = p[0] === '[', o = kw ? el('span', 'kw', b) : b; (kw ? p.slice(1, -1) : p).split(/(\s+)/).filter(Boolean).forEach(w => { if (/^\s+$/.test(w)) { o.append(' '); return; } const g = el('span', 'wg', o); [...w].forEach(c => ls.push(el('span', 'lt', g, esc(c)))); }); });
    return { measure: true, draw: t => ls.forEach((e, i) => { if (T.typed) { e.style.opacity = t >= t0 + i * .04 ? 1 : 0; return; } const p = easeO(prog(t, t0 + i * .018, .3)); e.style.opacity = clamp(p * 1.6); e.style.transform = `translateY(${((1 - p) * T.size * .6).toFixed(1)}px) rotate(${((1 - p) * 10).toFixed(1)}deg)`; }) }; },
  num(T, b) { b.classList.add('nm'); b.style.fontSize = T.size + 'px'; b.innerHTML = `<i>${esc(T.pre || '')}</i>${(+T.value).toLocaleString('en-US')}<i>${esc(T.suf || '')}</i>`; const w = width(b), u = []; counter(b, f => u.push(f), T.value, T.t0, T.pre || '', T.suf || '', .7); return { w: w * 1.02, h: T.size * 1.05, draw: t => u.forEach(f => f(t)) }; },
  lens(T, b) { b.classList.add('ln'); b.innerHTML = '<svg viewBox="0 0 100 100"><path class="hd" d="M66 66 92 92"/><circle cx="40" cy="40" r="32"/><path class="gl" d="M20 34a22 22 0 0 1 14-14"/></svg>'; return { h: T.size, draw() {} }; },
};

// where a thing is at time t: how it arrives, then each move in turn, then a slow float so nothing ever stands still
function state(T, t) {
  const a = t - T.t0, o = { x: T.x, y: T.y, s: 1, r: T.rot || 0, o: 1, ry: T.tilt || 0, sx: 1 }; if (a < 0) { o.o = 0; o.s = 0; return o; }
  const src = T.src;
  if (src) { const f = state(src, t), p = easeO(clamp(a / .5)); o.x = lerp(f.x, T.x, p); o.y = lerp(f.y, T.y, p) - 120 * Math.sin(Math.PI * p); o.s = lerp(.12, 1, p); o.r += (1 - p) * 40 * (T.x < f.x ? -1 : 1); }
  else if (T.how === 'pop') { const p = spr(a); o.s = Math.max(0, p); o.r += (1 - clamp(p)) * (T.n % 2 ? 16 : -16); o.o = clamp(a / .06); }
  else if (T.how === 'drop') { const f = clamp(a / .2), b = a - .2; o.y -= (1 - f * f) * 620; if (b > 0) { o.y -= Math.abs(Math.sin(b * 11)) * 46 * Math.exp(-7 * b); o.sx = 1 + .09 * Math.exp(-9 * b) * Math.cos(b * 22); } o.r += (1 - f) * -9; }
  else if (T.how === 'rise') { o.y += (1 - slide(a)) * 520; o.o = clamp(a / .08); }
  else if (T.how === 'left' || T.how === 'right') { const d = T.how === 'left' ? -1 : 1, p = slide(a); o.x += (1 - p) * 900 * d; o.r += (1 - p) * 14 * d; o.ry += (1 - p) * 40 * d; }
  for (const m of T.mv) { const q = t - m.t; if (q < 0) break; const d = DUR[m.do] || .4, p = clamp(q / d);
    if (m.do === 'to') { const e = smooth(p), dx = m.arg[0] - o.x; o.x = lerp(o.x, m.arg[0], e); o.y = lerp(o.y, m.arg[1], e) - Math.min(120, Math.abs(dx) * .16) * Math.sin(Math.PI * e); if (m.arg[2] != null) o.s = lerp(o.s, m.arg[2], e); o.r += Math.sin(Math.PI * e) * 9 * Math.sign(dx || 1); }
    else if (m.do === 'into') { const g = state(m.other, t), e = easeI(p) * .55 + smooth(p) * .45; o.x = lerp(o.x, g.x, e); o.y = lerp(o.y, g.y, e) - 150 * Math.sin(Math.PI * e); o.s *= lerp(1, .1, e * e); o.r += 60 * e; if (p >= 1) o.o = 0; }
    else if (m.do === 'out') { const w = m.arg[0] || 'pop', e = easeI(p); if (w === 'pop') o.s *= 1 - e; else { o.x += e * (w === 'left' ? -1500 : w === 'right' ? 1500 : 0); o.y += e * (w === 'up' ? -900 : w === 'down' ? 900 : 0); } if (p >= 1) o.o = 0; }
    else if (m.do === 'dim') o.o *= lerp(1, .3, p);
    else if (m.do === 'bad') { o.x += Math.sin(q * 62) * 16 * Math.exp(-6 * q); o.s *= 1 + .1 * Math.sin(Math.PI * clamp(q / .28)); }
    else if (m.do === 'bump' || m.do === 'good' || m.do === 'hot') o.s *= 1 + .16 * Math.exp(-7 * q) * Math.sin(q * 20);
    else if (m.do === 'flip') o.sx *= Math.abs(Math.cos(Math.PI * smooth(p))) + .02; }
  if (!T.still) { const f = T.n * 1.9; o.x += Math.sin(t * 1.25 + f) * 5; o.y += Math.cos(t * 1.6 + f) * 7; o.r += Math.sin(t * 1.05 + f) * 1.1; o.ry += Math.sin(t * .9 + f) * 5; }
  return o;
}

// puts a scene's things and moves on the page. front: the layer in front of the footage. backL: the layer behind the speaker (things with back=True)
function stageThings(s, up, front, backL) {
  const list = (s.things || []).map((d, n) => ({ ...d, n, t0: d.on, x: d.at ? d.at[0] : 960, y: d.at ? d.at[1] : 540, how: d.how || 'pop', mv: [] })), by = {}; if (!list.length) return [];
  list.forEach(T => { if (T.id) by[T.id] = T; });
  const cables = [], bursts = [], extra = [];
  (s.moves || []).forEach(m => { const T = by[m.id], o = { t: m.t, do: m.do, arg: m.arg || [], other: by[(m.arg || [])[0]] }; T.mv.push(o);
    if (m.do === 'link') cables.push({ a: T, b: o.other, t: m.t }); if (m.do === 'into') { extra.push([o.other, { t: m.t + DUR.into - .04, do: 'bump', arg: [] }]); bursts.push({ T: o.other, t: m.t + DUR.into - .04, n: 18 }); snd(m.t, 'swipe'); } else if (m.do !== 'dim' && m.do !== 'out') snd(m.t, 'pop');
    if (m.do === 'good' || m.do === 'bad') bursts.push({ T, t: m.t + .02, n: 12, c: m.do }); });
  extra.forEach(([T, o]) => T.mv.push(o)); list.forEach(T => { T.mv.sort((a, b) => a.t - b.t); if (T.out_of) T.src = by[T.out_of]; });
  const css = getComputedStyle(document.documentElement), cv = {}; ['accent', 'accent2', 'good', 'bad', 'text'].forEach(k => { cv[k] = css.getPropertyValue('--' + k).trim(); }); cv.plain = cv.text;
  const canvas = (p, z) => { const c = el('canvas', 'fxc', p); c.width = 1920; c.height = 1080; c.style.zIndex = z; return c.getContext('2d'); };
  const under = cables.length || s.type === 'motion' ? canvas(front, 0) : null, over = bursts.length ? canvas(front, 9) : null;
  list.forEach(T => { const L = T.back && backL ? backL : front;
    if (T.kind === 'swarm') { swarm(T, L, up); snd(T.t0, 'pop'); return; }
    const w = el('div', 'th k-' + T.kind, L), b = el('div', 'art', w); T.el = w; w.style.zIndex = T.z ?? (1 + T.n % 7); const base = COL[T.colour] || (T.kind === 'icon' ? 'var(--accent)' : T.kind === 'text' ? (s.type === 'motion' ? 'var(--text)' : '#fff') : 'var(--accent)'); w.style.setProperty('--c', base);
    const A = ART[T.kind](T, b); let W0 = A.w || T.size, H0 = A.h; if (A.measure) { W0 = b.offsetWidth + 2; H0 = b.offsetHeight; }
    T.w = W0; T.h = H0; w.style.width = W0 + 'px'; w.style.height = H0 + 'px';
    const flips = mvs(T, 'flip').map(m => { const e = el('div', 'art', w); const T2 = { ...T, icon: m.arg[0], mv: [] }; ART[T.kind](T2, e); if (m.arg[1]) e.style.setProperty('--c', COL[m.arg[1]]); return { t: m.t + DUR.flip / 2, e }; });
    if (T.label) { const lb = el('div', 'lab ' + (T.side || 'below'), w, mark(T.label)); lb.style.fontSize = (T.label_size || Math.max(44, T.size * .24)) + 'px'; }
    const bad = mvs(T, 'bad')[0], good = mvs(T, 'good')[0], hot = mvs(T, 'hot')[0], bz = clamp(T.size * .3, 64, 104);
    const badge = [[good, 'ok', 'check'], [bad, 'no', 'cross']].filter(x => x[0] && !(x[0].arg[0] === 'plain')).map(([m, c, i]) => { const e = place(el('div', 'bdg ' + c, w, svgIc(i, 3.2)), W0 - bz * .62, -bz * .38, bz, bz); return { e, m }; });
    if (T.kind !== 'text') snd(T.t0, T.how === 'left' || T.how === 'right' ? 'swipe' : 'pop'); else snd(T.t0, 'pop');
    up(t => { const q = state(T, t); w.style.display = q.o > .004 && q.s > .004 ? 'block' : 'none'; if (w.style.display === 'none') return;
      w.style.opacity = q.o.toFixed(3); w.style.transform = `translate(${(q.x - W0 / 2).toFixed(2)}px,${(q.y - H0 / 2).toFixed(2)}px) perspective(1500px) rotateY(${q.ry.toFixed(2)}deg) rotate(${q.r.toFixed(2)}deg) scale(${(q.s * q.sx).toFixed(4)},${(q.s * (2 - Math.max(1, q.sx))).toFixed(4)})`;
      A.draw(t); let cur = b; flips.forEach(f => { if (t >= f.t) cur = f.e; }); [b, ...flips.map(f => f.e)].forEach(e => { e.style.visibility = e === cur ? 'visible' : 'hidden'; });
      let c = base; if (good && t >= good.t && good.arg[0] !== 'badge') c = `color-mix(in srgb,var(--good) ${Math.round(100 * prog(t, good.t, .2))}%,${c})`; if (bad && t >= bad.t) c = `color-mix(in srgb,var(--bad) ${Math.round(100 * prog(t, bad.t, .18))}%,${c})`; w.style.setProperty('--c', c);
      const gl = Math.max(hot ? prog(t, hot.t, .25) * (.75 + .25 * Math.sin((t - hot.t) * 7)) : 0, bad ? prog(t, bad.t, .2) * (.8 + .2 * Math.sin((t - bad.t) * 9)) : 0); w.style.setProperty('--gl', gl.toFixed(3));
      badge.forEach(({ e, m }) => { e.style.transform = `scale(${Math.max(0, spr(t - m.t - .12)).toFixed(3)})`; }); }); });
  const sideways = (T, U, t) => { const q = state(T, t + .7), u = state(U, t + .7); return Math.abs(u.x - q.x) * T.h * 1.15 > Math.abs(u.y - q.y) * T.w; };      // which side a cable leaves by is settled once, from where both come to rest: it never jumps
  cables.forEach(c => { c.ha = sideways(c.a, c.b, c.t); c.hb = sideways(c.b, c.a, c.t); });
  const port = (T, q, to, h) => { const dx = to.x - q.x, dy = to.y - q.y; return h ? { x: q.x + Math.sign(dx) * (T.w / 2 * q.s + 6), y: q.y, hx: Math.sign(dx), hy: 0 } : { x: q.x, y: q.y + Math.sign(dy) * (T.h / 2 * q.s + 6), hx: 0, hy: Math.sign(dy) }; };
  if (under) up(t => { const g = under; g.clearRect(0, 0, 1920, 1080);
    if (s.type === 'motion') for (let i = 0; i < 30; i++) { const y = 1080 - ((rnd(i, 1) * 1080 + t * (14 + 26 * rnd(i, 2))) % 1120), x = rnd(i, 3) * 1920 + Math.sin(t * .6 + i) * 22; g.globalAlpha = .1 + .22 * rnd(i, 4); g.fillStyle = i % 3 ? cv.text : cv.accent; g.beginPath(); g.arc(x, y, 1.5 + 3 * rnd(i, 5), 0, 7); g.fill(); }
    cables.forEach(({ a, b, t: tc, ha, hb }) => { if (t < tc) return; const qa = state(a, t), qb = state(b, t), A = port(a, qa, qb, ha), B = port(b, qb, qa, hb), k = Math.max(60, Math.hypot(B.x - A.x, B.y - A.y) * .42), P = [], N = 44, pr = smooth(clamp((t - tc) / DUR.link)), o = Math.min(qa.o, qb.o); if (o < .02) return;
      for (let i = 0; i <= N; i++) { const u = i / N, v = 1 - u, f = (p0, c0, c1, p1) => v * v * v * p0 + 3 * v * v * u * c0 + 3 * v * u * u * c1 + u * u * u * p1; P.push([f(A.x, A.x + A.hx * k, B.x + B.hx * k, B.x), f(A.y, A.y + A.hy * k, B.y + B.hy * k, B.y)]); }
      const at = u => { const z = clamp(u) * N, i = Math.min(N - 1, Math.floor(z)); return [lerp(P[i][0], P[i + 1][0], z - i), lerp(P[i][1], P[i + 1][1], z - i)]; }, line = () => { g.beginPath(); g.moveTo(...P[0]); for (let i = 1; i <= N * pr; i++) g.lineTo(...P[i]); g.lineTo(...at(pr)); g.stroke(); };
      g.lineCap = g.lineJoin = 'round'; g.strokeStyle = cv.accent; g.globalAlpha = .22 * o; g.lineWidth = 20; line(); g.globalAlpha = .95 * o; g.lineWidth = 6; line();
      g.globalAlpha = o; g.fillStyle = '#fff'; for (let i = 0; i < 3; i++) { const u = ((t - tc) * .95 + i / 3) % 1; if (u > pr) continue; const [x, y] = at(u); g.shadowColor = cv.accent; g.shadowBlur = 22; g.beginPath(); g.arc(x, y, 9, 0, 7); g.fill(); g.shadowBlur = 0; }
      const [hx, hy] = at(pr); g.beginPath(); g.arc(hx, hy, pr < 1 ? 13 : 9, 0, 7); g.fill(); }); g.globalAlpha = 1; });
  if (over) up(t => { const g = over; g.clearRect(0, 0, 1920, 1080); bursts.forEach(({ T, t: tb, n, c }) => { const q = t - tb; if (q < 0 || q > .6) return; const m = state(T, t), p = easeO(q / .6), R = Math.max(T.w, T.h) / 2; g.globalAlpha = 1 - q / .6; g.strokeStyle = g.fillStyle = cv[c || 'accent']; g.lineCap = 'round';
    g.lineWidth = 8 * (1 - p) + 1; g.beginPath(); g.arc(m.x, m.y, R * (.8 + p * .75), 0, 7); g.stroke();
    for (let i = 0; i < n; i++) { const an = i / n * 6.283 + rnd(i, T.n) * .4, r0 = R * (.9 + p * (.5 + .6 * rnd(i, 9))), L = 26 * (1 - p) + 4; g.lineWidth = 7 * (1 - p) + 2; g.beginPath(); g.moveTo(m.x + Math.cos(an) * r0, m.y + Math.sin(an) * r0); g.lineTo(m.x + Math.cos(an) * (r0 + L), m.y + Math.sin(an) * (r0 + L)); g.stroke(); } }); g.globalAlpha = 1; });
  return list;
}
// many small copies: how='stream' runs them from frm to to (they enter it), how='float' fills area=(x,y,w,h) with them one after the other
function swarm(T, L, up) { const n = T.count || 24, its = [], A0 = T.area || [0, 0, 1, 1], cols = Math.max(1, Math.round(Math.sqrt(n * A0[2] / A0[3]))), rows = Math.ceil(n / cols), spots = [...Array(cols * rows).keys()].sort((a, b) => rnd(a, 11) - rnd(b, 11));      // float: every copy its own field of a loose grid, filled in a mixed order
  for (let i = 0; i < n; i++) { const z = (T.size || 90) * (.55 + .8 * rnd(i, 1)), w = el('div', 'th', L), b = el('div', 'art', w), d = { size: z, n: i, icon: T.icon, mv: [], t0: T.t0 }, A = ART[T.of || 'folder'](d, b); w.style.setProperty('--c', COL[T.colour || 'accent']); w.style.width = z + 'px'; w.style.height = A.h + 'px'; w.style.zIndex = Math.round(z / 20); A.draw(T.t0 + 9); its.push({ w, z, h: A.h, i }); }
  up(t => its.forEach(({ w, z, h, i }) => { const a = t - T.t0; let x, y, s, r, o;
    if (T.how === 'stream') { const per = T.every || 1.5, lag = (i + .6 * rnd(i, 2)) / n * per, q = a - lag; if (q < 0) { w.style.display = 'none'; return; } const p = (q / per) % 1, e = .6 * p + .4 * p * p, f = T.frm, g = T.to; x = lerp(f[0], g[0], e); y = lerp(f[1] + (rnd(i, 3) - .5) * (T.spread || 500), g[1] + (rnd(i, 3) - .5) * (T.end ?? 60), e) + Math.sin(t * 3 + i) * 10; s = T.end > 100 ? 1 : lerp(1, .35, easeI(p)); r = (rnd(i, 4) - .5) * 50 + p * 60 * (rnd(i, 5) - .5); o = clamp(p * 8) * clamp((1 - p) * 12); }
    else { const q = a - i / n * (T.over || .7), A = T.area; if (q < 0) { w.style.display = 'none'; return; } const k = spots[i]; x = A[0] + (k % cols + .5 + (rnd(i, 6) - .5) * .7) / cols * A[2] + Math.sin(t * 1.3 + i) * 9; y = A[1] + (Math.floor(k / cols) + .5 + (rnd(i, 7) - .5) * .7) / rows * A[3] + Math.cos(t * 1.6 + i) * 12 - q * 16; s = Math.max(0, spr(q)); r = (rnd(i, 8) - .5) * 40 + Math.sin(t + i) * 6; o = 1; }
    w.style.display = 'block'; w.style.opacity = o.toFixed(3); w.style.transform = `translate(${(x - z / 2).toFixed(1)}px,${(y - h / 2).toFixed(1)}px) rotate(${r.toFixed(1)}deg) scale(${s.toFixed(3)})`; }));
}
// what the page can check about itself at time t: a thing or a word off the frame, over the face, over the speaker's bubble, or a word under another thing
window.audit = async t => { await seek(t); const out = [], sc = SC.find(s => t >= s.from && t < s.to); if (!sc) return out; const R = e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; }, hit = (a, b) => Math.max(0, Math.min(a[2], b[2]) - Math.max(a[0], b[0])) * Math.max(0, Math.min(a[3], b[3]) - Math.max(a[1], b[1])), area = a => (a[2] - a[0]) * (a[3] - a[1]);
  const boxes = [], calm = T => { const a = state(T, t), b = state(T, t - .06); return t - T.t0 > .45 && a.o > .9 && Math.hypot(a.x - b.x, a.y - b.y) < 6 && Math.abs(a.s - b.s) < .03; };
  (sc.things || []).forEach(T => { if (!T.el || T.back || T.el.style.display === 'none' || !calm(T)) return; const nm = T.id || T.text || T.kind, lb = T.el.querySelector('.lab'); boxes.push([nm, R(T.el.querySelector('.art')), T.kind === 'text', T]); if (lb) boxes.push([nm + ' (its label)', R(lb), true, T]); });
  sc.root.querySelectorAll('.cap').forEach(c => { if (c.style.display !== 'none') boxes.push(['caption "' + c.textContent + '"', R(c), true, c]); });
  const k = sc.zoomNow ? sc.zoomNow(t) : 1, face = sc.face && F ? [F.x - F.w * .52 * k, F.y - F.w * .72 * k, F.x + F.w * .52 * k, F.y + F.w * .72 * k] : null, bub = sc.pip ? [1536, 696, 1872, 1032] : sc.screen && C ? [C.x, C.y, C.x + C.w, C.y + C.h] : null;
  boxes.forEach(([nm, b, isT, own], i) => { if (sc.z < 1.02 && (b[0] < -6 || b[1] < -6 || b[2] > 1926 || b[3] > 1086)) out.push(`${nm} runs off the frame`); if (face && hit(b, face) > .01 * area(b)) out.push(`${nm} is over the face`); if (bub && hit(b, bub) > .01 * area(b)) out.push(`${nm} is over the ${sc.pip ? 'speaker bubble' : 'camera'}`);
    if (isT) boxes.forEach(([n2, b2, , o2], j) => { if (j !== i && o2 !== own && hit(b, b2) > .06 * area(b)) out.push(`${nm} and ${n2} overlap`); }); });
  return [...new Set(out)]; };
