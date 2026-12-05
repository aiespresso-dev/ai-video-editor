# Hook formulas

The first 3–5 seconds decide whether a viewer stays. Every edit must open with one of these proven formulas.

## General timing rules

| Beat | What happens | Layer |
|------|-------------|-------|
| 0–1 s | **Visual hook** — unexpected setting, bold text, motion, or a striking frame | Visual |
| 0–2 s | **Audio hook** — voice starts immediately, music kicks in with energy | Audio |
| 0–3 s | **Topic clear** — viewer knows what this video is about | Text / voice |
| 0–5 s | **Value proposition** — viewer knows why they should keep watching | All layers |

**Every hook must include a concrete visual (product doing the action, demo, or object) within 3 seconds.** Text alone does not count. This applies to every formula below.

Never fade in. Never start with silence. Never start with "Hey guys". The first frame must already be interesting.

---

## Formula 1: Curiosity → Context → Proof → Value ⭐ (strongest)

The most reliable hook for any content type. Each second builds on the last.

| Second | Visual | Audio | Text |
|--------|--------|-------|------|
| 0 | Unexpected or striking visual (outdoor setting, bold colour, unusual framing) | Voice starts mid-sentence, music bed hits | None yet — visual does the work |
| 1 | Topic icon or logo animates in beside the speaker/scene | Voice continues, establishing topic | Optional: topic keyword appears |
| 2–3 | Cut to proof: a demo, a result, a timeline, the finished product playing | Music builds slightly | Small label: what the proof shows |
| 4–5 | Value proposition in large text overlay ("$0", "in 60 seconds", "no code") | Voice states the benefit | Bold value text, accent colour |

**Best for:** Tutorials, tool reviews, "how I did X" content.
**Works with:** All modes (AI, recorded, motion graphics).
**Example:** Outdoor park shot + Claude icon scaling in → cut to editing timeline mockup → "$0.00" in bold white text.

**FFmpeg notes:**
- Opening shot: `scale=iw*1.2:ih*1.2` with slow zoom out to 100% over 1.5 s using `zoompan`.
- Icon overlay: position with `overlay=x:y:enable='between(t,0.5,4)'`, animate scale with `scale` filter keyframed.
- Bold text: render with Pillow as PNG, overlay with `enable` timing.

---

## Formula 2: List Reveal

Show the complete value proposition from frame 1. No buildup — the overview IS the hook.

| Second | Visual | Audio | Text |
|--------|--------|-------|------|
| 0 | Title + all list items visible at once on a clean background | Music starts, upbeat | Full title + numbered items |
| 1–2 | Mascot/character animates, items have subtle entrance animation | Voice begins reading the list | Items may highlight one by one |
| 3–5 | Transition to first item deep-dive (zoom or focus pull) | Voice starts explaining item 1 | Item 1 headline enlarges |

**Best for:** Listicles, "top N" content, tool roundups, tip compilations.
**Works with:** Motion graphics (ideal), AI mode, recorded mode (with split screen).
**Example:** "Top 3 skills to create videos with Claude" — all 3 skill names visible from frame 1 as pill-shaped cards.

**FFmpeg notes:**
- Static background: single image or colour overlay.
- Element reveal: render each pill/card as a separate overlay with staggered `enable` start times (0.2 s apart).
- Zoom into item: `zoompan=z='if(between(in,90,120),1.0+(in-90)*0.005,1)':x='iw/2-(iw/zoom/2)':y='ih*0.3-(ih/zoom*0.3)'`.

---

## Formula 3: Direct Address + Promise

Speaker talks directly to camera with a clear outcome stated in text.

| Second | Visual | Audio | Text |
|--------|--------|-------|------|
| 0 | Speaker face, close-up, eye contact, animated banner drops in from top | Voice: imperative opening ("Edit your reels with…") | Banner: "Edit your reels with Claude 🌟" |
| 1–2 | Optional: small portfolio cards animate in at bottom (previous work) | Voice continues the promise | Speech caption appears word by word |
| 3–5 | Cut to split-screen (graphics top, face bottom) for step 1 | Music transitions in under voice | Step 1 title appears in graphics area |

**Best for:** Tutorials, how-to content, educational reels.
**Works with:** Recorded mode (ideal), AI mode (avatar speaks to camera), motion graphics (animated character replaces face).
**Example:** Creator speaks with "Edit your reels with Claude" banner, then 3 mini phone mockups slide in showing previous reels.

**FFmpeg notes:**
- Banner: render as PNG with rounded rectangle background, overlay at top with `overlay=x=(W-w)/2:y=80:enable='gte(t,0)'`.
- Portfolio cards: 3 small images, overlay at bottom with staggered entry using `enable='gte(t,1.5)'`, `enable='gte(t,1.8)'`, `enable='gte(t,2.1)'`.
- Split transition: at the cut point, use `crop` to show top 55% graphics + bottom 45% face with `vstack`.

