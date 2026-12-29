---
name: sample-maker
description: Makes one 30-second hyper-edited sample video from a YouTuber's own published video, whether they talk to the camera, record their screen with a small camera in a corner, or do both (tight cuts on the words, zooms, and motion graphics that build, move, connect and count on what they say, in their channel's own colours), with a GIF preview and a play-button still for a cold email. Also runs the day from the member's list: plans the cold emails and follow-ups, makes each new YouTuber's sample straight from the list without asking for a link, puts each sample in the member's Google Drive and writes each email as a draft in their Gmail (it never sends). The person can also name reference videos whose editing the sample should follow. Use when the user gives a YouTube link and asks for a sample, a demo edit or "the sample for this channel", asks who to email today, says to take a number of channels from the list and make the sample videos, asks to connect their Google Drive and Gmail, or asks to connect Instantly and make the campaign (the 100 dollar method). Works on Windows and Mac.
---

# Sample maker

You turn one published YouTube video into a 30-second sample that shows its YouTuber what a hyper-edited version of their own footage looks like. You make the first draft. The person checks it once before anything is sent.

## Rules that never bend

- **Skip channels that are already heavily edited.** A sample of footage that already has graphics on every sentence only redoes their editor's work. Step 3 decides this.
- **Never use the intro if it is the edited part.** The sample comes from a plain stretch: their own footage with nothing added. That is the person talking to the camera, or their screen recording with the camera in its corner.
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

On Windows write `python` in place of `python3`. If the person named no folder, make `samples/<channel-name>/` where you are and work there. If you do not know the channel yet, use any short name: the tool does not mind.

## The steps

**1. `doctor`** Prints what is installed. If anything is MISSING, stop and tell the person what and how to get it. A line that says `OLD` (yt-dlp) is a warning: carry on.

**2. `get <YouTube link>`** Downloads the video (1080p) and prints its title, channel and subscribers. It retries once by itself. If it says YouTube refused, stop and report that.

**3. `check`** Measures the video and lists the stretches you can use. Then **look at `work/video.jpg`** (the whole video in small frames, each with its time) and say what kind of video it is:

| What you see | Decision |
|---|---|
| One person talking to the camera, little or nothing added | Go on. Its scenes are `face` scenes. |
| A screen recording (a browser, an app, slides, a whiteboard) with the person in a small camera box, nothing designed added | Go on. Its scenes are `screen` scenes. |
| Both in turn: the person full screen for a while, then their screen | Go on. A stretch may hold both. |
| A screen recording with a voice and no camera at all | Go on, with `CAM = None` in step 6. The boards then have no speaker bubble. |
| The tool says SKIP and the video is a person talking | Stop, even if a minute here and there looks plain: the tool counted its cuts. It is already heavily edited. One exception: `work/video.jpg` shows only the person and their own plain screen or pages in turn, with nothing designed added. Those switches are not editing: go on as "both in turn", and pick the seconds yourself in step 4. |
| No SKIP from the tool, or a screen recording: edited in parts (an edited intro, a designed graphic now and then), but with stretches of about a minute where their own footage shows with nothing added | Go on, and take the sample from one of those plain stretches. The stretches the tool lists are measured by the shot or the camera, not by what is added: look at `work/stretch.jpg` before you use one. |
| Words burned in on most frames, or cards, labels and designed full-screen graphics all through, so that no stretch of about a minute is plain | Stop. It is already edited, whatever the numbers say. |
| Two people talking (a podcast, an interview) | Stop. This tool is for one voice. |

A screen recording cannot be judged by its cuts: a new page or a scroll looks like a cut. So for a screen recording the tool gives no verdict, or a SKIP that does not count, and this table decides. A screen that only zooms in and out is not edited enough to stop; designed graphics and captions all through are. On the frame sheet, a plain minute is three or more frames in a row with nothing added.

When you stop here, that is a finished, correct result: say why and suggest trying another video of the channel. **If the person tells you to make it anyway** (their own video, a test), go on with a stretch where their own footage shows with nothing added, and say in your end report that the check advised against it.

**4. `words`** Transcribes the best plain stretch (or `words A B` for seconds A to B of the video, at most 130). For a screen recording `check` may list no stretch, or one very long one: then pick the seconds yourself from `work/video.jpg`, 60 to 100 seconds in which they explain one thing and nothing is added. Read `work/words.txt`: every word has a number, and every line starts with its second in the stretch. Look at `work/stretch.jpg`, one frame every 2 seconds with the same seconds under it, so you can tell what is on screen at a word: if added graphics, another person or other footage show in it, run `words A B` on another stretch. Prefer a stretch with no music under the voice.

Then read `work/grid.jpg`, a frame with a yellow grid whose numbers are the x and y of the 1920x1080 frame:
- **A person talking to the camera:** note the face centre (x, y) and the face width from ear to ear. That is `FACE`. If they lean about, take the middle of where the head goes (`work/stretch.jpg`).
- **A screen recording:** note the camera box: its left edge `x`, its top edge `y`, its width `w` and height `h`. That is `CAM`. When unsure, a little too large is better than too small. If its corners are rounded, add `r`, the corner radius (a round camera: half its width).
- If the tool also wrote `work/grid2.jpg` (and `grid3.jpg`), the stretch holds more than one kind of picture. When one shows the person full screen and another the screen, read `FACE` from the first and `CAM` from the second.

