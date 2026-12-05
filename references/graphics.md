# Graphics

Claude writes every graphic as code. There is no AI image generation in this workflow unless the user has MotionVid or OpenArt access. Each graphic is built either with **Pillow** (default for captions and simple overlays) or as an **HTML canvas page** (for complex animated graphics).

## Default: Pillow-based caption and overlay rendering

For word-by-word captions, text overlays, and simple graphics, use Pillow directly. It's faster than the HTML canvas route and doesn't require Playwright.

```python
from PIL import Image, ImageDraw, ImageFont

# Create transparent overlay
overlay = Image.new('RGBA', (1080, 1920), (0, 0, 0, 0))
draw = ImageDraw.Draw(overlay)

# Load font (use brand font from Raw/brand/ or system font)
font = ImageFont.truetype("path/to/font.ttf", size=96)

# Draw caption with shadow
shadow_offset = 4
draw.text((540 + shadow_offset, 1400 + shadow_offset), "KEYWORD", font=font, fill=(0, 0, 0, 180), anchor="mm")
draw.text((540, 1400), "KEYWORD", font=font, fill=(255, 255, 255, 255), anchor="mm")

overlay.save("caption_frame.png")
```

For word-by-word animation, render each word state as a separate PNG and composite with FFmpeg using `overlay` with `enable='between(t,start,end)'`.

## Advanced: HTML canvas graphics

For complex animated graphics (data visualisations, app mockups, multi-element reveals), use the HTML canvas approach. Each graphic is an HTML page that draws onto a canvas for any time `t`. `scripts/render_html.py` renders it frame by frame with headless Chromium and encodes it with FFmpeg.

### Page template
```html
<!doctype html><html><body style="margin:0;background:transparent">
<canvas id="c" width="1080" height="1920"></canvas>
<script>
const c = document.getElementById('c'), ctx = c.getContext('2d');
window.TOTAL = 3.2;                           // seconds: exactly the length of its slot
window.ready = document.fonts.ready;          // wait for fonts / images before rendering
const ease = k => 1 - Math.pow(1 - Math.min(1, Math.max(0, k)), 3);
window.renderAt = (t) => {
  ctx.clearRect(0, 0, 1080, 1920);            // transparent background (BRAND = colors from brand.json)
  const k = ease((t - 0.2) / 0.4);            // appears at 0.2 s, on the word
  ctx.globalAlpha = k; ctx.filter = `blur(${(1 - k) * 12}px)`;
  ctx.fillStyle = BRAND.text; ctx.font = '700 96px -apple-system, "Segoe UI", Helvetica, Arial, sans-serif';
  ctx.textAlign = 'center'; ctx.fillText('Your label', 540, 1500);
  ctx.filter = 'none'; ctx.globalAlpha = 1;
};
</script></body></html>
```

**Render:**
- `python scripts/render_html.py graphic.html "Edit/work/03 - label.mov"` gives transparent ProRes 4444 for compositing.
- Use `.mp4` for an opaque preview. `--query` passes URL parameters for variants.

## Layout modes

Use these standard layouts. Each is a compositable arrangement of video and graphic layers.

### 1. Full-frame talking head
- Subject fills the entire 1080×1920 frame.
- Face sits in the upper 40 %, chest/shoulders in the lower portion.
- Slow push-in (3–6 % scale over the shot) keeps it alive.
- Captions: under the chin, on the chest or above the head, inside safe area.
- Graphics: simple overlays in the lower third on a dark rounded panel.

### 2. Split-screen (tutorial format)
- **Top half — graphics area:** 1080×1056 px (55 % of frame). Beige/cream background with subtle grid texture.
- **Bottom half — talking head:** 1080×864 px (45 % of frame). The speaker's face, cropped chest-up.
- **Divider:** a 4 px horizontal line in the accent colour at the split boundary (y = 1056).
- **Step numbers** in the accent colour ("Step 1.", "Step 2.") at top-left of the graphics area.
- **Captions:** on or just below the divider line, in bold white with dark outline.
- **Graphics in the top area:** animate in progressively (icons, flow diagrams, folder structures, app screenshots). Each element pops in with a scale-up animation, staggered 0.5–1 s apart.

