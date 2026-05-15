"""find_coords.py — pixel-accurate locator for any image.

Usage:
  python find_coords.py --image frame.png
  python find_coords.py --image frame.png --query "3.0"
  python find_coords.py --image frame.png --word "12"          # zooms in to find a sub-word
  python find_coords.py --image frame.png --match icon.png [--threshold 0.85]
  python find_coords.py --image frame.png --lang arabic
  python find_coords.py --image frame.png --region 0,0,960,540
  python find_coords.py --image frame.png --json out.json

Always prints JSON to stdout (or --json file). Each item:
  {
    "text": "3.0 Ω",
    "score": 0.97,
    "bbox": [x1, y1, x2, y2],
    "center": [cx, cy],
    "pct":    [cx_pct, cy_pct],   # percent of full image (useful for HyperFrames %-positioning)
    "size":   [w, h]
  }

--word vs --query:
  --query   substring filter on the OCR results (returns whatever PaddleOCR grouped the text into;
            often a whole phrase like "Chemistry 12 adv a")
  --word    finds the parent label first, then crops + upscales + re-OCRs to split the phrase into
            per-word boxes, returning ONLY the matching word's center. Use when you need a position
            INSIDE a longer label.
"""
from __future__ import annotations

import argparse
import io
import json
import os
import re
import sys


def _utf8_stdout():
    if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")


def _to_item(text, score, poly, img_w, img_h):
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    x1, y1, x2, y2 = int(min(xs)), int(min(ys)), int(max(xs)), int(max(ys))
    cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
    return {
        "text": text,
        "score": float(score),
        "bbox": [x1, y1, x2, y2],
        "center": [cx, cy],
        "pct": [round(100 * cx / img_w, 2), round(100 * cy / img_h, 2)],
        "size": [x2 - x1, y2 - y1],
    }


def run_ocr(image_path, lang, region):
    os.environ.setdefault("PADDLEX_HOME", "D:/paddle-cache")
    from paddleocr import PaddleOCR
    import cv2

    img = cv2.imread(image_path)
    if img is None:
        sys.stderr.write(f"ERROR: cannot read image {image_path}\n")
        sys.exit(1)
    img_h, img_w = img.shape[:2]

    if region:
        rx1, ry1, rx2, ry2 = region
        crop = img[ry1:ry2, rx1:rx2]
        tmp_path = image_path + ".__crop.png"
        cv2.imwrite(tmp_path, crop)
        target = tmp_path
        ox, oy = rx1, ry1
    else:
        target = image_path
        ox, oy = 0, 0

    ocr = PaddleOCR(
        use_textline_orientation=False,
        lang=lang,
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
        enable_mkldnn=False,
    )
    out = []
    for page in ocr.predict(target):
        d = page.json if hasattr(page, "json") else page
        res = d.get("res", d) if isinstance(d, dict) else d
        texts = res.get("rec_texts", [])
        scores = res.get("rec_scores", [])
        polys = res.get("rec_polys", res.get("dt_polys", []))
        for t, s, p in zip(texts, scores, polys):
            shifted = [[pt[0] + ox, pt[1] + oy] for pt in p]
            out.append(_to_item(t, s, shifted, img_w, img_h))

    if region:
        try:
            os.remove(target)
        except OSError:
            pass
    return out


