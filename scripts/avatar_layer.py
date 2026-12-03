#!/usr/bin/env python3
"""Transparent avatar layer: the HeyGen request that produces it and the FFmpeg side that uses it.

The avatar is generated as a WebM with an alpha channel (HeyGen `outputFormat: "webm"`), so it can
sit on the brand background, on a Remotion scene or on any other footage. This module is the single
place that knows how to ask for that clip and how to decode it.

Avatar id, output type and background colour come from brand.json (see brand.py):
ai_mode.heygen_avatar_id is the default --avatar-id; ai_mode.avatar_output "webm_transparent" asks
for a WebM with alpha, "mp4_color" for an MP4 with the background removed and replaced by the brand
background colour (--opaque forces the MP4 variant); flatten's default background is the brand
background.

Why a module: FFmpeg's built-in vp8/vp9 decoders can drop the alpha plane of a WebM without any
warning (the clip then shows up on black). The alpha is only guaranteed with the libvpx decoder,
which must be named BEFORE `-i`. Always build the input with `input_args()`:

    from avatar_layer import input_args
    cmd = ["ffmpeg", *input_args("avatar.webm"), "-i", "scene.mp4",
           "-filter_complex", "[1:v][0:v]overlay=0:0:format=auto", ...]

CLI:
    python avatar_layer.py request --layout full|split [--avatar-id ID] --audio-asset-id ID [--title T] [--aspect 9:16] [--opaque]
    python avatar_layer.py check   avatar.webm
    python avatar_layer.py flatten avatar.webm out.mp4 [--bg "#RRGGBB" | --bg scene.mp4 | --bg still.png]
"""
import argparse
import json
import pathlib
import subprocess
import sys

try:
    import brand as _brand
except ImportError:
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import brand as _brand

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp"}
ALPHA_PIX_FMTS = ("yuva", "rgba", "bgra", "argb", "abgr", "gbrap", "ya8", "ya16")
LIBVPX = {"vp9": "libvpx-vp9", "vp8": "libvpx"}


# ------------------------------------------------------------------------------- HeyGen request
def heygen_request(layout: str, avatar_id: str = None, audio_asset_id: str = None, audio_url: str = None,
                   script: str = None, voice_id: str = None, title: str = None,
                   aspect_ratio: str = "9:16", resolution: str = "1080p",
                   transparent: bool = None, bg: str = None, brand=None) -> dict:
    """Arguments for the HeyGen MCP tool `create_video_from_avatar`.

    layout is required, with no default:
    "full"  (full-screen talking head): ordinary MP4 with the avatar's own background. Neither
            `removeBackground` nor `background` is sent; passing transparent or bg raises ValueError.
    "split" (avatar over motion graphics or footage): background removed, see transparent below.

    avatar_id None -> brand.json ai_mode.heygen_avatar_id.
    transparent None -> brand.json ai_mode.avatar_output ("webm_transparent" -> True, "mp4_color" -> False).
    transparent=True: WebM with alpha. HeyGen removes the background itself and REJECTS the request
    if `background` is also sent, so neither `background` nor `removeBackground` is included.
    transparent=False: MP4 with the background removed and replaced by a flat colour
    (bg, default the brand background).
    voice_id is only used with `script` (HeyGen's own TTS); it is not defaulted from brand.json,
    whose voice_id belongs to ai_mode.voice_tool (ElevenLabs) - send that audio as an asset instead.
    """
    if layout not in ("full", "split"):
        raise ValueError(f'layout must be "full" or "split", not {layout!r}')
    keep_background = layout == "full"
    if keep_background and (transparent is not None or bg):
        raise ValueError("a full-screen segment keeps its original background: no transparency or colour")
    sources = [s for s in (audio_asset_id, audio_url, script) if s]
    if len(sources) != 1:
        raise ValueError("give exactly one of audio_asset_id, audio_url or script")
    if keep_background:
        transparent = False
    if avatar_id is None or transparent is None or (bg is None and transparent is not True and not keep_background):
        b = brand or _brand.load()
        if avatar_id is None:
            avatar_id = b.ai["heygen_avatar_id"]
        if transparent is None:
            transparent = b.ai["avatar_output"] == "webm_transparent"
        if bg is None:
            bg = b.hex("background")
    req = {"avatarId": avatar_id, "aspectRatio": aspect_ratio, "resolution": resolution, "fit": "cover"}
    if audio_asset_id:
        req["audioAssetId"] = audio_asset_id
    elif audio_url:
        req["audioUrl"] = audio_url
    else:
        req["script"] = script
        if voice_id:
            req["voiceId"] = voice_id
    if title:
        req["title"] = title
    if keep_background:
        req["outputFormat"] = "mp4"
    elif transparent:
        req["outputFormat"] = "webm"
    else:
        req["outputFormat"] = "mp4"
        req["removeBackground"] = True
        req["background"] = {"type": "color", "value": bg}
    return req


