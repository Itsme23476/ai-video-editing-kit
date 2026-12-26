# Scene types for plan.py

Every scene is a `dict`. `type` says which kind. `start` is the number of the word (from `work/words.txt`) the scene begins on; the first scene has none. Every element begins with the number of the word it lands on. That word must be inside `KEEP`.

`[brackets]` inside any text mark the key word: it takes the channel's accent colour.

The frame is 1920x1080. On board scenes the speaker stays live in a bubble, bottom right: the face of a talking video, or the camera box of a screen recording. A screen recording with no camera (`CAM = None`) has no bubble.

Their own footage is shown by two scene types: `face` when the person fills the frame, `screen` when it is a screen recording. The first and the last scene are one of these.

## face
The speaker full screen. Use it first, last, and between boards.

```python
dict(type='face', start=40,
     caps=[(41, 'pay [less] tax'), (46, 'every [single] year')],   # big captions, bottom centre; each replaces the one before
     zoom=[(46, 1.12)],                                             # punch in on a word: 1.06 to 1.18
     tag=(40, 'Tax strategy'),                                      # a small label, top left (optional)
     big=(48, 'EVERY|YEAR'))                                        # one giant word around the head (optional, once per sample)
```
- `caps`: 2 to 4 words each, at most 26 characters. 1 to 3 per scene.
- `zoom`: a punch-in that stays until the scene ends. Put it on the stressed word. A scene may hold two (1.08 then 1.16).
- `big`: write the word in CAPITALS with one `|` near its middle: the head sits in the gap. At most 10 letters. With the Mac mask tool the letters go behind the head; without it they sit beside it.

## screen
A screen recording full screen, as they recorded it: the screen and their small camera. Use it first, last, and between boards.

```python
dict(type='screen', start=40,
     caps=[(41, 'open the [terminal]'), (46, 'one [command]')],     # captions on a plate, low on the screen, never on the camera box
     zoom=[(46, 1.4), (52, 1)],                                     # a smooth zoom on the screen; 1 = back out
     tag=(40, 'Step 1'))                                            # a small label in a top corner (optional)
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
- `MAXGAP = .22` (optional) the longest pause, in seconds, left between two words. Raise it to .3 if the cut sounds rushed. With a reference video, use the number the `reference` step printed.

## The caption look (style.json)

Three optional keys, usually taken from a reference video (see `SKILL.md`). Leave them out for the usual look.

- `"caption_case"`: `"asis"` (as you wrote it), `"upper"` (ALL CAPITALS) or `"lower"`.
- `"caption_highlight"`: `"box"` (the key word in a coloured box), `"colour"` (the key word only coloured) or `"none"`.
- `"caption_weight"`: `"heavy"` (thick letters) or `"bold"` (lighter).
