# AI-generated footage: editing rules

This file governs the `ai_generated` editing mode. Read it whenever the video being edited is in AI mode (see SKILL.md section 1: the brand mode in `brand.json`, or the per-video choice when the mode is `both`). Every rule below, including the face-time limit and mandatory captions, graphics and music, applies to AI mode only and never to a recorded video.

In AI mode the voice is ElevenLabs (`ai_mode.voice_id` in brand.json, via the ElevenLabs connector) and the avatar is HeyGen (`ai_mode.heygen_avatar_id`, output format `ai_mode.avatar_output`). Captions are built from the script, with the transcript supplying word timings.

## Supported input sources

**IMPORTANT:** There are TWO different categories of AI video tools. Do NOT confuse them:
- **Image-to-talking-head** (take a STATIC IMAGE + audio → generate a full talking video): Grok Imagine, HeyGen, Wan 2.2, Hallo2, daVinci MagiHuman
- **Lip-sync** (take an EXISTING VIDEO + audio → re-sync the lips): LatentSync, Wav2Lip. These require a person ALREADY MOVING in the video.

Feeding a looped static image to a lip-sync tool produces a frozen body with a warping mouth — unusable.

### Image-to-talking-head tools (for generating avatar footage)

| Tool | Quality notes | Recommended? |
|------|-------------|-------------|
| **Grok Imagine** | 15s segments, good quality, no custom voice upload. $30/month. | ✅ Current choice — stitch segments in CapCut |
| **HeyGen** | Polished photo avatars and digital twins via the HeyGen MCP connector. MP4 with its own background for full screen, transparent WebM for split screen (see "HeyGen workflow"). | ✅ Best quality-to-cost ratio |
| **Wan 2.2 Speech-to-Video** | API via Muapi, $0.20/clip. Good for automation. | ✅ API-first workflow |
| **daVinci MagiHuman** | Upcoming API option. Watch for availability. | ⏳ Future |
| **Hallo2** | Open source, best quality among free options. Requires GPU. | ⚠️ Complex local setup |
| D-ID | Static-image-to-video, less natural motion | ⚠️ Short clips only |
| Synthesia | Corporate style, limited customisation | ⚠️ Specific use cases |

### Lip-sync tools (for re-dubbing existing videos ONLY)

| Tool | Quality notes | Use case |
|------|-------------|----------|
| **LatentSync** (ByteDance) | Sharpest mouth detail, Apache 2.0 | Re-dub a video that already has natural body movement |
| Wav2Lip | Best sync accuracy but blurry mouth | Re-dub when visual quality is less critical |

⚠️ **Never use lip-sync tools to generate footage from a static image. They are for re-dubbing only.**

## Key challenges with AI footage

### Visual artifacts
1. **Lip-sync drift** — mouth movement falls behind or ahead of audio, especially during fast speech or consonant clusters. Worse at extreme side angles.
2. **Uncanny hand/finger motion** — AI-generated hands often have extra fingers, unnatural bending, or jittery motion. Keep hands off-screen or covered when possible.
3. **Face morphing** — the face subtly warps between frames, especially around the jaw and cheeks. Visible when the viewer stares at the face for more than 3–4 seconds.
4. **Inconsistent lighting** — different generated segments may have slightly different lighting temperatures or shadow angles, even with the same source image.
5. **Resolution artifacts** — edges around hair and shoulders may show haloing or softness where the AI blended the generated face onto the body.

### Audio/delivery issues
6. **Flat delivery** — AI voices (TTS) lack the micro-variations in pitch, pace and emphasis that make speech feel alive. Even high-quality TTS sounds "read" rather than "spoken".
7. **Too-smooth cadence** — natural speech has hesitations, breath sounds, pace changes. AI speech is metronomically even, which feels robotic.
8. **Missing breath sounds** — TTS doesn't breathe. The absence of inhales between sentences is subconsciously unsettling.

## Masking strategies

These are listed in order of impact. Apply all of them.

### 1. Aggressive caption coverage (MANDATORY)

Captions are mandatory on face shots; on graphic scenes, the headline is the caption. On face shots they are the primary tool for directing the viewer's gaze away from the face.

- **Size:** 20–30% larger than recorded-mode defaults. Fill ~45% of frame width.
- **Style:** `phrase_build` by default (`impact` optional), see `references/editing-rules.md`.
- **Position:** follows the layout. On a full-frame face, just below the chin or on the chest pulls the eye down from the mouth.
- **Animation:** word-by-word build with an accent keyword. The motion of appearing text is itself an attention magnet.
- **Coverage:** every spoken phrase is readable on screen. Face shots always carry captions.
- **No duplicates:** hide captions while a graphic headline shows the same words. The headline counts as the caption for sound-off viewing.
- **Keyword accent:** one keyword per phrase in the brand accent (gradient or italic). This creates a secondary visual rhythm that competes with (and wins over) scrutiny of the face.

### 2. Short shot length

Never hold on the AI face for more than 3–4 seconds without a visual change.

