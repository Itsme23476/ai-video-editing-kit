#!/usr/bin/env python3
"""sample.py: one 30-second hyper-edited sample from one published YouTube video. Works the same on Windows and Mac.
The video may be a person talking to the camera, a screen recording with a small camera box (or none), or both in turn.

Run every command from the sample's own folder (one empty folder per YouTuber):
  python sample.py doctor          what is installed and what is missing
  python sample.py get URL|FILE    the video (1080p), its details, its thumbnail
  python sample.py check           what kind of video it is, how edited, its plain stretches, music under them
  python sample.py words [A B]     every word of a stretch with its time (default: the best plain stretch)
  python sample.py style           the channel's own colours -> style.json  ("style reference": the colours of reference video 1 instead; "style dark" or "style light": which board)
  python sample.py reference URL|FILE [more]   optional: videos whose editing the sample should follow. Only looked at: how they cut, sheets of their frames
  python sample.py build           plan.py -> camera frames, cut voice, page.html; prints the timeline, every new thing with its word, the longest gap
  python sample.py stills          look1.jpg, look2.jpg: the page every half second, and what the page finds wrong with itself, before the render
  python sample.py finish          render, sound, checks -> sample.mp4, preview.gif, still.jpg, report.json
  python sample.py preview         only the GIF and the still again, from the finished sample.mp4
  python sample.py --check         the tool tests its own rules on made-up numbers (no video needed)
SKILL.md next to the tools folder is the guide. scenes.md lists what plan.py can hold.
"""
import difflib, functools, importlib.util, json, math, os, re, shutil, subprocess, sys, time, urllib.request, wave
from pathlib import Path

try:
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    np = None

if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')      # a Windows console must not choke on a name
HERE = Path(__file__).resolve().parent
PACK = HERE.parent
W = Path('work')
LOCAL = json.loads((PACK / 'this-computer.json').read_text(encoding='utf-8')) if (PACK / 'this-computer.json').exists() else {}
TF, FPS = 30, 60                    # camera frames a second in the cut; frames a second of the finished sample
LAG, PRE, POST = .15, .05, .07      # whisper's word times run this late; voice kept before and after each piece
T_TIGHT, T_LOOSE = 9.0, 16.0        # picture distance from the usual shot: same framing / same shot (check)
MODELS = ['large-v3-turbo', 'large-v3', 'large-v2', 'medium.en', 'medium', 'small.en', 'small', 'base.en', 'base']
PROMPT = "Umm, so, so I- I was like, uh, th- the, the thing is, w- we, we went, um, and and then, s- since, since it, it was, uh, you know."


def run(cmd, heavy=False, check=True, **kw):
    cmd = [str(c) for c in cmd]
    env = dict(os.environ, **LOCAL.get('yt_dlp_env', {})) if Path(cmd[0]).stem == 'yt-dlp' else None
    if heavy: cmd = LOCAL.get('heavy_wrap', []) + cmd      # this-computer.json: an optional command that queues heavy jobs on one machine
    return subprocess.run(cmd, check=check, env=env, **kw)


def die(msg): sys.exit('STOP: ' + msg)
def jload(p): return json.loads(Path(p).read_text(encoding='utf-8'))
def jsave(p, o): Path(p).write_text(json.dumps(o, indent=1), encoding='utf-8')
def need(p, cmd):
    if not Path(p).exists(): die(f'{p} is missing. Run "{cmd}" first.')
def source(): need(W / 'source.json', 'get'); return jload(W / 'source.json')
def duration(p): return float(run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p], capture_output=True, text=True).stdout)
def mmss(t): return f'{int(t) // 60}:{int(t) % 60:02d}'


# ---------------------------------------------------------------- doctor
def find_model():
    m = os.environ.get('WHISPER_MODEL') or LOCAL.get('whisper_model')
    if m and os.path.isfile(m): return Path(m)
    found = [p for d in (PACK / 'models', Path.home() / '.cache' / 'whisper', Path.cwd()) if d.is_dir() for p in d.glob('ggml-*.bin')]
    for name in MODELS:
        for p in sorted(found):
            if p.name.startswith(f'ggml-{name}'): return p
    return None


def model_name(p): return next((n for n in MODELS if p.name.startswith(f'ggml-{n}')), None)
def whisper_exe(): return os.environ.get('WHISPER_CLI') or shutil.which('whisper-cli')
@functools.lru_cache(None)
def mask_tool():
    """the Mac's own person cut-out (Apple Vision). Built once from tools/mac-only/vision.swift; None on Windows, or on a Mac without Apple's Command Line Tools"""
    t = HERE / 'mac-only' / 'vision'; src = t.with_suffix('.swift')
    if sys.platform != 'darwin' or os.environ.get('SAMPLE_NO_MASK'): return None
    if not t.exists() and src.exists() and run(['xcode-select', '-p'], check=False, capture_output=True).returncode == 0:      # ask first: calling swiftc without the tools opens an install window
        run(['xcrun', 'swiftc', '-O', src, '-o', t], check=False, capture_output=True)
    return t if t.exists() and os.access(t, os.X_OK) else None


def doctor():
    rows, bad = [], []
    def row(name, ok, detail, fix=''):
        rows.append(f"{'ok     ' if ok else 'MISSING'}  {name:14s} {detail}")
        if not ok: bad.append(f'{name}: {fix}')
    row('python', sys.version_info >= (3, 9), sys.version.split()[0], 'Python 3.9 or newer from python.org')
    row('numpy, pillow', np is not None, 'found' if np is not None else '', 'pip install numpy pillow')
    for exe, fix in (('ffmpeg', 'Windows: winget install Gyan.FFmpeg   Mac: brew install ffmpeg'),
                     ('ffprobe', 'comes with ffmpeg'),
                     ('yt-dlp', 'Windows: winget install yt-dlp.yt-dlp   Mac: brew install yt-dlp'),
                     ('node', 'Node 22 or newer. Windows: winget install OpenJS.NodeJS.LTS   Mac: brew install node')):
        row(exe, bool(shutil.which(exe)), shutil.which(exe) or '', fix)
    if shutil.which('yt-dlp'):
        v = run(['yt-dlp', '--version'], capture_output=True, text=True).stdout.strip(); m = re.match(r'(\d{4})\.(\d\d)\.(\d\d)', v)
        import datetime
        age = (datetime.date.today() - datetime.date(*map(int, m.groups()))).days if m else 0
        rows.append(f"{'ok     ' if age <= 90 else 'OLD    '}  {'yt-dlp version':14s} {v}, {age} days old" + ('' if age <= 90 else ': YouTube often refuses old versions. Carry on; if a download is refused, ask the person before updating it the way it was installed.'))
    if shutil.which('node'):
        v = run(['node', '--version'], capture_output=True, text=True).stdout.strip()
        row('node version', int(v.lstrip('v').split('.')[0]) >= 22, v, 'Node 22 or newer is needed (it has WebSocket built in)')
        r = run(['node', HERE / 'render.mjs', 'where'], check=False, capture_output=True, text=True)
        row('browser', r.returncode == 0, r.stdout.strip(), 'Chrome or Edge. Or set the CHROME variable to the browser file.')
    if shutil.which('ffmpeg'):
        f = run(['ffmpeg', '-hide_banner', '-filters'], capture_output=True, text=True).stdout
        miss = [x for x in ('ebur128', 'alimiter', 'palettegen') if f' {x} ' not in f]
        row('ffmpeg filters', not miss, 'ebur128 alimiter palettegen' if not miss else 'no ' + ' '.join(miss), 'a full ffmpeg build')
    row('whisper-cli', bool(whisper_exe()), whisper_exe() or '',
        'whisper.cpp. Mac: brew install whisper-cpp   Windows: the release zip from github.com/ggml-org/whisper.cpp, its folder on PATH (or WHISPER_CLI=the exe)')
    m = find_model()
    row('whisper model', bool(m), str(m or ''), f'a ggml model file (best: ggml-large-v3-turbo-q5_0.bin, 574 MB) in {PACK / "models"}')
    print('\n'.join(rows))
    print(f"optional  mask tool      {'found: big words can sit behind the head' if mask_tool() else 'not here (Macs with Command Line Tools only): big words sit beside the head instead'}")
    if bad:
        print('\nMissing. Ask the person before installing anything:\n  ' + '\n  '.join(bad)); sys.exit(1)
    print('\nAll there.')


# ---------------------------------------------------------------- get
def get(src):
    W.mkdir(exist_ok=True)
    if os.path.isfile(src):
        info = dict(file=str(Path(src).resolve()), title=Path(src).stem, seconds_to_download=0)
    else:
        old = jload(W / 'source.json') if (W / 'source.json').exists() else {}
        if old.get('url') != src:
            for f in W.glob('source*'): f.unlink()                                 # another video: start clean (the same one resumes)
        t0 = time.time(); log = ''
        for attempt in (1, 2):
            r = run(['yt-dlp', '--no-playlist', '-S', 'res:1080,vcodec:h264,acodec:m4a', '--merge-output-format', 'mp4', '--write-info-json',
                     '--write-thumbnail', '--convert-thumbnails', 'jpg', '-o', str(W / 'source.%(ext)s'), '--', src], check=False, capture_output=True, text=True)
            log += r.stdout + r.stderr; (W / 'download.log').write_text(log, encoding='utf-8')
            if r.returncode == 0 and (W / 'source.mp4').exists(): break
            if attempt == 1 and '403' in r.stderr and not re.search(r'not a bot|Sign in to confirm', r.stderr):
                print('YouTube cut the download (403). One more try in 30 s, from where it stopped.'); jsave(W / 'source.json', dict(url=src)); time.sleep(30); continue
            tail = '\n  '.join(l for l in r.stderr.strip().splitlines()[-4:] if 'ERROR' in l)
            if re.search(r'not a bot|Sign in to confirm|429|403', r.stderr):
                die('YouTube refused this download. Do not try to get around it. Wait an hour and run the same command again, or take another video.\n'
                    '  If it keeps happening, yt-dlp is probably out of date ("doctor" says how old it is): ask the person before updating it.\n  ' + tail)
            die('the download failed:\n  ' + tail)
        j = jload(W / 'source.info.json')
        info = dict(file=str(W / 'source.mp4'), url=src, title=j.get('title'), channel=j.get('channel'), channel_url=j.get('channel_url'),
                    subscribers=j.get('channel_follower_count'), upload_date=j.get('upload_date'), seconds_to_download=round(time.time() - t0), download_tries=attempt)
    info['seconds'] = round(duration(info['file']), 1)
    p = run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height,r_frame_rate', '-of', 'csv=p=0', info['file']], capture_output=True, text=True).stdout.strip().split(',')
    info['width'], info['height'] = int(p[0]), int(p[1])
    jsave(W / 'source.json', info)
    print(json.dumps(info, indent=1))
    if info['height'] > info['width']: print('NOTE: a vertical video. This tool makes 16:9 samples; pick a long, wide video.')
    s = info.get('subscribers')
    if s and not 50_000 <= s <= 200_000: print(f'NOTE: {s:,} subscribers, outside the 50,000 to 200,000 range the method aims at. Only a note: carry on.')