**5. `style`** Reads the channel's colours from its thumbnails into `style.json`. Look at `work/thumbs.jpg`. If the accent is clearly not a colour their thumbnails use, change `"accent"` in `style.json` (a hex colour). If you make the accent dark, set `"ink"` to `#FFFFFF`; if bright, `#101216`. Things that glow and move look best on a dark board: if the tool chose a light one (`"dark": false`) and their thumbnails are dark, run `style dark`. `style light` is the other way round. If the accent is red or green, it looks like `'bad'` or `'good'`: give the ordinary things `colour='accent2'`, so that red and green keep their meaning.

**6. Write `plan.py`** in the sample's folder. `example/plan.py` is a full worked one for a person talking to the camera, `example/plan-screen.py` for a screen recording; `scenes.md` lists every scene type and its fields.

```python
KEEP = [(12, 58), (71, 96)]                       # word ranges to keep, in order, whole sentences only
FACE = dict(x=960, y=420, w=380)                  # a person talking to the camera (from work/grid.jpg)
CAM = dict(x=1500, y=700, w=360, h=340, r=40)     # a screen recording: its camera box. No camera at all: CAM = None
SCENES = [ dict(type='face', ...), dict(type='cards', start=24, ...), ... ]
```

Give `FACE` for a talking video, `CAM` for a screen recording, both for a stretch that has both.

Choosing the words (`KEEP`):
- The sample is **26 to 30 seconds**. That is about 70 to 95 words. The tool cuts the pauses out for you.
- Start on a sentence that grabs: a claim, a number, a problem. End on a finished thought.
- Whole sentences only. Drop filler sentences by leaving their words out. Never start or end in the middle of a sentence.
- The first and last line of `words.txt` may be cut mid-sentence by the stretch edge: do not use those.

Building the scenes (`SCENES`):
- **Motion graphics carry the sample, not text.** Go through the kept words phrase by phrase and ask: what is the THING here, and what does it DO? A folder opens, a page flies into a robot, a cable runs to three apps, a number counts up behind the head. Put that on screen with `things` and `moves` (`scenes.md`), on `motion` boards and beside the speaker. A board of cards with words is the last choice, used once at most. Captions: at most three or four in the whole sample.
- Tell it as one story: the same few things come back from scene to scene and change (the blue folder opens, then turns red).
- At least three `motion` boards, and in every `face` scene at least one thing beside or behind the speaker.
- **7 to 10 scenes, each 2 to 6 seconds.** `start` is the number of the word a scene begins on. The first scene needs no `start`.
- **Scene 1 is always their own footage**: `face` for a person talking, `screen` for a screen recording, with something landing inside the first second. They must see their own video first. The last scene is their own footage too.
- Never two full boards in a row (`motion`, `cards`, `number`, `bars`, `steps`): put a `face` or a `split` scene between them, so the speaker is never small for long. Two `face` scenes in a row are fine if the second starts with a `zoom`.
- **A screen recording:** the screen is their content, so `screen` scenes take at least half of the sample. A board goes where they say a list, a number or a comparison. Between two boards there is always a `screen` scene (here a `split` counts as a board: it shows the camera, not the screen). Put a `zoom` where they point at, type or draw something: the tool aims it at the spot where the picture changes, and the camera box stays where it is.
- **Both in one stretch:** use `face` where the person fills the frame and `screen` where the screen shows. `build` finds the frame where the picture changes, prints the word it falls on, and moves the change between a `face` and a `screen` scene onto that frame. If it then warns that a caption lands outside its scene, move that caption into the scene next to it.
- **Something new at least every 1.5 seconds**: a thing lands, opens, gets cabled, turns red. A zoom or a glide alone does not count. `build` lists every new thing with its word and measures the longest wait. Every element carries the number of the word that says it, so it lands on that word.
- A board's first element lands within 1 second of the scene's start. If it cannot, start the scene on a later word.
- Captions: 2 to 4 words, their own words, the key word in `[brackets]`. Card text: 1 or 2 words big, a few words small. Spell a name the way their title or their screen spells it, not the way Whisper heard it.
- Pick the scene type from what they say: a list becomes `split` or `steps`, a number becomes `number`, a comparison becomes `cards` with `'bad'` and `'hot'` or `bars`, a strong single word becomes `big` in a `face` scene (once per sample; a `screen` scene has no `big`).
- Only use `number` and `bars` for figures they actually say.

**7. `build`** Cuts the footage and the voice and writes `page.html`. It prints every kept word with its time, every scene, and **every new thing with its time, its word and the longest wait between two of them** (also in `work/news.json`). It warns when that wait is over 1.5 seconds and when a word on screen is not among the words they say. Fix every `STOP` it prints. Read each `WARNING` and fix what it names.

