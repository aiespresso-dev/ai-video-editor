#!/usr/bin/env python3
"""Render word-by-word captions as transparent PNG sequences for FFmpeg overlay.

Reads word-timestamp JSON from transcribe.py, groups words into caption blocks,
renders each frame with Pillow (RGBA transparent), and outputs PNG sequences
that FFmpeg composites onto the final video.

Supports three editing modes:
  ai_generated  — large mandatory captions, draws eye from AI face (outlined text, lower third)
  recorded      — brand.json recorded_mode: caption_style "white_pill" = text-colour words on a
                  rounded pill of the brand cards colour at ~75 % alpha, keyword in the accent;
                  caption_position "bottom_third"
  motion_graphics — typically unused (graphics carry the text instead)

Colours come from brand.json (see brand.py): text = brand text, keyword = brand accent, outline
and drop shadow = the derived "shadow" token. configure_style() / CLI flags override them.

Usage as library:
    from caption_renderer import CaptionRenderer
    cr = CaptionRenderer(mode="ai_generated")          # brand.load() is used when brand=None
    cr.configure_style(font_size=80)                   # None arguments keep the brand / mode value
    meta = cr.render_all(words, "Edit/captions", keywords=["Claude", "AI"])

Usage from CLI:
    python caption_renderer.py words.json "Edit/captions" --mode ai_generated --keywords Claude AI
"""
from __future__ import annotations

import argparse
import json
import math
import platform
import shutil
import sys
from pathlib import Path
from typing import Optional

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.exit("Pillow is not installed. Run: pip install Pillow")

try:
    import brand as _brand
except ImportError:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import brand as _brand

POSITIONS = ("lower_third", "bottom_third", "center", "split_line")
STYLES = ("outline", "pill")
_BRAND_STYLE = {"white_pill": "pill", "outline": "outline"}   # brand.json caption_style -> renderer style


# ---------------------------------------------------------------------------
# Font discovery
# ---------------------------------------------------------------------------

_SYSTEM_FONT_CANDIDATES: list[str] = []

if platform.system() == "Windows":
    _SYSTEM_FONT_CANDIDATES = [
        "C:/Windows/Fonts/impact.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/ariblk.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arial.ttf",
    ]
elif platform.system() == "Darwin":
    _SYSTEM_FONT_CANDIDATES = [
        "/System/Library/Fonts/Supplemental/Impact.ttf",
        "/System/Library/Fonts/Supplemental/Arial Black.ttf",
        "/Library/Fonts/Arial Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "/System/Library/Fonts/SFCompact.ttf",
    ]
else:  # Linux
    _SYSTEM_FONT_CANDIDATES = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
        "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    ]


def _find_system_font() -> Optional[str]:
    """Return the first system font path that exists, or None."""
    for p in _SYSTEM_FONT_CANDIDATES:
        if Path(p).is_file():
            return p
    return None


def _load_font(path: Optional[str], size: int) -> ImageFont.FreeTypeFont:
    """Load a TrueType font, falling back through system fonts then Pillow default."""
    if path and Path(path).is_file():
        try:
            return ImageFont.truetype(path, size)
        except (OSError, ValueError):
            pass
    sys_font = _find_system_font()
    if sys_font:
        try:
            return ImageFont.truetype(sys_font, size)
        except (OSError, ValueError):
            pass
    # Last resort — Pillow built-in bitmap font (ugly but functional)
    return ImageFont.load_default()


# ---------------------------------------------------------------------------
# Easing
# ---------------------------------------------------------------------------

def _ease_out_cubic(t: float) -> float:
    """Cubic ease-out: fast start, slow settle.  t in [0, 1] → [0, 1]."""
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


# ---------------------------------------------------------------------------
# Drawing helpers
# ---------------------------------------------------------------------------

def _draw_text_outlined(
    draw: ImageDraw.ImageDraw,
    xy: tuple[float, float],
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, ...],
    outline_color: tuple[int, ...],
    outline_width: int,
    shadow: bool = False,
    shadow_offset: tuple[int, int] = (3, 3),
    shadow_color: Optional[tuple[int, ...]] = None,
    anchor: str = "mt",
) -> None:
    """Draw text with outline and optional drop shadow (shadow_color comes from the brand)."""
    x, y = xy
    if shadow and shadow_color:
        sx, sy = shadow_offset
        draw.text((x + sx, y + sy), text, font=font, fill=shadow_color, anchor=anchor)
    if outline_width > 0:
        for dx in range(-outline_width, outline_width + 1):
            for dy in range(-outline_width, outline_width + 1):
                if dx * dx + dy * dy <= outline_width * outline_width:
                    draw.text((x + dx, y + dy), text, font=font, fill=outline_color, anchor=anchor)
    draw.text((x, y), text, font=font, fill=fill, anchor=anchor)


