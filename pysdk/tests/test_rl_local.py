"""Local pyjevsim RL rollout contract tests."""

from __future__ import annotations

import asyncio
import threading
from dataclasses import FrozenInstanceError

import pytest

from pyjevsim_bridge.rl import (
    LocalRolloutBatchError,
    LocalRolloutCloseError,
    LocalRolloutPool,
    LocalRolloutPoolState,
    LocalRolloutRecoveryError,
    WorkerCloseReceipt,
    derive_episode_seed,
)
from pyjevsim_bridge.rl.records import ActionCommand, TransitionRecord


class _Environment:
    def __init__(self, name: str, delay: float = 0.0) -> None:
        self.name = name
        self.delay = delay
        self.reset_seeds: list[int | None] = []
        self.actions: list[object] = []
        self.closed = 0
        self.episode = 0

    async def reset(self, *, seed: int | None = None):  # type: ignore[no-untyped-def]
        await asyncio.sleep(self.delay)
        self.reset_seeds.append(seed)
        self.episode += 1
        return f"{self.name}-initial", {
            "episode_id": f"{self.name}-episode-{self.episode}",
            "logical_time": 0.0,
        }

    async def step(self, action: object):  # type: ignore[no-untyped-def]
        await asyncio.sleep(self.delay)
        self.actions.append(action)
        return (
            f"{self.name}-observation-{len(self.actions)}",
            float(len(self.actions)),
            False,
            False,
            {"logical_time": float(len(self.actions))},
        )

    async def close(self) -> None:
        self.closed += 1


class _RecoveryController:
    def __init__(self) -> None:
        self.fail_resets = 0
        self.fail_steps = 0
        self.fail_closes = 0


class _RecoverableEnvironment(_Environment):
    def __init__(self, name: str, serial: int, control: _RecoveryController) -> None:
        super().__init__(name)
        self.serial = serial
        self.control = control
        self.value = 0

    async def reset(self, *, seed: int | None = None):  # type: ignore[no-untyped-def]
        self.reset_seeds.append(seed)
        if self.control.fail_resets:
            self.control.fail_resets -= 1
            raise RuntimeError(f"{self.name} reset failed")
        self.actions.clear()
        self.value = 0 if seed is None else seed % 997
        return self.value, {"logical_time": 0.0}

    async def step(self, action: object):  # type: ignore[no-untyped-def]
        self.actions.append(action)
        if self.control.fail_steps:
            self.control.fail_steps -= 1
            raise RuntimeError(f"{self.name} step failed")
        self.value += int(action)
        return (
            self.value,
            float(self.value),
            False,
            False,
            {"logical_time": float(len(self.actions))},
        )

    async def close(self) -> None:
        self.closed += 1
        if self.control.fail_closes:
            self.control.fail_closes -= 1
            raise RuntimeError(f"{self.name} close failed")


class _RecoveryFactory:
    def __init__(self, name: str, control: _RecoveryController) -> None:
        self.name = name
        self.control = control
        self.created: list[_RecoverableEnvironment] = []

    def __call__(self) -> _RecoverableEnvironment:
        environment = _RecoverableEnvironment(
            self.name, len(self.created), self.control
        )
        self.created.append(environment)
        return environment


def test_stable_seed_derivation_is_worker_and_episode_specific() -> None:
    first = derive_episode_seed(1516, "actor-a", 0)
    assert first == derive_episode_seed(1516, "actor-a", 0)
    assert first != derive_episode_seed(1516, "actor-b", 0)
    assert first != derive_episode_seed(1516, "actor-a", 1)
    assert derive_episode_seed(None, "actor-a", 0) is None


def test_lifecycle_types_are_available_from_public_rl_api() -> None:
    receipt = WorkerCloseReceipt("worker", attempt=1, succeeded=True)
    assert receipt.worker_id == "worker"
    assert LocalRolloutPoolState.OPEN.value == "open"
    assert issubclass(LocalRolloutCloseError, RuntimeError)
    assert issubclass(LocalRolloutRecoveryError, RuntimeError)


