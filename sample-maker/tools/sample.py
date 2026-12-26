#!/usr/bin/env python3
"""sample.py: one 30-second hyper-edited sample from one published YouTube video. Works the same on Windows and Mac.

Run every command from the sample's own folder (one empty folder per YouTuber):
  python sample.py doctor          what is installed and what is missing
  python sample.py get URL|FILE    the video (1080p), its details, its thumbnail
  python sample.py check           how edited the video is, its plain stretches, music under them
  python sample.py words [A B]     every word of a stretch with its time (default: the best plain stretch)
  python sample.py style           the channel's own colours -> style.json
  python sample.py build           plan.py -> camera frames, cut voice, page.html; prints the timeline
  python sample.py stills          look1.jpg, look2.jpg: the page every half second, to check before the render
  python sample.py finish          render, sound, checks -> sample.mp4, preview.gif, still.jpg, report.json
  python sample.py preview         only the GIF and the still again, from the finished sample.mp4
SKILL.md next to the tools folder is the guide. scenes.md lists what plan.py can hold.
"""
import difflib, importlib.util, json, math, os, re, shutil, subprocess, sys, time, urllib.request, wave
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
def mask_tool():
    t = HERE / 'mac-only' / 'vision'
    return t if sys.platform == 'darwin' and t.exists() and os.access(t, os.X_OK) and not os.environ.get('SAMPLE_NO_MASK') else None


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
        rows.append(f"{'ok     ' if age <= 90 else 'OLD    '}  {'yt-dlp version':14s} {v}, {age} days old" + ('' if age <= 90 else ': YouTube often refuses old versions. Ask the person, then update it the way it was installed.'))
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
    print(f"optional  mask tool      {'found: big words can sit behind the head' if mask_tool() else 'not here (Mac only): big words sit beside the head instead'}")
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
    if s and not 50_000 <= s <= 200_000: print(f'NOTE: {s:,} subscribers, outside the 50,000 to 200,000 range the method aims at.')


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
        out.append(dict(a=round(a, 1), b=round(b, 1), seconds=round(b - a), same_framing=round(float((d[i:j] < T_TIGHT).mean()), 2),
                        jumps_per_min=round(float(jump[i:j].sum()) / ((j - i) / 120), 1), quiet_gap_db=gap, music=lab))
    out.sort(key=lambda s: (s['quiet_gap_db'] < 20, -round(s['same_framing'], 1), s['jumps_per_min'] > 6, s['a']))
    share = float(loose.mean()); jpm = float(jump.sum()) / (n / 120); longest = max([s['seconds'] for s in out], default=0)
    if not out or jpm >= 10: verdict = 'heavy'
    elif share >= .7 and jpm < 8: verdict = 'plain'
    else: verdict = 'mixed'
    why = {'heavy': 'SKIP THIS VIDEO: by its picture cuts it is already heavily edited (10 or more picture jumps a minute, or no plain stretch of 40 seconds). A sample would only redo their editor\'s work. Try one more video of the channel; if that is heavy too, skip the channel.',
           'plain': 'PLAIN BY ITS CUTS: most of the video is the same shot.',
           'mixed': 'USABLE BY ITS CUTS: parts are edited, but it has plain stretches. Use one of them, not the edited parts.'}[verdict]
    scan = dict(verdict=verdict, usual_shot_share=round(share, 2), jumps_per_min=round(jpm, 1), longest_plain_seconds=longest,
                seconds_scanned=round(cap), stretches=out)
    jsave(W / 'scan.json', scan)
    sheet([(mmss(k * step), tmp / f'v_{k + 1:03d}.jpg') for k in range(len(list(tmp.glob('v_*.jpg'))))], W / 'video.jpg')
    print(f"{why}\n  usual shot on screen {share:.0%} of the time, {jpm:.1f} picture jumps a minute, longest plain stretch {longest} s")
    for k, s in enumerate(out[:6]):
        print(f"  stretch {k + 1}: {mmss(s['a'])} to {mmss(s['b'])} ({s['seconds']} s)  same framing {s['same_framing']:.0%}  {s['jumps_per_min']} jumps/min  {s['music']} ({s['quiet_gap_db']} dB)")
    print('NOT MEASURED: captions and small cards on top of the picture. Look at work/video.jpg (the whole video, one frame every %d s):\n'
          '  if words are burned in under the speaker on every frame, or cards and labels pop up all through it, it is already edited: SKIP it, whatever the numbers say.' % step)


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
        if cur and t0 - J[cur[-1]][3] >= .45: lines.append(cur); cur = []
        cur.append(i)
    lines.append(cur)
    (W / 'words.txt').write_text('\n'.join(f'{J[l[0]][2]:7.2f}  ' + ' '.join(f'{i}:{J[i][1]}' for i in l) for l in lines) + '\n', encoding='utf-8')
    gap, lab = music_label(E)
    # the stretch to look at: one frame every 2 s, and one frame with a grid to read the face position from
    for f in tmp.glob('s_*.jpg'): f.unlink()
    run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', f'{a:.3f}', '-t', f'{b - a:.3f}', '-i', src, '-an', '-vf', 'fps=1/2,scale=384:216:force_original_aspect_ratio=increase,crop=384:216', '-q:v', '4', str(tmp / 's_%03d.jpg')])
    sheet([(f'{2 * k} s', tmp / f's_{k + 1:03d}.jpg') for k in range(len(list(tmp.glob('s_*.jpg'))))], W / 'stretch.jpg', cols=5, tw=384)
    run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', f'{a + (b - a) / 3:.3f}', '-i', src, '-frames:v', '1', '-vf', 'scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080', '-q:v', '3', str(tmp / 'face.jpg')])
    im = Image.open(tmp / 'face.jpg').convert('RGB').resize((1440, 810)); dr = ImageDraw.Draw(im)
    try: font = ImageFont.load_default(size=20)
    except TypeError: font = ImageFont.load_default()
    for x in range(0, 1921, 120):
        dr.line([(x * .75, 0), (x * .75, 810)], fill=(255, 214, 0) if x % 480 == 0 else (120, 120, 120), width=1); dr.text((x * .75 + 3, 2), str(x), fill=(255, 214, 0), font=font)
    for y in range(0, 1081, 120):
        dr.line([(0, y * .75), (1440, y * .75)], fill=(255, 214, 0) if y % 480 == 0 else (120, 120, 120), width=1); dr.text((3, y * .75 + 2), str(y), fill=(255, 214, 0), font=font)
    im.save(W / 'face.jpg', quality=88)
    print(f'{len(J)} words from {mmss(a)} to {mmss(b)} of the video -> work/words.txt')
    print(f'sound of this stretch: {lab} (quiet moments {gap} dB under the speech)')
    print('Look at work/stretch.jpg (only the person, nothing added?) and at work/face.jpg (grid numbers are the x and y of the 1920x1080 frame).')