---

## Formula 4: Problem → Solution Tease

State the pain, then hint at the fix. Creates tension that the video resolves.

| Second | Visual | Audio | Text |
|--------|--------|-------|------|
| 0 | Dark or desaturated visual, frustrated expression or "wrong" example | Voice: "Editing takes hours…" or "Every time I try to…" | Problem statement in text (optional) |
| 1–2 | Visual brightens, colour returns, positive shift | Voice: "…unless you know this" / "…until I found this" | Pivot word highlighted ("unless", "until") |
| 3–5 | Cut to the solution in action — the tool, the result, the method | Music kicks in with energy | Solution name or method in bold |

**Best for:** Sales, product demos, transformation content, before/after.
**Works with:** All modes. AI mode: use two different renders (desaturated "before" vs colourful "after"). Motion graphics: animate problem icons → solution icons.
**Example:** Blurry, shaky "amateur" clip plays → flash → polished, captioned, sound-designed version plays.

**FFmpeg notes:**
- Desaturate the problem segment: `eq=saturation=0.3:brightness=-0.1`.
- Colour return: keyframe saturation from 0.3 to 1.0 over 0.5 s.
- Flash transition between problem and solution: 2-frame white overlay with `fade`.

---

## Formula 5: Result First

Show the finished product immediately. Strongest proof-based hook.

| Second | Visual | Audio | Text |
|--------|--------|-------|------|
| 0 | The polished final video plays (or a stunning result image) | Music from the final video, or a punchy beat drop | None — let the result speak |
| 2–3 | Freeze or slow-mo on the best frame, slight zoom out | Voice: "Here's how I made this" / "Want this for your brand?" | "Here's how" text overlay |
| 3–5 | Cut to the tutorial/process beginning | Voice starts the walkthrough | Step 1 or method name |

**Best for:** Portfolio showcases, "how I made this" tutorials, transformation content.
**Works with:** All modes. AI mode: show the final edited AI video first, then walk through the editing process. Motion graphics: show the finished animation, then the design process.
**Example:** A polished 5-second clip of the edited reel plays → freeze → "Made with Claude Code" text → tutorial begins.

**FFmpeg notes:**
- Play the result: trim the best 2–3 s from the final rendered version.
- Freeze frame: extract frame at the peak moment, hold for 1 s with `loop=30:1:0`.
- Slow zoom out: `zoompan=z='1.15-0.05*on/30':d=30`.

---

## Formula 6: Self-Proof

The video itself demonstrates the claim: the viewer is already watching the evidence.

| Second | Visual | Audio | Text |
|--------|--------|-------|------|
| 0 | The effect or result being claimed, running on this video | Voice: "This video was edited entirely by AI." | The claim, one accent keyword |
| 1–3 | Each thing named happens as it is said (captions, motion graphics, cards flying) | Voice names them one by one | Short labels or captions |
| 3–5 | Show how: the raw timeline or the tool at work | Voice opens the explanation | Method or tool name |

**Best for:** Editing, AI and design tools, any skill the video can show on itself.
**Rule:** only claim what this video really does.

---

## Formula 7: Downloadable Object

Name a concrete thing the viewer can get.

| Second | Visual | Audio | Text |
|--------|--------|-------|------|
| 0 | The claim or promise in large type, with the speaker or product | Voice names the object ("download my … ") | Object name |
| 1–3 | The object appears and opens (a file downloads, its folder opens) | Voice states what it gets the viewer | File name |
| 3–5 | What is inside starts working | Voice opens the curiosity gap | Result |

**Best for:** Templates, skills, prompt packs, courses, lead magnets.
**Rule:** the object must exist and be obtainable. No invented guarantees or scarcity.

---

## Choosing a formula

| Content type | First choice | Backup |
|-------------|-------------|--------|
| Video / AI tool demo | Self-Proof | Result First |
| Template / download / lead magnet | Downloadable Object | Direct Address + Promise |
| Tutorial / how-to | Direct Address + Promise | Curiosity → Context → Proof → Value |
| Listicle / tips | List Reveal | Curiosity → Context → Proof → Value |
| Tool review | Curiosity → Context → Proof → Value | Result First |
| Before/after / transformation | Problem → Solution Tease | Result First |
| Portfolio / showcase | Result First | Problem → Solution Tease |
| Sales / conversion | Problem → Solution Tease | Direct Address + Promise |
| AI avatar content | Curiosity → Context → Proof → Value | List Reveal (avoids early face exposure) |
| Motion graphics only | List Reveal | Curiosity → Context → Proof → Value |
