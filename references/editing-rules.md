# Editing rules

These are the rules that apply to every short-form edit. Apply them before showing anything. Rules labelled "AI mode" apply only when the video is in AI mode (SKILL.md section 1); rules labelled "recorded mode" apply only to recorded videos. A recorded video never gets the AI-only rules (face-time limit, mandatory captions, mandatory graphics, mandatory music).

## Cuts

- **Frame grid:** every cut sits on the sequence frame grid (30 fps = 1/30 s steps). Round in the direction that keeps audio, never into a word.
- **Clip edges:** end a speech clip about 0.08–0.12 s after the last word's energy dies away. Start the next one about 0.06–0.08 s before the next word begins.
- **Pauses (recorded mode):** tighten every pause longer than about 0.45 s down to about 0.25 s, both inside clips and at joins. Short-form viewers leave during dead air.
- **Pauses (AI mode):** AI speech is often too fluid with no natural pauses. ADD micro-pauses of 0.1–0.3 s at sentence boundaries to create a natural speech rhythm. Never tighten AI pauses below 0.15 s.
- **Edge check:** measure the loudness of the first and last 60 ms of every speech clip. Louder than about −40 dBFS means a word is clipped, so widen the cut.
- **Verify:** stitch the cut audio and transcribe it again. Read it start to finish: every sentence complete, no doubled words, no stray "and"/"so" left over from a retake.
- **Jump cuts on the same shot:** they're fine for this format. Make them feel deliberate with a small punch-in (scale +8–15 %) on alternate cuts, or hide them under a flash at a section change. In AI mode, jump cuts also help mask subtle lip-sync drift between segments.

## What's on screen must match what's said

- **Timing:** time every graphic, label and highlight to the word it illustrates. If they say "take a screenshot", the screenshot happens on "screenshot", not a second before.
- **Wording:** labels use the speaker's own words. Never add text they don't say.
- **Clutter:** one idea on screen at a time. If a graphic is still up after the speaker has moved on, take it off.
- **Empty frames:** never show an empty frame while they're talking about something that could be shown.

## Captions

### Safe area (1080×1920)

| Zone | Reserved pixels | Why |
|---|---|---|
| Top | ~200 px | Account name, close button |
| Bottom | ~350 px | Description, action buttons |
| Right edge | ~140 px | Like, comment, share, save buttons |

All text and captions must stay inside the safe area.

### Recorded mode

- Captions come from the transcription.
- Follow the reference style. Common defaults: 1–3 words per caption, heavy sans-serif, white with a subtle shadow or small black box behind, keyword in a highlight colour or italic serif.
- Captions appear on the word, not before it.
- Never over the eyes or mouth. Under the chin works well for full-face shots.

### AI mode (mandatory captions)

- Captions come from the script (word timings from the transcript).
- Captions are **mandatory** in AI mode — they draw the viewer's eye away from the AI face and mask lip-sync imperfections.
- Use **larger** captions than recorded mode: fill ~45–50 % of frame width (vs ~35–40 % in recorded mode).
- Prefer **word-by-word pop animation** (each word scales from 0 to 100 % as it appears) to keep visual energy high.
- **Keyword colouring** is more important in AI mode — it creates additional visual interest that compensates for the AI avatar's limited expressiveness.
- Position captions in the lower third, overlapping the chin/chest area of the AI avatar — this strategically covers the region where lip-sync artifacts are most visible.

### Split-screen caption positioning

On a split-screen layout (graphics top, face bottom), place captions on or just below the divider line between the two halves. This keeps them visible without covering the face or the graphic.

## Effects

### Allowed

- **Opening:** start slightly zoomed in (about 120 %) under a white flash and ease out to 100 % over about 1–1.5 s.
- **Motion:** text and graphics fade and blur in on the spot. Moves start fast and settle slowly (ease-out).
- **Direction:** keep it consistent within a transition; don't zoom in and then straight back out.
- **Progressive reveal:** elements appear one by one, staggered 0.5–1 s apart. Never dump everything on screen at once. Each element pops, slides, or scales in individually. This is the core animation technique for motion-graphics-style reels.
- **Pattern breaks:** alternate dense frames (many elements) with sparse frames (one bold statement or just the face). Dense → sparse → dense rhythm maintains attention across the video.
- **Focus pull:** blur the background and sharpen it to reveal new content. Good for section transitions.

### Anti-patterns — NEVER use these

- ❌ **Flash transitions mid-shot.** Flashes only on transitions (a change of layout or screen), never in the middle of a continuous shot.
- ❌ **Random zoom effects.** Zooms must be motivated (emphasis, detail reveal, punch-in on a cut). Never decorative.
- ❌ **Film grain overlay.** Clashes with AI footage's processed look and adds no value to clean recorded footage.
- ❌ **Bouncing / jumping layouts.** Elements that bounce or shake break visual trust. Use smooth ease-out motion instead.
- ❌ **Dissolves between AI segments.** Cross-dissolves between two AI-generated clips reveal frame interpolation artifacts. Use hard cuts only between AI segments.
- ❌ **Stacking many effects.** One transition technique per cut. If a cut has a hit sound, skip the visual flash.

## Versions

- **Numbering:** every round of changes is a new version file (v1, v2, …). Never overwrite.
- **Changelog:** keep `Edit/CHANGELOG.md` with what changed in each version.
- **Scope:** change only what the notes ask. Mention anything else you noticed as a suggestion, without doing it.
