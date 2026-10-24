"""Processing graph: validation, evaluation order, upstream hashes and cached evaluation."""

import hashlib
import json
from collections import deque
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from sar_sim.core.blocks import (
    Domains,
    domain_mismatch,
    get_block,
    output_domains,
)
from sar_sim.core.cache import LruCache

MAX_NODES = 32


@dataclass(frozen=True)
class NodeSpec:
    """One node of the graph: its block, the node it reads and the block parameters."""

    id: str
    block: str
    input: str | None
    params: Mapping[str, Any] = field(default_factory=dict)


def order_graph(nodes: Sequence[NodeSpec]) -> list[NodeSpec]:
    """Check the graph and return it in evaluation order.

    The source comes first, then nodes breadth-first by input (children in request order).

    Raises
    ------
    ValueError
        If the graph is empty or larger than ``MAX_NODES``, an id repeats, a block is unknown,
        there is not exactly one source, a source has an input, another node has none or reads
        an unknown node, a node reads an analysis (sink) node, a node is unreachable from the
        source (cycle), or a wire joins incompatible domains.
    """
    if not nodes:
        raise ValueError("The graph needs at least one node.")
    if len(nodes) > MAX_NODES:
        raise ValueError(f"At most {MAX_NODES} nodes, got {len(nodes)}.")
    by_id: dict[str, NodeSpec] = {}
    for node in nodes:
        if node.id in by_id:
            raise ValueError(f"Duplicate node id {node.id!r}.")
        by_id[node.id] = node
    metas = {}
    for node in nodes:
        try:
            metas[node.id] = get_block(node.block)
        except KeyError:
            raise ValueError(f"Unknown block {node.block!r}.") from None
    sources = [n for n in nodes if metas[n.id].accepts is None]
    if len(sources) != 1:
        raise ValueError(f"The graph needs exactly one source node, got {len(sources)}.")
    for node in nodes:
        if metas[node.id].accepts is None:
            if node.input is not None:
                raise ValueError(f"Source node {node.id!r} cannot have an input.")
        elif node.input is None:
            raise ValueError(f"Node {node.id!r} needs an input.")
        elif node.input not in by_id:
            raise ValueError(f"Node {node.id!r} reads unknown node {node.input!r}.")

    children: dict[str, list[NodeSpec]] = {n.id: [] for n in nodes}
    for node in nodes:
        if node.input is not None:
            children[node.input].append(node)
    source = sources[0]
    out: dict[str, Domains] = {source.id: output_domains(metas[source.id], None)}
    order = [source]
    queue = deque([source])
    while queue:
        parent = queue.popleft()
        for child in children[parent.id]:
            meta = metas[child.id]
            if metas[parent.id].sink:
                raise ValueError(
                    f"Node {child.id!r} reads node {parent.id!r}, "
                    f"but {metas[parent.id].title} has no output."
                )
            mismatch = domain_mismatch(meta, out[parent.id])
            if mismatch is not None:
                raise ValueError(
                    f"Node {child.id!r} ({meta.title}) {mismatch} from node {parent.id!r}."
                )
            out[child.id] = output_domains(meta, out[parent.id])
            order.append(child)
            queue.append(child)
    for node in nodes:
        if node.id not in out:
            raise ValueError(f"Node {node.id!r} is not connected to the source (cycle).")
    return order


def node_keys(order: Sequence[NodeSpec], scenario_key: str) -> dict[str, str]:
    """Hash of each node's upstream: scenario, ancestors' blocks and parameters, its own.

    Parameters
    ----------
    order : sequence of NodeSpec
        Nodes in evaluation order (a node's input precedes it).
    scenario_key : str
        Hash of the scenario; the parent key of the source.
    """
    keys: dict[str, str] = {}
    for node in order:
        parent = scenario_key if node.input is None else keys[node.input]
        params = json.dumps(dict(node.params), sort_keys=True, separators=(",", ":"))
        keys[node.id] = hashlib.sha256(f"{parent}|{node.block}|{params}".encode()).hexdigest()
    return keys


def evaluate(
    node_id: str,
    nodes: Mapping[str, NodeSpec],
    keys: Mapping[str, str],
    scenario: Mapping[str, Any],
    cache: LruCache,
) -> Any:
    """Evaluate a node, reusing cached results of it and of its ancestors.

    Returns
    -------
    ProcessingData or object
        The matrix of the node, or the report of an analysis block.

    Raises
    ------
    ValueError
        Whatever a block raises (propagated).
    """
    cached = cache.get(keys[node_id])
    if cached is not None:
        return cached
    spec = nodes[node_id]
    meta = get_block(spec.block)
    kwargs = {name: scenario[name] for name in meta.scenario} | dict(spec.params)
    if spec.input is None:
        result = meta.function(**kwargs)
    else:
        upstream = evaluate(spec.input, nodes, keys, scenario, cache)
        result = meta.function(upstream, **kwargs)
    cache.put(keys[node_id], result)
    return result
