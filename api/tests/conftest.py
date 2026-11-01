import shutil
import tempfile
from pathlib import Path

import pytest

# A background job stores every matrix of a graph (about 1 GiB for the RDA); /tmp may be RAM,
# so the stores of the tests live beside the pytest cache, on disk, and are removed afterwards.
STORE_BASE = Path(__file__).resolve().parents[1] / ".pytest_cache" / "stores"


@pytest.fixture
def disk_tmp():
    """An empty temporary directory on disk, deleted after the test."""
    STORE_BASE.mkdir(parents=True, exist_ok=True)
    path = Path(tempfile.mkdtemp(dir=STORE_BASE))
    yield path
    shutil.rmtree(path, ignore_errors=True)