@pytest.mark.asyncio
async def test_results_use_worker_id_order_not_completion_order() -> None:
    slow = _Environment("slow", delay=0.02)
    fast = _Environment("fast")
    pool = LocalRolloutPool(
        {"worker-z": fast, "worker-a": slow}, run_id="run-1", generation=4
    )

    resets = await pool.reset(seed=42)
    assert [result.worker_id for result in resets] == ["worker-a", "worker-z"]

    transitions = await pool.step(
        {"worker-z": "right", "worker-a": "left"}, policy_version=7
    )
    assert [record.worker_id for record in transitions] == ["worker-a", "worker-z"]
    assert transitions[0].previous_observation == "slow-initial"
    assert transitions[0].next_observation == "slow-observation-1"
    assert transitions[0].step_id == 1
    assert transitions[0].policy_version == 7
    assert transitions[0].generation == 4
    assert transitions[0].idempotency_key

    await pool.close()
    await pool.close()
    assert slow.closed == fast.closed == 1


@pytest.mark.asyncio
async def test_missing_or_extra_actions_fail_before_any_worker_advances() -> None:
    first = _Environment("first")
    second = _Environment("second")
    pool = LocalRolloutPool({"first": first, "second": second})
    await pool.reset(seed=3)

    with pytest.raises(ValueError, match="missing actions"):
        await pool.step({"first": 1}, policy_version=0)
    with pytest.raises(ValueError, match="extra actions"):
        await pool.step(
            {"first": 1, "second": 2, "unknown": 3}, policy_version=0
        )

    assert first.actions == []
    assert second.actions == []
    await pool.close()


def test_environment_instances_must_be_isolated() -> None:
    shared = _Environment("shared")
    with pytest.raises(ValueError, match="distinct environment"):
        LocalRolloutPool({"first": shared, "second": shared})


@pytest.mark.asyncio
async def test_each_reset_advances_stable_episode_seed() -> None:
    environment = _Environment("only")
    pool = LocalRolloutPool({"worker": environment}, run_seed=99)

    first = await pool.reset()
    second = await pool.reset()
    assert first[0].seed == derive_episode_seed(99, "worker", 0)
    assert second[0].seed == derive_episode_seed(99, "worker", 1)
    assert first[0].seed != second[0].seed
    await pool.close()


def test_action_record_is_immutable_and_validated() -> None:
    command = ActionCommand(
        run_id="run",
        generation=0,
        worker_id="worker",
        episode_id="episode",
        step_id=0,
        policy_version=1,
        idempotency_key="key",
        logical_time=0.0,
        payload={"move": 1},
    )
    assert command.action == {"move": 1}
    with pytest.raises(FrozenInstanceError):
        command.step_id = 2  # type: ignore[misc]


@pytest.mark.asyncio
async def test_partial_worker_failure_requires_full_batch_reset() -> None:
    healthy = _Environment("healthy")
    failing = _Environment("failing")
    pool = LocalRolloutPool({"healthy": healthy, "failing": failing})
    await pool.reset()

    async def fail_step(action: object):  # type: ignore[no-untyped-def]
        del action
        raise RuntimeError("model failed")

    failing.step = fail_step  # type: ignore[method-assign]
    with pytest.raises(LocalRolloutBatchError, match="reset required"):
        await pool.step({"healthy": 1, "failing": 1}, policy_version=0)
    with pytest.raises(RuntimeError, match="requires reset"):
        await pool.step({"healthy": 2, "failing": 2}, policy_version=0)
    await pool.close()


def test_transition_deep_freezes_nested_state_and_thaws_for_transport() -> None:
    source = {"values": [{"value": 1}]}
    record = TransitionRecord(
        run_id="run",
        generation=0,
        worker_id="worker",
        episode_id="episode",
        step_id=1,
        policy_version=0,
        idempotency_key="key",
        logical_time=1.0,
        previous_observation=source,
        action={"move": [1]},
        next_observation={"values": [2]},
        reward=1.0,
        terminated=False,
        truncated=False,
    )
    source["values"][0]["value"] = 99

    assert record.previous_observation["values"][0]["value"] == 1  # type: ignore[index]
    assert record.to_dict()["payload"]["previous_observation"] == {  # type: ignore[index]
        "values": [{"value": 1}]
    }


@pytest.mark.asyncio
async def test_worker_logical_time_must_not_regress() -> None:
    environment = _Environment("worker")
    pool = LocalRolloutPool({"worker": environment})
    await pool.reset()
    await pool.step({"worker": 1}, policy_version=0)

    async def regressing_step(action: object):  # type: ignore[no-untyped-def]
        del action
        return "observation", 0.0, False, False, {"logical_time": 0.5}

    environment.step = regressing_step  # type: ignore[method-assign]
    with pytest.raises(LocalRolloutBatchError, match="regressed"):
        await pool.step({"worker": 2}, policy_version=0)
    with pytest.raises(RuntimeError, match="requires reset"):
        await pool.step({"worker": 3}, policy_version=0)
    await pool.close()


