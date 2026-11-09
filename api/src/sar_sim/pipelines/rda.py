"""Range-Doppler algorithms: the basic RDA (Cumming & Wong Fig. 6.1), the squinted RDA and
the time-domain RDA."""

import sar_sim.stages.azimuth_compression  # noqa: F401  (registers the blocks of the chain)
import sar_sim.stages.azimuth_correlation  # noqa: F401
import sar_sim.stages.range_compression  # noqa: F401
import sar_sim.stages.range_correlation  # noqa: F401
import sar_sim.stages.rcmc  # noqa: F401
import sar_sim.stages.squint_correction  # noqa: F401
import sar_sim.stages.transforms  # noqa: F401
from sar_sim.core.blocks import Domains
from sar_sim.core.pipelines import register_pipeline

RDA_BLOCKS: tuple[str, ...] = (
    "range_fft",
    "range_compression",
    "range_ifft",
    "azimuth_fft",
    "rcmc",
    "azimuth_compression",
    "azimuth_ifft",
)

RDA = register_pipeline(
    name="rda",
    title="Range-Doppler algorithm",
    summary=(
        "Range compression, then RCMC by sinc interpolation and azimuth compression in the "
        "range-Doppler domain (Cumming & Wong Fig. 6.1, no SRC)."
    ),
    blocks=RDA_BLOCKS,
    accepts=Domains("time", "time"),
    produces=Domains("time", "time"),
)

RDA_SQUINT_BLOCKS: tuple[str, ...] = (
    "range_fft",
    "range_compression",
    "squint_correction",
    "range_ifft",
    "azimuth_fft",
    "rcmc",
    "azimuth_compression",
    "azimuth_ifft",
)

RDA_SQUINT = register_pipeline(
    name="rda_squint",
    title="Squinted RDA",
    summary=(
        "The RDA with a Squint correction after range compression: the range walk and the "
        "Doppler centroid are removed, RCMC and azimuth compression use the exact model of the "
        "corrected geometry, and each target focuses at its beam-centre crossing."
    ),
    blocks=RDA_SQUINT_BLOCKS,
    accepts=Domains("time", "time"),
    produces=Domains("time", "time"),
)

RDA_TIME_BLOCKS: tuple[str, ...] = (
    "range_correlation",
    "azimuth_fft",
    "rcmc",
    "azimuth_ifft",
    "azimuth_correlation",
)

RDA_TIME = register_pipeline(
    name="rda_time",
    title="Time-domain RDA",
    summary=(
        "The RDA with both compressions done by direct correlation in the time domain: range "
        "correlation with the chirp replica, RCMC in the range-Doppler domain, then azimuth "
        "correlation of every range column with its azimuth replica."
    ),
    blocks=RDA_TIME_BLOCKS,
    accepts=Domains("time", "time"),
    produces=Domains("time", "time"),
)
