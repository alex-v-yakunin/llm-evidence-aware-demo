"""Root conftest for backend tests.

Sets HF_HUB_OFFLINE=1 before any test imports sentence-transformers or
huggingface_hub, so the cached all-MiniLM-L6-v2 model is used without
attempting a network verification request on every test run.

This must be in the backend/ directory (which is on sys.path as a testpath)
so pytest processes it before collecting any test files.
"""

import os

os.environ.setdefault("HF_HUB_OFFLINE", "1")
