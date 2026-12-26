# Sending and follow-ups

`tools/outreach.py` reads the member's list (`youtubers.csv`, from the finder) and says who gets an email today, from which Gmail address, and writes the drafts. **It never sends anything.** The member reads each draft and sends it from Gmail.

Run it in the folder that holds the list. On Windows write `python` in place of `python3`.

## Once

```
python3 "<folder of this guide>/tools/outreach.py" addresses you@gmail.com second@gmail.com
```

Ask the member which Gmail addresses they **already use**. One is fine. Never suggest making a new Gmail for this.

## Every day

**1. `today`** prints the plan and writes one draft per email into `outbox/<date>/`. Follow-ups come first, then the new emails.

**2. For every new email:** make the sample for that YouTuber first (the steps in `SKILL.md`).

**3. The member puts the sample in their own Google Drive,** in a folder called `samples`, and shares the file so anyone with the link can view it. The link has to open for someone who is not signed in: open it in a private window to be sure. The email carries that link.

**4. Fill the parts in `[brackets]` of the draft:**
- `[Name]`: the person's first name, only when the channel plainly shows it. If you are not sure, ask the member.
- `[niche]`: what their videos are about, in two or three plain words.
- `[video title]`: the title of the video the sample was cut from.
- `[preview and link]`: `preview.gif` from the sample folder, and the Drive link.
- `[Your name]`: the member's name.
- `[topic]` (follow-up 1 only): what their latest video is about, from the "Their latest video" line. Check on their channel that it is still their latest.

Change nothing else. The wording is fixed. The subject is **Partnership**.

**5. The member checks the email.** It has to answer four questions in a few seconds:
1. Who is this? (a video editor in their niche)
2. Why is he writing? (he made something for this channel)
3. Is there proof? (the sample)
4. What does he want? (to edit one full video for free)

Also: the right name, the right video title, and as short as it can be.

**6. The member sends.** Each draft says which address it goes **From**. For a new email, the member opens Gmail signed in to that address, pastes To, Subject and the text into a new email, reads it once, and sends it. A follow-up goes as a reply to the first email, from the same address: the member opens that email in Sent, clicks Reply, pastes the text and sends. The subject stays "Re: Partnership", and the YouTuber sees the first email and the sample under it.

**7. `sent all`** (or `sent 1 3 4` for only those numbers) writes today's date and the "sent from" address into the list. Run it only for emails that really went out.

## The rules the tool keeps

| Rule | Number |
|---|---|
| New emails a day, per address | 5 (two addresses: 10, the next five from the second one) |
| Follow-up 1, 2, 3 | 3 days, 1 week and 3 weeks after the first email, then stop |
| Most emails a day from one address, follow-ups included | 20 in its first month, 30 after. The month counts per address, from the day that address sends its first cold email |
| When the limit is reached | follow-ups go first; the tool says so and holds the extra new emails for tomorrow |
| A YouTuber who replied | no more follow-ups (anything typed in `reply` stops them) |

If the list is open in Excel when you log, the tool stops and changes nothing: close it and run the same command again.
