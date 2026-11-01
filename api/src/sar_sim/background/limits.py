"""The size limits now: the machine, the free disk and the store, with ``SAR_SIM_*`` overrides."""

import os

from sar_sim.background.store import NodeStore, data_dir
from sar_sim.core.machine import ENV_PREFIX, Limits, compute_limits, disk_free, read_machine


def current_limits(store: NodeStore | None = None) -> Limits:
    """Limits now: ``compute_limits(read_machine(), disk_free(root), used, os.environ)``.

    ``root`` and ``used`` come from ``store`` (``store.root``, ``store.total_bytes()``), or from
    ``data_dir()`` and 0 without one. When ``store.max_bytes`` is set it replaces the computed
    ``store_bytes`` (before ``background_samples`` is derived) unless ``SAR_SIM_STORE_BYTES``
    is set.

    Parameters
    ----------
    store : NodeStore or None, default None
        The store whose folder and size feed the store budget.

    Returns
    -------
    Limits
        The limits of this machine at this moment.

    Raises
    ------
    ValueError
        If a ``SAR_SIM_*`` override is not a positive integer.
    """
    env = dict(os.environ)
    if store is None:
        root, used = data_dir(), 0
    else:
        root, used = store.root, store.total_bytes()
        if store.max_bytes is not None:
            env.setdefault(f"{ENV_PREFIX}STORE_BYTES", str(store.max_bytes))
    return compute_limits(read_machine(), disk_free(root), used, env)