# ------------------------------------------------------------------------------------- decoding
def _probe(path) -> dict:
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                        "-show_entries", "stream=codec_name,pix_fmt,width,height:stream_tags",
                        "-of", "json", str(path)], capture_output=True, text=True, timeout=30)
    if r.returncode:
        raise RuntimeError(f"ffprobe failed on {path}: {r.stderr.strip()}")
    streams = json.loads(r.stdout).get("streams") or [{}]
    return streams[0]


def _libvpx_decoders() -> set:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-decoders"], capture_output=True, text=True, timeout=30)
    return {name for name in LIBVPX.values() if f" {name} " in r.stdout}


def has_alpha(path) -> bool:
    """True if the first video stream carries an alpha channel (VP8/VP9 WebM, ProRes 4444, PNG...)."""
    s = _probe(path)
    tags = {k.lower(): str(v) for k, v in (s.get("tags") or {}).items()}
    if s.get("codec_name") in LIBVPX and tags.get("alpha_mode") == "1":
        return True
    return str(s.get("pix_fmt", "")).startswith(ALPHA_PIX_FMTS)


def input_args(path) -> list:
    """FFmpeg input arguments for a clip, with the alpha-safe decoder for a transparent WebM.

    Returns ["-i", path] for ordinary footage, so it is safe to use for every input.
    """
    s = _probe(path)
    codec = s.get("codec_name")
    tags = {k.lower(): str(v) for k, v in (s.get("tags") or {}).items()}
    if codec in LIBVPX and tags.get("alpha_mode") == "1":
        if LIBVPX[codec] not in _libvpx_decoders():
            raise RuntimeError(f"{path} has an alpha channel but this FFmpeg has no {LIBVPX[codec]} "
                               "decoder; install a full build (e.g. winget install Gyan.FFmpeg).")
        return ["-c:v", LIBVPX[codec], "-i", str(path)]
    return ["-i", str(path)]


def alpha_stats(path, samples: int = 6) -> dict:
    """Decode a few frames and measure the alpha plane: share of transparent / opaque pixels."""
    if not has_alpha(path):
        return {"alpha": False, "transparent": 0.0, "opaque": 1.0}
    r = subprocess.run(["ffmpeg", "-v", "error", *input_args(path),
                        "-vf", f"fps=1,alphaextract,scale=96:96,format=gray", "-frames:v", str(samples),
                        "-f", "rawvideo", "-"], capture_output=True, timeout=300)
    px = r.stdout
    if r.returncode or not px:
        raise RuntimeError(f"could not read the alpha plane of {path}: {r.stderr.decode(errors='replace')[-400:]}")
    return {"alpha": True,
            "transparent": sum(1 for b in px if b < 16) / len(px),
            "opaque": sum(1 for b in px if b > 239) / len(px)}


def check(path) -> dict:
    """Raise unless the clip is a usable transparent avatar (some see-through, some solid pixels)."""
    st = alpha_stats(path)
    if not st["alpha"]:
        raise RuntimeError(f"{path}: no alpha channel. Generate it with outputFormat 'webm' "
                           "(see heygen_request) or run HeyGen create_background_removal on it.")
    if st["transparent"] < 0.05:
        raise RuntimeError(f"{path}: alpha channel is present but {st['transparent']:.1%} of it is "
                           "transparent - the background was not removed.")
    if st["opaque"] < 0.03:
        raise RuntimeError(f"{path}: alpha channel is almost fully transparent - no avatar in it.")
    return st


# ---------------------------------------------------------------------------------- compositing
def ff_color(hex_color: str) -> str:
    return "0x" + hex_color.lstrip("#")


def is_color(bg: str) -> bool:
    h = str(bg).lstrip("#")
    return len(h) == 6 and all(c in "0123456789abcdefABCDEF" for c in h)


