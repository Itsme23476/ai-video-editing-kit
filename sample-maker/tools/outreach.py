#!/usr/bin/env python3
"""outreach.py: who gets an email today, from which of your Gmail addresses, and the drafts. It never sends anything.

Run it in the folder that holds your list (youtubers.csv, from the finder):
  python outreach.py addresses you@gmail.com [second@gmail.com]   the Gmail addresses you already use (once)
  python outreach.py today [N]              today's plan, and one draft per email in outbox/<date>/. N = how many new YouTubers (left out: 10 for each address)
  python outreach.py skip 3 the reason      new email 3 gets no sample (its video is already heavily edited, two people...): the next YouTuber of the list takes its place
  python outreach.py samples                which samples are ready and where: prints the day's summary, writes outbox/<date>/samples.json
  python outreach.py sent all | 1 3 4       log what you really sent (the numbers from today's plan)
  python outreach.py --check                self-check, needs no files
Add --list FILE for another list, --date YYYY-MM-DD for another day.

Every new email comes with a sample: the plan gives each new YouTuber's latest video (latest_video_link of the list) and the folder its sample is made in.

The rules it keeps:
- 10 new emails a day from each address. Two addresses send twenty: the next ten go from the second one. A number you give ("today 5") takes the place of the 10; the daily limit below still holds.
- Follow-ups go out 3 days, 1 week and 3 weeks after the first email, from the address that sent the first email, as a reply to it. Three, then stop.
- With follow-ups, one address sends at most 30 emails a day. Follow-ups go first; new emails that would pass the limit wait for tomorrow.
  So the number of new emails changes by day: ten while few follow-ups are due, fewer or none on a day the follow-ups fill the 30.
- Only addresses you already use. Never make a new Gmail for this.
- The 100 dollar method: once instantly.py has made your campaign, new emails are planned for Instantly (25 a day unless you give a number) and Instantly sends
  their follow-ups. Follow-ups for the emails you sent from Gmail still come from Gmail.
"""
import csv, datetime, html, json, re, sys, urllib.request
from pathlib import Path

if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
NEW_PER_ADDRESS, FOLLOW_DAYS, CAP = 10, (3, 7, 21), 30
INSTANTLY, INSTANTLY_NEW = 'instantly', 25      # sent_from of an email that went through Instantly, and how many new ones a day on that method
LOG_COLS = ['date_sent', 'sent_from', 'which_email', 'follow_up_1', 'follow_up_2', 'follow_up_3', 'reply', 'sample_skipped']
# The emails, word for word from the classroom pages (the sample email and the follow-ups, 25 Dec 2026). Only the [brackets] are filled in.
SUBJECT = 'Partnership'
FIRST = ("Hello [Name],\n\n"
         "I am a video editor that edits videos about [niche]. I have been watching your channel for a while now and I have really gotten "
         "familiar with your editing style.\n\n"
         "I made a 30-second edit of your video \"[video title]\" so you can see what I can do: [preview and link]\n\n"
         "Want me to edit a full video for you, completely free, just so you can see how good I am and how fast I can edit? I can have the "
         "edit ready within 24 hours. Just send me your clips, the same way you would send them to your other editor.\n\n"
         "If you like the end result, we can talk about working together. If not, you simply keep the free video and use it however you want. "
         "You lose nothing by giving this a shot.\n\n"
         "[Your name]")
FOLLOW = ["Hey [Name], I saw your latest video about [topic] and a very good idea came to my mind. Feel free to send me a message so we can talk.",
          "Hey [Name], did you get a chance to see my message? Let me know if you would be interested in my offer.",
          "Hey [Name], this is going to be my last message, since I don't want to bother you. Let me know if you would be interested. If not, I wish you the best."]


def day(s):
    try: return datetime.date.fromisoformat((s or '').strip()[:10])
    except ValueError: return None


