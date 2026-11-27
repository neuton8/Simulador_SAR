"""Catalog endpoint: primitive and stage metadata."""

from collections.abc import Sequence

from fastapi import APIRouter

from sar_sim.core.blocks import Domains, list_blocks
from sar_sim.core.evaluate import function_arguments, scenario_arguments, source_location
from sar_sim.core.pipelines import list_pipelines
from sar_sim.core.registry import Param, PrimitiveMeta, StageMeta, list_primitives, list_stages
from sar_sim.model.graph import (
    build_model,
    review_of,
    unplaced_primitives,
    unused_primitives,
)
from sar_sim.model.types import BranchTag, ModelGraph, Node
from sar_sim.schemas.catalog import (
    ArgumentOut,
    BlockOut,
    CatalogOut,
    DomainsOut,
    ModelBranchOptionOut,
    ModelBranchOut,
    ModelBranchTagOut,
    ModelChapterOut,
    ModelEdgeOut,
    ModelLaneOut,
    ModelNodeOut,
    ModelNoteOut,
    ModelOut,
    ModelReviewOut,
    ParamOut,
    PipelineOut,
    PrimitiveOut,
    ProducesWhenOut,
    StageOut,
    StepOut,
)

router = APIRouter(tags=["catalog"])


def _param(p: Param) -> ParamOut:
    return ParamOut(name=p.name, unit=p.unit, description=p.description, symbol=p.symbol)


def _arguments(m: PrimitiveMeta, stages: Sequence[StageMeta]) -> list[ArgumentOut]:
    declared = {p.name: p for p in m.params}
    prefill = scenario_arguments(m, stages)
    return [
        ArgumentOut(
            name=a.name,
            kind=a.kind,
            default=a.default,
            symbol=declared[a.name].symbol if a.name in declared else "",
            unit=declared[a.name].unit if a.name in declared else None,
            from_scenario=a.name in prefill,
        )
        for a in function_arguments(m.function)
    ]


def _domains(d: Domains) -> DomainsOut:
    return DomainsOut(range=d.range, azimuth=d.azimuth)


def _tag(tag: BranchTag | None) -> ModelBranchTagOut | None:
    return None if tag is None else ModelBranchTagOut(branch=tag.branch, option=tag.option)


def _node(graph: ModelGraph, n: Node) -> ModelNodeOut:
    review = review_of(graph, n.id)
    return ModelNodeOut(
        id=n.id,
        kind=n.kind,
        title=n.title,
        lane=n.lane,
        order=n.order,
        role=n.role,
        primitive=n.primitive or None,
        stage=n.stage or None,
        param=n.param or None,
        step=n.step or None,
        group=n.group or None,
        branch=_tag(n.branch),
        notes=list(n.notes),
        review=ModelReviewOut(status=review.status, date=review.date, note=review.note),
    )


def _model(graph: ModelGraph) -> ModelOut:
    return ModelOut(
        lanes=[ModelLaneOut(id=lane.id, title=lane.title) for lane in graph.lanes],
        branches=[
            ModelBranchOut(
                id=b.id,
                title=b.title,
                stage=b.stage,
                param=b.param,
                options=[ModelBranchOptionOut(id=o.id, title=o.title) for o in b.options],
            )
            for b in graph.branches
        ],
        notes=[ModelNoteOut(id=n.id, kind=n.kind, title=n.title, text=n.text) for n in graph.notes],
        nodes=[_node(graph, n) for n in graph.nodes],
        edges=[
            ModelEdgeOut(
                source=e.source,
                target=e.target,
                quantity=e.quantity,
                branches=[ModelBranchTagOut(branch=t.branch, option=t.option) for t in e.branches],
            )
            for e in graph.edges
        ],
        chapters=[
            ModelChapterOut(
                id=c.id,
                title=c.title,
                decide=c.decide,
                nodes=list(c.nodes),
                notes=list(c.notes),
            )
            for c in graph.chapters
        ],
        unplaced=unplaced_primitives(graph),
        unused=unused_primitives(),
    )


@router.get("/catalog", operation_id="get_catalog", response_model=CatalogOut)
def get_catalog() -> CatalogOut:
    """Return every registered primitive, stage, processing block and pipeline."""
    stages = list_stages()
    return CatalogOut(
        primitives=[
            PrimitiveOut(
                name=m.name,
                group=m.group,
                equation=m.equation,
                symbols=m.symbols,
                params=[_param(p) for p in m.params],
                summary=m.summary,
                reference=m.reference,
                module=m.module,
                source=source_location(m.function),
                arguments=_arguments(m, stages),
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
                        reference=step.reference,
                    )
                    for step in m.steps
                ],
                module=m.module,
                source=source_location(m.function),
            )
            for m in stages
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
                accepts_ground=m.accepts_ground,
                produces_when=(
                    None
                    if m.produces_when is None
                    else ProducesWhenOut(
                        param=m.produces_when[0],
                        value=str(m.produces_when[1]),
                        produces=_domains(m.produces_when[2]),
                    )
                ),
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
        model=_model(build_model()),
    )
