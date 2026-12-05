# Reel styles

Use whichever is closest to the user's reference reels, then adjust to match. If no references are provided, recommend a style based on the content type and editing mode.

---

**Captions in every style:** the default is `phrase_build` (`impact` optional), see `editing-rules.md`. Hide captions while a graphic headline shows the same words.

---

## 1. Full-screen talking head (simple, fast to make)

The speaker fills the frame. Minimal graphics, maximum personal connection.

### Layout
- Speaker fills the screen, cropped so the face sits in the upper third.
- Slow push-in (3–6% over the shot) keeps it alive. Alternate with pull-out for variety.
- No split screens, no sidebars.

### Captions
- 1–2 words at a time, in the middle just under the chin.
- Heavy sans-serif, white with subtle shadow, keyword in accent colour or italic serif.
- Eyes and caption text should be close together so the viewer doesn't scan far.

### Graphics
- Simple lower-third overlays: a checklist, an icon pair, a small stat.
- On dark rounded panels so they read over any background.
- Keep them rare — this style is about the person, not the graphics.

### Sound
- Light sound design. Clicks on captions, one riser per section break, music bed.
- Voice is dominant. SFX should be barely noticed.

### Common trap
The first version usually has too many flashes, zooms and layout changes. This style wins with calm, clean, readable editing.

### AI mode adaptations
- Captions become mandatory on face shots and larger, with an accent keyword.
- Add more frequent zoom punch-ins (+8–15%) to create visual changes without leaving the face.
- Increase caption animation speed — word-by-word pop is preferred.
- Consider adding a subtle branded border/frame to give the AI face context.
- SFX density increases to compensate for flat delivery.

### Recorded mode (default)
- Standard behaviour as described above.
- Captions optional, depending on reference.

### Best hook formulas
- Direct Address + Promise (ideal)
- Result First

---

## 2. Educational split screen

A graphic in the top half changes constantly, matched to the words. The speaker is in the bottom half. Information-dense and professional.

### Layout
- Hard 50/50 or 55/45 split (graphic area slightly larger).
- Brand accent (`colors.accent` in brand.json) for the divider line.
- Top half: beige/cream with subtle grid lines (notebook aesthetic), or dark background for tech content.
- Bottom half: speaker, cropped chest-up.

### Captions
- Small, in a black or branded-colour box sitting on the divider line between the halves.
- Or: white bold text with dark outline in the bottom half, just above the speaker's head.
- Keyword highlights in accent colour.

### Graphics (top half)
- Real-looking screens (app windows, chats, terminals, folder structures).
- Simple charts, single big words, numbered steps, icons.
- **Progressive reveal:** elements animate in as they're mentioned. Never show the full graphic before it's discussed.
- Flow diagrams with connecting lines that grow.
- Phone mockups for showing the final product.

### Big words
- Cut to full screen for the most important words: large, heavy type over the chest area.
- Use sparingly — 1–2 times per 60 s reel maximum.

### Sound
- Medium SFX density. Click on each new element in the top half. Pop on step number changes.
- Music bed slightly more present than style 1 — the split layout needs energy.

### AI mode adaptations
- This is the **recommended default for AI content tutorials**. The split screen naturally reduces face prominence.
- Top half provides constant visual changes that distract from the AI face in the bottom half.
- Caption placement on the divider line pulls the eye to the centre, away from both the AI face and its edges.
- Top half: new build every 1.5–2 s, full change every 3–5 s.
- Consider making the split 60/40 (larger graphic area) to further reduce face area.

### Recorded mode (default)
- Standard behaviour. The natural speaker makes the bottom half engaging on its own.
- 50/50 split is fine.

### Best hook formulas
- Direct Address + Promise (ideal — start full-frame, then split)
- Curiosity → Context → Proof → Value

---

## 3. Cinematic (black-and-white podcast look)

Dark, moody, text-heavy. Premium feel. Best for thought leadership, strong opinions, storytelling.

### Look
- Black and white, slightly dark, with a vignette and optional film grain (subtle, not the banned heavy grain).
- FFmpeg: `eq=saturation=0:brightness=-0.05, vignette=PI/5`.

### Text builds
- Small clean sans-serif for most words.
- Elegant italic serif for keywords (the word the speaker is emphasising).
- Heavy condensed capitals for the BIG words (the main takeaway, the punchline).
- Text inverts what's behind it: use `blend=difference` or draw text with difference compositing so white text flips dark over light areas.

### Words behind the person
- Big words sit behind the speaker's head.
- Cut the person out with rembg: `rembg p frames/ mattes/`.
- Layer: background → word → person cut-out.
- Use red or accent colour with a gentle flicker and grainy edge.

### Black cutaways
- On key words, cut to a black screen with a graphic on a tilted 3D plane.
- Examples: a timeline, waveforms, film strips, caption text. Add shallow depth of field (far parts soft).

### Sound
- Dramatic. Risers before every section change. Impact hits on big words.
- Music: atmospheric, back-timed so the track's ending lands with the video's ending.
- Film-burn crackle as texture.

