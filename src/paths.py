# Data paths. With no variant set, these are the default data/ files used by the baseline.
# Setting FASTAPI_RAG_VARIANT=<name> points everything at data/variants/<name>/ instead.

import os
from pathlib import Path

VARIANT = os.environ.get("FASTAPI_RAG_VARIANT", "")
BASE = Path("data") / "variants" / VARIANT if VARIANT else Path("data")

CHUNKS_PATH = BASE / "chunks.jsonl"
EMBEDDINGS_PATH = BASE / "embeddings.npy"
IDS_PATH = BASE / "embedding_ids.json"
