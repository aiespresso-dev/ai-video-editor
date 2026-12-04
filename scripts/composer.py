#!/usr/bin/env python3
"""Composition engine and project orchestrator for the video-editing skill.

This is the main entry point that ties together the cut engine, caption renderer,
and audio mixer into a complete editing pipeline. It manages the multi-track
FFmpeg filter graph and produces the final rendered video.

Usage:
    python composer.py <project_dir> [--mode ai_generated|ai|recorded|motion_graphics]

--mode defaults to brand.json's mode (recorded -> recorded, ai -> ai_generated); a brand in
'both' mode needs an explicit --mode. Colours, avatar background and caption style come from
brand.json (see brand.py).

The project directory should contain:
    Raw/footage/     main footage clips
    Raw/broll/       b-roll clips (not joined into the main cut)
    Raw/references/  reference reels (optional)
    Raw/music/       SFX and music (optional)
    Raw/brand/       logo files named in brand.json, fonts (optional)
    Edit/            everything the skill creates (avatar/, work/, captions/, versions/)
In AI mode, the clips in Edit/avatar/ are the main footage when Raw/footage/ has none.
"""
import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from typing import Optional


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class MediaInfo:
    """Metadata for a media file."""
    path: pathlib.Path
    duration: float = 0.0
    width: int = 0
    height: int = 0
    fps: float = 30.0
    has_video: bool = False
    has_audio: bool = False
    codec_video: str = ""
    codec_audio: str = ""
    rotation: int = 0


@dataclass
class Segment:
    """A timed segment in the timeline."""
    start: float          # timeline position (seconds)
    end: float            # timeline end (seconds)
    source_path: str      # source file
    source_in: float      # in-point in source (seconds)
    source_out: float     # out-point in source (seconds)
    track: str = "V1"     # track assignment
    label: str = ""       # descriptive label
    scale: float = 100.0  # zoom level (100 = no zoom)
    opacity: float = 1.0  # 0-1