def run_template_match(image_path, template_path, threshold):
    import cv2
    import numpy as np

    img = cv2.imread(image_path, cv2.IMREAD_COLOR)
    tmpl = cv2.imread(template_path, cv2.IMREAD_COLOR)
    if img is None or tmpl is None:
        sys.stderr.write("ERROR: cannot read image or template\n")
        sys.exit(1)
    img_h, img_w = img.shape[:2]
    th, tw = tmpl.shape[:2]

    res = cv2.matchTemplate(img, tmpl, cv2.TM_CCOEFF_NORMED)
    locs = np.where(res >= threshold)
    seen = []
    out = []
    for y, x in zip(*locs):
        # Non-max suppression — drop matches within tw/2, th/2 of an existing one
        if any(abs(x - sx) < tw // 2 and abs(y - sy) < th // 2 for sx, sy in seen):
            continue
        seen.append((x, y))
        score = float(res[y, x])
        cx, cy = int(x + tw / 2), int(y + th / 2)
        out.append({
            "text": f"<template:{os.path.basename(template_path)}>",
            "score": score,
            "bbox": [int(x), int(y), int(x + tw), int(y + th)],
            "center": [cx, cy],
            "pct": [round(100 * cx / img_w, 2), round(100 * cy / img_h, 2)],
            "size": [tw, th],
        })
    out.sort(key=lambda o: -o["score"])
    return out


def filter_by_query(items, query):
    q = query.lower()
    pat = re.compile(re.escape(q), re.IGNORECASE)
    return [o for o in items if pat.search(o["text"])]


def find_word(image_path, word, lang, scale=4, pad=8):
    """Find a single word inside a longer phrase by cropping the parent bbox,
    upscaling, and re-running OCR with aggressive box-splitting."""
    os.environ.setdefault("PADDLEX_HOME", "D:/paddle-cache")
    import cv2
    from paddleocr import PaddleOCR

    img = cv2.imread(image_path)
    if img is None:
        sys.stderr.write(f"ERROR: cannot read image {image_path}\n")
        sys.exit(1)
    img_h, img_w = img.shape[:2]

    ocr = PaddleOCR(
        use_textline_orientation=False,
        lang=lang,
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
        enable_mkldnn=False,
    )
    # Pass 1: full-image OCR to find the phrase containing the word
    parents = []
    for page in ocr.predict(image_path):
        d = page.json if hasattr(page, "json") else page
        res = d.get("res", d) if isinstance(d, dict) else d
        for t, s, p in zip(
            res.get("rec_texts", []),
            res.get("rec_scores", []),
            res.get("rec_polys", res.get("dt_polys", [])),
        ):
            if word.lower() in t.lower():
                parents.append((t, float(s), p))
    if not parents:
        return []  # nothing matched

    out = []
    for parent_text, parent_score, parent_poly in parents:
        xs = [pt[0] for pt in parent_poly]
        ys = [pt[1] for pt in parent_poly]
        x1, y1, x2, y2 = int(min(xs)), int(min(ys)), int(max(xs)), int(max(ys))

        # Pad and crop
        cx1, cy1 = max(0, x1 - pad), max(0, y1 - pad)
        cx2, cy2 = min(img_w, x2 + pad), min(img_h, y2 + pad)
        crop = img[cy1:cy2, cx1:cx2]
        ch, cw = crop.shape[:2]
        big = cv2.resize(crop, (cw * scale, ch * scale), interpolation=cv2.INTER_CUBIC)
        tmp = image_path + ".__word.png"
        cv2.imwrite(tmp, big)

        # Pass 2: aggressive split on the upscaled crop
        sub = ocr.predict(tmp, text_det_box_thresh=0.3, text_det_unclip_ratio=1.5)
        for page in sub:
            d = page.json if hasattr(page, "json") else page
            res = d.get("res", d) if isinstance(d, dict) else d
            for t, s, p in zip(
                res.get("rec_texts", []),
                res.get("rec_scores", []),
                res.get("rec_polys", res.get("dt_polys", [])),
            ):
                if word.lower() not in t.lower():
                    continue
                # Map sub-image coords back to full-image space
                sxs = [pt[0] / scale + cx1 for pt in p]
                sys_ = [pt[1] / scale + cy1 for pt in p]
                bx1, by1 = int(min(sxs)), int(min(sys_))
                bx2, by2 = int(max(sxs)), int(max(sys_))
                center = [(bx1 + bx2) // 2, (by1 + by2) // 2]
                out.append({
                    "text": t,
                    "score": float(s),
                    "bbox": [bx1, by1, bx2, by2],
                    "center": center,
                    "pct": [round(100 * center[0] / img_w, 2), round(100 * center[1] / img_h, 2)],
                    "size": [bx2 - bx1, by2 - by1],
                    "parent_text": parent_text,
                })
        try:
            os.remove(tmp)
        except OSError:
            pass
    return out


def main():
    _utf8_stdout()
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", required=True, help="Path to PNG/JPG to scan.")
    ap.add_argument("--lang", default="en", help="OCR language: en, arabic, ch, ...")
    ap.add_argument("--query", default=None, help="Substring filter (case-insensitive).")
    ap.add_argument("--word", default=None, help="Find a single word inside a longer phrase (zoom-in re-OCR).")
    ap.add_argument("--match", default=None, help="Path to a small template image to find.")
    ap.add_argument("--threshold", type=float, default=0.85, help="Template-match threshold (0-1).")
    ap.add_argument("--region", default=None, help="Restrict OCR to x1,y1,x2,y2 box.")
    ap.add_argument("--json", default=None, help="Write JSON to this file (also prints to stdout).")
    ap.add_argument("--quiet", action="store_true", help="Suppress paddle banner via stderr redirect.")
    args = ap.parse_args()

    region = None
    if args.region:
        try:
            region = tuple(int(v) for v in args.region.split(","))
            assert len(region) == 4
        except Exception:
            sys.stderr.write("ERROR: --region must be x1,y1,x2,y2\n")
            sys.exit(2)

    if args.quiet:
        # Send paddle's chatty stderr to a sink
        sys.stderr = open(os.devnull, "w")

    if args.match:
        items = run_template_match(args.image, args.match, args.threshold)
    elif args.word:
        items = find_word(args.image, args.word, args.lang)
    else:
        items = run_ocr(args.image, args.lang, region)

    if args.query:
        items = filter_by_query(items, args.query)

    payload = json.dumps(items, indent=2, ensure_ascii=False)
    print(payload)
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            f.write(payload)


if __name__ == "__main__":
    main()
