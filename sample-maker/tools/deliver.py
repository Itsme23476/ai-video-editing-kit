#!/usr/bin/env python3
"""deliver.py: puts finished samples into your Google Drive and makes each email a DRAFT in your Gmail, through the Composio command line.
It never sends an email. You read every draft in Gmail and press Send yourself.

  python deliver.py check                      is Composio there, are Google Drive and Gmail connected, and which Gmail address
  python deliver.py one DRAFT.txt SAMPLE_DIR   one YouTuber: uploads SAMPLE_DIR/sample.mp4, opens it by link, makes the draft from DRAFT.txt
  python deliver.py all [OUTBOX_DAY]           the whole day: every finished sample of OUTBOX_DAY/samples.json becomes a Drive link and a draft, and every
                                               follow-up of OUTBOX_DAY/plan.json becomes a draft that is a REPLY to your first email (default: today's folder in outbox/).
                                               On the 100 dollar method the new ones go into your Instantly campaign instead (instantly.py)
  python deliver.py drive NAME                 only if more than one Google Drive is connected: which one the samples go to (it is remembered)
  python deliver.py --test                     self-check of the parts that need no account

Connect once (each opens your browser, you sign in and allow): composio login, composio link googledrive, composio link gmail
"""
import datetime, json, os, re, shutil, subprocess, sys, urllib.request
from pathlib import Path

FOLDER = 'samples'            # the Drive folder the samples go into; made if it is not there
MAX_ATTACH = 18_000_000       # Gmail's limit is 25 MB for the whole message; a bigger preview is left out and said so
BRACKET = re.compile(r'\[[^\]\n]{2,40}\]')
DRIVE = os.environ.get('DRIVE_ACCOUNT') or None   # only if you connected more than one Google Drive: the name of the one the samples go to
_drive = []


def stop(msg): sys.exit('STOP: ' + msg)