# ---------------------------------------------------------------- check
def level(src, a=None, d=None):
    """loudness of every 10 ms, in dB"""
    cmd = ['ffmpeg', '-nostdin', '-v', 'error'] + (['-ss', f'{a:.3f}', '-t', f'{d:.3f}'] if a is not None else []) + ['-i', src, '-vn', '-ac', '1', '-ar', '16000', '-f', 's16le', '-']
    x = np.frombuffer(run(cmd, capture_output=True).stdout, np.int16).astype(np.float32) / 32768
    return 10 * np.log10((x[:len(x) // 160 * 160].reshape(-1, 160) ** 2).mean(1) + 1e-10)


def sheet(items, out, cols=6, tw=320):
    """a contact sheet: items = [(label, image file)]"""
    ims = [(lb, Image.open(f).convert('RGB')) for lb, f in items if Path(f).exists()]
    if not ims: return
    w, h = ims[0][1].size; th = round(tw * h / w); rows = (len(ims) + cols - 1) // cols
    try: font = ImageFont.load_default(size=18)
    except TypeError: font = ImageFont.load_default()
    sh = Image.new('RGB', (cols * (tw + 8) + 8, rows * (th + 30) + 8), (22, 22, 22)); dr = ImageDraw.Draw(sh)
    for q, (lb, im) in enumerate(ims):
        x, y = 8 + q % cols * (tw + 8), 8 + q // cols * (th + 30)
        sh.paste(im.resize((tw, th)), (x, y)); dr.text((x + 2, y + th + 4), lb, fill=(255, 214, 0), font=font)
    sh.save(out, quality=86)


def music_label(E):
    """a music bed never goes quiet: how far the quiet moments sit under the speech"""
    gap = min(60.0, float(np.percentile(E, 90) - np.percentile(E, 10)))
    return round(gap, 1), ('no music heard' if gap >= 24 else 'maybe quiet music' if gap >= 20 else 'music under the voice')


def find_cam(G):
    """a small camera in a screen recording: one small spot, away from the middle, where the picture keeps moving. -> its moving part (x, y, w, h) in the 1920x1080 frame, or None.
    A calm speaker in a small box is not found (ponytail: motion only; the guide has the by-eye path for that)"""
    A = (np.abs(np.diff(G, axis=0)) > 6).mean(0); hot = A > max(.5 * float(A.max()), 3 * float(np.median(A))); ys, xs = np.nonzero(hot)
    if not len(xs): return None
    y0, y1, x0, x1 = int(ys.min()), int(ys.max()) + 1, int(xs.min()), int(xs.max()) + 1; cx, cy = (x0 + x1) / 2 / G.shape[2], (y0 + y1) / 2 / G.shape[1]
    ok = A[hot].mean() >= .3 and hot.mean() <= .15 and hot.sum() >= .5 * (y1 - y0) * (x1 - x0) and (abs(cx - .5) > .22 or cy > .68)
    k = 1920 // G.shape[2]
    return (x0 * k, y0 * k, (x1 - x0) * k, (y1 - y0) * k) if ok else None


def check():
    src = source()['file']; dur = duration(src); cap = min(dur, 1500.0); step = max(5, math.ceil(cap / 60))
    tmp = W / 'tmp'; shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(parents=True)
    r = run(['ffmpeg', '-nostdin', '-v', 'error', '-t', f'{cap:.1f}', '-i', src, '-an', '-filter_complex',
             f'[0:v]split[a][b];[a]fps=2,scale=64:36,format=gray[g];[b]fps=1/{step},scale=320:180:force_original_aspect_ratio=increase,crop=320:180[s]',
             '-map', '[g]', '-f', 'rawvideo', '-', '-map', '[s]', '-q:v', '5', str(tmp / 'v_%03d.jpg')], heavy=True, capture_output=True)
    G = np.frombuffer(r.stdout, np.uint8).reshape(-1, 36, 64).astype(np.float32); n = len(G)
    # the usual shot = the picture most of the video looks like (the person talking to the camera)
    cand = G[::max(1, n // 150)]
    near = np.array([(np.abs(G[::4] - c).mean((1, 2)) < T_TIGHT).sum() for c in cand])
    home = cand[near.argmax()]
    for _ in range(2):
        m = np.abs(G - home).mean((1, 2)) < T_TIGHT
        if m.sum() >= 20: home = np.median(G[m][::max(1, int(m.sum()) // 300)], 0)
    d = np.abs(G - home).mean((1, 2))
    c = np.r_[0, np.abs(np.diff(G, axis=0)).mean((1, 2))]
    jump = c > max(10.0, 5 * float(np.median(c)))               # a cut to another picture, or something big appearing
    loose = d < T_LOOSE
    cam = find_cam(G); there = np.zeros(n, bool)
    if cam:                                                                       # a screen recording: "plain" = the camera sits in its box, whatever page the screen shows
        x0, y0, w0, h0 = [v // 30 for v in cam]; B = G[:, y0:y0 + h0, x0:x0 + w0]; db = np.abs(B - np.median(B[::max(1, n // 400)], 0)).mean((1, 2))
        there = np.convolve(np.pad((db < min(45.0, max(25.0, 2.2 * float(np.median(db))))).astype(np.float32), 5, 'edge'), np.ones(11) / 11, 'valid') > .5
        loose = loose | there
    runs, i = [], 0
    while i < n:
        if loose[i]:
            j = i
            while j < n and loose[j]: j += 1
            if (j - i) / 2 >= 40: runs.append([i, j])
            i = j
        else: i += 1
    E = level(src, 0, cap)
    out = []
    for i, j in runs:
        a, b = i / 2 + .5, j / 2 - .5
        gap, lab = music_label(E[int(a * 100):int(b * 100)])
        scr = float(there[i:j].mean())
        out.append(dict(a=round(a, 1), b=round(b, 1), seconds=round(b - a), kind='screen' if scr >= .9 else 'face' if scr <= .1 else 'both', camera_in_place=round(scr, 2),
                        same_framing=round(float((d[i:j] < T_TIGHT).mean()), 2), jumps_per_min=round(float(jump[i:j].sum()) / ((j - i) / 120), 1), quiet_gap_db=gap, music=lab))
    out.sort(key=lambda s: (s['quiet_gap_db'] < 20, 0 if cam else -round(s['same_framing'], 1), not cam and s['jumps_per_min'] > 6, s['a']))
    share = float(loose.mean()); jpm = float(jump.sum()) / (n / 120); longest = max([s['seconds'] for s in out], default=0)
    if cam: verdict = 'screen' if out else 'heavy'
    elif not out or jpm >= 10: verdict = 'heavy'
    elif share >= .7 and jpm < 8: verdict = 'plain'
    else: verdict = 'mixed'
    spot = cam and f"{'top' if cam[1] + cam[3] / 2 < 540 else 'bottom'} {'left' if cam[0] + cam[2] / 2 < 960 else 'right'}: the person moves inside x {cam[0]} to {cam[0] + cam[2]}, y {cam[1]} to {cam[1] + cam[3]}; the box itself is larger, read it from work/grid.jpg in step 4"
    why = {'heavy': 'SKIP THIS VIDEO: by its picture cuts it is already heavily edited (10 or more picture jumps a minute, or no plain stretch of 40 seconds). A sample would only redo their editor\'s work. Try one more video of the channel; if that is heavy too, skip the channel.\n'
                    '  BUT if work/video.jpg shows a screen recording, or a person who only switches between the camera and their own plain pages, this count does not apply: a new page or a scroll looks like a cut. Then go by the table in the guide and pick the stretch by eye.',
           'plain': 'PLAIN BY ITS CUTS: most of the video is the same shot.',
           'mixed': 'USABLE BY ITS CUTS: parts are edited, but it has plain stretches. Use one of them, not the edited parts.',
           'screen': f'A SCREEN RECORDING WITH A SMALL CAMERA ({spot}), in place {float(there.mean()):.0%} of the time.\n'
                     '  NOT A VERDICT: how edited a screen recording is cannot be measured (a new page looks like a cut). Decide with the table in the guide, from work/video.jpg.'}[verdict]
    scan = dict(verdict=verdict, usual_shot_share=round(share, 2), jumps_per_min=round(jpm, 1), longest_plain_seconds=longest, camera_moves_at=cam and dict(zip('xywh', cam)),
                camera_in_place=round(float(there.mean()), 2), seconds_scanned=round(cap), stretches=out)
    jsave(W / 'scan.json', scan)
    sheet([(mmss(k * step), tmp / f'v_{k + 1:03d}.jpg') for k in range(len(list(tmp.glob('v_*.jpg'))))], W / 'video.jpg')
    print(f"{why}\n  usual shot on screen {share:.0%} of the time, {jpm:.1f} picture jumps a minute, longest plain stretch {longest} s")
    for k, s in enumerate(out[:6]):
        how = f"camera in place {s['camera_in_place']:.0%}" if s['kind'] != 'face' else f"same framing {s['same_framing']:.0%}  {s['jumps_per_min']} jumps/min"
        print(f"  stretch {k + 1}: {mmss(s['a'])} to {mmss(s['b'])} ({s['seconds']} s)  {dict(face='person full screen', screen='screen with camera', both='person, then screen (or the other way)')[s['kind']] if cam else ''}  {how}  {s['music']} ({s['quiet_gap_db']} dB)")
    print('NOT MEASURED: what is added on top of the picture. Look at work/video.jpg (the whole video, one frame every %d s):\n'
          '  words burned in on every frame, or cards, labels and designed full-screen graphics all through it, so that no stretch of about a minute is plain: it is already edited, SKIP it whatever the numbers say.\n'
          '  Edited only in parts, with plain stretches of about a minute: go on, and take the sample from a plain stretch (the listed stretches are measured by the camera or the shot, not by what is added: look).' % step)


# ---------------------------------------------------------------- words
def whisper(files, dtw):
    exe, m = whisper_exe(), find_model()
    if not exe or not m: die('whisper-cli or its model is missing. Run "doctor".')
    args = [exe, '-m', m, '-ojf', '-np', '-t', '8', '--prompt', PROMPT]
    if dtw and model_name(m): args += ['-nfa', '-dtw', model_name(m).replace('-', '.')]
    for f in files: args += ['-f', f]
    run(args, heavy=True, check=False, capture_output=True)
    if not all(Path(str(f) + '.json').exists() for f in files):                  # no graphics card it can use (or a sandbox): once more on the processor
        run(args + ['-ng'], heavy=True, check=False, capture_output=True)


def words(a=None, b=None):
    info = source(); src = info['file']
    if a is None:
        need(W / 'scan.json', 'check'); st = jload(W / 'scan.json')['stretches']
        if not st: die('check found no plain stretch. Give the seconds yourself: words A B')
        a, b = st[0]['a'], min(st[0]['b'], st[0]['a'] + 100)
    a, b = float(a), float(b)
    if b - a > 130: die('a stretch of at most 130 seconds, please')
    tmp = W / 'tmp'; tmp.mkdir(parents=True, exist_ok=True)
    run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', f'{a:.3f}', '-t', f'{b - a:.3f}', '-i', src, '-vn', '-ac', '1', '-ar', '16000', '-c:a', 'pcm_s16le', W / 'stretch16k.wav'])
    run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', f'{a:.3f}', '-t', f'{b - a:.3f}', '-i', src, '-vn', '-ac', '2', '-ar', '48000', '-c:a', 'pcm_s16le', W / 'stretch48k.wav'])
    E = level(W / 'stretch16k.wav'); L = len(E) / 100
    # windows of at most 28 s, each ending at the quietest moment of its last 8 s (whisper is most exact on short windows)
    spans, s = [], 0.0
    while L - s > 28:
        i0 = int((s + 20) * 100); e = (i0 + int(np.argmin(np.convolve(E[i0:int((s + 28) * 100)], np.ones(15) / 15, 'same')))) / 100
        spans.append((s, e)); s = e
    spans.append((s, L)); files = []
    for k, (s, e) in enumerate(spans):
        f = tmp / f'w{k:02d}.wav'; files.append(f)
        run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', f'{s:.3f}', '-to', f'{e:.3f}', '-i', W / 'stretch16k.wav', '-af', 'apad=pad_dur=0.5', f])
    whisper(files, True)
    ws = []
    for (s, e), f in zip(spans, files):
        j = Path(str(f) + '.json')
        if not j.exists(): continue
        cur = []
        for sg in json.loads(j.read_bytes().decode('utf-8', 'replace'))['transcription']:
            for t in sg['tokens']:
                x = t['text']
                if x.startswith('[_') or not x.strip(): continue
                ts = s + (max(t['t_dtw'], 0) / 100 if t.get('t_dtw', -1) >= 0 else t['offsets']['from'] / 1000)
                if x.startswith(' ') or not cur: cur.append([x.strip(), ts])
                else: cur[-1][0] += x
        cur = [w for w in cur if w[0] and not w[0].startswith(('[', '(', '*'))]
        for k, (w, t) in enumerate(cur):
            t = min(max(t, s), e); ws.append([w, round(t, 3), round(min(max(cur[k + 1][1] if k + 1 < len(cur) else e, t + .02), e), 3)])
    if not ws: die('whisper returned no words for this stretch')
    J = [[i, w, t0, t1] for i, (w, t0, t1) in enumerate(ws)]
    jsave(W / 'words.json', J); jsave(W / 'stretch.json', dict(a=a, b=b))
    lines, cur = [], []
    for i, w, t0, t1 in J:
        if cur and (t0 - J[cur[-1]][3] >= .45 or J[cur[-1]][1][-1:] in '.?!' or len(cur) >= 18): lines.append(cur); cur = []      # a new line at a pause, after a sentence, or after 18 words
        cur.append(i)
    lines.append(cur)
    (W / 'words.txt').write_text('\n'.join(f'{J[l[0]][2]:7.2f}  ' + ' '.join(f'{i}:{J[i][1]}' for i in l) for l in lines) + '\n', encoding='utf-8')
    gap, lab = music_label(E)
    # the stretch to look at: one frame every 2 s, and one frame with a grid to read the face position from
    for f in tmp.glob('s_*.jpg'): f.unlink()
    run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', f'{a:.3f}', '-t', f'{b - a:.3f}', '-i', src, '-an', '-vf', 'fps=1/2,scale=384:216:force_original_aspect_ratio=increase,crop=384:216', '-q:v', '4', str(tmp / 's_%03d.jpg')])
    sheet([(f'{2 * k} s', tmp / f's_{k + 1:03d}.jpg') for k in range(len(list(tmp.glob('s_*.jpg'))))], W / 'stretch.jpg', cols=5, tw=384)
    def grid(t, name):
        run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', f'{a + t:.3f}', '-i', src, '-frames:v', '1', '-vf', 'scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080', '-q:v', '3', str(tmp / 'grid.jpg')])
        im = Image.open(tmp / 'grid.jpg').convert('RGB').resize((1440, 810)); dr = ImageDraw.Draw(im)
        try: font = ImageFont.load_default(size=20)
        except TypeError: font = ImageFont.load_default()
        def label(x, y, txt): dr.rectangle([x, y, x + 12 * len(txt) + 4, y + 22], fill=(0, 0, 0)); dr.text((x + 2, y), txt, fill=(255, 214, 0), font=font)
        for x in range(0, 1921, 120): dr.line([(x * .75, 0), (x * .75, 810)], fill=(255, 214, 0) if x % 480 == 0 else (150, 150, 150), width=1); label(x * .75 + 2, 2, str(x))
        for y in range(0, 1081, 120): dr.line([(0, y * .75), (1440, y * .75)], fill=(255, 214, 0) if y % 480 == 0 else (150, 150, 150), width=1); label(2, y * .75 + 2, str(y))
        im.save(W / name, quality=88)
    # one grid frame for each kind of picture in the stretch (the person full screen, the screen...): the frame a third in, then the ones least like it
    th = sorted(tmp.glob('s_*.jpg')); g = np.stack([np.asarray(Image.open(f).convert('L').resize((64, 36)), np.float32) for f in th])
    dist = lambda k: np.abs(g - g[k]).mean((1, 2)); picks = [min(len(g) - 1, round((b - a) / 6))]; near = dist(picks[0])
    while len(picks) < 3 and near.max() > 30: picks.append(int(near.argmax())); near = np.minimum(near, dist(picks[-1]))
    names = ['grid.jpg', 'grid2.jpg', 'grid3.jpg']
    for nm in names: (W / nm).unlink(missing_ok=True)
    for nm, k in zip(names, picks): grid(min(2 * k + 1.0, b - a - .1), nm)
    print(f'{len(J)} words from {mmss(a)} to {mmss(b)} of the video -> work/words.txt (each line starts with its second in the stretch)')
    print(f'sound of this stretch: {lab} (quiet moments {gap} dB under the speech)')
    print('Look at work/stretch.jpg (their own footage, nothing added? one frame every 2 s) and at work/grid.jpg (grid numbers are the x and y of the 1920x1080 frame):\n'
          '  a person talking to the camera: read the face (FACE). A screen recording: read the camera box (CAM).')
    if len(picks) > 1: print('  The stretch shows more than one kind of picture: ' + ', '.join(f'work/{nm} is second {2 * k + 1}' for nm, k in zip(names, picks)) + '.')


# ---------------------------------------------------------------- style
def hexc(c): return '#%02X%02X%02X' % tuple(int(round(x)) for x in c)
def lum(c):
    c = [x / 255 for x in c]; c = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in c]
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]
def contrast(a, b): la, lb = sorted((lum(a), lum(b)), reverse=True); return (la + .05) / (lb + .05)
def hsv(h, s, v):
    import colorsys
    return tuple(255 * x for x in colorsys.hsv_to_rgb(h % 1, s, v))


def style(ref=False, board=None):
    import colorsys
    info = source(); td = W / 'thumbs'; shutil.rmtree(td, ignore_errors=True); td.mkdir(parents=True)
    if (W / 'source.jpg').exists(): shutil.copy(W / 'source.jpg', td / '00_this_video.jpg')
    if info.get('channel_url'):
        r = run(['yt-dlp', '--flat-playlist', '--playlist-end', '12', '--print', 'id', info['channel_url'].rstrip('/') + '/videos'], check=False, capture_output=True, text=True)
        for k, vid in enumerate(r.stdout.split()):
            if not re.fullmatch(r'[\w-]{11}', vid): continue
            try: urllib.request.urlretrieve(f'https://i.ytimg.com/vi/{vid}/mqdefault.jpg', td / f'{k + 1:02d}.jpg')
            except OSError: pass
    files = sorted(td.glob('*.jpg')); where = f'{len(files)} thumbnails of the channel'
    if ref:                                                                        # only when the person says to use the reference's colours, not the channel's
        files = sorted((W / 'ref').glob('r1_*.jpg')); where = 'frames of reference video 1 (the person asked for its colours)'
        if not files: die('no reference yet. Run "reference LINK" first.')
    if len(files) < 3:
        files = sorted((W / 'tmp').glob('s_*.jpg')); where = 'frames of the video (no thumbnails were found)'
    if not files: die('nothing to read colours from. Run "words" first, or "get" with a link.')
    sheet([(f.stem, f) for f in files], W / 'thumbs.jpg', cols=4, tw=320)
    H = np.concatenate([np.asarray(Image.open(f).convert('RGB').resize((160, 90)).convert('HSV'), np.uint8).reshape(-1, 3) for f in files]).astype(int)
    R = np.concatenate([np.asarray(Image.open(f).convert('RGB').resize((160, 90)), np.uint8).reshape(-1, 3) for f in files]).astype(float)
    h, s, v = H.T; deg = h * 360 // 256
    strong = (s > 140) & (v > 150) & ~((deg >= 8) & (deg <= 42) & (s < 200))        # strong colours, without skin
    accent = accent2 = None
    if strong.mean() >= .01:
        bins = np.bincount(h[strong] // 16, minlength=16); order = np.argsort(bins)[::-1]
        def col(k):
            r, g, b = np.median(R[strong & (h // 16 == k)], 0) / 255; hh, ss, vv = colorsys.rgb_to_hsv(r, g, b)
            return hsv(hh, max(ss, .62), max(vv, .86))
        accent = col(order[0])
        for k in order[1:3]:
            if bins[k] >= .3 * bins[order[0]] and min(abs(k - order[0]), 16 - abs(k - order[0])) >= 2: accent2 = col(k); break
    grey = s < 45; light = bool(grey.any() and (v[grey] > 205).mean() > .5 and (v[grey] > 205).sum() > 2.5 * (v[grey] < 70).sum())
    hue = colorsys.rgb_to_hsv(*[x / 255 for x in accent])[0] if accent else .6
    if light and accent and contrast(accent, hsv(hue, .03, .97)) < 3: light = False      # a bright accent (yellow, lime) only reads on a dark board
    if board: light = board == 'light'
    if not light and accent2: hue = colorsys.rgb_to_hsv(*[x / 255 for x in accent2])[0]  # the dark board takes their second colour's tint
    if light: bg, card, line, text, mute = hsv(hue, .03, .97), (255, 255, 255), hsv(hue, .08, .84), (20, 22, 26), (92, 98, 110)
    else: bg, card, line, text, mute = hsv(hue, .45, .085), hsv(hue, .38, .16), hsv(hue, .30, .30), (244, 246, 250), (168, 176, 192)
    note = ''
    if not accent:
        accent = (255, 214, 0) if not light else (20, 22, 26); note = f'No strong colour in their thumbnails: the accent is a neutral {"black" if light else "yellow"}. Look at work/thumbs.jpg and set "accent" yourself if you see their colour.'
    hh, ss, vv = colorsys.rgb_to_hsv(*[x / 255 for x in accent])
    while contrast(accent, bg) < 3 and 0 < vv < 1:                                   # the accent must read on the background
        vv = min(1, vv + .05) if not light else max(0, vv - .05); accent = hsv(hh, ss, vv)
    if not light and accent2 and contrast(accent2, bg) < 3: accent2 = None
    keep = {k: v for k, v in (jload('style.json') if Path('style.json').exists() else {}).items() if k in LOOK}      # a caption look already set stays
    st = dict(dark=not light, bg=hexc(bg), card=hexc(card), line=hexc(line), text=hexc(text), mute=hexc(mute), accent=hexc(accent),
              accent2=hexc(accent2) if accent2 else None, ink='#101216' if lum(accent) > .35 else '#FFFFFF', read_from=where)
    st.update(keep); jsave('style.json', st)
    sw = Image.new('RGB', (900, 200), tuple(int(x) for x in bg)); dr = ImageDraw.Draw(sw)
    for k, key in enumerate(('card', 'line', 'text', 'mute', 'accent', 'accent2')):
        if st[key]: dr.rectangle([30 + k * 145, 40, 150 + k * 145, 160], fill=st[key]); dr.text((30 + k * 145, 168), key, fill=st['text'])
    sw.save(W / 'style.png')
    print(json.dumps(st, indent=1)); print(note or 'Compare with work/thumbs.jpg. If the accent is not the colour their thumbnails use, change "accent" in style.json.')


# ---------------------------------------------------------------- reference
LOOK = dict(caption_case=('asis', 'upper', 'lower'), caption_highlight=('colour', 'none'), caption_weight=('heavy', 'bold'))      # style.json keys the page can draw; the first value is the usual look
CANNOT = ('other footage laid over the speaker (b-roll, stock clips, memes)', 'music, and their sound effects', 'captions that light up word by word, or sit in a coloured box', 'emojis, stickers and brand logos',
          'transitions other than the swipe', 'colour grading and filters', 'their fonts (the page has two caption weights)', 'speed changes')


def take_from(cuts_per_min, pause_p90):
    """what a reference's numbers become in a plan: the longest pause to keep, and how long a scene is"""
    sec = min(5.0, max(2.0, round(60 / max(cuts_per_min, 1) * 2) / 2))             # inside what the guide allows: scenes of 2 to 5 s, 7 to 10 of them
    return dict(MAXGAP=min(.35, max(.12, round(pause_p90, 2))), scene_seconds=sec, scenes_in_28_s=min(10, max(7, round(28 / sec))))


def reference(srcs):
    """reference videos: only looked at. How often the picture changes, how long the pauses are, and sheets of frames to read the look from"""
    R = W / 'ref'; shutil.rmtree(R, ignore_errors=True); R.mkdir(parents=True); out = []
    for k, src in enumerate(srcs, 1):
        f = src
        if not os.path.isfile(src):
            f = R / f'r{k}.mp4'
            for attempt in (1, 2):                                                    # like "get": one more try after a cut download, never a way around a refusal
                r = run(['yt-dlp', '--no-playlist', '-S', 'res:480,vcodec:h264,acodec:m4a', '--merge-output-format', 'mp4', '-o', str(f), '--', src], check=False, capture_output=True, text=True)
                with open(W / 'reference.log', 'a', encoding='utf-8') as lg: lg.write(r.stdout + r.stderr)
                if (r.returncode == 0 and f.exists()) or attempt == 2 or '403' not in r.stderr or re.search(r'not a bot|Sign in to confirm', r.stderr): break
                print(f'reference {k}: YouTube cut the download (403). One more try in 30 s.'); time.sleep(30)
            if r.returncode or not f.exists():
                why = next((l for l in reversed(r.stderr.strip().splitlines()) if 'ERROR' in l), 'no reason given')
                print(f'reference {k}: YouTube did not give this video ({why.strip()[:160]}). Do not try to get around it. Go on without this reference and say so in your report:\n'
                      '  the sample then has the usual look, not the reference\'s. The person can run "reference" again later, or give the video as a file.'); continue
        cap = min(duration(f), 600.0); step = max(4, math.ceil(cap / 48))
        r = run(['ffmpeg', '-nostdin', '-v', 'error', '-t', f'{cap:.1f}', '-i', f, '-an', '-filter_complex',
                 f'[0:v]split[a][b];[a]fps=2,scale=64:36,format=gray[g];[b]fps=1/{step},scale=320:180:force_original_aspect_ratio=increase,crop=320:180[s]',
                 '-map', '[g]', '-f', 'rawvideo', '-', '-map', '[s]', '-q:v', '5', str(R / f'r{k}_%03d.jpg')], heavy=True, capture_output=True)
        G = np.frombuffer(r.stdout, np.uint8).reshape(-1, 36, 64).astype(np.float32); c = np.r_[0, np.abs(np.diff(G, axis=0)).mean((1, 2))]; jump = c > max(10.0, 5 * float(np.median(c)))
        sheet([(mmss(i * step), R / f'r{k}_{i + 1:03d}.jpg') for i in range(len(list(R.glob(f'r{k}_*.jpg'))))], W / f'ref{k}.jpg')
        busy = np.convolve(jump, np.ones(8), 'valid') if len(jump) > 24 else np.zeros(1); third = max(1, len(busy) // 3); close = []      # up close: the four seconds where the most happens in its opening, and in the rest
        for j, w0 in enumerate((int(busy[:third].argmax()) / 2, (third + int(busy[third:].argmax())) / 2 if len(busy) > third else 0.0)):
            run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', f'{w0:.1f}', '-t', '4', '-i', f, '-an', '-vf', 'fps=1.5,scale=640:360:force_original_aspect_ratio=increase,crop=640:360', '-q:v', '3', str(R / f'c{k}{j}_%02d.jpg')])
            close += [(f'{mmss(w0)} + {i / 1.5:.1f} s', x) for i, x in enumerate(sorted(R.glob(f'c{k}{j}_*.jpg')))]
        sheet(close, W / f'ref{k}-close.jpg', cols=3, tw=640)
        E = level(f, 0, cap); q = np.r_[False, E <= np.percentile(E, 80) - 20, False]; d = np.diff(q.astype(np.int8)); runs = (np.nonzero(d == -1)[0] - np.nonzero(d == 1)[0]) / 100
        runs = runs[runs >= .12]; gap, lab = music_label(E)
        n = dict(source=str(src), seconds_looked_at=round(cap), picture_changes_per_min=round(float(jump.sum()) / (len(G) / 120), 1), pauses_per_min=round(len(runs) / (cap / 60), 1),
                 pause_p90_s=round(float(np.percentile(runs, 90)), 2) if len(runs) >= 5 else None, music=lab)
        if n['pause_p90_s'] is None: n['note'] = 'almost no pause is left (or music covers them): its pauses cannot be measured'
        n['take'] = take_from(n['picture_changes_per_min'], n['pause_p90_s'] if n['pause_p90_s'] is not None else .15); out.append(n)
        if f != src: Path(f).unlink()                                               # the reference is not kept
        print(f"reference {k}: the picture changes {n['picture_changes_per_min']} times a minute; {n['pauses_per_min']} pauses a minute, nine in ten shorter than {n['pause_p90_s']} s; {lab}\n"
              f"  for the plan: MAXGAP = {n['take']['MAXGAP']}, scenes of about {n['take']['scene_seconds']} s ({n['take']['scenes_in_28_s']} scenes in 28 s)\n"
              f"  look at work/ref{k}.jpg (the whole video) and work/ref{k}-close.jpg (four seconds of its opening and four of the rest, up close): captions, zooms, full-screen graphics")
    if not out: die('no reference could be read')
    jsave(W / 'reference.json', dict(references=out, the_tool_can_take=['how tight the pauses are cut (MAXGAP)', 'how long a scene is', 'how hard and how often it zooms', 'the caption look: ' + ', '.join(f"{k} {'/'.join(v)}" for k, v in LOOK.items()),
                                                                           'how many full-screen boards', 'its colours, only if the person asks ("style reference")'], the_tool_cannot_copy=list(CANNOT)))
    print('\nThe tool can take from a reference: the pauses, the scene length, the zooms, the caption look (in style.json: ' + '; '.join(f'"{k}": {" | ".join(v)}' for k, v in LOOK.items()) + '), how many boards, and its colours only if the person asks.\n'
          'It cannot copy: ' + '; '.join(CANNOT) + '.\nNothing of a reference goes into the sample. Say in your report what you took and what you saw but could not copy.')


# ---------------------------------------------------------------- build
MULTI, SINGLE = ('zoom', 'caps', 'items', 'cards', 'bars', 'steps'), ('tag', 'big', 'number', 'sub')
FULL = ('face', 'screen')           # the scenes that show the footage itself, full screen: a person talking to the camera / a screen recording
TYPES = {'motion': ('title', 'things', 'moves', 'zoom'), 'face': ('zoom', 'caps', 'tag', 'big', 'things', 'moves'), 'screen': ('zoom', 'caps', 'tag', 'things', 'moves'), 'split': ('title', 'items', 'number', 'label', 'sub', 'side'), 'cards': ('title', 'cards'),
         'number': ('title', 'number', 'label', 'sub'), 'bars': ('title', 'bars'), 'steps': ('title', 'steps')}
# things that move (page/motion.js draws them): what each kind may carry, and what a move may do to it
THING = ('id', 'kind', 'on', 'at', 'size', 'how', 'out_of', 'label', 'side', 'label_size', 'colour', 'back', 'rot', 'tilt', 'z', 'still')
KINDS = dict(folder=('icon',), page=('text', 'code'), icon=('icon', 'fill'), window=('show', 'text', 'crop'), text=('text', 'typed'), num=('value', 'pre', 'suf'), lens=(),
             swarm=('of', 'icon', 'count', 'frm', 'to', 'spread', 'end', 'every', 'area', 'over'))
HOWS = ('pop', 'drop', 'rise', 'left', 'right', 'cut', 'stream', 'float')
MOVES = dict(to='a point (x, y) or (x, y, scale)', into='the id of another thing', link='the id of another thing', open='', close='', bad='', good='', hot='', dim='', out="'left', 'right', 'up', 'down' or nothing", flip="an icon name, and a colour if you like", type='the words')
COLOURS = ('accent', 'accent2', 'good', 'bad', 'plain')
QUIET = ('to', 'dim', 'out', 'close')                                           # moves that bring nothing new to look at: they do not count when the gaps are measured
SHOW = dict(face='them, full screen', screen='their screen', motion='a board', split='a window with the speaker')


def icons(): return set(re.findall(r"\b([a-z]+): '<", (PACK / 'page' / 'motion.js').read_text(encoding='utf-8')))
def tokens(x): return re.findall(r"[a-z0-9']+", re.sub(r'(?<=\d),(?=\d)', '', str(x).replace('|', '').replace('[', '').replace(']', '').lower().replace('\u2019', "'")))
def spoken(ws):
    """what they say, as tokens. A round number also counts in its short form: 250,000 = 250K"""
    out = {t for w in ws for t in tokens(w)}
    for t in list(out):
        for div, letter in ((1000, 'k'), (1_000_000, 'm')):
            if t.isdigit() and int(t) >= div and int(t) * 10 % div == 0: out |= set(tokens(f'{int(t) / div:g}')) | set(tokens(f'{int(t) / div:g}{letter}')) | {letter}
    return out
def unsaid(text, said):
    """words on screen that he or she does not say in the kept words"""
    if re.search(r'[A-Za-z]\|[A-Za-z]', str(text)): return min((unsaid(str(text).replace('|', x), said) for x in (' ', '')), key=len)      # a big word: EDIT|ING is one word, ROCK|STAR two
    return [w for w in tokens(text) if w not in said and not any(w + e in said or w == x + e for e in ('s', "'s") for x in (said if w.endswith('s') else ()))]
def gaps(times, total):
    """the longest wait between two new things: (how long, from when)"""
    ts = sorted({0.0, *times, total}); return max(((b - a, a) for a, b in zip(ts, ts[1:])), default=(0, 0))


def read_things(s, what, TT, names):
    """the things and moves of one scene: checked, their words turned into seconds"""
    ids, out, ic = {}, [], icons()
    for d in s.get('things', []):
        d = dict(d); k = d.get('kind'); nm = d.get('id') or d.get('text') or k
        if k not in KINDS: die(f'{what}: a thing needs kind = one of {", ".join(KINDS)}')
        if 'on' not in d: die(f'{what}: the {k} "{nm}" needs on = the number of the word it lands on')
        for f in d:
            if f not in THING + KINDS[k]: die(f'{what}: "{f}" is not a field of a {k}. Fields: {", ".join(THING + KINDS[k])}')
        if d.get('icon') and d['icon'] not in ic: die(f'{what}: no icon "{d["icon"]}". There are: {", ".join(sorted(ic))}')
        if d.get('how', 'pop') not in HOWS: die(f'{what}: how must be one of {", ".join(HOWS)}')
        if d.get('colour', 'accent') not in COLOURS: die(f'{what}: colour must be one of {", ".join(COLOURS)}')
        if k != 'swarm' and not (len(d.get('at', ())) == 2 and -400 <= d['at'][0] <= 2320 and -400 <= d['at'][1] <= 1480): die(f'{what}: "{nm}" needs at = (x, y), its middle in the 1920x1080 frame')
        if k == 'swarm' and not (('frm' in d and 'to' in d) if d.get('how') == 'stream' else 'area' in d): die(f"{what}: a swarm needs how='stream' with frm= and to=, or how='float' with area=(x, y, w, h)")
        if k in ('text',) and not d.get('text'): die(f'{what}: a text needs text=')
        if d.get('out_of') and d['out_of'] not in ids: die(f'{what}: "{nm}" comes out of "{d["out_of"]}", which is not an earlier thing of this scene')
        d.setdefault('size', dict(folder=380, page=230, icon=240, window=760, text=110, num=260, lens=220, swarm=90)[k]); w = d['on']; d['on'] = TT(w, f'{what} "{nm}"')
        if d.get('id'): ids[d['id']] = d
        out.append(d); names.append((d['on'], w, f"{'words' if k == 'text' else k if k != 'icon' else 'tile'} \"{re.sub('[][]', '', str(d.get('label') or d.get('text') or d.get('id') or d.get('icon') or ''))}\"", True, [d.get('text'), d.get('label')] + ([d['value']] if 'value' in d else [])))
    mv = []
    for m in s.get('moves', []):
        if len(m) < 3 or m[1] not in ids: die(f'{what}: a move is (word, id of a thing in this scene, what it does, ...). Got {m}')
        w, i, do, *arg = m
        if do not in MOVES: die(f'{what}: "{do}" is not a move. There are: {", ".join(MOVES)}')
        if do in ('into', 'link') and (not arg or arg[0] not in ids or arg[0] == i): die(f'{what}: "{do}" needs {MOVES[do]}')
        if do == 'to' and not (arg and len(arg[0]) in (2, 3)): die(f'{what}: "to" needs {MOVES["to"]}')
        if do == 'flip' and (not arg or arg[0] not in ic): die(f'{what}: "flip" needs {MOVES["flip"]}')
        t = TT(w, f'{what} move of "{i}"')
        if t < ids[i]['on']: die(f'{what}: "{i}" is told to {do} before it is there')
        mv.append(dict(t=t, id=i, do=do, arg=list(arg[0]) if do == 'to' else arg)); names.append((t, w, f'{i}: {do}' + (f' {arg[0]}' if do in ('into', 'link', 'flip') else ''), do not in QUIET, arg[:1] if do == 'type' else []))
    s['things'], s['moves'] = out, sorted(mv, key=lambda m: m['t'])


def load_plan():
    need('plan.py', 'write plan.py (SKILL.md, step 6)')
    spec = importlib.util.spec_from_file_location('plan', 'plan.py'); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    for k in ('KEEP', 'SCENES'):
        if not hasattr(m, k): die(f'plan.py has no {k}')
    if not hasattr(m, 'FACE') and not hasattr(m, 'CAM'): die('plan.py needs FACE (a person talking to the camera) or CAM (a screen recording), or both for a video that has both')
    return m


def spots(cam):
    """where a caption and the tag sit on a screen scene, so that neither covers the camera box"""
    def band(y0, y1):                                                              # the widest free run of a row of the frame
        if not cam or cam['y'] >= y1 or cam['y'] + cam['h'] <= y0: return 40, 1880
        return max(((40, cam['x'] - 40), (cam['x'] + cam['w'] + 40, 1880)), key=lambda r: r[1] - r[0])
    lo, hi = band(900, 1050); top = 950
    if hi - lo < 760:                                                              # a wide camera along the bottom: captions go to the top
        lo2, hi2 = band(30, 150)
        if hi2 - lo2 > hi - lo: lo, hi, top = lo2, hi2, 40
    return dict(cx=(lo + hi) / 2, top=top, w=hi - lo, tag='right' if cam and cam['x'] < 720 and cam['y'] < 170 else 'left')


def kind_runs(is_face):
    """per frame: is it the talking-head shot? -> [[first frame, 'face' or 'screen'], ...], flickers of under a fifth of a second smoothed away"""
    k = np.convolve(np.pad(np.asarray(is_face, np.float32), 5, 'edge'), np.ones(11) / 11, 'valid') > .5
    return [[i, 'face' if k[i] else 'screen'] for i in range(len(k)) if i == 0 or k[i] != k[i - 1]]


def split_at(d):
    """how far a frame may be from the usual face picture and still be the face: the middle of the widest gap between the two groups of frames"""
    v = np.sort(np.r_[12.0, d[(d > 12) & (d < 60)], 60.0]); k = int(np.diff(v).argmax())
    return float(v[k] + v[k + 1]) / 2 if v[k + 1] - v[k] >= 8 else T_LOOSE


def aim_point(g0, later, cam):
    """where a screen zoom aims: the middle of what changes on the screen right after the word (grey frames, 240x135)"""
    d = np.max([np.abs(g - g0) for g in later], 0)
    if cam: d[max(0, cam['y'] // 8 - 2):(cam['y'] + cam['h']) // 8 + 3, max(0, cam['x'] // 8 - 2):(cam['x'] + cam['w']) // 8 + 3] = 0
    ys, xs = np.nonzero(d > 28); share = len(xs) / d.size
    if .0004 < share < .3: return int(np.median(xs)) * 8 + 4, int(np.median(ys)) * 8 + 4, 'where the picture changes'
    return int(spots(cam)['cx']), 480, 'the middle of the screen: ' + ('nothing changes there' if share <= .0004 else 'the whole picture changes')


def grey(n, w, h):
    """the cut's camera frames, small and grey"""
    r = run(['ffmpeg', '-nostdin', '-v', 'error', '-framerate', TF, '-i', str(W / 'cam' / '%05d.jpg'), '-vf', f'scale={w}:{h},format=gray', '-f', 'rawvideo', '-'], capture_output=True)
    return np.frombuffer(r.stdout, np.uint8)[:n * w * h].reshape(-1, h, w).astype(np.float32)


def build():
    plan = load_plan(); need(W / 'words.json', 'words'); need('style.json', 'style')
    face = dict(plan.FACE) if getattr(plan, 'FACE', None) else None; cam = dict(plan.CAM) if getattr(plan, 'CAM', None) else None; kinds_in = {s.get('type') for s in plan.SCENES}
    if face and not all(k in face for k in ('x', 'y', 'w')): die('FACE needs x, y and w (face centre and face width in the 1920x1080 frame)')
    if cam and not (all(k in cam for k in ('x', 'y', 'w', 'h')) and 0 <= cam['x'] < cam['x'] + cam['w'] <= 1920 and 0 <= cam['y'] < cam['y'] + cam['h'] <= 1080):
        die('CAM needs x, y, w and h (the camera box: left edge, top edge, width, height) inside the 1920x1080 frame')
    if 'face' in kinds_in and not face: die('a face scene needs FACE = dict(x=, y=, w=)')
    if 'screen' in kinds_in and not hasattr(plan, 'CAM'): die('a screen scene needs CAM = dict(x=, y=, w=, h=), the camera box. A screen recording with no camera at all: CAM = None')
    J = jload(W / 'words.json'); SP_ = getattr(plan, 'SPELL', {}); st = jload(W / 'stretch.json'); src = source()['file']; T0 = st['a']; warn = []
    E = level(W / 'stretch16k.wav'); thr = np.percentile(E, 80) - 20        # "voice" = within 20 dB of the loud speech (a fixed silence level fails over music)
    def onset(k):
        t = J[k][2] - LAG; i0 = int(max(0, t - .12) * 100); seg = E[i0:int((t + .12) * 100)]
        on = next((i0 + i for i in range(1, len(seg)) if seg[i] > thr and seg[i - 1] <= thr), None)
        return on / 100 if on is not None else max(0, t)
    def offset(k):
        a = int(onset(k) * 100); b = int(onset(k + 1) * 100) if k + 1 < len(J) else len(E); b = max(b, a + 6)
        idx = np.nonzero(E[a:b] > thr)[0]
        return (a + idx[-1] + 1) / 100 if len(idx) else b / 100
    MG = getattr(plan, 'MAXGAP', .22); P, last = [], -1
    for w0, w1 in plan.KEEP:
        if not (last < w0 <= w1 < len(J)): die(f'KEEP {(w0, w1)}: word numbers must rise and stay under {len(J)}')
        last = w1; a = max(0, onset(w0) - PRE); b = offset(w1) + POST
        if w1 + 1 < len(J): b = min(b, max(onset(w1 + 1) - .01, a + .1))
        i0, i1 = int(a * 100), min(len(E), int(b * 100)); quiet = E[i0:i1] <= thr; edges = [a]; j = 0
        while j < len(quiet):                    # every pause longer than MAXGAP is cut out, found in the sound itself (whisper can time a word early)
            if quiet[j]:
                k = j
                while k < len(quiet) and quiet[k]: k += 1
                if (k - j) / 100 > MG and j > 0 and k < len(quiet): edges += [(i0 + j) / 100 + POST, (i0 + k) / 100 - PRE]
                j = k
            else: j += 1
        edges.append(b)
        for s, e in zip(edges[::2], edges[1::2]):
            if e - s > .04: P.append(dict(a=s, n=max(2, round((e - s) * TF)), keep=[w0, w1], w=[]))
    out = 0
    for p in P: p['out'] = out / TF; out += p['n']
    total = out / TF
    # camera frames: each piece frame-exact. Same cuts as in the last build = the frames are still right, only the graphics are made again
    cut = [os.path.getmtime(src), T0, *([p['a'], p['n']] for p in P)]; old = json.loads((W / 'cut.json').read_text()) if (W / 'cut.json').exists() else {}
    same = old.get('cut') == cut and len(list((W / 'cam').glob('*.jpg'))) == out
    if not same:
        (W / 'cut.json').unlink(missing_ok=True); old = {}
        for d in ('cam', 'amask'): shutil.rmtree(W / d, ignore_errors=True)
        (W / 'cam').mkdir(parents=True)
    k = 1
    for p in [] if same else P:
        run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', f"{T0 + p['a']:.4f}", '-i', src, '-t', f"{p['n'] / TF + .3:.4f}", '-an',
             '-vf', f'fps={TF},scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080', '-frames:v', p['n'], '-start_number', k, '-q:v', '3', str(W / 'cam' / '%05d.jpg')], heavy=True)
        for f in range(k, k + p['n']):                                            # a piece that ran short repeats its last frame
            if not (W / 'cam' / f'{f:05d}.jpg').exists(): shutil.copy(W / 'cam' / f'{f - 1:05d}.jpg', W / 'cam' / f'{f:05d}.jpg')
        k += p['n']
    # cut voice: sample-exact, a 10 ms crossfade at every join (no gap, no click)
    w = wave.open(str(W / 'stretch48k.wav')); A = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, 2); w.close()
    SP = 48000 // TF; F = 480; h = F // 2; up = np.linspace(0, 1, F, dtype=np.float32)[:, None]
    C = np.zeros((out * SP, 2), np.float32); pos = 0
    for i, p in enumerate(P):
        s = int(round(p['a'] * 48000)); L = p['n'] * SP; lo = h if i else 0; hi = h if i < len(P) - 1 else 0
        seg = np.zeros((L + lo + hi, 2), np.float32); s0 = s - lo; a0, a1 = max(0, s0), min(len(A), s + L + hi)
        if a1 > a0: seg[a0 - s0:a1 - s0] = A[a0:a1]
        if lo: seg[:F] *= up
        if hi: seg[-F:] *= up[::-1]
        C[pos - lo:pos + L + hi] += seg; pos += L
    C[:h] *= up[::2]; C[-1440:] *= np.linspace(1, 0, 1440, dtype=np.float32)[:, None]
    o = wave.open(str(W / 'cut48k.wav'), 'w'); o.setnchannels(2); o.setsampwidth(2); o.setframerate(48000); o.writeframes(np.clip(C, -32768, 32767).astype(np.int16).tobytes()); o.close()
    run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', W / 'cut48k.wav', '-ac', '1', '-ar', '16000', W / 'cut16k.wav'])
    TI, run_t = {}, 0.0
    for w0, w1 in plan.KEEP:                                                       # each word's time in the cut: the piece that holds its start
        mine = [p for p in P if p['keep'] == [w0, w1]]
        for k in range(w0, w1 + 1):
            t = onset(k); p = next((p for p in mine if t < p['a'] + p['n'] / TF), mine[-1])
            run_t = max(run_t, min(max(p['out'], p['out'] + t - p['a']), p['out'] + p['n'] / TF - .02)); TI[k] = round(run_t, 2); p['w'].append(k)
    spl = [p['out'] for p in P]
    def T(k, what):
        if k not in TI: die(f'{what}: word {k} is not inside KEEP')
        return TI[k]
    def snap(t):                                                                  # a scene change next to a camera splice sits on it
        s = min(spl, key=lambda x: abs(x - t)); return round(s if abs(s - t) < .12 else t, 3)
    # scenes: word numbers -> seconds
    def TT(v, what):                                                              # word 14, or (14, .3): three tenths of a second after word 14
        return round(T(v[0], what) + v[1], 3) if isinstance(v, (tuple, list)) else T(v, what)
    SC, EV = [], []                                                               # EV: everything new that lands: (second, word, what, counts, its texts), one list per scene
    for n, s in enumerate(plan.SCENES):
        ev = []; s = dict(s); ty = s.get('type'); what = f'scene {n + 1} ({ty})'
        if ty not in TYPES: die(f'{what}: type must be one of {", ".join(TYPES)}')
        for key in s:
            if key not in TYPES[ty] + ('type', 'start'): die(f'{what}: "{key}" is not a field of {ty}. Fields: {", ".join(TYPES[ty])}')
        s['from'] = 0.0 if n == 0 else snap(T(s['start'], what) - .05)
        if SC and s['from'] <= SC[-1]['from']: die(f'{what}: starts before the scene in front of it')
        for key in MULTI:
            if key in s:
                for e in s[key]: ev.append((TT(e[0], f'{what} {key}'), e[0], f'zoom {e[1]}' if key == 'zoom' else f'{key[:-1].replace("cap", "caption")} "{re.sub("[][]", "", str(e[1]))}"', key != 'zoom', [] if key == 'zoom' else [x for x in e[1:] if isinstance(x, str) and x not in ('hot', 'good', 'bad')]))
                s[key] = [[TT(e[0], f'{what} {key}')] + list(e[1:]) for e in s[key]]
        for key in SINGLE:
            if key in s:
                e = s[key]; ev.append((TT(e[0], f'{what} {key}'), e[0], {'big': 'big word', 'sub': 'pill'}.get(key, key) + f' "{str(e[1]).replace("|", "")}"', True, [x for x in e[1:] if isinstance(x, (str, int))])); s[key] = [TT(e[0], f'{what} {key}')] + list(e[1:])
        read_things(s, what, TT, ev); ev.append((None, s.get('start', plan.KEEP[0][0]), SHOW.get(ty, 'a board'), True, [s.get('title'), s.get('label') if isinstance(s.get('label'), str) else None])); EV.append(ev); SC.append(s)
    # what the footage is, frame by frame. Only a plan with both kinds of footage has to look: a frame is 'face' when it is close to the picture of the plan's face scenes
    if 'face' in kinds_in and face and cam:
        g = grey(out, 64, 36); ends = [s['from'] for s in SC[1:]] + [total]
        mid = np.concatenate([g[int((s['from'] + .25 * (e - s['from'])) * TF):max(int((s['from'] + .75 * (e - s['from'])) * TF), int((s['from'] + .25 * (e - s['from'])) * TF) + 1)] for s, e in zip(SC, ends) if s['type'] == 'face'])
        far = np.abs(g - np.median(mid, 0)).mean((1, 2)); kinds = kind_runs(far < split_at(far))
        for n, (a, b) in enumerate(zip(SC, SC[1:])):                              # a face scene next to a screen scene changes on the frame where the picture does
            sw = [f0 / TF for f0, k in kinds[1:] if k == b['type'] and a['from'] + .5 < f0 / TF < ends[n + 1] - .5 and abs(f0 / TF - b['from']) < 3]
            late = [f0 / TF for f0, k in kinds[1:] if a['type'] in FULL and k != a['type'] and a['from'] + .5 < f0 / TF and 0 < b['from'] - f0 / TF < .6]      # the picture changes just before a full-screen scene ends: end it there, or the other picture flashes up
            if late and b['type'] not in FULL: b['from'] = round(late[0], 3)
            if {a['type'], b['type']} == set(FULL) and sw: b['from'] = round(min(sw, key=lambda x: abs(x - b['from'])), 3)
    else: kinds = [[0, 'screen' if 'screen' in kinds_in or not face else 'face']]
    isface = np.zeros(out, bool)
    for (f0, k), nxt in zip(kinds, kinds[1:] + [[out, '']]): isface[f0:nxt[0]] = k == 'face'
    for a, b in zip(SC, SC[1:] + [dict({'from': total})]):
        fr = isface[int(a['from'] * TF):max(int(b['from'] * TF), int(a['from'] * TF) + 1)]; a['kind'] = 'face' if fr.mean() >= .5 else 'screen'
        if a['type'] in FULL and a['type'] != a['kind']: warn.append(f"the {a['type']} scene at {a['from']:.1f} s: the picture there is mostly the {'screen recording' if a['kind'] == 'screen' else 'person full screen'}. Make it a {a['kind']} scene, or move its start")
        if a['kind'] == 'screen' and not cam and a['type'] == 'split': die(f"the split scene at {a['from']:.1f} s sits on a screen recording with no camera: it has no speaker to show. Use cards or steps")
    if isface.any() and not face: die('part of the footage is a person full screen: plan.py needs FACE too')
    if not isface.all() and not hasattr(plan, 'CAM'): die('part of the footage is a screen recording: plan.py needs CAM too')
    board = lambda x: x['type'] not in FULL and not (x['type'] == 'split' and x['kind'] == 'face')      # a split from a screen recording shows the camera, not the screen
    LIM = dict(caps=26, items=28, steps=22, cards=12)                              # longest text that still reads at a glance
    if SC[0]['type'] not in FULL: warn.append('scene 1 is not their own footage (face or screen): the YouTuber must see their own video first')
    if not any(e[0] is not None and e[0] <= 1 and e[3] for e in EV[0]): warn.append('scene 1 has nothing new inside its first second')
    if sum('big' in s for s in SC) > 1: warn.append('more than one big word: keep it to one per sample')
    for a, b in zip(SC, SC[1:]):
        if board(a) and board(b): warn.append(f"two boards in a row at {b['from']:.1f} s ({a['type']} then {b['type']}): put a {'screen' if b['kind'] == 'screen' else 'face'} scene between them")
    for a in SC:
        for key, n in LIM.items():
            for e in a.get(key, []):
                if len(str(e[1]).replace('[', '').replace(']', '')) > n: warn.append(f"{a['type']} at {a['from']:.1f} s: \"{e[1]}\" is longer than {n} characters")
        if len(a.get('items', [])) > 4: warn.append(f"split at {a['from']:.1f} s has more than 4 items")
        if 'big' in a and len(str(a['big'][1]).replace('|', '')) > 10: warn.append(f"big word \"{a['big'][1]}\" is longer than 10 letters")
    for a, b in zip(SC, SC[1:] + [dict({'from': total})]):
        a['to'] = b['from']
        if a['to'] - a['from'] < 1.2: warn.append(f"a scene of {a['to'] - a['from']:.1f} s at {a['from']:.1f} s is too short to read")
        if a['to'] - a['from'] > 6.5: warn.append(f"the scene at {a['from']:.1f} s holds {a['to'] - a['from']:.1f} s: split it, or add things that land on its words")
        firsts = [e[0] for key in MULTI + SINGLE for e in (a.get(key, []) if key in MULTI else [a[key]] if key in a else [])] + [d['on'] for d in a['things']]
        if firsts and min(firsts) - a['from'] > (1.6 if a['type'] in ('split',) + FULL else 1.0): warn.append(f"{a['type']} at {a['from']:.1f} s: nothing lands for {min(firsts) - a['from']:.1f} s. Start the scene at a later word, or put its first thing on an earlier word")
        if not firsts and a['type'] not in FULL: warn.append(f"{a['type']} at {a['from']:.1f} s has nothing in it")
        for key in MULTI + SINGLE:
            for e in (a.get(key, []) if key in MULTI else [a[key]] if key in a else []):
                if not a['from'] - .06 <= e[0] < a['to']: warn.append(f"{a['type']} at {a['from']:.1f} s: \"{e[1]}\" lands at {e[0]:.2f} s, outside its scene ({a['from']:.1f} to {a['to']:.1f})")
    for a in SC:
        for d in a['things']:
            if d.get('how') == 'cut' and abs(d['on'] - a['from']) < .3: d['on'] = a['from']      # there from the scene's very first frame
            if a['type'] == 'face' and face and not d.get('back') and d.get('how') in ('left', 'right') and (d['how'] == 'right') == (d['at'][0] < face['x']) and abs(d['at'][1] - face['y']) < face['w'] * .8 + d['size'] / 2:
                warn.append(f"face at {a['from']:.1f} s: the {d['kind']} \"{d.get('id') or d.get('text') or ''}\" flies in across the face. It sits {'left' if d['how'] == 'right' else 'right'} of the head: let it come from that side, or drop")
            if not a['from'] - .06 <= d['on'] < a['to']: warn.append(f"{a['type']} at {a['from']:.1f} s: the {d['kind']} \"{d.get('id') or d.get('text') or ''}\" lands at {d['on']:.2f} s, outside its scene ({a['from']:.1f} to {a['to']:.1f})")
        for m in a['moves']:
            if not a['from'] - .06 <= m['t'] < a['to']: warn.append(f"{a['type']} at {a['from']:.1f} s: \"{m['id']}\" is told to {m['do']} at {m['t']:.2f} s, outside its scene ({a['from']:.1f} to {a['to']:.1f})")
        if a['type'] == 'motion':
            if not a['things']: warn.append(f"the board at {a['from']:.1f} s has nothing on it")
            for z in a.get('zoom', []):
                if len(z) != 4: die(f"the board at {a['from']:.1f} s: a zoom is (word, how much, x, y)")
    # every new thing in order, the word it belongs to, the longest wait; and are the words on screen words that are said?
    said = spoken(w for k in TI for w in (J[k][1], SP_.get(k, ''))); news = []
    for a, ev in zip(SC, EV):
        for t, w, name, counts, texts in ev:
            w0 = w[0] if isinstance(w, (tuple, list)) else w; news.append(dict(t=round(a['from'] if t is None else t, 2), word=f"{w0}:{SP_.get(w0, J[w0][1])}", what=name, new=counts, scene=SC.index(a) + 1))
            for x in texts:
                if x and unsaid(x, said): warn.append(f"\"{x}\" on screen: {', '.join(unsaid(x, said))} is not in the words they say. Only their own words and numbers go on screen")
    news.sort(key=lambda e: e['t']); wait, at = gaps([e['t'] for e in news if e['new']], total)
    if wait > 1.5: warn.append(f'nothing new for {wait:.2f} s from {at:.2f} s: let something land there (the limit is 1.5 s)')
    jsave(W / 'news.json', dict(longest_wait_s=round(wait, 2), longest_wait_from_s=round(at, 2), things=news))
    # a zoom on a screen scene needs a point to aim at: the one given, or where the picture changes right after its word
    notes = []; g = None
    for a in SC:
        for z in a.get('zoom', []) if a['type'] == 'screen' else []:
            if len(z) not in (2, 4): die(f"the screen scene at {a['from']:.1f} s: a zoom is (word, how much) or (word, how much, x, y)")
            if z[1] <= 1: z[1:] = [1, 0, 0]; continue
            if z[1] > 2: warn.append(f"the zoom of {z[1]} at {z[0]:.1f} s is more than 2: the screen turns soft")
            if len(z) == 2:
                if g is None: g = grey(out, 240, 135)
                f = lambda t: g[min(max(int(t * TF), 0), int(min(a['to'], total) * TF) - 1, out - 1)]
                x, y, why = aim_point(f(z[0] - .3), [f(z[0] + d) for d in (.4, .9, 1.4)], cam); z += [x, y]; notes.append(f"the zoom at {z[0]:.1f} s aims at ({x}, {y}): {why}")
            elif cam and cam['x'] <= z[2] <= cam['x'] + cam['w'] and cam['y'] <= z[3] <= cam['y'] + cam['h']: warn.append(f"the zoom at {z[0]:.1f} s aims into the camera box: aim it at the screen")
    # the big word behind the head needs person masks (Mac only); without them it sits beside the head
    rng = []
    for s in SC:
        behind = [d['on'] for d in s['things'] if d.get('back')] + ([s['big'][0]] if 'big' in s else [])
        if s['type'] == 'face' and behind: rng.append([max(1, int((min(behind) - .1) * TF)), min(out, int(s['to'] * TF) + 1)])
    masks = False
    if rng and mask_tool() and old.get('masks') == rng and (W / 'amask').exists(): masks = True
    elif rng and mask_tool():
        for d in ('mskin', 'mask', 'amask'): shutil.rmtree(W / d, ignore_errors=True)
        (W / 'mskin').mkdir(); (W / 'mask').mkdir(); (W / 'amask').mkdir()
        for a, b in rng:
            for f in range(a, b + 1): shutil.copy(W / 'cam' / f'{f:05d}.jpg', W / 'mskin' / f'{f:05d}.jpg')
        r = run([mask_tool(), 'masks', W / 'mskin', W / 'mask'], heavy=True, check=False, capture_output=True)
        got = sorted((W / 'mask').glob('*.png'))
        if r.returncode == 0 and got:
            for f in got:
                m = Image.open(f).convert('L'); al = Image.new('LA', m.size, 255); al.putalpha(m); al.save(W / 'amask' / f.name)
            masks = True
        shutil.rmtree(W / 'mskin', ignore_errors=True); shutil.rmtree(W / 'mask', ignore_errors=True)
    (W / 'cut.json').write_text(json.dumps(dict(cut=cut, masks=rng if masks else None)))
    for s in SC: s['mask'] = masks
    if not 20 <= total <= 34: warn.append(f'the sample is {total:.1f} s: aim for 26 to 30')
    D = dict(total=round(total, 4), tf=TF, ncam=out, face=face, cam=cam, kinds=kinds, spot=spots(cam), scenes=SC, splices=spl)
    S = jload('style.json'); css = (PACK / 'page' / 'style.css').read_text(encoding='utf-8'); js = ''.join((PACK / 'page' / f).read_text(encoding='utf-8') for f in ('motion.js', 'engine.js'))
    root = ':root{' + ''.join(f'--{k}:{S[k] or S["accent"]};' for k in ('bg', 'card', 'line', 'text', 'mute', 'accent', 'accent2', 'ink')) + '}'
    for k, ok in LOOK.items():
        if S.get(k, ok[0]) not in ok: die(f'style.json: "{k}" must be one of {", ".join(ok)}')
    look = ' '.join(f'{k}-{S[k]}' for k in LOOK if S.get(k))                         # the caption look, if style.json sets one
    Path('page.html').write_text(f'<!doctype html><html><head><meta charset="utf-8"><title>sample</title><style>{root}\n{css}</style></head><body><div id="stage" class="{look}"></div>\n'
                                 f'<script>window.D_={json.dumps(D)};</script>\n<script>\n{js}\n</script></body></html>', encoding='utf-8')
    jsave(W / 'pieces.json', dict(pieces=P, total=total, masks=masks, face=face, cam=cam, kinds=kinds, words=[J[k][1] for p in P for k in p['w']], scenes=SC))
    print(f'{len(P)} pieces, {total:.2f} s, {out} camera frames' + (f', behind the head: {"yes" if masks else "no (beside the head)"}' if rng else ''))
    if len(kinds) > 1: print('the footage changes: ' + ', '.join(f"{k} from {f0 / TF:.1f} s" + (f" (word {min((w for w in TI if TI[w] >= f0 / TF - .05), default='-')})" if f0 else '') for f0, k in kinds)
                             + '. A face scene and a screen scene next to each other change on that frame.')
    for p in P: print(f"{p['out']:6.2f}  " + ' '.join(f"{k}:{J[k][1]}@{TI[k]}" for k in p['w']))
    print('\nscenes:')
    for n, s in enumerate(SC): print(f"  {n + 1}. {s['type']:7s} {s['from']:5.2f} to {s['to']:5.2f}  " + (s.get('title') or ''))
    print(f'\nwhat is new, and the word it lands on (longest wait {wait:.2f} s, from {at:.2f} s):')
    for e in news: print(f"  {e['t']:6.2f}  {e['word']:18s} {e['what']}" + ('' if e['new'] else '   (a move, not counted)'))
    for x in notes: print(' ', x)
    for x in warn: print('WARNING:', x)
    print('\npage.html written. Next: stills')


# ---------------------------------------------------------------- stills
def stills():
    need('page.html', 'build'); P = jload(W / 'pieces.json'); total = P['total']
    ts = [round(.25 + .5 * k, 2) for k in range(int(total * 2))]; d = W / 'stills'; shutil.rmtree(d, ignore_errors=True)
    run(['node', HERE / 'render.mjs', 'stills', 'page.html', d, ','.join(map(str, ts))], heavy=True)
    def lab(t):
        n = next((k + 1 for k, s in enumerate(P['scenes']) if s['from'] <= t < s['to']), 0); return f'{t:.2f} s  scene {n}'
    items = [(lab(t), d / f'{t:07.2f}.jpg') for t in ts]; half = (len(items) + 1) // 2
    sheet(items[:half], 'look1.jpg', cols=4, tw=480); sheet(items[half:], 'look2.jpg', cols=4, tw=480)
    bad = jload(d / 'audit.json') if (d / 'audit.json').exists() else {}
    for t, xs in sorted(bad.items(), key=lambda x: float(x[0])): print(f'LOOK AT {float(t):5.2f} s: ' + '; '.join(xs))
    print('look1.jpg and look2.jpg: the sample every half second. Check them against the list in SKILL.md, step 8.' + ('' if bad else ' The page itself found nothing off the frame, over the face or overlapping.'))


# ---------------------------------------------------------------- finish
def preview(P):
    """for the email: a 4 s GIF under 1.5 MB, and a still of their footage with a caption and a play button (beside the head when a person fills the frame)"""
    for vf in ('fps=12,scale=480:-1', 'fps=10,scale=400:-1', 'fps=8,scale=360:-1'):
        run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-t', '4', '-i', 'sample.mp4', '-vf', vf + ':flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer:bayer_scale=4', 'preview.gif'])
        if os.path.getsize('preview.gif') <= 1.5e6: break
    shots = [s for s in P['scenes'] if s['type'] in FULL and s.get('caps')]; first = next((s for s in shots if 'big' not in s), shots[0] if shots else None)
    ts = min(max(e[0] if isinstance(e, (list, tuple)) else e['on'] for e in first['caps'] + first.get('things', [])) + .5, first['to'] - .05) if first else min(1.0, P['total'] / 2)
    run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', f'{ts:.2f}', '-i', 'sample.mp4', '-frames:v', '1', '-vf', 'scale=1280:720', '-q:v', '3', str(W / 'still_raw.jpg')])
    F = P.get('face'); r = 78; bx, by = 640, 330                                   # a screen recording: the button in the middle
    if F and (not first or first['type'] == 'face'):
        fx, fy, fw = (F[k] * 2 / 3 for k in ('x', 'y', 'w')); bx = min(max(fx + (1 if fx < 640 else -1) * (fw * .62 + 105), 95), 1185); by = min(max(fy, 110), 560)      # beside the head, on the side with more room
    im = Image.open(W / 'still_raw.jpg').convert('RGBA'); ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); dr = ImageDraw.Draw(ov)
    dr.ellipse([bx - r, by - r, bx + r, by + r], fill=(0, 0, 0, 150), outline=(255, 255, 255, 235), width=6); dr.polygon([(bx - 22, by - 36), (bx - 22, by + 36), (bx + 40, by)], fill=(255, 255, 255, 240))
    Image.alpha_composite(im, ov).convert('RGB').save('still.jpg', quality=88)


def loud(f):
    e = run(['ffmpeg', '-nostdin', '-hide_banner', '-nostats', '-i', f, '-vn', '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', e)[-1]), float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS', e)[-1])


def finish(keep=False):
    need('page.html', 'build'); P = jload(W / 'pieces.json'); total = P['total']; t0 = time.time(); rep = dict(seconds=round(total, 2), pieces=len(P['pieces']), scenes=len(P['scenes']))
    run(['node', HERE / 'render.mjs', 'video', 'page.html', W / 'picture.mp4', FPS, 4], heavy=True)
    rep['seconds_to_render'] = round(time.time() - t0)
    # sound: the cut voice at -16 LUFS, a swipe on scene changes and a pop on things appearing (never two within 0.3 s), then a limiter
    cues, K = [], {'swipe': -25, 'pop': -30}
    for c in sorted(jload(W / 'sfx.json'), key=lambda c: c['t']):
        if c['k'] in K and (not cues or c['t'] - cues[-1]['t'] >= .3): cues.append(c)
    vi, _ = loud(W / 'cut48k.wav'); gain = -16 - vi
    args = ['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', W / 'cut48k.wav']; fc = [f'[0:a]volume={gain:.2f}dB[v]']; names = ['[v]']
    for i, c in enumerate(cues):
        args += ['-i', PACK / 'sfx' / f"{c['k']}.mp3"]
        fc.append(f"[{i + 1}:a]aformat=channel_layouts=stereo,aresample=48000,volume={K[c['k']]}dB,adelay={int(max(0, c['t'] - .04) * 1000)}:all=1[s{i}]"); names.append(f'[s{i}]')
    fc.append(''.join(names) + f'amix=inputs={len(names)}:normalize=0:duration=first[a]')
    run(args + ['-filter_complex', ';'.join(fc), '-map', '[a]', '-c:a', 'pcm_s24le', W / 'mix.wav'])
    trim, lim = 0.0, -2.5
    for _ in range(4):
        run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', W / 'picture.mp4', '-i', W / 'mix.wav', '-af', f'volume={trim:.2f}dB,alimiter=limit={10 ** (lim / 20):.4f}:attack=5:release=50:level=false',
             '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', 'sample.mp4'])
        I, TP = loud('sample.mp4')
        if TP <= -1.0 and abs(I + 16) <= .7: break
        if TP > -1.0: lim -= (TP + 1.3)
        if abs(I + 16) > .7: trim += -16 - I
    rep.update(loudness_lufs=I, true_peak_db=TP, sound_cues=len(cues))
    # joins of the cut voice: a dip (gap) or a jump (click) at any join?
    w = wave.open(str(W / 'cut48k.wav')); X = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, 2).mean(1) / 32768; w.close()
    db = lambda x: 10 * math.log10(float((x ** 2).mean()) + 1e-10)
    E = 10 * np.log10((X[:len(X) // 480 * 480].reshape(-1, 480) ** 2).mean(1) + 1e-10)
    dX = np.abs(np.diff(X)); ref = float(np.percentile(dX, 99.9)) + 1e-6; clicks = []
    for p in P['pieces'][1:]:                                                     # a click = a jump in the wave at a join, far above the jumps speech itself makes
        j = int(round(p['out'] * 48000)); clicks.append(round(float(dX[max(0, j - 300):j + 300].max()) / ref, 2))
    quiet = E < float(np.percentile(E, 90)) - 25; longest = cur = at = 0        # a gap = dead air: the longest stretch far under the speech level
    for i, q in enumerate(quiet):
        cur = cur + 1 if q else 0
        if cur > longest: longest, at = cur, (i - cur + 1) / 100
    gap, lab = music_label(level(W / 'cut16k.wav'))
    rep.update(joins=len(clicks), worst_jump_at_a_join=max(clicks, default=0), longest_pause_ms=longest * 10, longest_pause_at_s=round(at, 2),
               music_under_voice=lab, quiet_gap_db=gap)
    # the words: whisper reads the cut back; it must hold the planned words, none chopped
    whisper([W / 'cut16k.wav'], False); norm = lambda s: re.findall(r"[a-z0-9']+", s.lower())
    j = Path(str(W / 'cut16k.wav') + '.json'); heard = norm(' '.join(sg['text'] for sg in json.loads(j.read_bytes().decode('utf-8', 'replace'))['transcription'])) if j.exists() else []
    planned = norm(' '.join(P['words'])); rep['words_heard_back'] = round(difflib.SequenceMatcher(None, planned, heard).ratio(), 3)
    rep['words_lost'] = [' '.join(planned[a:b]) for tag, a, b, c, d in difflib.SequenceMatcher(None, planned, heard).get_opcodes() if tag in ('delete', 'replace') and ''.join(planned[a:b]) != ''.join(heard[c:d])][:12]      # "rock star" heard as "rockstar" is not lost
    ok = dict(loudness=abs(I + 16) <= 1, true_peak=TP <= -1.0, no_gap_at_joins=rep['longest_pause_ms'] <= 400,
              no_click_at_joins=rep['worst_jump_at_a_join'] < 3, words_intact=rep['words_heard_back'] >= .9, no_music_under_voice=gap >= 20)
    rep['checks'] = ok; rep['big_word_behind_head'] = P['masks']
    preview(P)
    rep.update(mb=round(os.path.getsize('sample.mp4') / 1e6, 1), gif_mb=round(os.path.getsize('preview.gif') / 1e6, 2), seconds_to_finish=round(time.time() - t0))
    jsave('report.json', rep)
    if not keep:
        for d in ('cam', 'amask', 'stills', 'tmp'): shutil.rmtree(W / d, ignore_errors=True)
    print(json.dumps(rep, indent=1))
    for k, v in ok.items(): print(f"{'PASS' if v else 'FAIL'}  {k}")
    print('\nsample.mp4, preview.gif, still.jpg, report.json. A person still has to watch it once with the sound on.')


def selfcheck():
    """the rules this file decides by itself, on made-up numbers"""
    s = spots(None); assert (s['cx'], s['w'], s['top'], s['tag']) == (960, 1840, 950, 'left')
    s = spots(dict(x=36, y=656, w=366, h=394)); assert s['cx'] > 960 and s['w'] == 1880 - 442, s                       # camera bottom left: captions to its right
    s = spots(dict(x=1500, y=700, w=360, h=340)); assert s['cx'] < 960 and s['w'] == 1460 - 40, s                      # camera bottom right: captions to its left
    s = spots(dict(x=40, y=40, w=400, h=225)); assert s['tag'] == 'right' and s['w'] == 1840 and s['top'] == 950, s    # camera top left: the tag moves right
    s = spots(dict(x=600, y=760, w=720, h=320)); assert s['top'] == 40, s                                              # a wide camera along the bottom: captions on top
    k = kind_runs([1] * 40 + [0] * 3 + [1] * 30 + [0] * 50); assert k == [[0, 'face'], [73, 'screen']], k              # a 3-frame flicker is smoothed away
    assert 24 < split_at(np.array([5, 8, 11, 17, 21, 24, 74, 90, 139.0])) < 60 and split_at(np.array([5, 14, 19, 25, 31, 37, 43, 49, 55.0])) == T_LOOSE      # a leaning face is still the face
    g0 = np.zeros((135, 240), np.float32); g1 = g0.copy(); g1[40:50, 100:120] = 200
    assert aim_point(g0, [g1], None)[:2] == (876, 356)                                                                 # a zoom aims at the middle of what changed
    cam = dict(x=0, y=600, w=400, h=480); g2 = g0.copy(); g2[80:135, 0:50] = 200
    x, y, why = aim_point(g0, [g2], cam); assert 'nothing changes' in why and x > 400, (x, y, why)                     # only the camera moved: aim at the free screen
    assert 'whole picture' in aim_point(g0, [g0 + 200], None)[2]                                                       # a new page: aim at the middle
    rng = np.random.default_rng(1); G = np.full((200, 36, 64), 100, np.float32); G[:, 24:34, 2:12] = rng.integers(40, 180, (200, 10, 10))
    assert find_cam(G) == (60, 720, 300, 300), find_cam(G)                                                             # a small moving box in a corner is a camera
    G = np.full((200, 36, 64), 100, np.float32); G[:, 8:28, 22:42] = rng.integers(40, 180, (200, 20, 20))
    assert find_cam(G) is None                                                                                         # a person in the middle of the frame is not
    assert set(FULL) <= set(TYPES) and 'big' not in TYPES['screen']
    assert take_from(40, .16) == dict(MAXGAP=.16, scene_seconds=2.0, scenes_in_28_s=10)                                # a fast reference: short scenes, tight pauses, inside the limits
    assert take_from(6, .8) == dict(MAXGAP=.35, scene_seconds=5.0, scenes_in_28_s=7) and take_from(20, .05)['MAXGAP'] == .12   # a slow one: never looser or tighter than the tool cuts well
    said = spoken(['10,000', "it's", 'skills.sh,', 'agent']); assert not unsaid('$250K', spoken(['$250,000']))
    assert not unsaid('10,|000 [agents]', said) and not unsaid('skills.sh', said) and unsaid('20,000 agents', said) == ['20000'] and unsaid('free agent', said) == ['free']      # only words and numbers that are said
    assert not unsaid('ROCK|STAR', spoken(['rock', 'star,'])) and not unsaid('EDIT|ING', spoken(['editing'])) and unsaid('ROCK|STAR', spoken(['rock'])) == ['star'] and not unsaid('10,|000', spoken(['10,000']))
    assert gaps([1.0, 2.0, 4.5], 5.0) == (2.5, 2.0) and gaps([], 3.0) == (3.0, 0.0)                                    # the longest wait, start and end included
    assert {'robot', 'globe', 'check', 'cross', 'play'} <= icons() and len(icons()) > 40
    names = []; sc = dict(things=[dict(id='a', kind='folder', on=3, at=(500, 500)), dict(id='b', kind='icon', icon='robot', on=(4, .5), at=(900, 500))], moves=[(6, 'a', 'into', 'b'), (5, 'a', 'to', (700, 400))])
    read_things(sc, 'x', lambda v, w: v[0] + v[1] if isinstance(v, tuple) else float(v), names)
    assert [m['do'] for m in sc['moves']] == ['to', 'into'] and sc['things'][1]['on'] == 4.5 and [n[3] for n in names] == [True, True, True, False], names
    for ex in sorted((PACK / 'example').glob('plan*.py')):                                                             # the example plans use only what the tool knows
        sp = importlib.util.spec_from_file_location('ex', ex); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
        for sc in m.SCENES: assert set(sc) <= {'type', 'start', *TYPES[sc['type']]}, sc; read_things(dict(sc), ex.name, lambda v, w: v[0] + v[1] if isinstance(v, tuple) else float(v), [])
    guide = (PACK / 'scenes.md').read_text(encoding='utf-8'); lost = [x for x in (*icons(), *KINDS, *MOVES) if f'`{x}`' not in guide and f"'{x}'" not in guide]; assert not lost, f'scenes.md does not name {lost}'
    for wrong in (dict(things=[dict(kind='folder', on=1)]), dict(things=[dict(kind='icon', icon='nope', on=1, at=(1, 1))]), dict(moves=[(1, 'zz', 'open')])):
        try: read_things(wrong, 'x', lambda v, w: float(v), []); assert False, wrong
        except SystemExit: pass
    print('self-check ok')


if __name__ == '__main__':
    cmd, args = (sys.argv[1] if len(sys.argv) > 1 else ''), sys.argv[2:]
    if cmd != 'doctor' and np is None: die('numpy and pillow are missing. Run: python sample.py doctor')
    if cmd == 'doctor': doctor()
    elif cmd == 'get' and args: get(args[0])
    elif cmd == 'check': check()
    elif cmd == 'words': words(*args[:2])
    elif cmd == 'style': style('reference' in args, next((a for a in args if a in ('dark', 'light')), None))
    elif cmd == 'reference' and args: reference(args)
    elif cmd == 'build': build()
    elif cmd == 'stills': stills()
    elif cmd == 'finish': finish('--keep' in args)
    elif cmd == '--check': selfcheck()
    elif cmd == 'preview': need(W / 'pieces.json', 'build'); preview(jload(W / 'pieces.json')); print('preview.gif and still.jpg made again')
    else: print(__doc__)
