"""Work spread over processes that fork from this one, so that they share its data without copying it."""

from __future__ import annotations

import multiprocessing
import traceback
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


def aside(task: Callable[[], object]) -> Callable[[], object]:
    """Start `task` in a process of its own and return a function that waits for its result. The caller goes on meanwhile."""
    context = multiprocessing.get_context("fork")
    here, there = context.Pipe(duplex=False)

    def run() -> None:
        try:
            there.send((task(), None))
        except Exception as error:
            traceback.print_exc()
            there.send((None, f"{type(error).__name__}: {error}"))

    process = context.Process(target=run)
    process.start()
    there.close()

    def result() -> object:
        try:
            found, error = here.recv()
        except EOFError:
            found, error = None, "the process ended without a result"
        process.join()
        if error:
            raise RuntimeError(f"a step that ran aside failed: {error}")
        return found

    return result
