# AI video editing kit

Two tools for Claude Code:

- **sample-maker**: makes a 30-second edit of a YouTuber's own video in the style of their channel. It also runs your day from your list: it makes the samples, puts them in your Google Drive and writes each email as a draft in your Gmail. It never sends anything.
- **youtuber-finder**: give it your niche and it makes a list of YouTubers to email.

## Install

Open Claude Code in your agency folder and paste this:

```
Install the kit from https://github.com/Itsme23476/ai-video-editing-kit into this folder. Put sample-maker in this folder's .claude/skills folder, and put youtuber-finder in this folder. Then check what my computer is missing for the sample maker, tell me, and ask me before you install anything.
```

## Use

Say these in Claude Code, in your agency folder:

- `connect my Google Drive and my Gmail` (once; it uses the free plan of Composio, and you allow Google in your browser)
- `take five of these channels and make the sample videos` (any number; the samples land in your Drive, the emails in your Gmail as drafts)
- `sent all` (after you pressed Send yourself)
- `make a sample for [YouTube link]` (one video, without the list)
- `connect my Instantly and make the campaign` (only for the 100 dollar method, once your Instantly addresses are warmed up: your new emails then go out through Instantly with their follow-ups, and you press Launch yourself). After that, once you have checked the day's samples: `send them to Instantly`

You can name reference videos ("in the style of this one"): Claude looks at them first and tells you what it took from them.

The finder needs a free YouTube key. The steps are in [youtuber-finder/README.md](youtuber-finder/README.md).