def composio(*args, cwd=None):
    exe = shutil.which('composio') or shutil.which('composio.cmd')
    if not exe: stop('the Composio command line is not installed. Ask before installing it, then run: composio login')
    r = subprocess.run([exe, *args], cwd=cwd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    out = r.stdout.strip()
    try: return json.loads(out[out.index('{'):]) if '{' in out else {}
    except ValueError: stop(f'Composio answered something unreadable for "{args[0]} {args[1] if len(args) > 1 else ""}": {(out or r.stderr)[:300]}')


def run_tool(slug, data, file=None, account=None):
    """One Composio tool call. A file is passed by name from its own folder, because the command only takes files under the folder it runs in."""
    a = ['execute', slug, '-d', json.dumps(data)]
    if file: a += ['--file', Path(file).name]
    if account: a += ['--account', account]
    d = composio(*a, cwd=str(Path(file).resolve().parent) if file else None)
    if not d.get('successful', True) or d.get('error'): stop(f'{slug} failed: {str(d.get("error") or d)[:300]}')
    return d.get('data', d)


def first(x, key, also=None):
    """The first dict in a nested answer that has `key` (and `also`, when given)."""
    if isinstance(x, dict):
        if key in x and (also is None or also in x): return x
        x = list(x.values())
    if isinstance(x, list):
        for v in x:
            f = first(v, key, also)
            if f: return f
    return None


def every(x, key, out=None):
    out = [] if out is None else out
    if isinstance(x, dict):
        if key in x and 'name' in x: out.append(x)
        for v in x.values(): every(v, key, out)
    elif isinstance(x, list):
        for v in x: every(v, key, out)
    return out


def connections():
    d = composio('connections', 'list')
    return {k: [c for c in d.get(k, []) if c.get('status') == 'ACTIVE'] for k in ('googledrive', 'gmail')}


def check():
    c = connections(); ok = True
    for k, name in (('googledrive', 'Google Drive'), ('gmail', 'Gmail')):
        if c[k]: print(f'ok       {name}: connected' + (': ' + ', '.join(x.get('display_name') or '?' for x in c[k]) if k == 'gmail' else ''))
        else: ok = False; print(f'MISSING  {name}: not connected. Run: composio link {k}   (your browser opens, you sign in and allow)')
    if not ok: sys.exit(1)
    print('Drafts are made in the Gmail address above. Samples go to the Drive folder "' + FOLDER + '".')
    return c


def gmail_account(c, sender):
    """The Composio connection for the address a draft goes From. One connected Gmail: that one. Several: the one that matches."""
    g = c['gmail']
    if not g: stop('Gmail is not connected. Run: composio link gmail')
    if len(g) == 1 and not sender: return g[0].get('word_id')
    for x in g:
        if (x.get('display_name') or '').strip().lower() == (sender or '').strip().lower(): return x.get('word_id')
    have = ', '.join(x.get('display_name') or '?' for x in g)
    stop(f'the draft goes From {sender}, but Composio is connected to {have}. Connect that address (composio link gmail) or change the From address.')


def pick_drive(env, saved, active):
    """Which Drive connection the samples go to: the one named in DRIVE_ACCOUNT, else the one saved with "deliver.py drive NAME", else the only one. Several and none chosen: stop and ask."""
    names = [c.get('alias') or c.get('word_id') or c.get('id') for c in active]
    if env or saved: return env or saved
    if len(active) > 1: stop('more than one Google Drive is connected (' + ', '.join(map(str, names)) + '). Ask the member which one the samples go to, then run once: python deliver.py drive NAME')
    return None


def drive():
    if not _drive:
        cfg = json.loads(Path('outreach.json').read_text(encoding='utf-8')) if Path('outreach.json').exists() else {}
        _drive.append(pick_drive(DRIVE, cfg.get('drive'), connections()['googledrive']))
    return _drive[0]


def set_drive(name):
    active = connections()['googledrive']; names = {str(c.get(k)) for c in active for k in ('alias', 'word_id', 'id') if c.get(k)}
    if name not in names: stop(f'no connected Google Drive is called "{name}". Connected: ' + ', '.join(sorted(names)))
    p = Path('outreach.json'); cfg = json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}
    cfg['drive'] = name; p.write_text(json.dumps(cfg, indent=1), encoding='utf-8'); print(f'Samples go to the Google Drive "{name}" from now on.')


def folder_id():
    found = [f for f in every(run_tool('GOOGLEDRIVE_FIND_FOLDER', {'name_contains': FOLDER}, account=drive()), 'id') if f.get('name', '').strip().lower() == FOLDER
             and not f.get('trashed') and (f.get('capabilities') or {}).get('canAddChildren', True)]      # a folder someone only shared with you cannot take files
    found = [f for f in found if f.get('parents')] or found      # a folder inside your own Drive comes before one that is only shared with you
    if found: return sorted(found, key=lambda f: f.get('createdTime', ''))[0]['id']        # the oldest one of your own, so it is the same folder every day
    made = first(run_tool('GOOGLEDRIVE_CREATE_FOLDER', {'name': FOLDER}, account=drive()), 'id')
    return made['id'] if made else stop('could not make the Drive folder "' + FOLDER + '"')


def opens_signed_out(link):
    try:
        r = urllib.request.urlopen(urllib.request.Request(link, headers={'User-Agent': 'Mozilla/5.0'}), timeout=25)
        return r.status == 200 and 'accounts.google.com' not in r.geturl()
    except Exception: return False


def upload(video, name, folder):
    got = first(run_tool('GOOGLEDRIVE_RESUMABLE_UPLOAD', {'folder_to_upload_to': folder, 'metadata': {'name': name}}, file=video, account=drive()), 'id')
    if not got: stop('the upload gave no file id back')
    run_tool('GOOGLEDRIVE_CREATE_PERMISSION', {'file_id': got['id'], 'type': 'anyone', 'role': 'reader'}, account=drive())
    link = f'https://drive.google.com/file/d/{got["id"]}/view'
    if not opens_signed_out(link): stop(f'the sample is in Drive but its link does not open for someone who is not signed in: {link}')
    return got['id'], link


