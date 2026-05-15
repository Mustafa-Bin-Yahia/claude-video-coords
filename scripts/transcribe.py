"""Transcribe an audio file with faster-whisper, emit word-level JSON.

Usage:
    uv run --with faster-whisper python scripts/transcribe.py <audio> <output.json> [--model small] [--lang en|ar|auto]

Outputs JSON with segments + word-level timestamps. Useful for building karaoke-style
subtitles, anchoring motion graphics to spoken words, etc.
"""

import argparse
import json
import sys
import time
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("audio")
    ap.add_argument("output")
    ap.add_argument("--model", default="small", help="tiny | base | small | medium | large-v3")
    ap.add_argument("--lang", default=None, help="ISO code (en, ar, es, ...). Omit to auto-detect.")
    ap.add_argument("--compute-type", default="int8")
    ap.add_argument("--beam-size", type=int, default=5)
    args = ap.parse_args()

    from faster_whisper import WhisperModel

    print(f"Loading model {args.model!r} (compute_type={args.compute_type})...", flush=True)
    t0 = time.time()
    model = WhisperModel(args.model, device="cpu", compute_type=args.compute_type)
    print(f"Model loaded in {time.time() - t0:.1f}s", flush=True)

    print(f"Transcribing {args.audio} (lang={args.lang})...", flush=True)
    t0 = time.time()
    segments, info = model.transcribe(
        args.audio,
        language=args.lang,
        word_timestamps=True,
        beam_size=args.beam_size,
        vad_filter=False,
    )

    out = {
        "language": info.language,
        "language_probability": info.language_probability,
        "duration": info.duration,
        "model": args.model,
        "segments": [],
    }
    word_count = 0
    for seg in segments:
        s = {
            "id": seg.id,
            "start": seg.start,
            "end": seg.end,
            "text": seg.text,
            "words": [],
        }
        if seg.words:
            for w in seg.words:
                s["words"].append({
                    "word": w.word,
                    "start": w.start,
                    "end": w.end,
                    "probability": w.probability,
                })
                word_count += 1
        out["segments"].append(s)

    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print(f"Transcribed {word_count} words across {len(out['segments'])} segments in {time.time() - t0:.1f}s", flush=True)
    print(f"Wrote {args.output}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
