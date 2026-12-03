#!/usr/bin/env python3
"""Audio mixer for the video-editing skill.

Handles voice cutting, music bed mixing with ducking, SFX placement,
auto-generated SFX, validation, and LUFS normalization.  All audio
processing runs through FFmpeg — no external audio libraries required.

Usage as a library:
    from audio_mixer import AudioMixer
    mx = AudioMixer(mode="ai_generated")
    mx.add_voice("voice.wav", segments=[{"start": 0.5, "end": 3.2}, ...])
    mx.add_music("beat.mp3", backtimed=True, total_duration=78.0)
    mx.add_sfx("click.wav", time=1.23, sfx_type="click")
    mx.render_mix("mix.wav", total_duration=78.0)

Standalone demo:
    python audio_mixer.py          # generates a short demo mix
"""
from __future__ import annotations

import json
import logging
import math
import pathlib
import random
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from typing import Optional

log = logging.getLogger("audio_mixer")

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

LEVEL_DEFAULTS: dict[str, float] = {
    "voice":          -3,
    "music":         -22,
    "music_ducked":  -30,
    "transition_sfx":-20,
    "click":         -25,
    "pop":           -30,
    "typing":        -28,
    "movement":      -28,
    "texture":       -35,
}

LEVEL_DEFAULTS_AI: dict[str, float] = {
    **LEVEL_DEFAULTS,
    "music":         -20,   # louder music compensates for flat AI delivery
    "music_ducked":  -28,
    "click":         -23,
}

SFX_TYPES = ("click", "pop", "riser", "hit", "typing", "movement", "texture")


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class VoiceEntry:
    path: str
    segments: list[dict]        # [{"start": float, "end": float}, ...]
    level_db: float = -3


@dataclass
class MusicEntry:
    path: str
    level_db: float = -22
    duck_under_voice: bool = True
    duck_level_db: float = -30
    duck_attack: float = 0.1    # seconds
    duck_release: float = 0.3   # seconds
    backtimed: bool = True
    total_duration: Optional[float] = None


@dataclass
class SfxEvent:
    path: str
    time: float                 # seconds from start
    level_db: float = -25
    sfx_type: str = "click"
    label: str = ""


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _ffmpeg(*args: str, check: bool = True, capture: bool = False) -> subprocess.CompletedProcess:
    """Run an FFmpeg / FFprobe command."""
    cmd = [str(a) for a in args]
    if not shutil.which(cmd[0]):
        raise FileNotFoundError(f"{cmd[0]} not found on PATH")
    kw: dict = {"check": check}
    if capture:
        kw["capture_output"] = True
        kw["text"] = True
    else:
        kw["stdout"] = subprocess.DEVNULL
        kw["stderr"] = subprocess.PIPE
        kw["text"] = True
    return subprocess.run(cmd, **kw)


def _probe_duration(path: str) -> float:
    """Return duration in seconds of an audio/video file."""
    r = _ffmpeg(
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "json", path,
        capture=True,
    )
    j = json.loads(r.stdout)
    return float(j["format"]["duration"])


def _db_to_volume(db: float) -> float:
    """Convert dBFS to FFmpeg volume multiplier."""
    return 10 ** (db / 20)


def _ensure_parent(p: pathlib.Path) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# AudioMixer
# ---------------------------------------------------------------------------