def _measure_text(font: ImageFont.FreeTypeFont, text: str) -> tuple[int, int]:
    """Return (width, height) of rendered text."""
    bbox = font.getbbox(text)
    return bbox[2] - bbox[0], bbox[3] - bbox[1]


# ---------------------------------------------------------------------------
# CaptionRenderer
# ---------------------------------------------------------------------------

class CaptionRenderer:
    """Render word-synced captions as transparent PNG frames for FFmpeg overlay."""

    # Mode defaults
    _MODE_DEFAULTS: dict[str, dict] = {
        "ai_generated": {"font_size": 72, "uppercase": True, "words_per_group": 2},
        "recorded": {"font_size": 56, "uppercase": True, "words_per_group": 3},
        "motion_graphics": {"font_size": 48, "uppercase": False, "words_per_group": 4},
    }

    def __init__(
        self,
        width: int = 1080,
        height: int = 1920,
        fps: int = 30,
        mode: str = "ai_generated",
        brand=None,
    ) -> None:
        """
        Args:
            width:  Output frame width in pixels.
            height: Output frame height in pixels.
            fps:    Frames per second (must match the video).
            mode:   'ai_generated', 'recorded', or 'motion_graphics'.
            brand:  a brand.Brand; None loads brand.json (raises brand.BrandMissing if absent).
        """
        if mode not in self._MODE_DEFAULTS:
            raise ValueError(f"Unknown mode {mode!r}; use one of {list(self._MODE_DEFAULTS)}")
        self.width = width
        self.height = height
        self.fps = fps
        self.mode = mode
        self.brand = brand or _brand.load()

        # Safe area defaults (Instagram / TikTok / Shorts)
        self.safe_top = 200
        self.safe_bottom = 350
        self.safe_right = 140
        self.safe_left = 40  # small left margin

        # Style — brand colours + mode defaults; configure_style overrides
        defaults = self._MODE_DEFAULTS[mode]
        b = self.brand
        self.font_path: Optional[str] = None
        self.font_size: int = defaults["font_size"]
        self.font_color: tuple[int, ...] = b.rgba("text")
        self.outline_color: tuple[int, ...] = b.rgba("shadow")
        self.outline_width: int = 4
        self.highlight_color: tuple[int, ...] = b.rgba("accent")
        self.position: str = "lower_third"
        self.words_per_group: int = defaults["words_per_group"]
        self.uppercase: bool = defaults["uppercase"]
        self.shadow: bool = True
        self.shadow_offset: tuple[int, int] = (3, 3)
        self.shadow_color: tuple[int, ...] = b.rgba("shadow", 0.5)
        # "outline" = outlined words (AI look); "pill" = words on a rounded card-colour pill
        self.style: str = "outline"
        self.pill_color: tuple[int, ...] = b.rgba("cards", 0.75)
        if mode == "recorded" and b.data.get("recorded_mode"):
            rm = b.recorded
            self.style = _BRAND_STYLE[rm["caption_style"]]
            self.position = rm["caption_position"]
        if self.style == "pill":   # flat text on the pill: no outline, no drop shadow
            self.outline_width = 0
            self.shadow = False

        # Animation
        self.pop_duration_frames: int = 3  # ~0.1 s at 30 fps
        self.fade_out_sec: float = 0.15    # group disappears this long after last word ends

        # Font object (lazy-loaded)
        self._font: Optional[ImageFont.FreeTypeFont] = None

    # ------------------------------------------------------------------
    # Configuration
    # ------------------------------------------------------------------

    def configure_style(
        self,
        font_path: Optional[str] = None,
        font_size: Optional[int] = None,
        font_color: Optional[tuple[int, ...]] = None,
        outline_color: Optional[tuple[int, ...]] = None,
        outline_width: Optional[int] = None,
        highlight_color: Optional[tuple[int, ...]] = None,
        position: Optional[str] = None,
        words_per_group: Optional[int] = None,
        uppercase: Optional[bool] = None,
        shadow: Optional[bool] = None,
        shadow_offset: Optional[tuple[int, int]] = None,
        shadow_color: Optional[tuple[int, ...]] = None,
        style: Optional[str] = None,
        pill_color: Optional[tuple[int, ...]] = None,
    ) -> None:
        """Configure the caption visual style.  None values keep the current (brand / mode) value.

        Colours are (r, g, b) or (r, g, b, a) tuples, or '#RRGGBB' strings.
        """
        def rgba(c, default_alpha: int) -> tuple[int, ...]:
            if isinstance(c, str):
                c = _brand.to_rgb(c)
            return (*c[:3], c[3] if len(c) > 3 else default_alpha)

        solid = _brand.MATTE_SOLID
        if font_path is not None:
            self.font_path = font_path
        if font_size is not None:
            self.font_size = font_size
        if font_color is not None:
            self.font_color = rgba(font_color, solid)
        if outline_color is not None:
            self.outline_color = rgba(outline_color, solid)
        if highlight_color is not None:
            self.highlight_color = rgba(highlight_color, solid)
        if style is not None:
            if style not in STYLES:
                raise ValueError(f"Unknown style {style!r}; use one of {STYLES}")
            if style != self.style:
                self.style = style
                pill = style == "pill"
                self.outline_width, self.shadow = (0, False) if pill else (4, True)
        if pill_color is not None:
            self.pill_color = rgba(pill_color, self.pill_color[3])
        if outline_width is not None:
            self.outline_width = outline_width
        if position is not None:
            if position not in POSITIONS:
                raise ValueError(f"Unknown position {position!r}; use one of {POSITIONS}")
            self.position = position
        if words_per_group is not None:
            self.words_per_group = words_per_group
        if uppercase is not None:
            self.uppercase = uppercase
        if shadow is not None:
            self.shadow = shadow
        if shadow_offset is not None:
            self.shadow_offset = shadow_offset
        if shadow_color is not None:
            self.shadow_color = rgba(shadow_color, self.shadow_color[3])
        self._font = None  # force reload

    def set_safe_area(self, top: int = 200, bottom: int = 350, right: int = 140, left: int = 40) -> None:
        """Set platform safe-area margins in pixels (1080×1920 reference)."""
        self.safe_top = top
        self.safe_bottom = bottom
        self.safe_right = right
        self.safe_left = left

    # ------------------------------------------------------------------
    # Font
    # ------------------------------------------------------------------

    @property
    def font(self) -> ImageFont.FreeTypeFont:
        if self._font is None:
            self._font = _load_font(self.font_path, self.font_size)
        return self._font

    # ------------------------------------------------------------------
    # Caption planning
    # ------------------------------------------------------------------

    def plan_captions(
        self, words: list[dict], keywords: Optional[list[str]] = None
    ) -> list[dict]:
        """Group words into caption groups and plan timing.

        Args:
            words:    List from transcribe.py: ``[{"w": "hello", "start": 1.23, "end": 1.51}, ...]``
            keywords: Words to highlight in the accent colour (case-insensitive match).

        Returns:
            List of caption-group dicts with keys:
            ``words, word_times, start, end, highlight_indices, position, frame_start, frame_end``
        """
        if not words:
            return []

        # Whisper splits some tokens: "$0" ".06", "5" "-second", "side" "-by" "-side".
        # Re-join pieces that start with "." / "-" onto the previous word for display.
        merged: list[dict] = []
        for w in words:
            t = w.get("w", "").strip()
            if merged and t[:1] in (".", "-") and not t.startswith("...") and len(t) > 1:
                merged[-1] = {**merged[-1], "w": merged[-1]["w"] + t, "end": w["end"]}
            else:
                merged.append(dict(w))
        words = merged

        kw_set = {k.lower() for k in (keywords or [])}
        groups: list[dict] = []
        buf_words: list[str] = []
        buf_times: list[dict] = []

        def _flush() -> None:
            if not buf_words:
                return
            display = [w.upper() if self.uppercase else w for w in buf_words]
            highlights = [
                i for i, w in enumerate(buf_words) if w.lower().strip(".,!?;:'\"") in kw_set
            ]
            start_t = buf_times[0]["start"]
            end_t = buf_times[-1]["end"] + self.fade_out_sec
            groups.append({
                "words": list(display),
                "word_times": [{"start": t["start"], "end": t["end"]} for t in buf_times],
                "start": start_t,
                "end": end_t,
                "highlight_indices": highlights,
                "position": self._compute_position(display),
                "frame_start": max(0, int(math.floor(start_t * self.fps))),
                "frame_end": int(math.ceil(end_t * self.fps)),
            })
            buf_words.clear()
            buf_times.clear()

        for w in words:
            text = w.get("w", "").strip()
            if not text:
                continue
            # Start a new group if buffer is full or there is a long gap
            if buf_words and (
                len(buf_words) >= self.words_per_group
                or (w["start"] - buf_times[-1]["end"]) > 0.6
            ):
                _flush()
            buf_words.append(text)
            buf_times.append(w)

        _flush()
        return groups

    def _compute_position(self, display_words: list[str]) -> tuple[int, int]:
        """Compute the (centre-x, top-y) anchor for a caption group."""
        usable_width = self.width - self.safe_left - self.safe_right
        cx = self.safe_left + usable_width // 2

        if self.position in ("lower_third", "bottom_third"):   # same anchor, inside the bottom third
            padding = 20
            y = self.height - self.safe_bottom - self.font_size - padding
        elif self.position == "center":
            y = (self.safe_top + (self.height - self.safe_bottom)) // 2
        elif self.position == "split_line":
            y = int(self.height * 0.55) - self.font_size // 2
        else:
            y = self.height - self.safe_bottom - self.font_size - 20
        return (cx, y)

    # ------------------------------------------------------------------
    # Frame rendering
    # ------------------------------------------------------------------

    def render_caption_frame(self, group: dict, t: float, frame_idx: int) -> Image.Image:
        """Render one frame of a caption group as a transparent RGBA image.

        Each word pops in on its start time (scale 80 %→100 % over ``pop_duration_frames``).
        Keywords use ``highlight_color``; others use ``font_color``.
        """
        img = Image.new("RGBA", (self.width, self.height), _brand.TRANSPARENT)
        draw = ImageDraw.Draw(img)
        cx, base_y = group["position"]

        # Collect visible words with their animation progress
        visible: list[tuple[int, float, bool]] = []  # (word index, anim_progress 0-1, is_highlight)
        for i, (word, wt) in enumerate(zip(group["words"], group["word_times"])):
            if t < wt["start"]:
                continue  # not yet visible
            elapsed_frames = (t - wt["start"]) * self.fps
            progress = min(1.0, elapsed_frames / max(1, self.pop_duration_frames))
            is_hl = i in group["highlight_indices"]
            visible.append((i, progress, is_hl))

        if not visible:
            return img

        # Words that take part in the line layout: outline style grows the line as words appear;
        # pill style lays out the whole group so the pill keeps one size and words never shift.
        pill = self.style == "pill"
        layout = list(range(len(group["words"]))) if pill else [i for i, _, _ in visible]
        texts = [group["words"][i] for i in layout]

        # Measure total line width for centring
        space_w = _measure_text(self.font, " ")[0]
        word_widths = [_measure_text(self.font, w)[0] for w in texts]
        total_w = sum(word_widths) + space_w * (len(texts) - 1)

        # Clamp to safe area: shrink font for this frame if text is too wide
        usable_width = self.width - self.safe_left - self.safe_right - 20
        if pill:
            usable_width -= int(self.font_size * 0.9)   # room for the pill padding
        render_font = self.font
        if total_w > usable_width and usable_width > 0:
            scale = usable_width / total_w
            small_size = max(16, int(self.font_size * scale))
            render_font = _load_font(self.font_path, small_size)
            word_widths = [_measure_text(render_font, w)[0] for w in texts]
            space_w = _measure_text(render_font, " ")[0]
            total_w = sum(word_widths) + space_w * (len(texts) - 1)

        x_start = cx - total_w // 2
        slots: dict[int, tuple[int, int]] = {}   # word index -> (x, width)
        x = x_start
        for i, ww in zip(layout, word_widths):
            slots[i] = (x, ww)
            x += ww + space_w

        if pill:
            # Rounded pill behind the whole group, fading in with the first word
            tb = draw.textbbox((cx, base_y), " ".join(texts), font=render_font, anchor="mt")
            size = getattr(render_font, "size", self.font_size)
            pad_x, pad_y = int(size * 0.45), int(size * 0.28)
            box = (x_start - pad_x, tb[1] - pad_y, x_start + total_w + pad_x, tb[3] + pad_y)
            appear = _ease_out_cubic(visible[0][1]) if visible[0][0] == 0 else 1.0
            pc = self.pill_color
            draw.rounded_rectangle(box, radius=(box[3] - box[1]) // 2,
                                   fill=(*pc[:3], int(pc[3] * appear)))

        for i, progress, is_hl in visible:
            word = group["words"][i]
            x, ww = slots[i]
            fill = self.highlight_color if is_hl else self.font_color

            if progress < 1.0:
                # Animate: render at scaled size, paste onto frame
                eased = _ease_out_cubic(progress)
                scale_factor = 0.8 + 0.2 * eased
                alpha_factor = eased
                anim_size = max(12, int(render_font.size * scale_factor)) if hasattr(render_font, 'size') else max(12, int(self.font_size * scale_factor))
                anim_font = _load_font(self.font_path, anim_size)
                aw, ah = _measure_text(anim_font, word)

                # Render word onto a temp image
                tmp = Image.new("RGBA", (aw + self.outline_width * 2 + 10, ah + self.outline_width * 2 + 10), _brand.TRANSPARENT)
                td = ImageDraw.Draw(tmp)
                solid = _brand.MATTE_SOLID
                word_fill = (*fill[:3], int(fill[3] * alpha_factor) if len(fill) > 3 else int(solid * alpha_factor))
                outline_fill = (*self.outline_color[:3], int((self.outline_color[3] if len(self.outline_color) > 3 else solid) * alpha_factor))
                _draw_text_outlined(
                    td,
                    (tmp.width // 2, self.outline_width + 2),
                    word,
                    anim_font,
                    fill=word_fill,
                    outline_color=outline_fill,
                    outline_width=self.outline_width,
                    shadow=self.shadow,
                    shadow_offset=self.shadow_offset,
                    shadow_color=self.shadow_color,
                    anchor="mt",
                )
                # Centre the scaled word at its slot
                dest_x = x + ww // 2 - tmp.width // 2
                dest_y = base_y - (tmp.height - ah) // 2
                img.alpha_composite(tmp, (int(dest_x), int(dest_y)))
            else:
                _draw_text_outlined(
                    draw,
                    (x + ww // 2, base_y),
                    word,
                    render_font,
                    fill=fill,
                    outline_color=self.outline_color,
                    outline_width=self.outline_width,
                    shadow=self.shadow,
                    shadow_offset=self.shadow_offset,
                    shadow_color=self.shadow_color,
                    anchor="mt",
                )

        return img

    # ------------------------------------------------------------------
    # Batch render
    # ------------------------------------------------------------------

    def render_all(
        self,
        words: list[dict],
        output_dir: str,
        keywords: Optional[list[str]] = None,
        total_duration: Optional[float] = None,
    ) -> dict:
        """Render all caption frames as transparent PNGs.

        Files are named ``frame_NNNNN.png`` and form a contiguous sequence from frame 0
        to the last caption frame (or ``total_duration``); frames without a caption are
        blank. FFmpeg's image2 demuxer stops at the first missing number, so a sparse
        sequence would silently drop every caption after the first gap. Old frames in
        ``output_dir`` are removed first.

        Word times must be in the *output* timeline (see CutEngine.remap_words) when the
        captions go on an edited video.

        Args:
            words:          Word list from transcribe.py.
            output_dir:     Directory to write PNGs to (created if missing).
            keywords:       Words to highlight in accent colour.
            total_duration: Video duration in seconds (for metadata only).

        Returns:
            Metadata dict with ``total_frames``, ``caption_frames``, ``groups``, ``output_dir``.
        """
        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)
        for old in out.glob("frame_*.png"):
            old.unlink()

        groups = self.plan_captions(words, keywords)
        if not groups:
            return {
                "total_frames": 0,
                "caption_frames": 0,
                "groups": [],
                "output_dir": str(out),
            }

        # A group's fade-out must not overlap the next group (double text in one spot)
        for a, b in zip(groups, groups[1:]):
            a["frame_end"] = max(a["frame_start"], min(a["frame_end"], b["frame_start"] - 1))

        last_frame = max(g["frame_end"] for g in groups)
        if total_duration:
            last_frame = max(last_frame, int(math.ceil(total_duration * self.fps)))

        caption_frame_count = 0
        rendered_ranges: set[int] = set()

        for gi, group in enumerate(groups):
            for fi in range(group["frame_start"], group["frame_end"] + 1):
                if fi in rendered_ranges:
                    # Frame already rendered by an overlapping group — merge
                    existing = Image.open(out / f"frame_{fi:05d}.png")
                    overlay = self.render_caption_frame(group, fi / self.fps, fi)
                    existing.alpha_composite(overlay)
                    existing.save(out / f"frame_{fi:05d}.png")
                else:
                    img = self.render_caption_frame(group, fi / self.fps, fi)
                    img.save(out / f"frame_{fi:05d}.png")
                    rendered_ranges.add(fi)
                    caption_frame_count += 1

            if (gi + 1) % 10 == 0 or gi == len(groups) - 1:
                print(f"  captions: group {gi + 1}/{len(groups)}", end="\r")

        # Fill gaps so the PNG sequence is contiguous (0 .. last_frame)
        blank = out / "_blank.png"
        Image.new("RGBA", (self.width, self.height), _brand.TRANSPARENT).save(blank)
        for fi in range(0, last_frame + 1):
            if fi not in rendered_ranges:
                shutil.copyfile(blank, out / f"frame_{fi:05d}.png")
        blank.unlink(missing_ok=True)

        print()
        return {
            "total_frames": last_frame,
            "caption_frames": caption_frame_count,
            "groups": groups,
            "output_dir": str(out),
        }

    # ------------------------------------------------------------------
    # FFmpeg integration
    # ------------------------------------------------------------------

    def generate_overlay_filter(
        self, metadata: dict, source_video: str, output_path: str
    ) -> str:
        """Generate an FFmpeg command to overlay the caption PNGs onto video.

        Strategy: render the sparse PNGs into a full transparent video track,
        then overlay it in one pass.  This avoids chaining hundreds of overlays.

        Returns:
            The FFmpeg command string (ready to run via subprocess).
        """
        cap_dir = metadata["output_dir"]
        total = metadata["total_frames"]
        groups = metadata["groups"]

        if not groups:
            return f'ffmpeg -y -i "{source_video}" -c copy "{output_path}"'

        # Step 1: build a transparent video from the sparse PNGs.
        # We write a concat list that holds each frame for 1/fps seconds.
        # For frames with no caption we use a blank transparent PNG.
        blank = Path(cap_dir) / "_blank.png"
        if not blank.exists():
            Image.new("RGBA", (self.width, self.height), _brand.TRANSPARENT).save(blank)

        concat_path = Path(cap_dir) / "_concat.txt"
        lines: list[str] = []
        frame_files = {
            int(p.stem.split("_")[1]): p
            for p in Path(cap_dir).glob("frame_*.png")
        }
        for fi in range(total + 1):
            fp = frame_files.get(fi, blank)
            duration = f"{1 / self.fps:.6f}"
            lines.append(f"file '{fp.as_posix()}'")
            lines.append(f"duration {duration}")

        concat_path.write_text("\n".join(lines), encoding="utf-8")

        caption_track = Path(cap_dir) / "_captions.mov"

        cmd_parts = [
            # Build transparent caption track
            f'ffmpeg -y -f concat -safe 0 -i "{concat_path.as_posix()}"'
            f" -c:v png -pix_fmt rgba -r {self.fps}"
            f' "{caption_track.as_posix()}"',
            # Overlay onto source
            f'ffmpeg -y -i "{source_video}" -i "{caption_track.as_posix()}"'
            f' -filter_complex "[0:v][1:v]overlay=0:0:format=auto"'
            f" -c:v libx264 -crf 16 -preset medium -pix_fmt yuv420p"
            f" -c:a copy"
            f' -movflags +faststart "{output_path}"',
        ]
        return "\n".join(cmd_parts)

    def generate_direct_overlay_cmd(
        self, metadata: dict, source_video: str, output_path: str
    ) -> str:
        """Generate a single FFmpeg command using per-group overlay filters.

        More efficient for a small number of caption groups (< 30).
        For more groups, use ``generate_overlay_filter`` (the two-pass approach).

        Returns:
            FFmpeg command string.
        """
        groups = metadata["groups"]
        cap_dir = metadata["output_dir"]

        if not groups:
            return f'ffmpeg -y -i "{source_video}" -c copy "{output_path}"'

        # For the direct approach, we render one PNG per group (the full-group frame)
        # and overlay each with enable='between(t, start, end)'.
        # This works well for ≤30 groups.
        inputs = [f'-i "{source_video}"']
        overlays: list[str] = []
        prev = "[0:v]"

        for gi, g in enumerate(groups):
            # Render a single "peak" frame showing all words visible
            peak_t = g["word_times"][-1]["end"]
            peak_frame = int(peak_t * self.fps)
            img = self.render_caption_frame(g, peak_t, peak_frame)
            gpath = Path(cap_dir) / f"_group_{gi:03d}.png"
            img.save(gpath)
            inputs.append(f'-i "{gpath.as_posix()}"')
            inp_idx = gi + 1
            out_label = f"[v{gi}]"
            enable = f"enable='between(t,{g['start']:.3f},{g['end']:.3f})'"
            overlays.append(
                f"{prev}[{inp_idx}:v]overlay=0:0:{enable}{out_label}"
            )
            prev = out_label

        filter_str = ";".join(overlays)
        cmd = (
            f"ffmpeg -y {' '.join(inputs)}"
            f' -filter_complex "{filter_str}"'
            f" -map {prev} -map 0:a?"
            f" -c:v libx264 -crf 16 -preset medium -pix_fmt yuv420p"
            f" -c:a copy -movflags +faststart"
            f' "{output_path}"'
        )
        return cmd


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> None:
    ap = argparse.ArgumentParser(
        description="Render word-synced captions as transparent PNG frames."
    )
    ap.add_argument("words_json", help="Path to words JSON from transcribe.py")
    ap.add_argument("output_dir", help="Directory to write caption PNGs")
    ap.add_argument("--mode", default="ai_generated", choices=["ai_generated", "recorded", "motion_graphics"])
    ap.add_argument("--keywords", nargs="*", default=[], help="Words to highlight in accent colour")
    ap.add_argument("--width", type=int, default=1080)
    ap.add_argument("--height", type=int, default=1920)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--font", default=None, help="Path to .ttf/.otf font file")
    ap.add_argument("--font-size", type=int, default=None)
    ap.add_argument("--position", default=None, choices=list(POSITIONS),
                    help="default: lower_third (recorded mode: brand.json recorded_mode.caption_position)")
    ap.add_argument("--style", default=None, choices=list(STYLES),
                    help="default: outline (recorded mode: brand.json recorded_mode.caption_style)")
    ap.add_argument("--highlight", default=None, help="keyword colour #RRGGBB (default: brand accent)")
    ap.add_argument("--font-color", default=None, help="text colour #RRGGBB (default: brand text)")
    ap.add_argument("--source-video", default=None, help="If given, also print the FFmpeg overlay command")
    ap.add_argument("--output-video", default=None, help="Output video path for FFmpeg command")
    a = ap.parse_args()

    data = json.load(open(a.words_json, encoding="utf-8"))
    words = data if isinstance(data, list) else data.get("words", [])
    duration = data.get("duration") if isinstance(data, dict) else None

    try:
        cr = CaptionRenderer(width=a.width, height=a.height, fps=a.fps, mode=a.mode)
    except _brand.BrandMissing as e:
        sys.exit(f"ERROR: {e}")
    cr.configure_style(font_path=a.font, font_size=a.font_size, position=a.position, style=a.style,
                       highlight_color=a.highlight, font_color=a.font_color)

    meta = cr.render_all(words, a.output_dir, keywords=a.keywords or None, total_duration=duration)
    print(f"{meta['caption_frames']} caption frames in {len(meta['groups'])} groups -> {meta['output_dir']}")

    if a.source_video and a.output_video:
        if len(meta["groups"]) <= 30:
            cmd = cr.generate_direct_overlay_cmd(meta, a.source_video, a.output_video)
        else:
            cmd = cr.generate_overlay_filter(meta, a.source_video, a.output_video)
        print(f"\nFFmpeg overlay command:\n{cmd}")


if __name__ == "__main__":
    main()