@pytest.mark.asyncio
async def test_close_stops_admission_and_drains_in_flight_reset() -> None:
    environment = _Environment("worker")
    reset_started = asyncio.Event()
    release_reset = asyncio.Event()

    async def blocked_reset(*, seed: int | None = None):  # type: ignore[no-untyped-def]
        del seed
        reset_started.set()
        await release_reset.wait()
        return "observation", {"logical_time": 0.0}

    environment.reset = blocked_reset  # type: ignore[method-assign]
    pool = LocalRolloutPool({"worker": environment})
    reset_task = asyncio.create_task(pool.reset())
    await reset_started.wait()

    close_task = asyncio.create_task(pool.close())
    await asyncio.sleep(0)
    assert pool.state is LocalRolloutPoolState.CLOSING
    assert environment.closed == 0
    with pytest.raises(RuntimeError, match="does not admit operations"):
        await pool.reset()

    release_reset.set()
    await reset_task
    await close_task
    assert pool.state is LocalRolloutPoolState.CLOSED
    assert environment.closed == 1


@pytest.mark.asyncio
async def test_concurrent_close_callers_share_one_worker_close() -> None:
    environment = _Environment("worker")
    close_started = asyncio.Event()
    release_close = asyncio.Event()

    async def blocked_close() -> None:
        environment.closed += 1
        close_started.set()
        await release_close.wait()

    environment.close = blocked_close  # type: ignore[method-assign]
    pool = LocalRolloutPool({"worker": environment})
    first = asyncio.create_task(pool.close())
    await close_started.wait()
    second = asyncio.create_task(pool.close())
    await asyncio.sleep(0)
    release_close.set()
    await asyncio.gather(first, second)

    assert environment.closed == 1
    assert pool.state is LocalRolloutPoolState.CLOSED
    assert pool.close_receipts["worker"].succeeded
    assert pool.close_receipts["worker"].attempt == 1


@pytest.mark.asyncio
async def test_close_retry_targets_only_failed_workers() -> None:
    healthy = _Environment("healthy")
    flaky = _Environment("flaky")

    async def flaky_close() -> None:
        flaky.closed += 1
        if flaky.closed == 1:
            raise RuntimeError("transient close failure")

    flaky.close = flaky_close  # type: ignore[method-assign]
    pool = LocalRolloutPool({"healthy": healthy, "flaky": flaky})

    with pytest.raises(LocalRolloutCloseError) as failure:
        await pool.close()
    assert set(failure.value.errors) == {"flaky"}
    assert failure.value.receipts["flaky"].worker_id == "flaky"
    assert pool.state is LocalRolloutPoolState.CLOSE_FAILED
    assert healthy.closed == flaky.closed == 1
    with pytest.raises(RuntimeError, match="close-failed"):
        await pool.reset()

    await pool.close()
    assert pool.state is LocalRolloutPoolState.CLOSED
    assert healthy.closed == 1
    assert flaky.closed == 2
    assert pool.close_receipts["healthy"].attempt == 1
    assert pool.close_receipts["flaky"].attempt == 2


@pytest.mark.asyncio
async def test_reset_callback_close_reentry_fails_fast_without_poisoning_pool() -> None:
    environment = _Environment("worker")
    pool = LocalRolloutPool({"worker": environment})
    rejections: list[str] = []

    async def reset_with_close(*, seed: int | None = None):  # type: ignore[no-untyped-def]
        del seed
        try:
            await pool.close()
        except RuntimeError as error:
            rejections.append(str(error))
        return "observation", {"logical_time": 0.0}

    environment.reset = reset_with_close  # type: ignore[method-assign]

    results = await pool.reset()

    assert results[0].observation == "observation"
    assert rejections == [
        "local rollout pool close cannot be awaited from its active reset "
        "execution context"
    ]
    assert pool.state is LocalRolloutPoolState.OPEN
    assert pool.close_receipts == {}

    await pool.close()
    assert pool.state is LocalRolloutPoolState.CLOSED
    assert pool.close_receipts["worker"].succeeded
    assert pool.close_receipts["worker"].attempt == 1


