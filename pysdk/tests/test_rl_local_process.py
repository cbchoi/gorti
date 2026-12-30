"""Persistent Windows-spawn local worker protocol tests."""

from __future__ import annotations

import asyncio
import multiprocessing
import os
import pickle
import sys
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace
from typing import cast

import pytest

from pyjevsim_bridge.rl import (
    LocalProcessWorkerError as PublicLocalProcessWorkerError,
)
from pyjevsim_bridge.rl import ProcessBackendOptions as PublicProcessBackendOptions
from pyjevsim_bridge.rl import ProcessCleanupReceipt as PublicProcessCleanupReceipt
from pyjevsim_bridge.rl.local import (
    LocalRolloutBatchError,
    LocalRolloutCloseError,
    LocalRolloutPool,
    LocalRolloutPoolState,
    derive_episode_seed,
)
from pyjevsim_bridge.rl.local_process import (
    LocalProcessWorkerError,
    ProcessBackendOptions,
    ProcessCleanupReceipt,
    ProcessWorkerSupervisor,
)
from pyjevsim_bridge.rl.local_wire import (
    WIRE_VERSION,
    LocalProcessWireError,
    decode_frame,
    encode_frame,
)

TEST_ROOT = Path(__file__).resolve().parent
if str(TEST_ROOT) not in sys.path:
    sys.path.insert(0, str(TEST_ROOT))

from rl_process_fixtures import (  # noqa: E402
    CountingEnvironment,
    async_loop_bound_environment_factory,
    close_failing_environment_factory,
    counting_environment_factory,
    envelope_boundary_result_factory,
    invalid_environment_factory,
    parallel_startup_signaling_factory,
    parallel_startup_waiting_factory,
    unserializable_result_factory,
)


def _request() -> dict[str, object]:
    return {
        "version": WIRE_VERSION,
        "kind": "request",
        "request_id": 1,
        "worker_id": "worker-0",
        "incarnation": 0,
        "operation": "reset",
        "payload": {"seed": 1},
    }


def test_wire_is_closed_versioned_and_size_bounded() -> None:
    request = _request()
    encoded = encode_frame(request, max_bytes=4096)
    assert decode_frame(encoded, max_bytes=4096) == request
    for mutation in ("missing", "extra", "version", "operation"):
        candidate = dict(request)
        if mutation == "missing":
            del candidate["worker_id"]
        elif mutation == "extra":
            candidate["forged"] = True
        elif mutation == "version":
            candidate["version"] = 999
        else:
            candidate["operation"] = "replace"
        with pytest.raises(LocalProcessWireError):
            encode_frame(candidate, max_bytes=4096)
    with pytest.raises(LocalProcessWireError, match="exceeds limit"):
        encode_frame(request, max_bytes=8)


def test_factory_preflight_failure_spawns_no_worker() -> None:
    before = {child.pid for child in multiprocessing.active_children()}
    local_state = 1

    with pytest.raises(LocalProcessWorkerError) as caught:
        ProcessWorkerSupervisor(
            {
                "worker-0": counting_environment_factory,
                "worker-1": lambda: local_state,
            }
        )

    assert caught.value.worker_id == "worker-1"
    assert caught.value.phase == "factory-preflight"
    assert {child.pid for child in multiprocessing.active_children()} == before


def test_noncallable_factory_preflight_spawns_no_worker() -> None:
    before = {child.pid for child in multiprocessing.active_children()}
    with pytest.raises(LocalProcessWorkerError) as caught:
        ProcessWorkerSupervisor(
            {
                "worker-0": counting_environment_factory,
                "worker-1": cast(Callable[[], object], 42),
            }
        )
    assert caught.value.worker_id == "worker-1"
    assert caught.value.phase == "factory-preflight"
    assert caught.value.remote_type == "TypeError"
    assert {child.pid for child in multiprocessing.active_children()} == before


