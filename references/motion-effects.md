# Motion effects library

A recipe book of motion effects for video editing. Claude Code picks the right effect for each moment based on what's happening on screen. Effects are layered — start with FFmpeg filters (always available), escalate to HTML+Playwright for complex animations.

## When to use which tool

| Complexity | Tool | Render speed | Install needed |
|---|---|---|---|
| Simple (zoom, fade, slide) | **FFmpeg filters** | Fast (real-time) | None — FFmpeg only |
| Medium (animated charts, multi-element reveals, card flips) | **HTML + Playwright** | Moderate (frame-by-frame) | `pip install playwright && python -m playwright install chromium` |
| Advanced (full motion graphics, 3D, particle effects) | **Remotion** (optional) | Moderate | `npx create-video@latest` + `npx skills add remotion-dev/skills` |

Always try FFmpeg first. Escalate only when FFmpeg can't do it.

---

## FFmpeg filter recipes

### 1. Zoom punch-in (Ken Burns push)

Slow push into the subject. Creates energy on a static shot. Essential for AI avatar footage.

```bash
# Slow zoom from 100% to 108% over the full clip
ffmpeg -i input.mp4 -vf "zoompan=z='1+0.0008*in':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=30" -c:a copy output.mp4

# Faster punch-in (100% to 115% over 3 seconds = 90 frames)
ffmpeg -i input.mp4 -vf "zoompan=z='if(lt(in,90),1+0.0017*in,1.15)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=30" -c:a copy output.mp4
```

**Use when:** Avatar is on screen for 3+ seconds, hook moments, emphasis shots.
**Timing:** Start on the first frame of the segment. 8-15% zoom over the shot length.

### 2. Slide in from side

Element enters from left, right, top, or bottom.

```bash
# Overlay slides in from left over 0.5 seconds (15 frames at 30fps)
# x starts at -overlay_width, ends at target_x
ffmpeg -i base.mp4 -i overlay.png -filter_complex \
  "[1:v]format=rgba[ovr]; \
   [0:v][ovr]overlay=x='if(lt(t-START,0.5), -overlay_w + (TARGET_X+overlay_w)*(t-START)/0.5, TARGET_X)':y=TARGET_Y:enable='gte(t,START)'" \
  -c:a copy output.mp4

# Slide in from right
# x starts at main_w, ends at target_x
x='if(lt(t-START,0.5), main_w - (main_w-TARGET_X)*(t-START)/0.5, TARGET_X)'

# Slide in from top
y='if(lt(t-START,0.5), -overlay_h + (TARGET_Y+overlay_h)*(t-START)/0.5, TARGET_Y)'

# Slide in from bottom
y='if(lt(t-START,0.5), main_h - (main_h-TARGET_Y)*(t-START)/0.5, TARGET_Y)'
```

**Use when:** Checklist items appearing, feature cards entering, text labels.
**Timing:** 0.3-0.5s duration. Stagger multiple items by 0.15-0.2s.

### 3. Scale pop-in (appear with bounce)

Element scales from 0% to 100% with a slight overshoot. The most common "appear" animation in professional reels.

```bash
# Pop-in with overshoot: 0% → 110% → 100% over 0.4s
# Uses scale filter on overlay before compositing
ffmpeg -i base.mp4 -i element.png -filter_complex \
  "[1:v]format=rgba,scale=w='if(lt(t-START,0.3), trunc(W*(t-START)/0.3*1.1/2)*2, if(lt(t-START,0.4), trunc(W*(1.1-0.1*(t-START-0.3)/0.1)/2)*2, W))':h=-1[scaled]; \
   [0:v][scaled]overlay=x='(main_w-overlay_w)/2':y='(main_h-overlay_h)/2':enable='gte(t,START)'" \
  output.mp4
```

