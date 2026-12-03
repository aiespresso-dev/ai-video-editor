# Setup Prompts

Ready-to-paste prompts for Claude Code. Copy any block below, paste it into your Claude Code session, and go.

---

## First-Time Setup (Quick — One Message)

Give Claude everything at once. Drop a screenshot of your website or social profile alongside this message — Claude extracts your colors automatically.

```
Read the video editing skill in SKILL.md. This is my first time.

Here's my brand:
- Name: [your brand name]
- Colors: extract from the screenshot I attached (or: background #___, accent #___, text #___)
- Logo: I put it in Raw/brand/
- Mode: I want to [record myself / use AI avatar / both]

Set up my brand.json and let's make my first test video — a 30-second short.
```

Replace the bracketed parts with your info. If you don't have a logo yet, leave it out — Claude will skip it.

---

## First-Time Setup (Step by Step)

If you prefer Claude to ask you one question at a time:

```
Read the video editing skill in SKILL.md. This is my first time using it.
Walk me through the setup step by step — help me choose my mode, set my
brand colors, and connect my avatar and voice if I need them.
```

---

## Edit a Recorded Video

You filmed something and want Claude to cut it into a polished short.

```
I have a recorded video in Raw/footage/. Edit it into a 60-second
vertical short for TikTok. Keep my best takes, cut the dead air,
add captions, motion graphics, and background music. Show me the
storyboard before rendering.
```

---

## Create an AI Video (No Camera)

Make a full video using an AI avatar — no filming required.

```
Create a [TOPIC] video using my AI avatar. Write a 60-second script,
generate the avatar segments via HeyGen, add motion graphics and
captions. Present the storyboard before rendering.
```

Replace `[TOPIC]` with your subject, e.g. "product launch for my SaaS app".

---

## Update Brand Colors

Refresh your palette from a screenshot or new hex values.

```
Update my brand colors. Here's a screenshot of my website: [drop screenshot].
Extract the colors and update brand.json.
```

Drop the screenshot into the chat alongside the prompt. Claude extracts the palette and asks you to confirm before saving.

---

## Change the Music

Swap the background track to match the video's energy.

```
The current music doesn't match this video's energy. Find a different
royalty-free track — this is a [tutorial/showcase/launch] video,
so it needs [calm/medium/high] energy.
```

Pick one word from each bracket. Example: "this is a showcase video, so it needs high energy."

---

## Apply Review Notes

After using the storyboard viewer to leave timestamped notes, tell Claude to read and apply them.

```
Read my review notes from the storyboard viewer and apply the changes.
Don't re-render the whole video — just fix the segments I noted.
```

---

## Tips

- **Storyboard viewer:** When Claude opens the review viewer, click any timestamp to add a note. Press "Send all notes to agent." Then come back to Claude and use the review prompt above.
- **Modes:** `recorded` = you film yourself. `ai` = HeyGen avatar, no camera. `both` = you pick per video.
- **Brand colors:** Run `python scripts/brand.py colors <screenshot>` anytime to extract a palette from an image.
- **Voice:** Your AI voice is set in `brand.json` under `ai_mode.voice_id`. To change it, ask Claude to list available ElevenLabs voices.
