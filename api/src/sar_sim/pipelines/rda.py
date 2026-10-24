"""Range-Doppler algorithm: the basic RDA of Cumming & Wong Fig. 6.1 as a chain of blocks."""

import sar_sim.stages.azimuth_compression  # noqa: F401  (registers the blocks of the chain)
import sar_sim.stages.range_compression  # noqa: F401
import sar_sim.stages.rcmc  # noqa: F401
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
