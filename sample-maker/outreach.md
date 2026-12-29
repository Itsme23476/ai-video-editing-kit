# Sending and follow-ups

`tools/outreach.py` reads the member's list (`youtubers.csv`, from the finder) and says who gets an email today, from which Gmail address, which video each sample is cut from, and writes the drafts. **It never sends anything.** `tools/deliver.py` then puts the samples in the member's Google Drive and the emails in their Gmail as drafts. The member reads each draft and presses Send.

Run it in the folder that holds the list. On Windows write `python` in place of `python3`.

## Once

```
python3 "<folder of this guide>/tools/outreach.py" addresses you@gmail.com second@gmail.com
```

Ask the member which Gmail addresses they **already use**. One is fine. Never suggest making a new Gmail for this.

**Connect Google Drive and Gmail** (the member says "connect my Google Drive and my Gmail"). The samples go to the member's own Drive and the emails become drafts in their own Gmail through the Composio command line. Do this once:

1. `python3 "<folder of this guide>/tools/deliver.py" check` says what is missing.
2. No `composio` command yet: ask the member, then install it. Mac: `curl -fsSL https://composio.dev/install | sh`. Windows, in PowerShell: `irm https://raw.githubusercontent.com/ComposioHQ/composio/next/install.ps1 | iex`. Composio calls its Windows version experimental: if it does not install, say so plainly and use the by-hand way at the end of this guide. After installing, the command is found in a new terminal.
3. `composio login`: the browser opens. The member makes a free Composio account or signs in. The free plan needs no card.
4. `composio link googledrive`, then `composio link gmail`: the browser opens Google's page each time. The member picks the Gmail address they send from and allows it. A second sending address: `composio link gmail --alias second`.
5. `check` again: Drive and Gmail must both say connected, and the Gmail address it shows must be one of the member's sending addresses.

Never sign in for the member and never type a password or a code for them. The tool can only create drafts. Nothing in it sends an email.

## Every day

The member starts the day with one sentence: "who do I email today?", or with a number, "take five of these channels and make the sample videos", "do ten", or with no number, "make as many samples as you can with the usage I have left". From there you run steps 1 to 3 **without asking anything**: no link, no go-ahead per sample. The list has every YouTuber's latest video; the samples are made from those.