def test_startup_materialization_failure_is_attributed_and_reaped() -> None:
    before = {child.pid for child in multiprocessing.active_children()}
    with pytest.raises(LocalProcessWorkerError) as caught:
        ProcessWorkerSupervisor(
            {
                "worker-0": counting_environment_factory,
                "worker-1": invalid_environment_factory,
            }
        )
    assert caught.value.worker_id == "worker-1"
    assert caught.value.phase == "factory-materialization"
    assert {child.pid for child in multiprocessing.active_children()} == before


def test_all_workers_start_before_any_ready_wait(monkeypatch: pytest.MonkeyPatch) -> None:
    marker = TEST_ROOT / f".parallel-startup-{os.getpid()}.tmp"
    marker.unlink(missing_ok=True)
    monkeypatch.setenv("PYJEVSIM_PARALLEL_STARTUP_MARKER", str(marker))

    supervisor = ProcessWorkerSupervisor(
        {
            "worker-0": parallel_startup_waiting_factory,
            "worker-1": parallel_startup_signaling_factory,
        },
        options=ProcessBackendOptions(startup_timeout=6.0),
    )
    try:
        assert marker.read_text(encoding="utf-8") == "ready"
        assert len(set(supervisor.pids.values())) == 2
    finally:
        asyncio.run(supervisor.close())
        marker.unlink(missing_ok=True)


def test_startup_identity_is_exact_and_hello_ready_must_match() -> None:
    class FakeProcess:
        pid = 123
        exitcode = None

    class FakeConnection:
        def __init__(self, frames: list[dict[str, object]]) -> None:
            self.frames = frames

        def poll(self, timeout: float) -> bool:
            del timeout
            return True

        def recv_bytes(self, maxlength: int) -> bytes:
            return encode_frame(self.frames.pop(0), max_bytes=maxlength)

    supervisor = ProcessWorkerSupervisor.__new__(ProcessWorkerSupervisor)
    supervisor.options = ProcessBackendOptions()
    hello: dict[str, object] = {
        "version": WIRE_VERSION,
        "kind": "hello",
        "worker_id": "worker-0",
        "incarnation": 0,
        "pid": 123,
    }
    for field, value in (
        ("worker_id", "worker-spoof"),
        ("incarnation", 1),
        ("pid", 124),
    ):
        forged = dict(hello)
        forged[field] = value
        with pytest.raises(LocalProcessWorkerError) as caught:
            supervisor._receive_startup(  # noqa: SLF001 - protocol fault injection
                "worker-0", 0, FakeProcess(), FakeConnection([forged]), "hello"
            )
        assert caught.value.phase == "startup"

    class ChangingPidProcess:
        exitcode = None

        def __init__(self) -> None:
            self.reads = 0

        @property
        def pid(self) -> int:
            self.reads += 1
            return 123 if self.reads == 1 else 124

    ready = {
        "version": WIRE_VERSION,
        "kind": "ready",
        "worker_id": "worker-0",
        "incarnation": 0,
        "pid": 124,
        "status": "ready",
        "error": None,
    }
    with pytest.raises(LocalProcessWorkerError, match="HELLO/READY identity mismatch"):
        supervisor._start_worker(  # noqa: SLF001 - protocol fault injection
            "worker-0",
            0,
            ChangingPidProcess(),
            FakeConnection([hello, ready]),
        )


