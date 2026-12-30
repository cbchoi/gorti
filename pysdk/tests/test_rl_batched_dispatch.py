"""Essential dispatch invariants; synthetic environments, never research models."""

from __future__ import annotations

import asyncio
import multiprocessing
import pickle
import sys
import threading
from collections.abc import Mapping
from pathlib import Path
from types import SimpleNamespace
from typing import Literal, cast

import pytest

from pyjevsim_bridge.rl import local_process
from pyjevsim_bridge.rl.local import (
    LocalRolloutBatchError,
    LocalRolloutPool,
    LocalRolloutPoolState,
    derive_episode_seed,
)
from pyjevsim_bridge.rl.local_process import (
    LocalProcessWorkerError,
    ProcessBackendOptions,
    ProcessWorkerSupervisor,
)
from pyjevsim_bridge.rl.local_wire import WIRE_VERSION, decode_frame, encode_frame

TEST_ROOT = Path(__file__).resolve().parent
if str(TEST_ROOT) not in sys.path:
    sys.path.insert(0, str(TEST_ROOT))

from rl_process_fixtures import (  # noqa: E402
    async_loop_bound_environment_factory,
    counting_environment_factory,
    unserializable_result_factory,
)


class _SyntheticProcess:
    """No process is created by transport-level deadline/identity cases."""

    def __init__(self, pid: int) -> None:
        self.pid = pid
        self.exitcode: int | None = None
        self.alive = True

    def is_alive(self) -> bool:
        return self.alive

    def join(self, timeout: float) -> None:
        del timeout


class _SyntheticConnection:
    def __init__(
        self, worker_id: str, pid: int, clock: SimpleNamespace, events: list[tuple[str, str]]
    ) -> None:
        self.worker_id = worker_id
        self.pid = pid
        self.clock = clock
        self.events = events
        self.request: dict[str, object] | None = None
        self.overrides: dict[str, object] = {}
        self.send_duration = 0.0
        self.send_error: BaseException | None = None
        self.reply_kind = "reply"

    def send_bytes(self, encoded: bytes) -> None:
        self.events.append(("send", self.worker_id))
        self.request = decode_frame(encoded, max_bytes=65536)
        self.clock.now += self.send_duration
        if self.send_error is not None:
            raise self.send_error

    def recv_bytes(self, maxlength: int) -> bytes:
        self.events.append(("receive", self.worker_id))
        assert self.request is not None
        if self.reply_kind == "hello":
            frame: dict[str, object] = {
                "version": WIRE_VERSION,
                "kind": "hello",
                "worker_id": self.worker_id,
                "incarnation": self.request["incarnation"],
                "pid": self.pid,
            }
        else:
            frame = {
                "version": WIRE_VERSION,
                "kind": "reply",
                "request_id": self.request["request_id"],
                "worker_id": self.worker_id,
                "incarnation": self.request["incarnation"],
                "pid": self.pid,
                "status": "ok",
                "payload": pickle.dumps((self.worker_id, "raw")),
                "error": None,
            }
        frame.update(self.overrides)
        return encode_frame(frame, max_bytes=maxlength)


def _synthetic_supervisor(
    monkeypatch: pytest.MonkeyPatch, worker_ids: tuple[str, ...] = ("worker-a", "worker-b")
) -> tuple[ProcessWorkerSupervisor, SimpleNamespace, list[tuple[str, str]]]:
    supervisor = ProcessWorkerSupervisor.__new__(ProcessWorkerSupervisor)
    supervisor.options = ProcessBackendOptions(
        dispatch_mode="batched", operation_timeout=1.0, max_frame_bytes=65536
    )
    clock = SimpleNamespace(now=10.0)
    events: list[tuple[str, str]] = []
    workers = {}
    for index, worker_id in enumerate(reversed(worker_ids)):
        pid = 1000 + index
        workers[worker_id] = SimpleNamespace(
            worker_id=worker_id,
            incarnation=3,
            process=_SyntheticProcess(pid),
            connection=_SyntheticConnection(worker_id, pid, clock, events),
            pid=pid,
            request_id=7,
            closed=False,
            tainted=False,
            lock=threading.Lock(),
        )
    supervisor._workers = workers  # noqa: SLF001 - isolated in-memory protocol fixture
    # Replace this module's clock reference, not the shared time module used by asyncio.
    monkeypatch.setattr(local_process, "time", SimpleNamespace(monotonic=lambda: clock.now))
    return supervisor, clock, events