@pytest.mark.asyncio
async def test_step_callback_close_reentry_fails_fast_without_poisoning_pool() -> None:
    environment = _Environment("worker")
    pool = LocalRolloutPool({"worker": environment})
    await pool.reset()
    rejections: list[str] = []

    async def step_with_close(action: object):  # type: ignore[no-untyped-def]
        del action
        try:
            await pool.close()
        except RuntimeError as error:
            rejections.append(str(error))
        return "next", 1.0, False, False, {"logical_time": 1.0}

    environment.step = step_with_close  # type: ignore[method-assign]

    records = await pool.step({"worker": "action"}, policy_version=1)

    assert records[0].next_observation == "next"
    assert rejections == [
        "local rollout pool close cannot be awaited from its active step "
        "execution context"
    ]
    assert pool.state is LocalRolloutPoolState.OPEN
    assert pool.close_receipts == {}

    await pool.close()
    assert pool.state is LocalRolloutPoolState.CLOSED
    assert pool.close_receipts["worker"].succeeded


@pytest.mark.asyncio
async def test_worker_close_reentry_becomes_receipt_failure_then_retries() -> None:
    environment = _Environment("worker")
    pool = LocalRolloutPool({"worker": environment})

    async def close_with_reentry() -> None:
        environment.closed += 1
        await pool.close()

    environment.close = close_with_reentry  # type: ignore[method-assign]

    with pytest.raises(LocalRolloutCloseError) as failure:
        await pool.close()

    assert pool.state is LocalRolloutPoolState.CLOSE_FAILED
    receipt = failure.value.receipts["worker"]
    assert receipt == pool.close_receipts["worker"]
    assert receipt.attempt == 1
    assert not receipt.succeeded
    assert isinstance(receipt.error, RuntimeError)
    assert str(receipt.error) == (
        "local rollout pool close cannot be awaited from its active worker "
        "close (worker) execution context"
    )

    async def retryable_close() -> None:
        environment.closed += 1

    environment.close = retryable_close  # type: ignore[method-assign]
    await pool.close()

    assert pool.state is LocalRolloutPoolState.CLOSED
    assert environment.closed == 2
    assert pool.close_receipts["worker"].succeeded
    assert pool.close_receipts["worker"].attempt == 2


@pytest.mark.asyncio
async def test_active_reset_rejects_reset_and_step_before_worker_call() -> None:
    environment = _Environment("worker")
    started = asyncio.Event()
    release = asyncio.Event()

    async def blocked_reset(*, seed: int | None = None):  # type: ignore[no-untyped-def]
        del seed
        environment.reset_seeds.append(None)
        started.set()
        await release.wait()
        return "observation", {"logical_time": 0.0}

    environment.reset = blocked_reset  # type: ignore[method-assign]
    pool = LocalRolloutPool({"worker": environment})
    active = asyncio.create_task(pool.reset())
    await started.wait()

    with pytest.raises(RuntimeError, match="only one reset or step"):
        await pool.reset()
    with pytest.raises(RuntimeError, match="only one reset or step"):
        await pool.step({"worker": "action"}, policy_version=0)
    assert len(environment.reset_seeds) == 1
    assert environment.actions == []

    release.set()
    await active
    await pool.close()


@pytest.mark.asyncio
async def test_active_step_rejects_second_step_before_worker_call() -> None:
    environment = _Environment("worker")
    pool = LocalRolloutPool({"worker": environment})
    await pool.reset()
    started = asyncio.Event()
    release = asyncio.Event()

    async def blocked_step(action: object):  # type: ignore[no-untyped-def]
        environment.actions.append(action)
        started.set()
        await release.wait()
        return "next", 1.0, False, False, {"logical_time": 1.0}

    environment.step = blocked_step  # type: ignore[method-assign]
    active = asyncio.create_task(
        pool.step({"worker": "first"}, policy_version=0)
    )
    await started.wait()

    with pytest.raises(RuntimeError, match="only one reset or step"):
        await pool.step({"worker": "second"}, policy_version=0)
    with pytest.raises(RuntimeError, match="only one reset or step"):
        await pool.reset()
    assert environment.actions == ["first"]
    assert len(environment.reset_seeds) == 1

    release.set()
    await active
    await pool.close()


