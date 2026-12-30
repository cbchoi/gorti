"""True serial dispatch and explicit job-seed contracts (TASK-RL-133)."""

from __future__ import annotations

import asyncio
import threading
from collections.abc import Mapping
from typing import Literal, cast

import pytest

from pyjevsim_bridge.rl.local import (
    LocalRolloutBatchError,
    LocalRolloutCloseError,
    LocalRolloutPool,
    LocalRolloutPoolState,
    derive_episode_seed,
)
from pyjevsim_bridge.rl.local_process import ProcessBackendOptions

from .rl_process_fixtures import counting_environment_factory


class SyncEnvironment:
    def __init__(self, name: str, trace: list[tuple[str, str, int]]) -> None:
        self.name = name
        self.trace = trace
        self.steps = 0
        self.fail_steps = 0
        self.fail_closes = 0

    def mark(self, phase: str) -> None:
        self.trace.append((self.name, phase, threading.get_ident()))

    def reset(self, *, seed: int | None = None):  # type: ignore[no-untyped-def]
        self.mark("reset")
        self.steps = 0
        return {"seed": seed}, {"logical_time": 0.0}

    def step(self, action: object):  # type: ignore[no-untyped-def]
        self.mark("step")
        self.steps += 1
        if self.fail_steps:
            self.fail_steps -= 1
            raise RuntimeError("injected step failure")
        return action, 1.0, False, False, {"logical_time": float(self.steps)}

    def close(self) -> None:
        self.mark("close")
        if self.fail_closes:
            self.fail_closes -= 1
            raise RuntimeError("injected close failure")


class AsyncEnvironment(SyncEnvironment):
    async def reset(self, *, seed: int | None = None):  # type: ignore[no-untyped-def]
        self.mark("reset-enter")
        await asyncio.sleep(0)
        return super().reset(seed=seed)

    async def step(self, action: object):  # type: ignore[no-untyped-def]
        self.mark("step-enter")
        await asyncio.sleep(0)
        return super().step(action)

    async def close(self) -> None:
        self.mark("close-enter")
        await asyncio.sleep(0)
        super().close()


def prohibit_to_thread(monkeypatch: pytest.MonkeyPatch) -> None:
    async def forbidden(*args: object, **kwargs: object) -> None:
        raise AssertionError("serial path dispatched a worker thread")

    monkeypatch.setattr(asyncio, "to_thread", forbidden)


