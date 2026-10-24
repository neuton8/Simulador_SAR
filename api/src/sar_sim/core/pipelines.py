"""Registry of pipelines: named chains of processing blocks (the algorithm groups of the canvas)."""

from collections.abc import Sequence
from dataclasses import dataclass

from sar_sim.core.blocks import Domains, domain_mismatch, get_block, output_domains


@dataclass(frozen=True)
class PipelineMeta:
    """A registered chain of blocks and the domains it accepts and produces."""

    name: str
    title: str
    summary: str
    blocks: tuple[str, ...]
    accepts: Domains
    produces: Domains


_PIPELINES: dict[str, PipelineMeta] = {}


def register_pipeline(
    *,
    name: str,
    title: str,
    summary: str,
    blocks: Sequence[str],
    accepts: Domains,
    produces: Domains,
) -> PipelineMeta:
    """Register a linear chain of blocks after checking its domains.

    Parameters
    ----------
    name : str
        Unique pipeline name.
    title : str
        Human-readable title.
    summary : str
        One-sentence description.
    blocks : sequence of str
        Registered block names in order; no source and no analysis block.
    accepts : Domains
        Domain of each axis of the input, both set.
    produces : Domains
        Domain of each axis of the output, both set; must match what the chain produces.

    Returns
    -------
    PipelineMeta
        The registered metadata.

    Raises
    ------
    ValueError
        If the name is empty or taken, the title or summary is empty, there is no block, a
        domain has a None axis, a block is unknown, a source or an analysis block, joined to
        incompatible domains, or the chain does not produce ``produces``.
    """
    if not name:
        raise ValueError("Pipeline name must not be empty.")
    if name in _PIPELINES:
        raise ValueError(f"Pipeline {name!r} is already registered.")
    if not title:
        raise ValueError(f"Pipeline {name!r} must have a title.")
    if not summary:
        raise ValueError(f"Pipeline {name!r} must have a summary.")
    if not blocks:
        raise ValueError(f"Pipeline {name!r} must list at least one block.")
    if accepts.range is None or accepts.azimuth is None:
        raise ValueError(f"Pipeline {name!r} must accept a domain on both axes.")
    if produces.range is None or produces.azimuth is None:
        raise ValueError(f"Pipeline {name!r} must produce a domain on both axes.")
    current = accepts
    for b in blocks:
        try:
            meta = get_block(b)
        except KeyError:
            raise ValueError(f"Pipeline {name!r} lists unknown block {b!r}.") from None
        if meta.accepts is None or meta.sink:
            raise ValueError(f"Pipeline {name!r} cannot contain the {meta.category} block {b!r}.")
        mismatch = domain_mismatch(meta, current)
        if mismatch is not None:
            raise ValueError(f"Pipeline {name!r}: block {b!r} {mismatch}.")
        current = output_domains(meta, current)
    if current != produces:
        raise ValueError(f"Pipeline {name!r} produces {current}, not {produces}.")
    pipeline = PipelineMeta(name, title, summary, tuple(blocks), accepts, produces)
    _PIPELINES[name] = pipeline
    return pipeline


def get_pipeline(name: str) -> PipelineMeta:
    """Return the metadata of a registered pipeline.

    Raises
    ------
    KeyError
        If ``name`` is not registered.
    """
    try:
        return _PIPELINES[name]
    except KeyError:
        raise KeyError(f"Unknown pipeline {name!r}.") from None


def list_pipelines() -> list[PipelineMeta]:
    """List registered pipelines sorted by name."""
    return sorted(_PIPELINES.values(), key=lambda m: m.name)
