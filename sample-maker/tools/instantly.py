#!/usr/bin/env python3
"""instantly.py: the 100 dollar method. Your new emails go out through Instantly instead of Gmail, with their follow-ups.
It never launches a campaign and never sends an email itself: you press Launch in Instantly.

  python instantly.py check                 is Instantly connected, and which sending addresses does it have
  python instantly.py campaign "Your name"  makes the campaign in Instantly: the first email, the three follow-ups, your sending addresses.
                                            It is NOT launched. You open it in Instantly, read the four emails and press Launch yourself.
                                            Add --timezone America/Detroit for another sending time zone (default America/Chicago).
  python instantly.py status                is the campaign launched
  python instantly.py --test                self-check, needs no account

The day itself needs no command from here: "python deliver.py all" puts each new YouTuber into the campaign with the link to their sample.

Once, before all of this: composio link instantly   (the member pastes their own Instantly API key on the page that opens)
"""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))      # its two sister tools sit next to it
import deliver, outreach
from deliver import stop, run_tool, first

NAME = 'YouTuber samples'
VARS = {'[Name]': '{{firstName}}', '[niche]': '{{niche}}', '[video title]': '{{video_title}}', '[preview and link]': '{{sample_link}}', '[topic]': '{{topic}}'}
TOPIC = 'Topic for follow-up 1'
# Instantly's status numbers: 0 draft, 1 running, 2 paused, 3 completed, 4 running its follow-ups. A launched campaign with nobody left to write to
# shows 3 ("Completed"), also right after Launch while it is still empty; it starts again by itself when a YouTuber is added (seen 26 Dec 2026).
LAUNCHED = (1, 3, 4)


def connected():
    return [c for c in deliver.composio('connections', 'list').get('instantly', []) if c.get('status') == 'ACTIVE']


def need():
    if not connected(): stop('Instantly is not connected. The member runs this once and pastes their own Instantly API key on the page that opens: composio link instantly')


def dicts(x, key, out=None):
    """every dict with `key`, anywhere in an answer"""
    out = [] if out is None else out
    if isinstance(x, dict):
        if key in x: out.append(x)
        for v in x.values(): dicts(v, key, out)
    elif isinstance(x, list):
        for v in x: dicts(v, key, out)
    return out


def accounts():
    return [a for a in dicts(run_tool('INSTANTLY_LIST_ACCOUNTS', {'limit': 100}), 'email') if '@' in str(a.get('email'))]


def steps(your_name):
    """The four emails, word for word from outreach.py, with Instantly's variables in place of the [parts]. The follow-ups have no subject, so they stay in the same conversation."""
    gaps = [outreach.FOLLOW_DAYS[0], outreach.FOLLOW_DAYS[1] - outreach.FOLLOW_DAYS[0], outreach.FOLLOW_DAYS[2] - outreach.FOLLOW_DAYS[1], 0]   # days until the NEXT email: 3, 7 and 21 days after the first
    out = []
    for i, text in enumerate([outreach.FIRST] + outreach.FOLLOW):
        for k, v in VARS.items(): text = text.replace(k, v)
        text = text.replace('[Your name]', your_name)
        if deliver.BRACKET.search(text): stop('a part of the email has no Instantly variable: ' + deliver.BRACKET.search(text).group(0))
        body = '<div><br /></div>'.join(f'<div>{p}</div>' for p in text.split('\n\n'))     # Instantly's own way of writing lines. With bare <br /> between lines it dropped the whole text (seen 26 Dec 2026)
        out.append({'type': 'email', 'delay': gaps[i], 'variants': [{'subject': outreach.SUBJECT if i == 0 else '', 'body': body}]})
    return out


def config(): return json.loads(Path('outreach.json').read_text(encoding='utf-8')) if Path('outreach.json').exists() else stop('run this in the folder of your list, after: python outreach.py addresses you@gmail.com')