@dataclass
class Timeline:
    """Multi-track timeline for composition."""
    duration: float = 0.0
    fps: int = 30
    width: int = 1080
    height: int = 1920
    video_tracks: dict = field(default_factory=lambda: {"V1": [], "V2": [], "V3": []})
    audio_tracks: dict = field(default_factory=lambda: {"A1": [], "A2": [], "A3": []})

    def add_video_segment(self, segment: Segment, track: str = "V1"):
        if track not in self.video_tracks:
            self.video_tracks[track] = []
        self.video_tracks[track].append(segment)

    def add_audio_segment(self, segment: Segment, track: str = "A1"):
        if track not in self.audio_tracks:
            self.audio_tracks[track] = []
        self.audio_tracks[track].append(segment)

    def get_all_segments(self) -> list:
        all_segs = []
        for track, segs in {**self.video_tracks, **self.audio_tracks}.items():
            for s in segs:
                s.track = track
                all_segs.append(s)
        return sorted(all_segs, key=lambda s: s.start)

    def to_json(self, path: str):
        """Export timeline as JSON for inspection/debugging."""
        data = {
            "duration": self.duration,
            "fps": self.fps,
            "width": self.width,
            "height": self.height,
            "video_tracks": {
                k: [{"start": s.start, "end": s.end, "source": s.source_path,
                     "source_in": s.source_in, "source_out": s.source_out,
                     "label": s.label, "scale": s.scale} for s in v]
                for k, v in self.video_tracks.items()
            },
            "audio_tracks": {
                k: [{"start": s.start, "end": s.end, "source": s.source_path,
                     "source_in": s.source_in, "source_out": s.source_out,
                     "label": s.label} for s in v]
                for k, v in self.audio_tracks.items()
            }
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Utility: FFmpeg helpers
# ---------------------------------------------------------------------------

def probe_media(path: str) -> MediaInfo:
    """Probe a media file and return its metadata."""
    p = pathlib.Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Media file not found: {path}")

    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels",
        "-show_entries", "format=duration",
        "-show_entries", "stream_side_data=rotation",
        "-of", "json", str(p)
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if result.returncode != 0:
        raise RuntimeError(f"ffprobe failed on {path}: {result.stderr}")

    data = json.loads(result.stdout)
    info = MediaInfo(path=p)
    info.duration = float(data.get("format", {}).get("duration", 0) or 0)

    for stream in data.get("streams", []):
        if stream.get("codec_type") == "video":
            info.has_video = True
            info.width = int(stream.get("width", 0))
            info.height = int(stream.get("height", 0))
            info.codec_video = stream.get("codec_name", "")
            # Parse frame rate (e.g., "30/1" or "30000/1001")
            fps_str = stream.get("r_frame_rate", "30/1")
            if "/" in fps_str:
                num, den = fps_str.split("/")
                info.fps = float(num) / float(den) if float(den) > 0 else 30.0
            else:
                info.fps = float(fps_str)
            # Check rotation
            for sd in stream.get("side_data_list", []):
                if "rotation" in sd:
                    info.rotation = abs(int(sd["rotation"]))
        elif stream.get("codec_type") == "audio":
            info.has_audio = True
            info.codec_audio = stream.get("codec_name", "")

    return info


def run_ffmpeg(cmd: list, description: str = "", timeout: int = 300) -> subprocess.CompletedProcess:
    """Run an FFmpeg command with error handling."""
    full_cmd = ["ffmpeg", "-v", "error", "-y"] + cmd
    result = subprocess.run(full_cmd, capture_output=True, text=True, timeout=timeout)
    if result.returncode != 0:
        err_msg = f"FFmpeg failed"
        if description:
            err_msg += f" ({description})"
        err_msg += f": {result.stderr[:500]}"
        raise RuntimeError(err_msg)
    return result


def _avatar_layer():
    """The avatar_layer module (transparent-avatar decoding and backgrounds)."""
    try:
        import avatar_layer
    except ImportError:
        sys.path.insert(0, str(pathlib.Path(__file__).parent))
        import avatar_layer
    return avatar_layer


def _brand():
    """The brand module (brand.json loader)."""
    try:
        import brand
    except ImportError:
        sys.path.insert(0, str(pathlib.Path(__file__).parent))
        import brand
    return brand


def extract_audio(video_path: str, output_path: str, sample_rate: int = 16000, mono: bool = True) -> str:
    """Extract audio from video for analysis."""
    cmd = ["-i", str(video_path), "-vn"]
    if mono:
        cmd += ["-ac", "1"]
    cmd += ["-ar", str(sample_rate), str(output_path)]
    run_ffmpeg(cmd, "extract audio")
    return output_path


def make_contact_sheet(video_path: str, output_path: str, fps: Optional[float] = None,
                       thumb_width: int = 180, cols: int = 8, rows: int = 6) -> str:
    """Create a single-image contact sheet of video frames.

    By default the sample rate is chosen so the whole video fits in one cols x rows
    sheet (a fixed 1 fps overflowed after 48 s and wrote two files to one name).
    """
    if fps is None:
        dur = probe_media(str(video_path)).duration or 1.0
        fps = (cols * rows) / dur
    cmd = [
        "-i", str(video_path),
        "-vf", f"fps={fps:.5f},scale={thumb_width}:-2,tile={cols}x{rows}",
        "-frames:v", "1", "-update", "1",
        str(output_path)
    ]
    run_ffmpeg(cmd, "contact sheet")
    return output_path


def extract_frames(video_path: str, output_dir: str, fps: float = 1.0,
                   scale_width: int = 270) -> str:
    """Extract frames at a given rate for visual analysis."""
    pathlib.Path(output_dir).mkdir(parents=True, exist_ok=True)
    cmd = [
        "-i", str(video_path),
        "-vf", f"fps={fps},scale={scale_width}:-2",
        str(pathlib.Path(output_dir) / "%04d.jpg")
    ]
    run_ffmpeg(cmd, "extract frames")
    return output_dir


# ---------------------------------------------------------------------------
# Composer: the main orchestrator
# ---------------------------------------------------------------------------

class Composer:
    """Main orchestrator that ties all modules together into a complete editing pipeline."""

    # Track layout reference:
    # V1: Main footage (cut talking head / AI avatar)
    # V2: Graphics overlays (icons, diagrams, screenshots)
    # V3: Captions (word-by-word text overlays)
    # A1: Voice (cut speech)
    # A2: Music bed
    # A3: Sound effects

    def __init__(self, project_dir: str, mode: str = None,
                 width: int = 1080, height: int = 1920, fps: int = 30,
                 avatar_bg: str = None):
        self.project_dir = pathlib.Path(project_dir).resolve()
        self.brand = _brand().load()
        # None -> brand.json mode; 'ai' is accepted for 'ai_generated'; mode 'both' needs a choice
        self.mode = self.brand.pipeline_mode(mode)
        # What a transparent avatar (HeyGen WebM alpha) is laid over in the generic render:
        # a hex colour, a still image or a video (e.g. a Remotion scene). Ignored for opaque footage.
        self.avatar_bg = avatar_bg or self.brand.hex("background")
        self.width = width
        self.height = height
        self.fps = fps
        self.timeline = Timeline(fps=fps, width=width, height=height)

        # Standard project directories
        self.raw_dir = self.project_dir / "Raw" / "footage"
        self.refs_dir = self.project_dir / "Raw" / "references"
        self.sounds_dir = self.project_dir / "Raw" / "music"
        self.brand_dir = self.project_dir / "Raw" / "brand"
        self.avatar_dir = self.project_dir / "Edit" / "avatar"
        self.work_dir = self.project_dir / "Edit" / "work"
        self.graphics_dir = self.work_dir
        self.captions_dir = self.project_dir / "Edit" / "captions"
        self.versions_dir = self.project_dir / "Edit" / "versions"

        # Ensure work directories exist
        for d in [self.avatar_dir, self.work_dir, self.captions_dir, self.versions_dir]:
            d.mkdir(parents=True, exist_ok=True)

        # State
        self.footage_info: list[MediaInfo] = []
        self.transcripts: dict[str, list] = {}  # path -> words list
        self.cut_segments: list[dict] = []
        self.version: int = self._next_version()

    def _next_version(self) -> int:
        """Find the next version number by checking existing files."""
        existing = list(self.versions_dir.glob("*v*.mp4"))
        if not existing:
            return 1
        nums = []
        for f in existing:
            for part in f.stem.split("v"):
                try:
                    nums.append(int(part))
                except ValueError:
                    pass
        return max(nums, default=0) + 1

    # === Phase 1: Digest ===

    def digest_footage(self) -> list[MediaInfo]:
        """Probe and analyze the main footage in Raw/footage/ (subfolders are not
        scanned; b-roll lives in Raw/broll/). In AI mode, falls back to the avatar clips in Edit/avatar/."""
        def videos(d):
            return [c for ext in ("mp4", "mov", "webm", "mkv") for c in sorted(d.glob(f"*.{ext}"))]

        clips = videos(self.raw_dir)
        if not clips and self.mode != "recorded":
            clips = videos(self.avatar_dir)

        if not clips:
            raise FileNotFoundError(f"No video files found in {self.raw_dir}")

        self.footage_info = []
        for clip in clips:
            info = probe_media(str(clip))
            self.footage_info.append(info)
            print(f"  [{clip.name}] {info.width}x{info.height} @ {info.fps:.1f}fps, "
                  f"{info.duration:.1f}s, {'video+audio' if info.has_video and info.has_audio else 'video only' if info.has_video else 'audio only'}")
            if info.has_video and _avatar_layer().has_alpha(str(clip)):
                st = _avatar_layer().check(str(clip))
                print(f"      transparent avatar ({st['transparent']:.0%} see-through) "
                      f"-> composited over {self.avatar_bg}")

        return self.footage_info

    def transcribe_footage(self, model: str = "medium.en", language: str = None,
                           transcript_path: str = None) -> dict:
        """Transcribe all footage with word-level timestamps.

        Args:
            model: Whisper model name (default: medium.en)
            language: Language code for non-English content
            transcript_path: Path to a pre-built transcript JSON file. When provided,
                skips faster-whisper entirely and loads the transcript directly.
                The JSON must have {"words": [{"w": "...", "start": N, "end": N, "p": N}, ...]}
                This is the RECOMMENDED path when faster-whisper cannot be installed
                (e.g., cloud containers with restricted network, no GPU, or missing
                HuggingFace access). Build the transcript from the known script +
                FFmpeg silence detection, or from any external STT service.
        """
        # --- Fallback: load pre-built transcript ---
        if transcript_path:
            tp = pathlib.Path(transcript_path)
            if not tp.exists():
                raise FileNotFoundError(f"Pre-built transcript not found: {transcript_path}")
            with open(tp, encoding="utf-8") as f:
                data = json.load(f)
            words = data.get("words", [])
            if self.footage_info:
                self.transcripts[str(self.footage_info[0].path)] = words
            else:
                self.transcripts["__prebuilt__"] = words
            print(f"  [pre-built] Loaded {len(words)} words from {tp.name}")
            return self.transcripts

        # --- Check for existing .words.json in work/ (reuse previous transcription) ---
        for info in self.footage_info:
            clip_name = info.path.stem
            existing_words = self.work_dir / f"{clip_name}.words.json"
            if existing_words.exists():
                with open(existing_words, encoding="utf-8") as f:
                    data = json.load(f)
                self.transcripts[str(info.path)] = data.get("words", [])
                print(f"  [{clip_name}] Reusing existing transcript: "
                      f"{len(data.get('words', []))} words")

        # Skip clips already transcribed
        transcribed_paths = set(self.transcripts.keys())
        remaining = [i for i in self.footage_info if str(i.path) not in transcribed_paths]
        if not remaining:
            return self.transcripts

        # --- Primary path: faster-whisper ---
        try:
            import importlib
            importlib.import_module("faster_whisper")
        except ImportError:
            raise RuntimeError(
                "faster-whisper is not installed or its model cannot be downloaded.\n"
                "Options:\n"
                "  1. pip install faster-whisper  (requires HuggingFace access for model download)\n"
                "  2. Provide a pre-built transcript JSON via transcript_path parameter\n"
                "  3. Run transcription on the user's local machine and copy the .words.json file\n"
                "The transcript JSON format: {\"words\": [{\"w\": \"hello\", \"start\": 1.23, "
                "\"end\": 1.51, \"p\": 0.98}, ...]}"
            )

        transcribe_script = pathlib.Path(__file__).parent / "transcribe.py"

        for info in remaining:
            clip_name = info.path.stem
            audio_path = self.work_dir / f"{clip_name}.wav"
            words_path = self.work_dir / f"{clip_name}.words.json"

            extract_audio(str(info.path), str(audio_path))

            cmd = [sys.executable, str(transcribe_script), str(audio_path), str(words_path),
                   "--model", model]
            if language:
                cmd += ["--language", language]

            result = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
            if result.returncode != 0:
                raise RuntimeError(f"Transcription failed for {clip_name}: {result.stderr}")

            with open(words_path, encoding="utf-8") as f:
                data = json.load(f)
            self.transcripts[str(info.path)] = data.get("words", [])
            print(f"  [{clip_name}] {len(data.get('words', []))} words, "
                  f"language: {data.get('language', 'unknown')}")

        return self.transcripts

    def extract_analysis_frames(self) -> dict:
        """Extract frames from all footage for visual analysis."""
        frame_dirs = {}
        for info in self.footage_info:
            clip_name = info.path.stem
            frames_dir = self.work_dir / f"frames_{clip_name}"
            extract_frames(str(info.path), str(frames_dir), fps=1.0)
            frame_dirs[str(info.path)] = str(frames_dir)
            frame_count = len(list(frames_dir.glob("*.jpg")))
            print(f"  [{clip_name}] {frame_count} frames extracted")
        return frame_dirs

    # === Phase 2: Plan the edit ===

    def _first_words(self) -> list[dict]:
        if not self.transcripts:
            raise ValueError("No transcripts loaded. Run transcribe_footage() first.")
        return self.transcripts[next(iter(self.transcripts))]

    def plan_cuts(self, words: list[dict] = None) -> list[dict]:
        """Plan cuts with the CutEngine (energy arc, pause tightening, AI micro-pauses),
        then edge-check every real discontinuity so no word is clipped.

        Returns cut segments as dicts: start/end (output timeline), source_in/source_out
        (source time) and seg_type ("speech" or "pause").
        """
        try:
            from cut_engine import CutEngine
        except ImportError:
            sys.path.insert(0, str(pathlib.Path(__file__).parent))
            from cut_engine import CutEngine

        engine = CutEngine(mode=self.mode, fps=self.fps)
        if words is None:
            words = self._first_words()
        if not words:
            raise ValueError("Transcript is empty.")

        total_words_duration = words[-1]["end"] - words[0]["start"]
        energy_arc = engine.compute_energy_arc(total_words_duration)
        segments = engine.plan_cuts(words, energy_arc)   # accepts dicts, returns CutSegment objects

        # Edge check: only boundaries where the source actually jumps can clip a word.
        if self.footage_info:
            clip = self.footage_info[0].path
            wav = self.work_dir / f"{clip.stem}.wav"
            if not wav.exists():
                extract_audio(str(clip), str(wav))
            jumps = []
            for i, s in enumerate(segments):
                if s.seg_type != "speech":
                    continue
                prev = next((p for p in reversed(segments[:i]) if p.seg_type == "speech"), None)
                nxt = next((n for n in segments[i + 1:] if n.seg_type == "speech"), None)
                head_jump = prev is None or abs(prev.source_out - s.source_in) > 1e-3
                tail_jump = nxt is None or abs(nxt.source_in - s.source_out) > 1e-3
                if head_jump or tail_jump:
                    jumps.append(i)
            flagged_local = engine.edge_check(str(wav), [segments[i] for i in jumps])
            flagged = [jumps[k] for k in flagged_local]
            if flagged:
                print(f"  Edge check: widening {len(flagged)} segment(s) that clip a word")
                segments = engine.widen_flagged(segments, flagged)
                segments = engine._finalize_segments(segments, [])  # re-resolve overlaps, retime

        self._cut_objs = segments
        self.cut_segments = [
            {"start": s.start, "end": s.end, "source_in": s.source_in,
             "source_out": s.source_out, "seg_type": s.seg_type}
            for s in segments
        ]
        self.timeline.duration = segments[-1].end if segments else 0.0
        print(f"  Planned {len(self.cut_segments)} segments, "
              f"total duration: {self.timeline.duration:.1f}s")
        return self.cut_segments

    def output_words(self, words: list[dict] = None) -> list[dict]:
        """Transcript words re-timed to the cut timeline (source time -> output time)."""
        try:
            from cut_engine import CutEngine
        except ImportError:
            sys.path.insert(0, str(pathlib.Path(__file__).parent))
            from cut_engine import CutEngine
        if words is None:
            words = self._first_words()
        if not getattr(self, "_cut_objs", None):
            return list(words)  # no cuts planned: source time == output time
        return CutEngine.remap_words(words, self._cut_objs)

    def plan_captions(self, words: list[dict] = None, keywords: list[str] = None) -> dict:
        """Render captions with the CaptionRenderer, timed to the CUT timeline."""
        try:
            from caption_renderer import CaptionRenderer
        except ImportError:
            sys.path.insert(0, str(pathlib.Path(__file__).parent))
            from caption_renderer import CaptionRenderer

        renderer = CaptionRenderer(
            width=self.width, height=self.height,
            fps=self.fps, mode=self.mode, brand=self.brand
        )

        # Check for brand fonts
        brand_fonts = list(self.brand_dir.glob("*.ttf")) + list(self.brand_dir.glob("*.otf")) \
            if self.brand_dir.exists() else []
        if brand_fonts:
            renderer.configure_style(font_path=str(brand_fonts[0]))

        out_words = self.output_words(words)
        caption_meta = renderer.render_all(out_words, str(self.captions_dir), keywords=keywords,
                                           total_duration=self.timeline.duration or None)
        print(f"  Rendered {caption_meta.get('caption_frames', 0)} caption frames "
              f"across {len(caption_meta.get('groups', []))} groups "
              f"({renderer.style} style, {renderer.position})")
        if self.mode == "ai_generated" and not caption_meta.get("caption_frames"):
            raise RuntimeError("Captions are mandatory in AI mode but none were rendered "
                               "(empty transcript?).")

        return caption_meta

    def _find_music(self) -> Optional[str]:
        """Longest audio file (> 10 s) in Raw/music/ is the music bed; short files are SFX."""
        if not self.sounds_dir.exists():
            return None
        cands = []
        for f in list(self.sounds_dir.glob("*.mp3")) + list(self.sounds_dir.glob("*.wav")) + \
                list(self.sounds_dir.glob("*.m4a")):
            try:
                d = probe_media(str(f)).duration
            except Exception:
                continue
            if d > 10:
                cands.append((d, str(f)))
        return max(cands)[1] if cands else None

    def _sfx_library(self, sfx_dir: str = None) -> dict:
        """{category: [(path, level_db), ...]} from the skill's sounds/catalog.json,
        plus short (< 3 s) files from an optional project SFX folder. Music files are
        never treated as SFX."""
        lib: dict = {}
        skill_sounds = pathlib.Path(__file__).resolve().parent.parent / "sounds"
        cat = skill_sounds / "catalog.json"
        if cat.exists():
            for s in json.loads(cat.read_text(encoding="utf-8")).get("sounds", []):
                p = skill_sounds / s["file"]
                if p.exists():
                    lib.setdefault(s["category"], []).append((str(p), float(s.get("level_db", -25))))
        if sfx_dir and pathlib.Path(sfx_dir).exists():
            for f in list(pathlib.Path(sfx_dir).glob("*.wav")) + list(pathlib.Path(sfx_dir).glob("*.mp3")):
                try:
                    if probe_media(str(f)).duration < 3.0:
                        lib.setdefault("click", []).append((str(f), -25.0))
                except Exception:
                    pass
        return lib

    def plan_audio(self, music_path: str = None, sfx_dir: str = None) -> str:
        """Plan and render the audio mix with the AudioMixer (voice + ducked music + SFX)."""
        try:
            from audio_mixer import AudioMixer
        except ImportError:
            sys.path.insert(0, str(pathlib.Path(__file__).parent))
            from audio_mixer import AudioMixer

        mixer = AudioMixer(mode=self.mode, fps=self.fps, work_dir=str(self.work_dir / "audio"))

        # Voice: the cut segments, in timeline order (pauses become silence)
        if self.cut_segments and self.footage_info:
            mixer.add_voice(str(self.footage_info[0].path), segments=self.cut_segments)

        music = music_path or self._find_music()
        if music:
            mixer.add_music(music, backtimed=True, total_duration=self.timeline.duration)
        elif self.mode == "ai_generated":
            print("  WARNING: no music bed found - AI mode should not ship without music.")

        # SFX: rotate variants so the same file never repeats within 2 s; never stack
        lib = self._sfx_library(sfx_dir)
        last_used: dict = {}
        placed: list = []

        def place(category: str, t: float, gain: float = 0.0) -> None:
            if any(abs(t - p) < 0.4 for p in placed):
                return
            for path, lvl in lib.get(category, []):
                if t - last_used.get(path, -99.0) >= 2.0:
                    last_used[path] = t
                    placed.append(t)
                    mixer.add_sfx(path, max(0.0, t), lvl + gain,
                                  sfx_type=category if category in ("click", "pop") else "hit",
                                  label=category)
                    return

        speech_starts = [s["start"] for s in self.cut_segments if s["seg_type"] == "speech"]
        if lib:
            if speech_starts:
                place("impact", 0.0, -4)                   # hook hit
            min_gap = 2.0 if self.mode == "ai_generated" else 3.5
            for t in speech_starts[1:]:                    # soft click on cut points
                if not placed or t - placed[-1] >= min_gap:
                    place("click", t, -3)
        elif speech_starts:
            click_path = str(self.work_dir / "generated_click.wav")
            mixer.generate_click(click_path)
            mixer.add_sfx_on_cuts(click_path, speech_starts[1:], level_db=-28)

        for w in mixer.validate_no_repeats():
            print(f"  WARNING: {w}")

        mix_path = str(self.work_dir / "mix.wav")
        mixer.render_mix(mix_path, self.timeline.duration)

        loudness = mixer.verify_loudness(mix_path)
        print(f"  Audio mix: {loudness.get('integrated_lufs', 'N/A')} LUFS, "
              f"peak: {loudness.get('true_peak', 'N/A')} dBTP, SFX events: {len(placed)}")

        return mix_path

    # === Phase 3: Render ===

    def render_video(self, name: str = "edit") -> str:
        """Render the final video by compositing all layers."""
        output_path = self.versions_dir / f"{name} v{self.version}.mp4"

        # Step 1: Cut and concat the video segments
        cut_video = str(self.work_dir / "cut_video.mp4")
        self._render_cut_video(cut_video)

        # Step 2: Overlay captions if they exist
        captioned_video = cut_video
        caption_frames = list(self.captions_dir.glob("frame_*.png"))
        if caption_frames:
            captioned_video = str(self.work_dir / "captioned_video.mp4")
            self._overlay_captions(cut_video, captioned_video)

        # Step 3: Mux with audio
        mix_path = self.work_dir / "mix.wav"
        if mix_path.exists():
            cmd = [
                "-i", captioned_video,
                "-i", str(mix_path),
                "-map", "0:v", "-map", "1:a",
                "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
                "-movflags", "+faststart", "-shortest",
                str(output_path)
            ]
        else:
            # No separate mix — keep original audio
            cmd = [
                "-i", captioned_video,
                "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
                "-movflags", "+faststart",
                str(output_path)
            ]
        run_ffmpeg(cmd, "final render", timeout=1800)

        # Verify output
        output_info = probe_media(str(output_path))
        print(f"\n✅ Rendered: {output_path}")
        print(f"   {output_info.width}x{output_info.height} @ {output_info.fps:.0f}fps, "
              f"{output_info.duration:.1f}s")

        return str(output_path)

    def _render_cut_video(self, output_path: str):
        """Render the cut plan into one video in a single frame-accurate pass.

        Speech segments are trimmed from the source; "pause" segments (CutEngine AI
        micro-pauses) hold the previous frame, so no mouth moves over silence.
        Video only - the voice is cut separately by the AudioMixer.
        """
        if not self.cut_segments or not self.footage_info:
            raise ValueError("No cut segments planned. Run plan_cuts() first.")

        source = str(self.footage_info[0].path)
        fd = 1.0 / self.fps
        parts, labels = [], []
        for i, seg in enumerate(self.cut_segments):
            a, b = seg["source_in"], seg["source_out"]
            scale = f"scale={self.width}:{self.height}:force_original_aspect_ratio=increase," \
                    f"crop={self.width}:{self.height},setsar=1"
            if seg.get("seg_type") == "pause":
                parts.append(
                    f"[0:v]trim=start={max(0.0, a - fd):.4f}:duration={fd:.4f},setpts=PTS-STARTPTS,"
                    f"fps={self.fps},{scale},tpad=stop_mode=clone:stop_duration={max(0.0, b - a - fd):.4f}[v{i}]"
                )
            else:
                parts.append(
                    f"[0:v]trim=start={a:.4f}:end={b:.4f},setpts=PTS-STARTPTS,fps={self.fps},{scale}[v{i}]"
                )
            labels.append(f"[v{i}]")
        # A transparent avatar (WebM alpha) needs the libvpx decoder or FFmpeg drops the alpha
        # without a warning; input_args() adds it. The cut is then laid over avatar_bg.
        al = _avatar_layer()
        src_in, bg_in = al.input_args(source), []
        if al.has_alpha(source):
            parts.append("".join(labels) + f"concat=n={len(labels)}:v=1:a=0[vcut]")
            bg_in, bg_filter = al.background(self.avatar_bg, self.width, self.height, self.fps, input_index=1)
            parts.append(bg_filter)
            parts.append("[bg][vcut]overlay=0:0:shortest=1:format=auto[vout]")
        else:
            parts.append("".join(labels) + f"concat=n={len(labels)}:v=1:a=0[vout]")

        script = self.work_dir / "cut_filter.txt"
        script.write_text(";\n".join(parts), encoding="utf-8")
        run_ffmpeg([
            *src_in, *bg_in,
            "-/filter_complex", str(script),
            "-map", "[vout]", "-an",
            "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-pix_fmt", "yuv420p",
            "-r", str(self.fps),
            output_path,
        ], "cut video", timeout=1800)

    def _overlay_captions(self, input_video: str, output_path: str):
        """Overlay the caption PNG sequence (contiguous, from CaptionRenderer.render_all)."""
        caption_frames = sorted(self.captions_dir.glob("frame_*.png"))
        if not caption_frames:
            shutil.copy2(input_video, output_path)
            return

        # Read the PNG sequence directly as a second input. eof_action=pass keeps the
        # video running after the last caption frame (shortest=1 used to truncate it).
        cmd = [
            "-i", input_video,
            "-framerate", str(self.fps), "-start_number", "0",
            "-i", str(self.captions_dir / "frame_%05d.png"),
            "-filter_complex", "[0:v][1:v]overlay=0:0:eof_action=pass:format=auto[v]",
            "-map", "[v]",
            "-c:v", "libx264", "-crf", "16", "-preset", "fast", "-pix_fmt", "yuv420p", "-an",
            output_path,
        ]
        run_ffmpeg(cmd, "overlay captions", timeout=1800)

    def make_contact_sheet(self, name: str = "edit") -> str:
        """Create a contact sheet of the rendered video for review."""
        video_path = self.versions_dir / f"{name} v{self.version}.mp4"
        if not video_path.exists():
            raise FileNotFoundError(f"Video not found: {video_path}")

        sheet_path = str(self.versions_dir / f"{name} v{self.version} - sheet.jpg")
        make_contact_sheet(str(video_path), sheet_path)
        return sheet_path

    def make_thumbnail(self, name: str = "edit", time: float = None) -> str:
        """Extract a thumbnail frame from the video."""
        video_path = self.versions_dir / f"{name} v{self.version}.mp4"
        if not video_path.exists():
            raise FileNotFoundError(f"Video not found: {video_path}")

        if time is None:
            # Pick a frame at ~30% (after the hook, in the content)
            info = probe_media(str(video_path))
            time = info.duration * 0.3

        thumb_path = str(self.versions_dir / f"{name} v{self.version} - thumbnail.jpg")
        cmd = [
            "-ss", str(time),
            "-i", str(video_path),
            "-vframes", "1",
            "-q:v", "2",
            thumb_path
        ]
        run_ffmpeg(cmd, "thumbnail")
        return thumb_path

    # === Full pipeline ===

    def run_full_pipeline(self, name: str = "edit", music_path: str = None,
                         keywords: list[str] = None, language: str = None,
                         transcript_path: str = None) -> str:
        """Run the complete editing pipeline from raw footage to finished video.

        Args:
            name: Output file name prefix
            music_path: Path to background music file (STRONGLY recommended for AI mode)
            keywords: Words to highlight in accent colour in captions
            language: Speech language code (e.g., en, fr, de)
            transcript_path: Path to pre-built transcript JSON (for when faster-whisper
                is unavailable). See transcribe_footage() for format details.

        Returns the path to the rendered video.
        """
        print(f"\n{'='*60}")
        print(f"  Video Editor — Mode: {self.mode}")
        print(f"  Brand: {self.brand.name} ({self.brand.path.name}), accent {self.brand.hex('accent')}")
        print(f"  Project: {self.project_dir}")
        print(f"  Output: {self.width}x{self.height} @ {self.fps}fps")
        print(f"{'='*60}\n")

        if self.mode == "ai_generated":
            try:
                ai = self.brand.ai
                print(f"  AI mode: voice = {ai['voice_tool']} '{ai['voice_name']}' ({ai['voice_id']}), "
                      f"avatar = {ai['avatar_tool']} {ai['heygen_avatar_id']} ({ai['avatar_output']}).")
            except Exception as e:  # brand in 'recorded' mode but --mode ai_generated given
                print(f"  ⚠️  WARNING: {e}")
            print("  ⚠️  AI mode: motion graphics are mandatory and the face should stay on screen at most")
            print("     3-4 s before an overlay. This generic render has no overlay track; build the")
            print("     scenes in remotion/ and composite them (see SKILL.md).\n")

        # Pre-flight: warn if no music in AI mode
        if self.mode == "ai_generated" and not music_path:
            music_files = []
            if self.sounds_dir.exists():
                music_files = list(self.sounds_dir.glob("*.mp3")) + list(self.sounds_dir.glob("*.wav"))
            if not music_files:
                print("  ⚠️  WARNING: No background music provided for AI mode.")
                print("     AI-generated speech sounds flat without music.")
                print("     Provide a music file in Raw/music/ or via --music flag.\n")

        print("📁 Step 1: Digest footage")
        self.digest_footage()

        print("\n🎤 Step 2: Transcribe")
        self.transcribe_footage(language=language, transcript_path=transcript_path)

        print("\n📸 Step 3: Extract frames for analysis")
        self.extract_analysis_frames()

        print("\n✂️  Step 4: Plan cuts")
        self.plan_cuts()

        print("\n📝 Step 5: Render captions")
        self.plan_captions(keywords=keywords)

        print("\n🎵 Step 6: Mix audio")
        mix_path = self.plan_audio(music_path=music_path,
                                   sfx_dir=str(self.sounds_dir) if self.sounds_dir.exists() else None)

        print("\n🎬 Step 7: Render final video")
        output = self.render_video(name=name)

        print("\n📋 Step 8: Generate review materials")
        self.make_contact_sheet(name=name)
        self.make_thumbnail(name=name)

        # Export timeline for debugging
        timeline_path = str(self.work_dir / f"timeline_v{self.version}.json")
        self.timeline.to_json(timeline_path)

        # Update changelog
        self._update_changelog(name)

        print(f"\n{'='*60}")
        print(f"  ✅ Complete: {output}")
        print(f"{'='*60}\n")

        return output

    def _update_changelog(self, name: str):
        """Append to CHANGELOG.md."""
        changelog = self.project_dir / "Edit" / "CHANGELOG.md"
        from datetime import datetime
        entry = f"\n## v{self.version} — {datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
        entry += f"- Mode: {self.mode}\n"
        entry += f"- Segments: {len(self.cut_segments)}\n"
        entry += f"- Duration: {self.timeline.duration:.1f}s\n"
        entry += f"- File: versions/{name} v{self.version}.mp4\n"

        mode = "a" if changelog.exists() else "w"
        with open(changelog, mode, encoding="utf-8") as f:
            if mode == "w":
                f.write("# Changelog\n")
            f.write(entry)


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main():
    # Windows consoles/pipes default to cp1252, which can't encode the emoji progress
    # lines and crashes the run. Force UTF-8 (replace anything unencodable).
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    parser = argparse.ArgumentParser(description="Video editing composer — full pipeline")
    parser.add_argument("project_dir", help="Path to the project folder")
    parser.add_argument("--mode", choices=["ai_generated", "ai", "recorded", "motion_graphics"],
                       default=None,
                       help="Editing mode ('ai' = ai_generated). Default: brand.json mode; "
                            "required when brand.json mode is 'both'")
    parser.add_argument("--name", default="edit", help="Output name prefix")
    parser.add_argument("--music", default=None, help="Path to music file")
    parser.add_argument("--keywords", nargs="*", help="Words to highlight in captions")
    parser.add_argument("--language", default=None, help="Speech language code (e.g., en, fr, de)")
    parser.add_argument("--transcript", default=None,
                       help="Path to pre-built transcript JSON (skips faster-whisper)")
    parser.add_argument("--width", type=int, default=1080, help="Output width")
    parser.add_argument("--height", type=int, default=1920, help="Output height")
    parser.add_argument("--fps", type=int, default=30, help="Output frame rate")
    parser.add_argument("--avatar-bg", default=None,
                       help="What a transparent avatar (WebM alpha) sits on: hex colour, image or video "
                            "(default: brand background)")
    args = parser.parse_args()

    brand = _brand()
    try:
        composer = Composer(
            project_dir=args.project_dir,
            mode=args.mode,
            width=args.width,
            height=args.height,
            fps=args.fps,
            avatar_bg=args.avatar_bg
        )
    except (brand.BrandMissing, brand.BrandModeChoice) as e:
        parser.exit(2, f"composer.py: error: {e}\n")

    output = composer.run_full_pipeline(
        name=args.name,
        music_path=args.music,
        keywords=args.keywords,
        language=args.language,
        transcript_path=args.transcript
    )

    print(f"\nDone. Video: {output}")


if __name__ == "__main__":
    main()