def test_dispatch_mode_is_explicit_validated_and_individual_by_default() -> None:
    assert ProcessBackendOptions().dispatch_mode == "individual"
    for mode in ("individual", "batched"):
        assert ProcessBackendOptions(dispatch_mode=mode).dispatch_mode == mode
    for invalid in ("", "parallel", None, True):
        with pytest.raises(ValueError, match="dispatch_mode"):
            ProcessBackendOptions(dispatch_mode=invalid)


@pytest.mark.asyncio
async def test_serial_individual_and_batched_have_exact_adaptive_transition_parity() -> None:
    """Choose each next action from the preceding returned observation."""
    observations: list[list[object]] = []
    for mode in ("serial", "individual", "batched"):
        pool = LocalRolloutPool(
            {
                "worker-z": async_loop_bound_environment_factory,
                "worker-a": async_loop_bound_environment_factory,
            },
            backend="serial" if mode == "serial" else "process",
            process_options=(
                None
                if mode == "serial"
                else ProcessBackendOptions(dispatch_mode=mode, operation_timeout=5.0)
            ),
            run_id="dispatch-parity",
            generation=3,
            run_seed=719,
        )
        try:
            reset = await pool.reset()
            assert [item.worker_id for item in reset] == ["worker-a", "worker-z"]
            run: list[object] = [[item.to_dict() for item in reset]]
            actions = {
                item.worker_id: {"choice": item.seed % 7, "history": []} for item in reset
            }
            for policy_version in (0, 0, 1):
                records = await pool.step(actions, policy_version=policy_version)
                assert [item.worker_id for item in records] == ["worker-a", "worker-z"]
                run.append([item.to_dict() for item in records])
                actions = {}
                for item in records:
                    previous = cast(Mapping[str, object], item.next_observation)
                    actions[item.worker_id] = {
                        "choice": (cast(int, previous["choice"]) + item.step_id) % 7,
                        "history": [*cast(tuple[int, ...], previous["history"]), item.step_id],
                    }
            observations.append(run)
        finally:
            await pool.close()
        assert pool.state is LocalRolloutPoolState.CLOSED
        if mode != "serial":
            assert all(item.succeeded for item in pool.close_receipts.values())
            assert all(item.exitcode == 0 for item in pool.process_cleanup_history)
    assert observations[0] == observations[1] == observations[2]


