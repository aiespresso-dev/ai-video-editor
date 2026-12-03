#!/usr/bin/env python3
"""Brand settings for every script of the video-editing skill: one place, read from brand.json.

No script carries its own brand colours, logo paths or avatar / voice settings any more; they all
call `brand.load()`. The file lives at <skill>/brand.json (the environment variable VIDEO_BRAND_JSON
points somewhere else, e.g. a test copy). If it is missing or invalid, `load()` raises BrandMissing,
whose message says to run the brand onboarding in SKILL.md section 1.

    import brand
    b = brand.load()
    b.hex("accent")            -> "#6366F1"
    b.rgb("background")        -> (13, 15, 26)
    b.rgba("cards", 0.75)      -> (26, 29, 46, 191)
    b.css("accent", 0.18)      -> "rgba(99,102,241,0.18)"
    b.ffmpeg("background")     -> "0x0D0F1A"
    b.pipeline_mode("ai")      -> "ai_generated"
    b.logo("primary", project_dir) -> absolute path
    b.ai["heygen_avatar_id"], b.fonts["heading"], b.recorded["caption_style"]

Colour names are the four brand colours (background, cards, accent, text) plus these DERIVED tokens,
all computed from the brand colours so a new brand never needs extra keys:

    mix(a, b, t)   = a + (b - a) * t            per channel, rounded       (t = 0 -> a, t = 1 -> b)
    lighten(c, t)  = c + (255 - c) * t          move toward full brightness
    darken(c, t)   = c * (1 - t)                move toward zero

    border      = mix(cards, text, 0.075)       card edge, a touch lighter than the card
    muted       = mix(background, text, 0.64)   secondary text  (= text at 64 % over the background)
    faint       = mix(background, text, 0.40)   hints / placeholders (= text at 40 %)
    panel       = mix(background, cards, 0.60)  surface between background and card
    highlight   = lighten(accent, 0.45)         light accent for text on dark surfaces
    accent_dark = darken(accent, 0.15)          pressed / hover accent
    shadow      = darken(background, 0.60)      caption outline and drop shadow, sheet backdrop

On the AI Espresso brand (#0D0F1A / #1A1D2E / #6366F1 / #FFFFFF) this gives border #2A2D3D,
muted #A3A4A8, faint #6E6F76, panel #151726, highlight #A9ABF7, accent_dark #5457CD,
shadow #080910 - close to the hand-picked values used before brand.json existed.

The only colour values allowed outside brand.json are the TECHNICAL constants below (alpha-matte
levels, the fully transparent pixel, FFmpeg's black filler / letterbox source, the UI error red).

CLI:
    python scripts/brand.py show              Brand loaded: <name>, <mode> mode, accent <accent>
    python scripts/brand.py validate          exit 1 and list the problems if brand.json is invalid
    python scripts/brand.py colors <image>    suggest a "colors" block from a screenshot (needs Pillow;
                                              prints JSON to paste, never writes brand.json)
"""
from __future__ import annotations

import json
import os
import pathlib
import re
import sys

SKILL_DIR = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_PATH = SKILL_DIR / "brand.json"
ENV_VAR = "VIDEO_BRAND_JSON"
ONBOARDING_HINT = "Run the brand onboarding in SKILL.md section 1 to create it."

# --------------------------------------------------------------------- TECHNICAL constants (exceptions)
# Not brand colours. These are the only colour-like literals allowed in scripts/*.py.
TRANSPARENT = (0, 0, 0, 0)     # empty RGBA pixel for caption / overlay canvases
MATTE_CLEAR = 0                # alpha-matte level: fully see-through
MATTE_SOLID = 255              # alpha-matte level: fully opaque
FFMPEG_BLACK = "black"         # FFmpeg lavfi filler frame (pause filler, letterbox source)
LETTERBOX = "#000000"          # letterbox behind a <video> element in the review page
UI_DANGER = "#EF4444"          # error / delete red in the review page (a UI state, not a brand colour)

BASE_COLORS = ("background", "cards", "accent", "text")
MODES = ("recorded", "ai", "both")
PIPELINE_MODES = {"recorded": "recorded", "ai": "ai_generated", "ai_generated": "ai_generated",
                  "motion_graphics": "motion_graphics"}
CAPTION_STYLES = ("white_pill", "outline")
CAPTION_POSITIONS = ("bottom_third", "lower_third", "center", "split_line")
AVATAR_OUTPUTS = ("webm_transparent", "mp4_color")
_HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")


class BrandMissing(Exception):
    """brand.json is missing or unusable. The message tells the caller to run the onboarding."""