def read_draft(path):
    """The draft files outreach.py writes: lines like "To: ..." on top, an empty line, then the email."""
    head, _, body = Path(path).read_text(encoding='utf-8').partition('\n\n')
    h = {}
    for line in head.splitlines():
        k, sep, v = line.partition(':')
        if sep and k.strip().lower() in ('from', 'to', 'subject'): h[k.strip().lower()] = v.strip()
    if not h.get('to') or not body.strip(): stop(f'{path} has no "To:" line or no text')
    return h, body.strip()


def fill(body, link):
    body = body.replace('[preview and link]', link)
    left = sorted(set(BRACKET.findall(body)))
    if left: stop('these parts of the draft are still empty, fill them first: ' + ', '.join(left))
    if link not in body: body += '\n\n' + link
    return body


def one(draft_path, sample_dir, c=None, folder=None, log=None):
    c = c or connections(); sample_dir = Path(sample_dir); video = sample_dir / 'sample.mp4'
    if not video.exists(): stop(f'no sample.mp4 in {sample_dir}')
    h, body = read_draft(draft_path)
    fill(body, 'https://drive.google.com/file/d/x/view')            # stops on an empty [part] before anything is uploaded
    account = gmail_account(c, h.get('from'))
    fid, link = upload(video, f'{sample_dir.name} sample.mp4', folder or folder_id())
    gif = sample_dir / 'preview.gif'; attach = gif if gif.exists() and gif.stat().st_size <= MAX_ATTACH else None
    d = run_tool('GMAIL_CREATE_EMAIL_DRAFT', {'recipient_email': h['to'], 'subject': h.get('subject', ''), 'body': fill(body, link), 'is_html': False}, file=attach, account=account)
    did = (first(d, 'id', 'message') or first(d, 'id') or {}).get('id', '?')
    row = {'draft_file': str(draft_path), 'to': h['to'], 'from': h.get('from', ''), 'drive_file': fid, 'link': link, 'gmail_draft': did, 'preview_attached': bool(attach)}
    print(f'draft ready  to {h["to"]}  |  {link}' + ('' if attach else '  |  preview.gif not attached (missing or over the size limit): add it by hand'))
    if log is not None: log.append(row)
    return row


def follow_up_items(day, have=()):
    """Today's follow-ups from the plan that "outreach.py today" writes, without the ones already made into drafts."""
    pj = Path(day) / 'plan.json'
    if not pj.exists(): return []
    return [it for it in json.loads(pj.read_text(encoding='utf-8')) if str(it.get('kind', '')).startswith('follow-up') and it.get('draft') and str(it['draft']) not in have]


def first_thread(to, account):
    """The Gmail conversation of your first email to this address: the newest sent email to them with Partnership in the subject."""
    d = run_tool('GMAIL_FETCH_EMAILS', {'query': f'in:sent to:{to} subject:Partnership', 'max_results': 5, 'ids_only': True}, account=account)
    m = first(d, 'threadId')
    return m['threadId'] if m else None


