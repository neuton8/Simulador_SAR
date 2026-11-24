"""Real data stage: the samples of a stored ``sar-sim-raw/1`` data set as the graph's source."""

import math

from sar_sim.core.blocks import AxisState, Domains, ProcessingData, block
from sar_sim.core.registry import Param, stage
from sar_sim.core.scenario import Chirp, Platform
from sar_sim.datasets.format import DatasetMeta, read_samples
from sar_sim.datasets.store import datasets_dir, get_dataset
from sar_sim.primitives.geometry.real_data import (
    look_angle_from_range,
    near_range_sample_index,
    pulse_centre_near_range,
    squint_from_doppler_centroid,
)


def first_sample_index(meta: DatasetMeta) -> int:
    """Absolute range-sample index m_0 of column 0 of a data set (pulse-centre convention)."""
    near_range = (
        meta.near_range
        if meta.near_range_ref == "pulse_centre"
        else pulse_centre_near_range(meta.near_range, meta.pulse_duration)
    )
    return near_range_sample_index(near_range, meta.sampling_rate)


def check_acquisition(
    dataset_prf: float, prf: float, dataset_rate: float, sampling_rate: float, dataset: str
) -> None:
    """Raise ValueError unless the scenario's PRF and f_s equal the data set's; helper."""
    if not math.isclose(prf, dataset_prf, rel_tol=1e-9):
        raise ValueError(f"prf {prf} Hz differs from the dataset {dataset}'s {dataset_prf} Hz.")
    if not math.isclose(sampling_rate, dataset_rate, rel_tol=1e-9):
        raise ValueError(
            f"sampling_rate {sampling_rate} Hz differs from the dataset {dataset}'s "
            f"{dataset_rate} Hz."
        )


@block(
    name="real_data",
    title="Real data",
    category="source",
    produces=Domains("time", "time"),
    scenario=("platform", "chirp", "output_rows"),
    chunk="rows",
)
@stage(
    name="real_data_source",
    title="Real data",
    params=[
        Param("dataset", unit="", description="id of the stored data set"),
        Param("prf", unit="Hz", symbol="\\mathrm{PRF}", description="must equal the data set's"),
        Param("sampling_rate", unit="Hz", symbol="f_s", description="must equal the data set's"),
    ],
    primitives=[
        pulse_centre_near_range,
        near_range_sample_index,
        squint_from_doppler_centroid,
        look_angle_from_range,
    ],
)
def real_data_source(
    *,
    dataset: str,
    platform: Platform,
    chirp: Chirp,
    output_rows: tuple[int, int] | None = None,
) -> ProcessingData:
    """Samples of a stored dataset with its axes.

    Checks that the scenario's PRF and f_s equal the dataset's.

    Parameters
    ----------
    dataset : str
        Id of a valid data set in the datasets folder.
    platform : Platform
        Reads the PRF (Hz), which must equal the data set's.
    chirp : Chirp
        Reads the sampling rate f_s (Hz), which must equal the data set's.
    output_rows : tuple of int or None, default None
        Half-open ``[a, b)`` of the pulses to read (all when None), so a background job can
        build the matrix in row chunks.

    Returns
    -------
    ProcessingData
        Complex64 matrix, rows = pulses and columns = range samples, both in the time domain.
        The azimuth axis starts at pulse 0 (real data has no absolute along-track origin); the
        range axis starts at the sample index of column 0 under the pulse-centre convention
        (a window-start near range is moved by cT/4). With ``output_rows`` it holds only those
        rows (``row_offset = a``) and its axes describe the whole data set.

    Raises
    ------
    ValueError
        If the data set is unknown or invalid, the scenario's PRF or sampling rate differs from
        the data set's, or ``output_rows`` is empty or outside ``[0, num_pulses]``.
    """
    meta = get_dataset(dataset)
    check_acquisition(meta.prf, platform.prf, meta.sampling_rate, chirp.sampling_rate, dataset)
    num_pulses, num_samples = meta.shape
    a, b = (0, num_pulses) if output_rows is None else output_rows
    if not 0 <= a < b <= num_pulses:
        raise ValueError(f"output_rows must satisfy 0 <= a < b <= {num_pulses}, got {output_rows}.")
    first_sample = first_sample_index(meta)
    return ProcessingData(
        data=read_samples(datasets_dir() / f"{dataset}.h5", (a, b)),
        azimuth=AxisState("time", meta.prf, 0, num_pulses, num_pulses),
        range=AxisState("time", meta.sampling_rate, first_sample, num_samples, num_samples),
        row_offset=a,
    )