- Face shots: 1–3 seconds. Graphic scenes: full scene change every 3–5 seconds, with a new build every 1.5–2 seconds (`references/pacing.md`).
- If the face must stay on screen longer, add an overlay (graphic, caption highlight, icon) that changes every 1–2 seconds.
- Use zoom punch-ins (+8–15%) on alternate cuts to create visual variety even with the same face footage.

### 3. Strategic cutaways

Cut away from the face entirely during the worst moments.

- **When to cut away:** during fast speech with heavy consonants (worst lip-sync), when hands are visible and moving, during sentence transitions (the moment between sentences is when face morphing is most visible).
- **What to cut to:** full-screen text cards, graphics illustrating the point, split-screen with graphic on top, B-roll, screenshots, diagrams.
- **Timing rule:** what is on screen must still match what is being said. A cutaway to a graphic must illustrate the current sentence.

### 4. Layout variety

Rotate through layouts to minimise sustained face viewing:

```
face close-up (2 s) → face + side graphic (3 s) → full-screen graphic (2 s) →
split-screen face/graphic (4 s) → text card (2 s) → back to face close-up
```

Plan the layout sequence during the edit, not randomly. Each layout change should coincide with a content boundary (new sentence, new idea, new section).

### 5. Sound compensation

AI delivery is flat. Sound design must supply the energy the voice lacks.

- **Music presence:** stronger than in recorded mode. Music bed at −18 to −20 dB under voice (vs −22 to −25 for recorded). The music carries emotional texture.
- **SFX frequency:** one sound event every 2–3 seconds (vs every 3–5 for recorded). Clicks on captions, pops on graphic reveals, subtle whooshes on layout changes.
- **Impact hits:** place a low-frequency impact hit on the most important word of each section. This creates emphasis the AI voice doesn't provide.
- **Risers:** use risers before section transitions. The riser builds anticipation that the flat voice doesn't.

### 6. Micro-pause injection

AI speech has no natural pauses. Add them in post.

- Insert 0.15–0.25 seconds of silence at sentence boundaries.
- Insert 0.08–0.12 seconds at clause boundaries (after commas, before "but"/"and"/"so").
- These pauses must have music behind them (not true silence). Use the music bed level.
- The pauses create a natural speech rhythm that makes the AI voice sound more human.

### 7. Split-screen as default layout

For tutorial/educational AI content, default to split-screen (top 55% graphics, bottom 45% face) instead of full-frame face.

- Reduces the face area by more than half.
- Gives the viewer a "valid" place to look (the graphic) instead of scrutinising the face.
- The graphics area provides constant visual changes even when the face footage is continuous.

## Quality evaluation

Replace the retake-detection step (section 4 of the main skill) with this:

### Step 1: Segment the footage

Break the AI footage into segments at sentence boundaries (using the transcript timestamps).

### Step 2: Evaluate each segment

For each segment, assess:
- **Lip sync:** does the mouth visually match the audio? Flag segments where the mouth is visibly out of sync.
- **Face stability:** does the face morph or jitter? Look at the jaw, cheeks, and hairline.
- **Hand visibility:** are hands visible and moving? Flag if so.
- **Lighting consistency:** does the lighting match adjacent segments?

### Step 3: Rate and plan

| Rating | Meaning | Editing action |
|--------|---------|----------------|
| **Clean** | No visible artifacts | Use freely, can show face for full 3–4 s |
| **Usable** | Minor artifacts, not obvious at speed | Cover with captions and overlay graphic |
| **Cut** | Visible artifacts that distract | Replace entirely with graphics, text card, or B-roll |

Plan the edit so that "cut" segments are never shown as bare face. "Usable" segments get heavy caption + overlay treatment. "Clean" segments can carry the face shots.

## HeyGen workflow: two background options

Decide per segment before generating and show it in the storyboard (SKILL.md, "HeyGen avatar: background choice").

- **A, original background** (full-screen talking head): `python scripts/avatar_layer.py request --layout full ...`. Ordinary MP4; neither `removeBackground` nor `background` is sent. Use it like any footage. No alpha check.
- **B, transparent** (top-40 % band over motion graphics): WebM with an alpha channel, which can sit on the brand background, over a Remotion scene or over footage. The rest of this section is about B.

If a brief asks for transparent or a flat colour on a full-screen segment, stop and ask the user before generating (SKILL.md, STOP rule).

### Generate (HeyGen MCP `create_video_from_avatar`)

Get the arguments from the skill, do not write them by hand:

```bash
python scripts/avatar_layer.py request --layout split --audio-asset-id <uploaded VO asset> --title "<project> <segment>"
```

The avatar defaults to `ai_mode.heygen_avatar_id` in brand.json (pass `--avatar-id <look id>` only to override), and the output defaults to `ai_mode.avatar_output`. With the default `webm_transparent` it prints the request with `"outputFormat": "webm"`. Rules that come with it:

