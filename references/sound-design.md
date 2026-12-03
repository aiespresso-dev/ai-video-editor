# Sound design

Good sound design makes a reel feel premium, but it must sit **under** the voice.

## Sound sources (in order of preference)

1. **Skill SFX library** (`sounds/catalog.json`) — ships with the skill. 18 professionally generated sounds (ElevenLabs SFX v3) covering clicks, pops, whooshes, risers, impacts, ticks, typing, dings, cymbal swells, and glitch stingers. The catalog includes trigger rules, levels, and rotation logic.
2. **User's own library** (`Raw/music/` in the project folder) — music beds and any custom SFX the user provides.
3. **ElevenLabs SFX API** (on-demand) — when the catalog lacks a specific sound, generate it via ElevenLabs text-to-sound (`eleven_text_to_sound_v3` model, ~$0.002/second). Save the result to the catalog for reuse.
4. **FFmpeg synthesis** (last resort) — simple clicks and tones when nothing else is available.

**Never use sounds the user doesn't have the rights to.** ElevenLabs SFX requires a paid plan for commercial use.

## Target audio specs

| Spec | Value | Notes |
|---|---|---|
| Delivery loudness | −14 LUFS integrated | Standard for social platforms |
| Mean volume | −16 to −17 dB | Optimal for Instagram/TikTok/Shorts |
| Peak headroom | −0.5 to −2.0 dB | Leave headroom, never hard clip |
| Sample rate | 48 kHz | AAC encoding standard |
| Channels | Stereo | Even if source is mono, deliver stereo |

## The 7-layer architecture

Build several layers; each is an independent audio track that can be mixed and adjusted separately.

| # | Layer | Peak level | Purpose | Catalog categories |
|---|---|---|---|---|
| 1 | **Voice** | −6 to −3 dBFS | Primary narration — always dominant | — |
| 2 | **Music** | −20 to −25 dB under voice | Background bed, ducked under speech, back-timed | User-provided MP3 |
| 3 | **Transitions** | −18 to −24 dBFS | Riser peaking on a cut, hit on the cut, reverse cymbal | `riser`, `cymbal_reverse`, `impact` |
| 4 | **Clicks** | −25 dBFS | Quiet click as each word/caption lands | `click` |
| 5 | **Pops & tiles** | −30 dBFS | Soft pop when new element appears, ticks for list items | `pop`, `tick`, `ding` |
| 6 | **Movement** | −28 dBFS | Whooshes for things that move (zoom, slide, layout change) | `whoosh` |
| 7 | **Texture** | −30 to −36 dBFS | Glitch stingers, typing sounds, ambient texture | `glitch`, `typing` |

## SFX auto-placement

The pipeline reads `sounds/catalog.json` to auto-place sounds on events. The catalog defines:

- **trigger_map**: which sounds play on which events
- **placement_rules**: no-repeat window, max simultaneous, priority order

### How the auto-placer works

1. **Build the event timeline** from the transcript and edit plan:
   - `caption_word_appear` — each caption group's start time
   - `graphic_appear` — each graphic overlay's start time
   - `layout_transition` — each layout change (zoom, slide, split-screen switch)
   - `before_section_change` — 2 seconds before each section boundary
   - `keyword_emphasis` — the most important word of each section
   - `list_item_appear` — bullet points, table rows, checklist items
   - `text_typing_animation` — text that types on letter by letter
   - `achievement_moment` — positive reveals (price drops, feature launches)
   - `major_transition` — big section shifts (intro→body, body→CTA)
   - `tech_moment` — code, data, digital UI references

2. **Assign sounds** using the trigger_map. For each event:
   - Pick a sound from the trigger's sound list
   - Rotate variants (never same file twice in a row)
   - Check the no-repeat window (2 seconds minimum between same file)
   - Check priority: if two events land on the same frame, keep the higher-priority one
   - Cap simultaneous SFX at 2

3. **Write `sfx-plan.json`** with each cue:
   ```json
   [
     {"time": 0.5, "sound": "impact_01", "level_db": -18, "trigger": "keyword_emphasis", "word": "$0.06"},
     {"time": 1.2, "sound": "click_01", "level_db": -25, "trigger": "caption_word_appear", "word": "tested"},
     {"time": 3.0, "sound": "pop_01", "level_db": -30, "trigger": "graphic_appear", "graphic": "price_tag"}
   ]
   ```

4. **Review before mixing.** The user (or the reviewing Claude session) checks the plan. No mixing happens until the plan is approved or auto-approved.