def check():
    need(); acc = accounts()
    print(f'Instantly is connected. {len(acc)} sending address{"" if len(acc) == 1 else "es"}:')
    for a in acc: print('  ', a.get('email'), ' | status', a.get('status'), ' | warm-up', a.get('warmup_status', a.get('warmup', {}).get('status') if isinstance(a.get('warmup'), dict) else '?'))
    if not acc: print('   none: connect and warm up your addresses in Instantly first (Email accounts).')
    c = config().get('instantly')
    print(f'Campaign: "{c["campaign"]}" is made.' if c else 'Campaign: not made yet. python instantly.py campaign "Your name"')


def campaign(your_name, timezone):
    need(); cfg = config()
    if cfg.get('instantly'): stop(f'the campaign "{cfg["instantly"].get("campaign")}" is already made. Open it in Instantly.')
    acc = [a['email'] for a in accounts()]
    if not acc: stop('Instantly has no sending address yet. Connect and warm up your addresses first (Email accounts).')
    data = {'name': NAME, 'sequences': [{'steps': steps(your_name)}], 'email_list': acc, 'text_only': True, 'first_email_text_only': True,
            'stop_on_reply': True, 'open_tracking': False, 'link_tracking': False,
            'campaign_schedule': {'schedules': [{'name': 'Every day', 'timing': {'from': '09:00', 'to': '17:00'}, 'days': {str(d): True for d in range(7)}, 'timezone': timezone}]}}
    got = first(run_tool('INSTANTLY_CREATE_CAMPAIGN', data), 'id')
    if not got: stop('Instantly gave no campaign id back')
    cfg['instantly'] = {'campaign_id': got['id'], 'campaign': NAME, 'your_name': your_name}
    Path('outreach.json').write_text(json.dumps(cfg, indent=1), encoding='utf-8')
    print(f'The campaign "{NAME}" is made in Instantly with {len(acc)} sending address{"" if len(acc) == 1 else "es"}: the first email and three follow-ups after 3 days, 1 week and 3 weeks.\n'
          'It is NOT launched. Open Instantly, Campaigns, open it, read the four emails, check Schedule and Options, and press Launch yourself.')


def state(cid): return (first(run_tool('INSTANTLY_GET_CAMPAIGN', {'id': cid}), 'status') or {}).get('status')


def launched(cid): return state(cid) in LAUNCHED


def status():
    need(); c = config().get('instantly') or stop('no campaign yet: python instantly.py campaign "Your name"')
    st = state(c['campaign_id'])
    print(f'"{c["campaign"]}": ' + ('launched, it is sending.' if st in (1, 4) else 'launched, with nobody left to write to. It sends again as soon as a YouTuber is added.' if st == 3 else
                                  'PAUSED. Press Resume in Instantly.' if st == 2 else 'NOT launched. Nothing goes out until you press Launch in Instantly.'))


def parse(text):
    """A filled new-email draft -> the values Instantly needs. The draft must still be the classroom email, word for word, with only the [parts] filled in."""
    head, _, body = text.partition('\n\n')
    rx = re.escape(outreach.FIRST)
    for part, name in (('[Name]', 'name'), ('[niche]', 'niche'), ('[video title]', 'video_title'), ('[preview and link]', 'link'), ('[Your name]', 'your_name')):
        rx = rx.replace(re.escape(part), f'(?P<{name}>.+?)')
    m = re.fullmatch(rx, body.strip())
    if not m: return None
    v = {k: s.strip() for k, s in m.groupdict().items()}
    t = re.search(rf'^{re.escape(TOPIC)}:[ \t]*(.*)$', head, re.M); v['topic'] = t.group(1).strip() if t else ''
    return v