class BrandInvalid(BrandMissing):
    """brand.json exists but fails validation. `.problems` lists every issue."""

    def __init__(self, path, problems):
        self.path, self.problems = path, list(problems)
        super().__init__(f"{path} is invalid:\n  - " + "\n  - ".join(self.problems) + f"\n{ONBOARDING_HINT}")


class BrandModeChoice(ValueError):
    """brand.json mode is 'both' and no explicit pipeline mode was given."""


# ---------------------------------------------------------------------------------- colour maths
def to_rgb(c) -> tuple:
    """'#RRGGBB' or an (r, g, b[, a]) tuple -> (r, g, b)."""
    if isinstance(c, str):
        h = c.lstrip("#")
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    return tuple(int(v) for v in c[:3])


def to_hex(c) -> str:
    return "#" + "".join(f"{v:02X}" for v in to_rgb(c))


def _half_up(x: float) -> int:
    """Round half up, like JavaScript's Math.round (Python's round() rounds .5 to even). Keeps the
    derived colours identical to remotion/src/brand.ts."""
    return int(x + 0.5)


def mix(a, b, t: float) -> tuple:
    """a + (b - a) * t per channel (a, b: hex or rgb)."""
    a, b = to_rgb(a), to_rgb(b)
    return tuple(_half_up(a[i] + (b[i] - a[i]) * t) for i in range(3))


def lighten(c, t: float) -> tuple:
    return tuple(_half_up(v + (MATTE_SOLID - v) * t) for v in to_rgb(c))


def darken(c, t: float) -> tuple:
    return tuple(_half_up(v * (1 - t)) for v in to_rgb(c))


def _luminance(c) -> float:
    r, g, b = to_rgb(c)
    return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255


DERIVED = {
    "border": lambda c: mix(c["cards"], c["text"], 0.075),
    "muted": lambda c: mix(c["background"], c["text"], 0.64),
    "faint": lambda c: mix(c["background"], c["text"], 0.40),
    "panel": lambda c: mix(c["background"], c["cards"], 0.60),
    "highlight": lambda c: lighten(c["accent"], 0.45),
    "accent_dark": lambda c: darken(c["accent"], 0.15),
    "shadow": lambda c: darken(c["background"], 0.60),
}


# ------------------------------------------------------------------------------------ validation
def validate(data) -> list:
    """Return a list of problems (empty = valid)."""
    p = []
    if not isinstance(data, dict):
        return ["top level must be a JSON object"]
    if not isinstance(data.get("name"), str) or not data["name"].strip():
        p.append("name: missing (the brand name, e.g. \"AI Espresso\")")
    mode = data.get("mode")
    if mode not in MODES:
        p.append(f"mode: {mode!r} must be one of {', '.join(MODES)}")
    colors = data.get("colors")
    if not isinstance(colors, dict):
        p.append("colors: missing (background / cards / accent / text as #RRGGBB)")
    else:
        for k in BASE_COLORS:
            v = colors.get(k)
            if not (isinstance(v, str) and _HEX.match(v)):
                p.append(f"colors.{k}: {v!r} is not a #RRGGBB hex colour")
    logos = data.get("logos")
    if not isinstance(logos, dict) or not isinstance(logos.get("primary"), str) or not logos["primary"]:
        p.append("logos.primary: missing (path relative to the project folder, e.g. \"Raw/brand/logo.png\")")
    else:
        for k, v in logos.items():
            if not isinstance(v, str) or not v:
                p.append(f"logos.{k}: must be a non-empty path")
            elif pathlib.PureWindowsPath(v).is_absolute() or pathlib.PurePosixPath(v).is_absolute():
                p.append(f"logos.{k}: {v!r} must be relative to the project folder")
    fonts = data.get("fonts")
    if not isinstance(fonts, dict) or not all(isinstance(fonts.get(k), str) and fonts[k] for k in ("heading", "body")):
        p.append("fonts: needs heading and body font names")
    if mode in ("recorded", "both"):
        rm = data.get("recorded_mode")
        if not isinstance(rm, dict):
            p.append("recorded_mode: missing (needed for mode recorded / both)")
        else:
            if rm.get("caption_style") not in CAPTION_STYLES:
                p.append(f"recorded_mode.caption_style: {rm.get('caption_style')!r} must be one of {', '.join(CAPTION_STYLES)}")
            if rm.get("caption_position") not in CAPTION_POSITIONS:
                p.append(f"recorded_mode.caption_position: {rm.get('caption_position')!r} must be one of {', '.join(CAPTION_POSITIONS)}")
    if mode in ("ai", "both"):
        am = data.get("ai_mode")
        if not isinstance(am, dict):
            p.append("ai_mode: missing (needed for mode ai / both)")
        else:
            for k in ("avatar_tool", "heygen_avatar_id", "voice_tool", "voice_id", "voice_name"):
                if not isinstance(am.get(k), str) or not am[k]:
                    p.append(f"ai_mode.{k}: missing")
            if am.get("avatar_output") not in AVATAR_OUTPUTS:
                p.append(f"ai_mode.avatar_output: {am.get('avatar_output')!r} must be one of {', '.join(AVATAR_OUTPUTS)}")
    return p


