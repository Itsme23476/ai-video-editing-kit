# Scene types for plan.py

Every scene is a `dict`. `type` says which kind. `start` is the number of the word (from `work/words.txt`) the scene begins on; the first scene has none. Every element begins with the number of the word it lands on. That word must be inside `KEEP`.

`[brackets]` inside any text mark the key word: it takes the channel's accent colour.

The frame is 1920x1080. On board scenes the speaker stays live in a bubble, bottom right: the face of a talking video, or the camera box of a screen recording. A screen recording with no camera (`CAM = None`) has no bubble.

**What carries the edit is things that move, not words on a card.** `motion` boards, and `things` on the footage itself, are the heart of a sample. The other boards (`cards`, `split`, `number`, `bars`, `steps`) are for a list or a figure now and then.

Their own footage is shown by two scene types: `face` when the person fills the frame, `screen` when it is a screen recording. The first and the last scene are one of these.

## things and moves (in a `motion`, `face` or `screen` scene)

A **thing** lands on a word. A **move** is what happens to it on a later word. Draw what they say: if they say a folder with instructions goes to three apps, a folder drops, pages fly out of it, the folder slides over and a cable runs from it to each app.

```python
things=[dict(id='f', kind='folder', icon='bolt', on=13, at=(880, 640), size=520, how='drop'),
        dict(id='p', kind='page', text='[instructions]', on=15, at=(400, 500), size=290, out_of='f'),
        dict(id='r', kind='icon', icon='robot', on=22, at=(1100, 300), size=240, how='right', label='your agent')],
moves=[(15, 'f', 'open'), (17, 'p', 'into', 'f'), (22, 'f', 'link', 'r'), ((25, .2), 'r', 'good')]
```

Every thing: `on` the word it lands on, `at` its middle in the 1920x1080 frame, `size` its width in pixels (for words: the letter height). `(25, .2)` in place of a word number means two tenths of a second after word 25; `(25, -.1)` a tenth before.

| `kind` | What it is | Its own fields |
|---|---|---|
| `icon` | a tile with a drawn icon | `icon`, `fill=True` (a solid tile, for the main one) |
| `folder` | a folder with sheets in it | `icon` on its front |
| `page` | a sheet that writes itself | `text` its heading, `code=True` lines of code |
| `window` | a browser window | `show='site'` a page that builds itself, `'video'` an edit being cut, `'screen'` their own footage, live, cropped to `crop=(x, y, w, h)`; `text` is typed in its address bar |
| `text` | words in the air, the key word slanted in the accent colour | `text`, `typed=True` |
| `num` | a number that counts up | `value`, `pre`, `suf` |
| `swarm` | many small copies | `of` (`'folder'`, `'icon'` or `'page'`), `icon`, `count`; `how='stream'` with `frm=(x, y)`, `to=(x, y)`, `spread` and `end` (how wide it starts and ends), or `how='float'` with `area=(x, y, w, h)` |
| `lens` | a magnifying glass | |

- Optional for all: `id` (needed for moves), `how` it arrives (`'pop'`, `'drop'`, `'rise'`, `'left'`, `'right'`, or `'cut'`: already there and finished, a window with its page built), `out_of='id'` (it flies out of that thing), `label` and `side` (`'below'`, `'right'`, `'left'`) and `label_size`, `colour` (`'accent'`, `'accent2'`, `'good'`, `'bad'`, `'plain'`), `rot` and `tilt` in degrees, `z` (what lies on top).
- `back=True` (only on a `face` scene): the thing passes **behind the speaker's head**. Let something fly from one side to the other behind them. Without the Mac mask tool it fades out around the head.
- Icons: `robot`, `question`, `warning`, `bug`, `code`, `terminal`, `globe`, `video`, `image`, `search`, `play`, `check`, `cross`, `plus`, `bolt`, `star`, `heart`, `user`, `users`, `lock`, `key`, `shield`, `eye`, `brain`, `money`, `chart`, `growth`, `clock`, `calendar`, `mail`, `chat`, `phone`, `house`, `book`, `gear`, `cart`, `box`, `gift`, `target`, `flag`, `pen`, `camera`, `mic`, `music`, `cloud`, `download`, `upload`, `link`, `trash`, `bulb`, `fire`, `leaf`, `dumbbell`, `plate`, `car`, `plane`, `health`, `hammer`. No brand logos: a name goes in `label`.