def test_cleanup_escalates_unresponsive_worker_and_releases_ownership() -> None:
    calls: list[object] = []

    class UnresponsiveProcess:
        exitcode: int | None = None
        alive = True

        def is_alive(self) -> bool:
            calls.append("is_alive")
            return self.alive

        def terminate(self) -> None:
            calls.append("terminate")

        def join(self, timeout: float) -> None:
            calls.append(("join", timeout))

        def kill(self) -> None:
            calls.append("kill")
            self.alive = False
            self.exitcode = 137

    class RecordingConnection:
        closed = False
        close_count = 0

        def close(self) -> None:
            calls.append("connection.close")
            self.closed = True
            self.close_count += 1

    process = UnresponsiveProcess()
    connection = RecordingConnection()
    worker = SimpleNamespace(
        worker_id="worker-0",
        incarnation=0,
        process=process,
        connection=connection,
        pid=321,
        closed=False,
    )
    supervisor = ProcessWorkerSupervisor.__new__(ProcessWorkerSupervisor)
    supervisor.options = ProcessBackendOptions(shutdown_timeout=0.25)
    supervisor._workers = {"worker-0": worker}  # noqa: SLF001 - cleanup fault injection
    supervisor._cleanup_receipts = {}  # noqa: SLF001 - cleanup fault injection
    supervisor._cleanup_history = []  # noqa: SLF001 - cleanup fault injection

    supervisor._cleanup_sync()  # noqa: SLF001 - cleanup fault injection

    assert calls == [
        "is_alive",
        "terminate",
        ("join", 0.25),
        "is_alive",
        "kill",
        ("join", 0.25),
        "is_alive",
        "connection.close",
        "is_alive",
    ]
    receipt = supervisor.cleanup_receipts["worker-0"]
    assert receipt.action == "killed"
    assert receipt.incarnation == 0
    assert receipt.exitcode == 137
    assert receipt.error is None
    assert connection.closed
    assert connection.close_count == 1
    assert worker.closed

    supervisor._cleanup_sync()  # noqa: SLF001 - prove ownership was released
    assert connection.close_count == 1
    assert supervisor.cleanup_receipts["worker-0"] == receipt


@pytest.mark.asyncio
async def test_persistent_spawn_reset_step_and_close() -> None:
    supervisor = ProcessWorkerSupervisor(
        {"worker-0": counting_environment_factory},
        options=ProcessBackendOptions(operation_timeout=5.0),
    )
    pid = supervisor.pids["worker-0"]
    try:
        reset = cast(tuple[object, object], await supervisor.reset("worker-0", seed=7))
        first = cast(tuple[object, ...], await supervisor.step("worker-0", "a"))
        second = cast(tuple[object, ...], await supervisor.step("worker-0", "b"))
        assert pid != os.getpid()
        assert supervisor.pids["worker-0"] == pid
        assert cast(dict[str, object], reset[0])["pid"] == pid
        assert cast(dict[str, object], first[0])["steps"] == 1
        assert cast(dict[str, object], second[0])["steps"] == 2
        assert supervisor.incarnations == {"worker-0": 0}
        await supervisor.close()
        receipt = supervisor.cleanup_receipts["worker-0"]
        assert receipt.action == "closed"
        assert receipt.exitcode == 0
    finally:
        await supervisor.close()


@pytest.mark.asyncio
async def test_action_preflight_rejects_before_worker_mutation() -> None:
    supervisor = ProcessWorkerSupervisor(
        {"worker-0": counting_environment_factory},
        options=ProcessBackendOptions(operation_timeout=5.0, max_frame_bytes=1024),
    )
    try:
        await supervisor.reset("worker-0")
        with pytest.raises(LocalProcessWorkerError) as caught:
            await supervisor.step("worker-0", lambda: None)
        assert caught.value.phase == "action-preflight"
        with pytest.raises(LocalProcessWorkerError) as caught:
            await supervisor.step("worker-0", b"x" * 2048)
        assert caught.value.phase == "action-preflight"
        result = cast(tuple[object, ...], await supervisor.step("worker-0", "valid"))
        assert cast(dict[str, object], result[0])["steps"] == 1
    finally:
        await supervisor.close()


@pytest.mark.asyncio
async def test_result_serialization_failure_is_typed() -> None:
    supervisor = ProcessWorkerSupervisor(
        {"worker-0": unserializable_result_factory},
        options=ProcessBackendOptions(operation_timeout=5.0),
    )
    try:
        await supervisor.reset("worker-0")
        with pytest.raises(LocalProcessWorkerError) as caught:
            await supervisor.step("worker-0", "action")
        assert caught.value.phase == "result-serialization"
        assert caught.value.pid == supervisor.pids["worker-0"]
        assert caught.value.remote_type == "AttributeError"
    finally:
        await supervisor.close()