# ----------------------------------------------------------------------------------------- Brand
class Brand:
    def __init__(self, data: dict, path: pathlib.Path):
        self.data, self.path = data, path
        self.name: str = data["name"]
        self.mode: str = data["mode"]
        self.colors: dict = {k: data["colors"][k].upper() for k in BASE_COLORS}
        self.tokens: dict = {**self.colors, **{k: to_hex(f(self.colors)) for k, f in DERIVED.items()}}

    def __repr__(self):
        return f"Brand({self.name!r}, mode={self.mode!r}, path={str(self.path)!r})"

    # colours ------------------------------------------------------------------------------------
    def hex(self, name: str) -> str:
        """'#RRGGBB' for a brand colour or a derived token."""
        try:
            return self.tokens[name]
        except KeyError:
            raise KeyError(f"unknown brand colour {name!r}; use one of {', '.join(self.tokens)}") from None

    def rgb(self, name: str) -> tuple:
        return to_rgb(self.hex(name))

    def rgba(self, name: str, alpha: float = 1.0) -> tuple:
        """(r, g, b, a) with a = alpha (0..1) scaled to 0..255."""
        return (*self.rgb(name), round(MATTE_SOLID * alpha))

    def css(self, name: str, alpha: float = None) -> str:
        """CSS value: '#RRGGBB', or 'rgba(r,g,b,a)' when alpha is given."""
        if alpha is None:
            return self.hex(name)
        r, g, b = self.rgb(name)
        return f"rgba({r},{g},{b},{alpha:g})"

    def ffmpeg(self, name: str) -> str:
        """FFmpeg colour syntax '0xRRGGBB'."""
        return "0x" + self.hex(name)[1:]

    # modes --------------------------------------------------------------------------------------
    def pipeline_mode(self, choice: str = None) -> str:
        """Pipeline mode for composer / cut engine / captions / audio.

        An explicit choice wins ('ai' is accepted for 'ai_generated'). Without one: recorded ->
        'recorded', ai -> 'ai_generated', both -> BrandModeChoice (the caller must pick).
        """
        if choice:
            if choice not in PIPELINE_MODES:
                raise ValueError(f"unknown mode {choice!r}; use ai_generated (or ai), recorded or motion_graphics")
            return PIPELINE_MODES[choice]
        if self.mode == "both":
            raise BrandModeChoice("pass --mode ai_generated or --mode recorded: brand.json mode is 'both'")
        return PIPELINE_MODES[self.mode]

    # settings -----------------------------------------------------------------------------------
    @property
    def ai(self) -> dict:
        """ai_mode settings: avatar_tool, heygen_avatar_id, voice_tool, voice_id, voice_name, avatar_output."""
        am = self.data.get("ai_mode")
        if not isinstance(am, dict):
            raise BrandMissing(f"{self.path} has no ai_mode block (mode is {self.mode!r}). {ONBOARDING_HINT}")
        return dict(am)

    @property
    def recorded(self) -> dict:
        """recorded_mode settings: caption_style, caption_position."""
        rm = self.data.get("recorded_mode")
        if not isinstance(rm, dict):
            raise BrandMissing(f"{self.path} has no recorded_mode block (mode is {self.mode!r}). {ONBOARDING_HINT}")
        return dict(rm)

    @property
    def fonts(self) -> dict:
        """{'heading': name, 'body': name}."""
        return dict(self.data["fonts"])

    def logo(self, name: str, project_dir) -> str:
        """Absolute path of logos.<name>, resolved against the project folder."""
        logos = self.data.get("logos", {})
        if name not in logos:
            raise KeyError(f"brand.json has no logos.{name}; it has {', '.join(logos) or 'none'}")
        p = (pathlib.Path(project_dir) / logos[name]).resolve()
        if not p.exists():
            raise FileNotFoundError(f"logos.{name} -> {p} does not exist (paths are relative to the project folder)")
        return str(p)


def brand_path(path=None) -> pathlib.Path:
    return pathlib.Path(path or os.environ.get(ENV_VAR) or DEFAULT_PATH).resolve()


