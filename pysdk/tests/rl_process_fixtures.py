"""Importable factories used by Windows spawn-process rollout tests."""

from __future__ import annotations

import asyncio
import os
import time
from pathlib import Path

_FACTORY_CALLS = 0


class CountingEnvironment:
    def __init__(self, factory_instance: int = 0) -> None:
        self.steps = 0
        self.closed = False
        self.factory_instance = factory_instance

    def reset(self, *, seed: int | None = None):  # type: ignore[no-untyped-def]
        self.steps = 0
        return {
            "seed": seed,
            "pid": os.getpid(),
            "factory_instance": self.factory_instance,
        }, {"logical_time": 0.0}

    def step(self, action: object):  # type: ignore[no-untyped-def]
        if action == "crash":
            os._exit(23)
        if action == "delay":
            time.sleep(0.2)
        if action == "hang":
            time.sleep(1.0)
        self.steps += 1
        return (
            {"action": action, "steps": self.steps, "pid": os.getpid()},
            float(self.steps),
            False,
            False,
            {"logical_time": float(self.steps)},
        )

    def close(self) -> None:
        self.closed = True


class UnserializableResultEnvironment(CountingEnvironment):
    def step(self, action: object):  # type: ignore[no-untyped-def]
        self.steps += 1
        return (lambda: action, 1.0, False, False, {"logical_time": 1.0})


class EnvelopeBoundaryResultEnvironment(CountingEnvironment):
    def step(self, action: object) -> bytes:
        del action
        self.steps += 1
        return b"x" * 900


class InvalidEnvironment:
    pass


class CloseFailingEnvironment(CountingEnvironment):
    def close(self) -> None:
        self.closed = True
        raise RuntimeError("injected close failure")


class AsyncLoopBoundEnvironment:
    def __init__(self) -> None:
        self.loop: asyncio.AbstractEventLoop | None = None
        self.steps = 0

    async def reset(self, *, seed: int | None = None):  # type: ignore[no-untyped-def]
        self.loop = asyncio.get_running_loop()
        return {"seed": seed}, {"logical_time": 0.0}

    async def step(self, action: object):  # type: ignore[no-untyped-def]
        if asyncio.get_running_loop() is not self.loop:
            raise RuntimeError("worker event loop changed between RPCs")
        self.steps += 1
        return action, 1.0, False, False, {"logical_time": float(self.steps)}

    async def close(self) -> None:
        if asyncio.get_running_loop() is not self.loop:
            raise RuntimeError("worker event loop changed before close")


def counting_environment_factory() -> CountingEnvironment:
    global _FACTORY_CALLS
    _FACTORY_CALLS += 1
    return CountingEnvironment(_FACTORY_CALLS)


def unserializable_result_factory() -> UnserializableResultEnvironment:
    return UnserializableResultEnvironment()


def envelope_boundary_result_factory() -> EnvelopeBoundaryResultEnvironment:
    return EnvelopeBoundaryResultEnvironment()


def invalid_environment_factory() -> InvalidEnvironment:
    return InvalidEnvironment()


def close_failing_environment_factory() -> CloseFailingEnvironment:
    return CloseFailingEnvironment()


def async_loop_bound_environment_factory() -> AsyncLoopBoundEnvironment:
    return AsyncLoopBoundEnvironment()


def parallel_startup_waiting_factory() -> CountingEnvironment:
    marker = Path(os.environ["PYJEVSIM_PARALLEL_STARTUP_MARKER"])
    deadline = time.monotonic() + 5.0
    while not marker.is_file():
        if time.monotonic() >= deadline:
            raise TimeoutError("peer factory did not start concurrently")
        time.sleep(0.01)
    return CountingEnvironment()


def parallel_startup_signaling_factory() -> CountingEnvironment:
    marker = Path(os.environ["PYJEVSIM_PARALLEL_STARTUP_MARKER"])
    marker.write_text("ready", encoding="utf-8")
    return CountingEnvironment()
