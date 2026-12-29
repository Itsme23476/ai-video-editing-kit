// Frame-by-frame capture of a page through the Chrome DevTools Protocol. No npm packages. Node 22 or newer. Windows, Mac, Linux.
//   node render.mjs where                                   which browser it will use
//   node render.mjs stills <page.html> <outDir> t1,t2,...   one JPEG per time
//   node render.mjs video  <page.html> <out.mp4> [fps] [workers]   also writes sfx.json (the page's sound cues) next to the mp4
// The page must offer window.ready (a promise), window.seek(t) (async) and window.TOTAL (seconds).
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const sleep = ms => new Promise(r => setTimeout(r, ms));

function browser() {
  const home = os.homedir(), env = process.env, out = [];
  if (env.CHROME) out.push(env.CHROME);
  // a headless Chrome that Playwright already put on this computer, newest first
  for (const cache of [path.join(home, 'Library/Caches/ms-playwright'), path.join(env.LOCALAPPDATA || '', 'ms-playwright'), path.join(home, '.cache/ms-playwright')]) {
    if (!cache || !fs.existsSync(cache)) continue;
    for (const d of fs.readdirSync(cache).filter(d => d.startsWith('chromium_headless_shell')).sort().reverse()) {
      const sub = fs.readdirSync(path.join(cache, d)).find(x => x.startsWith('chrome-'));
      if (sub) for (const n of ['chrome-headless-shell', 'chrome-headless-shell.exe', 'headless_shell']) out.push(path.join(cache, d, sub, n));
    }
  }
  for (const pf of [env.PROGRAMFILES, env['PROGRAMFILES(X86)'], env.LOCALAPPDATA]) if (pf) {
    out.push(path.join(pf, 'Google/Chrome/Application/chrome.exe'), path.join(pf, 'Microsoft/Edge/Application/msedge.exe'));
  }
  out.push('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
    '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser', '/usr/bin/microsoft-edge');
  return out.find(p => p && fs.existsSync(p));
}

