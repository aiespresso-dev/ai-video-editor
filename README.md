# AI Video Editor — Claude Code Skill

Turn raw footage into professional short-form videos (TikTok, Reels, Shorts) using Claude Code. No video editing experience needed.

**What it does:** You give Claude a script or raw footage. It handles everything — cuts, captions, motion graphics, sound design, music, and color. You review and approve. Done.

## Two Ways to Create

**With a camera** — Film yourself, drop the clips in a folder, and Claude edits them into a polished short. It cuts dead air, adds animated captions, motion graphics, background music, and SFX.

**Without a camera** — No face needed. Connect HeyGen and an AI avatar presents for you. Same professional result — captions, motion, sound, everything.

## How It Works

1. **Set up your brand** — Colors, logo, voice. One-time setup. Claude walks you through it.
2. **Drop your footage** (or write a script for AI mode)
3. **Claude builds a storyboard** — Review it before anything renders
4. **Claude renders the video** — Full pipeline: captions, motion graphics, sound, music
5. **Review in the viewer** — Click timestamps to leave notes. Claude fixes what you mark.
6. **Export** — Final MP4 in your Output folder. Post it.

## What's Inside

| Component | What it does |
|---|---|
| **SKILL.md** | Master workflow — guides Claude through the entire edit |
| **8 Python scripts** | Compositing, captions, sound mixing, avatar handling, brand management |
| **Remotion project** | React-based motion graphics — 60fps animations, 3D, Lottie, effects |
| **18 SFX** | Clicks, whooshes, risers, impacts, dings, glitch sounds |
| **13 reference docs** | Hooks, pacing, transitions, anti-slop rules, motion effects |
| **Review viewer** | Localhost viewer for timestamped feedback |

## Quick Start

```bash
git clone https://github.com/Soso1900/ai-video-editor.git
cd ai-video-editor
cp brand.json.example brand.json   # or let Claude create it on first run
cd remotion && npm install && cd ..
```

Open Claude Code in the project folder and say:

> Edit my video

Claude reads the skill and walks you through setup. See [INSTALL.md](INSTALL.md) for full instructions and [SETUP-PROMPT.md](SETUP-PROMPT.md) for ready-to-paste prompts.

## Requirements

- **Claude Code** or Claude Cowork (Fable 5.2 or Opus 5.5 recommended)
- **Python 3.10+**
- **FFmpeg** installed and on PATH
- **Node.js 18+** (for Remotion motion graphics)
- **Optional:** HeyGen Creator plan for AI avatars
- **Optional:** ElevenLabs for professional voice

## Project Structure

```
video-editing-skill/
  SKILL.md              ← Master workflow (Claude reads this)
  brand.json            ← Your brand config (created on first run)
  scripts/              ← Python pipeline (8 scripts)
  remotion/             ← Motion graphics engine
  references/           ← Editing rules and patterns
  sounds/               ← SFX library
  agents/               ← Video fixer sub-agent
```

```
Your project folder:
  Raw/                  ← You put files here
    footage/            ← Your clips
    brand/              ← Your logos
    music/              ← Background tracks
  Edit/                 ← Claude's working files
  Output/               ← Final videos
```

## Made By

Built by [LocalX](https://localx.world) for the [AI Espresso](https://localx.world/ai-espresso) community.

Want video tutorials, premium motion templates, and community support? Join AI Espresso.

## License

MIT