class AudioMixer:
    """Multi-layer audio mixer for short-form video editing."""

    def __init__(
        self,
        mode: str = "ai_generated",
        sample_rate: int = 48000,
        fps: int = 30,
        work_dir: Optional[str] = None,
    ):
        if mode not in ("ai_generated", "recorded", "motion_graphics"):
            raise ValueError(f"Unknown mode {mode!r}")
        self.mode = mode
        self.sample_rate = sample_rate
        self.fps = fps
        self._levels = dict(LEVEL_DEFAULTS_AI if mode == "ai_generated" else LEVEL_DEFAULTS)
        self._voices: list[VoiceEntry] = []
        self._music: list[MusicEntry] = []
        self._sfx: list[SfxEvent] = []
        self._work = pathlib.Path(work_dir) if work_dir else pathlib.Path(tempfile.mkdtemp(prefix="audiomix_"))
        self._work.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    # Layer management
    # ------------------------------------------------------------------

    def add_voice(
        self,
        path: str,
        segments: Optional[list[dict]] = None,
        level_db: Optional[float] = None,
    ) -> None:
        """Add a voice track.  *segments* selects time ranges to keep."""
        p = pathlib.Path(path)
        if not p.exists():
            raise FileNotFoundError(f"Voice file not found: {path}")
        lvl = level_db if level_db is not None else self._levels["voice"]
        self._voices.append(VoiceEntry(str(p), segments or [], lvl))

    def add_music(
        self,
        path: str,
        level_db: Optional[float] = None,
        duck_under_voice: bool = True,
        duck_level_db: Optional[float] = None,
        duck_attack: float = 0.1,
        duck_release: float = 0.3,
        backtimed: bool = True,
        total_duration: Optional[float] = None,
    ) -> None:
        """Add a music bed."""
        p = pathlib.Path(path)
        if not p.exists():
            raise FileNotFoundError(f"Music file not found: {path}")
        lvl = level_db if level_db is not None else self._levels["music"]
        duck_lvl = duck_level_db if duck_level_db is not None else self._levels["music_ducked"]
        self._music.append(MusicEntry(
            str(p), lvl, duck_under_voice, duck_lvl,
            duck_attack, duck_release, backtimed, total_duration,
        ))

    def add_sfx(
        self,
        path: str,
        time: float,
        level_db: Optional[float] = None,
        sfx_type: str = "click",
        label: str = "",
    ) -> None:
        """Place a single SFX at *time* seconds."""
        p = pathlib.Path(path)
        if not p.exists():
            log.warning("SFX file not found, skipping: %s", path)
            return
        lvl = level_db if level_db is not None else self._levels.get(sfx_type, -25)
        self._sfx.append(SfxEvent(str(p), time, lvl, sfx_type, label))

    def add_sfx_on_words(
        self,
        sfx_path: str,
        words: list[dict],
        level_db: Optional[float] = None,
        every_n: int = 1,
        vary_timing_ms: int = 0,
    ) -> None:
        """Place SFX on word appearances from a transcript.

        *words*: list of ``{"w": str, "start": float, "end": float, ...}``
        """
        n = max(1, every_n)
        # In AI mode default to every word; in recorded every other
        if self.mode == "ai_generated" and every_n == 1:
            n = 1
        for i, w in enumerate(words):
            if i % n != 0:
                continue
            offset = random.randint(-vary_timing_ms, vary_timing_ms) / 1000 if vary_timing_ms else 0
            t = max(0.0, w["start"] + offset)
            self.add_sfx(sfx_path, t, level_db, sfx_type="click", label=w.get("w", ""))

    def add_sfx_on_cuts(
        self,
        sfx_path: str,
        cut_times: list[float],
        level_db: Optional[float] = None,
    ) -> None:
        """Place SFX on cut points (hits / risers)."""
        lvl = level_db if level_db is not None else self._levels["transition_sfx"]
        for t in cut_times:
            self.add_sfx(sfx_path, t, lvl, sfx_type="hit", label="cut")

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    def validate_no_repeats(self, min_gap: float = 2.0) -> list[str]:
        """Warn if the same SFX file plays within *min_gap* seconds."""
        warnings: list[str] = []
        by_file: dict[str, list[float]] = {}
        for s in sorted(self._sfx, key=lambda s: s.time):
            by_file.setdefault(s.path, []).append(s.time)
        for path, times in by_file.items():
            for a, b in zip(times, times[1:]):
                if b - a < min_gap:
                    warnings.append(
                        f"Repeat within {min_gap}s: {pathlib.Path(path).name} at {a:.2f}s and {b:.2f}s (gap {b-a:.2f}s)"
                    )
        return warnings

    def validate_no_stacking(self, max_simultaneous: int = 3) -> list[str]:
        """Warn if too many SFX overlap at any moment."""
        warnings: list[str] = []
        events = sorted(self._sfx, key=lambda s: s.time)
        for i, ev in enumerate(events):
            count = sum(
                1 for other in events
                if other is not ev and abs(other.time - ev.time) < 0.05
            )
            if count >= max_simultaneous:
                warnings.append(
                    f"Too many SFX stacked at {ev.time:.2f}s ({count + 1} sounds within 50 ms)"
                )
        return warnings

    def validate_no_dead_air(
        self,
        voice_segments: list[dict],
        max_silence: float = 0.5,
    ) -> list[dict]:
        """Find gaps where neither voice nor music is playing."""
        gaps: list[dict] = []
        has_music = len(self._music) > 0
        if has_music:
            return gaps  # music fills all gaps
        segs = sorted(voice_segments, key=lambda s: s["start"])
        for a, b in zip(segs, segs[1:]):
            gap = b["start"] - a["end"]
            if gap > max_silence:
                gaps.append({"start": a["end"], "end": b["start"], "gap": round(gap, 3)})
        return gaps

    # ------------------------------------------------------------------
    # Auto-generate SFX
    # ------------------------------------------------------------------

    def generate_click(
        self, output_path: str, freq: int = 1000, duration: float = 0.05,
    ) -> str:
        """Generate a click/tick SFX with FFmpeg's sine source."""
        out = pathlib.Path(output_path)
        _ensure_parent(out)
        # Short sine burst with fast fade-out
        _ffmpeg(
            "ffmpeg", "-y", "-v", "error",
            "-f", "lavfi", "-i",
            f"sine=frequency={freq}:duration={duration}",
            "-af", f"afade=t=out:st=0:d={duration},volume=0.8",
            "-ar", str(self.sample_rate), "-ac", "1",
            str(out),
        )
        return str(out)

    def generate_pop(
        self, output_path: str, freq: int = 400, duration: float = 0.08,
    ) -> str:
        """Generate a soft pop SFX — descending tone with quick fade."""
        out = pathlib.Path(output_path)
        _ensure_parent(out)
        # Descending sweep for a pop feel
        expr = f"sin(2*PI*{freq}*(1-t/{duration})*t)*exp(-t/{duration*0.3})"
        _ffmpeg(
            "ffmpeg", "-y", "-v", "error",
            "-f", "lavfi", "-i",
            f"aevalsrc={expr}:s={self.sample_rate}:d={duration}",
            "-af", "volume=0.6",
            "-ac", "1", str(out),
        )
        return str(out)

    def generate_riser(
        self,
        output_path: str,
        start_freq: int = 200,
        end_freq: int = 2000,
        duration: float = 1.0,
    ) -> str:
        """Generate a frequency-sweep riser."""
        out = pathlib.Path(output_path)
        _ensure_parent(out)
        # Exponential sweep with amplitude envelope
        expr = (
            f"sin(2*PI*{start_freq}*exp(log({end_freq}/{start_freq})*t/{duration})*t/{duration})"
            f"*(0.5+0.5*t/{duration})"
        )
        _ffmpeg(
            "ffmpeg", "-y", "-v", "error",
            "-f", "lavfi", "-i",
            f"aevalsrc={expr}:s={self.sample_rate}:d={duration}",
            "-af", f"afade=t=in:d={duration*0.1},afade=t=out:st={duration*0.85}:d={duration*0.15},volume=0.7",
            "-ac", "1", str(out),
        )
        return str(out)

    def generate_default_sfx_library(self, folder: str) -> dict[str, str]:
        """Generate a minimal set of SFX into *folder*.  Returns {type: path}."""
        d = pathlib.Path(folder)
        d.mkdir(parents=True, exist_ok=True)
        lib: dict[str, str] = {}
        lib["click"] = self.generate_click(str(d / "click.wav"), freq=1200, duration=0.04)
        lib["click_alt"] = self.generate_click(str(d / "click_alt.wav"), freq=800, duration=0.05)
        lib["pop"] = self.generate_pop(str(d / "pop.wav"), freq=350, duration=0.09)
        lib["pop_alt"] = self.generate_pop(str(d / "pop_alt.wav"), freq=500, duration=0.07)
        lib["riser_short"] = self.generate_riser(str(d / "riser_short.wav"), 300, 1500, 0.6)
        lib["riser_long"] = self.generate_riser(str(d / "riser_long.wav"), 150, 2500, 1.2)
        lib["hit"] = self.generate_click(str(d / "hit.wav"), freq=80, duration=0.12)
        log.info("Generated %d SFX in %s", len(lib), d)
        return lib

    # ------------------------------------------------------------------
    # Micro-pause injection (AI mode)
    # ------------------------------------------------------------------

    def inject_micro_pauses(
        self,
        voice_path: str,
        output_path: str,
        pause_positions: list[float],
        pause_duration: float = 0.15,
    ) -> str:
        """Insert short silences at *pause_positions* (seconds) in the voice.

        Splits the audio at each position, inserts a generated silence,
        and concatenates.  Returns the new file path.
        """
        out = pathlib.Path(output_path)
        _ensure_parent(out)
        total = _probe_duration(voice_path)
        positions = sorted(set(p for p in pause_positions if 0 < p < total))
        if not positions:
            # Nothing to do — copy
            _ffmpeg("ffmpeg", "-y", "-v", "error", "-i", voice_path, "-c", "copy", str(out))
            return str(out)

        # Build a concat file: segment, silence, segment, silence, …
        concat = self._work / "micro_pause_concat.txt"
        seg_paths: list[str] = []
        boundaries = [0.0] + positions + [total]

        # Generate the silence
        silence_path = self._work / "micro_silence.wav"
        _ffmpeg(
            "ffmpeg", "-y", "-v", "error",
            "-f", "lavfi", "-i", f"anullsrc=r={self.sample_rate}:cl=mono",
            "-t", str(pause_duration), str(silence_path),
        )

        for i, (a, b) in enumerate(zip(boundaries, boundaries[1:])):
            seg = self._work / f"voice_seg_{i:04d}.wav"
            _ffmpeg(
                "ffmpeg", "-y", "-v", "error",
                "-i", voice_path, "-ss", str(a), "-t", str(b - a),
                "-ar", str(self.sample_rate), "-ac", "1", str(seg),
            )
            seg_paths.append(str(seg))

        lines: list[str] = []
        for i, sp in enumerate(seg_paths):
            lines.append(f"file '{sp}'")
            if i < len(seg_paths) - 1:  # silence between segments, not after the last
                lines.append(f"file '{silence_path}'")
        concat.write_text("\n".join(lines), encoding="utf-8")

        _ffmpeg(
            "ffmpeg", "-y", "-v", "error",
            "-f", "concat", "-safe", "0", "-i", str(concat),
            "-ar", str(self.sample_rate), "-ac", "1", str(out),
        )
        return str(out)

    # ------------------------------------------------------------------
    # Event log
    # ------------------------------------------------------------------

    def build_event_log(self) -> list[dict]:
        """Return a JSON-serialisable log of every placed sound."""
        events: list[dict] = []
        for v in self._voices:
            if v.segments:
                for seg in v.segments:
                    events.append({
                        "file": v.path, "start": seg["start"], "end": seg["end"],
                        "level_db": v.level_db, "type": "voice", "label": "voice segment",
                    })
            else:
                events.append({
                    "file": v.path, "start": 0, "end": None,
                    "level_db": v.level_db, "type": "voice", "label": "full voice",
                })
        for m in self._music:
            events.append({
                "file": m.path, "start": 0, "end": None,
                "level_db": m.level_db, "type": "music",
                "label": f"{'backtimed ' if m.backtimed else ''}{'ducked' if m.duck_under_voice else 'flat'}",
            })
        for s in sorted(self._sfx, key=lambda s: s.time):
            events.append({
                "file": s.path, "start": s.time, "end": None,
                "level_db": s.level_db, "type": s.sfx_type, "label": s.label,
            })
        return events

    # ------------------------------------------------------------------
    # Build & render
    # ------------------------------------------------------------------

    def _prepare_voice(self, total_duration: float) -> Optional[pathlib.Path]:
        """Cut and level-adjust voice segments, return a single .wav."""
        if not self._voices:
            return None
        parts: list[pathlib.Path] = []
        for vi, v in enumerate(self._voices):
            if v.segments:
                # Segments are kept in timeline order. Each may carry source_in/source_out
                # (CutEngine output) or start/end (source times). seg_type "pause" = silence.
                for si, seg in enumerate(v.segments):
                    p = self._work / f"voice_{vi}_seg_{si:04d}.wav"
                    src_in = seg.get("source_in", seg.get("start"))
                    src_out = seg.get("source_out", seg.get("end"))
                    if seg.get("seg_type") == "pause":
                        _ffmpeg(
                            "ffmpeg", "-y", "-v", "error",
                            "-f", "lavfi", "-i", f"anullsrc=r={self.sample_rate}:cl=mono",
                            "-t", f"{src_out - src_in:.4f}", str(p),
                        )
                        parts.append(p)
                        continue
                    _ffmpeg(
                        "ffmpeg", "-y", "-v", "error",
                        "-ss", f"{src_in:.4f}", "-i", v.path, "-t", f"{src_out - src_in:.4f}",
                        "-ar", str(self.sample_rate), "-ac", "1",
                        "-af", f"volume={_db_to_volume(v.level_db)}",
                        str(p),
                    )
                    parts.append(p)
            else:
                p = self._work / f"voice_{vi}_full.wav"
                _ffmpeg(
                    "ffmpeg", "-y", "-v", "error",
                    "-i", v.path,
                    "-ar", str(self.sample_rate), "-ac", "1",
                    "-af", f"volume={_db_to_volume(v.level_db)}",
                    str(p),
                )
                parts.append(p)

        if not parts:
            return None

        if len(parts) == 1:
            return parts[0]

        # Concat all voice parts
        concat_file = self._work / "voice_concat.txt"
        concat_file.write_text(
            "\n".join(f"file '{p}'" for p in parts), encoding="utf-8",
        )
        out = self._work / "voice_all.wav"
        _ffmpeg(
            "ffmpeg", "-y", "-v", "error",
            "-f", "concat", "-safe", "0", "-i", str(concat_file),
            "-ar", str(self.sample_rate), "-ac", "1", str(out),
        )
        return out

    def _prepare_music(self, total_duration: float, voice_path: Optional[pathlib.Path]) -> Optional[pathlib.Path]:
        """Prepare the music bed: trim/backtime, optionally duck under voice."""
        if not self._music:
            return None
        m = self._music[0]  # one music bed at a time
        music_dur = _probe_duration(m.path)

        # Determine start offset for backtiming
        ss = 0.0
        if m.backtimed and m.total_duration and music_dur > m.total_duration:
            ss = music_dur - m.total_duration

        trimmed = self._work / "music_trimmed.wav"
        _ffmpeg(
            "ffmpeg", "-y", "-v", "error",
            "-ss", str(ss), "-i", m.path,
            "-t", str(total_duration),
            "-ar", str(self.sample_rate), "-ac", "1",
            "-af", (
                f"volume={_db_to_volume(m.level_db)},"
                f"afade=t=in:d=0.5,"
                f"afade=t=out:st={max(0, total_duration - 1.5)}:d=1.5"
            ),
            str(trimmed),
        )

        if not m.duck_under_voice or voice_path is None:
            return trimmed

        # Sidechain compress the music under the voice
        ducked = self._work / "music_ducked.wav"
        # Attack/release in ms for FFmpeg
        attack_ms = int(m.duck_attack * 1000)
        release_ms = int(m.duck_release * 1000)
        _ffmpeg(
            "ffmpeg", "-y", "-v", "error",
            "-i", str(trimmed), "-i", str(voice_path),
            "-filter_complex",
            (
                f"[1:a]apad[voice_pad];"
                f"[0:a][voice_pad]sidechaincompress="
                f"threshold=0.015:ratio=8:attack={attack_ms}:release={release_ms}"
                f":level_sc=1[ducked]"
            ),
            "-map", "[ducked]",
            "-ar", str(self.sample_rate), "-ac", "1",
            "-t", str(total_duration),
            str(ducked),
        )
        return ducked

    def _prepare_sfx_mix(self, total_duration: float) -> Optional[pathlib.Path]:
        """Mix all SFX events into a single track."""
        if not self._sfx:
            return None

        events = sorted(self._sfx, key=lambda s: s.time)

        # For small numbers, use adelay + amix in one command
        # For large numbers, batch in groups of 30
        BATCH = 30
        batches: list[list[SfxEvent]] = []
        for i in range(0, len(events), BATCH):
            batches.append(events[i:i + BATCH])

        batch_files: list[pathlib.Path] = []
        for bi, batch in enumerate(batches):
            out = self._work / f"sfx_batch_{bi:03d}.wav"
            # Generate silence base track
            inputs = [
                "-f", "lavfi", "-i",
                f"anullsrc=r={self.sample_rate}:cl=mono",
            ]
            filter_parts: list[str] = []
            mix_inputs: list[str] = ["[base]"]

            for si, sfx in enumerate(batch):
                idx = si + 1  # 0 is the silence base
                inputs.extend(["-i", sfx.path])
                delay_ms = max(0, int(sfx.time * 1000))
                vol = _db_to_volume(sfx.level_db)
                filter_parts.append(
                    f"[{idx}:a]adelay={delay_ms}|{delay_ms},volume={vol:.4f},apad[s{si}]"
                )
                mix_inputs.append(f"[s{si}]")

            n_inputs = len(batch) + 1
            filter_parts.insert(0, f"[0:a]atrim=0:{total_duration},asetpts=PTS-STARTPTS[base]")
            filter_graph = ";".join(filter_parts)
            filter_graph += f";{''.join(mix_inputs)}amix=inputs={n_inputs}:normalize=0,atrim=0:{total_duration}[out]"

            cmd = [
                "ffmpeg", "-y", "-v", "error",
                *inputs,
                "-filter_complex", filter_graph,
                "-map", "[out]",
                "-ar", str(self.sample_rate), "-ac", "1",
                "-t", str(total_duration),
                str(out),
            ]
            _ffmpeg(*cmd)
            batch_files.append(out)

        if len(batch_files) == 1:
            return batch_files[0]

        # Mix batches together
        final = self._work / "sfx_all.wav"
        inputs_args: list[str] = []
        mix_labels: list[str] = []
        for i, bf in enumerate(batch_files):
            inputs_args.extend(["-i", str(bf)])
            mix_labels.append(f"[{i}:a]")
        fg = f"{''.join(mix_labels)}amix=inputs={len(batch_files)}:normalize=0[out]"
        _ffmpeg(
            "ffmpeg", "-y", "-v", "error",
            *inputs_args,
            "-filter_complex", fg, "-map", "[out]",
            "-ar", str(self.sample_rate), "-ac", "1",
            "-t", str(total_duration),
            str(final),
        )
        return final

    def generate_mix_command(self, output_path: str, total_duration: float) -> str:
        """Return a human-readable description of the mix strategy.

        The actual rendering is done by :meth:`render_mix`; this method
        is for logging, debugging, and documentation.
        """
        lines = [f"# Audio mix plan — mode={self.mode}, duration={total_duration}s"]
        lines.append(f"# Voices: {len(self._voices)}")
        lines.append(f"# Music beds: {len(self._music)}")
        lines.append(f"# SFX events: {len(self._sfx)}")
        lines.append("")
        lines.append("1. Cut and level-adjust voice segments → voice_all.wav")
        if self._music:
            m = self._music[0]
            lines.append(f"2. Prepare music bed (level {m.level_db} dB, {'backtimed' if m.backtimed else 'from start'})")
            if m.duck_under_voice:
                lines.append(f"   → sidechain-compress under voice (attack {m.duck_attack}s, release {m.duck_release}s)")
        if self._sfx:
            lines.append(f"3. Place {len(self._sfx)} SFX events (batched in groups of 30)")
        lines.append("4. Mix voice + music + SFX with amix (normalize=0)")
        lines.append("5. Two-pass loudnorm to -14 LUFS, TP -1 dB")
        lines.append(f"6. Output → {output_path}")
        return "\n".join(lines)

    def render_mix(self, output_path: str, total_duration: float) -> str:
        """Execute the full mix pipeline and return the output path."""
        out = pathlib.Path(output_path)
        _ensure_parent(out)

        log.info("Preparing voice …")
        voice = self._prepare_voice(total_duration)
        log.info("Preparing music …")
        music = self._prepare_music(total_duration, voice)
        log.info("Preparing SFX …")
        sfx = self._prepare_sfx_mix(total_duration)

        # Collect tracks to mix
        tracks: list[pathlib.Path] = []
        if voice:
            # Pad voice to total_duration
            padded = self._work / "voice_padded.wav"
            _ffmpeg(
                "ffmpeg", "-y", "-v", "error",
                "-i", str(voice),
                "-af", f"apad=whole_dur={total_duration}",
                "-ar", str(self.sample_rate), "-ac", "1",
                "-t", str(total_duration), str(padded),
            )
            tracks.append(padded)
        if music:
            tracks.append(music)
        if sfx:
            tracks.append(sfx)

        if not tracks:
            log.warning("No audio layers to mix")
            # Generate silence
            _ffmpeg(
                "ffmpeg", "-y", "-v", "error",
                "-f", "lavfi", "-i", f"anullsrc=r={self.sample_rate}:cl=mono",
                "-t", str(total_duration), str(out),
            )
            return str(out)

        # --- Final mix ---
        raw_mix = self._work / "mix_raw.wav"
        if len(tracks) == 1:
            raw_mix = tracks[0]
        else:
            inputs_args: list[str] = []
            labels: list[str] = []
            for i, t in enumerate(tracks):
                inputs_args.extend(["-i", str(t)])
                labels.append(f"[{i}:a]")
            fg = f"{''.join(labels)}amix=inputs={len(tracks)}:normalize=0,alimiter=limit=0.95[out]"
            _ffmpeg(
                "ffmpeg", "-y", "-v", "error",
                *inputs_args,
                "-filter_complex", fg, "-map", "[out]",
                "-ar", str(self.sample_rate), "-ac", "1",
                "-t", str(total_duration), str(raw_mix),
            )

        # --- Two-pass loudness normalization ---
        log.info("Normalising loudness (two-pass) …")
        # Pass 1: measure
        r = _ffmpeg(
            "ffmpeg", "-hide_banner", "-nostats",
            "-i", str(raw_mix),
            "-af", "loudnorm=I=-14:TP=-1:LRA=11:print_format=json",
            "-f", "null", "-",
            capture=True,
        )
        # Parse measured values from stderr (or stdout)
        text = r.stderr if r.stderr else r.stdout
        # Find the JSON block
        match = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", text, re.DOTALL)
        if match:
            measured = json.loads(match.group())
            mi = measured.get("input_i", "-14")
            mtp = measured.get("input_tp", "-1")
            mlra = measured.get("input_lra", "11")
            mt = measured.get("input_thresh", "-24")
            # Pass 2: apply
            _ffmpeg(
                "ffmpeg", "-y", "-v", "error",
                "-i", str(raw_mix),
                "-af", (
                    f"loudnorm=I=-14:TP=-1:LRA=11:"
                    f"measured_I={mi}:measured_TP={mtp}:"
                    f"measured_LRA={mlra}:measured_thresh={mt}:"
                    f"linear=true"
                ),
                "-ar", str(self.sample_rate), "-ac", "1",
                str(out),
            )
        else:
            # Fallback: single-pass
            log.warning("Could not parse loudnorm measurement; using single-pass")
            _ffmpeg(
                "ffmpeg", "-y", "-v", "error",
                "-i", str(raw_mix),
                "-af", "loudnorm=I=-14:TP=-1:LRA=11",
                "-ar", str(self.sample_rate), "-ac", "1",
                str(out),
            )

        # loudnorm in linear mode won't raise gain past the true-peak ceiling, so a
        # peaky mix can land ~1 LU under target. Top it up behind a limiter.
        got = self.verify_loudness(str(out)).get("integrated_lufs", 0)
        if got and got < -14.5:
            topped = self._work / "mix_topped.wav"
            _ffmpeg(
                "ffmpeg", "-y", "-v", "error", "-i", str(out),
                "-af", f"volume={-14.0 - got:.2f}dB,alimiter=limit={10 ** (-1.5 / 20):.4f}:level=false",
                "-ar", str(self.sample_rate), "-ac", "1", str(topped),
            )
            shutil.move(str(topped), str(out))
            log.info("Loudness topped up from %.1f LUFS", got)

        log.info("Mix rendered → %s", out)
        return str(out)

    def verify_loudness(self, path: str) -> dict:
        """Measure the loudness of a rendered file.

        Returns ``{"integrated_lufs": float, "true_peak": float, "lra": float}``.
        """
        r = _ffmpeg(
            "ffmpeg", "-hide_banner", "-nostats",
            "-i", path,
            "-af", "loudnorm=I=-14:TP=-1:LRA=11:print_format=json",
            "-f", "null", "-",
            capture=True,
        )
        text = r.stderr if r.stderr else r.stdout
        match = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", text, re.DOTALL)
        if not match:
            return {"integrated_lufs": 0, "true_peak": 0, "lra": 0}
        m = json.loads(match.group())
        return {
            "integrated_lufs": float(m.get("input_i", 0)),
            "true_peak": float(m.get("input_tp", 0)),
            "lra": float(m.get("input_lra", 0)),
        }


