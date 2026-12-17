"""Work spread over processes that fork from this one, so that they share its data without copying it."""

from __future__ import annotations

import multiprocessing
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor

from atlas.derivations.common import worker_count

_TASK: list[Callable] = []


def _call(index: int):
    return _TASK[0](index)


def spread(task: Callable[[int], object], count: int) -> list:
    """task(i) for i in range(count), in order. `task` may use anything that exists before this is called."""
    _TASK[:] = [task]
    try:
        with ProcessPoolExecutor(max(1, min(worker_count(), count)), mp_context=multiprocessing.get_context("fork")) as pool:
            return list(pool.map(_call, range(count)))
    finally:
        _TASK.clear()