def follow_ups(day, c, done):
    """Each follow-up becomes a draft inside the conversation of the first email, so the YouTuber sees that email and the sample under it."""
    notes = []
    for it in follow_up_items(day, {d['draft_file'] for d in done}):
        h, body = read_draft(it['draft']); left = sorted(set(BRACKET.findall(body)))
        if left: stop(f'the {it["kind"]} to {it.get("channel")} still has empty parts, fill them first: ' + ', '.join(left))
        account = gmail_account(c, h.get('from')); thread = first_thread(h['to'], account)
        data = {'recipient_email': h['to'], 'body': body, 'is_html': False}
        if thread: data['thread_id'] = thread                      # no subject on purpose: a subject would start a new conversation
        else:
            data['subject'] = 'Re: ' + (h.get('subject') or 'Partnership')
            notes.append(f'CHECK FIRST  {it.get("channel")}: your first email to them was not found in Sent, so this follow-up is a new email, not a reply')
        d = run_tool('GMAIL_CREATE_EMAIL_DRAFT', data, account=account)
        did = (first(d, 'id', 'message') or first(d, 'id') or {}).get('id', '?')
        done.append({'draft_file': str(it['draft']), 'kind': it['kind'], 'to': h['to'], 'from': h.get('from', ''), 'thread': thread, 'gmail_draft': did})
        (Path(day) / 'delivered.json').write_text(json.dumps(done, indent=1), encoding='utf-8')
        print(f'{it["kind"]} ready  to {h["to"]}  |  ' + ('a reply to your first email' if thread else 'a new email'))
    return notes


def ready_items(day):
    """Today's new emails that have a finished sample, from the samples.json that "outreach.py samples" writes. -> (items, notes)"""
    sj = Path(day) / 'samples.json'
    if not sj.exists():
        pj = Path(day) / 'plan.json'
        if pj.exists() and not any(it.get('kind') == 'new' for it in json.loads(pj.read_text(encoding='utf-8'))): return [], []   # a day with follow-ups only
        stop(f'{sj} is not there. Make the samples, then run: python outreach.py samples')
    d = json.loads(sj.read_text(encoding='utf-8')); items, notes = [], []
    for it in d.get('samples', []):
        if not it.get('ready') or not it.get('sample'): notes.append(f'not ready    {it.get("channel")}: its sample is not finished'); continue
        if it.get('checks_failed'): notes.append(f'CHECK FIRST  {it.get("channel")}: its sound check failed ({", ".join(it["checks_failed"])}). The draft is made; watch the sample before you send.')
        items.append(it)
    notes += [f'no sample    {x.get("channel")}: {x.get("why")}' for x in d.get('skipped', [])]
    return items, notes


def all_(day):
    day = Path(day); items, notes = ready_items(day)
    done_file = day / 'delivered.json'; done = json.loads(done_file.read_text(encoding='utf-8')) if done_file.exists() else []
    c = connections(); folder = None
    notes = follow_ups(day, c, done) + notes
    inst = [it for it in items if it.get('from') == 'instantly']; items = [it for it in items if it.get('from') != 'instantly']
    if inst: sys.path.insert(0, str(Path(__file__).resolve().parent)); import instantly; instantly.add(inst, done, done_file)      # the 100 dollar method: these go into the Instantly campaign, not into Gmail
    have = {d['draft_file'] for d in done}
    for it in items:
        if str(it['draft']) in have: print(f'already done {it.get("channel")}'); continue
        folder = folder or folder_id(); one(it['draft'], Path(it['sample']).parent, c, folder, done)
        done_file.write_text(json.dumps(done, indent=1), encoding='utf-8')          # saved after each one, so a stop in the middle repeats nothing
    for n in notes: print(n)
    fu = sum(1 for d in done if str(d.get('kind', '')).startswith('follow-up')); ins = sum(1 for d in done if d.get('kind') == 'instantly' and d.get('added'))
    if ins: print(f'{ins} YouTubers are in your Instantly campaign, each with their sample link. Instantly sends them and their follow-ups.')
    g = len(done) - sum(1 for d in done if d.get('kind') == 'instantly')
    if g: print(f'{g} drafts are in Gmail ({g - fu} new, {fu} follow-ups). Nothing was sent from Gmail. Read each one and press Send yourself, then log it: python outreach.py sent all')
    else: print('No Gmail drafts today. Log what went out: python outreach.py sent all')


