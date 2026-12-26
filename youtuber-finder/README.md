# YouTuber finder

You give it your niche. It gives you `youtubers.csv`: a list of YouTube channels to email, with their subscribers, any public email, a paid-product link if they have one, and their latest video. The same list is your log.

It is one Python file. It works the same on Windows and Mac.

## 1. Check that you have Python

Open a terminal (Windows: the Start menu, type `powershell`) and run:

```bash
python --version
```

You need 3.9 or newer. On Windows, if `python` is not found, try `py --version`, and use `py` in place of `python` in every command below. No Python at all: install it from https://www.python.org/downloads/ (on Windows, tick "Add python.exe to PATH" in the installer).

## 2. Make your free key (about 3 minutes, once)

The finder asks YouTube for channels through YouTube's own API. YouTube wants every person to use their own key. It is free and asks for no card.

1. Go to https://console.cloud.google.com and sign in with a Google account.
2. At the top, click the project box, then **New project**. Name it `youtuber finder` and click **Create**. Make sure it is the selected project.
3. Open the menu (top left) → **APIs & Services** → **Library**. Search for `YouTube Data API v3`, open it, click **Enable**.
4. Menu → **APIs & Services** → **Credentials** → **Create credentials** → **API key**. Copy the key it shows.
5. Still on that screen: click **Restrict key** (or "Edit API key"), under "API restrictions" pick **Restrict key**, tick **YouTube Data API v3**, and save. The key then works for nothing else.
6. In this folder, make a text file called `key.txt`, paste the key into it, save.

The key is yours. Do not post it in the community, do not paste it into a chat, do not give it to anyone.

## 3. Run it

In the terminal, go to this folder and run it with a few search phrases from your niche, each in quotes:

```bash
python finder.py "ai automation" "n8n tutorial" "claude code"
```

It prints what it is doing and takes a minute or two. Expect about 100 channels in the ideal range, and a public email for about 4 in 10 of them.

Use three or more phrases, and make at least one of them broad ("ai automation", not only "n8n tutorial"). The finder keeps a channel only if at least 2 of its last 15 video titles hold a word from your phrases, so narrow phrases give a short list.

## 4. Work through the list

Open `youtubers.csv` in Excel or the free LibreOffice Calc. When you save, keep it a CSV file. The list comes in three groups, top to bottom:

1. **To email now.** The `emails` cell is filled.
2. **To click first.** No public email was found. The first cell, `view_email_link`, is the link to the page with YouTube's **View email address** button, and the `emails` cell next to it is empty, ready for you.
3. **Done.** Channels you emailed (anything typed in `date_sent`).

Inside each group the ideal range (50,000 to 200,000 subscribers) comes first, then channels from the US, UK, Canada and Australia, then the ones with a paid product.

**The channels with no email.** A link in a CSV is not clickable in Excel, so the finder also writes `youtubers-todo.html`. Double-click it: it opens in your browser and lists every channel of group 2 with its row number.

1. Click a channel name. Its About box opens on YouTube.
2. Press **View email address**. You must be signed in to YouTube, and YouTube makes you tick a box first. Do that yourself. YouTube limits how many addresses one account can open in a day, so do a few each day.
3. Copy the address and paste it into the `emails` cell of that row in `youtubers.csv`.
4. No button on the channel means the creator gave no address. Skip it.

Links you already opened turn grey on the page. The next run sees every address you pasted, keeps it for good and moves the row up to group 1.

**Your log.** After you send an email, type the date in `date_sent`. If you send from more than one Gmail address, type the one you used in `sent_from`: a follow-up has to come from the address that sent the first email. Use `which_email`, `follow_up_1` to `follow_up_3` and `reply` the same way. Add columns of your own if you like. The finder never changes any of that.

Close the file in Excel before you run the finder again. If you look at the list in Google Sheets, still type your log into the file on your computer: the finder only sees that file.

## 5. Run it again, at least once a month

```bash
python finder.py "ai side hustle" "prompt engineering" "ai agency"
```

Use new phrases: the same phrases mostly find the same channels. Every run does four things:

- adds the new channels it finds;
- reads again every row older than 14 days, so subscribers, views and latest video are today's;
- notices the emails and dates you typed, and sorts the list into the three groups again;
- saves the list as it was before the run as `youtubers-backup.csv`.

YouTube lets nobody keep its numbers longer than 30 days. That is why you run it at least once a month, even if you need no new channels. With no phrases it only brings the list up to date, and uses none of your daily searches:

