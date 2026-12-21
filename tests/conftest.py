import os
import tempfile
from pathlib import Path

# App initialization creates tables at import time. Isolate tests before collection.
_workspace = tempfile.TemporaryDirectory()
root = Path(_workspace.name)
os.environ.update(
    DATABASE_URL=f"sqlite:///{root}/tests.db",
    UPLOAD_DIR=str(root / "uploads"),
    FAISS_DIR=str(root / "faiss"),
    REDIS_URL="",
    GEMINI_API_KEY="",
    PUBLIC_BASE_URL="https://example.org",
)