**Simpler approach** — render scaled PNGs with Pillow:
```python
from PIL import Image
import math

def pop_in_frames(image_path, num_frames=12, overshoot=1.1):
    """Generate pop-in animation frames (0% → 110% → 100%)."""
    img = Image.open(image_path).convert("RGBA")
    w, h = img.size
    frames = []
    for i in range(num_frames):
        t = i / (num_frames - 1)  # 0 to 1
        if t < 0.7:
            # Scale up to overshoot
            scale = (t / 0.7) * overshoot
        else:
            # Settle back to 1.0
            scale = overshoot - (overshoot - 1.0) * ((t - 0.7) / 0.3)
        
        sw, sh = int(w * scale), int(h * scale)
        if sw < 1 or sh < 1:
            sw, sh = 1, 1
        scaled = img.resize((sw, sh), Image.LANCZOS)
        
        # Center on canvas
        canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        canvas.paste(scaled, ((w - sw) // 2, (h - sh) // 2))
        frames.append(canvas)
    return frames
```

**Use when:** Any graphic element appearing — logos, price tags, stat numbers, icons.
**Timing:** 0.3-0.4s. Overshoot 108-112%.

### 4. Fade in/out

Simple opacity transition.

```bash
# Fade in overlay over 0.5s starting at time START
ffmpeg -i base.mp4 -i overlay.png -filter_complex \
  "[1:v]format=rgba,colorchannelmixer=aa='if(lt(t-START,0.5),(t-START)/0.5,1)':enable='gte(t,START)'[ovr]; \
   [0:v][ovr]overlay=0:0:enable='gte(t,START)'" \
  output.mp4

# Fade out over 0.5s ending at time END
colorchannelmixer=aa='if(gt(t,END-0.5),1-(t-(END-0.5))/0.5,1)'
```

**Use when:** Atmospheric transitions, background changes, subtle element appearance. NOT the default — use pop-in or slide instead. Fade alone is slop (see anti-slop.md).

### 5. Text typewriter reveal

Text appears letter by letter or word by word.

```python
from PIL import Image, ImageDraw, ImageFont

def typewriter_frames(text, font_path, font_size=72, fps=30, chars_per_second=20,
                      width=1080, height=200, color=(255, 255, 255)):
    """Generate typewriter animation frames."""
    font = ImageFont.truetype(font_path, font_size)
    total_chars = len(text)
    total_frames = int((total_chars / chars_per_second) * fps) + fps  # +1s hold
    
    frames = []
    for f in range(total_frames):
        t = f / fps
        visible_chars = min(int(t * chars_per_second), total_chars)
        visible_text = text[:visible_chars]
        
        canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(canvas)
        
        # Optional: add blinking cursor
        cursor = "▌" if (f // (fps // 4)) % 2 == 0 else ""
        draw.text((40, height // 2), visible_text + cursor, font=font, fill=color, anchor="lm")
        
        frames.append(canvas)
    return frames
```

**Use when:** Code snippets, URLs, feature descriptions, quotes being "typed."
**Timing:** 15-25 characters per second. Pair with typing SFX from the library.

### 6. Counter / number count-up

Number animates from 0 to target value.

```python
def counter_frames(target, prefix="$", suffix="", fps=30, duration=1.0,
                   font_path=None, font_size=96, width=400, height=150,
                   color=(99, 102, 241)):
    """Animate a number counting up from 0."""
    from PIL import Image, ImageDraw, ImageFont
    import math
    
    font = ImageFont.truetype(font_path, font_size) if font_path else ImageFont.load_default()
    total_frames = int(duration * fps)
    frames = []
    
    for f in range(total_frames + fps):  # +1s hold at end
        t = min(f / total_frames, 1.0)
        # Ease-out: fast start, slow finish
        eased = 1 - (1 - t) ** 3
        
        if isinstance(target, float):
            current = round(eased * target, 2)
            text = f"{prefix}{current:.2f}{suffix}"
        else:
            current = int(eased * target)
            text = f"{prefix}{current}{suffix}"
        
        canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(canvas)
        draw.text((width // 2, height // 2), text, font=font, fill=color, anchor="mm")
        frames.append(canvas)
    
    return frames
```