# ---------------------------------------------------------------------------
# CLI demo
# ---------------------------------------------------------------------------

def _demo():
    """Generate a short demo showing the mixer's capabilities."""
    import tempfile as _tf
    work = pathlib.Path(_tf.mkdtemp(prefix="audiomix_demo_"))
    print(f"Demo work directory: {work}")

    mx = AudioMixer(mode="ai_generated", work_dir=str(work / "mix"))

    # Generate a voice stand-in (5 seconds of 440 Hz tone)
    voice = work / "voice.wav"
    _ffmpeg(
        "ffmpeg", "-y", "-v", "error",
        "-f", "lavfi", "-i", "sine=frequency=440:duration=5",
        "-ar", "48000", "-ac", "1", str(voice),
    )

    # Generate a music stand-in (8 seconds of 220 Hz quiet tone)
    music = work / "music.wav"
    _ffmpeg(
        "ffmpeg", "-y", "-v", "error",
        "-f", "lavfi", "-i", "sine=frequency=220:duration=8",
        "-ar", "48000", "-ac", "1", str(music),
    )

    mx.add_voice(str(voice), level_db=-3)
    mx.add_music(str(music), backtimed=True, total_duration=6.0)

    # Generate SFX library and place some
    lib = mx.generate_default_sfx_library(str(work / "sfx"))
    mx.add_sfx(lib["click"], 0.5)
    mx.add_sfx(lib["pop"], 1.5, sfx_type="pop")
    mx.add_sfx(lib["hit"], 3.0, sfx_type="hit")
    mx.add_sfx(lib["riser_short"], 2.5, sfx_type="riser")

    # Validate
    for w in mx.validate_no_repeats():
        print(f"  ⚠ {w}")
    for w in mx.validate_no_stacking():
        print(f"  ⚠ {w}")

    # Mix plan
    print("\n" + mx.generate_mix_command(str(work / "demo_mix.wav"), 6.0))

    # Event log
    log_data = mx.build_event_log()
    print(f"\nEvent log: {len(log_data)} entries")

    # Render
    out = mx.render_mix(str(work / "demo_mix.wav"), 6.0)
    print(f"\nRendered: {out}")

    # Verify loudness
    loudness = mx.verify_loudness(out)
    print(f"Loudness: {loudness['integrated_lufs']:.1f} LUFS, "
          f"peak {loudness['true_peak']:.1f} dBTP, "
          f"LRA {loudness['lra']:.1f}")

    print(f"\nDemo files in: {work}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    _demo()