### AI mode adaptations
- This style works well with AI footage because the B&W treatment and heavy text overlays mask AI artifacts effectively.
- The "words behind the person" effect requires rembg, which works on AI-generated figures.
- Increase text density — more words on screen, more frequently. The text becomes the primary visual, with the AI face as atmosphere.
- The desaturation hides colour inconsistencies between AI-generated segments.
- Vignette further reduces visibility of edge artifacts (hair, shoulders).

### Recorded mode (default)
- Standard behaviour. The raw, authentic look of B&W + the speaker's natural delivery creates intimacy.

### Best hook formulas
- Problem → Solution Tease (ideal — dark opening matches the mood)
- Result First

---

## 4. Motion Graphics Explainer (100% AI-friendly, no camera needed)

No face footage at all. Everything is animated graphics, text, and icons. Ideal for AI mode when you want to skip the avatar entirely, or when the content is better served by visuals than a talking head.

Based on the analysed "learnwithmeai" style.

### Background
- Clean off-white (light styles) with a subtle dot grid pattern (dots at ~40 px spacing, slightly darker than the background, 2 px), or the brand background (`colors.background` in brand.json).
- Consistent throughout. Never changes between sections — the background is the brand.
- Alternative for tech content: the brand dark background (`colors.background`) with a subtle gradient at the bottom, using `colors.cards` for surfaces.

### Typography
- **Headlines:** mix of serif (for brand name, keywords) and bold sans-serif (for content text).
- **Brand word** (e.g. "Claude") always in accent-colour italic serif.
- **Content text:** bold sans-serif, black, large.
- **Key terms:** bold weight increase or accent colour.
- Size hierarchy: headline ~60pt → subhead ~40pt → body ~28pt → label ~20pt (relative to 1080 px width).

### Accent colour
- One dominant colour used consistently: the brand accent (`colors.accent` in brand.json).
- Used for: step numbers, keyword highlights, CTA buttons, decorative corner splashes, divider lines.
- Secondary: colour-coded numbered badges (blue #1, orange #2, purple #3).

### Elements
- **Pill-shaped cards** with subtle shadow and rounded corners for list items and labels.
- **Numbered circle badges** for ordered lists.
- **Screenshots** as floating cards with rounded corners and subtle shadow.
- **Icons** at appropriate scale (app icons, platform logos, tool icons).
- **Decorative:** corner brush-stroke splashes in accent colour.

### Mascot / character (optional)
- A persistent animated character in the bottom-left or bottom-centre.
- Changes expression with the content: neutral → alert → happy → celebrating.
- Provides emotional anchoring that a faceless video otherwise lacks.
- Can be as simple as a simple geometric character (cube, circle with face).

### Animation
- **Progressive element reveals** — items appear one by one, NOT all at once.
- **Pop-in with ease-out** for cards and badges.
- **Stagger timing:** 0.3–0.5 s between each element in a group.
- **Pattern breaks:** dense frame (all items visible) → sparse frame (single bold statement) → build again.
- **No hard cuts for section changes** — instead, elements fade/slide out and new elements fade/slide in. The background stays constant.

### Structure template
1. **Title card** (0–3 s): headline + all list items visible (the hook).
2. **Emphasis statement** (3–6 s): clear to sparse — one bold line + mascot.
3. **Supporting info** (6–10 s): pills/badges animate in (Free, Open source, etc.).
4. **Item deep-dives** (10–30 s): one section per item. Headline + screenshot + details.
5. **Summary card** (30–35 s): all items as bordered cards side by side.
6. **CTA** (35–39 s): "Comment [WORD]" with letter tiles + links card.

### Sound
- Music-driven pacing. Music is the backbone — voice rides on top.
- Pop/click on every element appearance.
- Whoosh allowed on slide transitions (elements are actually moving).
- No risers unless there's a dramatic reveal.

### AI mode adaptations
- This IS the AI mode default for content that doesn't need a face.
- Perfect for educational, listicle, tip-compilation, and tool-review content.
- Voice is TTS — treat the voice as a narration track, not a "person talking".
- If a face is needed, use a small PiP circle in a corner (reduces artifact visibility to minimum).

### Recorded mode
- Not the natural choice for recorded content (you have a real person — show them).
- Can work if the recorded audio is narration-only (no on-camera appearance).

### Best hook formulas
- List Reveal (ideal — this style was built around it)
- Curiosity → Context → Proof → Value

---

## Choosing a style

| Situation | Recommended style |
|-----------|------------------|
| AI footage, tutorial content | 2. Educational split screen |
| AI footage, no face desired | 4. Motion graphics explainer |
| AI footage, storytelling/opinion | 3. Cinematic B&W |
| Recorded, casual/personal | 1. Full-screen talking head |
| Recorded, educational | 2. Educational split screen |
| Recorded, thought leadership | 3. Cinematic B&W |
| No footage, explainer content | 4. Motion graphics explainer |
| User provided references | Closest matching style, adapted to reference |

For any style, brand.json (colours, fonts, logo paths) overrides the defaults.