def load(path=None) -> Brand:
    """Load and validate brand.json (path > $VIDEO_BRAND_JSON > <skill>/brand.json)."""
    p = brand_path(path)
    if not p.is_file():
        raise BrandMissing(f"No brand file at {p}. {ONBOARDING_HINT}")
    try:
        data = json.loads(p.read_text(encoding="utf-8-sig"))   # -sig: Notepad / PowerShell add a BOM
    except (OSError, ValueError) as e:
        raise BrandMissing(f"{p} could not be read as JSON ({e}). {ONBOARDING_HINT}") from None
    problems = validate(data)
    if problems:
        raise BrandInvalid(p, problems)
    return Brand(data, p)


# ------------------------------------------------------------------------- colours from a screenshot
def suggest_colors(image_path) -> dict:
    """Suggest background / cards / accent / text from a screenshot.

    Quantise into 16 levels per channel (4096 bins, each bin = the mean of its pixels), then:
    background = darkest of the dominant colours (>= 5 % of pixels); cards = the most common other
    colour slightly lighter than the background; accent = the most saturated (saturation x value)
    colour that covers at least 0.2 %; text = the brightest near-white colour present (>= 0.05 %),
    otherwise the colour with the strongest contrast against the background.
    (Median-cut quantising was tried first: it averages small saturated areas such as buttons
    into grey, so the accent came out dull.)
    """
    import colorsys
    from PIL import Image

    img = Image.open(image_path).convert("RGB")
    img.thumbnail((480, 480))
    bins = {}
    for px in img.getdata():
        s = bins.setdefault(tuple(v >> 4 for v in px), [0, 0, 0, 0])
        s[0] += 1; s[1] += px[0]; s[2] += px[1]; s[3] += px[2]
    total = img.width * img.height
    cols = sorted(((n / total, (round(r / n), round(g / n), round(b / n))) for n, r, g, b in bins.values()),
                  reverse=True)

    dominant = [c for share, c in cols if share >= 0.05] or [cols[0][1]]
    bg = min(dominant, key=_luminance)
    bl = _luminance(bg)

    def sat(c):
        h, s, v = colorsys.rgb_to_hsv(*(x / 255 for x in c))
        return s * v

    cards_c = [c for share, c in cols if share >= 0.01 and c != bg and 0.01 < _luminance(c) - bl < 0.2 and sat(c) < 0.5]
    cards = cards_c[0] if cards_c else lighten(bg, 0.06)
    accent_c = [c for share, c in cols if share >= 0.002 and c not in (bg, cards)]
    accent = max(accent_c, key=sat) if accent_c else lighten(bg, 0.5)
    whites = [c for share, c in cols if share >= 0.0005 and _luminance(c) > 0.85 and min(c) > 200]
    if whites:
        text = max(whites, key=_luminance)
    else:
        text = max((c for _, c in cols), key=lambda c: abs(_luminance(c) - bl))
    return {"background": to_hex(bg), "cards": to_hex(cards), "accent": to_hex(accent), "text": to_hex(text)}


# ------------------------------------------------------------------------------------------- CLI
def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Brand settings (brand.json) for the video-editing skill.")
    ap.add_argument("--brand", default=None, help=f"brand.json path (default ${ENV_VAR} or {DEFAULT_PATH})")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("show", help="one-line summary of the loaded brand")
    sub.add_parser("validate", help="check brand.json; exit 1 with the problems if invalid")
    co = sub.add_parser("colors", help="suggest a colors block from a screenshot (prints JSON, writes nothing)")
    co.add_argument("image")
    a = ap.parse_args(argv)

    if a.cmd == "colors":
        try:
            sug = suggest_colors(a.image)
        except ImportError:
            print("Pillow is needed for 'colors': pip install Pillow", file=sys.stderr)
            return 1
        print('"colors": ' + json.dumps(sug, indent=2))
        return 0
    try:
        b = load(a.brand)
    except BrandInvalid as e:
        print(f"INVALID {e.path}", file=sys.stderr)
        for msg in e.problems:
            print(f"  - {msg}", file=sys.stderr)
        print(ONBOARDING_HINT, file=sys.stderr)
        return 1
    except BrandMissing as e:
        print(f"MISSING {e}", file=sys.stderr)
        return 1
    if a.cmd == "show":
        print(f"Brand loaded: {b.name}, {b.mode} mode, accent {b.hex('accent')}")
    else:
        print(f"OK {b.path}")
        for k, v in b.tokens.items():
            print(f"  {k:<12} {v}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
