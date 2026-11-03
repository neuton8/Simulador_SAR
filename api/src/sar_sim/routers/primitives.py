"""Endpoint that runs one primitive on numbers (the model page's Try equation)."""

from fastapi import APIRouter, HTTPException

from sar_sim.core.evaluate import evaluate_primitive
from sar_sim.core.registry import get_primitive
from sar_sim.schemas.evaluate import EvaluatedValueOut, EvaluateIn, EvaluateOut

router = APIRouter(prefix="/primitives", tags=["primitives"])


@router.post("/{name}/evaluate", operation_id="evaluate_primitive", response_model=EvaluateOut)
def evaluate(name: str, body: EvaluateIn) -> EvaluateOut:
    """Run a registered primitive on number arguments and return its result for display.

    404 for an unknown primitive (``get_primitive`` KeyError -> HTTPException); ValueErrors
    become 422 through the app's handler.
    """
    try:
        meta = get_primitive(name)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc.args[0])) from exc
    return EvaluateOut(
        values=[
            EvaluatedValueOut(
                kind=v.kind,
                text=v.text,
                value=v.value,
                shape=list(v.shape),
                head=list(v.head),
                tail=list(v.tail),
            )
            for v in evaluate_primitive(meta, body.arguments)
        ]
    )