@pytest.mark.asyncio
async def test_result_envelope_size_failure_is_typed() -> None:
    raw_payload = pickle.dumps(b"x" * 900, protocol=pickle.HIGHEST_PROTOCOL)
    assert len(raw_payload) < 1024
    supervisor = ProcessWorkerSupervisor(
        {"worker-0": envelope_boundary_result_factory},
        options=ProcessBackendOptions(operation_timeout=5.0, max_frame_bytes=1024),
    )
    try:
        await supervisor.reset("worker-0")
        with pytest.raises(LocalProcessWorkerError) as caught:
            await supervisor.step("worker-0", "action")
        assert caught.value.phase == "result-serialization"
        assert caught.value.pid == supervisor.pids["worker-0"]
        assert caught.value.remote_type == "LocalProcessWireError"
    finally:
        await supervisor.close()


@pytest.mark.asyncio
async def test_crash_is_worker_attributed_and_sibling_survives() -> None:
    supervisor = ProcessWorkerSupervisor(
        {
            "worker-0": counting_environment_factory,
            "worker-1": counting_environment_factory,
        },
        options=ProcessBackendOptions(operation_timeout=5.0),
    )
    sibling_pid = supervisor.pids["worker-1"]
    try:
        await asyncio.gather(supervisor.reset("worker-0"), supervisor.reset("worker-1"))
        with pytest.raises(LocalProcessWorkerError) as caught:
            await supervisor.step("worker-0", "crash")
        assert caught.value.worker_id == "worker-0"
        assert caught.value.phase == "step"
        assert caught.value.exitcode == 23
        assert supervisor.is_alive("worker-1")
        assert supervisor.pids["worker-1"] == sibling_pid
        sibling = cast(tuple[object, ...], await supervisor.step("worker-1", "ok"))
        assert cast(dict[str, object], sibling[0])["steps"] == 1
    finally:
        await supervisor.close()


def test_pickle_fixture_is_import_resolvable_for_spawn() -> None:
    payload = pickle.dumps(counting_environment_factory, protocol=pickle.HIGHEST_PROTOCOL)
    assert pickle.loads(payload) is counting_environment_factory  # noqa: S301


def test_process_pool_requires_factories_before_spawn() -> None:
    before = {child.pid for child in multiprocessing.active_children()}
    with pytest.raises(TypeError, match="zero-argument environment factory"):
        LocalRolloutPool(
            {"worker-0": CountingEnvironment()},
            backend="process",
        )
    assert {child.pid for child in multiprocessing.active_children()} == before


def test_process_backend_types_are_public() -> None:
    assert PublicProcessBackendOptions is ProcessBackendOptions
    assert PublicLocalProcessWorkerError is LocalProcessWorkerError
    assert PublicProcessCleanupReceipt is ProcessCleanupReceipt


@pytest.mark.asyncio
async def test_explicit_thread_backend_preserves_direct_instance_behavior() -> None:
    environment = CountingEnvironment()
    pool = LocalRolloutPool({"worker-0": environment}, backend="thread", run_seed=3)
    reset = await pool.reset()
    step = await pool.step({"worker-0": "ok"}, policy_version=0)
    assert cast(dict[str, object], reset[0].observation)["pid"] == os.getpid()
    assert step[0].step_id == 1
    await pool.close()


@pytest.mark.asyncio
async def test_process_pool_action_preflight_has_zero_worker_calls() -> None:
    pool = LocalRolloutPool(
        {
            "worker-0": counting_environment_factory,
            "worker-1": counting_environment_factory,
        },
        backend="process",
        process_options=ProcessBackendOptions(operation_timeout=5.0),
    )
    try:
        await pool.reset()
        with pytest.raises(LocalRolloutBatchError) as caught:
            await pool.step(
                {"worker-0": "would-mutate", "worker-1": lambda: None},
                policy_version=0,
            )
        assert caught.value.phase == "action-preflight"
        assert isinstance(caught.value.errors["worker-1"], LocalProcessWorkerError)
        step = await pool.step({"worker-0": "ok", "worker-1": "ok"}, policy_version=0)
        assert all(
            cast(dict[str, object], record.next_observation)["steps"] == 1 for record in step
        )
        assert pool.process_incarnations == {"worker-0": 0, "worker-1": 0}
    finally:
        await pool.close()


