#!/usr/bin/env python3
"""
claude-vision-cataloger
-----------------------
Turn a single photograph of a physical item into a structured, marketplace-ready
listing using Claude's vision + structured-extraction. Returns title, category,
condition grade, identifying details, a price range, and — importantly — a
confidence score and explicit uncertainty flags, so a human knows what to check.

This is a clean reference implementation of a pattern I run in production for an
e-commerce catalog (~$0.014 per item). No business data, no API keys in the repo.

Usage:
    export ANTHROPIC_API_KEY=sk-ant-...        # never commit this
    python catalog.py path/to/photo.jpg
    python catalog.py path/to/photo.jpg --raw  # print Claude's raw text too

Requires: pip install -r requirements.txt
"""

import argparse
import base64
import json
import mimetypes
import os
import sys

import anthropic

# Set CLAUDE_MODEL to whatever model your account has access to.
MODEL = os.environ.get("CLAUDE_MODEL", "claude-sonnet-4-5")
MAX_TOKENS = 1024

PROMPT = """You are a cataloging assistant for a marketplace seller. Look at the
photograph and produce a single listing record for the item shown.

Return ONLY a JSON object (no prose, no markdown fences) with exactly these keys:
- "title": a concise, search-friendly listing title
- "category": best-guess category (e.g. "Vinyl Record", "Trading Card", "Book")
- "condition_grade": condition on a 1-10 scale where 10 = mint/sealed, plus a short
  reason (e.g. "7 - light edge wear, no creases")
- "identifying_details": array of specific identifiers you can read or infer
  (artist, title, catalog number, year, set, edition, etc.)
- "description": 1-2 sentence listing description in a neutral selling tone
- "price_range": object with numeric "low" and "high" in USD (best estimate)
- "confidence": a number from 0.0 to 1.0 for how sure you are overall
- "uncertainty_flags": array of short strings naming anything you could NOT
  determine from the photo and a human should verify (empty array if none)

Be honest in "confidence" and "uncertainty_flags" — it is better to flag a gap
than to guess. If the item is unclear, say so rather than inventing details."""


def encode_image(path):
    with open(path, "rb") as f:
        data = base64.standard_b64encode(f.read()).decode("utf-8")
    media_type = mimetypes.guess_type(path)[0] or "image/jpeg"
    if media_type not in ("image/jpeg", "image/png", "image/gif", "image/webp"):
        media_type = "image/jpeg"
    return media_type, data


def catalog_image(path):
    media_type, data = encode_image(path)
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from the environment
    message = client.messages.create(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        messages=[{
            "role": "user",
            "content": [
                {"type": "image", "source": {"type": "base64",
                                             "media_type": media_type, "data": data}},
                {"type": "text", "text": PROMPT},
            ],
        }],
    )
    raw = message.content[0].text.strip()
    # Be tolerant if the model wraps JSON in fences despite instructions.
    if raw.startswith("```"):
        raw = raw.strip("`")
        raw = raw[raw.find("{"): raw.rfind("}") + 1]
    return raw


def main():
    ap = argparse.ArgumentParser(description="Photo -> structured marketplace listing via Claude Vision.")
    ap.add_argument("image", help="path to the item photo")
    ap.add_argument("--raw", action="store_true", help="also print Claude's raw response")
    args = ap.parse_args()

    if not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("Set ANTHROPIC_API_KEY in your environment first.")
    if not os.path.isfile(args.image):
        sys.exit(f"No such file: {args.image}")

    raw = catalog_image(args.image)
    if args.raw:
        print("--- raw ---\n" + raw + "\n--- parsed ---")
    try:
        listing = json.loads(raw)
        print(json.dumps(listing, indent=2))
    except json.JSONDecodeError:
        print(raw)
        sys.exit("Model did not return valid JSON (printed above).")


if __name__ == "__main__":
    main()
