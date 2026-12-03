# Transitions

Transitions connect shots. In short-form video, the hard cut dominates — 90%+ of transitions should be hard cuts. Anything fancier must earn its place.

## Transition library

### Hard cut (default — 90%+ of transitions)

A straight splice. No effect. This is the right choice almost every time.

**FFmpeg:** direct concat or trim+join.
```
ffmpeg -i a.mp4 -i b.mp4 -filter_complex "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][a]" -map "[v]" -map "[a]" out.mp4
```

**When:** between speech segments, between shots of the same person, any cut that should feel invisible.

### Fade to black (section breaks only)

Both clips fade through black. Duration 0.3–0.5 s each direction.

**FFmpeg:**
```
# Fade out last 0.5s of clip A, fade in first 0.5s of clip B
ffmpeg -i a.mp4 -vf "fade=t=out:st=4.5:d=0.5" -af "afade=t=out:st=4.5:d=0.5" a_fade.mp4
ffmpeg -i b.mp4 -vf "fade=t=in:d=0.5" -af "afade=t=in:d=0.5" b_fade.mp4
```

**When:** major section changes in longer content. Never more than 1–2 per video. Never in a 60 s reel.

### Cross-dissolve (recorded mode only)

One shot blends into the next. Duration 0.3–0.5 s. Soft, editorial feel.

**FFmpeg (using xfade):**
```
ffmpeg -i a.mp4 -i b.mp4 -filter_complex "xfade=transition=fade:duration=0.5:offset=4.5" out.mp4
```

**When:** gentle topic transitions between different speakers or settings. **Never between AI-generated segments** — the dissolve reveals frame interpolation artifacts where the two AI faces blend.

### Zoom punch-in (jump-cut disguise and emphasis)

Scale up by 8–15% on the cut, creating a visual "punch" that makes a jump cut feel intentional.

**FFmpeg:**
```
# Clip B starts at 115% scale, centred on face
ffmpeg -i b.mp4 -vf "scale=1242:2208,crop=1080:1920:(1242-1080)/2:(2208-1920)/2" b_punched.mp4
```

Alternate between normal (100%) and punched (108–115%) on successive cuts of the same speaker.

**When:** jump cuts on a talking head. Gives visual variety without changing the shot. Works in both AI and recorded modes.

### Slide / push (between graphics panels)

The new shot pushes the old one off screen. Duration 0.2–0.4 s.

**FFmpeg (using xfade):**
```
ffmpeg -i a.mp4 -i b.mp4 -filter_complex "xfade=transition=slideleft:duration=0.3:offset=4.7" out.mp4
```

Available directions: `slideleft`, `slideright`, `slideup`, `slidedown`.

**When:** between graphics panels or info cards. Gives a "swiping through slides" feel. Works well in motion-graphics-only content.

### Focus pull (blur to sharp)

Background starts blurred, sharpens over 0.3–0.5 s as new content is revealed. Creates a "pulling into focus" effect.

**FFmpeg (keyframed blur):**
```
# Apply decreasing blur over first 0.5s
ffmpeg -i b.mp4 -vf "boxblur=enable='lt(t,0.5)':luma_radius='20-40*t':chroma_radius='20-40*t'" b_focus.mp4
```

Or use a Python script to render frame by frame with decreasing Gaussian blur via Pillow.

**When:** section transitions, revealing a new topic or visual. Good for transitions into graphics or screenshots. Works in all modes.

---

## Element animation techniques

For motion graphics and overlay elements (captions, graphics, icons), use these entry animations. All implemented via the HTML canvas `renderAt(t)` function or Pillow frame-by-frame rendering.

### Pop-in
Element scales from 0% to 100% with ease-out cubic over 0.3 s.
```javascript
const k = easeOutCubic((t - entryTime) / 0.3);
ctx.scale(k, k);
```
**Use for:** captions, icons, badges, small UI elements.

### Slide-in
Element translates from off-screen (left, right, bottom, or top) to final position with ease-out over 0.4 s.
```javascript
const k = easeOutCubic((t - entryTime) / 0.4);
const x = finalX + (1 - k) * offsetX;  // offsetX = -200 for slide from left
```
**Use for:** cards, panels, list items, comparison elements.

### Scale-up
Element scales from 80% to 100% with ease-out over 0.3 s. Subtler than pop-in.
```javascript
const k = easeOutCubic((t - entryTime) / 0.3);
const scale = 0.8 + 0.2 * k;
```
**Use for:** screenshots, images, any element that should feel like it's "settling into place".

### Fade + blur-in
Element fades from transparent to opaque AND goes from blurred to sharp simultaneously. The professional default.
```javascript
const k = easeOutCubic((t - entryTime) / 0.4);
ctx.globalAlpha = k;
ctx.filter = `blur(${(1 - k) * 12}px)`;
```
**Use for:** text labels, titles, any element that should feel smooth and premium. This is what the existing skill's graphics use.

### Progressive reveal
Multiple elements stagger in one by one, each 0.3–0.5 s after the previous.
```javascript
elements.forEach((el, i) => {
  const delay = i * 0.4;
  const k = easeOutCubic(Math.max(0, (t - entryTime - delay) / 0.3));
  // draw el at scale k
});
```
**Use for:** lists, step-by-step items, feature cards, any group of related items. The stagger creates rhythm.

### Ease function reference
```javascript
// Ease-out cubic: starts fast, settles slow. The standard.
const easeOutCubic = k => 1 - Math.pow(1 - Math.min(1, Math.max(0, k)), 3);

// Ease-in-out: smooth both ends. For movement, not entry.
const easeInOut = k => k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;

// Spring: slight overshoot then settle. For playful content.
const spring = k => 1 - Math.pow(Math.E, -6 * k) * Math.cos(8 * k);
```

---

## Pattern breaks

**What:** alternating dense frames (many elements, busy layout) with sparse frames (single text line, clean background, or empty space).

**Why:** the contrast itself grabs attention. A screen full of items followed by a single bold word on a clean background is more impactful than either alone.

**Rhythm:** dense (3–5 s) → sparse (1–2 s) → dense (3–5 s). The sparse frames are breathing room. Use them for key words, pivot moments, or transitions between ideas.

**Example from Video 1 analysis:** frame 1–3 shows full title + 3 list items + mascot (dense) → frame 4 shows only "And I'm **not kidding**" on white (sparse) → frame 6–9 builds up pills one by one (progressive density).

---

## Anti-patterns (NEVER use)

These are explicitly banned. They look amateurish in short-form content.

| Anti-pattern | Why it's bad |
|-------------|-------------|
| **Flash transitions mid-shot** | Jarring, interrupts the viewer's focus. Flashes belong only at section boundaries, and sparingly. |
| **Random zooms on talking head** | The zoom needs a reason (emphasis, new information). Random zooms feel like the editor was fidgeting. |
| **Film grain overlay** | Adds visual noise that fights with captions and graphics. On AI footage, it compounds existing artifacts. |
| **Bouncing / jumping layouts** | Elements that bounce into place feel childish. Use ease-out (fast start, slow settle) instead. |
| **Dissolves between AI segments** | The two AI faces blend during the dissolve, creating a horrifying morph. Use hard cuts only between AI clips. |
| **Whooshes on hard cuts** | Nothing moves during a cut, so a whoosh sound is a lie. Whooshes are only for real on-screen movement (a slide-in, a scroll). |
| **Stacking transitions** | A zoom + a dissolve + a sound hit on the same cut is clutter. One visual transition per cut, maximum. |
| **Constant motion** | If everything is always moving (floating, pulsing, rotating), nothing draws attention. Motion is for entry and emphasis, then things settle. |
