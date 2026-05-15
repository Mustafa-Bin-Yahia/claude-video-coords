# claude-video-coords

**Pixel-accurate AI video editor toolkit.** Lets Claude Code place motion graphics, callouts, and overlays exactly where they belong — without guessing pixel positions from frames.

Built during a physics-explainer project where eyeballing label positions from screencaps caused 4 rounds of correction. This toolkit eliminates that whole class of mistake.

---

## What's in here

| File | What it does |
|---|---|
| [`CLAUDE.md`](CLAUDE.md) | AI editor brief that auto-loads when Claude Code opens this folder. Tells the agent how to use the toolchain. |
| [`scripts/find_coords.py`](scripts/find_coords.py) | The detector. OCR for text labels (`--query`, `--word`), template matching for icons (`--match`). Returns JSON with `center: [x, y]` for every detected element. |
| [`scripts/extract_frame.py`](scripts/extract_frame.py) | Pulls a still PNG from a video at a given timestamp via FFmpeg. |
| [`scripts/transcribe.py`](scripts/transcribe.py) | Word-level transcription via `faster-whisper`. Outputs JSON with timestamps. Useful for karaoke subs and motion-graphic timing. |
| [`accuracy/`](accuracy/) | Drop test screenshots / videos here when validating placement on a new source. |

---

## The 3-repo system

This toolkit is one of three repos you clone for an AI-driven video editing project:

| Repo | Purpose |
|---|---|
| **[`Mustafa-Bin-Yahia/claude-video-coords`](https://github.com/Mustafa-Bin-Yahia/claude-video-coords)** (this one) | Pixel-coord detector + AI editor brief |
| **[`heygen-com/hyperframes`](https://github.com/heygen-com/hyperframes)** | HTML/GSAP motion-graphics framework — render motion graphics to MP4 |
| **[`browser-use/video-use`](https://github.com/browser-use/video-use)** | Conversational video editing skill — cuts, transitions, color, captions |

Clone all three into one folder, open it in Claude Code, and you're set.

---

## Setup (Windows 11)

```bash
# 1. clone everything into one project folder
mkdir my-video-project
cd my-video-project
git clone https://github.com/Mustafa-Bin-Yahia/claude-video-coords.git
git clone https://github.com/heygen-com/hyperframes.git
git clone https://github.com/browser-use/video-use.git

# 2. install the Python deps for the coord detector (uses uv — fastest on Windows)
cd claude-video-coords
uv venv D:\video-vision-env --python 3.11
uv pip install --python D:\video-vision-env\Scripts\python.exe -r requirements.txt

# 3. install Node 20+ (for HyperFrames) and FFmpeg (for transcript/frame extraction)
winget install OpenJS.NodeJS
winget install Gyan.FFmpeg

# 4. open the parent folder in Claude Code — CLAUDE.md auto-loads
```

That's it. Claude now has the brief, the detector, and the motion-graphics + video-edit tools.

---

## Using the detector

**Text label — exact center of a phrase:**

```bash
python scripts/find_coords.py --image frame.png --query "3.0 Ω"
```

**Sub-word inside a longer phrase:**

```bash
python scripts/find_coords.py --image frame.png --word "12"
```
Returns just the "12" inside something like "Chemistry 12 adv a". Real example from this project's accuracy test: `center: [298, 615]`, score 1.00.

**Non-text icon / shape:**

```bash
python scripts/find_coords.py --image frame.png --match icons/ammeter.png --threshold 0.85
```

**From a video (extract → detect):**

```bash
python scripts/extract_frame.py --video clip.mp4 --time 47.5 --out frame.png
python scripts/find_coords.py --image frame.png --query "VOLUME"
```

Output is always JSON. Every result has a `center: [cx, cy]` field — that's the pixel midpoint of the detected element. Use it directly in your motion-graphic CSS.

---

## What `CLAUDE.md` does

When you open this folder (or a parent folder containing this repo) in Claude Code, the `CLAUDE.md` auto-loads. It tells Claude:

- This is a video-editing workspace
- The toolchain (HyperFrames, video-use, the detector, FFmpeg, faster-whisper)
- **Hard rule: always run the detector before placing any overlay** — no eyeballing
- Windows quirks (PowerShell exec policy, D: drive redirects, UTF-8 stdout)
- Workflow rules (per-scene iteration, never edit source media in place)

You just talk to Claude in plain English ("place a label on the volume slider") and it reaches for the detector instead of guessing.

---

## License

MIT — see [LICENSE](LICENSE).