- **Do not send `background` or `removeBackground`.** With `webm`, HeyGen removes the background itself and rejects the request if `background` is present.
- The avatar must support matting. Photo avatars do; a digital twin must have been trained with matting enabled.
- One request per segment. Never resubmit to check progress — poll `get_video`. Save `video_id`s to `heygen_state.json` in the project's work folder.
- Download the result as `<name>.webm` into `Edit/avatar/` (generic composer run) or the build driver's work folder.

If HeyGen refuses `webm` for an avatar, fall back in this order (tell the user which one was used):
1. `python scripts/avatar_layer.py request --layout split ... --opaque` — MP4 with `removeBackground: true` on the flat brand background colour (this is the `mp4_color` output). Works on that colour only, not over motion graphics.
2. HeyGen `create_background_removal` on a finished MP4 with `layers: ["foreground"]` — returns a transparent foreground. Charged per minute.

### Verify before building

```bash
python scripts/avatar_layer.py check "Edit/avatar/avatar_seg1.webm"
```

Fails if there is no alpha channel, or the alpha is present but nothing is transparent. Also look at a contact sheet over a bright colour (`flatten --bg` with a loud colour such as magenta): matting can let pieces of the source photo flash back in for a frame or two; those frames must be held or cut.

### Composite

FFmpeg's default VP9 decoder **drops the alpha without any warning** (the avatar appears on black). The alpha only survives with `-c:v libvpx-vp9` placed before `-i`. Never type that by hand:

- **Generic run:** `composer.py` uses the clips in `Edit/avatar/` when `Raw/footage/` has none, detects a transparent clip and lays the cut over `--avatar-bg` (default: the brand background from brand.json; also accepts an image or a video such as a rendered Remotion scene, which is looped).
- **Build drivers (custom layouts):** build every avatar input with `avatar_layer.input_args(path)` and overlay it on the scene. It returns plain `-i` for ordinary footage, so use it for all inputs.

```python
from avatar_layer import input_args
cmd = ["ffmpeg", "-i", "my-video.mp4", *input_args("avatar_seg2.webm"), "-filter_complex",
       "[1:v]crop=1080:760:0:430[band];[0:v][band]overlay=0:0:format=auto[v]", "-map", "[v]", ...]
```

- **Flat file for another tool:** `python scripts/avatar_layer.py flatten avatar.webm out.mp4 --bg <brand background colour>` (or `--bg scene.mp4`).

Avatar-over-motion-graphics layout (9:16): Remotion panel full frame, avatar band on the top 40 % with no backing plate — the scene shows through around the presenter. Keep the scene calm and dark behind the head and shoulders; put the moving elements below the band.

## Grok Imagine workflow

Grok Imagine generates 15-second image-to-video clips. For longer videos, generate multiple segments and stitch them.

### Input preparation
1. **Source image:** high-resolution (1024×1024 minimum), front-facing or slight angle, neutral expression, good lighting.
2. **Audio:** generate with ElevenLabs (the brand voice, `ai_mode.voice_id` in brand.json) or edge-tts. Keep each segment's script to ~37-40 words for 15 seconds.
3. **Generation:** upload image to Grok, provide segment prompt. Generate one 15s clip per script segment.
4. **Stitching:** join segments in CapCut or FFmpeg. The stitched result becomes the input for this editing skill.

### Known limitations
- No custom voice upload — must use Grok's voices or add your own audio in post.
- 15-second maximum per clip — plan script segments accordingly (~37-40 words per segment).
- Quality varies between generations — regenerate if body movement looks unnatural.

## LatentSync workflow (lip-sync/re-dubbing ONLY)

⚠️ **LatentSync is NOT for generating footage from a static image.** It is for re-syncing lips on an EXISTING video where the person is already moving naturally.

### Valid use case
- You have a video of someone speaking Language A, and you want to re-dub it in Language B with matched lip movements.
- You have a video and want to replace the audio while keeping the lip sync matched.

### Invalid use case (DO NOT DO THIS)
- Feeding a looped static image as "base video" → produces frozen body with warping mouth only. Unusable.

### If using for re-dubbing
1. Source video must have natural body movement and head motion.
2. Audio: 16kHz or 22kHz WAV, clean, no background noise.
3. Output is typically 25 fps — normalize to 30 fps for editing.

## Transcription fallback

When faster-whisper is unavailable (cloud container, no GPU, blocked HuggingFace access), build the transcript manually:

1. Start from the **known script** (you wrote it or the user provided it).
2. Use **FFmpeg silence detection** to find speech boundaries:
   ```
   ffmpeg -i video.mp4 -af silencedetect=noise=-30dB:d=0.3 -f null - 2>&1 | grep silence
   ```
3. Map words to timestamps by distributing words proportionally across detected speech segments.
4. Save as JSON: `{"words": [{"w": "hello", "start": 1.23, "end": 1.51, "p": 0.98}, ...]}`
5. Pass to composer.py via `--transcript path/to/transcript.json`

This produces usable (not perfect) word-level timing. The caption renderer and cut engine work from these timestamps.
