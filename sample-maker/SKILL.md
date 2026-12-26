---
name: sample-maker
description: Makes one 30-second hyper-edited sample video from a YouTuber's own published video (tight cuts on the words, punch-in zooms, captions and motion graphics that land on what they say, in their channel's own colours), with a GIF preview and a play-button still for a cold email. Also plans the day's cold emails and follow-ups from the member's list and writes the drafts (it never sends). Use when the user gives a YouTube link and asks for a sample, a demo edit or "the sample for this channel", or asks who to email today. Works on Windows and Mac.
---

# Sample maker

You turn one published YouTube video into a 30-second sample that shows its YouTuber what a hyper-edited version of their own footage looks like. You make the first draft. The person checks it once before anything is sent.

## Rules that never bend

- **Skip channels that are already heavily edited.** A sample of footage that already has graphics on every sentence only redoes their editor's work. Step 3 decides this.
- **Never use the intro if it is the edited part.** The sample comes from a plain stretch: the person talking, nothing added.
- **Words come from Whisper on the downloaded sound.** Never fetch YouTube captions, by any route.
- **If YouTube refuses the download, stop.** Never try to get around its checks. Report it.
- **On-screen text is their own words.** Numbers exactly as they said them. Never invent a fact, a number, a logo or a claim.
- **Ask before installing anything.** `doctor` says what is missing; the person decides.
- **The sample goes only to the YouTuber it was made for.** It is never posted anywhere.
- One build, one look at the stills, **at most one round of fixes**, then finish. If a sound check then fails, one repair run is allowed (step 9).

## How to run the tool

Everything is one file: `tools/sample.py`, next to this guide. Run it **from the sample's own folder** (one empty folder per YouTuber):

```
python3 "<folder of this guide>/tools/sample.py" <step>
```

On Windows write `python` in place of `python3`. If the person named no folder, make `samples/<channel-name>/` where you are and work there.

## The steps

**1. `doctor`** Prints what is installed. If anything is MISSING, stop and tell the person what and how to get it. A line that says `OLD` (yt-dlp) is a warning: carry on.

**2. `get <YouTube link>`** Downloads the video (1080p) and prints its title, channel and subscribers. It retries once by itself. If it says YouTube refused, stop and report that.

**3. `check`** Measures how edited the video is and lists its plain stretches. Then **look at `work/video.jpg`** (the whole video in small frames) and decide:

| What you see | Decision |
|---|---|
| The tool says SKIP | Stop. Tell the person this video is already heavily edited. |
| Words burned in under the speaker on most frames, or cards and labels popping up all through the video | Stop. It is already edited, whatever the numbers say. |
| A screen recording, a podcast with two people, or no face at all | Stop. This tool is for one person talking to the camera. |
| Mostly one person talking, little or nothing added | Go on. |

When you stop here, that is a finished, correct result: say why and suggest trying another video of the channel.

**4. `words`** Transcribes the best plain stretch (or `words A B` for seconds A to B of the video, at most 130). Read `work/words.txt`: every word has a number. Look at `work/stretch.jpg`: if graphics, another person or other footage show in it, run `words A B` on the next stretch that `check` listed. Prefer a stretch with no music under the voice. Read `work/face.jpg`: note the face centre (x, y) and the face width from ear to ear, using the yellow grid numbers.

**5. `style`** Reads the channel's colours from its thumbnails into `style.json`. Look at `work/thumbs.jpg`. If the accent is clearly not a colour their thumbnails use, change `"accent"` in `style.json` (a hex colour). If you make the accent dark, set `"ink"` to `#FFFFFF`; if bright, `#101216`.

**6. Write `plan.py`** in the sample's folder. It holds three things. `example/plan.py` is a full worked one; `scenes.md` lists every scene type and its fields.

```python
KEEP = [(12, 58), (71, 96)]             # word ranges to keep, in order, whole sentences only
FACE = dict(x=960, y=420, w=380)        # from work/face.jpg
SCENES = [ dict(type='face', ...), dict(type='cards', start=24, ...), ... ]
```

Choosing the words (`KEEP`):
- The sample is **26 to 30 seconds**. That is about 70 to 95 words. The tool cuts the pauses out for you.
- Start on a sentence that grabs: a claim, a number, a problem. End on a finished thought.
- Whole sentences only. Drop filler sentences by leaving their words out. Never start or end in the middle of a sentence.
- The first and last line of `words.txt` may be cut mid-sentence by the stretch edge: do not use those.

