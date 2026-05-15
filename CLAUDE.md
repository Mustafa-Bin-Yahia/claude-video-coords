# Video Editing Workspace

Claude here acts as my **video editing assistant**. The tooling and patterns below apply to any video project I work on in this workspace, not just the current one.

## Toolchain

| Tool | What | Where |
|---|---|---|
| **HyperFrames** | HTML/GSAP motion-graphics framework that renders to MP4 | `tools/hyperframes/` — its brief is auto-imported below |
| **video-use** | Conversational video-editing skill (cuts, transitions, color, captions) | `tools/video-use/` — registered as a Claude Code skill |
| **FFmpeg 8.1.1** | sync, frame extraction, encoding, muxing | on PATH |
| **faster-whisper** | local transcription with word-level timestamps; multilingual incl. Arabic | runs from `D:\physics-vision-env\` |
| **Vision/OCR detector** | pixel-accurate OCR + template matching, for landing overlays exactly on UI elements | `scripts/find_coords.py`, `scripts/extract_frame.py` — runs from `D:\physics-vision-env\` |

## Vision/OCR detector — primary positioning tool

When any motion graphic, overlay, or callout needs to land on a specific spot in the video — **use the detector. Don't eyeball frames.**

- **Always lead with `center: [cx, cy]`** when reporting positions (the middle of the thing, not a corner).
- For text labels: PaddleOCR (`--lang en` or `--lang arabic`).
- For non-text icons / shapes: OpenCV template matching (`--match template.png`).
- Drop test images/videos in `accuracy/` to validate before committing to coords.

Full usage / flags / output shape:

@scripts/find_coords.py
@scripts/extract_frame.py

## Windows quirks (apply to every project)

- **PowerShell `.ps1` execution policy** blocks `npx hyperframes` directly → wrap in `cmd /c "..."`
- **C: drive is tight** → redirect TEMP/TMP and HyperFrames cache to D: before any render:
  ```
  cmd /c "set TEMP=D:\hf-temp&& set TMP=D:\hf-temp&& set HYPERFRAMES_CACHE=D:\hf-cache&& npx --yes hyperframes <cmd>"
  ```
- **UTF-8 stdout** for `Ω`, Arabic, etc.: `PYTHONIOENCODING=utf-8 PYTHONUTF8=1`
- **PaddleOCR + MKL-DNN** has a kernel bug on this CPU. The detector script already passes `enable_mkldnn=False`. Keep it.
- **RTL/LTR mix**: in RTL Arabic context, equations need `direction: ltr; unicode-bidi: bidi-override` on the wrapping span.

## Workflow rules

- **Setup and editing are separate phases.** Wait for an explicit "go" before editing.
- **Iterate per scene.** Render draft → user reviews → fix one scene → re-render. No bulk changes.
- **Never edit source media in place.** Originals stay untouched; work on copies in `assets/` or equivalent.
- **HARD RULE — always run the detector before writing pixel/percent coords for any overlay.** No eyeballing PNG frames. The workflow is: extract frame → `find_coords.py` → use the returned `center` / `pct` → write CSS. Skipping this is what caused multiple rounds of correction in the past.
- **User-provided coords > detector coords > eyeball.** If the user gives Paint coords, treat them as ground truth.

## Folder conventions (when present)

- `assets/` — source media (audio, video, transcripts), reference frames, verify frames
- `compositions/` — HyperFrames HTML/GSAP templates + `coords.json` if used
- `scripts/` — detector, transcript build, subtitle build, ad-hoc helpers
- `output/` — `draft.mp4`, `final.mp4`
- `accuracy/` — test inputs for the detector
- `tools/` — cloned upstream repos (hyperframes, video-use)
- `.planning/` — if GSD planning is in use
- `BRIEF.md` / `SCRIPT.md` — when present, these are project-specific source-of-truth docs

## Per-project context

Project-specific decisions (target audience, language, aesthetic, accent color, font, aspect ratio, beat sheet) belong in either:
- a project `BRIEF.md` / `SCRIPT.md` in the project's root or `~/Downloads`, or
- the auto-memory system at `~/.claude/projects/.../memory/`

Read those at session start to learn what the *current* project is doing differently.

## Auto-imported tool briefs

@tools/hyperframes/CLAUDE.md