### 3. PiP (picture-in-picture)
- Main area: slides, demos, screen recordings, or full-frame graphics.
- Small circular webcam/face: ~15 % of frame width (~162 px diameter), bottom-left corner with margin.
- Subtle border and drop shadow on the PiP circle.
- Use when the face provides context but the content is the focus.

### 4. Full-frame graphics (motion graphics)
- No face visible. Entirely animated elements on a styled background.
- Background: clean white/off-white with subtle dot-grid or line-grid pattern, or dark (the brand background colour from brand.json) with subtle gradient.
- Elements animate in with progressive reveals: pop-in, slide-in, scale-up.
- Persistent brand element (mascot, logo, watermark) in a fixed corner.
- **Ideal for AI mode:** this layout needs no avatar footage at all.

### 5. Phone mockup
- Dark background (near-black).
- Centred vertical phone frame (rounded rectangle, white/silver border) showing the content.
- Used to preview the final product: "here's what your reel will look like."

### 6. Side-by-side comparison
- Two panels, each ~500 px wide with ~40 px gap, centred.
- Labels underneath: "Before" / "After", or "Original" / "Edited".
- Used for transformation demos and proof.

## Visual identity system

Maintain consistency across the entire video:

- **One accent colour** used for step numbers, keyword highlights, CTAs, and divider lines. Use the brand accent (`colors.accent` in brand.json) on the brand background (`colors.background`). Remotion components and scripts read these from brand.json; for hand-written HTML graphics, load them from brand.json too instead of typing values.
- **Consistent background texture.** Pick one and keep it: subtle dot-grid (for light), subtle line-grid (for warm), dark gradient (for cinematic). Never mix.
- **Persistent brand element.** A watermark, mascot, or logo that appears in the same position in every scene. Bottom-left or bottom-centre, small, semi-transparent.
- **Rounded corners everywhere.** Cards, screenshots, phone frames, panels — all use 16–24 px border radius.
- **Shadows.** Subtle drop shadows (4–8 px offset, 15–20 % opacity) on floating cards and panels.

## AI mode visual rules (AI mode only)

These rules apply only when the video is in AI mode; recorded videos have no face-time limit and no mandatory graphics.

When editing AI-generated footage, the visual composition must strategically minimise exposure to AI artifacts:

- **Maximum continuous AI face time: 3–4 seconds.** Never show the AI avatar's face without any overlay, caption, or graphic for more than 3–4 s continuously.
- **Rotation pattern:** face close-up → face + graphic overlay → full-screen graphic → text screen → face with large caption → repeat. Vary the cycle length.
- **Caption coverage:** on face shots, captions sit near the chin (never over the mouth), drawing the eye from imperfect lip-sync to the text. On graphic scenes, the headline is the caption.
- **B-roll frequency:** cut to graphics, text screens, or B-roll at least every 4–5 s to break up the AI face.
- **Split-screen advantage:** the split-screen layout naturally halves the face area, reducing artifact visibility. Prefer this for tutorial-style AI content.

## Rules that keep graphics looking professional

- **Timing:** time every element to a word in the transcript. Keep a cue list (word → time) in the page or script.
- **Fonts:** use system fonts that exist on both platforms (`-apple-system, "Segoe UI", Helvetica, Arial`), or brand fonts from the Brand folder loaded with `@font-face` from a relative path.
- **Load order:** measure text only after fonts load (`window.ready`), or layout uses fallback metrics.
- **Real UI:** recreate what the speaker describes (app windows, chats, timelines, folders) so it looks like a real screenshot. Never use a real company's logo or interface the user isn't entitled to show.
- **Motion:** start fast and settle slow (ease-out), fade and blur in, with gentle continuous drift so nothing is completely static.
- **Safe area:** keep inside the safe area (see editing-rules.md).
- **Check stills:** before rendering the full graphic, render stills at key timestamps and look at them.

## Words behind the person (optional, needs rembg)

```
pip install rembg onnxruntime
rembg p "Edit/work/frames_full" "Edit/work/mattes"
```
`frames_full` holds full-resolution frames from FFmpeg. The output is RGBA cut-outs. Draw the word, then erase it where the person's matte is opaque.

Note: this works for recorded footage with real depth. For AI-generated avatars, the flat rendering may produce cleaner mattes but can also expose AI edge artifacts. Test before committing to this effect in AI mode.