Building the scenes (`SCENES`):
- **7 to 10 scenes, each 2 to 5 seconds.** `start` is the number of the word a scene begins on. The first scene needs no `start`.
- **Scene 1 is always `face`**, with a caption inside the first 1.5 seconds. They must see themselves first.
- Never two full boards in a row (`cards`, `number`, `bars`, `steps`): put a `face` or a `split` scene between them, so the speaker is never small for long. Two `face` scenes in a row are fine if the second starts with a `zoom`.
- **Something new at least every 1.5 seconds**: a caption, a card, a zoom. Every element carries the number of the word that says it, so it lands on that word.
- A board's first element lands within 1 second of the scene's start. If it cannot, start the scene on a later word.
- Captions: 2 to 4 words, their own words, the key word in `[brackets]`. Card text: 1 or 2 words big, a few words small.
- Pick the scene type from what they say: a list becomes `split` or `steps`, a number becomes `number`, a comparison becomes `cards` with `'bad'` and `'hot'` or `bars`, a strong single word becomes `big` in a `face` scene (once per sample).
- Only use `number` and `bars` for figures they actually say.

**7. `build`** Cuts the footage and the voice and writes `page.html`. It prints every kept word with its time and every scene. Fix every `STOP` it prints. Read each `WARNING` and fix what it names.

**8. `stills`** Writes `look1.jpg` and `look2.jpg`: the sample every half second. Look at both and check:
- Is any frame empty or nearly empty for a second or more?
- Is any text cut off, overlapping the face, or too small to read on a phone?
- Does the bubble or the window show the face, not a shoulder or the wall? (If not, correct `FACE`.)
- Does each caption match the words spoken at that moment (compare with the timeline `build` printed)?
- Is the face on screen within the first second and at the very end?

Fix what you found in `plan.py`, run `build` and `stills` once more, and move on. One round only.

**9. `finish`** Renders the video (about a minute), mixes the sound, checks it by measurement and writes:
- `sample.mp4` the sample, 1920x1080
- `preview.gif` four seconds for the email
- `still.jpg` a frame with a play button
- `report.json` the numbers

It prints PASS or FAIL for six checks. On a FAIL, do what the table says, once, then run `build` and `finish` again. If it still fails, leave it and report it.

| Check | A FAIL means | Do this, once |
|---|---|---|
| `words_intact` | A word was chopped or lost. `report.json` lists it under `words_lost`. | Move that `KEEP` edge to the sentence boundary. |
| `no_gap_at_joins` | Dead air longer than 0.4 s is left in, at `longest_pause_at_s`. | Take `MAXGAP` out of `plan.py` if you set it. If you did not, report it. |
| `no_click_at_joins` | A jump in the sound where two pieces meet. | Report it with the time. |
| `loudness`, `true_peak` | The tool could not reach -16 LUFS or stay under -1 dB. | Report it. |
| `no_music_under_voice` | Their own music plays under this stretch. | It cannot be fixed in this stretch: say so. |

## What to tell the person at the end

Short and plain:
1. Where the four files are.
2. What the sample shows (which part of their video, how many scenes).
3. Each check, PASS or FAIL.
4. What you could not judge: **nobody has listened to it**. Ask them to do the one-minute check below.
5. Anything you fixed in the one round, and anything you left.

### The one-minute check (the same six points as in the classroom)

The person watches the sample once, with the sound on:

1. No word is cut off at the start or end of a piece.
2. Nothing is said twice, and there is no dead pause.
3. The text on screen is spelled right, names above all.
4. No black frame, frozen frame or one-frame flash.
5. It looks like their channel, not like someone else's.
6. The link opens for someone who is not signed in.

Point 6 is for after they put `sample.mp4` in their Google Drive folder `samples`: they open the link in a private window. If you already saw something that touches one of the six points, name the point and the second it happens at.

## Sending and follow-ups

When the person asks who to email today, or to plan or log their emails and follow-ups, follow `outreach.md` next to this guide. The tool only plans and drafts: the person reads and sends every email.

## If something goes wrong

| It says | Do this |
|---|---|
| `STOP: ... is missing. Run "x" first` | Run that step. |
| `STOP: YouTube refused this download` | Stop and report. Do not retry in other ways. |
| `word N is not inside KEEP` | An element points at a word you cut. Use a word inside `KEEP`. |
| `"x" is not a field of ...` | Check `scenes.md` for that scene type's fields. |
| The big word is not behind the head | Normal on Windows: it sits beside the head instead. The Mac-only mask tool is optional. |
| The render stops or the browser is not found | Run `doctor`. Chrome or Edge must be installed, or set `CHROME` to the browser file. |
| You run inside a sandbox (Codex and similar) and the browser will not start | Set `CHROME_FLAGS="--single-process --no-zygote --disable-gpu"` and run the step again. The sandbox must allow the internet for step 2. |
| Whisper prints a graphics-memory error | Nothing to do: the tool runs it again on the processor by itself. |