| Move | What happens |
|---|---|
| `(word, id, 'to', (x, y))` or `(x, y, scale)` | it glides there |
| `(word, id, 'into', 'other')` | it flies into the other thing, which jumps |
| `(word, id, 'link', 'other')` | a cable draws itself between the two, light runs along it |
| `(word, id, 'open')`, `'close'` | a folder opens or closes |
| `(word, id, 'good')` / `'bad'` | green with a tick / red, shaking, with a cross |
| `(word, id, 'hot')` / `'dim'` | it starts to glow / it steps back |
| `(word, id, 'flip', 'icon', 'colour')` | it turns over and is something else |
| `(word, id, 'type', 'words')` | a window's address is typed |
| `(word, id, 'out', 'left')` | it leaves (`'right'`, `'up'`, `'down'`, or nothing: it shrinks away) |

Where to put things:
- 3 to 5 big things at a time. Big: a tile 230 to 400 wide, a folder 350 to 560, a window 750 to 1050.
- On a board, keep clear of the speaker's bubble: x over 1500 together with y over 680.
- On a `face` scene, beside the head, at about its height: nothing over the face, not even on its way in. A thing left of the head comes from the left (`how='left'`) or drops; one on the right comes from the right. On a `screen` scene, over a part of the page they are not talking about, never over the camera box.
- One story, one set of things: the thing that lands in one scene comes back in the next (`how='cut'` puts it there from the first frame).
- An `into` lands half a second after its word. To hit a word exactly, start it one or two words earlier.

## motion
A board where things happen: only `things`, `moves`, an optional `title` and an optional `zoom`. This is the main board of a sample.

```python
dict(type='motion', start=44, title='It can [build] it', things=[...], moves=[...], zoom=[(50, 1.2, 900, 400)])
```
- `zoom`: `(word, how much, x, y)`: the camera glides in on that point, 1.1 to 1.4.
- One long `motion` scene of 5 or 6 seconds is fine when something lands on nearly every phrase.

## face
The speaker full screen. Use it first, last, and between boards.

```python
dict(type='face', start=40,
     caps=[(41, 'pay [less] tax'), (46, 'every [single] year')],   # big captions, bottom centre; each replaces the one before
     zoom=[(46, 1.12)],                                             # punch in on a word: 1.06 to 1.18
     tag=(40, 'Tax strategy'),                                      # a small label, top left (optional)
     big=(48, 'EVERY|YEAR'),                                        # one giant word around the head (optional, once per sample)
     things=[...], moves=[...])                                     # things beside or behind the speaker (see above)
```
- `caps`: 2 to 4 words each, at most 26 characters. A caption stays until the next one or the end of the scene, so put it on a late word. **Now and then, not on every scene**: at most three or four in the whole sample. The key word only changes colour. Put a thing beside the speaker instead.
- `zoom`: a punch-in that stays until the scene ends. Put it on the stressed word. A scene may hold two (1.08 then 1.16).
- `big`: write the word in CAPITALS with one `|` near its middle: the head sits in the gap. At most 10 letters. A number counts up: `big=(84, '10,|000')`. With the Mac mask tool the letters go behind the head; without it they sit beside it.

## screen
A screen recording full screen, as they recorded it: the screen and their small camera. Use it first, last, and between boards.

```python
dict(type='screen', start=40,
     caps=[(41, 'open the [terminal]'), (46, 'one [command]')],     # captions on a plate, low on the screen, never on the camera box
     zoom=[(46, 1.4), (52, 1)],                                     # a smooth zoom on the screen; 1 = back out
     tag=(40, 'Step 1'),                                            # a small label in a top corner (optional)
     things=[...], moves=[...])                                     # things on top of their screen (see above)
```
- `caps`: as in `face`. They sit on a plate so they read over any page, beside the camera box. They cover what is under them: do not put one where the thing they point at sits low on the screen.
- `zoom`: `(word, how much)`, 1.2 to 1.6. The tool aims it at the spot where the picture changes right after that word (what they type, draw or open) and prints the point. To aim it yourself: `(word, 1.4, x, y)` with a point of the 1920x1080 frame. A zoom stays until the next one; `(word, 1)` goes back out. The camera box does not zoom: it stays in its place, on top.
- On a still page where only the mouse moves, give the point yourself: the tool has nothing to aim at. And since the camera box stays put, a zoom can slide a part of the page under it: aim so that the thing they talk about stays clear of the box.
- No `big` here.

