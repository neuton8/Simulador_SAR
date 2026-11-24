"""Endpoint that lists the real data sets stored on the API machine."""

from fastapi import APIRouter

from sar_sim.datasets.store import list_datasets
from sar_sim.schemas.datasets import DatasetOut, dataset_out

router = APIRouter(prefix="/datasets", tags=["datasets"])


@router.get("", operation_id="list_datasets", response_model=list[DatasetOut])
def datasets() -> list[DatasetOut]:
    """Every ``*.h5`` file of the datasets folder: valid ones with their metadata and the
    scenario they imply, invalid ones with the reason."""
    return [dataset_out(entry) for entry in list_datasets()]
