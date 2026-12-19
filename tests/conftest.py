import os
import sys
from pathlib import Path
import pytest

# Ensure repository root is importable and a valid test MYSQL_URL exists before config.settings loads.
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

os.environ.setdefault("MYSQL_URL", "sqlite:///:memory:")
os.environ.setdefault("PRELOAD_EMBEDDINGS", "false")


@pytest.fixture(autouse=True)
def _reset_in_process_rate_limiter():
    from api.core.rate_limit import rate_limiter

    rate_limiter.reset()
    yield
    rate_limiter.reset()
