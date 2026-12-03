# Rendering and delivering the finished video

## Platform specs

| Platform | Resolution | FPS | Optimal duration | Max duration | Codec | Notes |
|---|---|---|---|---|---|---|
| Instagram Reels | 1080×1920 | 30 | 60–90 s (78 s sweet spot) | 15 min | H.264 | Most engagement at 60–90 s |
| TikTok | 1080×1920 | 30 | 30–60 s | 10 min | H.264 | Shorter performs better for new accounts |
| YouTube Shorts | 1080×1920 | 30 | 30–60 s | 60 s | H.264 | Hard 60 s limit |
| General (default) | 1080×1920 | 30 | 60–90 s | — | H.264 | Works on all platforms |

### Configurable resolution

Default is 1080×1920 (9:16 vertical). Also support:
- **1:1 square** (1080×1080) — for Instagram feed posts, LinkedIn
- **16:9 landscape** (1920×1080) — for YouTube standard, presentations

Adjust safe areas proportionally when changing aspect ratio.

## Picture

Build the edit as a list of segments (source file, in, out) plus overlay layers, then render with FFmpeg. For a few segments, `concat` the trimmed parts:
```
ffmpeg -ss 8.20 -t 3.10 -i "Raw/footage/clip.mp4" -ss 16.17 -t 1.17 -i "Raw/footage/clip.mp4" \
  -filter_complex "[0:v]scale=1080:1920,setsar=1,fps=30[v0];[1:v]scale=1080:1920,setsar=1,fps=30[v1];[v0][v1]concat=n=2:v=1:a=0[v]" \
  -map "[v]" -c:v libx264 -crf 16 cut.mp4
```
For many segments or keyframed zooms, write a small Python script that builds the filter graph, or render frame by frame.

Overlay transparent graphics with `overlay`:
```
ffmpeg -i cut.mp4 -i "Edit/work/03 - label.png" \
  -filter_complex "[0:v][1:v]overlay=0:0:enable='between(t,2.0,4.5)'" ...
```
Use `-itsoffset` on an input to place a graphic later in the timeline.

For multi-layer composites with many overlays, build the FFmpeg filter graph programmatically in Python rather than chaining commands.

## Audio

Cut the voice with exactly the same in/out points as the picture (keeps sync). Then mix in the music and sound effects (see sound-design.md). Normalise the final mix to about −14 LUFS:
```
ffmpeg -i mix.wav -af loudnorm=I=-14:TP=-1:LRA=11 mix-14.wav
```

## Final file

```
ffmpeg -i picture.mp4 -i mix-14.wav \
  -map 0:v -map 1:a \
  -c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p \
  -c:a aac -b:a 256k -ar 48000 \
  -movflags +faststart \
  "Edit/versions/<name> v<N>.mp4"
```
1080×1920, 30 fps, H.264 + AAC. This uploads cleanly to Instagram, TikTok and YouTube Shorts.

## Thumbnail generation

Generate a thumbnail for each version:

1. **Auto-select:** extract frames at each section boundary and at the energy peaks from the pacing curve. Score each by visual interest (face visible + text overlay + graphic element = highest score).
2. **Compose:** take the best frame and add a text overlay (the video's hook line or title) in the accent colour, respecting safe areas.
3. **Save:** `Edit/versions/<name> v<N> thumb.jpg` at 1080×1920.

If the user provides a custom thumbnail, use that instead.

## Before showing it

- **Length and streams:** run `ffprobe` and check the duration is right and both video and audio are present.
- **Contact sheet:** make one and look at it.
  ```
  ffmpeg -i out.mp4 -vf "fps=1,scale=180:-2,tile=8x4" sheet.jpg
  ```
- **Audio check:** transcribe the final audio once more to confirm no word is clipped and no line repeats.
- **Loudness check:** verify the mix is close to −14 LUFS:
  ```
  ffmpeg -i out.mp4 -af loudnorm=I=-14:TP=-1:LRA=11:print_format=json -f null - 2>&1 | grep input_i
  ```
- **Report:** tell the user the file path, the length, the target platform, and what changed since the last version.
- **Review:** start the review viewer with `--stage final` and present the options: Approve, Revisions, or Re-render with different music/SFX (SKILL.md section 11). Do this after every new version; a video is final only when the user approves it.
