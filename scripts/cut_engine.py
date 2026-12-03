#!/usr/bin/env python3
"""Cut engine for the video-editing skill.

Handles word-timestamp-guided cuts, energy-arc pacing, pause tightening,
edge checking, retake detection (recorded mode) and quality evaluation (AI mode).

All times are in seconds (float). FFmpeg commands use subprocess, not os.system.
Paths use pathlib for cross-platform safety.

Usage:
    from cut_engine import CutEngine
    engine = CutEngine(mode="ai_generated")
    words = engine.load_transcript("work/clip.words.json")
    arc = engine.compute_energy_arc(total_duration=78.0)
    segments = engine.plan_cuts(words, arc)
    files = engine.generate_ffmpeg_cuts("Raw/footage/clip.mp4", segments, "Edit/work/cuts")
    cmd = engine.generate_concat_filter(files, "Edit/work/cut.mp4")
"""
from __future__ import annotations

import json
import math
import pathlib
import re
import subprocess
import tempfile
from dataclasses import dataclass, field, asdict
from difflib import SequenceMatcher
from typing import Optional

try:
    import brand as _brand
except ImportError:
    import sys
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import brand as _brand


# ---------------------------------------------------------------------------
# Energy arc templates: (percentage_through_video, energy 0-1)
# ---------------------------------------------------------------------------

SHORT_FORM_ARC = [
    (0.00, 1.0),   # Hook — maximum
    (0.10, 0.8),   # Setup
    (0.30, 0.6),   # Core content valley
    (0.50, 0.7),   # Build toward payoff
    (0.70, 0.9),   # Payoff / demo
    (0.85, 0.6),   # Brief settle
    (1.00, 0.9),   # CTA spike
]

LONG_FORM_ARC = [
    (0.00, 1.0),   # Hook
    (0.05, 0.8),   # Intro
    (0.15, 0.6),   # Prerequisites / setup
    (0.30, 0.7),   # Core teaching
    (0.50, 0.4),   # Deep explanation valley
    (0.60, 0.8),   # Demo / proof
    (0.70, 1.0),   # Burst energy peak
    (0.80, 0.6),   # Technical detail
    (0.90, 0.8),   # Closing rise
    (1.00, 1.0),   # CTA
]

# Energy → target cut interval in seconds
ENERGY_TO_INTERVAL = [
    (1.0, 2.0, 4.0),    # hook energy
    (0.8, 5.0, 8.0),
    (0.6, 10.0, 15.0),
    (0.4, 15.0, 20.0),
    (0.2, 20.0, 30.0),  # explanation valley
]

# Sentence-ending punctuation (for micro-pause injection in AI mode)
_SENTENCE_END = re.compile(r'[.!?]$')


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class Word:
    """A single word with timing from the transcript."""
    w: str
    start: float
    end: float
    p: float = 1.0           # confidence
    keep: bool = True         # False = cut this word (retake, etc.)
    quality: str = "clean"    # clean / usable / cut  (AI mode)

    @property
    def duration(self) -> float:
        return self.end - self.start


@dataclass
class Pause:
    """A gap between words."""
    start: float
    end: float

    @property
    def duration(self) -> float:
        return self.end - self.start


@dataclass
class CutSegment:
    """One piece of the final edit — a contiguous slice of the source."""
    start: float            # position in the *output* timeline
    end: float              # position in the *output* timeline
    source_in: float        # where to start reading the source file
    source_out: float       # where to stop reading the source file
    seg_type: str = "speech"  # speech / pause / silence / graphics

    @property
    def duration(self) -> float:
        return self.end - self.start

    @property
    def source_duration(self) -> float:
        return self.source_out - self.source_in


# ---------------------------------------------------------------------------
# CutEngine
# ---------------------------------------------------------------------------

