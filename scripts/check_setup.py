#!/usr/bin/env python3
"""Check that everything the video-editing skill needs is installed, on macOS, Windows and Linux.

Prints one line per tool (OK / MISSING / OPTIONAL) and, for anything missing, the install
command for this operating system. Changes nothing on the computer.

Usage:  python check_setup.py
"""
import importlib.util
import platform
import shutil
import subprocess
import sys

IS_MAC = platform.system() == "Darwin"
IS_WIN = platform.system() == "Windows"
IS_LIN = platform.system() == "Linux"

INSTALL = {
    "ffmpeg": {"mac": "brew install ffmpeg   (no Homebrew? see https://brew.sh)",
               "win": "winget install Gyan.FFmpeg   (then open a new terminal)",
               "lin": "sudo apt install ffmpeg   or   sudo dnf install ffmpeg"},
    "python": {"mac": "brew install python@3.12   or download from https://www.python.org",
               "win": "winget install Python.Python.3.12   (or python.org, tick 'Add python.exe to PATH')",
               "lin": "sudo apt install python3   or   sudo dnf install python3"},
    "faster_whisper": {"any": "pip install faster-whisper"},
    "pillow": {"any": "pip install Pillow"},
    "playwright": {"any": "pip install playwright   then   python -m playwright install chromium"},
    "rembg": {"any": "pip install rembg onnxruntime   (optional: cut the person out for words-behind-the-head)"},
    "edge_tts": {"any": "pip install edge-tts   (optional: text-to-speech voiceover generation)"},
}


def how(key):
    d = INSTALL[key]
    if "any" in d:
        return d["any"]
    return d["mac"] if IS_MAC else d["win"] if IS_WIN else d.get("lin", d.get("mac", ""))


def line(status, name, detail=""):
    print(f"[{status:8}] {name}" + (f"  -  {detail}" if detail else ""))


def has_module(name):
    return importlib.util.find_spec(name) is not None


def main():
    problems = 0
    print(f"System: {platform.system()} {platform.machine()}, Python {platform.python_version()}\n")

    v = sys.version_info
    if v < (3, 9):
        line("MISSING", "Python 3.10-3.13", "this Python is too old. Install: " + how("python")); problems += 1
    elif v >= (3, 14):
        line("WARNING", "Python version", "very new Python; speech-to-text packages may not install yet. If they fail, install Python 3.12: " + how("python"))
    else:
        line("OK", "Python", platform.python_version())

    for tool in ("ffmpeg", "ffprobe"):
        path = shutil.which(tool)
        if path:
            try:
                ver = subprocess.run([tool, "-version"], capture_output=True, text=True, timeout=20).stdout.split("\n")[0]
            except Exception:
                ver = "found"
            line("OK", tool, ver[:60])
        else:
            line("MISSING", tool, how("ffmpeg")); problems += 1

    if shutil.which("ffmpeg"):
        try:
            decs = subprocess.run(["ffmpeg", "-hide_banner", "-decoders"], capture_output=True, text=True, timeout=20).stdout
        except Exception:
            decs = ""
        if " libvpx-vp9 " in decs:
            line("OK", "FFmpeg libvpx-vp9 decoder (transparent HeyGen avatars)")
        else:
            line("WARNING", "FFmpeg libvpx-vp9 decoder", "needed to read transparent WebM avatars; install a full build: " + how("ffmpeg"))

    if has_module("faster_whisper"):
        line("OK", "faster-whisper (speech to text)")
    else:
        line("MISSING", "faster-whisper (speech to text)", how("faster_whisper")); problems += 1

    if has_module("PIL"):
        line("OK", "Pillow (caption rendering)")
    else:
        line("MISSING", "Pillow (caption rendering)", how("pillow")); problems += 1

    if has_module("playwright"):
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as p:
                b = p.chromium.launch()
                b.close()
            line("OK", "Playwright + Chromium (HTML graphics)")
        except Exception:
            line("OPTIONAL", "Chromium for Playwright", "python -m playwright install chromium   (needed for HTML canvas graphics)")
    else:
        line("OPTIONAL", "Playwright (HTML graphics)", how("playwright"))

    line("OK" if has_module("rembg") else "OPTIONAL", "rembg (person cut-out)", "" if has_module("rembg") else how("rembg"))
    line("OK" if has_module("edge_tts") else "OPTIONAL", "edge-tts (voiceover)", "" if has_module("edge_tts") else how("edge_tts"))

    # Brand settings (colours, logos, avatar / voice) - every script reads them from brand.json
    try:
        import pathlib
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import brand
        b = brand.load()
        line("OK", "brand.json", f"{b.name}, {b.mode} mode, accent {b.hex('accent')}")
    except Exception as e:
        first = str(e).splitlines()[0]
        line("MISSING", "brand.json", f"{first}  -> run the brand onboarding in SKILL.md section 1"); problems += 1

    # Check for GPU (useful for LatentSync and faster-whisper)
    gpu_found = False
    try:
        import torch
        if torch.cuda.is_available():
            gpu_name = torch.cuda.get_device_name(0)
            vram = torch.cuda.get_device_properties(0).total_mem / (1024**3)
            line("OK", f"GPU: {gpu_name} ({vram:.1f} GB VRAM)")
            gpu_found = True
    except ImportError:
        pass
    if not gpu_found:
        line("INFO", "GPU", "no CUDA GPU detected; transcription will use CPU (slower but works fine)")

    print("\nAll required tools are installed." if problems == 0 else f"\n{problems} required item(s) missing. Install them, open a new terminal, and run this again.")
    return 0 if problems == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