5. **Mix** using the AudioMixer module, which reads sfx-plan.json and places each sound at its timestamp with its level.

### Frequency targets by mode

| Mode | SFX events per second | Music presence |
|---|---|---|
| AI generated | 0.5–0.7 (one every 1.5–2s) | Strong (−18 to −20 dB under voice) |
| Recorded | 0.2–0.3 (one every 3–5s) | Moderate (−22 to −25 dB under voice) |
| Motion graphics | 0.5–1.0 (one every 1–2s) | Strong (−18 to −20 dB under voice) |

## Rules

- **Zero dead air:** music runs continuously throughout the entire video. No silence gaps longer than 0.5 s. Music fills every gap between speech segments. The only exception is a deliberate dramatic pause of exactly one beat.
- **No whooshes on a hard cut** between two shots. Nothing moves on a cut, so a whoosh sounds wrong. Whooshes are only for real movement (a graphic sliding, a zoom).
- **No repeats within 2 seconds:** never play the same sound file twice within 2 s. Rotate through variants.
- **Vary the risers:** a different riser for each section change. The same riser every time is the first thing people notice.
- **Alignment:** line each sound's loudest moment up with the event (a riser's peak on the cut, a click on the word's first frame).
- **Shared moments:** don't stack more than 2 sounds on the same frame. If a cut already has a hit, skip the click. Priority order: impact > riser > cymbal > whoosh > ding > pop > glitch > click > tick > typing.
- **Music ducking:** auto-duck music under voice. When voice is present, music drops to −25 to −30 dB. When voice pauses, music returns to −18 to −20 dB over ~0.3 s.
- **SFX ducking under voice:** reduce SFX by −6 dB when they overlap with active speech. The voice must always be clearly dominant.
- **Event log:** keep `sfx-plan.json` as the record of every sound placed (file, time, level, trigger, word/graphic). It's how you answer "what's that sound at 0:07?".

## AI mode sound rules

AI-generated speech (from TTS, ElevenLabs, or avatar tools) tends to sound flat and mechanical compared to natural speech. Sound design compensates:

- **Heavier music presence.** Raise the music bed by 2–3 dB compared to recorded mode. The music carries more emotional weight when the voice lacks natural inflection.
- **More frequent SFX events.** Place a sound event (click, pop, movement) on average every 1.5–2 s instead of the standard 2–3 s. This maintains energy the voice alone can't carry.
- **Micro-pause injection.** If the AI speech has no natural pauses, insert silent gaps of 0.1–0.3 s at sentence boundaries before mixing. This gives the audio room to breathe and sound human.
- **Voice processing.** AI/TTS voice may need:
  - Gentle EQ warmth: +2 dB at 200–400 Hz to add body
  - De-essing: reduce harsh sibilance common in TTS
  - Light compression: 2:1 ratio to even out the dynamics
  - Room reverb: a very subtle room reverb (0.3–0.5 s, −20 dB wet) to remove the "recording booth" sterility
- **Stronger transitions.** Use slightly louder hits and risers (bump by +2 dB) at section changes — the energy peaks need to be more pronounced when the voice doesn't naturally escalate.

## Placing sounds with FFmpeg (rendering route)

Mix with `adelay` (start time in ms) and `volume`, then `amix=normalize=0`:
```
ffmpeg -i voice.wav -i click.wav -i riser.wav -filter_complex "[1:a]adelay=1450|1450,volume=-25dB[c];[2:a]adelay=2380|2380,volume=-20dB[r];[0:a][c][r]amix=inputs=3:normalize=0,alimiter=limit=0.95" mix.wav
```
For many sounds (20+), a short Python script that sums the samples via numpy is easier and more precise than a giant FFmpeg filter graph.

Normalise the final mix to −14 LUFS:
```
ffmpeg -i mix.wav -af loudnorm=I=-14:TP=-1:LRA=11 mix-14.wav
```

## Generating new SFX on demand

When the catalog lacks a sound the edit needs, generate it via ElevenLabs:

```python
# Via ElevenLabs API (in Claude Code)
# Use the creative_generate_in_flow tool with node_type="sfx", model_id="eleven_text_to_sound_v3"
# Or via the ElevenLabs Python SDK:
from elevenlabs import ElevenLabs
client = ElevenLabs(api_key="...")
audio = client.text_to_sound_effects.convert(
    text="short cinematic bass drop impact",
    duration_seconds=1.0
)
with open("sounds/new_impact.mp3", "wb") as f:
    for chunk in audio:
        f.write(chunk)
```

After generating, add an entry to `catalog.json` with tags and trigger info so future edits can reuse it.