@pytest.mark.asyncio
async def test_repeated_caller_cancel_drains_owned_reset_and_preserves_first() -> None:
    environment = _Environment("worker")
    started = asyncio.Event()
    release = asyncio.Event()

    async def blocked_reset(*, seed: int | None = None):  # type: ignore[no-untyped-def]
        del seed
        started.set()
        await release.wait()
        environment.reset_seeds.append(1516)
        return "observation", {"logical_time": 0.0}

    environment.reset = blocked_reset  # type: ignore[method-assign]
    pool = LocalRolloutPool({"worker": environment})
    caller = asyncio.create_task(pool.reset())
    await started.wait()
    caller.cancel("first-cancellation")

    async def repeat_then_release() -> None:
        await asyncio.sleep(0)
        caller.cancel("later-cancellation")
        await asyncio.sleep(0)
        assert not caller.done()
        release.set()

    coordinator = asyncio.create_task(repeat_then_release())
    with pytest.raises(asyncio.CancelledError) as cancellation:
        await caller
    await coordinator

    assert cancellation.value.args == ("first-cancellation",)
    assert environment.reset_seeds == [1516]
    assert pool.state is LocalRolloutPoolState.OPEN
    with pytest.raises(RuntimeError, match="requires reset"):
        await pool.step({"worker": "action"}, policy_version=0)
    await pool.close()


@pytest.mark.asyncio
async def test_cancelled_sync_reset_drains_thread_before_close() -> None:
    environment = _Environment("worker")
    started = threading.Event()
    release = threading.Event()

    def blocked_reset(*, seed: int | None = None):  # type: ignore[no-untyped-def]
        del seed
        started.set()
        release.wait()
        environment.reset_seeds.append(42)
        return "observation", {"logical_time": 0.0}

    environment.reset = blocked_reset  # type: ignore[method-assign]
    pool = LocalRolloutPool({"worker": environment})
    caller = asyncio.create_task(pool.reset())
    await asyncio.to_thread(started.wait)
    caller.cancel("thread-cancellation")
    await asyncio.sleep(0)

    close_task = asyncio.create_task(pool.close())
    await asyncio.sleep(0)
    assert pool.state is LocalRolloutPoolState.CLOSING
    assert environment.closed == 0
    assert not caller.done()
    assert not close_task.done()

    release.set()
    with pytest.raises(asyncio.CancelledError, match="thread-cancellation"):
        await caller
    await close_task

    assert environment.reset_seeds == [42]
    assert environment.closed == 1
    assert pool.state is LocalRolloutPoolState.CLOSED
    assert pool.close_receipts["worker"].succeeded


@pytest.mark.asyncio
async def test_cancelled_step_drains_commit_and_requires_reset() -> None:
    environment = _Environment("worker")
    pool = LocalRolloutPool({"worker": environment})
    await pool.reset()
    started = asyncio.Event()
    release = asyncio.Event()

    async def blocked_step(action: object):  # type: ignore[no-untyped-def]
        started.set()
        await release.wait()
        environment.actions.append(action)
        return "committed", 1.0, False, False, {"logical_time": 1.0}

    environment.step = blocked_step  # type: ignore[method-assign]
    caller = asyncio.create_task(
        pool.step({"worker": "action"}, policy_version=0)
    )
    await started.wait()
    caller.cancel("step-cancellation")
    release.set()

    with pytest.raises(asyncio.CancelledError, match="step-cancellation"):
        await caller

    assert environment.actions == ["action"]
    with pytest.raises(RuntimeError, match="requires reset"):
        await pool.step({"worker": "second"}, policy_version=0)
    await pool.close()


@pytest.mark.asyncio
async def test_cancel_and_owned_failure_preserve_both_in_ordered_group() -> None:
    environment = _Environment("worker")
    started = asyncio.Event()
    release = asyncio.Event()

    async def failing_reset(*, seed: int | None = None):  # type: ignore[no-untyped-def]
        del seed
        started.set()
        await release.wait()
        raise ValueError("late worker failure")

    environment.reset = failing_reset  # type: ignore[method-assign]
    pool = LocalRolloutPool({"worker": environment})
    caller = asyncio.create_task(pool.reset())
    await started.wait()
    caller.cancel("first-cancellation")
    release.set()

    with pytest.raises(BaseExceptionGroup) as grouped:
        await caller

    cancellation, owned_failure = grouped.value.exceptions
    assert isinstance(cancellation, asyncio.CancelledError)
    assert cancellation.args == ("first-cancellation",)
    assert isinstance(owned_failure, LocalRolloutBatchError)
    assert owned_failure.phase == "reset"
    assert isinstance(owned_failure.errors["worker"], ValueError)
    assert str(owned_failure.errors["worker"]) == "late worker failure"
    assert pool.state is LocalRolloutPoolState.OPEN
    await pool.close()