class CutEngine:
    """Core cutting / splicing logic for the video-editing skill."""

    # Timing constants (seconds)
    POST_WORD_GAP_MIN = 0.08
    POST_WORD_GAP_MAX = 0.12
    PRE_WORD_GAP_MIN = 0.06
    PRE_WORD_GAP_MAX = 0.08
    PAUSE_TARGET = 0.25
    PAUSE_THRESHOLD = 0.45
    EDGE_CHECK_WINDOW = 0.06   # 60 ms
    EDGE_CHECK_THRESHOLD_DB = -40.0

    # AI mode: micro-pause to inject at sentence boundaries
    AI_MICRO_PAUSE_MIN = 0.10
    AI_MICRO_PAUSE_MAX = 0.30

    # Max shot length before a forced cut (mode-dependent)
    MAX_SHOT_AI = 3.5
    MAX_SHOT_RECORDED = 8.0
    MAX_SHOT_MOTION = 12.0

    def __init__(self, mode: str = "ai_generated", fps: int = 30):
        """
        Args:
            mode: 'ai_generated', 'recorded', or 'motion_graphics'
            fps: target frame rate (used for snapping to frame grid)
        """
        if mode not in ("ai_generated", "recorded", "motion_graphics"):
            raise ValueError(f"Unknown mode: {mode!r}. Use 'ai_generated', 'recorded', or 'motion_graphics'.")
        self.mode = mode
        self.fps = fps
        self.frame_dur = 1.0 / fps

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _snap(self, t: float, direction: str = "nearest") -> float:
        """Snap a time to the nearest frame boundary.

        Args:
            direction: 'nearest', 'floor' (keep audio), 'ceil'
        """
        frame = t / self.frame_dur
        if direction == "floor":
            frame = math.floor(frame)
        elif direction == "ceil":
            frame = math.ceil(frame)
        else:
            frame = round(frame)
        return round(frame * self.frame_dur, 6)

    @property
    def _max_shot(self) -> float:
        if self.mode == "ai_generated":
            return self.MAX_SHOT_AI
        elif self.mode == "motion_graphics":
            return self.MAX_SHOT_MOTION
        return self.MAX_SHOT_RECORDED

    @staticmethod
    def _lerp(arc: list[tuple[float, float]], pct: float) -> float:
        """Linear interpolation along an arc."""
        if pct <= arc[0][0]:
            return arc[0][1]
        if pct >= arc[-1][0]:
            return arc[-1][1]
        for i in range(len(arc) - 1):
            x0, y0 = arc[i]
            x1, y1 = arc[i + 1]
            if x0 <= pct <= x1:
                t = (pct - x0) / (x1 - x0) if x1 != x0 else 0.0
                return y0 + t * (y1 - y0)
        return arc[-1][1]

    @staticmethod
    def _energy_to_interval(energy: float) -> float:
        """Map energy (0-1) to a target cut interval in seconds."""
        for threshold, lo, hi in ENERGY_TO_INTERVAL:
            if energy >= threshold - 0.05:
                mid = (lo + hi) / 2.0
                # Interpolate within the band
                band_pos = max(0.0, min(1.0, (energy - (threshold - 0.2)) / 0.2))
                return hi - band_pos * (hi - lo)
        # Very low energy
        return 25.0

    # ------------------------------------------------------------------
    # Loading
    # ------------------------------------------------------------------

    def load_transcript(self, words_json_path: str) -> list[Word]:
        """Load word-level transcript from transcribe.py output.

        Returns list of Word dataclasses sorted by start time.
        """
        path = pathlib.Path(words_json_path)
        if not path.exists():
            raise FileNotFoundError(f"Transcript not found: {path}")
        data = json.loads(path.read_text(encoding="utf-8"))
        words_raw = data.get("words", [])
        if not words_raw:
            return []
        words = [
            Word(w=d["w"], start=d["start"], end=d["end"], p=d.get("p", 1.0))
            for d in words_raw
        ]
        words.sort(key=lambda w: w.start)
        return words

    # ------------------------------------------------------------------
    # Retake detection (recorded mode)
    # ------------------------------------------------------------------

    def detect_retakes(self, words: list[Word]) -> list[Word]:
        """(Recorded mode only) Detect repeated lines and mark earlier takes for removal.

        Groups consecutive words into sentences (by pause or punctuation),
        then finds near-duplicate sentences and keeps only the last clean take.

        Returns the same word list with `.keep = False` on retake words.
        """
        if self.mode != "recorded" or not words:
            return words

        # Group into sentences (split on pauses > 0.8s or sentence-end punctuation)
        sentences: list[list[int]] = []  # lists of word indices
        current: list[int] = []
        for i, w in enumerate(words):
            current.append(i)
            gap_after = words[i + 1].start - w.end if i + 1 < len(words) else 999
            if gap_after > 0.8 or _SENTENCE_END.search(w.w):
                sentences.append(current)
                current = []
        if current:
            sentences.append(current)

        def sentence_text(indices: list[int]) -> str:
            return " ".join(words[i].w.lower().strip(".,!?;:") for i in indices)

        # Find near-duplicate pairs (similarity > 0.75)
        to_drop: set[int] = set()  # sentence indices to drop
        for i in range(len(sentences)):
            ti = sentence_text(sentences[i])
            for j in range(i + 1, min(i + 5, len(sentences))):
                tj = sentence_text(sentences[j])
                ratio = SequenceMatcher(None, ti, tj).ratio()
                if ratio > 0.75:
                    # Drop the earlier one — keep the later (last clean take)
                    to_drop.add(i)

        # Also detect self-talk / false starts
        self_talk = {"let me do that again", "hang on", "one more time", "wait",
                     "sorry", "let me try", "actually", "no no"}
        for i, sent in enumerate(sentences):
            text = sentence_text(sent).lower()
            if any(phrase in text for phrase in self_talk) and len(sent) <= 6:
                to_drop.add(i)

        # Mark words
        for si in to_drop:
            for wi in sentences[si]:
                words[wi].keep = False

        return words

    # ------------------------------------------------------------------
    # Pauses
    # ------------------------------------------------------------------

    def find_pauses(self, words: list[Word], threshold: Optional[float] = None) -> list[Pause]:
        """Find gaps between words longer than threshold.

        Args:
            threshold: minimum gap to count as a pause. Defaults to PAUSE_THRESHOLD.
        """
        if threshold is None:
            threshold = self.PAUSE_THRESHOLD
        pauses = []
        for i in range(len(words) - 1):
            if not words[i].keep or not words[i + 1].keep:
                continue
            gap = words[i + 1].start - words[i].end
            if gap > threshold:
                pauses.append(Pause(start=words[i].end, end=words[i + 1].start))
        return pauses

    def tighten_pauses(self, words: list[Word], target: Optional[float] = None) -> list[dict]:
        """Compute time adjustments to tighten pauses to target duration.

        For AI mode, also inserts micro-pauses at sentence boundaries where
        the gap is too short (AI speech is unnaturally fluid).

        Returns list of {"original_start", "original_end", "new_duration", "action"}.
        """
        if target is None:
            target = self.PAUSE_TARGET
        adjustments = []
        for i in range(len(words) - 1):
            if not words[i].keep or not words[i + 1].keep:
                continue
            gap = words[i + 1].start - words[i].end

            if gap > target + 0.05:
                # Tighten
                adjustments.append({
                    "original_start": words[i].end,
                    "original_end": words[i + 1].start,
                    "new_duration": target,
                    "action": "tighten",
                })
            elif self.mode == "ai_generated" and gap < 0.08 and _SENTENCE_END.search(words[i].w):
                # AI mode: insert micro-pause at sentence boundary
                pause_dur = (self.AI_MICRO_PAUSE_MIN + self.AI_MICRO_PAUSE_MAX) / 2
                adjustments.append({
                    "original_start": words[i].end,
                    "original_end": words[i + 1].start,
                    "new_duration": pause_dur,
                    "action": "insert_pause",
                })
        return adjustments

    # ------------------------------------------------------------------
    # Energy arc
    # ------------------------------------------------------------------

    def compute_energy_arc(self, total_duration: float, num_points: int = 50) -> list[dict]:
        """Compute target energy levels for the edit.

        Uses SHORT_FORM_ARC for videos <= 90s, LONG_FORM_ARC for longer.

        Returns list of {"time", "energy", "target_cut_interval"} dicts,
        sampled at `num_points` evenly spaced moments.
        """
        arc = SHORT_FORM_ARC if total_duration <= 90 else LONG_FORM_ARC
        points = []
        for i in range(num_points):
            pct = i / max(1, num_points - 1)
            energy = self._lerp(arc, pct)
            interval = self._energy_to_interval(energy)
            # Clamp by mode's max shot length
            interval = min(interval, self._max_shot)
            points.append({
                "time": round(pct * total_duration, 3),
                "energy": round(energy, 3),
                "target_cut_interval": round(interval, 2),
            })
        return points

    # ------------------------------------------------------------------
    # Energy lookup from arc
    # ------------------------------------------------------------------

    def _interval_at(self, t: float, total_duration: float, arc_points: list[dict]) -> float:
        """Get the target cut interval for a given time, interpolated from arc_points."""
        if not arc_points:
            return 4.0
        if t <= arc_points[0]["time"]:
            return arc_points[0]["target_cut_interval"]
        if t >= arc_points[-1]["time"]:
            return arc_points[-1]["target_cut_interval"]
        for i in range(len(arc_points) - 1):
            t0 = arc_points[i]["time"]
            t1 = arc_points[i + 1]["time"]
            if t0 <= t <= t1:
                frac = (t - t0) / (t1 - t0) if t1 != t0 else 0
                v0 = arc_points[i]["target_cut_interval"]
                v1 = arc_points[i + 1]["target_cut_interval"]
                return v0 + frac * (v1 - v0)
        return arc_points[-1]["target_cut_interval"]

    # ------------------------------------------------------------------
    # Plan cuts  — the main algorithm
    # ------------------------------------------------------------------

    def plan_cuts(self, words: list[Word], energy_arc: list[dict],
                  total_duration: Optional[float] = None) -> list[CutSegment]:
        """Determine where to cut, driven by the energy arc and word boundaries.

        Steps:
            1. Filter out retake words (recorded mode — call detect_retakes first).
            2. Build contiguous speech runs from kept words.
            3. Walk each run, placing cuts at word boundaries near the arc's target interval.
            4. Apply post-word / pre-word gaps.
            5. Tighten pauses / insert micro-pauses.

        Returns a list of CutSegments (source_in/out in original-file time,
        start/end in output-timeline time).
        """
        # Accept raw transcript dicts ({"w","start","end","p"}) as well as Word objects.
        words = [w if isinstance(w, Word) else Word(w=w["w"], start=w["start"], end=w["end"],
                                                     p=w.get("p", 1.0), keep=w.get("keep", True))
                 for w in words]
        kept = [w for w in words if w.keep]
        if not kept:
            return []

        if total_duration is None:
            total_duration = kept[-1].end + 0.5

        # Build contiguous runs — a run breaks on a large gap (> 1.5s) or
        # a word marked .keep=False in the original list
        runs: list[list[Word]] = []
        current_run: list[Word] = [kept[0]]
        for i in range(1, len(kept)):
            gap = kept[i].start - kept[i - 1].end
            if gap > 1.5:
                runs.append(current_run)
                current_run = [kept[i]]
            else:
                current_run.append(kept[i])
        if current_run:
            runs.append(current_run)

        # Walk runs and place cuts
        segments: list[CutSegment] = []
        output_cursor = 0.0

        for run in runs:
            run_start = run[0].start
            last_cut_source = run_start
            seg_word_start_idx = 0

            for i, word in enumerate(run):
                elapsed_since_cut = word.end - last_cut_source
                target_interval = self._interval_at(
                    output_cursor + elapsed_since_cut / 2, total_duration, energy_arc
                )

                is_last = (i == len(run) - 1)
                should_cut = False

                if is_last:
                    should_cut = True
                elif elapsed_since_cut >= target_interval:
                    should_cut = True
                elif elapsed_since_cut >= self._max_shot:
                    should_cut = True

                if should_cut:
                    # Determine source in/out with gaps
                    src_in = last_cut_source
                    if seg_word_start_idx > 0 or segments:
                        # Not the very first segment — apply pre-word gap
                        first_word_of_seg = run[seg_word_start_idx]
                        src_in = max(src_in, first_word_of_seg.start - self.PRE_WORD_GAP_MAX)

                    src_out = word.end + self.POST_WORD_GAP_MIN
                    # Check for pause after this word
                    if not is_last:
                        next_word = run[i + 1]
                        gap_to_next = next_word.start - word.end
                        if gap_to_next > self.PAUSE_THRESHOLD:
                            # There's a pause — include a tightened version
                            src_out = word.end + min(self.PAUSE_TARGET, gap_to_next)
                        else:
                            src_out = word.end + self.POST_WORD_GAP_MIN

                    # Snap to frame grid (floor for audio safety)
                    src_in = self._snap(src_in, "floor")
                    src_out = self._snap(src_out, "ceil")

                    seg_duration = src_out - src_in
                    seg = CutSegment(
                        start=round(output_cursor, 6),
                        end=round(output_cursor + seg_duration, 6),
                        source_in=round(src_in, 6),
                        source_out=round(src_out, 6),
                        seg_type="speech",
                    )
                    segments.append(seg)
                    output_cursor += seg_duration

                    # AI mode: inject micro-pause at sentence boundaries
                    if (self.mode == "ai_generated" and not is_last
                            and _SENTENCE_END.search(word.w)):
                        gap_to_next = run[i + 1].start - word.end
                        if gap_to_next < 0.08:
                            pause_dur = round(
                                (self.AI_MICRO_PAUSE_MIN + self.AI_MICRO_PAUSE_MAX) / 2, 3
                            )
                            # This pause is silence — no source audio
                            segments.append(CutSegment(
                                start=round(output_cursor, 6),
                                end=round(output_cursor + pause_dur, 6),
                                source_in=round(word.end, 6),
                                source_out=round(word.end + pause_dur, 6),
                                seg_type="pause",
                            ))
                            output_cursor += pause_dur

                    if not is_last:
                        last_cut_source = run[i + 1].start - self.PRE_WORD_GAP_MAX
                        seg_word_start_idx = i + 1

        return self._finalize_segments(segments, kept)

    def _finalize_segments(self, segments: list[CutSegment], words: list[Word]) -> list[CutSegment]:
        """Post-process a cut plan.

        1. Tighten pauses *inside* speech segments (plan_cuts only tightens pauses that
           happen to fall on a cut point, so 1-1.5 s gaps could survive as dead air).
           Each pause > PAUSE_THRESHOLD is reduced to ~PAUSE_TARGET (+ a small AI breath).
        2. Remove source overlaps between consecutive speech segments (post-word and
           pre-word gaps overlap when words are close), which would repeat audio.
        3. Snap to frames and recompute the output timeline.
        """
        keep_tail = self.POST_WORD_GAP_MAX + (0.08 if self.mode == "ai_generated" else 0.0)
        split: list[CutSegment] = []
        for seg in segments:
            if seg.seg_type != "speech":
                split.append(seg)
                continue
            src_in = seg.source_in
            inner = [w for w in words if seg.source_in < w.start and w.end < seg.source_out]
            for w1, w2 in zip(inner, inner[1:]):
                if w2.start - w1.end > self.PAUSE_THRESHOLD:
                    split.append(CutSegment(0, 0, src_in, w1.end + keep_tail, "speech"))
                    src_in = w2.start - self.PRE_WORD_GAP_MAX
            split.append(CutSegment(0, 0, src_in, seg.source_out, "speech"))

        cleaned: list[CutSegment] = []
        last_out = 0.0
        for seg in split:
            if seg.seg_type == "speech":
                seg.source_in = self._snap(max(seg.source_in, last_out), "floor")
                if seg.source_in < last_out - 1e-6:
                    seg.source_in = self._snap(last_out, "ceil")
                seg.source_out = self._snap(seg.source_out, "ceil")
                if seg.source_out - seg.source_in < self.frame_dur:
                    continue
                last_out = seg.source_out
            cleaned.append(seg)

        cursor = 0.0
        for seg in cleaned:
            n = max(1, round((seg.source_out - seg.source_in) / self.frame_dur))
            seg.source_out = round(seg.source_in + n * self.frame_dur, 6)
            seg.start = round(cursor, 6)
            seg.end = round(cursor + n * self.frame_dur, 6)
            cursor += n * self.frame_dur
        return cleaned

    @staticmethod
    def remap_words(words: list[dict], segments: list[CutSegment]) -> list[dict]:
        """Map word timestamps from source time to the cut (output) timeline.

        Words that fall in removed material are dropped. Use this before rendering
        captions or placing word-synced SFX on an edited video.
        """
        speech = [s for s in segments if s.seg_type == "speech"]
        out = []
        for w in words:
            for s in speech:
                if s.source_in - 0.02 <= w["start"] < s.source_out:
                    st = s.start + max(0.0, w["start"] - s.source_in)
                    en = s.start + min(w["end"], s.source_out) - s.source_in
                    out.append({**w, "start": round(st, 3), "end": round(max(en, st + 0.05), 3),
                                "source_start": w["start"]})
                    break
        return out

    # ------------------------------------------------------------------
    # Edge check
    # ------------------------------------------------------------------

    def edge_check(self, audio_path: str, segments: list[CutSegment],
                   threshold_db: Optional[float] = None) -> list[int]:
        """Check first/last 60 ms of each speech segment for clipped words.

        Uses FFmpeg astats to measure peak dB at the edges. Returns indices
        of segments that likely clip a word (peak above threshold).
        """
        if threshold_db is None:
            threshold_db = self.EDGE_CHECK_THRESHOLD_DB
        audio = pathlib.Path(audio_path)
        if not audio.exists():
            raise FileNotFoundError(f"Audio not found: {audio}")

        flagged: list[int] = []
        window = self.EDGE_CHECK_WINDOW

        for idx, seg in enumerate(segments):
            if seg.seg_type != "speech":
                continue
            for label, t_start in [("head", seg.source_in), ("tail", seg.source_out - window)]:
                if t_start < 0:
                    t_start = 0.0
                cmd = [
                    "ffmpeg", "-v", "error",
                    "-ss", f"{t_start:.4f}", "-t", f"{window:.4f}",
                    "-i", str(audio),
                    "-af", "astats=metadata=1:reset=1,ametadata=print:key=lavfi.astats.Overall.Peak_level",
                    "-f", "null", "-",
                ]
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
                # Parse peak level from stderr
                peak = -100.0
                for line in result.stderr.splitlines():
                    if "Peak_level" in line:
                        try:
                            val = float(line.split("=")[-1])
                            peak = max(peak, val)
                        except ValueError:
                            pass
                if peak > threshold_db:
                    flagged.append(idx)
                    break  # one flag per segment is enough

        return flagged

    def widen_flagged(self, segments: list[CutSegment], flagged: list[int],
                      widen_by: float = 0.04) -> list[CutSegment]:
        """Widen flagged segments' source bounds to avoid clipping words.

        Adjusts source_in earlier or source_out later by `widen_by` seconds,
        and recomputes output timeline positions.
        """
        for idx in flagged:
            seg = segments[idx]
            # Widen both ends
            seg.source_in = max(0.0, seg.source_in - widen_by)
            seg.source_out += widen_by

        # Recompute output timeline
        cursor = 0.0
        for seg in segments:
            dur = seg.source_out - seg.source_in
            seg.start = round(cursor, 6)
            seg.end = round(cursor + dur, 6)
            cursor += dur

        return segments

    # ------------------------------------------------------------------
    # FFmpeg command generation
    # ------------------------------------------------------------------

    def generate_ffmpeg_cuts(self, source_path: str, segments: list[CutSegment],
                            output_dir: str) -> list[str]:
        """Cut source video into individual segment files.

        Returns list of output file paths.
        """
        src = pathlib.Path(source_path)
        out_dir = pathlib.Path(output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

        if not src.exists():
            raise FileNotFoundError(f"Source not found: {src}")

        output_files: list[str] = []
        for i, seg in enumerate(segments):
            out_path = out_dir / f"seg_{i:04d}.mp4"
            duration = seg.source_out - seg.source_in

            if seg.seg_type == "pause":
                # Generate a silent filler frame for the pause duration (technical FFmpeg black,
                # see brand.FFMPEG_BLACK; the composer itself holds the previous frame instead)
                cmd = [
                    "ffmpeg", "-v", "error", "-y",
                    "-f", "lavfi", "-i", f"color=c={_brand.FFMPEG_BLACK}:s=1080x1920:r={self.fps}:d={duration:.4f}",
                    "-f", "lavfi", "-i", f"anullsrc=r=48000:cl=stereo:d={duration:.4f}",
                    "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23",
                    "-c:a", "aac", "-b:a", "128k",
                    "-shortest",
                    str(out_path),
                ]
            else:
                cmd = [
                    "ffmpeg", "-v", "error", "-y",
                    "-ss", f"{seg.source_in:.4f}",
                    "-t", f"{duration:.4f}",
                    "-i", str(src),
                    "-c:v", "libx264", "-preset", "fast", "-crf", "18",
                    "-c:a", "aac", "-b:a", "192k",
                    "-r", str(self.fps),
                    "-video_size", "1080x1920",
                    str(out_path),
                ]

            subprocess.run(cmd, check=True, timeout=120)
            output_files.append(str(out_path))

        return output_files

    def generate_concat_filter(self, segment_files: list[str], output_path: str) -> str:
        """Stitch segment files into one video using FFmpeg concat demuxer.

        Writes a concat list file, runs FFmpeg, and returns the command used.
        """
        if not segment_files:
            raise ValueError("No segment files to concatenate")

        out = pathlib.Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)

        # Write concat list
        list_path = out.parent / f"{out.stem}_concat.txt"
        with open(list_path, "w", encoding="utf-8") as f:
            for sf in segment_files:
                # FFmpeg concat demuxer needs forward slashes and 'file' prefix
                safe = pathlib.Path(sf).resolve().as_posix()
                f.write(f"file '{safe}'\n")

        cmd = [
            "ffmpeg", "-v", "error", "-y",
            "-f", "concat", "-safe", "0",
            "-i", str(list_path),
            "-c:v", "libx264", "-preset", "slow", "-crf", "16",
            "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart",
            str(out),
        ]

        subprocess.run(cmd, check=True, timeout=600)
        return " ".join(str(c) for c in cmd)

    # ------------------------------------------------------------------
    # Convenience: single-pass cut (for simple use)
    # ------------------------------------------------------------------

    def quick_cut(self, source_path: str, words_json_path: str,
                  output_path: str, work_dir: Optional[str] = None) -> str:
        """All-in-one: load transcript → plan cuts → cut → concat → output.

        Returns path to the final cut video.
        """
        words = self.load_transcript(words_json_path)
        if not words:
            raise ValueError("Empty transcript — nothing to cut")

        if self.mode == "recorded":
            words = self.detect_retakes(words)

        total_dur = words[-1].end + 0.5 if words else 10.0
        arc = self.compute_energy_arc(total_dur)
        segments = self.plan_cuts(words, arc, total_dur)

        if not segments:
            raise ValueError("No segments produced — check transcript")

        if work_dir is None:
            work_dir = str(pathlib.Path(output_path).parent / "cuts")

        files = self.generate_ffmpeg_cuts(source_path, segments, work_dir)
        self.generate_concat_filter(files, output_path)
        return output_path

    # ------------------------------------------------------------------
    # Export / import segments as JSON
    # ------------------------------------------------------------------

    def segments_to_json(self, segments: list[CutSegment], path: str) -> None:
        """Save segment plan as JSON for inspection or reuse."""
        data = [asdict(s) for s in segments]
        pathlib.Path(path).write_text(
            json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    def segments_from_json(self, path: str) -> list[CutSegment]:
        """Load segment plan from JSON."""
        data = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
        return [CutSegment(**d) for d in data]


# ---------------------------------------------------------------------------
# CLI demo
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import sys

    # Demo: show energy arcs and cut planning with synthetic data
    if len(sys.argv) >= 2 and sys.argv[1] == "--demo":
        engine = CutEngine(mode="ai_generated", fps=30)

        # Synthetic 60-second transcript: a word every ~0.5s
        words = []
        t = 0.2
        for i in range(120):
            w_text = f"word{i}"
            if i % 15 == 14:
                w_text += "."  # sentence end every ~7.5s
            dur = 0.25 + (i % 3) * 0.05
            words.append(Word(w=w_text, start=round(t, 3), end=round(t + dur, 3)))
            t += dur + 0.12 + (0.6 if i % 15 == 14 else 0)  # bigger gap at sentence ends

        total = words[-1].end + 0.5
        print(f"Synthetic transcript: {len(words)} words, {total:.1f}s")

        arc = engine.compute_energy_arc(total)
        print(f"\nEnergy arc ({len(arc)} points):")
        for p in arc[::10]:
            bar = "█" * int(p["energy"] * 20)
            print(f"  {p['time']:6.1f}s  energy={p['energy']:.2f}  interval={p['target_cut_interval']:.1f}s  {bar}")

        segments = engine.plan_cuts(words, arc, total)
        print(f"\nPlanned {len(segments)} segments:")
        for s in segments[:10]:
            print(f"  [{s.start:6.2f}-{s.end:6.2f}] src=[{s.source_in:.2f}-{s.source_out:.2f}] "
                  f"dur={s.duration:.2f}s type={s.seg_type}")
        if len(segments) > 10:
            print(f"  ... and {len(segments) - 10} more")

        total_output = sum(s.duration for s in segments)
        print(f"\nTotal output: {total_output:.1f}s (from {total:.1f}s source)")
        print(f"Segments: {sum(1 for s in segments if s.seg_type == 'speech')} speech, "
              f"{sum(1 for s in segments if s.seg_type == 'pause')} pauses")

    elif len(sys.argv) >= 3:
        # Real usage: cut_engine.py <source.mp4> <words.json> [output.mp4] [--mode ai_generated]
        source = sys.argv[1]
        words_json = sys.argv[2]
        output = sys.argv[3] if len(sys.argv) > 3 and not sys.argv[3].startswith("--") else "cut_output.mp4"

        mode = "ai_generated"
        for i, arg in enumerate(sys.argv):
            if arg == "--mode" and i + 1 < len(sys.argv):
                mode = sys.argv[i + 1]

        engine = CutEngine(mode=mode)
        result = engine.quick_cut(source, words_json, output)
        print(f"Done: {result}")

    else:
        print("Usage:")
        print("  python cut_engine.py --demo                     # show synthetic demo")
        print("  python cut_engine.py source.mp4 words.json [output.mp4] [--mode ai_generated]")
