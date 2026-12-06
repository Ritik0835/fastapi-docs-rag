# Build one chunking variant under data/variants/<name>/.
# Usage: python -m scripts.build_variant size150
# Each variant runs in its own process. The environment variable must be set
# before any src module is imported, so imports happen inside main().

import json
import os
import sys

# Row 5: about 150-word chunks. Row 6: about 500-word chunks.
# Row 7: default sizes with the heading prefix turned off.
# Overlap stays at 50 words in every variant, so only one setting changes per row.
VARIANTS = {
    "size150": dict(min_words=90, max_words=150, overlap_words=50, heading_prefix=True),
    "size500": dict(min_words=300, max_words=500, overlap_words=50, heading_prefix=True),
    "noprefix": dict(min_words=250, max_words=400, overlap_words=50, heading_prefix=False),
}


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in VARIANTS:
        raise SystemExit(f"usage: python -m scripts.build_variant {{{','.join(VARIANTS)}}}")

    name = sys.argv[1]
    os.environ["FASTAPI_RAG_VARIANT"] = name

    from src import ingest
    from src.paths import CHUNKS_PATH
    from src.retrieval import embed_chunks, load_chunks

    chunks = ingest.build_chunks(ingest.ROOT, **VARIANTS[name])
    CHUNKS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with CHUNKS_PATH.open("w", encoding="utf-8") as f:
        for chunk in chunks:
            f.write(json.dumps(chunk, ensure_ascii=False) + "\n")

    over = sum(1 for c in chunks if c["word_count"] > VARIANTS[name]["max_words"])
    print(f"{name}: {len(chunks)} chunks written to {CHUNKS_PATH}, {over} over max_words")

    embed_chunks(load_chunks(CHUNKS_PATH))


if __name__ == "__main__":
    main()