@pytest.mark.asyncio
async def test_failed_reset_consumes_attempt_seed_and_recreates_factory_worker() -> None:
    control = _RecoveryController()
    control.fail_resets = 1
    factory = _RecoveryFactory("worker", control)
    pool = LocalRolloutPool({"worker": factory}, run_seed=1516)

    with pytest.raises(LocalRolloutBatchError):
        await pool.reset()
    failed_environment = factory.created[0]
    assert failed_environment.reset_seeds == [
        derive_episode_seed(1516, "worker", 0)
    ]

    recovered = await pool.reset()
    recovered_environment = factory.created[1]
    assert recovered_environment is not failed_environment
    assert failed_environment.closed == 1
    assert recovered[0].seed == derive_episode_seed(1516, "worker", 1)
    assert recovered[0].info["reset_attempt"] == 1
    assert recovered[0].episode_id == "local:worker:0"

    next_episode = await pool.reset()
    assert next_episode[0].seed == derive_episode_seed(1516, "worker", 2)
    assert next_episode[0].info["reset_attempt"] == 2
    assert next_episode[0].episode_id == "local:worker:1"
    await pool.close()


@pytest.mark.asyncio
async def test_partial_step_failure_recreates_all_workers_with_stable_ids() -> None:
    first_control = _RecoveryController()
    second_control = _RecoveryController()
    second_control.fail_steps = 1
    first_factory = _RecoveryFactory("first", first_control)
    second_factory = _RecoveryFactory("second", second_control)
    pool = LocalRolloutPool(
        {"worker-b": second_factory, "worker-a": first_factory}, run_seed=7
    )
    initial = await pool.reset()
    original_first = first_factory.created[0]
    original_second = second_factory.created[0]

    with pytest.raises(LocalRolloutBatchError):
        await pool.step(
            {"worker-a": 1, "worker-b": 1},
            policy_version=0,
        )
    assert original_first.actions == [1]
    assert original_second.actions == [1]

    recovered = await pool.reset()
    assert pool.worker_ids == ("worker-a", "worker-b")
    assert [result.worker_id for result in recovered] == ["worker-a", "worker-b"]
    assert {result.episode_id for result in recovered}.isdisjoint(
        result.episode_id for result in initial
    )
    assert first_factory.created[1] is not original_first
    assert second_factory.created[1] is not original_second
    assert original_first.closed == original_second.closed == 1
    await pool.close()


@pytest.mark.asyncio
async def test_direct_instance_dirty_runtime_is_typed_non_recreatable() -> None:
    environment = _Environment("direct")
    pool = LocalRolloutPool({"worker": environment})
    await pool.reset()

    async def fail_step(action: object):  # type: ignore[no-untyped-def]
        del action
        raise RuntimeError("dirty direct instance")

    environment.step = fail_step  # type: ignore[method-assign]
    with pytest.raises(LocalRolloutBatchError):
        await pool.step({"worker": 1}, policy_version=0)

    with pytest.raises(LocalRolloutRecoveryError) as recovery:
        await pool.reset()
    assert recovery.value.phase == "provider"
    assert set(recovery.value.errors) == {"worker"}
    assert "direct environment instance" in str(recovery.value.errors["worker"])
    assert environment.closed == 0
    await pool.close()
    assert environment.closed == 1


@pytest.mark.asyncio
async def test_recovery_rejects_reused_committed_episode_identity() -> None:
    created: list[_Environment] = []

    def factory() -> _Environment:
        environment = _Environment(f"worker-{len(created)}")

        async def constant_reset(*, seed: int | None = None):  # type: ignore[no-untyped-def]
            del seed
            return "observation", {
                "episode_id": "externally-reused-episode",
                "logical_time": 0.0,
            }

        environment.reset = constant_reset  # type: ignore[method-assign]
        created.append(environment)
        return environment

    pool = LocalRolloutPool({"worker": factory})
    await pool.reset()

    async def fail_step(action: object):  # type: ignore[no-untyped-def]
        del action
        raise RuntimeError("force recreation")

    created[0].step = fail_step  # type: ignore[method-assign]
    with pytest.raises(LocalRolloutBatchError):
        await pool.step({"worker": 1}, policy_version=0)
    with pytest.raises(LocalRolloutBatchError, match="reused committed episode_id"):
        await pool.reset()

    assert len(created) == 2
    assert created[0].closed == 1
    await pool.close()