def add(items, done, done_file):
    """Today's new YouTubers with a finished sample go into the launched campaign, each with the link to their sample. Called by deliver.py all."""
    need(); c = config().get('instantly') or stop('no Instantly campaign yet: python instantly.py campaign "Your name"')
    st = state(c['campaign_id'])
    if st == 2: stop(f'the campaign "{c["campaign"]}" is paused. Press Resume in Instantly, then run this again.')
    if st not in LAUNCHED: stop(f'the campaign "{c["campaign"]}" is not launched. Open it in Instantly, read the four emails and press Launch. Then run this again.')
    have = {d['draft_file'] for d in done}; folder = None
    for it in items:
        if str(it['draft']) in have: print(f'already done {it.get("channel")}'); continue
        h, _ = deliver.read_draft(it['draft']); v = parse(Path(it['draft']).read_text(encoding='utf-8'))
        if v is None: stop(f'the draft of {it.get("channel")} is no longer the classroom email word for word. Only fill the [parts]: {it["draft"]}')
        empty = [k for k in ('name', 'niche', 'video_title', 'your_name', 'topic') if not v[k] or deliver.BRACKET.fullmatch(v[k])]
        if empty: stop(f'the draft of {it.get("channel")} still has empty parts, fill them first: ' + ', '.join(empty))
        folder = folder or deliver.folder_id(); video = Path(it['sample'])
        fid, link = deliver.upload(video, f'{video.parent.name} sample.mp4', folder)
        lead = {'email': h['to'], 'first_name': v['name'], 'custom_variables': {'niche': v['niche'], 'video_title': v['video_title'], 'sample_link': link, 'topic': v['topic']}}
        d = run_tool('INSTANTLY_ADD_LEADS_BULK', {'campaign_id': c['campaign_id'], 'leads': [lead], 'skip_if_in_campaign': True})
        made = dicts(d, 'email') or ((first(d, 'leads_uploaded') or {}).get('leads_uploaded') or 0) > 0     # a skipped one answers leads_uploaded 0 and no created lead
        where = 'in the campaign' if made else 'NOT ADDED (Instantly skipped it: already in the campaign, or the address was refused)'
        done.append({'draft_file': str(it['draft']), 'kind': 'instantly', 'to': h['to'], 'from': outreach.INSTANTLY, 'drive_file': fid, 'link': link, 'added': bool(made)})
        done_file.write_text(json.dumps(done, indent=1), encoding='utf-8')
        print(f'{where}  {h["to"]}  |  {link}')


def test():
    s = steps('Sam'); assert [x['delay'] for x in s] == [3, 4, 14, 0] and s[0]['variants'][0]['subject'] == 'Partnership' and all(x['variants'][0]['subject'] == '' for x in s[1:])
    b = s[0]['variants'][0]['body']; assert all(v in b for v in ('{{firstName}}', '{{niche}}', '{{video_title}}', '{{sample_link}}')) and b.endswith('<div>Sam</div>') and b.startswith('<div>Hello {{firstName}},</div><div><br /></div><div>I am') and '[' not in b and '\n' not in b
    assert '{{topic}}' in s[1]['variants'][0]['body'] and '{{firstName}}' in s[3]['variants'][0]['body']
    f = outreach.FIRST.replace('[Name]', 'Ana').replace('[niche]', 'AI tools').replace('[video title]', 'I built "X" (free)').replace('[Your name]', 'Sam')
    v = parse(f'From: instantly\nTo: a@b.com\n{TOPIC}: building your own X\n\n{f}\n')
    assert v == {'name': 'Ana', 'niche': 'AI tools', 'video_title': 'I built "X" (free)', 'link': '[preview and link]', 'your_name': 'Sam', 'topic': 'building your own X'}, v
    assert parse('From: instantly\n\n' + f.replace('completely free', 'free')) is None            # a changed sentence is refused
    assert parse(f'From: instantly\n{TOPIC}: [topic]\n\n{f}')['topic'] == '[topic]'               # an empty topic is caught by add()
    clash = [f.__name__ for f in (add, campaign, check, status) for v in f.__code__.co_varnames if callable(globals().get(v))]; assert not clash, clash   # a local name must never hide one of this file's functions (26 Dec 2026: "state" did, in add)
    assert 3 in LAUNCHED and 0 not in LAUNCHED and 2 not in LAUNCHED          # completed counts as launched; draft and paused do not
    print('self-check ok')


if __name__ == '__main__':
    a = sys.argv[1:]; tz = 'America/Chicago'
    if '--timezone' in a: i = a.index('--timezone'); tz = a[i + 1]; del a[i:i + 2]
    if a[:1] == ['--test']: test()
    elif a[:1] == ['check']: check()
    elif a[:1] == ['campaign'] and len(a) == 2: campaign(a[1], tz)
    elif a[:1] == ['status']: status()
    else: print(__doc__)
