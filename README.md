# claude-vision-cataloger

*Turn a single photograph of a physical item into a structured, marketplace-ready listing — using Claude's vision and structured-extraction. A clean reference implementation of a pattern I run in production for an e-commerce catalog at roughly **$0.014 per item.***

---

## What it does

Point it at a photo of an item (a record, a card, a book, a collectible) and it returns one structured listing record:

```json
{
  "title": "...",
  "category": "...",
  "condition_grade": "7 - light edge wear, no creases",
  "identifying_details": ["artist", "title", "catalog number", "year", "..."],
  "description": "...",
  "price_range": { "low": 18, "high": 45 },
  "confidence": 0.62,
  "uncertainty_flags": ["what a human should double-check"]
}
```

See [`sample_output.json`](./sample_output.json) for a full example.

## Why the `confidence` and `uncertainty_flags` matter

The interesting part isn't that a model can read a label — it's making the output **safe to act on at volume.** Every record carries a confidence score and an explicit list of what the model *couldn't* determine. That turns "the AI guessed" into "the AI catalogued what it was sure of and told me exactly what to verify" — which is the difference between a demo and something you'd actually run across thousands of items. The model is instructed to flag a gap rather than invent a detail.

## Run it

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...        # never commit this
export CLAUDE_MODEL=claude-sonnet-4-5      # optional: set to a model you have access to
python catalog.py path/to/photo.jpg
```

Add `--raw` to also see Claude's raw response.

## How it works

1. The image is base64-encoded and sent to Claude's `messages` API as an image block.
2. A structured-extraction prompt asks for **JSON only**, with a fixed schema (title, category, condition grade, identifiers, price range, confidence, uncertainty flags).
3. The response is parsed to JSON. The prompt does the heavy lifting — constraining the shape, demanding honesty about uncertainty, and keeping the output machine-usable.

It's one model call per item, which is what keeps the per-item cost in fractions of a cent.

## Notes

- This is a **genericized reference implementation** — the pattern and prompt design, not the production catalog or any business data.
- No API keys are committed (`.gitignore` excludes `.env`); bring your own.
- Extend it by batching over a folder, writing results to CSV/SQL, or adding a category-specific grading rubric (e.g. the Discogs condition scale for media).