def email_of(cell):
    m = re.search(r'[\w.+-]+@[\w-]+(?:\.[\w-]+)+', cell or ''); return m.group(0) if m else ''


def cap(first, today): return CAP      # one limit for every day (27 Dec 2026); before, 20 in an address's first month


def fresh_rows(rows):
    """the YouTubers a first email can go to, in the list's order: an email, a video to cut the sample from, nothing sent, no reply, not skipped"""
    return [i for i, r in enumerate(rows) if email_of(r.get('emails')) and (r.get('latest_video_link') or '').strip() and not any((r.get(c) or '').strip() for c in ('date_sent', 'already_contacted', 'reply', 'sample_skipped'))]


def plan(rows, addresses, today, want=None, instantly=False):
    """-> (items, notes). An item: dict(kind='follow-up 2' | 'new', row=index in rows, to=, sent_from=, channel=). want = how many new emails the member asked for"""
    addresses = [a.strip().lower() for a in addresses]; notes = []; first = {}; due = {a: [] for a in addresses}
    for i, r in enumerate(rows):
        d = day(r.get('date_sent'))
        if not d:
            if (r.get('date_sent') or '').strip() and not (r.get('reply') or '').strip(): notes.append(f"{r.get('channel')}: date_sent \"{r['date_sent']}\" is not a date like 2026-12-25, so its follow-ups cannot be planned")
            continue
        a = (r.get('sent_from') or '').strip().lower() or addresses[0]
        if a == INSTANTLY: continue                                                   # Instantly sends its own follow-ups
        first[a] = min(first.get(a, d), d)
        if (r.get('reply') or '').strip(): continue                                  # they answered: no follow-up
        sent = [bool((r.get(f'follow_up_{k + 1}') or '').strip()) for k in range(3)]
        last = max([k for k in range(3) if sent[k]], default=-1)
        ks = [k for k in range(last + 1, 3) if today >= d + datetime.timedelta(days=FOLLOW_DAYS[k])]
        if ks:                                                                        # the latest one that is due; an earlier one that was missed is skipped
            if a not in due: due[a] = []; notes.append(f"{a} sent the first email to {r.get('channel')} but is not in your addresses: its follow-up still has to come from it")
            due[a].append(dict(kind=f'follow-up {max(ks) + 1}', row=i, to=(r.get('which_email') or '').strip() or email_of(r.get('emails')), sent_from=a, channel=r.get('channel'), first=d))
    items, slots, room = [], {}, {}
    for a, fu in due.items():
        c = cap(first.get(a), today); fu.sort(key=lambda x: x['first'])
        if len(fu) > c: notes.append(f"{a}: {len(fu)} follow-ups are due and the limit is {c} emails a day, so {len(fu) - c} follow-ups wait for tomorrow"); fu = fu[:c]
        items += fu; room[a] = c - len(fu) if a in addresses else 0; slots[a] = max(0, min(NEW_PER_ADDRESS, room[a]))
        if want is None and not instantly and a in addresses and slots[a] < NEW_PER_ADDRESS:
            notes.append(f"{a}: {len(fu)} follow-ups are due today and the limit is {c} emails a day from one address, so {slots[a]} new emails today. "
                         f"The other {NEW_PER_ADDRESS - slots[a]} wait for tomorrow. Follow-ups go first.")
    if want is not None and not instantly:                                           # the member's number, spread over the addresses, never past an address's daily limit
        left = want; slots = {a: 0 for a in due}
        for share in (-(-want // len(addresses)), want):                             # first an even share each, then whatever room is left
            for a in addresses:
                k = max(0, min(share - slots[a], room[a] - slots[a], left)); slots[a] += k; left -= k
        if left: notes.append(f"You asked for {want} new emails. One address sends at most {CAP} emails a day, follow-ups included and first, "
                              f"so {want - left} new emails today. The other {left} wait for tomorrow.")
    fresh = fresh_rows(rows); asked = sum(slots[a] for a in addresses)
    if instantly:                                                                    # no Gmail address and no Gmail limit: Instantly spreads them over its own addresses
        asked = INSTANTLY_NEW if want is None else want; slots = {a: 0 for a in slots}
        items += [dict(kind='new', row=i, to=email_of(rows[i].get('emails')), sent_from=INSTANTLY, channel=rows[i].get('channel')) for i in fresh[:asked]]; fresh = fresh[asked:]
    for a in addresses:
        for i in fresh[:slots[a]]: items.append(dict(kind='new', row=i, to=email_of(rows[i].get('emails')), sent_from=a, channel=rows[i].get('channel')))
        fresh = fresh[slots[a]:]
    if not fresh and sum(1 for x in items if x['kind'] == 'new') < asked: notes.append('The list has no more YouTubers with an email to write to. Run the finder again.')
    for n, x in enumerate(items): x['n'] = n + 1; x.pop('first', None)
    return items, notes


def read(path):
    try: f = open(path, newline='', encoding='utf-8-sig')
    except FileNotFoundError: sys.exit(f'STOP: {path} is not here. Run this in the folder of your list, or add --list FILE.')
    with f: rd = csv.DictReader(f); rows = list(rd); cols = list(rd.fieldnames or [])
    for c in LOG_COLS:
        if c not in cols: cols.append(c)
    return rows, cols


def write(path, rows, cols):
    try:
        with open(path, 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore'); w.writeheader(); w.writerows(rows)
    except PermissionError: sys.exit(f'STOP: {path} is open in another program (Excel?). Close it and run the same command again. Nothing was changed.')


def key(r): return (r.get('channel_id') or '').strip() or f"{r.get('channel')}|{email_of(r.get('emails'))}"


def slug(r, taken):
    """the folder name of a YouTuber's sample: the channel name in plain letters"""
    base = re.sub(r'[^A-Za-z0-9]+', '-', r.get('channel') or '').strip('-')[:40] or 'channel-' + (r.get('channel_id') or 'x')[-8:]; name = base; k = 2
    while name in taken: name = f'{base}-{k}'; k += 1
    return name


def newest_video(channel_id):
    """The title of the channel's newest upload, from YouTube's public feed of the channel. '' when it cannot be read."""
    if not re.fullmatch(r'UC[\w-]{22}', channel_id or ''): return ''
    try:
        with urllib.request.urlopen(f'https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}', timeout=10) as f: feed = f.read().decode('utf-8', 'replace')
    except Exception: return ''
    m = re.search(r'<entry>.*?<title>(.*?)</title>', feed, re.S)   # ponytail: the newest upload can be a Short; filter on the video's length if that reads wrong
    return html.unescape(m.group(1)).strip() if m else ''


def draft(x, r, out):
    """one email as a text file. For a new email: the video the sample is cut from, and where the sample goes"""
    new = x['kind'] == 'new'; body = FIRST.replace('[video title]', (r.get('latest_video') or '').strip() or '[video title]') if new else FOLLOW[int(x['kind'][-1]) - 1]
    head = (f"Sample from: {x['video']}\nSample folder: {x['folder']}\n"
            + ("Topic for follow-up 1: [topic]\n[preview and link] = the link to their sample in your Google Drive folder \"samples\". Instantly emails are plain text, so no preview picture. Leave it as it is.\n" if x['sent_from'] == INSTANTLY else
               "[preview and link] = preview.gif from that folder, and the link to their sample in your Google Drive folder \"samples\" (it must open for someone who is not signed in)\n") if new else
            f"Send as: a reply to your first email to them (sent {(r.get('date_sent') or '').strip()}). \"deliver.py all\" puts it in Gmail as a reply draft. By hand: open that email in Sent, click Reply and paste the text. The subject stays as it is.\n")
    latest = r.get('latest_video', '')
    if x['kind'] == 'follow-up 1':                              # this one names their latest video, and days have passed since the list was made
        t = newest_video(r.get('channel_id')); latest = f'{t}  (checked today)' if t else f'{latest}  (from your list, could not be checked today: look at their channel)'
    text = f"From: {x['sent_from']}\nTo: {x['to']}\nSubject: {SUBJECT}\n{head}About: {r.get('channel')}  {r.get('channel_link', '')}\nTheir latest video: {latest}\n\n{body}\n"
    name = f"{x['n']:02d}_{x['kind'].replace(' ', '-')}_{re.sub(r'[^A-Za-z0-9]+', '-', x['channel'] or 'channel').strip('-')[:40]}.txt"
    (out / name).write_text(text, encoding='utf-8'); x['draft'] = str((out / name).resolve())


def show(x):
    print(f"{x['n']:2d}. {x['kind']:11s} from {x['sent_from']:28s} to {x['to']:34s} {x['channel']}")
    if x['kind'] == 'new': print(f"      sample from {x['video']}  in  {x['folder']}")


def fill(x, r, taken):
    """a new email: the video its sample is cut from and the folder the sample is made in"""
    x.update(key=key(r), video=(r.get('latest_video_link') or '').strip(), video_title=(r.get('latest_video') or '').strip(), folder=str(Path('samples') / slug(r, taken)))
    taken.add(Path(x['folder']).name)


def today_cmd(path, today, want=None):
    if not Path('outreach.json').exists(): sys.exit('STOP: first tell it your Gmail addresses: python outreach.py addresses you@gmail.com [second@gmail.com]')
    cfg = json.loads(Path('outreach.json').read_text(encoding='utf-8')); addresses = cfg['addresses']; inst = (cfg.get('instantly') or {}).get('campaign_id')
    rows, _ = read(path); items, notes = plan(rows, addresses, today, want, bool(inst))
    if inst: notes.insert(0, f'New emails go through Instantly (campaign "{cfg["instantly"].get("campaign", "")}"). Fill "Topic for follow-up 1" in each new draft too.')
    out = Path('outbox') / today.isoformat(); out.mkdir(parents=True, exist_ok=True); taken = set()
    for f in list(out.glob('*.txt')) + [out / 'skipped.json', out / 'samples.json']: f.unlink(missing_ok=True)
    print(f'{today}: {sum(1 for x in items if x["kind"] != "new")} follow-ups and {sum(1 for x in items if x["kind"] == "new")} new emails\n')
    for x in items:
        r = rows[x['row']]; x['key'] = key(r)
        if x['kind'] == 'new': fill(x, r, taken)
        draft(x, r, out); show(x)
    (out / 'plan.json').write_text(json.dumps(items, indent=1), encoding='utf-8')
    for n in notes: print('\nNOTE:', n)
    print(f'\nDrafts: {out}/\nNext, without asking: make the sample of every new one from its "sample from" link, each in its own folder, one after another (outreach.md, step 2). Then: python outreach.py samples')


def skip_cmd(path, today, n, why):
    """a new email whose video gives no sample: mark the YouTuber in the list and put the next one of the list in its place"""
    out = Path('outbox') / today.isoformat(); pj = out / 'plan.json'
    if not pj.exists(): sys.exit(f'STOP: no plan for {today}. Run "today" first.')
    items = json.loads(pj.read_text(encoding='utf-8')); x = next((x for x in items if str(x['n']) == n and x['kind'] == 'new'), None)
    if x is None: sys.exit(f'STOP: {n} is not a new email of today\'s plan.')
    rows, cols = read(path); by = {key(r): r for r in rows}; r = by.get(x['key'])
    if r is not None: r['sample_skipped'] = f'{today}: {why}'
    write(path, rows, cols)
    sk = json.loads((out / 'skipped.json').read_text(encoding='utf-8')) if (out / 'skipped.json').exists() else []
    sk.append(dict(channel=x['channel'], video=x['video'], why=why)); (out / 'skipped.json').write_text(json.dumps(sk, indent=1), encoding='utf-8')
    Path(x['draft']).unlink(missing_ok=True); used = {y['key'] for y in items}; nxt = next((i for i in fresh_rows(rows) if key(rows[i]) not in used), None)
    print(f"{x['channel']}: no sample ({why}). Marked in the list, so it is not planned again.")
    if nxt is None: items.remove(x); print('The list has no more YouTubers with an email to write to: nobody takes its place.')
    else:
        r = rows[nxt]; x.update(row=nxt, to=email_of(r.get('emails')), channel=r.get('channel')); fill(x, r, {Path(y['folder']).name for y in items if y is not x and y.get('folder')})
        draft(x, r, out); print('In its place:'); show(x)
    pj.write_text(json.dumps(items, indent=1), encoding='utf-8')


def samples_cmd(today):
    """the hand-over after the samples: which are ready and where. Writes outbox/<date>/samples.json and prints the day's summary"""
    out = Path('outbox') / today.isoformat(); pj = out / 'plan.json'
    if not pj.exists(): sys.exit(f'STOP: no plan for {today}. Run "today" first.')
    items = json.loads(pj.read_text(encoding='utf-8')); sk = json.loads((out / 'skipped.json').read_text(encoding='utf-8')) if (out / 'skipped.json').exists() else []; got = []
    for x in items:
        if x['kind'] != 'new': continue
        d = Path(x['folder']).resolve(); f = {k: d / v for k, v in (('sample', 'sample.mp4'), ('preview', 'preview.gif'), ('still', 'still.jpg'))}; rep = d / 'report.json'
        failed = [k for k, v in json.loads(rep.read_text(encoding='utf-8')).get('checks', {}).items() if not v] if rep.exists() else []
        got.append(dict(n=x['n'], channel=x['channel'], to=x['to'], **{'from': x['sent_from']}, draft=x['draft'], ready=all(p.exists() for p in f.values()), **{k: str(p) for k, p in f.items()},
                        video=x['video'], video_title=x['video_title'], checks_failed=failed))
    (out / 'samples.json').write_text(json.dumps(dict(date=today.isoformat(), samples=got, skipped=sk), indent=1), encoding='utf-8')
    ready = [g for g in got if g['ready']]
    print(f"{today}: {len(ready)} of {len(got)} samples are ready" + (f", {len(sk)} YouTuber{'s' if len(sk) > 1 else ''} skipped" if sk else '') + '.\n')
    for g in got:
        print(f"{g['n']:2d}. {'ready   ' if g['ready'] else 'NOT MADE'}  {g['channel']}" + (f"\n      {g['sample']}" + (f"\n      sound checks that failed: {', '.join(g['checks_failed'])}" if g['checks_failed'] else '') if g['ready'] else ''))
    for k in sk: print(f"    skipped   {k['channel']}: {k['why']}")
    print(f"\nDrafts and the hand-over file: {out.resolve()}  (samples.json lists every sample, its preview, its still and its draft)\nNobody has listened to the samples: the member does the one-minute check on each before anything is sent.")


def sent_cmd(path, today, which):
    pj = Path('outbox') / today.isoformat() / 'plan.json'
    if not pj.exists(): sys.exit(f'STOP: no plan for {today}. Run "today" first.')
    items = json.loads(pj.read_text(encoding='utf-8')); rows, cols = read(path); by = {key(r): r for r in rows}; done = 0
    for x in items:
        if which != ['all'] and str(x['n']) not in which: continue
        r = by.get(x['key'])
        if r is None: print(f"NOTE: {x['channel']} is no longer in the list, not logged"); continue
        if which == ['all'] and x['kind'] == 'new' and not (Path(x['folder']) / 'sample.mp4').exists():   # a day that stopped early: no sample was made, so nothing was sent
            print(f"NOTE: {x['channel']}: no sample was made, so it is not logged. It is planned again tomorrow."); continue
        if x['kind'] == 'new': r['date_sent'], r['sent_from'], r['which_email'] = today.isoformat(), x['sent_from'], x['to']
        else:
            k = int(x['kind'][-1]); r[f'follow_up_{k}'] = today.isoformat()
            for j in range(1, k):
                if not (r.get(f'follow_up_{j}') or '').strip(): r[f'follow_up_{j}'] = 'skipped'
        done += 1
    write(path, rows, cols); print(f'{done} logged in {path} for {today}.')


def check():
    D = datetime.date(2027, 1, 20); ago = lambda n: (D - datetime.timedelta(days=n)).isoformat()
    row = lambda n, **k: dict(dict(channel=f'c{n}', channel_id=f'id{n}', emails=f'x{n}@y.com', latest_video_link=f'https://youtu.be/v{n}', date_sent='', sent_from='', which_email='', follow_up_1='', follow_up_2='', follow_up_3='', reply='', already_contacted=''), **k)
    A, B = 'a@gmail.com', 'b@gmail.com'
    it, _ = plan([row(n) for n in range(12)], [A, B], D)                       # a fresh list, two addresses: ten from the first, the last two from the second
    assert [x['sent_from'] for x in it] == [A] * 10 + [B] * 2 and all(x['kind'] == 'new' for x in it)
    assert len(plan([row(n) for n in range(12)], [A], D)[0]) == 10               # one address: ten
    fu = lambda n, days, **k: row(n, date_sent=ago(days), sent_from=A, **k)
    it, notes = plan([fu(n, 3) for n in range(20)] + [row(100 + n) for n in range(12)], [A, B], D)   # 20 follow-ups due + 10 new = 30: allowed
    assert sum(x['kind'] == 'follow-up 1' for x in it) == 20 and sum(x['kind'] == 'new' and x['sent_from'] == A for x in it) == 10 and it[0]['kind'] != 'new'
    it, notes = plan([fu(n, 3) for n in range(27)] + [row(100 + n) for n in range(12)], [A], D)      # 27 due, limit 30: three new, seven wait
    assert sum(x['kind'] == 'new' for x in it) == 3 and any('wait for tomorrow' in n for n in notes)
    it, _ = plan([fu(0, 40)] + [fu(n, 3) for n in range(1, 27)] + [row(100 + n) for n in range(9)], [A], D)   # an old address has the same limit of 30
    assert sum(x['kind'] != 'new' for x in it) == 27 and sum(x['kind'] == 'new' for x in it) == 3
    it, _ = plan([row(1, date_sent=ago(8), sent_from=B), row(2, date_sent=ago(8), sent_from=B, reply='yes'), row(3, date_sent=ago(30), sent_from=A, follow_up_3=ago(9)),
                  row(4, date_sent=ago(2), sent_from=A), row(5, date_sent=ago(22), sent_from=A, follow_up_1=ago(19), follow_up_2=ago(15))], [A, B], D)
    got = {x['channel']: (x['kind'], x['sent_from']) for x in it}
    assert got == {'c1': ('follow-up 2', B), 'c5': ('follow-up 3', A)}, got       # same address as the first email; a reply or three follow-ups ends it; day 2 is too early
    many = [row(n) for n in range(40)]
    assert len(plan(many, [A], D, 10)[0]) == 10                                   # "do ten" from one address: ten
    it, _ = plan(many, [A, B], D, 5); assert [x['sent_from'] for x in it] == [A] * 3 + [B] * 2          # a number is spread over the addresses
    it, notes = plan(many, [A], D, 40); assert len(it) == 30 and any('other 10 wait' in n for n in notes)   # over the daily limit: said out loud, the rest waits
    it, notes = plan([fu(n, 3) for n in range(27)] + many, [A], D, 5); assert sum(x['kind'] == 'new' for x in it) == 3 and any('other 2 wait' in n for n in notes)
    rows = [row(0, sample_skipped='x'), row(1, latest_video_link=''), row(2), row(3, already_contacted='yes'), row(4)]
    assert fresh_rows(rows) == [2, 4]                                              # skipped, no video link, already contacted: not planned
    assert slug(dict(channel='AI With Someone'), set()) == 'AI-With-Someone' and slug(dict(channel='AI With Someone'), {'AI-With-Someone'}) == 'AI-With-Someone-2'
    assert slug(dict(channel='持械入宋', channel_id='UC12345678abcd'), set()) == 'channel-5678abcd'
    it, _ = plan([row(1, date_sent=ago(8), sent_from=INSTANTLY), row(2, date_sent=ago(8), sent_from=A)] + [row(10 + n) for n in range(30)], [A], D, None, True)
    assert [(x['kind'], x['sent_from']) for x in it[:1]] == [('follow-up 2', A)] and sum(x['kind'] == 'new' and x['sent_from'] == INSTANTLY for x in it) == 25 and len(it) == 26, it[:2]   # Instantly rows get no Gmail follow-up; 25 new
    it, _ = plan([row(10 + n) for n in range(30)], [A], D, 7, True); assert len(it) == 7 and all(x['sent_from'] == INSTANTLY for x in it)
    assert newest_video('id1') == '' and newest_video('') == ''     # not a channel id: no request is made, the list's title is kept
    import contextlib, io, os, tempfile                              # "sent all" after a day that stopped early: the YouTuber whose sample was never made is not logged
    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
        here = os.getcwd(); os.chdir(t)
        try:
            write('l.csv', [row(1), row(2)], list(row(1))); Path('outreach.json').write_text(json.dumps(dict(addresses=[A])), encoding='utf-8'); today_cmd('l.csv', D)
            Path('samples/c1').mkdir(parents=True); Path('samples/c1/sample.mp4').touch(); sent_cmd('l.csv', D, ['all']); got = [r['date_sent'] for r in read('l.csv')[0]]
            sent_cmd('l.csv', D, ['2']); named = [r['date_sent'] for r in read('l.csv')[0]]
        finally: os.chdir(here)
    assert got == [D.isoformat(), ''] and named == [D.isoformat()] * 2, (got, named)   # a number the member names is still logged as said
    print('self-check ok')


if __name__ == '__main__':
    a = sys.argv[1:]
    def take(k, d):
        if k in a: i = a.index(k); v = a[i + 1]; del a[i:i + 2]; return v
        return d
    path = take('--list', 'youtubers.csv'); today = day(take('--date', datetime.date.today().isoformat())) or sys.exit('STOP: --date needs a date like 2026-12-25')
    if a[:1] == ['--check']: check()
    elif a[:1] == ['addresses'] and len(a) > 1:
        bad = [x for x in a[1:] if not re.fullmatch(r'[\w.+-]+@[\w-]+(\.[\w-]+)+', x)]
        if bad: sys.exit(f'STOP: not an email address: {bad}')
        Path('outreach.json').write_text(json.dumps(dict(addresses=[x.lower() for x in a[1:]]), indent=1), encoding='utf-8'); print('Saved:', ', '.join(a[1:]), '\nOnly addresses you already use. Do not make a new Gmail for this.')
    elif a[:1] == ['today']:
        if len(a) > 1 and not a[1].isdigit(): sys.exit('STOP: "today" takes one number at most: how many new YouTubers, like "today 10"')
        today_cmd(path, today, int(a[1]) if len(a) > 1 else None)
    elif a[:1] == ['skip'] and len(a) > 2: skip_cmd(path, today, a[1], ' '.join(a[2:]))
    elif a[:1] == ['samples']: samples_cmd(today)
    elif a[:1] == ['sent'] and len(a) > 1: sent_cmd(path, today, a[1:])
    else: print(__doc__)