# ---------------------------------------------------------------- style
def hexc(c): return '#%02X%02X%02X' % tuple(int(round(x)) for x in c)
def lum(c):
    c = [x / 255 for x in c]; c = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in c]
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]
def contrast(a, b): la, lb = sorted((lum(a), lum(b)), reverse=True); return (la + .05) / (lb + .05)
def hsv(h, s, v):
    import colorsys
    return tuple(255 * x for x in colorsys.hsv_to_rgb(h % 1, s, v))


def style():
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
    if not light and accent2: hue = colorsys.rgb_to_hsv(*[x / 255 for x in accent2])[0]  # the dark board takes their second colour's tint
    if light: bg, card, line, text, mute = hsv(hue, .03, .97), (255, 255, 255), hsv(hue, .08, .84), (20, 22, 26), (92, 98, 110)
    else: bg, card, line, text, mute = hsv(hue, .45, .085), hsv(hue, .38, .16), hsv(hue, .30, .30), (244, 246, 250), (168, 176, 192)
    note = ''
    if not accent:
        accent = (255, 214, 0) if not light else (20, 22, 26); note = 'No strong colour in their thumbnails: the accent is a neutral yellow. Look at work/thumbs.jpg and set "accent" yourself if you see their colour.'
    hh, ss, vv = colorsys.rgb_to_hsv(*[x / 255 for x in accent])
    while contrast(accent, bg) < 3 and 0 < vv < 1:                                   # the accent must read on the background
        vv = min(1, vv + .05) if not light else max(0, vv - .05); accent = hsv(hh, ss, vv)
    st = dict(dark=not light, bg=hexc(bg), card=hexc(card), line=hexc(line), text=hexc(text), mute=hexc(mute), accent=hexc(accent),
              accent2=hexc(accent2) if accent2 else None, ink='#101216' if lum(accent) > .35 else '#FFFFFF', read_from=where)
    jsave('style.json', st)
    sw = Image.new('RGB', (900, 200), tuple(int(x) for x in bg)); dr = ImageDraw.Draw(sw)
    for k, key in enumerate(('card', 'line', 'text', 'mute', 'accent', 'accent2')):
        if st[key]: dr.rectangle([30 + k * 145, 40, 150 + k * 145, 160], fill=st[key]); dr.text((30 + k * 145, 168), key, fill=st['text'])
    sw.save(W / 'style.png')
    print(json.dumps(st, indent=1)); print(note or 'Compare with work/thumbs.jpg. If the accent is not the colour their thumbnails use, change "accent" in style.json.')