**Use when:** Price reveals ($0.06), statistics (10×), counts (18 prompts, 6 paths).
**Timing:** 0.8-1.2s count-up. Pair with an impact SFX on the final number.

### 7. Side-by-side wipe reveal

Two elements revealed with a wipe from center. Perfect for before/after comparisons.

```bash
# Horizontal wipe reveal: left side appears first, then right side wipes in
ffmpeg -i left.mp4 -i right.mp4 -filter_complex \
  "[0:v]scale=540:960[left]; \
   [1:v]scale=540:960[right]; \
   [left][right]hstack=inputs=2[combined]; \
   [combined]crop=w='if(lt(t-START,0.5),1080*(t-START)/0.5,1080)':h=1920:x=0:y=0" \
  output.mp4
```

**Simpler approach** — use two overlays with timed enable:
```bash
# Left appears at START, right appears 0.3s later
[left]overlay=0:0:enable='gte(t,START)';
[right]overlay=540:0:enable='gte(t,START+0.3)'
```

**Use when:** Before/after comparisons, A/B reveals, two-option cards.
**Timing:** 0.3-0.5s between left and right reveal. Add a whoosh SFX on the wipe.

### 8. Checklist build

Items appear one by one with checkmarks animating in.

```python
def checklist_frames(items, font_path, font_size=48, fps=30,
                     delay_per_item=0.5, width=600, height=None,
                     bg_color=(13, 15, 26, 230), text_color=(255, 255, 255),
                     check_color=(99, 102, 241), item_height=70):
    """Build a checklist that reveals items one by one."""
    from PIL import Image, ImageDraw, ImageFont
    
    if height is None:
        height = len(items) * item_height + 40
    
    font = ImageFont.truetype(font_path, font_size)
    check_font = ImageFont.truetype(font_path, int(font_size * 1.2))
    
    total_frames = int((len(items) * delay_per_item + 1.0) * fps)
    frames = []
    
    for f in range(total_frames):
        t = f / fps
        canvas = Image.new("RGBA", (width, height), bg_color)
        draw = ImageDraw.Draw(canvas)
        
        for i, item in enumerate(items):
            item_t = t - (i * delay_per_item)
            if item_t < 0:
                continue
            
            y = 20 + i * item_height
            
            # Text slides in from right
            text_offset = max(0, 30 - item_t * 100) if item_t < 0.3 else 0
            alpha = min(255, int(item_t * 255 / 0.2))
            
            # Checkmark pops in after text
            if item_t > 0.2:
                draw.text((20, y), "✓", font=check_font, fill=check_color)
            
            draw.text((60 + text_offset, y), item, font=font, fill=(*text_color, alpha))
        
        frames.append(canvas)
    
    return frames
```

**Use when:** Feature lists, benefit lists, "what you get" sections.
**Timing:** 0.4-0.6s per item. Pop SFX on each checkmark. Pair with a ding on the last item.

### 9. Card reveal with shadow

A card slides up from below with a drop shadow, containing text or an image.

