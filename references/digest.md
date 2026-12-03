# Digesting footage and references

All commands work on macOS Terminal, Windows PowerShell, and Linux. Quote paths that contain spaces. Write everything to `Edit/work/`.

## Footage

**Probe:**
```
ffprobe -v error -show_entries stream=codec_type,width,height,r_frame_rate,sample_rate:format=duration -of json "Raw/footage/clip.mp4"
```
Phones often record 1080×1920 at 29.97 or 30 fps, sometimes with a rotation flag; check `side_data` for rotation. AI-generated footage from LatentSync is typically 25–30 fps. Edit at 30 fps unless the user says otherwise.

**Audio for analysis:** 16 kHz mono WAV.
```
ffmpeg -v error -y -i "Raw/footage/clip.mp4" -vn -ac 1 -ar 16000 "Edit/work/clip.wav"
```

**Transcript with word timestamps:**
```
python scripts/transcribe.py "Edit/work/clip.wav" "Edit/work/clip.words.json"
```
Use `--model small.en` for speed, `medium.en` (default) for accuracy. Use `--model medium --language xx` for other languages.

**Pauses:** find them on the waveform (silencedetect). Word timestamps drift by up to ~0.2s, so use silence detection for precise cut placement.
```
ffmpeg -i "Edit/work/clip.wav" -af silencedetect=noise=-38dB:d=0.12 -f null -
```

**Frames for visual analysis:** one frame per second, small.
```
ffmpeg -v error -i "Raw/footage/clip.mp4" -vf "fps=1,scale=270:-2" "Edit/work/frames/%04d.jpg"
```
Look at a few of them. Note:
- Where the eyes and mouth are
- How much headroom there is
- Which areas are empty and could hold graphics
- Light and colour consistency

Captions must not cover the eyes or mouth. Graphics go in the empty space.

## Mode-specific footage analysis

### Recorded mode: retakes
People say a line, stumble, and say it again. Walk the transcript and group repeated attempts at the same sentence. Keep the **last complete, clean** attempt and cut earlier ones. Also cut:
- False starts ("So the, so the…")
- Self-talk ("let me do that again", "hang on")
- Long thinking pauses

Keep everything said only once. When unsure whether a phrase is a retake or deliberate, keep it and ask.

### AI mode: quality evaluation
AI footage has no retakes. Instead, evaluate quality per segment:

1. **Extract dense frames** (4 fps) for quality inspection:
   ```
   ffmpeg -v error -i "Raw/footage/clip.mp4" -vf "fps=4,scale=540:-2" "Edit/work/quality/%04d.jpg"
   ```
2. **Review each segment** for:
   - Lip-sync drift (mouth movement doesn't match audio)
   - Hand/finger artifacts (unnatural poses, extra fingers)
   - Face morphing (distortion during head turns)
   - Lighting inconsistencies between segments
3. **Rate each segment:**
   - ✅ **Clean** — use freely, full-frame OK
   - ⚠️ **Usable** — cover with captions, overlays, or partial graphics
   - ❌ **Cut** — replace entirely with graphic/B-roll/text screen
4. **Log findings** in `Edit/work/quality-report.json`

## Reference reels

**Frames at 4 fps as a contact sheet** for each reference:
```
ffmpeg -v error -i "Raw/references/ref.mp4" -vf "fps=4,scale=180:-2,tile=8x6" "Edit/work/ref-sheet-%02d.jpg"
```

**Shot changes** to measure pace:
```
ffmpeg -i "Raw/references/ref.mp4" -vf "select='gt(scene,0.3)',showinfo" -f null - 2>&1 | grep pts_time
```
On Windows use `| findstr pts_time` instead.

**Audio:** transcribe it to see how captions track speech (words per caption, timing).

**Audio profile:**
```
ffmpeg -i "Raw/references/ref.mp4" -af "volumedetect" -vn -f null - 2>&1
```

From the sheets, describe the layout, captions, pacing, effects, graphics and sound in a style brief. Quote numbers: "a cut every 1.4s", "captions 2-3 words, white, 7% of frame height, lower third".