# ---------------------------------------------------------------- build
MULTI, SINGLE = ('zoom', 'caps', 'items', 'cards', 'bars', 'steps'), ('tag', 'big', 'number', 'sub')
TYPES = {'face': ('zoom', 'caps', 'tag', 'big'), 'split': ('title', 'items', 'number', 'label', 'sub', 'side'), 'cards': ('title', 'cards'),
         'number': ('title', 'number', 'label', 'sub'), 'bars': ('title', 'bars'), 'steps': ('title', 'steps')}


def load_plan():
    need('plan.py', 'write plan.py (SKILL.md, step 6)')
    spec = importlib.util.spec_from_file_location('plan', 'plan.py'); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    for k in ('KEEP', 'FACE', 'SCENES'):
        if not hasattr(m, k): die(f'plan.py has no {k}')
    return m


def build():
    plan = load_plan(); need(W / 'words.json', 'words'); need('style.json', 'style')
    J = jload(W / 'words.json'); st = jload(W / 'stretch.json'); src = source()['file']; T0 = st['a']; warn = []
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
    # camera frames: each piece frame-exact
    for d in ('cam', 'mskin', 'mask', 'amask'): shutil.rmtree(W / d, ignore_errors=True)
    (W / 'cam').mkdir(parents=True); k = 1
    for p in P:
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
    SC = []
    for n, s in enumerate(plan.SCENES):
        s = dict(s); ty = s.get('type'); what = f'scene {n + 1} ({ty})'
        if ty not in TYPES: die(f'{what}: type must be one of {", ".join(TYPES)}')
        for key in s:
            if key not in TYPES[ty] + ('type', 'start'): die(f'{what}: "{key}" is not a field of {ty}. Fields: {", ".join(TYPES[ty])}')
        s['from'] = 0.0 if n == 0 else snap(T(s['start'], what) - .05)
        if SC and s['from'] <= SC[-1]['from']: die(f'{what}: starts before the scene in front of it')
        for key in MULTI:
            if key in s: s[key] = [[T(e[0], f'{what} {key}')] + list(e[1:]) for e in s[key]]
        for key in SINGLE:
            if key in s: s[key] = [T(s[key][0], f'{what} {key}')] + list(s[key][1:])
        SC.append(s)
    LIM = dict(caps=26, items=28, steps=22, cards=12)                              # longest text that still reads at a glance
    if SC[0]['type'] != 'face': warn.append('scene 1 is not a face scene: the YouTuber must see themselves first')
    if not SC[0].get('caps') or SC[0]['caps'][0][0] > 1.6: warn.append('scene 1 has no caption inside the first 1.5 s')
    if sum('big' in s for s in SC) > 1: warn.append('more than one big word: keep it to one per sample')
    for a, b in zip(SC, SC[1:]):
        if a['type'] not in ('face', 'split') and b['type'] not in ('face', 'split'): warn.append(f"two boards in a row at {b['from']:.1f} s ({a['type']} then {b['type']}): put a face scene between them")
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
        firsts = [e[0] for key in MULTI + SINGLE for e in (a.get(key, []) if key in MULTI else [a[key]] if key in a else [])]
        if firsts and min(firsts) - a['from'] > (1.6 if a['type'] in ('split', 'face') else 1.0): warn.append(f"{a['type']} at {a['from']:.1f} s: nothing lands for {min(firsts) - a['from']:.1f} s. Start the scene at a later word, or put its first thing on an earlier word")
        if not firsts and a['type'] != 'face': warn.append(f"{a['type']} at {a['from']:.1f} s has nothing in it")
        for key in MULTI + SINGLE:
            for e in (a.get(key, []) if key in MULTI else [a[key]] if key in a else []):
                if not a['from'] - .06 <= e[0] < a['to']: warn.append(f"{a['type']} at {a['from']:.1f} s: \"{e[1]}\" lands at {e[0]:.2f} s, outside its scene ({a['from']:.1f} to {a['to']:.1f})")
    # the big word behind the head needs person masks (Mac only); without them it sits beside the head
    rng = []
    for s in SC:
        if s['type'] == 'face' and 'big' in s: rng.append([max(1, int((s['big'][0] - .1) * TF)), min(out, int(s['to'] * TF) + 1)])
    masks = False
    if rng and mask_tool():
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
    for s in SC: s['mask'] = masks
    face = dict(plan.FACE)
    for key in ('x', 'y', 'w'):
        if key not in face: die('FACE needs x, y and w (face centre and face width in the 1920x1080 frame)')
    if not 20 <= total <= 34: warn.append(f'the sample is {total:.1f} s: aim for 26 to 30')
    D = dict(total=round(total, 4), tf=TF, ncam=out, face=face, scenes=SC, splices=spl)
    S = jload('style.json'); css = (PACK / 'page' / 'style.css').read_text(encoding='utf-8'); js = (PACK / 'page' / 'engine.js').read_text(encoding='utf-8')
    root = ':root{' + ''.join(f'--{k}:{S[k] or S["accent"]};' for k in ('bg', 'card', 'line', 'text', 'mute', 'accent', 'accent2', 'ink')) + '}'
    Path('page.html').write_text(f'<!doctype html><html><head><meta charset="utf-8"><title>sample</title><style>{root}\n{css}</style></head><body><div id="stage"></div>\n'
                                 f'<script>window.D_={json.dumps(D)};</script>\n<script>\n{js}\n</script></body></html>', encoding='utf-8')
    jsave(W / 'pieces.json', dict(pieces=P, total=total, masks=masks, face=face, words=[J[k][1] for p in P for k in p['w']], scenes=SC))
    print(f'{len(P)} pieces, {total:.2f} s, {out} camera frames, big word behind the head: {"yes" if masks else "no (beside the head)"}')
    for p in P: print(f"{p['out']:6.2f}  " + ' '.join(f"{k}:{J[k][1]}@{TI[k]}" for k in p['w']))
    print('\nscenes:')
    for n, s in enumerate(SC): print(f"  {n + 1}. {s['type']:7s} {s['from']:5.2f} to {s['to']:5.2f}  " + (s.get('title') or ''))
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
    print('look1.jpg and look2.jpg: the sample every half second. Check them against the list in SKILL.md, step 8.')