def test():
    import tempfile
    t = Path(tempfile.mkdtemp()); p = t / 'd.txt'
    p.write_text('From: me@gmail.com\nTo: a@b.com\nSubject: Partnership\nAbout: X\n\nHello Sam,\n\nHere it is: [preview and link]\n', encoding='utf-8')
    h, b = read_draft(p); assert h == {'from': 'me@gmail.com', 'to': 'a@b.com', 'subject': 'Partnership'} and b.startswith('Hello Sam')
    assert fill(b, 'L') == 'Hello Sam,\n\nHere it is: L'
    try: fill('Hello [Name], [preview and link]', 'L'); raise AssertionError('an empty part got through')
    except SystemExit as e: assert '[Name]' in str(e)
    assert first({'a': [{'x': 1}, {'id': 'F', 'name': 'n'}]}, 'id')['id'] == 'F' and [f['id'] for f in every({'files': [{'id': 1, 'name': 'samples'}]}, 'id')] == [1]
    one_g = {'gmail': [{'word_id': 'w1', 'display_name': 'Me@gmail.com'}]}
    assert gmail_account(one_g, 'me@gmail.com') == 'w1' and gmail_account(one_g, '') == 'w1'
    try: gmail_account(one_g, 'other@gmail.com'); raise AssertionError('a wrong From address got through')
    except SystemExit: pass
    (t / 'samples.json').write_text(json.dumps({'date': '2026-12-26', 'samples': [
        {'n': 1, 'channel': 'A', 'draft': str(p), 'ready': True, 'sample': str(t / 'A' / 'sample.mp4'), 'checks_failed': []},
        {'n': 2, 'channel': 'B', 'draft': str(p), 'ready': False, 'sample': ''},
        {'n': 3, 'channel': 'C', 'draft': str(p), 'ready': True, 'sample': str(t / 'C' / 'sample.mp4'), 'checks_failed': ['loudness']}],
        'skipped': [{'channel': 'D', 'why': 'already heavily edited'}]}), encoding='utf-8')
    items, notes = ready_items(t)
    assert [i['channel'] for i in items] == ['A', 'C'] and len(notes) == 3 and notes[0].startswith('not ready') and 'CHECK FIRST' in notes[1] and 'heavily edited' in notes[2]
    (t / 'plan.json').write_text(json.dumps([{'kind': 'follow-up 1', 'draft': 'f1.txt', 'channel': 'A'}, {'kind': 'new', 'draft': 'n.txt'}, {'kind': 'follow-up 3', 'draft': 'f3.txt'}]), encoding='utf-8')
    assert [i['draft'] for i in follow_up_items(t)] == ['f1.txt', 'f3.txt'] and [i['draft'] for i in follow_up_items(t, {'f1.txt'})] == ['f3.txt']
    t2 = Path(tempfile.mkdtemp()); (t2 / 'plan.json').write_text(json.dumps([{'kind': 'follow-up 2', 'draft': 'x.txt'}]), encoding='utf-8')
    assert ready_items(t2) == ([], [])                      # a day with follow-ups only needs no samples.json
    one_c = [{'alias': 'a', 'id': 'ca_1'}]; two = one_c + [{'alias': None, 'word_id': 'googledrive_x', 'id': 'ca_2'}]
    assert pick_drive(None, None, one_c) is None and pick_drive('e', 's', two) == 'e' and pick_drive(None, 's', two) == 's'
    try: pick_drive(None, None, two); raise AssertionError('two drives and none chosen must stop')
    except SystemExit as e: assert 'googledrive_x' in str(e)
    print('self-check ok')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['--test']: test()
    elif a == ['check']: check()
    elif a[:1] == ['drive'] and len(a) == 2: set_drive(a[1])
    elif a[:1] == ['one'] and len(a) == 3: one(a[1], a[2])
    elif a[:1] == ['all']: all_(a[1] if len(a) > 1 else Path('outbox') / datetime.date.today().isoformat())
    else: print(__doc__)