**8. `stills`** Writes `look1.jpg` and `look2.jpg`: the sample every half second. The page also checks itself and prints `LOOK AT` with the second for anything off the frame, over the face, over the bubble or the camera, or words that overlap: fix those first. Then look at both pictures and check:
- Is any frame empty or nearly empty for a second or more?
- Is any text cut off, overlapping the face, or too small to read on a phone?
- Does the bubble or the window show the face, not a shoulder, the wall or a piece of the screen? (If not, correct `FACE` or `CAM`.)
- In a `screen` scene: does each zoom land on what they talk about at that moment? `build` printed where each one aims. If one aims wrong, give it the point yourself: `(word, 1.4, x, y)`. Does a caption sit on the very thing they point at? Then take that caption out.
- Does each caption match the words spoken at that moment (compare with the timeline `build` printed)?
- Is their own footage (the person, or their screen) on screen within the first second and at the very end?

Fix what you found in `plan.py`, run `build` and `stills` once more (quick: the cut footage is kept as long as `KEEP` stays the same), and move on. One round only.

**9. `finish`** Renders the video (one to four minutes, more on a busy computer), mixes the sound, checks it by measurement and writes:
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

## If the person gives reference videos (optional)

The person may name one or more videos whose editing the sample should follow: "edit it in the style of this one", "like these two". A reference is **only looked at**. Nothing of it goes into the sample: no frame, no sound, no words. The words on screen are still the YouTuber's own, and step 3 still decides whether the YouTuber's video is skipped.

After step 5, run `reference <link or file> [more links]`. It measures each reference (never its captions), prints two numbers for the plan and writes two pictures per reference: `work/ref1.jpg` (the whole video in small frames) and `work/ref1-close.jpg` (four seconds of its opening and four seconds of the rest, up close). Look at both, then take **only what the tool can draw**:

| In the reference | Where it goes |
|---|---|
| How tight the pauses are cut | `MAXGAP = ` the number the tool printed, in `plan.py` |
| How often the picture changes | the length of your scenes: the number the tool printed (shorter scenes means more of them) |
| How hard and how often it zooms (compare the size of the face or the screen from frame to frame in the close sheet) | your zoom numbers. Mild: 1.06 to 1.10 on a face, 1.25 on a screen. Hard: 1.14 to 1.18 on a face, 1.5 to 1.6 on a screen. Never zooms: no `zoom` |
| The captions: capitals or not, heavy or lighter letters, the key word coloured or not marked | in `style.json`: `"caption_case"` (`asis`, `upper`, `lower`), `"caption_highlight"` (`colour`, `none`), `"caption_weight"` (`heavy`, `bold`). Leave a key out for the usual look |
| How much of it is full-screen graphics | how many boards you use: none, one or two, or every other scene |
| Its colours | **only if the person says to use the reference's colours**: `style reference`. Otherwise the colours stay the channel's own |

With more than one reference, take what they have in common; where they differ, follow the first.

In your end report add two short lists: **taken from the reference** (each thing with its number or setting) and **seen in the reference but not copied**, because the tool has no way to draw it (the tool prints that list: other footage over the speaker, music, word-by-word or boxed captions, emojis, brand logos, other transitions, colour grading, their fonts). Never say the sample is in the reference's style without those two lists.

## What to tell the person at the end

Short and plain:
1. Where the four files are.
2. What the sample shows (which part of their video, how many scenes).
3. Each check, PASS or FAIL.
4. What you could not judge: **nobody has listened to it**. Ask them to do the one-minute check below.
5. Anything you fixed in the one round, and anything you left.
6. If references were given: what you took from them and what you could not copy.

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

When the person asks who to email today, tells you to take a number of channels from their list and make the samples ("take five of these channels", "do ten") or as many as their usage allows ("make as many samples as you can with the usage I have left"), wants their emails and follow-ups planned or logged, asks to connect their Google Drive and Gmail, or asks to connect Instantly or make the campaign (its section "The 100 dollar method"), follow `outreach.md` next to this guide. It runs the whole day from the list: you do not ask for a link, and you do not ask before each sample. The tool only plans and drafts: the person reads and sends every email.

## If something goes wrong

| It says | Do this |
|---|---|
| `STOP: ... is missing. Run "x" first` | Run that step. |
| `STOP: YouTube refused this download` | Stop and report. Do not retry in other ways. |
| `word N is not inside KEEP` | An element points at a word you cut. Use a word inside `KEEP`. |
| `"x" is not a field of ...` | Check `scenes.md` for that scene type's fields. |
| The big word is not behind the head | Normal on Windows: it sits beside the head instead. On a Mac the tool builds its own cut-out helper the first time; it needs Apple's Command Line Tools (`xcode-select --install`, ask first). |
| `a screen scene needs CAM` or `a face scene needs FACE` | Add that line to `plan.py`, read from `work/grid.jpg` (step 4). |
| The render stops or the browser is not found | Run `doctor`. Chrome or Edge must be installed, or set `CHROME` to the browser file. |
| You run inside a sandbox (Codex and similar) and the browser will not start | Set `CHROME_FLAGS="--single-process --no-zygote --disable-gpu"` and run the step again. The sandbox must allow the internet for step 2. |
| Whisper prints a graphics-memory error | Nothing to do: the tool runs it again on the processor by itself. |
