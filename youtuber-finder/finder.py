"""YouTuber finder: give it a niche, get a list of YouTube channels to email (youtubers.csv).

    python finder.py "ai automation" "n8n tutorial" "claude code"    find channels and add them to your list
    python finder.py --underperformed "ai automation"                 month 2: only channels with a recent video
                                                                      well below their usual views
    python finder.py                                                  no phrases: bring your list up to date
    python finder.py --check                                          self-check, needs no internet and no key

Needs a free YouTube Data API key in key.txt next to this file (README.md shows how to make one).
Python standard library only. The same file runs on Windows, Mac and Linux.

How it works: YouTube's API searches recent videos for your phrases, the channels behind them are
kept if their subscriber count fits, and each kept channel's last 15 long videos are read from its
public RSS feed (titles, views, descriptions). Emails and paid-product links are read from the channel
description and those video descriptions. Nothing is read from YouTube's web pages or from Skool, and
the address behind YouTube's "View email address" button is never fetched: you get the link and click
it yourself.
"""
import argparse, csv, html, io, json, os, re, shutil, statistics, sys, threading, time
import urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent

# ---- the knobs: change a value, save the file, run it again ------------------------------------
IDEAL = (50_000, 200_000)   # the ideal YouTuber: big enough to pay, small enough to answer. Marked, and sorted first
KEEP = (20_000, 500_000)    # new channels outside this are left out of the list
FIRST_COUNTRIES = ("US", "GB", "CA", "AU")   # sorted first. No channel is left out for its country
ACTIVE_DAYS = 60            # leave out new channels with no long video in this many days
NICHE_MIN = 2               # leave out a new channel unless this many of its last 15 titles hold a word of your phrases (0 = keep all)
LOW = 0.5                   # "well below usual" = under half the channel's usual views ...
LOW_AGE = (7, 30)           # ... for the newest video this many days old (younger ones are still collecting views)
SEARCH_DAYS = 120           # search only videos published in this many days
REFRESH_DAYS = 14           # every run reads again the rows older than this (YouTube's rule: no numbers kept past 30 days)
SHARED_LIST = ""            # the shared "already contacted" list: the Google Sheet's "Publish to web" link, as CSV
SHARED_FORM = ""            # the Google Form that adds a channel to it: its pre-filled link, cut right after "entry.123456="
# ----------------------------------------------------------------------------------------------

UA = {"User-Agent": "youtuber-finder/1.0 (python urllib)"}
COLS = ["view_email_link", "emails", "email_found_in",
        "channel", "channel_link", "subscribers", "ideal_range", "country",
        "paid_product", "paid_product_type", "paid_product_link",
        "latest_video", "latest_video_link", "latest_video_date", "latest_video_views",
        "usual_views", "below_usual", "below_usual_video", "below_usual_link", "below_usual_views",
        "finder", "already_contacted", "found_on", "found_with", "checked", "channel_id",
        "date_sent", "sent_from", "which_email", "follow_up_1", "follow_up_2", "follow_up_3", "reply"]
LOG_COLS = COLS[-7:]        # yours to fill in; the finder never touches them

KEY = ""
LOCK = threading.Lock()
USED = {"searches": 0, "units": 0, "rss_failed": 0, "pages": 0, "inactive": 0, "off_niche": 0, "taken": 0}


# ---- the internet ----------------------------------------------------------------------------
class _ToSkool(Exception):
    pass


class _NoSkool(urllib.request.HTTPRedirectHandler):
    """Follow redirects, but never onto skool.com: Skool's terms forbid reading its pages by program."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if host(newurl).endswith("skool.com"):
            raise _ToSkool(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


OPEN = urllib.request.build_opener(_NoSkool)


def fetch(url, timeout=12, limit=700_000):
    """A public page: (final url after redirects, text). A link that leads to Skool gives (the Skool link, "")."""
    if host(url).endswith("skool.com"):
        return url, ""
    try:
        with OPEN.open(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
            return r.geturl(), r.read(limit).decode("utf-8", "replace")
    except _ToSkool as e:
        return e.args[0], ""


def api(method, **params):
    """One YouTube Data API call. The key travels in a header, so it never shows in a URL or an error."""
    with LOCK:
        USED["searches" if method == "search" else "units"] += 1    # failed calls cost quota too
    req = urllib.request.Request(f"https://www.googleapis.com/youtube/v3/{method}?" + urllib.parse.urlencode(params),
                                 headers={"X-Goog-Api-Key": KEY, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            err = json.load(e)["error"]
            reason = err["errors"][0]["reason"] if err.get("errors") else err.get("status", "")
            if "API key not valid" in err.get("message", ""):
                reason = "keyInvalid"
        except Exception:
            reason = f"HTTP {e.code}"
        raise RuntimeError(reason) from None
    except OSError:
        raise RuntimeError("offline") from None


WHY = {"quotaExceeded": "Today's free quota is used up. It starts again at midnight Pacific Time.",
       "dailyLimitExceeded": "Today's free quota is used up. It starts again at midnight Pacific Time.",
       "rateLimitExceeded": "Too many calls at once. Wait a minute and run it again.",
       "keyInvalid": "YouTube says the key in key.txt is not valid. Copy it again from the Google Cloud console (README.md, step 2).",
       "accessNotConfigured": "The YouTube Data API v3 is not switched on for your key's project (README.md, step 2).",
       "API_KEY_SERVICE_BLOCKED": "Your key is restricted to other APIs. Allow the YouTube Data API v3 for it (README.md, step 2).",
       "offline": "YouTube could not be reached. Check your internet connection and run it again."}


def channels(ids):
    """Today's name, subscribers, country and description for these channel ids. 50 channels = 1 quota unit."""
    out = {}
    for i in range(0, len(ids), 50):
        for c in api("channels", part="snippet,statistics", id=",".join(ids[i:i + 50]), maxResults=50).get("items", []):
            st, sn = c["statistics"], c["snippet"]
            out[c["id"]] = {"id": c["id"], "title": sn.get("title", ""), "handle": sn.get("customUrl", ""),
                            "subs": 0 if st.get("hiddenSubscriberCount") else int(st.get("subscriberCount", 0)),
                            "country": sn.get("country", ""), "text": sn.get("description", "")}
    return out