async function open(page) {
  const BIN = browser();
  if (!BIN) throw new Error('no Chrome or Edge found. Install Chrome, or set CHROME to the browser file.');
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'sample-chrome-'));
  const args = ['--remote-debugging-port=0', `--user-data-dir=${dir}`, '--hide-scrollbars', '--window-size=1920,1080', '--force-device-scale-factor=1',
    '--allow-file-access-from-files', '--disable-background-timer-throttling', '--no-first-run', '--no-default-browser-check', '--mute-audio', 'about:blank'];
  if (!/headless.shell/i.test(path.basename(BIN))) args.unshift('--headless=new');
  args.unshift(...(process.env.CHROME_FLAGS || '').split(' ').filter(Boolean));   // extra browser flags, for a sandbox that blocks the usual start
  const proc = spawn(BIN, args, { stdio: 'ignore' });
  let port, target;                                    // port 0 = the browser picks a free one and writes it here, so renders never collide
  for (let i = 0; i < 300 && !port; i++) { try { port = +fs.readFileSync(path.join(dir, 'DevToolsActivePort'), 'utf8').split('\n')[0]; } catch { await sleep(100); } }
  for (let i = 0; i < 200 && !target; i++) {
    try { target = (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(x => x.type === 'page'); } catch { /* not up yet */ }
    if (!target) await sleep(100);
  }
  if (!target) { proc.kill(); throw new Error('the browser did not start'); }
  const ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise(r => { ws.onopen = r; });
  let id = 0; const wait = new Map();
  ws.onmessage = m => { const d = JSON.parse(m.data); if (d.id && wait.has(d.id)) { wait.get(d.id)(d); wait.delete(d.id); } };
  const send = (method, params = {}) => new Promise((ok, no) => { const n = ++id; wait.set(n, d => d.error ? no(new Error(`${method}: ${d.error.message}`)) : ok(d.result)); ws.send(JSON.stringify({ id: n, method, params })); });
  const evalJs = async expr => { const r = await send('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text); return r.result.value; };
  await send('Page.enable'); await send('Runtime.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: 1920, height: 1080, deviceScaleFactor: 1, mobile: false });
  await send('Page.navigate', { url: pathToFileURL(path.resolve(page)).href });
  for (let i = 0; i < 300; i++) { if (await evalJs('document.readyState==="complete"&&typeof window.ready==="object"').catch(() => false)) break; await sleep(100); }
  await evalJs('window.ready');
  const shot = async (t, quality = 96) => {
    await evalJs(`seek(${t})`);
    return Buffer.from((await send('Page.captureScreenshot', { format: 'jpeg', quality, optimizeForSpeed: true })).data, 'base64');
  };
  return { shot, evalJs, close: () => { ws.close(); proc.kill(); try { fs.rmSync(dir, { recursive: true, force: true, maxRetries: 8, retryDelay: 200 }); } catch { /* the browser is still letting go of its temp folder */ } } };
}

const [mode, page, out0, a, b] = process.argv.slice(2);
if (mode === 'where') {
  const p = browser(); if (!p) { console.log('none found'); process.exit(1); } console.log(p);
} else if (mode === 'stills') {
  const out = path.resolve(out0); fs.mkdirSync(out, { recursive: true });
  const p = await open(page);
  const found = {}, asks = await p.evalJs('typeof window.audit==="function"');      // the page's own list of what is off the frame, over the face or overlapping
  for (const t of a.split(',')) { fs.writeFileSync(path.join(out, `${(+t).toFixed(2).padStart(7, '0')}.jpg`), await p.shot(+t, 86)); if (asks) { const w = await p.evalJs(`audit(${t})`); if (w.length) found[t] = w; } }
  fs.writeFileSync(path.join(out, 'audit.json'), JSON.stringify(found));
  p.close();
} else if (mode === 'video') {
  const out = path.resolve(out0), fps = +(a || 60), workers = +(b || 4);
  const probe = await open(page);
  const total = await probe.evalJs('TOTAL');
  fs.writeFileSync(path.join(path.dirname(out), 'sfx.json'), await probe.evalJs('JSON.stringify(SFX)'));
  probe.close();
  const frames = Math.ceil(total * fps), started = Date.now(); let done = 0;
  const segs = [...Array(workers)].map((_, i) => `${out}.part${i}.mp4`);
  await Promise.all(segs.map(async (seg, w) => {
    const from = Math.floor(frames * w / workers), to = Math.floor(frames * (w + 1) / workers);
    const p = await open(page);
    const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-r', String(fps), '-i', '-', '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-pix_fmt', 'yuv420p', seg], { stdio: ['pipe', 'inherit', 'inherit'] });
    const closed = new Promise(r => ff.on('close', r));
    for (let f = from; f < to; f++) {
      if (!ff.stdin.write(await p.shot(f / fps))) await new Promise(r => ff.stdin.once('drain', r));
      if (++done % 300 === 0) console.log(`${done}/${frames} frames, ${((Date.now() - started) / 1000).toFixed(0)} s`);
    }
    ff.stdin.end(); await closed; p.close();
  }));
  const list = `${out}.list.txt`;                       // forward slashes: ffmpeg's list file reads a backslash as an escape
  fs.writeFileSync(list, segs.map(s => `file '${s.replaceAll('\\', '/')}'`).join('\n'));
  await new Promise(r => spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', list, '-c', 'copy', out], { stdio: 'inherit' }).on('close', r));
  for (const f of [...segs, list]) fs.rmSync(f);
  console.log('done', out, ((Date.now() - started) / 1000).toFixed(0) + ' s');
} else {
  console.log('node render.mjs where | stills <page> <outDir> t1,t2 | video <page> <out.mp4> [fps] [workers]'); process.exit(1);
}