```bash
python finder.py
```

## 6. Month 2: the channels with a video that underperformed

```bash
python finder.py --underperformed "ai automation" "n8n tutorial"
```

This finder is for the packaging email. It reads your whole list again, and from its search it adds only channels whose newest video (at least a week old, at most 30 days) got under half their usual views. Then it puts every such channel you have not emailed yet at the top of the list, marked `underperformed` in the `finder` column. The video is in `below_usual_video`, with its link and views; `usual_views` is what the channel normally gets.

The next normal run puts the list back in its usual order. The `finder` column stays, so on day 45 you can count replies per finder.

## What is in the list

| Column | What it means |
|---|---|
| `view_email_link` | Filled in when no email was found: the page with YouTube's **View email address** button. |
| `emails`, `email_found_in` | Every public email and where it was found. An address seen only once, in a single video, is not listed as theirs: it shows as a note ("seen once, may be a sponsor's or a guest's") for you to judge. An address you pasted shows "added by you". |
| `channel`, `channel_link`, `subscribers`, `country` | The channel. Many channels do not state a country. |
| `ideal_range` | `yes` if it has 50,000 to 200,000 subscribers. Big enough to pay, small enough to answer. |
| `paid_product` | `yes`, `maybe` or `none found`. With `paid_product_type` (skool, course, coaching, membership) and `paid_product_link`, the link that made the finder say so. A Skool link is always `maybe`: open it to see if the group is paid, and how many members it has. No paid product is still fine to email. |
| `latest_video…` | Title, link, date and views of the newest long video. |
| `usual_views` | The middle value of the views on their recent long videos. |
| `below_usual…` | `yes` if their newest video that is at least a week old got under half their usual views. |
| `finder` | `normal` or `underperformed`: which finder the channel belongs to. |
| `already_contacted` | Not used. It stays empty. |
| `found_on`, `found_with`, `checked` | When and with which phrase it was found, and when its numbers were last read. |
| `date_sent`, `sent_from`, `which_email`, `follow_up_1`, `follow_up_2`, `follow_up_3`, `reply` | Yours. |

## Settings

They are at the top of `finder.py`, one per line. Open the file in Notepad, change the value, save.

| Setting | Now | What it does |
|---|---|---|
| `IDEAL` | 50,000 to 200,000 | The subscriber range marked `yes` and sorted first. |
| `KEEP` | 20,000 to 500,000 | New channels outside this are left out. |
| `FIRST_COUNTRIES` | US, GB, CA, AU | Sorted first. No channel is left out for its country. |
| `ACTIVE_DAYS` | 60 | New channels with no long video in this many days are left out. |
| `NICHE_MIN` | 2 | How many of the last 15 titles must hold a word of your phrases. 0 keeps every channel. |
| `LOW` | 0.5 | "Well below usual" means under this share of the usual views. |
| `REFRESH_DAYS` | 14 | Rows older than this are read again on every run. |
| `SHARED_LIST`, `SHARED_FORM` | empty | Not used. Leave them empty. |

## Limits, and when something goes wrong

- A free key allows **100 searches a day**. One run uses up to 30. The count starts again at midnight Pacific Time.
- "Today's free quota is used up": run it again tomorrow. What it found before the stop is saved.
- "`youtubers.csv` is open in another program": close it in Excel and run again.
- "Most channels were left out as off your niche": add a broader phrase, or set `NICHE_MIN = 0`.
- The list looks wrong after a run: `youtubers-backup.csv` is the list as it was before that run.
- Excel shows everything in one column: open it with **Data → From Text/CSV** instead of a double-click.

## The rules this tool lives by

- It uses the YouTube API Services. By using it you agree to the YouTube Terms of Service: https://www.youtube.com/t/terms . Google's privacy policy: https://policies.google.com/privacy .
- It collects nothing about you. The key and the list stay on your computer. The key is sent only to YouTube's API.
- It reads only what a creator made public: the channel description, video descriptions, and the creator's own website or link page. It never reads the address behind YouTube's **View email address** button. That one you click yourself.
- It never opens a Skool page. Skool's terms forbid reading its pages by program.
- YouTube allows keeping its numbers (subscribers, views) for 30 days. The finder reads old rows again on every run, so run it at least once a month.
- Email the creators one by one, as a person, with a sample made for them. This is not a bulk-mail list.

## Check that it works

```bash
python finder.py --check
```

It should print `self-check ok`. This needs no key and no internet.