def background(bg: str, width: int, height: int, fps: float, input_index: int, label: str = "bg"):
    """(extra_input_args, filter) for a full-frame background that never ends.

    bg is a hex colour, a still image or a video (looped). The filter writes [label].
    """
    if is_color(bg):
        return [], f"color=c={ff_color(bg)}:s={width}x{height}:r={fps},format=yuv420p[{label}]"
    p = pathlib.Path(bg)
    if not p.exists():
        raise FileNotFoundError(f"background not found: {bg}")
    loop = ["-loop", "1"] if p.suffix.lower() in IMAGE_EXT else ["-stream_loop", "-1"]
    return ([*loop, "-i", str(p)],
            f"[{input_index}:v]fps={fps},scale={width}:{height}:force_original_aspect_ratio=increase,"
            f"crop={width}:{height},setsar=1,format=yuv420p[{label}]")


def flatten(src, out, bg: str = None, width: int = None, height: int = None, fps: float = 30,
            crf: int = 14) -> str:
    """Put a transparent avatar on a colour, still or video and write an ordinary H.264 MP4.

    bg None -> the brand background colour from brand.json.
    """
    if bg is None:
        bg = _brand.load().hex("background")
    check(src)
    s = _probe(src)
    width, height = width or int(s["width"]), height or int(s["height"])
    bg_in, bg_f = background(bg, width, height, fps, input_index=1)
    graph = (f"{bg_f};[0:v]fps={fps},scale={width}:{height}:force_original_aspect_ratio=increase,"
             f"crop={width}:{height},setsar=1[fg];[bg][fg]overlay=0:0:shortest=1:format=auto,format=yuv420p[v]")
    cmd = ["ffmpeg", "-v", "error", "-y", *input_args(src), *bg_in, "-filter_complex", graph,
           "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-crf", str(crf), "-preset", "medium",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
           "-movflags", "+faststart", str(out)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    if r.returncode:
        raise RuntimeError(f"FFmpeg failed (flatten): {r.stderr[-800:]}")
    return str(out)


# ------------------------------------------------------------------------------------------ CLI
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    rq = sub.add_parser("request", help="print the HeyGen create_video_from_avatar arguments")
    rq.add_argument("--layout", required=True, choices=("full", "split"),
                    help="full: full-screen avatar, MP4 with its original background; "
                         "split: avatar over graphics, background removed")
    rq.add_argument("--avatar-id", default=None, help="default: brand.json ai_mode.heygen_avatar_id")
    rq.add_argument("--audio-asset-id")
    rq.add_argument("--audio-url")
    rq.add_argument("--script")
    rq.add_argument("--voice-id")
    rq.add_argument("--title")
    rq.add_argument("--aspect", default="9:16")
    rq.add_argument("--resolution", default="1080p")
    rq.add_argument("--opaque", action="store_true",
                    help="split only: MP4 on a flat colour instead of WebM alpha (default: brand.json ai_mode.avatar_output)")
    rq.add_argument("--bg", default=None, help="split only: colour for the --opaque variant (default: brand background)")

    ck = sub.add_parser("check", help="verify a clip is a usable transparent avatar")
    ck.add_argument("clip")

    fl = sub.add_parser("flatten", help="composite a transparent avatar onto a colour / image / video")
    fl.add_argument("clip")
    fl.add_argument("out")
    fl.add_argument("--bg", default=None, help="hex colour, image or video (default: brand background)")
    fl.add_argument("--fps", type=float, default=30)

    a = ap.parse_args()
    try:
        if a.cmd == "request":
            print(json.dumps(heygen_request(a.layout, a.avatar_id, a.audio_asset_id, a.audio_url, a.script, a.voice_id,
                                            a.title, a.aspect, a.resolution, False if a.opaque else None,
                                            a.bg), indent=2))
        elif a.cmd == "check":
            st = check(a.clip)
            print(f"OK  {a.clip}: {st['transparent']:.0%} transparent, {st['opaque']:.0%} opaque")
            print("    input args:", " ".join(input_args(a.clip)[:-1]), "<clip>")
        else:
            print("saved", flatten(a.clip, a.out, a.bg, fps=a.fps))
    except (RuntimeError, ValueError, FileNotFoundError, _brand.BrandMissing) as e:
        sys.exit(f"ERROR: {e}")


if __name__ == "__main__":
    main()