@pytest.mark.asyncio
async def test_serial_sync_reset_step_close_use_caller_thread(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prohibit_to_thread(monkeypatch)
    trace: list[tuple[str, str, int]] = []
    pool = LocalRolloutPool(
        {key: SyncEnvironment(key, trace) for key in ("b", "a")}, backend="serial"
    )
    assert pool.backend == "serial"
    await pool.reset(episode_seeds={"a": 10, "b": 20})
    await pool.step({"a": 1, "b": 2}, policy_version=0)
    await pool.close()
    assert trace == [
        (worker, phase, threading.get_ident())
        for phase in ("reset", "step", "close")
        for worker in ("a", "b")
    ]
    assert pool.state is LocalRolloutPoolState.CLOSED


@pytest.mark.asyncio
async def test_serial_async_workers_never_overlap_in_any_phase() -> None:
    trace: list[tuple[str, str, int]] = []
    pool = LocalRolloutPool(
        {key: AsyncEnvironment(key, trace) for key in ("b", "a")}, backend="serial"
    )
    await pool.reset()
    await pool.step({"a": 1, "b": 2}, policy_version=0)
    await pool.close()
    assert [(worker, phase) for worker, phase, _ in trace] == [
        (worker, event)
        for phase in ("reset", "step", "close")
        for worker in ("a", "b")
        for event in (f"{phase}-enter", phase)
    ]


@pytest.mark.asyncio
@pytest.mark.parametrize("async_workers", [False, True])
async def test_serial_dirty_recovery_closes_all_then_rebuilds_without_threads(
    monkeypatch: pytest.MonkeyPatch, async_workers: bool,
) -> None:
    prohibit_to_thread(monkeypatch)
    trace: list[tuple[str, str, int]] = []
    created: dict[str, list[SyncEnvironment]] = {"a": [], "b": []}

    def factory(worker: str):  # type: ignore[no-untyped-def]
        def build():  # type: ignore[no-untyped-def]
            trace.append((worker, "factory", threading.get_ident()))
            cls = AsyncEnvironment if async_workers else SyncEnvironment
            result = cls(worker, trace)
            created[worker].append(result)
            return result
        return build

    pool = LocalRolloutPool({key: factory(key) for key in ("a", "b")}, backend="serial")
    await pool.reset()
    created["a"][0].fail_steps = 1
    with pytest.raises(LocalRolloutBatchError, match="injected step failure"):
        await pool.step({"a": 1, "b": 2}, policy_version=0)
    trace.clear()
    await pool.reset(episode_seeds={"a": 31, "b": 32})
    expected: list[tuple[str, str]] = []
    for phase in ("close", "factory", "reset"):
        for worker in ("a", "b"):
            if async_workers and phase != "factory":
                expected.append((worker, f"{phase}-enter"))
            expected.append((worker, phase))
    assert [(worker, phase) for worker, phase, _ in trace] == expected
    assert all(thread == threading.get_ident() for _, _, thread in trace)
    assert all(len(items) == 2 and items[0] is not items[1] for items in created.values())
    await pool.close()


@pytest.mark.asyncio
async def test_serial_close_collects_all_failures_and_retries_only_failed_worker() -> None:
    trace: list[tuple[str, str, int]] = []
    first, second = (SyncEnvironment(key, trace) for key in ("a", "b"))
    first.fail_closes = 1
    pool = LocalRolloutPool({"a": first, "b": second}, backend="serial")
    with pytest.raises(LocalRolloutCloseError) as caught:
        await pool.close()
    assert set(caught.value.errors) == {"a"}
    assert pool.state is LocalRolloutPoolState.CLOSE_FAILED
    assert [(key, phase) for key, phase, _ in trace] == [("a", "close"), ("b", "close")]
    await pool.close()
    assert [(key, phase) for key, phase, _ in trace] == [
        ("a", "close"), ("b", "close"), ("a", "close")
    ]
    assert pool.state is LocalRolloutPoolState.CLOSED


@pytest.mark.asyncio
async def test_serial_cancelled_caller_drains_all_workers_before_close() -> None:
    trace: list[tuple[str, str, int]] = []
    entered, release = asyncio.Event(), asyncio.Event()

    class PausingEnvironment(AsyncEnvironment):
        async def step(self, action: object):  # type: ignore[no-untyped-def]
            self.mark("step-enter")
            entered.set()
            await release.wait()
            return SyncEnvironment.step(self, action)

    pool = LocalRolloutPool(
        {"a": PausingEnvironment("a", trace), "b": AsyncEnvironment("b", trace)},
        backend="serial",
    )
    await pool.reset()
    trace.clear()
    stepping = asyncio.create_task(pool.step({"a": 1, "b": 2}, policy_version=0))
    await entered.wait()
    stepping.cancel()
    closing = asyncio.create_task(pool.close())
    await asyncio.sleep(0)
    await asyncio.sleep(0)
    assert not stepping.done() and not closing.done()
    assert [(key, phase) for key, phase, _ in trace] == [("a", "step-enter")]
    release.set()
    with pytest.raises(asyncio.CancelledError):
        await stepping
    await closing
    assert [(key, phase) for key, phase, _ in trace] == [
        ("a", "step-enter"), ("a", "step"), ("b", "step-enter"), ("b", "step"),
        ("a", "close-enter"), ("a", "close"), ("b", "close-enter"), ("b", "close"),
    ]
    assert pool.state is LocalRolloutPoolState.CLOSED


@pytest.mark.asyncio
async def test_serial_reentrant_close_is_rejected_without_deadlock() -> None:
    class ReentrantEnvironment(AsyncEnvironment):
        async def close(self) -> None:
            await pool.close()

    pool = LocalRolloutPool({"a": ReentrantEnvironment("a", [])}, backend="serial")
    with pytest.raises(LocalRolloutCloseError) as caught:
        await asyncio.wait_for(pool.close(), timeout=2)
    assert isinstance(caught.value.errors["a"], RuntimeError)
    assert "close" in str(caught.value.errors["a"]).lower()


@pytest.mark.parametrize("invalid", [
    {}, {"a": 1}, {"a": 1, "b": 2, "extra": 3}, {"a": True, "b": 2},
    {"a": -1, "b": 2}, {"a": 1.0, "b": 2}, {"a": None, "b": 2},
    [("a", 1), ("b", 2)],
])
@pytest.mark.asyncio
async def test_explicit_seed_preflight_does_not_admit_or_mutate(invalid: object) -> None:
    trace: list[tuple[str, str, int]] = []
    pool = LocalRolloutPool(
        {key: SyncEnvironment(key, trace) for key in ("a", "b")},
        backend="serial", run_seed=17,
    )
    await pool.reset()
    trace.clear()
    with pytest.raises((TypeError, ValueError), match="episode_seeds"):
        await pool.reset(seed=99, episode_seeds=cast(Mapping[str, int], invalid))
    assert trace == []
    await pool.step({"a": 1, "b": 2}, policy_version=0)
    second = await pool.reset()
    assert [row.seed for row in second] == [derive_episode_seed(17, key, 1) for key in ("a", "b")]
    assert all(row.info["reset_attempt"] == 1 for row in second)
    await pool.close()


@pytest.mark.asyncio
async def test_explicit_map_is_snapshotted_before_admitted_reset_yields() -> None:
    trace: list[tuple[str, str, int]] = []
    entered, release = asyncio.Event(), asyncio.Event()

    class PausingReset(AsyncEnvironment):
        async def reset(self, *, seed: int | None = None):  # type: ignore[no-untyped-def]
            entered.set()
            await release.wait()
            return SyncEnvironment.reset(self, seed=seed)

    pool = LocalRolloutPool(
        {"a": PausingReset("a", trace), "b": AsyncEnvironment("b", trace)}, backend="serial"
    )
    schedule = {"a": 10, "b": 20}
    resetting = asyncio.create_task(pool.reset(episode_seeds=schedule))
    await entered.wait()
    schedule.clear()
    schedule["unknown"] = -1
    release.set()
    assert [row.seed for row in await resetting] == [10, 20]
    await pool.close()


@pytest.mark.asyncio
async def test_explicit_seed_map_overrides_one_reset_and_preserves_legacy_default() -> None:
    pool = LocalRolloutPool({"a": SyncEnvironment("a", [])}, backend="serial", run_seed=17)
    first = await pool.reset(seed=99, episode_seeds={"a": 100})
    second = await pool.reset()
    assert first[0].seed == 100
    assert second[0].seed == derive_episode_seed(99, "a", 1)
    await pool.close()


@pytest.mark.parametrize("backend", ["serial", "thread", "process"])
@pytest.mark.parametrize("width", [1, 2, 4])
@pytest.mark.asyncio
async def test_fixed_global_jobs_match_across_backends_and_widths(
    backend: Literal["serial", "thread", "process"], width: int,
) -> None:
    workers = tuple(f"worker-{index}" for index in range(width))
    pool = LocalRolloutPool(
        dict.fromkeys(workers, counting_environment_factory), backend=backend,
    )
    seen: list[tuple[int, int | None, int, object, float, bool, bool, float]] = []
    try:
        for base in range(0, 4, width):
            schedule = {worker: 1000 + base + slot for slot, worker in enumerate(workers)}
            resets = await pool.reset(episode_seeds=schedule)
            assert [row.observation["seed"] for row in resets] == list(schedule.values())
            for step in (1, 2):
                actions = {worker: 10 * (base + slot) + step for slot, worker in enumerate(workers)}
                records = await pool.step(actions, policy_version=0)
                for slot, row in enumerate(records):
                    # PID/factory incarnation are diagnostics, not semantic state.
                    seen.append((
                        base + slot, resets[slot].seed, row.step_id,
                        row.next_observation["action"], row.reward,
                        row.terminated, row.truncated, row.logical_time,
                    ))
    finally:
        await pool.close()
    assert sorted(seen) == [
        (job, 1000 + job, step, 10 * job + step, float(step), False, False, float(step))
        for job in range(4) for step in (1, 2)
    ]
    assert pool.state is LocalRolloutPoolState.CLOSED
    assert all(receipt.succeeded for receipt in pool.close_receipts.values())


def test_serial_rejects_process_only_options() -> None:
    with pytest.raises(ValueError, match="process_options"):
        LocalRolloutPool(
            {"a": counting_environment_factory}, backend="serial",
            process_options=ProcessBackendOptions(),
        )


class _ResetFailure(SyncEnvironment):
    def reset(self, *, seed: int | None = None):  # type: ignore[no-untyped-def]
        raise RuntimeError("injected reset failure")


class _MalformedStep(SyncEnvironment):
    def step(self, action: object):  # type: ignore[no-untyped-def]
        return ("malformed",)


class _MalformedReset(SyncEnvironment):
    def reset(self, *, seed: int | None = None):  # type: ignore[no-untyped-def]
        return ("malformed",)


def _reset_failure_factory() -> _ResetFailure:
    return _ResetFailure("fault", [])


def _step_failure_factory() -> SyncEnvironment:
    result = SyncEnvironment("fault", [])
    result.fail_steps = 1
    return result


def _malformed_step_factory() -> _MalformedStep:
    return _MalformedStep("fault", [])


def _malformed_reset_factory() -> _MalformedReset:
    return _MalformedReset("fault", [])


@pytest.mark.parametrize("backend", ["serial", "thread", "process"])
@pytest.mark.parametrize("phase", ["reset", "step", "reset-validation", "step-validation"])
@pytest.mark.asyncio
async def test_failed_batch_retains_unvalidated_peer_returns_without_admission(
    backend: Literal["serial", "thread", "process"], phase: str,
) -> None:
    factory = {
        "reset": _reset_failure_factory,
        "step": _step_failure_factory,
        "reset-validation": _malformed_reset_factory,
        "step-validation": _malformed_step_factory,
    }[phase]
    pool = LocalRolloutPool(
        {"a": factory, "b": counting_environment_factory}, backend=backend,
    )
    try:
        if not phase.startswith("reset"):
            await pool.reset(episode_seeds={"a": 31, "b": 32})
        with pytest.raises(LocalRolloutBatchError) as caught:
            if phase.startswith("reset"):
                await pool.reset(episode_seeds={"a": 31, "b": 32})
            else:
                await pool.step({"a": 1, "b": 2}, policy_version=0)
        error = caught.value
        assert error.phase == phase
        assert set(error.errors) == {"a"}
        expected = {"a", "b"} if phase.endswith("validation") else {"b"}
        assert set(error.returned_results) == expected
        healthy = error.returned_results["b"]
        assert isinstance(healthy, tuple)
        if phase.startswith("reset"):
            assert healthy[0]["seed"] == 32
        else:
            assert healthy[0]["steps"] == 1 and healthy[0]["action"] == 2
        if phase.endswith("validation"):
            assert error.returned_results["a"] == ("malformed",)
        with pytest.raises(TypeError):
            error.returned_results["b"] = "overwritten"  # type: ignore[index]
        with pytest.raises(RuntimeError, match="reset"):
            await pool.step({"a": 1, "b": 2}, policy_version=0)
    finally:
        await pool.close()
    assert pool.state is LocalRolloutPoolState.CLOSED


def test_failure_return_container_is_copied_and_preflight_default_is_empty() -> None:
    supplied = {"a": ("unvalidated",)}
    error = LocalRolloutBatchError("reset", {"b": RuntimeError("fault")}, returned_results=supplied)
    supplied.clear()
    assert dict(error.returned_results) == {"a": ("unvalidated",)}
    assert dict(LocalRolloutBatchError("action-preflight", {}).returned_results) == {}
