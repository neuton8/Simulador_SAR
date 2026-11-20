"""Back-projection pipeline: Range correlation, then time-domain back-projection (no FFT)."""

import sar_sim.stages.backprojection  # noqa: F401  (registers the blocks of the chain)
import sar_sim.stages.range_correlation  # noqa: F401
from sar_sim.core.blocks import Domains
from sar_sim.core.pipelines import register_pipeline

BACKPROJECTION = register_pipeline(
    name="backprojection",
    title="Back-projection",
    summary="Range correlation then time-domain back-projection: no FFT, exact range history.",
    blocks=("range_correlation", "backprojection"),
    accepts=Domains("time", "time"),
    produces=Domains("time", "time"),
)