@pytest.mark.asyncio
async def test_recovery_cleanup_failure_is_attributed_and_retryable() -> None:
    control = _RecoveryController()
    control.fail_steps = 1
    control.fail_closes = 1
    factory = _RecoveryFactory("worker", control)
    pool = LocalRolloutPool({"worker": factory}, run_seed=99)
    await pool.reset()
    old_environment = factory.created[0]

    with pytest.raises(LocalRolloutBatchError):
        await pool.step({"worker": 1}, policy_version=0)
    with pytest.raises(LocalRolloutRecoveryError) as recovery:
        await pool.reset()
    assert recovery.value.phase == "cleanup"
    assert set(recovery.value.errors) == {"worker"}
    assert str(recovery.value.errors["worker"]) == "worker close failed"

    result = await pool.reset()
    assert old_environment.closed == 2
    assert factory.created[1] is not old_environment
    assert result[0].info["reset_attempt"] == 2
    assert result[0].seed == derive_episode_seed(99, "worker", 2)
    await pool.close()


@pytest.mark.asyncio
async def test_replacement_factory_failure_is_attributed_without_reclosing_old() -> None:
    control = _RecoveryController()
    control.fail_steps = 1
    created: list[_RecoverableEnvironment] = []
    factory_calls = 0

    def flaky_factory() -> _RecoverableEnvironment:
        nonlocal factory_calls
        factory_calls += 1
        if factory_calls == 2:
            raise RuntimeError("replacement factory failed")
        environment = _RecoverableEnvironment(
            "worker", len(created), control
        )
        created.append(environment)
        return environment

    pool = LocalRolloutPool({"worker": flaky_factory}, run_seed=101)
    await pool.reset()
    old_environment = created[0]
    with pytest.raises(LocalRolloutBatchError):
        await pool.step({"worker": 1}, policy_version=0)

    with pytest.raises(LocalRolloutRecoveryError) as recovery:
        await pool.reset()
    assert recovery.value.phase == "replacement"
    assert str(recovery.value.errors["worker"]) == "replacement factory failed"
    assert old_environment.closed == 1

    result = await pool.reset()
    assert old_environment.closed == 1
    assert created[1] is not old_environment
    assert result[0].info["reset_attempt"] == 2
    await pool.close()


@pytest.mark.asyncio
async def test_recovery_rejects_same_worker_cached_retired_instance() -> None:
    control = _RecoveryController()
    control.fail_steps = 1
    old_environment = _RecoverableEnvironment("worker", 0, control)
    new_environment = _RecoverableEnvironment("worker", 1, control)
    factory_calls = 0

    def cached_factory() -> _RecoverableEnvironment:
        nonlocal factory_calls
        factory_calls += 1
        if factory_calls <= 2:
            return old_environment
        return new_environment

    pool = LocalRolloutPool({"worker": cached_factory}, run_seed=17)
    await pool.reset()
    with pytest.raises(LocalRolloutBatchError):
        await pool.step({"worker": 1}, policy_version=0)

    with pytest.raises(LocalRolloutRecoveryError) as recovery:
        await pool.reset()
    assert recovery.value.phase == "replacement"
    assert set(recovery.value.errors) == {"worker"}
    assert "retired by the dirty recovery batch" in str(
        recovery.value.errors["worker"]
    )
    assert old_environment.closed == 1

    result = await pool.reset()
    assert old_environment.closed == 1
    assert result[0].info["reset_attempt"] == 2
    assert result[0].seed == derive_episode_seed(17, "worker", 2)
    await pool.close()
    assert new_environment.closed == 1


