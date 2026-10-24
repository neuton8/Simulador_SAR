"""Catalog endpoint: primitive and stage metadata."""

from fastapi import APIRouter

from sar_sim.core.blocks import Domains, list_blocks
from sar_sim.core.pipelines import list_pipelines
from sar_sim.core.registry import Param, list_primitives, list_stages
from sar_sim.schemas.catalog import (
    BlockOut,
    CatalogOut,
    DomainsOut,
    ParamOut,
    PipelineOut,
    PrimitiveOut,
    StageOut,
    StepOut,
)

router = APIRouter(tags=["catalog"])


def _param(p: Param) -> ParamOut:
    return ParamOut(name=p.name, unit=p.unit, description=p.description, symbol=p.symbol)


def _domains(d: Domains) -> DomainsOut:
    return DomainsOut(range=d.range, azimuth=d.azimuth)


@router.get("/catalog", operation_id="get_catalog", response_model=CatalogOut)
def get_catalog() -> CatalogOut:
    """Return every registered primitive, stage, processing block and pipeline."""
    return CatalogOut(
        primitives=[
            PrimitiveOut(
                name=m.name,
                group=m.group,
                equation=m.equation,
                symbols=m.symbols,
                params=[_param(p) for p in m.params],
                summary=m.summary,
            )
            for m in list_primitives()
        ],
        stages=[
            StageOut(
                name=m.name,
                title=m.title,
                summary=m.summary,
                params=[_param(p) for p in m.params],
                primitives=list(m.primitives),
                steps=[
                    StepOut(
                        title=step.title,
                        text=step.text,
                        equation=step.equation,
                        primitives=list(step.primitives),
                    )
                    for step in m.steps
                ],
            )
            for m in list_stages()
        ],
        blocks=[
            BlockOut(
                name=m.name,
                title=m.title,
                category=m.category,
                stage=m.stage,
                accepts=None if m.accepts is None else _domains(m.accepts),
                produces=_domains(m.produces),
                scenario=list(m.scenario),
                sink=m.sink,
            )
            for m in list_blocks()
        ],
        pipelines=[
            PipelineOut(
                name=p.name,
                title=p.title,
                summary=p.summary,
                blocks=list(p.blocks),
                accepts=_domains(p.accepts),
                produces=_domains(p.produces),
            )
            for p in list_pipelines()
        ],
    )