```python
def card_reveal_frames(content_image, fps=30, duration=0.5,
                       width=800, height=200, corner_radius=16,
                       bg_color=(26, 29, 46), shadow_color=(0, 0, 0, 100),
                       canvas_width=1080, canvas_height=1920,
                       target_y=800):
    """Card slides up from below the frame with shadow."""
    from PIL import Image, ImageDraw
    
    total_frames = int((duration + 1.0) * fps)  # +1s hold
    frames = []
    
    # Pre-render card with rounded corners and shadow
    card = Image.new("RGBA", (width + 8, height + 8), (0, 0, 0, 0))
    # Shadow
    shadow = Image.new("RGBA", (width, height), shadow_color)
    card.paste(shadow, (8, 8))
    # Card body
    body = Image.new("RGBA", (width, height), bg_color)
    card.paste(body, (0, 0))
    # Content
    if content_image:
        ci = Image.open(content_image).convert("RGBA").resize((width - 20, height - 20))
        card.paste(ci, (10, 10), ci)
    
    for f in range(total_frames):
        t = f / fps
        # Ease-out slide up
        if t < duration:
            progress = 1 - (1 - t / duration) ** 3
            y = int(canvas_height + (target_y - canvas_height) * progress)
        else:
            y = target_y
        
        canvas = Image.new("RGBA", (canvas_width, canvas_height), (0, 0, 0, 0))
        x = (canvas_width - card.width) // 2
        canvas.paste(card, (x, y), card)
        frames.append(canvas)
    
    return frames
```

**Use when:** Feature cards, pricing cards, comparison panels, CTA cards.
**Timing:** 0.4-0.6s slide up. Pop SFX on arrival.

### 10. Shake / impact

Quick camera shake for emphasis. Use VERY sparingly.

```bash
# 0.3s shake starting at time START (6 frames of random offset)
ffmpeg -i input.mp4 -vf \
  "crop=w=iw-20:h=ih-20:x='if(between(t,START,START+0.3),10+5*sin(t*80),10)':y='if(between(t,START,START+0.3),10+5*cos(t*60),10)'" \
  output.mp4
```

**Use when:** Impact moments ONLY — price reveals, "10×" stat, the hook's key number. Max 2 per video. Always pair with an impact SFX.
**Timing:** 0.2-0.3s. Never longer.

---

## HTML + Playwright recipes

For effects that need multiple animated elements, CSS transitions, or canvas drawing — use the HTML approach. The skill's `render_html.py` handles rendering.

### Template structure

```html
<!doctype html>
<html><body style="margin:0;background:transparent">
<canvas id="c" width="1920" height="1080"></canvas>
<script>
const c = document.getElementById('c'), ctx = c.getContext('2d');
window.TOTAL = 3.0;  // seconds
window.ready = document.fonts.ready;

// Easing functions
const easeOut = k => 1 - Math.pow(1 - Math.min(1, Math.max(0, k)), 3);
const easeInOut = k => k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
const spring = (k, bounce=0.3) => {
    if (k >= 1) return 1;
    return 1 - Math.exp(-6 * k) * Math.cos(bounce * 20 * k);
};

window.renderAt = (t) => {
    ctx.clearRect(0, 0, 1920, 1080);
    // Draw your animation based on t (seconds)
};
</script></body></html>
```

### Multi-element scene example (pricing table build)

```html
<script>
window.TOTAL = 4.0;
window.renderAt = (t) => {
    ctx.clearRect(0, 0, 1920, 1080);
    
    // Colours come from brand.json (colors.background / accent / text), loaded once at the top of the page
    // e.g. const BRAND = {background: ..., accent: ..., text: ...}; never type the values here.
    // Background
    ctx.fillStyle = BRAND.background;
    ctx.fillRect(0, 0, 1920, 1080);
    
    // Title slides in from top
    const titleK = easeOut((t - 0.0) / 0.4);
    ctx.globalAlpha = titleK;
    ctx.fillStyle = BRAND.accent;
    ctx.font = 'bold 48px Inter, sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('Price per 5s clip', 960, 60 + (1 - titleK) * -50);
    
    // Rows appear one by one
    const rows = [
        { name: 'Higgsfield', price: '$0.53', color: BRAND.text },
        { name: 'OpenArt', price: '$0.88', color: BRAND.text },
        { name: 'Atlas Cloud', price: '$0.06', color: BRAND.accent }
    ];
    
    rows.forEach((row, i) => {
        const rowT = t - 0.8 - i * 0.5;
        if (rowT < 0) return;
        const k = spring(rowT / 0.4);
        
        const y = 150 + i * 80;
        ctx.globalAlpha = k;
        
        // Row background
        if (i === 2) {
            ctx.fillStyle = BRAND.cards;
            ctx.fillRect(300, y - 10, 1320, 70);
        }
        
        // Name
        ctx.fillStyle = BRAND.text;
        ctx.font = 'bold 40px Inter, sans-serif';
        ctx.textAlign = 'left';
        ctx.fillText(row.name, 350, y + 35);
        
        // Price (scales in)
        ctx.fillStyle = row.color;
        ctx.font = 'bold 44px Inter, sans-serif';
        ctx.textAlign = 'right';
        const priceScale = spring(rowT / 0.3, 0.4);
        ctx.save();
        ctx.translate(1550, y + 35);
        ctx.scale(priceScale, priceScale);
        ctx.fillText(row.price, 0, 0);
        ctx.restore();
    });
    
    ctx.globalAlpha = 1;
};
</script>
```