@pytest.mark.asyncio
async def test_recovery_rejects_dirty_sibling_retired_instance_swap() -> None:
    first_control = _RecoveryController()
    second_control = _RecoveryController()
    second_control.fail_steps = 1
    first_old = _RecoverableEnvironment("first", 0, first_control)
    second_old = _RecoverableEnvironment("second", 0, second_control)
    first_new = _RecoverableEnvironment("first", 1, first_control)
    second_new = _RecoverableEnvironment("second", 1, second_control)
    first_calls = 0
    second_calls = 0

    def first_factory() -> _RecoverableEnvironment:
        nonlocal first_calls
        first_calls += 1
        return first_old if first_calls == 1 else (
            second_old if first_calls == 2 else first_new
        )

    def second_factory() -> _RecoverableEnvironment:
        nonlocal second_calls
        second_calls += 1
        return second_old if second_calls == 1 else (
            first_old if second_calls == 2 else second_new
        )

    pool = LocalRolloutPool(
        {"worker-a": first_factory, "worker-b": second_factory}, run_seed=23
    )
    await pool.reset()
    with pytest.raises(LocalRolloutBatchError):
        await pool.step({"worker-a": 1, "worker-b": 1}, policy_version=0)

    with pytest.raises(LocalRolloutRecoveryError) as recovery:
        await pool.reset()
    assert recovery.value.phase == "replacement"
    assert set(recovery.value.errors) == {"worker-a", "worker-b"}
    assert all(
        "retired by the dirty recovery batch" in str(error)
        for error in recovery.value.errors.values()
    )
    assert first_old.closed == second_old.closed == 1

    result = await pool.reset()
    assert first_old.closed == second_old.closed == 1
    assert [item.info["reset_attempt"] for item in result] == [2, 2]
    assert [item.seed for item in result] == [
        derive_episode_seed(23, "worker-a", 2),
        derive_episode_seed(23, "worker-b", 2),
    ]
    await pool.close()
    assert first_new.closed == second_new.closed == 1


@pytest.mark.asyncio
async def test_cancelled_factory_reset_is_recreated_before_next_attempt() -> None:
    control = _RecoveryController()
    factory = _RecoveryFactory("worker", control)
    pool = LocalRolloutPool({"worker": factory}, run_seed=3)
    environment = factory.created[0]
    started = asyncio.Event()
    release = asyncio.Event()

    async def blocked_reset(*, seed: int | None = None):  # type: ignore[no-untyped-def]
        environment.reset_seeds.append(seed)
        started.set()
        await release.wait()
        return "unobserved", {"logical_time": 0.0}

    environment.reset = blocked_reset  # type: ignore[method-assign]
    caller = asyncio.create_task(pool.reset())
    await started.wait()
    caller.cancel("cancelled-attempt-zero")
    release.set()
    with pytest.raises(asyncio.CancelledError):
        await caller

    result = await pool.reset()
    assert environment.closed == 1
    assert factory.created[1] is not environment
    assert result[0].info["reset_attempt"] == 1
    assert result[0].seed == derive_episode_seed(3, "worker", 1)
    await pool.close()


@pytest.mark.asyncio
async def test_fresh_recovery_matches_uninterrupted_attempt_suffix_without_checkpoint() -> None:
    reference_control = _RecoveryController()
    reference_factory = _RecoveryFactory("worker", reference_control)
    reference = LocalRolloutPool({"worker": reference_factory}, run_seed=55)
    await reference.reset()  # consume attempt zero without interruption
    reference_reset = await reference.reset()

    recovery_control = _RecoveryController()
    recovery_control.fail_resets = 1
    recovery_factory = _RecoveryFactory("worker", recovery_control)
    recovered = LocalRolloutPool({"worker": recovery_factory}, run_seed=55)
    with pytest.raises(LocalRolloutBatchError):
        await recovered.reset()  # failed attempt zero is never reused
    recovered_reset = await recovered.reset()

    assert recovered_reset[0].seed == reference_reset[0].seed
    assert recovered_reset[0].observation == reference_reset[0].observation
    # Attempt identity aligns the deterministic seed suffix. Episode identity
    # counts committed episodes only, so the failed recovery-side attempt does
    # not masquerade as a committed episode.
    assert recovered_reset[0].episode_id == "local:worker:0"
    assert reference_reset[0].episode_id == "local:worker:1"
    for action in (2, -1, 4):
        reference_step = await reference.step(
            {"worker": action}, policy_version=1
        )
        recovered_step = await recovered.step(
            {"worker": action}, policy_version=1
        )
        assert recovered_step[0].next_observation == (
            reference_step[0].next_observation
        )
        assert recovered_step[0].reward == reference_step[0].reward
        assert recovered_step[0].logical_time == reference_step[0].logical_time

    await reference.close()
    await recovered.close()