@pytest.mark.asyncio
async def test_batch_sends_all_then_drains_ready_peers_in_canonical_result_order(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    supervisor, _, events = _synthetic_supervisor(monkeypatch)
    first_wait = True

    def ready(connections: list[_SyntheticConnection], timeout: float):
        nonlocal first_wait
        assert timeout > 0
        if first_wait:
            assert events == [("send", "worker-a"), ("send", "worker-b")]
            first_wait = False
            return [connections[-1]]
        return connections

    monkeypatch.setattr(local_process, "connection_wait", ready)
    results = await supervisor.reset_batch({"worker-b": 2, "worker-a": 1})
    assert results == [("worker-a", "raw"), ("worker-b", "raw")]
    assert events == [
        ("send", "worker-a"),
        ("send", "worker-b"),
        ("receive", "worker-b"),
        ("receive", "worker-a"),
    ]
    assert all(worker.request_id == 8 for worker in supervisor._workers.values())  # noqa: SLF001


@pytest.mark.asyncio
async def test_batch_deadlines_start_at_each_send_and_do_not_accumulate_peer_timeouts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    supervisor, clock, events = _synthetic_supervisor(
        monkeypatch, ("worker-a", "worker-b", "worker-c")
    )
    for worker in supervisor._workers.values():  # noqa: SLF001
        worker.connection.send_duration = 0.1
    waits: list[float] = []

    def ready(connections: list[_SyntheticConnection], timeout: float):
        waits.append(timeout)
        if len(waits) == 1:
            assert events == [("send", worker) for worker in supervisor.worker_ids]
            clock.now += 0.05
            return [connection for connection in connections if connection.worker_id == "worker-c"]
        clock.now += timeout
        return []

    monkeypatch.setattr(local_process, "connection_wait", ready)
    results = await supervisor.reset_batch(dict.fromkeys(supervisor.worker_ids, 17))
    assert all(isinstance(value, LocalProcessWorkerError) for value in results[:2])
    assert [cast(LocalProcessWorkerError, value).worker_id for value in results[:2]] == [
        "worker-a",
        "worker-b",
    ]
    assert all("timed out" in str(value) for value in results[:2])
    assert results[2] == ("worker-c", "raw")
    assert events[-1] == ("receive", "worker-c")
    assert waits == pytest.approx([0.7, 0.65, 0.1])
    assert clock.now == pytest.approx(11.1)


@pytest.mark.asyncio
@pytest.mark.parametrize("field", ["kind", "request_id", "worker_id", "incarnation", "pid"])
async def test_batch_rejects_wrong_reply_identity_and_retains_healthy_peer(
    monkeypatch: pytest.MonkeyPatch, field: str
) -> None:
    supervisor, _, _ = _synthetic_supervisor(monkeypatch)
    bad_worker = supervisor._workers["worker-a"]  # noqa: SLF001 - wire identity injection
    if field == "kind":
        # A valid HELLO has no request_id: reject its kind before field indexing.
        bad_worker.connection.reply_kind = "hello"
    else:
        bad_worker.connection.overrides[field] = {
            "request_id": 7,
            "worker_id": "worker-forged",
            "incarnation": 2,
            "pid": 9999,
        }[field]
    monkeypatch.setattr(local_process, "connection_wait", lambda connections, timeout: connections)
    results = await supervisor.reset_batch({"worker-b": None, "worker-a": None})
    problem = results[0]
    assert isinstance(problem, LocalProcessWorkerError)
    assert problem.worker_id == "worker-a"
    assert problem.phase == "protocol"
    assert problem.pid == bad_worker.pid
    assert problem.request_id == 8
    assert bad_worker.tainted
    assert results[1] == ("worker-b", "raw")
    assert not supervisor._workers["worker-b"].tainted  # noqa: SLF001


@pytest.mark.asyncio
@pytest.mark.parametrize("state", ["closed", "tainted", "dead"])
async def test_batch_cohort_admission_failure_sends_nothing_and_consumes_no_request_ids(
    monkeypatch: pytest.MonkeyPatch, state: str
) -> None:
    supervisor, _, events = _synthetic_supervisor(monkeypatch)
    bad_worker = supervisor._workers["worker-b"]  # noqa: SLF001 - cohort admission fault
    if state == "dead":
        bad_worker.process.alive = False
        bad_worker.process.exitcode = 23
    else:
        setattr(bad_worker, state, True)
    results = await supervisor.reset_batch({"worker-a": 1, "worker-b": 2})
    assert all(isinstance(item, LocalProcessWorkerError) for item in results)
    assert events == []
    assert all(worker.request_id == 7 for worker in supervisor._workers.values())  # noqa: SLF001


@pytest.mark.asyncio
async def test_batch_argument_and_complete_envelope_preflight_is_atomic(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    supervisor, _, events = _synthetic_supervisor(monkeypatch)
    for seeds in ({"worker-a": 1}, {"worker-a": 1, "worker-b": 2, "extra": 3}):
        with pytest.raises(ValueError, match="exactly every worker"):
            await supervisor.reset_batch(seeds)
    with pytest.raises(ValueError, match="seeds"):
        await supervisor.reset_batch({"worker-a": 1, "worker-b": True})
    with pytest.raises(TypeError, match="bytes"):
        await supervisor.step_batch_preflighted({"worker-a": b"ok", "worker-b": "not-bytes"})
    supervisor.options = ProcessBackendOptions(dispatch_mode="batched", max_frame_bytes=1024)
    results = await supervisor.step_batch_preflighted(
        {"worker-a": pickle.dumps("ok"), "worker-b": pickle.dumps(b"x" * 900)}
    )
    assert all(isinstance(item, LocalProcessWorkerError) for item in results)
    assert cast(LocalProcessWorkerError, results[1]).phase == "action-preflight"
    assert events == []
    assert all(worker.request_id == 7 for worker in supervisor._workers.values())  # noqa: SLF001


@pytest.mark.asyncio
async def test_large_request_fallback_neither_sends_nor_consumes_ids_before_individual_rpc(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    supervisor, _, events = _synthetic_supervisor(monkeypatch)
    calls: list[tuple[str, str, str]] = []

    def individual(
        worker_id: str, operation: str, payload: Mapping[str, object], preflight_phase: str
    ) -> object:
        assert events == []
        worker = supervisor._workers[worker_id]  # noqa: SLF001 - fallback request ownership
        assert worker.request_id == 7
        worker.request_id += 1
        calls.append((worker_id, operation, preflight_phase))
        return worker_id, len(cast(bytes, payload["action"]))

    monkeypatch.setattr(supervisor, "_rpc", individual)
    results = await supervisor.step_batch_preflighted(
        {"worker-a": b"x" * 32768, "worker-b": b"y"}
    )
    assert results == [("worker-a", 32768), ("worker-b", 1)]
    assert sorted(calls) == [
        ("worker-a", "step", "action-preflight"),
        ("worker-b", "step", "action-preflight"),
    ]
    assert all(worker.request_id == 8 for worker in supervisor._workers.values())  # noqa: SLF001


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["individual", "batched"])
async def test_all_action_preflight_rejects_without_advancing_any_peer(
    mode: Literal["individual", "batched"],
) -> None:
    pool = LocalRolloutPool(
        {"worker-b": counting_environment_factory, "worker-a": counting_environment_factory},
        backend="process",
        process_options=ProcessBackendOptions(
            dispatch_mode=mode, operation_timeout=5.0, max_frame_bytes=1024
        ),
    )
    try:
        await pool.reset()
        # The last value fits as an action pickle, but not as a complete request.
        envelope_boundary = b"x" * 900
        assert len(pickle.dumps(envelope_boundary, protocol=pickle.HIGHEST_PROTOCOL)) < 1024
        for invalid in (lambda: None, b"x" * 2048, envelope_boundary):
            with pytest.raises(LocalRolloutBatchError) as caught:
                await pool.step(
                    {"worker-a": "must-not-advance", "worker-b": invalid}, policy_version=0
                )
            assert caught.value.phase == "action-preflight"
            assert set(caught.value.errors) == {"worker-b"}
            assert isinstance(caught.value.errors["worker-b"], LocalProcessWorkerError)
            assert not caught.value.returned_results
        records = await pool.step({"worker-a": "ok", "worker-b": "ok"}, policy_version=0)
        assert [item.step_id for item in records] == [1, 1]
        assert [cast(Mapping[str, object], item.next_observation)["steps"] for item in records] == [
            1,
            1,
        ]
        assert pool.process_incarnations == {"worker-a": 0, "worker-b": 0}
    finally:
        await pool.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", ["crash", "hang", "unserializable-result"])
async def test_batched_peer_failure_preserves_raw_diagnostics_without_partial_commit(
    failure: str,
) -> None:
    pool = LocalRolloutPool(
        {
            "worker-a": (
                unserializable_result_factory
                if failure == "unserializable-result"
                else counting_environment_factory
            ),
            "worker-b": counting_environment_factory,
        },
        backend="process",
        run_seed=827,
        process_options=ProcessBackendOptions(
            dispatch_mode="batched",
            operation_timeout=0.3 if failure == "hang" else 5.0,
            shutdown_timeout=0.5,
        ),
    )
    initial_pids = dict(pool.process_pids)
    try:
        initial = await pool.reset()
        with pytest.raises(LocalRolloutBatchError) as caught:
            await pool.step({"worker-a": failure, "worker-b": "healthy"}, policy_version=4)
        assert caught.value.phase == "step"
        assert set(caught.value.errors) == {"worker-a"}
        problem = caught.value.errors["worker-a"]
        assert isinstance(problem, LocalProcessWorkerError)
        assert problem.worker_id == "worker-a"
        assert problem.pid == initial_pids["worker-a"]
        assert problem.request_id == 2
        if failure == "crash":
            assert problem.exitcode == 23
        elif failure == "hang":
            assert "timed out" in str(problem)
        else:
            assert problem.phase == "result-serialization"
            assert problem.remote_type == "AttributeError"
            assert problem.remote_traceback
        assert set(caught.value.returned_results) == {"worker-b"}
        healthy = cast(tuple[object, ...], caught.value.returned_results["worker-b"])
        assert cast(Mapping[str, object], healthy[0])["steps"] == 1
        # A successful raw peer return is diagnostic only: neither logical cursor
        # nor the preceding observation may be published to the learner.
        assert pool._step_ids == {"worker-a": 0, "worker-b": 0}  # noqa: SLF001
        assert pool._observations == {  # noqa: SLF001
            item.worker_id: item.observation for item in initial
        }
        with pytest.raises(RuntimeError, match="requires reset"):
            await pool.step({"worker-a": "ok", "worker-b": "ok"}, policy_version=4)
        recovered = await pool.reset()
        assert pool.process_incarnations == {"worker-a": 1, "worker-b": 1}
        assert pool.process_pids["worker-b"] == initial_pids["worker-b"]
        if failure in {"crash", "hang"}:
            assert pool.process_pids["worker-a"] != initial_pids["worker-a"]
        assert [item.seed for item in recovered] == [
            derive_episode_seed(827, "worker-a", 1),
            derive_episode_seed(827, "worker-b", 1),
        ]
        assert [item.info["reset_attempt"] for item in recovered] == [1, 1]
        assert {item.episode_id for item in recovered}.isdisjoint(
            item.episode_id for item in initial
        )
    finally:
        await pool.close()
    assert all(item.error is None for item in pool.process_cleanup_history)
    assert not set(pool.process_pids.values()) & {
        child.pid for child in multiprocessing.active_children()
    }


@pytest.mark.asyncio
async def test_batched_cancellation_drains_then_reset_recovers_and_close_reaps(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    pool = LocalRolloutPool(
        {"worker-b": counting_environment_factory, "worker-a": counting_environment_factory},
        backend="process",
        run_seed=929,
        process_options=ProcessBackendOptions(dispatch_mode="batched", operation_timeout=5.0),
    )
    entered = asyncio.Event()
    release = asyncio.Event()
    completed = asyncio.Event()
    caller: asyncio.Task[object] | None = None
    try:
        await pool.reset()
        initial_pids = dict(pool.process_pids)
        supervisor = pool._process_supervisor  # noqa: SLF001 - ownership-boundary injection
        assert supervisor is not None
        original = supervisor.step_batch_preflighted

        async def controlled_batch(payloads: Mapping[str, bytes]) -> list[object]:
            entered.set()
            await release.wait()
            values = await original(payloads)
            completed.set()
            return values

        monkeypatch.setattr(supervisor, "step_batch_preflighted", controlled_batch)
        caller = asyncio.create_task(
            pool.step({"worker-a": "a", "worker-b": "b"}, policy_version=2)
        )
        await asyncio.wait_for(entered.wait(), timeout=5.0)
        caller.cancel("batched-cancel")
        await asyncio.sleep(0)
        await asyncio.sleep(0)
        assert not caller.done()
        assert not completed.is_set()
        release.set()
        with pytest.raises(asyncio.CancelledError) as caught:
            await caller
        assert caught.value.args == ("batched-cancel",)
        assert completed.is_set()
        with pytest.raises(RuntimeError, match="requires reset"):
            await pool.step({"worker-a": "a", "worker-b": "b"}, policy_version=2)
        recovered = await pool.reset()
        assert pool.process_pids == initial_pids
        assert pool.process_incarnations == {"worker-a": 1, "worker-b": 1}
        assert [item.info["reset_attempt"] for item in recovered] == [1, 1]
        valid = await pool.step({"worker-a": "a", "worker-b": "b"}, policy_version=3)
        assert [item.step_id for item in valid] == [1, 1]
        assert [cast(Mapping[str, object], item.next_observation)["steps"] for item in valid] == [
            1,
            1,
        ]
        await pool.close()
        receipts = pool.process_cleanup_history
        assert len(receipts) == 2
        assert all(item.action == "closed" and item.exitcode == 0 for item in receipts)
        assert {item.pid for item in receipts} == set(initial_pids.values())
        await pool.close()
        assert pool.process_cleanup_history == receipts
    finally:
        release.set()
        if caller is not None:
            await asyncio.gather(caller, return_exceptions=True)
        await pool.close()
    assert not set(initial_pids.values()) & {
        child.pid for child in multiprocessing.active_children()
    }