**Render:** `python scripts/render_html.py pricing_table.html "Edit/work/pricing_table.mov" --fps 30`

### Animated logo reveal

```html
<script>
window.TOTAL = 2.0;
window.renderAt = (t) => {
    ctx.clearRect(0, 0, 1920, 1080);
    
    // Circle wipe reveal
    const radius = easeOut(t / 1.5) * 1200;
    ctx.save();
    ctx.beginPath();
    ctx.arc(960, 540, radius, 0, Math.PI * 2);
    ctx.clip();
    
    // Draw logo (pre-loaded image)
    // ctx.drawImage(logoImg, x, y, w, h);
    
    // Or text logo
    ctx.fillStyle = BRAND.background;
    ctx.fillRect(0, 0, 1920, 1080);
    ctx.fillStyle = BRAND.accent;
    ctx.font = 'bold 120px Inter, sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(BRAND.name, 960, 500);
    
    ctx.font = '36px Inter, sans-serif';
    ctx.fillStyle = BRAND.text;
    ctx.fillText('Tagline from the user', 960, 600);
    
    ctx.restore();
};
</script>
```

---

## Effect selection guide

Use this to pick the right effect for each visual event:

| Event | Primary effect | SFX | Fallback |
|---|---|---|---|
| **Text appears** | Pop-in with scale | click | Fade in |
| **Stat/number reveals** | Counter count-up → pop | impact | Instant appear |
| **Feature card enters** | Card slide-up | pop | Fade in |
| **Checklist item** | Slide in from left + checkmark pop | pop + ding on last | Instant appear |
| **Image/screenshot appears** | Slide in from side | whoosh | Cut |
| **Before/after comparison** | Side-by-side wipe | whoosh | Hard cut |
| **Section transition** | Avatar zoom punch-in | riser → impact | Hard cut |
| **Avatar emphasis moment** | Shake (0.2s) | impact | Zoom punch |
| **CTA card** | Slide up from bottom | cymbal + ding | Fade in |
| **Logo reveal** | Circle wipe or scale pop | impact | Fade in |
| **Price slash** | Typewriter old price → shake → counter new price | impact | Instant |
| **Layout change** | — (hard cut between layouts) | riser before cut | — |

## Rules

1. **Never use the same effect 3 times in a row.** Rotate between pop-in, slide, and fade.
2. **Every animated element gets a sound.** No silent appearances.
3. **Stagger multiple items.** Never pop 5 things in at once — 0.15-0.2s delay between each.
4. **Overshoot, then settle.** Pop-in should go to 108-112% then back to 100%. Never linear scale.
5. **Fast in, slow settle.** Use ease-out for entrances (fast start, slow stop). Never linear.
6. **Shake is rare.** Max 2 per video. Only on the most impactful number or word.
7. **Match the beat.** If background music has beats, align major animations to them.
8. **FFmpeg first.** Only use HTML+Playwright when you need multiple animated elements in one scene.