## cards
Two to four cards in a row, each arriving on its word. For "not this, but that", for options, for short lists.

```python
dict(type='cards', start=24, title='It is [not] just about',
     cards=[(26, 'Pay less', 'in taxes', 'bad'), (33, 'Intentional', 'with your money', 'hot')])
```
- A card: `(word, 'BIG TEXT', 'small text', flag)`. Big text: 1 or 2 words, at most 12 characters. Small text and flag are optional.
- Flags: `'bad'` red cross and a strike through; `'good'` green tick; `'hot'` filled with the accent colour (the answer, the winner).

## split
The speaker in a window on one side, a headline and up to four points on the other. For a list they walk through.

```python
dict(type='split', start=38, title='Your [goal]', side='left',
     items=[(43, 'Reinvest in the business'), (54, 'Grow your commissions')])
```
- `items`: at most 4, each at most 28 characters. The newest one is lit.
- `side`: `'left'` (default) or `'right'`: where the speaker's window sits. Alternate it if you use two splits.
- From a screen recording the window shows the camera box, enlarged (at most 1.8 times, so it stays sharp). It needs a camera: not with `CAM = None`.
- In place of `items` you may give `number=(word, 250000, '$', '')` and `label='a year'`.

## number
One giant number that counts up on its word. Only for a figure they say.

```python
dict(type='number', start=60, title='What it [costs]', number=(62, 27853, '$', ''), label='at risk every year', sub=(66, 'for most realtors'))
```
- `number`: `(word, value, 'text before', 'text after')`. `250000, '$', ''` shows $250,000. `87, '', '%'` shows 87%. A value in quotes (`'10x'`) is shown as written.
- `label`: a line under the number. `sub`: a pill that arrives on a later word. Both optional.

## bars
Two to four bars growing on their words. Only for figures they say and compare.

```python
dict(type='bars', start=70, title='Interest [paid]', bars=[(72, 'At 7%', 502000, '$502K'), (76, 'At 5%', 335000, '$335K')])
```
- A bar: `(word, 'label', value, 'text shown')`. The tallest bar takes the accent colour. Leave the text out and the value counts up.

## steps
Three to five numbered steps on a line, each lighting up on its word. For a process or an order.

```python
dict(type='steps', start=80, title='The [three] steps', steps=[(82, 'Hire a strategist'), (86, 'Follow the plan'), (90, 'Check every quarter')])
```
- A label: at most 22 characters, it may wrap to two lines.

## Other names in plan.py

- `KEEP = [(first word, last word), ...]` the word ranges kept, in order.
- `FACE = dict(x=, y=, w=)` for a person talking to the camera: face centre and face width (ear to ear) in the 1920x1080 frame, from `work/grid.jpg`.
- `CAM = dict(x=, y=, w=, h=, r=)` for a screen recording: the camera box (left edge, top edge, width, height) and, if its corners are rounded, their radius `r` (a round camera: half its width). `CAM = None` when there is no camera at all.
- Give `FACE`, `CAM`, or both when the stretch has both kinds of picture.
- `SPELL = {22: 'Claude'}` (optional) a word Whisper misheard, spelled right: word number and spelling. The tool then knows that this word is said.
- `MAXGAP = .22` (optional) the longest pause, in seconds, left between two words. Raise it to .3 if the cut sounds rushed. With a reference video, use the number the `reference` step printed.

## The caption look (style.json)

Three optional keys, usually taken from a reference video (see `SKILL.md`). Leave them out for the usual look.

- `"caption_case"`: `"asis"` (as you wrote it), `"upper"` (ALL CAPITALS) or `"lower"`.
- `"caption_highlight"`: `"colour"` (the key word coloured) or `"none"`. There is no box behind a word.
- `"caption_weight"`: `"heavy"` (thick letters) or `"bold"` (lighter).