# ---------------------------------------------------------------- finish
def preview(P):
    """for the email: a 4 s GIF under 1.5 MB, and a still of the speaker with a caption and a play button beside the head"""
    for vf in ('fps=12,scale=480:-1', 'fps=10,scale=400:-1', 'fps=8,scale=360:-1'):
        run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-t', '4', '-i', 'sample.mp4', '-vf', vf + ':flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer:bayer_scale=4', 'preview.gif'])
        if os.path.getsize('preview.gif') <= 1.5e6: break
    faces = [s for s in P['scenes'] if s['type'] == 'face' and s.get('caps')]; first = next((s for s in faces if 'big' not in s), faces[0] if faces else None)
    ts = min(first['caps'][0][0] + .5, first['to'] - .05) if first else min(1.0, P['total'] / 2)
    run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', f'{ts:.2f}', '-i', 'sample.mp4', '-frames:v', '1', '-vf', 'scale=1280:720', '-q:v', '3', str(W / 'still_raw.jpg')])
    F = P.get('face') or dict(load_plan().FACE); fx, fy, fw = (F[k] * 2 / 3 for k in ('x', 'y', 'w')); r = 78
    bx = min(max(fx + (1 if fx < 640 else -1) * (fw * .62 + 105), 95), 1185); by = min(max(fy, 110), 560)      # beside the head, on the side with more room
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
    rep['words_lost'] = [' '.join(planned[a:b]) for tag, a, b, _, _ in difflib.SequenceMatcher(None, planned, heard).get_opcodes() if tag in ('delete', 'replace')][:12]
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


if __name__ == '__main__':
    cmd, args = (sys.argv[1] if len(sys.argv) > 1 else ''), sys.argv[2:]
    if cmd != 'doctor' and np is None: die('numpy and pillow are missing. Run: python sample.py doctor')
    if cmd == 'doctor': doctor()
    elif cmd == 'get' and args: get(args[0])
    elif cmd == 'check': check()
    elif cmd == 'words': words(*args[:2])
    elif cmd == 'style': style()
    elif cmd == 'build': build()
    elif cmd == 'stills': stills()
    elif cmd == 'finish': finish('--keep' in args)
    elif cmd == 'preview': need(W / 'pieces.json', 'build'); preview(jload(W / 'pieces.json')); print('preview.gif and still.jpg made again')
    else: print(__doc__)