@pytest.mark.asyncio
async def test_process_pool_crash_replaces_only_failed_pid_and_refreshes_sibling() -> None:
    pool = LocalRolloutPool(
        {
            "worker-a": counting_environment_factory,
            "worker-b": counting_environment_factory,
        },
        backend="process",
        run_seed=1516,
        process_options=ProcessBackendOptions(operation_timeout=5.0),
    )
    try:
        initial = await pool.reset()
        initial_pids = dict(pool.process_pids)
        with pytest.raises(LocalRolloutBatchError) as caught:
            await pool.step({"worker-a": "crash", "worker-b": "ok"}, policy_version=0)
        crash = caught.value.errors["worker-a"]
        assert isinstance(crash, LocalProcessWorkerError)
        assert crash.exitcode == 23

        recovered = await pool.reset()
        recovered_pids = dict(pool.process_pids)
        assert recovered_pids["worker-a"] != initial_pids["worker-a"]
        assert recovered_pids["worker-b"] == initial_pids["worker-b"]
        assert pool.process_incarnations == {"worker-a": 1, "worker-b": 1}
        assert [result.info["reset_attempt"] for result in recovered] == [1, 1]
        assert [result.seed for result in recovered] == [
            derive_episode_seed(1516, "worker-a", 1),
            derive_episode_seed(1516, "worker-b", 1),
        ]
        assert {result.episode_id for result in recovered}.isdisjoint(
            result.episode_id for result in initial
        )
        observations = {
            result.worker_id: cast(dict[str, object], result.observation) for result in recovered
        }
        assert observations["worker-a"]["factory_instance"] == 1
        assert observations["worker-b"]["factory_instance"] == 2
        retired = pool.process_cleanup_history
        assert len(retired) == 1
        assert retired[0].worker_id == "worker-a"
        assert retired[0].incarnation == 0
        assert retired[0].pid == initial_pids["worker-a"]
        assert retired[0].action == "already-exited"
        assert retired[0].exitcode == 23
        assert retired[0].error is None
        assert pool.process_cleanup_receipts["worker-a"] == retired[0]

        await pool.close()
        closed_history = pool.process_cleanup_history
        assert closed_history[:1] == retired
        assert len(closed_history) == 3
        assert len(
            {(item.worker_id, item.incarnation, item.pid) for item in closed_history}
        ) == len(closed_history)
        await pool.close()
        assert pool.process_cleanup_history == closed_history
    finally:
        await pool.close()


@pytest.mark.asyncio
async def test_process_pool_cancel_drains_then_recovers_fresh_incarnation() -> None:
    pool = LocalRolloutPool(
        {"worker-0": counting_environment_factory},
        backend="process",
        run_seed=9,
        process_options=ProcessBackendOptions(operation_timeout=5.0),
    )
    try:
        await pool.reset()
        pid = pool.process_pids["worker-0"]
        caller = asyncio.create_task(pool.step({"worker-0": "delay"}, policy_version=0))
        await asyncio.sleep(0.05)
        caller.cancel("process-step-cancel")
        with pytest.raises(asyncio.CancelledError) as cancelled:
            await caller
        assert cancelled.value.args == ("process-step-cancel",)

        recovered = await pool.reset()
        assert pool.process_pids["worker-0"] == pid
        assert pool.process_incarnations["worker-0"] == 1
        assert recovered[0].info["reset_attempt"] == 1
        assert recovered[0].seed == derive_episode_seed(9, "worker-0", 1)
        assert cast(dict[str, object], recovered[0].observation)["factory_instance"] == 2
    finally:
        await pool.close()