**1. `today`** or **`today 10`** (the member's number) prints the plan and writes one draft per email into `outbox/<date>/`. Follow-ups come first, then the new emails. Every new email shows the video its sample is cut from and the folder the sample goes in:

```
 1. new   from you@gmail.com   to them@mail.com   Their Channel
      sample from https://www.youtube.com/watch?v=...  in  samples/Their-Channel
```

Without a number it plans 10 new YouTubers for each address, or fewer when that day's follow-ups leave less room under the daily limit of 30. With a number it plans that many. If the number is over the daily limit, the tool says so in a NOTE: tell the member that sentence as it is, and go on with what is planned.

**"As many as you can with my usage"** is `today` without a number: the most the sending rules allow, which is 10 new for each Gmail address, or what that day's follow-ups leave under the limit of 30. Do not ask for a number. The member's Claude usage can end before the plan does, so on such a day hand over after every sample, not at the end:
- Fill the follow-up drafts first (step 4), so the first hand-over can put them into Gmail.
- After each finished sample: fill its draft (step 4), run `samples` (step 3), then `deliver.py all` (step 5). What is already in Gmail is not made twice, and a sample that is not made yet is left out.
- If you can see how much usage is left and it is nearly used up, or the app warns that the limit is close, do not start another sample.
- If the limit stopped you in the middle of a sample: when the member comes back, finish that sample and hand it over before anything else.
- On the 100 dollar method keep the order of that section: nothing is handed over before the member's check.

At the end tell the member how many samples were made (step 6). A YouTuber of the plan who got no sample is planned again tomorrow.

**2. Make the sample of every new email, one after another,** in the order of the plan:
- Run `doctor` once, before the first sample. Only if something is MISSING do you stop and tell the member.
- For each new email: make the folder from its line (`samples/Their-Channel`), work in it, and follow `SKILL.md` from step 2, with the link from its line. When the sample is finished, go straight on to the next one.
- **A video that step 3 of `SKILL.md` stops on** (already heavily edited, two people talking): do not stop the day. Run `skip 2 already heavily edited` with that email's number and the reason in a few words. The tool marks that YouTuber in the list and prints the next YouTuber of the list in its place, with the same number. Make that one's sample.
- **YouTube refuses a download:** stop making samples for today (the next download would be refused too) and go to step 3 with what is ready. Do not `skip` that YouTuber: nothing is wrong with the channel.
- A sound check that still fails after the one repair of `SKILL.md`, step 9: leave the sample, it is named in the summary.
- **If the member named reference videos** ("in the style of..."): run the `reference` step of `SKILL.md` in the first sample's folder, and use the same numbers and caption look for every sample of the day. Do not download the references again for each sample.

**3. `samples`** prints the day's summary and writes `outbox/<date>/samples.json`, the hand-over for the next step: for every new email its number, the channel, the address it goes to, the address it goes from, its draft, and the full paths of `sample.mp4`, `preview.gif` and `still.jpg`.

Then tell the member, short and plain: how many samples are ready and the folder they are in (`samples/`), which YouTubers were skipped and why, any sound check that failed, and that nobody has listened: they do the one-minute check of `SKILL.md` on each sample before anything goes out.

## After the samples: Drive and drafts

Still without asking, right after step 3:

**4. Fill each draft** in `outbox/<date>/`, the new emails and the follow-ups:
- `[Name]`: the person's first name, only when the channel plainly shows it. If you are not sure, ask the member.
- `[niche]`: what their videos are about, in two or three plain words.
- `[Your name]`: the member's first name. Ask once if you do not know it.
- The title of the video is already in the draft: it is the video the sample was cut from.
- `[topic]` (follow-up 1 only): what their latest video is about, from the "Their latest video" line, in a few plain words. The tool reads that title from their channel on the day ("checked today"). If the line says it could not be checked, look at their channel before you fill it in.
- Leave `[preview and link]` as it is. The next step fills it.

Change nothing else. The wording is fixed. The subject is **Partnership**.

**5. `python3 "<folder of this guide>/tools/deliver.py" all`** For every finished sample in `samples.json` it:
- uploads `sample.mp4` to the member's Google Drive, into the folder `samples` (made if it is not there),
- opens the file for anyone with the link, and checks that the link opens for someone who is not signed in,
- puts that link into the draft,
- creates the email as a **draft** in the member's Gmail, from the address the plan names, with `preview.gif` attached.

**And every follow-up of the plan** becomes a draft too, as a **reply inside the conversation of the first email**: the tool finds that email in the member's Sent mail, so the YouTuber sees the first email and the sample under the follow-up. If it cannot find the first email, it says so and makes a new email instead. A day with follow-ups only needs no samples: `all` works without `samples.json` then.

If it stops because more than one Google Drive is connected, ask the member which one the samples go to and run `deliver.py drive NAME` once: it is remembered.

It stops on a draft that still has an empty `[part]` and names it: fill it and run `all` again; what is already done is not done twice. It never sends. If it says Drive or Gmail is not connected, do the connect step under "Once".

After a fix to a sample: `python3 "<folder of this guide>/tools/deliver.py" one <draft file> <sample folder>` uploads the new file and makes a new draft. Tell the member to delete the older draft of that YouTuber.

**6. Tell the member, short and plain:** how many drafts are in their Gmail, how many of them are follow-ups, and that nothing was sent, which YouTubers were skipped and why, any sound check that failed, and what is theirs to do: the one-minute check of `SKILL.md` on each sample (the link is in the draft), read each draft, press Send, then say "sent all".

**The member checks the email.** It has to answer four questions in a few seconds:
1. Who is this? (a video editor in their niche)
2. Why is he writing? (he made something for this channel)
3. Is there proof? (the sample)
4. What does he want? (to edit one full video for free)

Also: the right name, the right video title, and as short as it can be.

**Follow-ups need no extra sentence from the member.** On the day one is due, `today` plans it first, before the new emails, and steps 4 and 5 put it into Gmail as a reply draft. The member opens it, reads it and presses Send. If the member only wants the follow-ups ("do my follow-ups"), run `today 0`, then steps 4 and 5.

**By hand, when the member does not use Composio:** they put each sample in a Drive folder called `samples`, share it so anyone with the link can view it, and paste To, Subject and the draft's text with that link and `preview.gif` into a new Gmail email. A follow-up by hand: open the first email in Sent, click Reply, paste the text, send from the same address.

**`sent all`** (or `sent 1 3 4` for only those numbers) writes today's date and the "sent from" address into the list. Run it only for emails that really went out. `sent all` leaves out a new email whose sample was never made: that YouTuber is planned again the next day.

## The 100 dollar method: Instantly sends the new emails

Only for a member who has warmed-up sending addresses in Instantly and says they want to switch. Until the campaign below is made, everything above stays as it is. After it, **new** emails go through Instantly with their three follow-ups, and Gmail only sends the follow-ups for the emails that went out from Gmail.

**Once:**

- **`python3 "<folder of this guide>/tools/instantly.py" check`** first, in the folder of the list. It says whether Instantly is connected and lists the sending addresses.
- **Only if it says Instantly is not connected:** `composio link instantly`. A page opens and asks for the member's Instantly API key. They make the key in Instantly (Settings, Integrations, API Keys) and paste it on that page themselves. Never ask for the key in the chat and never type it. Then run `check` again.
- **`python3 "<folder of this guide>/tools/instantly.py" campaign "Their first name"`** makes the campaign "YouTuber samples" in Instantly: the first email with the subject "Partnership", the three follow-ups after 3 days, 1 week and 3 weeks with no subject (so they stay in the same conversation), all the sending addresses, plain text, and it stops for a YouTuber who replies. Ask for the name the emails are signed with if you do not know it.
- **It is not launched.** Tell the member to open Instantly, Campaigns, "YouTuber samples", read the four emails, look at Schedule and Options, and press **Launch** themselves. Never launch it for them.

**Every day after that, the same six steps, with three differences:**

- Step 1: `today` plans 25 new YouTubers (or the member's number, `today 10`), all "from instantly".
- Step 4: each new draft has one more line on top, `Topic for follow-up 1: [topic]`. Fill it with what their video is about, in a few plain words. Fill `[Name]`, `[niche]` and `[Your name]` as always and change nothing else: the tool reads the values out of the draft and refuses a draft whose sentences were changed.
- **Before step 5, stop.** On this method there is no draft the member reads before it goes out: step 5 hands the YouTuber to Instantly, and Instantly sends. So after the samples are made and the drafts are filled, give the member the one-minute check for each sample and wait. Run step 5 only when they say the samples are fine ("send them to Instantly"), and leave out any sample they did not pass.
- Step 5: `deliver.py all` uploads each sample to Drive and puts the YouTuber into the campaign with their name, niche, video title, sample link and topic. It refuses if the campaign is not launched or is paused. A launched campaign that has nobody left to write to shows as "Completed" in Instantly: that still counts as launched, and it sends again by itself once a YouTuber is added. Instantly emails are plain text with the link, without the preview picture. Follow-ups for older Gmail emails still land in Gmail as reply drafts.

Then run `sent all` yourself right away: on this method there is nothing left for the member to send, so the hand-over is the moment it counts as sent. Replies to Instantly emails arrive in Instantly's inbox (Unibox), not in Gmail: the member writes them in the `reply` column of the list, so nobody gets written to twice.

## The rules the tool keeps

| Rule | Number |
|---|---|
| New emails a day, per address | 10 (two addresses: 20, the next ten from the second one). A number from the member takes its place, spread over the addresses |
| Follow-up 1, 2, 3 | 3 days, 1 week and 3 weeks after the first email, then stop |
| Most emails a day from one address, follow-ups included | 30. So the new emails change by day: ten while few follow-ups are due, fewer or none on a day the follow-ups fill the 30 |
| When the limit is reached | follow-ups go first; the tool says so and holds the extra new emails for tomorrow |
| A YouTuber who replied | no more follow-ups (anything typed in `reply` stops them) |
| A YouTuber whose video gave no sample | marked in the list's `sample_skipped` column and not planned again. Empty that cell to plan them again |

If the list is open in Excel when you log, the tool stops and changes nothing: close it and run the same command again.
