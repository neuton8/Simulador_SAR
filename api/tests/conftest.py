import os
import shutil
import tempfile
from pathlib import Path

import pytest

# The limits follow the machine; the tests fix them so results do not depend on the PC or the CI
# runner. This runs before any ``sar_sim`` import (the matrix cache reads its size at import).
for _name, _value in {
    "SAR_SIM_LIVE_SAMPLES": "16777216",
    "SAR_SIM_MATRIX_CACHE_BYTES": "1073741824",
    "SAR_SIM_BACKGROUND_SAMPLES": "67108864",
    "SAR_SIM_PRESUM_INPUT_SAMPLES": "268435456",
    "SAR_SIM_STORE_BYTES": "4294967296",
    "SAR_SIM_JOB_THREADS": "2",
    "SAR_SIM_JOB_RAM_BYTES": "268435456",
}.items():
    os.environ.setdefault(_name, _value)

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
