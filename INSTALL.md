# Installation Guide

Get Claude to edit your short-form videos (TikTok, Reels, YouTube Shorts) — captions, motion graphics, sound design, and professional pacing. No editing experience needed.

## Prerequisites

| Tool | Why | Install |
|------|-----|---------|
| **Claude Code** (or Claude Cowork) | Runs the editing skill | [claude.ai/code](https://claude.ai/code) |
| **Python 3.10+** | Powers the editing pipeline | [python.org](https://www.python.org/downloads/) |
| **FFmpeg** | Cuts, composites, and renders video | [ffmpeg.org](https://ffmpeg.org/download.html) — must be on your PATH |
| **Node.js 18+** | Builds Remotion motion graphics | [nodejs.org](https://nodejs.org/) |

### Optional (for AI avatar mode)

| Tool | Why | Setup |
|------|-----|-------|
| **HeyGen** Creator plan ($29/mo) | AI avatar that presents your script — no camera needed | Sign up at [heygen.com](https://www.heygen.com), then connect to Claude Code: `claude mcp add -s user --transport http heygen https://mcp.heygen.com/mcp/v1/` |
| **ElevenLabs** | Professional AI voice for your avatar | Connect via the ElevenLabs connector in Claude (already available — no extra setup) |

You can skip both if you only edit your own recorded footage.

## Installation

```bash
# 1. Clone the repo
git clone https://github.com/aiespresso-dev/ai-video-editor.git
cd ai-video-editor

# 2. Install Remotion dependencies (motion graphics engine)
cd remotion
npm install
cd ..

# 3. Install Python dependencies
pip install pillow faster-whisper
```

That's it. The skill reads `SKILL.md` automatically when you open Claude Code in the project folder.

> **Alternative:** If you already have a Claude Code project, copy the `video-editing-skill/` folder into it and run `claude skill add ./video-editing-skill`.

## First Run

Open Claude Code in the project folder (use **Fable 5.2** or **Opus 5.5** as the model) and say:

```
Edit my video
```

The skill walks you through setup on the first run:

1. **Choose your mode** — Do you record yourself, use AI avatars, or both?
2. **Set your brand** — Paste your brand colors (hex codes) or drop a screenshot and Claude extracts them. Add your logo to `Raw/brand/`.
3. **Connect your avatar** *(AI mode only)* — Claude helps you set up your HeyGen avatar and ElevenLabs voice.

Everything saves to `brand.json`. Next time, it just loads your brand and starts editing.

## Project Folder Structure

Create this folder structure in your project. Put your files in `Raw/` — Claude handles the rest.

```
Raw/                  ← You provide these
  footage/            ← Your video clips (main footage)
  broll/              ← B-roll clips
  screenshots/        ← Screen captures
  avatar/             ← Your headshot photo (for HeyGen)
  music/              ← Background music tracks (.mp3)
  brand/              ← Your logos (.png)
  references/         ← Reference videos you want to match

Edit/                 ← Claude creates these (don't touch)
  avatar/             ← Generated avatar segments
  work/               ← Working files
  captions/           ← Caption images
  versions/           ← Draft renders

Output/               ← Your final videos land here
```

## Two Editing Modes

**Recorded mode** — You film yourself (camera, phone, screen recording). Claude cuts silences, adds animated captions, motion graphics, sound design, and background music.

**AI mode** — No camera needed. Write a script, and an AI avatar presents it for you — with your brand colors, your voice, your style. Claude adds motion graphics, captions, and sound on top.

**Both mode** — Choose per video. Some videos you're on camera, others the avatar handles it.

## How the Review Flow Works

Claude doesn't just render and hand you a file. You review at every step:

1. **Storyboard** — Claude shows you the plan (segments, timing, graphics) and asks for approval before rendering anything.
2. **Review viewer** — After rendering, a viewer opens at `http://127.0.0.1:4600`. Watch the video and the contact sheet side by side.
3. **Leave notes** — Click any timestamp in the viewer and type what you want changed. Press "Send all notes to agent" when done.
4. **Apply changes** — Tell Claude: `Read my review notes`. It lists every note and confirms what it will change before doing anything.

## Tips

- **Model choice matters.** Use Fable 5.2 for creative production (better motion graphics, smarter editing choices). Use Opus 5.5 for debugging pipeline issues. Don't switch models mid-production.
- **Music sets the tone.** Tutorials need calm lo-fi. Product showcases need higher energy. Tell Claude the vibe or drop a track in `Raw/music/`.
- **Brand once, use everywhere.** Your `brand.json` drives every video — colors, fonts, logos, avatar, voice. Change it once, every future video matches.
- **Start simple.** Your first video can be a 30-second clip with captions. You don't need to use every feature on day one.

## Troubleshooting

| Problem | Fix |
|---------|-----|
| FFmpeg not found | Make sure it's on your PATH: run `ffmpeg -version` in your terminal |
| Remotion won't render | Run `npm install` inside the `remotion/` folder. On Windows, install from a regular terminal, not from Claude Code |
| HeyGen avatar has no background | Full-screen segments use MP4 format (keeps background). Split-screen uses WebM transparent. The skill handles this — if it looks wrong, check that `avatar_layer.py` got `--layout full` or `--layout split` |
| McAfee blocks HeyGen downloads | Add an exclusion for `files2.heygen.ai` or use `curl --ssl-no-revoke` |
| Captions look wrong | Run `python scripts/brand.py validate` to check your brand.json |

## Need Help?

- **Community:** Join [AI Espresso](https://localx.world/ai-espresso) for tutorials, templates, and support
- **Issues:** Open an issue on this repo
- **Updates:** Star the repo to get notified when new features drop