def shared_ids():
    """The channels on the shared "already contacted" list. Empty while that list is not set up."""
    if not SHARED_LIST:
        return set()
    try:
        return set(re.findall(r"UC[\w-]{22}", fetch(SHARED_LIST, limit=30_000_000)[1]))
    except Exception:
        print("  The shared list could not be read today, so channels other members emailed are not marked.")
        return set()


# ---- reading text ----------------------------------------------------------------------------
EMAIL = re.compile(r"[A-Za-z0-9][A-Za-z0-9._%+-]*@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
NOT_EMAIL = re.compile(r"\.(png|jpe?g|gif|webp|svg|css|js)$|@(example|domain|email|yourdomain|sentry|wixpress)\.|sentry\.io$|"
                       r"^(you|your|name|email|user|username|example)@", re.I)
WRITTEN_OUT = re.compile(r"[\w.]+\s*[\[({]\s*at\s*[\])}]\s*[\w-]+", re.I)     # "name [at] gmail [dot] com"
FREE_MAIL = re.compile(r"@(gmail|googlemail|outlook|hotmail|live|yahoo|icloud|me|proton|protonmail|pm|aol|gmx|zoho)\.[a-z.]+$")
URL = re.compile(r"https?://[^\s<>\"'`\\)\]]+", re.I)
BARE = re.compile(r"(?<![/\w.@-])((?:www\.)?(?:skool|whop|patreon)\.com/)", re.I)
GENERIC = set("a an and the for to of in on with how what why your you my this that best top new free full easy guide tutorial "
              "tutorials tips ideas beginners beginner explained course step by vs week news use using make get build start learn".split())


def emails(text):
    out = []
    for e in EMAIL.findall(text or ""):
        e = e.strip(".").lower()
        if e not in out and not NOT_EMAIL.search(e):
            out.append(e)
    return out


def links(text):
    return [u.rstrip(".,;:!?*") for u in URL.findall(BARE.sub(r"https://\1", text or ""))]


def host(url):
    return urllib.parse.urlsplit(url).netloc.lower().removeprefix("www.")


def same(url):
    """Two spellings of one link count as the same link, and so do all links into one Skool group."""
    if skool_slug(url):
        return "skool.com/" + skool_slug(url)
    p = urllib.parse.urlsplit(url)
    return (p.netloc.lower().removeprefix("www.") + p.path.rstrip("/")).lower()


def niche_words(phrases):
    """A pattern for the words of your phrases that carry the niche ("n8n tutorial for beginners" -> n8n).
    None switches the niche check off.
    ponytail: word stems, not meaning, so a narrow phrase makes a narrow check. Upgrade path: your own word list."""
    stems = set()
    for w in re.findall(r"[a-z0-9][a-z0-9.+#-]*", " ".join(phrases).lower()):
        if len(w) > 1 and w not in GENERIC:
            s = re.sub(r"(ing|ions?|ment|ers?|ed|es|s|e)$", "", w)
            stems.add(s if len(s) >= 4 else w)                 # automation -> automat: finds automate and automated too
    if not stems or not NICHE_MIN:
        return None
    return re.compile(r"\b(?:" + "|".join(re.escape(s) + ("" if len(s) >= 4 else r"s?\b") for s in sorted(stems)) + ")", re.I)


# ---- paid product ----------------------------------------------------------------------------
SKOOL_NOT_A_GROUP = {"signup", "discovery", "refer", "games", "login", "legal", "settings", "affiliate-program", "about", "careers"}
SELLS = [(r"(^|\.)(whop\.com|patreon\.com|memberful\.com|circle\.so|mn\.co)$", "membership"),
         (r"(^|\.)(gumroad\.com|teachable\.com|thinkific\.com|kajabi\.com|mykajabi\.com|podia\.com|udemy\.com|maven\.com|"
          r"stan\.store|payhip\.com|lemonsqueezy\.com|learnworlds\.com|hotmart\.com|systeme\.io)$", "course")]
BOOKING = r"(^|\.)(calendly\.com|cal\.com|tidycal\.com|topmate\.io|savvycal\.com)$"
WORDS = [("course", r"course|masterclass|bootcamp|academy|training|workshop|cohort|blueprint"),
         ("coaching", r"coach|mentor|consult|work-?with-?me|1-?on-?1|accelerator|mastermind"),
         ("membership", r"membership|community|inner-?circle|insiders?")]
NOT_A_SHOP = re.compile(r"(^|\.)(youtube\.com|youtu\.be|instagram\.com|twitter\.com|x\.com|tiktok\.com|facebook\.com|fb\.com|"
                        r"linkedin\.com|discord\.gg|discord\.com|t\.me|twitch\.tv|github\.com|amazon\.[a-z.]+|amzn\.to|google\.com|"
                        r"apple\.com|spotify\.com|reddit\.com|threads\.net|whatsapp\.com|bit\.ly|tinyurl\.com|geni\.us)$")


def named_like(h, name):
    """joesmith.com for the channel "Joe Smith"."""
    core, name = re.sub(r"[^a-z0-9]", "", h.rsplit(".", 1)[0]), re.sub(r"[^a-z0-9]", "", name.lower())
    return len(core) >= 4 and len(name) >= 4 and (core in name or name in core)


def skool_slug(url):
    m = re.match(r"https?://(?:www\.)?skool\.com/([a-z0-9][a-z0-9-]*)", url, re.I)
    return m.group(1).lower() if m and m.group(1).lower() not in SKOOL_NOT_A_GROUP else None


def paid(seen, name=""):
    """seen: {link: (in channel description, number of recent videos)} -> (yes | maybe | none found, type, link).
    name: the channel's handle or title, to tell the creator's own site from someone else's.
    A link the creator repeats (channel description or 2+ videos) is taken as his own; a link seen once
    may be a sponsor's or a guest's, so it only ever makes a "maybe".
    A Skool link is always a "maybe": free or paid is not known from the link, and Skool's pages are not read."""
    best = (0, "none found", "", "")
    for url, (in_channel, n) in seen.items():
        own = in_channel or n >= 2
        h, path = host(url), urllib.parse.urlsplit(url).path.lower()
        hit = None
        if skool_slug(url):
            hit = (5 if own else 2, "maybe", "skool", url)
        elif any(re.search(rx, h) and (kind := k) for rx, k in SELLS):
            hit = (6, "yes", kind, url) if own else (2, "maybe", kind, url)
        elif re.search(BOOKING, h):
            hit = (3 if own else 1, "maybe", "coaching", url)
        elif re.search(r"youtube\.com$", h) and path.endswith("/join"):
            hit = (3, "maybe", "membership", url)
        elif own and not NOT_A_SHOP.search(h) and "affiliate" not in url.lower():
            # ponytail: a word in the link, not proof of a product. Upgrade path: open the page and read it.
            kind = next((k for k, rx in WORDS if re.search(rx, h + path)), None)
            in_path = kind and kind != "membership" and re.search(dict(WORDS)[kind], path)
            if kind:
                hit = (6, "yes", kind, url) if in_path and named_like(h, name) else (4, "maybe", kind, url)
        if hit and hit[0] > best[0]:
            best = hit
    return best[1:]


# ---- a channel's videos ----------------------------------------------------------------------
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015", "m": "http://search.yahoo.com/mrss/"}


def feed(cid):
    """The channel's last 15 long videos from its public RSS feed, newest first: [{id, title, date, views, text}].
    The UULF playlist is the long uploads only, so Shorts and live streams stay out. None if the feed fails."""
    try:
        root = ET.fromstring(fetch(f"https://www.youtube.com/feeds/videos.xml?playlist_id=UULF{cid[2:]}")[1])
    except Exception:
        return None
    out = []
    for e in root.findall("a:entry", NS):
        st = e.find("m:group/m:community/m:statistics", NS)
        out.append({"id": e.findtext("yt:videoId", "", NS), "title": e.findtext("a:title", "", NS),
                    "date": e.findtext("a:published", "", NS)[:10], "views": int(st.get("views", 0)) if st is not None else 0,
                    "text": e.findtext("m:group/m:description", "", NS) or ""})
    return sorted(out, key=lambda v: v["date"], reverse=True)


def api_videos(cid):
    """The same list through the API (2 quota units), for when the RSS feed fails."""
    try:
        items = api("playlistItems", part="snippet,contentDetails", playlistId="UULF" + cid[2:], maxResults=15).get("items", [])
        ids = [i["contentDetails"]["videoId"] for i in items]
        got = api("videos", part="statistics", id=",".join(ids)).get("items", []) if ids else []
    except RuntimeError:
        return []
    views = {v["id"]: int(v["statistics"].get("viewCount", 0)) for v in got}
    out = [{"id": i["contentDetails"]["videoId"], "title": i["snippet"]["title"],
            "date": (i["contentDetails"].get("videoPublishedAt") or i["snippet"]["publishedAt"])[:10],
            "views": views.get(i["contentDetails"]["videoId"], 0), "text": i["snippet"].get("description", "")} for i in items]
    return sorted(out, key=lambda v: v["date"], reverse=True)


def usual(vids, today):
    """(usual views, the low video or None). Usual = median views of the long videos at least a week old.
    Low = the newest of those, if it is at most 30 days old and has under half the median of the others.
    Only that one video is judged: on real channels, "any recent video under half" is true for 85% of them."""
    age = lambda v: (today - date.fromisoformat(v["date"])).days
    old = [v for v in vids if age(v) >= LOW_AGE[0]]
    if len(old) < 4:
        return None, None
    v = old[0]
    low = age(v) <= LOW_AGE[1] and v["views"] < LOW * statistics.median(o["views"] for o in old[1:])
    return int(statistics.median(o["views"] for o in old)), v if low else None


# ---- one channel -> one row ------------------------------------------------------------------
LINK_PAGE = re.compile(r"(^|\.)(linktr\.ee|beacons\.ai|bio\.link|bio\.site|linkin\.bio|solo\.to|campsite\.bio|hoo\.be|komi\.io|"
                       r"msha\.ke|carrd\.co|taplink\.cc|lnk\.bio|stan\.store|flow\.page|direct\.me)$")
watch = lambda v: "https://www.youtube.com/watch?v=" + v["id"]
about = lambda cid: f"https://www.youtube.com/channel/{cid}/about"      # the page with the "View email address" button


def own_pages(ch, seen):
    """Up to 3 pages that are probably the creator's own: links in the channel description, link pages,
    and repeated links to a site named like the channel. Never a shop platform (Patreon, Udemy...) or a
    link with a referral code: the addresses on those pages belong to the platform or a sponsor."""
    out = []
    for url, (in_channel, n) in sorted(seen.items(), key=lambda kv: (not kv[1][0], -kv[1][1])):
        h = host(url)
        named = named_like(h, ch.get("handle") or ch["title"])
        if NOT_A_SHOP.search(h) or "skool.com" in h or re.search(BOOKING, h) or any(re.search(rx, h) for rx, _ in SELLS) \
                and not LINK_PAGE.search(h) or re.search(r"[?&](ref|via|aff|code|coupon)=", url, re.I):
            continue
        if (in_channel or LINK_PAGE.search(h) or (named and n >= 2)) and h not in [host(o) for o in out]:
            out.append(url)
    return out[:3]


def left_out(why):
    with LOCK:
        USED[why] += 1


def enrich(ch, today, niche=None, keep=False):
    """ch: {id, title, handle, subs, country, text, found_with} -> a row for the list, or None to leave it out.
    niche: the pattern from niche_words(). keep=True is for a channel already in your list: it is never left out."""
    vids = feed(ch["id"])
    if vids is None:
        left_out("rss_failed")
        vids = api_videos(ch["id"])
    if not keep:
        if not vids or (today - date.fromisoformat(vids[0]["date"])).days > ACTIVE_DAYS:
            return left_out("inactive")
        if niche and sum(bool(niche.search(v["title"])) for v in vids) < min(NICHE_MIN, len(vids)):
            return left_out("off_niche")
    seen, mails = {}, {}                      # link -> [in channel description, videos] ; email -> [where, ...]
    first = {}                                # link as first written, for the output
    for where, text in [("channel description", ch["text"])] + [(watch(v), v["text"]) for v in vids]:
        for u in {same(u): u for u in links(text)}.values():
            s = seen.setdefault(same(u), [False, 0])
            first.setdefault(same(u), f"https://www.skool.com/{skool_slug(u)}/about" if skool_slug(u) else u)
            if where == "channel description": s[0] = True
            else: s[1] += 1
        for e in emails(text):
            mails.setdefault(e, []).append(where)
    seen = {first[k]: tuple(v) for k, v in seen.items()}
    written_out = bool(WRITTEN_OUT.search(ch["text"]))
    if not mails:                             # no email in the descriptions: look on the creator's own pages
        for url in own_pages(ch, seen):
            try:
                final, page = fetch(url)
                left_out("pages")
            except Exception:
                continue
            if skool_slug(final) and same(final) not in {same(u) for u in seen}:
                seen[f"https://www.skool.com/{skool_slug(final)}/about"] = seen[url]     # his own link leads to a Skool group
            site = ".".join(host(final).split(".")[-2:])
            for e in emails(re.sub(r"\\u[0-9a-fA-F]{4}", " ", urllib.parse.unquote(page))):
                # a web page holds other people's addresses too. On a link page (Linktree...) keep all but the
                # platform's own; on a website keep only the site's own domain and free mailboxes (Gmail...).
                if (not e.endswith(site)) if LINK_PAGE.search(host(final)) else \
                        (e.endswith(("@" + site, "." + site)) or FREE_MAIL.search(e)):
                    mails.setdefault(e, []).append(url)
    name = ch.get("handle") or ch["title"]
    flag, kind, link = paid(seen, name)
    unsure = [e for e, w in mails.items() if len(w) == 1 and "watch?v=" in w[0]
              and not named_like(e.split("@")[1], name) and not named_like(e.split("@")[0] + ".x", name)]
    order = sorted((e for e in mails if e not in unsure), key=lambda e: ("channel description" not in mails[e], -len(mails[e])))
    def where(e):
        w = mails[e]
        vid = [x for x in w if "watch?v=" in x]
        parts = (["channel description"] if "channel description" in w else []) + \
                ([f"{len(vid)} of the last {len(vids)} video descriptions ({vid[0]})"] if vid else []) + \
                [x for x in w if x != "channel description" and "watch?v=" not in x]
        return f"{e}: " + ", ".join(parts)
    med, low = usual(vids, today)
    v = vids[0] if vids else None
    return {"view_email_link": "" if order else about(ch["id"]),
            "emails": "; ".join(order),
            "email_found_in": " | ".join(where(e) for e in order) or
                              ("written out in words in the channel description: read it there" if written_out else "") or
                              "".join(f"seen once, may be a sponsor's or a guest's: {e} ({mails[e][0]})" for e in unsure[:1]),
            "channel": ch["title"], "channel_link": f"https://www.youtube.com/channel/{ch['id']}", "subscribers": ch["subs"],
            "ideal_range": "yes" if IDEAL[0] <= ch["subs"] <= IDEAL[1] else "no", "country": ch.get("country", ""),
            "paid_product": flag, "paid_product_type": kind, "paid_product_link": link,
            "latest_video": v["title"] if v else "", "latest_video_link": watch(v) if v else "",
            "latest_video_date": v["date"] if v else "", "latest_video_views": v["views"] if v else "",
            "usual_views": med if med is not None else "", "below_usual": "" if med is None else ("yes" if low else "no"),
            "below_usual_video": low["title"] if low else "", "below_usual_link": watch(low) if low else "",
            "below_usual_views": low["views"] if low else "",
            "found_on": today.isoformat(), "found_with": ch.get("found_with", ""), "checked": today.isoformat(), "channel_id": ch["id"]}


# ---- finding channels ------------------------------------------------------------------------
def discover(phrases, max_searches, have, shared=frozenset()):
    """Search recent videos for each phrase, one search at a time. After each search it hands back
    (phrase, video length, new channels seen, the ones whose subscriber count fits).
    One search = 1 of the 100 a free key gets per day; reading 50 channels = 1 of its 10,000 other units."""
    after = (datetime.now(timezone.utc) - timedelta(days=SEARCH_DAYS)).strftime("%Y-%m-%dT%H:%M:%SZ")
    streams = [[p, d, ""] for d in ("medium", "long") for p in phrases]     # medium = 4-20 min, long = over 20
    seen = set(have)
    while streams and USED["searches"] < max_searches:
        s = streams.pop(0)
        params = dict(part="snippet", type="video", q=s[0], videoDuration=s[1], maxResults=50, order="relevance",
                      publishedAfter=after, relevanceLanguage="en", regionCode="US")
        if s[2]:
            params["pageToken"] = s[2]
        d = api("search", **params)
        new = {i["snippet"]["channelId"] for i in d.get("items", [])} - seen
        seen |= new
        USED["taken"] += len(new & shared)               # another member already emailed these: not listed
        fit = [dict(c, found_with=s[0]) for c in channels(sorted(new - shared)).values() if KEEP[0] <= c["subs"] <= KEEP[1]]
        if d.get("nextPageToken") and d.get("items"):
            s[2] = d["nextPageToken"]
            streams.append(s)
        yield s[0], s[1], len(new), fit


# ---- the list --------------------------------------------------------------------------------
RANK = {"yes": 0, "maybe": 1, "none found": 2}
NOTE = ("seen once", "written out")               # how the finder's own notes in email_found_in begin
num = lambda v: int(re.sub(r"\D", "", str(v)) or 0)
done = lambda r: bool(r["date_sent"].strip() or r["already_contacted"])


def order(r, under=False):
    """Where a row goes in the list. Top to bottom: still to email with an address, still to email without
    one (click the link first), then done. Inside each group: the ideal range first, then the FIRST_COUNTRIES,
    then a paid product, then the bigger channel. With --underperformed, that finder's channels come first."""
    return (done(r), under and r["finder"] != "underperformed", not r["emails"], r["ideal_range"] != "yes",
            r["country"] not in FIRST_COUNTRIES, RANK.get(r["paid_product"], 3), -num(r["subscribers"]))


def mine(r):
    """True if you typed or pasted an address into this row's emails cell yourself."""
    return any(e.lower() not in r["email_found_in"].lower() for e in re.split(r"[;,\s]+", r["emails"]) if e)


def tidy(r, shared):
    """What holds for every row on every run: an address you pasted is noticed, and the link to click is
    there exactly when the emails cell is empty."""
    r["emails"] = r["emails"].strip()
    if r["emails"] and (not r["email_found_in"] or r["email_found_in"].startswith(NOTE)):
        r["email_found_in"] = "added by you"
    r["view_email_link"] = "" if r["emails"] or not r["channel_id"] else about(r["channel_id"])
    r["already_contacted"] = "yes (shared list)" if r["channel_id"] in shared and not r["date_sent"].strip() else ""
    r["finder"] = r["finder"] or "normal"


def refresh(old, new, day):
    """A row read again: today's numbers, while what you entered stays (your log, your own columns, emails you pasted).
    An address that came from the creator's website also stays when today's read finds none: his site may just be slow."""
    if new is None:                               # the channel is gone from YouTube: its numbers go, your log stays
        mine_too = {"channel", "channel_link", "channel_id", "emails", "email_found_in", "finder"}
        new = dict(dict.fromkeys(set(COLS) - set(LOG_COLS) - mine_too, ""), latest_video="(channel no longer on YouTube)", checked=day)
    from_site = old["emails"] and not new.get("emails") and "description" not in old["email_found_in"]
    keep = set(LOG_COLS) | {"found_on", "found_with", "finder"} | ({"emails", "email_found_in"} if mine(old) or from_site else set())
    old.update({c: v for c, v in new.items() if c not in keep})


def age_days(day, today):
    try:
        return (today - date.fromisoformat(day.strip())).days
    except ValueError:
        return 9999                               # no date, or Excel rewrote it: read the row again


def read_list(path):
    """Your list as rows. Excel may have saved it with ; between the cells or in its old letter set: both are read."""
    if not path.exists():
        return []
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252", "replace")
    rows = list(csv.DictReader(io.StringIO(text, newline=""), delimiter=max(",;\t", key=text.split("\n", 1)[0].count)))
    if rows and "channel_id" not in rows[0]:
        sys.exit(f"{path.name} does not look like the finder's list (it has no channel_id column), so it was not touched.\n"
                 "Move that file away, or give another name with --out.")
    rows = [{**dict.fromkeys(COLS, ""), **{k: v or "" for k, v in r.items() if k}} for r in rows]
    return [r for r in rows if any(v.strip() for v in r.values())]          # rows you added by hand stay too


def list_sep():
    """The cell separator Excel expects on this computer: ; in much of Europe. Not Windows, or not sure: a comma."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\International") as k:
            return ";" if winreg.QueryValueEx(k, "sList")[0] == ";" else ","
    except Exception:
        return ","


def write_list(path, rows):
    """Write the whole list. The list as it was is kept beside it as youtubers-backup.csv.
    If the file is open in Excel, Windows refuses: then it is saved under a new name."""
    cols = COLS + list(dict.fromkeys(c for r in rows for c in r if c not in COLS))      # keep columns you added yourself
    if path.exists():
        try:
            shutil.copy2(path, path.with_name(path.stem + "-backup" + path.suffix))
        except OSError:
            pass
    for target in (path, path.with_name(path.stem + "-new" + path.suffix)):
        try:
            tmp = target.with_name(target.name + ".tmp")
            with open(tmp, "w", newline="", encoding="utf-8-sig") as f:     # utf-8-sig: Excel reads accents and emoji right
                w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore", delimiter=list_sep())
                w.writeheader()
                w.writerows(rows)
            os.replace(tmp, target)
            return target
        except PermissionError:
            print(f"  {target.name} is open in another program (Excel?). Trying another name.")
    raise SystemExit("Could not save the list. Close the file in Excel and run it again.")


def write_todo(path, rows, shared):
    """A page of links to click through, because a link in a CSV is not clickable in Excel.
    The row numbers are those of the list just saved. A link you already opened turns grey."""
    esc = html.escape
    def item(n, r, url, note=""):
        return f'<li><a href="{esc(url)}" target="_blank" rel="noopener">{esc(r["channel"])}</a> <small>row {n}{esc(note)}</small></li>'
    chan = lambda r: "https://www.youtube.com/channel/" + r["channel_id"]
    form = lambda r: SHARED_FORM + urllib.parse.quote(chan(r), safe="") if SHARED_FORM.endswith("=") else SHARED_FORM
    click = [item(n, r, r["view_email_link"], f' · {num(r["subscribers"]):,} subscribers' + (" · ideal range" if r["ideal_range"] == "yes" else "")
                  + (" · " + r["email_found_in"] if r["email_found_in"] else ""))        # the finder's note, if it left one
             for n, r in enumerate(rows, 2) if r["view_email_link"] and not done(r)]
    share = [item(n, r, form(r), " · " + chan(r)) for n, r in enumerate(rows, 2)
             if SHARED_FORM and r["date_sent"].strip() and r["channel_id"] and r["channel_id"] not in shared]
    page = f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>To do: {esc(path.name)}</title>
<style>body{{font:16px/1.6 system-ui,sans-serif;max-width:46rem;margin:2rem auto;padding:0 1rem;color:#1a1a1a;background:#fff}}
h2{{margin-top:2.5rem}} li{{margin:.3rem 0}} small{{color:#666}} a{{color:#0b57d0}} a:visited{{color:#999}}</style>
<h1>To do for {esc(path.name)}</h1>
<h2>1. Get the email by hand: {len(click)} channels</h2>
<p>These channels show no public email. Click a name: the channel's About box opens. Press <b>View email address</b>
there (you must be signed in to YouTube, and YouTube asks you to tick a box first). Copy the address and paste it
into the <b>emails</b> cell of that row in {esc(path.name)}. No button on a channel means it gave no address: skip it.</p>
<ol>
{chr(10).join(click) or "<li>None. Every channel left to email has an address.</li>"}
</ol>
""" + (f"""<h2>2. Tell the others: {len(share)} channels you emailed</h2>
<p>These are not on the shared "already contacted" list yet. Click a name, then press Submit on the form.</p>
<ol>
{chr(10).join(share) or "<li>None. Everything you emailed is on the shared list.</li>"}
</ol>
""" if SHARED_FORM else "") + "</html>\n"
    target = path.with_name(path.stem + "-todo.html")
    target.write_text(page, encoding="utf-8")
    return target


def run(a):
    global KEY
    key_file = next(iter(sorted(HERE.glob("key.txt*"))), None)        # Notepad likes to save key.txt.txt
    KEY = os.environ.get("YOUTUBE_API_KEY") or (key_file.read_text(encoding="utf-8-sig").strip() if key_file else "")
    if not KEY:
        sys.exit("No API key yet. Put it in a file called key.txt next to finder.py (README.md, step 2).")
    out = Path(a.out) if Path(a.out).is_absolute() else HERE / a.out
    try:
        if out.exists():
            open(out, "a").close()                # nothing is written: this only asks whether the file is free
    except PermissionError:
        sys.exit(f"{out.name} is open in another program (Excel?). Close it there, then run this again.")
    rows = read_list(out)
    if not rows and not a.niche:
        sys.exit('Give it your niche, for example:  python finder.py "ai automation" "n8n tutorial"')
    today, t0 = date.today(), time.time()
    day, shared = today.isoformat(), shared_ids()
    for r in rows:
        tidy(r, shared)                           # notices the emails you pasted, before any row is read again
    new, problem = [], ""
    # --underperformed needs today's views, so it reads the whole list again
    stale = [r for r in rows if r["channel_id"] and (a.underperformed or age_days(r["checked"], today) >= REFRESH_DAYS)]
    try:
        with ThreadPoolExecutor(6) as pool:
            if stale:
                print(f"Reading {len(stale)} channels of your list again ...", flush=True)
                now = channels([r["channel_id"] for r in stale])
                again = pool.map(lambda r: enrich(now[r["channel_id"]], today, keep=True) if r["channel_id"] in now else None, stale)
                for r, fresh in zip(stale, again):
                    refresh(r, fresh, day)
            if a.niche:
                print(f"Searching YouTube for: {', '.join(a.niche)}")
                niche, ideal = niche_words(a.niche), 0
                for phrase, length, n, fit in discover(a.niche, a.searches, {r["channel_id"] for r in rows}, shared):
                    got = [r for r in pool.map(lambda c: enrich(c, today, niche), fit)
                           if r and (not a.underperformed or r["below_usual"] == "yes")]
                    new += got
                    ideal += sum(r["ideal_range"] == "yes" for r in got)
                    print(f'  search {USED["searches"]:>3}: "{phrase}" ({length})  {n:>2} new channels, {len(got):>2} added'
                          f'   [{ideal} in the ideal range so far]', flush=True)
                    if ideal >= a.want:
                        break
    except RuntimeError as e:                     # what was found before the stop is still saved
        problem = WHY.get(str(e), f"YouTube refused the call: {e}")
        if not rows and not new:
            sys.exit(problem)
        print("  Stopped early. " + problem)
    for r in new:
        r.update(dict.fromkeys(LOG_COLS + ["already_contacted"], ""), finder="underperformed" if a.underperformed else "normal")
    rows += new
    for r in rows:
        tidy(r, shared)
        if r["checked"] == day and not r["date_sent"].strip():      # read today and not emailed yet: which finder it belongs to
            if r["below_usual"] != "yes":
                r["finder"] = "normal"
            elif a.underperformed:
                r["finder"] = "underperformed"
    rows.sort(key=lambda r: order(r, a.underperformed))
    saved = write_list(out, rows)
    todo = write_todo(saved, rows, shared)

    count = lambda f, rs=rows: sum(1 for r in rs if f(r))
    reread = count(lambda r: r["checked"] == day, stale)          # fewer than asked if YouTube stopped the run
    left = [r for r in rows if not done(r)]
    unshared = count(lambda r: r["date_sent"].strip() and r["channel_id"] not in shared) if SHARED_FORM else 0
    stats = {"date": day, "mode": "underperformed" if a.underperformed else "normal", "phrases": a.niche,
             "searches_used": USED["searches"], "other_units_used": USED["units"], "seconds": round(time.time() - t0),
             "rows": len(rows), "new_rows": len(new), "rows_read_again": reread,
             "left_out_no_recent_long_video": USED["inactive"], "left_out_off_niche": USED["off_niche"],
             "left_out_on_shared_list": USED["taken"],
             "new_ideal_range": count(lambda r: r["ideal_range"] == "yes", new), "new_with_email": count(lambda r: r["emails"], new),
             "new_paid_yes": count(lambda r: r["paid_product"] == "yes", new),
             "new_paid_maybe": count(lambda r: r["paid_product"] == "maybe", new),
             "new_below_usual": count(lambda r: r["below_usual"] == "yes", new),
             "to_email_with_address": count(lambda r: r["emails"], left), "to_click_first": count(lambda r: not r["emails"], left),
             "done": len(rows) - len(left), "underperformed_to_email": count(lambda r: r["finder"] == "underperformed", left),
             "rss_feed_failed": USED["rss_failed"], "own_pages_read": USED["pages"], "stopped_early": problem}
    (HERE / "last_run.json").write_text(json.dumps(stats, indent=1), encoding="utf-8")
    print(f"\n{saved.name} now holds {len(rows)} YouTubers: {len(new)} new today, {reread} read again.")
    if new:
        print(f"  of the new ones: {stats['new_ideal_range']} in the ideal range ({IDEAL[0]:,} to {IDEAL[1]:,} subscribers), "
              f"{stats['new_paid_yes']} with a paid product, {stats['new_paid_maybe']} maybe")
    if a.niche:
        print(f"  left out today: {USED['inactive']} with no long video in {ACTIVE_DAYS} days, {USED['off_niche']} off your niche"
              + (f", {USED['taken']} already emailed by another member" if SHARED_LIST else ""))
    if a.niche and USED["off_niche"] > max(len(new), 5) and not a.underperformed:
        print("  Most channels were left out as off your niche. Add a broader phrase, or set NICHE_MIN = 0 at the top of finder.py.")
    if a.underperformed:
        print(f"  {stats['underperformed_to_email']} channels have a recent video well below their usual views and are not emailed yet:"
              " they are at the top of the list.")
    print(f"  to email now:   {stats['to_email_with_address']} with a public email")
    print(f"  to click first: {stats['to_click_first']} with no public email. Open {todo.name}, click each link, press "
          '"View email address" and paste the address into the row\'s emails cell.')
    print(f"  done:           {stats['done']} (emailed by you, or by another member)")
    if unshared:
        print(f"  You emailed {unshared} channels that are not on the shared list yet: {todo.name} has a link for each.")
    print(f"This run used {USED['searches']} of your 100 searches a day and {USED['units']} of your 10,000 other units. "
          f"Took {stats['seconds']} seconds.")


# ---- self-check ------------------------------------------------------------------------------
def check():
    global SHARED_LIST, SHARED_FORM
    assert emails("Business: Hello@Site.co. or pic@2x.png or you@example.com") == ["hello@site.co"]
    assert links("join skool.com/my-group/about, or https://x.io/a).") == ["https://skool.com/my-group/about", "https://x.io/a"]
    assert skool_slug("https://www.skool.com/my-group/about") == "my-group"
    assert skool_slug("https://www.skool.com/signup?ref=abc") is None and skool_slug("https://www.skool.com/@joe") is None
    assert paid({"https://whop.com/x": (False, 3)}) == ("yes", "membership", "https://whop.com/x")
    assert paid({"https://whop.com/x": (False, 1)})[0] == "maybe"                 # seen once: maybe a sponsor's
    assert paid({"https://skool.com/g": (True, 0)}) == ("maybe", "skool", "https://skool.com/g")
    assert paid({"https://joe.com/coaching": (True, 0)})[:2] == ("maybe", "coaching")
    assert paid({"https://joesmith.com/coaching": (True, 0)}, "@JoeSmith")[:2] == ("yes", "coaching")     # his own site
    assert same("https://www.skool.com/g/classroom/1?md=2") == same("http://skool.com/g/about") == "skool.com/g"
    assert paid({"https://tool.com/?via=joe": (False, 9), "https://youtube.com/@joe": (True, 9)})[0] == "none found"
    # Skool pages are never requested, not directly and not through a redirect
    assert fetch("https://www.skool.com/g/about") == ("https://www.skool.com/g/about", "")
    req = urllib.request.Request("https://joe.com/community")
    try:
        _NoSkool().redirect_request(req, None, 302, "Found", {}, "https://www.skool.com/g")
        raise AssertionError("a redirect onto Skool was followed")
    except _ToSkool:
        pass
    assert _NoSkool().redirect_request(req, None, 302, "Found", {}, "https://joe.com/c").full_url == "https://joe.com/c"
    # the niche check
    n = niche_words(["ai automation", "n8n tutorial for beginners"])
    assert n.search("How I automate my inbox") and n.search("5 AI agents") and n.search("N8N in 10 minutes")
    assert not n.search("A fair tutorial on plain rice for beginners") and niche_words(["tutorial for beginners"]) is None
    # usual views and the low video
    t = date(2026, 12, 25)
    day = lambda n: (t - timedelta(days=n)).isoformat()
    vids = [{"date": day(d), "views": v, "id": str(d), "title": "", "text": ""} for d, v in
            [(1, 50), (9, 300), (12, 1000), (20, 1100), (30, 900), (40, 1200)]]
    med, low = usual(vids, t)
    assert med == 1000 and low["id"] == "9", (med, low)       # the 1-day-old video is too young to judge
    assert usual(vids[2:], t) == (1050, None) and usual(vids[:3], t) == (None, None)
    assert usual([dict(v, views=100) if v["id"] == "20" else v for v in vids[2:]], t)[1] is None   # only the newest is judged
    # the list: your log, your own columns and your pasted emails survive a run
    blank = dict.fromkeys(COLS, "")
    row = lambda **k: {**blank, "paid_product": "none found", "ideal_range": "yes", "country": "US", "subscribers": "60000", **k}
    a = row(channel="A", channel_id="UC" + "a" * 22, email_found_in="seen once, may be a sponsor's or a guest's: x@s.io (link)")
    b = row(channel="B", channel_id="UC" + "b" * 22, emails="b@b.com", email_found_in="b@b.com: channel description",
            date_sent="2026-12-25", sent_from="me@gmail.com", reply="yes ✓", my_notes="call him")
    c = row(channel="C", channel_id="UC" + "c" * 22, emails="c@c.com", email_found_in="c@c.com: channel description", country="IN")
    tmp = HERE / "check-list.csv"
    write_list(tmp, [a, b, c])
    back = read_list(tmp)
    assert [r["channel"] for r in back] == ["A", "B", "C"] and back[1]["reply"] == "yes ✓" and back[1]["my_notes"] == "call him"
    tmp.write_text(tmp.read_text(encoding="utf-8-sig").replace(",", ";"), encoding="cp1252", errors="replace")   # as old Excel saves it
    assert [r["channel_id"] for r in read_list(tmp)] == [a["channel_id"], b["channel_id"], c["channel_id"]]
    a, b, c = back
    for r in back:
        tidy(r, set())
    assert a["view_email_link"].endswith(a["channel_id"] + "/about") and not b["view_email_link"] and not mine(b)
    a["emails"] = " found@byhand.com "                         # you clicked the button and pasted the address
    tidy(a, set())
    assert a["emails"] == "found@byhand.com" and a["email_found_in"] == "added by you" and not a["view_email_link"] and mine(a)
    fresh = {"emails": "", "email_found_in": "", "subscribers": 61000, "found_on": "2027-01-20", "checked": "2027-01-20"}
    refresh(a, fresh, "2027-01-20")
    refresh(b, dict(fresh, emails="new@b.com", email_found_in="new@b.com: channel description"), "2027-01-20")
    assert a["emails"] == "found@byhand.com" and a["subscribers"] == 61000 and a["found_on"] == "" and a["checked"] == "2027-01-20"
    assert b["emails"] == "new@b.com" and b["date_sent"] == "2026-12-25" and b["my_notes"] == "call him"
    assert b["sent_from"] == "me@gmail.com" and COLS.index("sent_from") == COLS.index("date_sent") + 1
    web = row(emails="w@site.com", email_found_in="w@site.com: https://site.com/contact")
    refresh(web, fresh, "2027-01-20")
    assert web["emails"] == "w@site.com" and web["subscribers"] == 61000        # found on his site before, site not reached today
    refresh(c, None, "2027-01-20")
    assert c["emails"] == "c@c.com" and c["subscribers"] == "" and "no longer" in c["latest_video"]
    d = row(channel="D", channel_id="UC" + "d" * 22, ideal_range="no")
    e = row(channel="E", channel_id="UC" + "e" * 22, emails="e@e.com", country="IN")
    f = row(channel="F", channel_id="UC" + "f" * 22, emails="f@f.com")
    g = row(channel="G", channel_id="UC" + "g" * 22)
    lst = HERE / "check-shared.csv"
    lst.write_text("Timestamp,Channel\n1/1/2027,https://www.youtube.com/channel/" + f["channel_id"] + "\n", encoding="utf-8")
    SHARED_LIST, SHARED_FORM = lst.as_uri(), "https://docs.google.com/forms/d/e/X/viewform?usp=pp_url&entry.1="
    shared = shared_ids()
    rows = [d, e, f, g, b, a]
    for r in rows:
        tidy(r, shared)
    assert shared == {f["channel_id"]} and f["already_contacted"] and not b["already_contacted"]
    # with an email first, then the ones to click (ideal range first), then done
    assert "".join(r["channel"] for r in sorted(rows, key=order)) == "AEGDBF", [r["channel"] for r in sorted(rows, key=order)]
    todo = write_todo(tmp, sorted(rows, key=order), shared)
    page = todo.read_text(encoding="utf-8")
    assert f'{g["channel_id"]}/about" target="_blank" rel="noopener">G</a> <small>row 4' in page and "2 channels</h2>" in page
    assert "entry.1=https%3A%2F%2Fwww.youtube.com%2Fchannel%2F" + b["channel_id"] in page       # B is emailed but not shared yet
    SHARED_LIST = SHARED_FORM = ""
    for p in (tmp, lst, todo, HERE / "check-list-backup.csv"):
        p.unlink(missing_ok=True)
    try:
        tmp.write_text("name,email\nJoe,joe@x.com\n", encoding="utf-8")
        read_list(tmp)
        raise AssertionError("a file that is not the finder's list was accepted")
    except SystemExit:
        tmp.unlink()
    print("self-check ok")


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(errors="replace")              # a Windows console cannot print every emoji in a video title
    ap = argparse.ArgumentParser(description="YouTuber finder: a niche in, a list of YouTube channels to email out.")
    ap.add_argument("niche", nargs="*", help='search phrases for your niche, each in quotes: "ai automation" "n8n tutorial". '
                                             "None: only bring your list up to date")
    ap.add_argument("--underperformed", action="store_true",
                    help="month 2: add only channels with a recent video well below their usual views, and put those at the top")
    ap.add_argument("--want", type=int, default=100, help="stop searching at this many new channels in the ideal range (default 100)")
    ap.add_argument("--searches", type=int, default=30, help="most searches to spend; a free key has 100 a day (default 30)")
    ap.add_argument("--out", default="youtubers.csv", help="the list to add to (default youtubers.csv, next to this file)")
    ap.add_argument("--check", action="store_true", help="run the self-check and stop")
    a = ap.parse_args()
    check() if a.check else run(a)