@pytest.mark.asyncio
async def test_process_pool_timeout_taints_channel_and_forces_new_pid() -> None:
    pool = LocalRolloutPool(
        {"worker-0": counting_environment_factory},
        backend="process",
        run_seed=11,
        process_options=ProcessBackendOptions(operation_timeout=0.1, shutdown_timeout=0.5),
    )
    try:
        await pool.reset()
        old_pid = pool.process_pids["worker-0"]
        with pytest.raises(LocalRolloutBatchError) as caught:
            await pool.step({"worker-0": "hang"}, policy_version=0)
        timeout = caught.value.errors["worker-0"]
        assert isinstance(timeout, LocalProcessWorkerError)
        assert timeout.phase == "step"

        recovered = await pool.reset()
        first_new_pid = pool.process_pids["worker-0"]
        assert first_new_pid != old_pid
        assert pool.process_incarnations["worker-0"] == 1
        assert recovered[0].info["reset_attempt"] == 1
        assert recovered[0].seed == derive_episode_seed(11, "worker-0", 1)
        first_history = pool.process_cleanup_history
        assert len(first_history) == 1
        assert first_history[0].worker_id == "worker-0"
        assert first_history[0].incarnation == 0
        assert first_history[0].pid == old_pid
        assert first_history[0].action in {"terminated", "killed"}
        assert first_history[0].exitcode is not None
        assert first_history[0].error is None

        with pytest.raises(LocalRolloutBatchError):
            await pool.step({"worker-0": "hang"}, policy_version=0)
        recovered_again = await pool.reset()
        assert pool.process_pids["worker-0"] != first_new_pid
        assert pool.process_incarnations["worker-0"] == 2
        assert recovered_again[0].info["reset_attempt"] == 2
        assert recovered_again[0].seed == derive_episode_seed(11, "worker-0", 2)
        second_history = pool.process_cleanup_history
        assert second_history[:1] == first_history
        assert len(second_history) == 2
        assert len({(item.worker_id, item.incarnation, item.pid) for item in second_history}) == 2

        await pool.close()
        closed_history = pool.process_cleanup_history
        assert closed_history[:2] == second_history
        assert len(closed_history) == 3
        await pool.close()
        assert pool.process_cleanup_history == closed_history
    finally:
        await pool.close()


@pytest.mark.asyncio
async def test_process_worker_reuses_one_event_loop_across_async_rpcs() -> None:
    pool = LocalRolloutPool(
        {"worker-0": async_loop_bound_environment_factory},
        backend="process",
        process_options=ProcessBackendOptions(operation_timeout=5.0),
    )
    await pool.reset()
    step = await pool.step({"worker-0": "ok"}, policy_version=0)
    assert step[0].next_observation == "ok"
    await pool.close()


@pytest.mark.asyncio
async def test_process_pool_close_failure_retries_without_orphan() -> None:
    before = {child.pid for child in multiprocessing.active_children()}
    pool = LocalRolloutPool(
        {"worker-0": close_failing_environment_factory},
        backend="process",
        process_options=ProcessBackendOptions(operation_timeout=5.0),
    )
    pid = pool.process_pids["worker-0"]
    with pytest.raises(LocalRolloutCloseError) as first:
        await pool.close()
    assert pool.state is LocalRolloutPoolState.CLOSE_FAILED
    assert not first.value.receipts["worker-0"].succeeded
    assert isinstance(first.value.errors["worker-0"], LocalProcessWorkerError)
    process_receipt = pool.process_cleanup_receipts["worker-0"]
    assert process_receipt.pid == pid

    await pool.close()
    assert pool.state is LocalRolloutPoolState.CLOSED
    assert pool.close_receipts["worker-0"].attempt == 2
    assert pool.close_receipts["worker-0"].succeeded
    assert {child.pid for child in multiprocessing.active_children()} == before
