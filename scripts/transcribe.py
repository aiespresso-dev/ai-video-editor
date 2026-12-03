#!/usr/bin/env python3
"""Transcribe a clip offline with word-level timestamps (faster-whisper). macOS, Windows and Linux.

Writes JSON: {"language": ..., "duration": ..., "words": [{"w": "hello", "start": 1.23, "end": 1.51, "p": 0.98}, ...],
              "segments": [{"start": .., "end": .., "text": ..}, ...]}
The first run downloads the speech model once (a few hundred MB) to the user's cache folder.

Usage:  python transcribe.py <video-or-audio> <out.json> [--model small.en|medium.en|small|medium|<local model dir>]
                             [--language en] [--device auto|cpu|cuda]
Tips:   English only -> small.en (fast) or medium.en (more accurate). Other languages -> small or medium + --language.

Robustness:
- Audio is decoded with the FFmpeg CLI into a numpy array instead of PyAV, so PyAV version mismatches
  (e.g. faster-whisper 1.2.x + av 19: "unexpected keyword argument 'metadata_errors'") can't break it.
- device=auto tries CUDA and falls back to CPU (int8) if the CUDA libraries (cuBLAS/cuDNN) are missing.
- If the Hub can't be reached but the model is cached, the cached copy is used (offline retry).
"""
import argparse
import json
import os
import subprocess
import sys

SAMPLE_RATE = 16000


def decode_audio(path: str):
    import numpy as np
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-nostdin", "-i", path, "-vn", "-ac", "1", "-ar", str(SAMPLE_RATE),
         "-f", "f32le", "-"],
        capture_output=True,
    )
    if r.returncode != 0:
        sys.exit(f"FFmpeg could not decode {path}: {r.stderr.decode(errors='replace')[:400]}")
    return np.frombuffer(r.stdout, dtype=np.float32)


def load_model(name: str, device: str):
    from faster_whisper import WhisperModel

    def _make(dev, ctype):
        try:
            return WhisperModel(name, device=dev, compute_type=ctype)
        except Exception as e:  # network hiccup while checking the Hub -> retry from cache
            if os.environ.get("HF_HUB_OFFLINE") == "1":
                raise
            print(f"  model load failed ({type(e).__name__}); retrying from local cache", file=sys.stderr)
            os.environ["HF_HUB_OFFLINE"] = "1"
            return WhisperModel(name, device=dev, compute_type=ctype)

    if device == "cpu":
        return _make("cpu", "int8"), "cpu"
    try:
        import ctranslate2
        has_cuda = ctranslate2.get_cuda_device_count() > 0
    except Exception:
        has_cuda = False
    if device == "cuda" or (device == "auto" and has_cuda):
        return _make("cuda", "float16"), "cuda"
    return _make("cpu", "int8"), "cpu"


def run(model, audio, lang):
    segments, info = model.transcribe(audio, language=lang, word_timestamps=True, vad_filter=False,
                                      condition_on_previous_text=False)  # keeps repeated retakes instead of smoothing them away
    words, segs = [], []
    for s in segments:  # generator: CUDA errors surface here, not at load time
        segs.append({"start": round(s.start, 3), "end": round(s.end, 3), "text": s.text.strip()})
        for w in s.words or []:
            words.append({"w": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3),
                          "p": round(w.probability, 3)})
    return info, words, segs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("media")
    ap.add_argument("out")
    ap.add_argument("--model", default="medium.en")
    ap.add_argument("--language", default=None)
    ap.add_argument("--device", default="auto", choices=["auto", "cpu", "cuda"])
    a = ap.parse_args()
    try:
        import faster_whisper  # noqa: F401
    except ImportError:
        sys.exit("faster-whisper is not installed. Run: pip install faster-whisper")

    lang = a.language or ("en" if a.model.rstrip("/\\").endswith(".en") else None)
    audio = decode_audio(a.media)
    model, dev = load_model(a.model, a.device)
    try:
        info, words, segs = run(model, audio, lang)
    except RuntimeError as e:
        msg = str(e).lower()
        if dev == "cuda" and any(k in msg for k in ("cublas", "cudnn", "cuda")):
            print(f"  CUDA unavailable ({e}); falling back to CPU", file=sys.stderr)
            model, dev = load_model(a.model, "cpu")
            info, words, segs = run(model, audio, lang)
        else:
            raise
    json.dump({"language": info.language, "duration": round(info.duration, 3), "words": words, "segments": segs},
              open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(words)} words, {len(segs)} segments, language {info.language}, device {dev} -> {a.out}")


if __name__ == "__main__":
    main()
