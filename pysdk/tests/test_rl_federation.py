from __future__ import annotations

import asyncio
import json
from collections import deque
from pathlib import Path

import pytest

import pyjevsim_bridge.rl as rl_api
from pyjevsim_bridge.rl.batching import (
    AdaptiveBatchPolicy,
    AdaptiveTransitionBatcher,
    BatchFlushReason,
)
from pyjevsim_bridge.rl.federation import (
    ACTION_CLASS,
    CONTROL_CLASS,
    POLICY_CLASS,
    RECEIPT_CLASS,
    TRANSITION_CLASS,
    EnvelopeValidationError,
    EventStreamExhaustedError,
    FederationHaltedError,
    FederationProtocolError,
    GortiRolloutChannel,
    Role,
    canonical_json,
    decode_envelope,
    validate_envelope,
)
from pyjevsim_bridge.rl.records import TransitionRecord
from rti1516e.events import (
    FederationHalted,
    FederationSynchronized,
    ReceiveInteraction,
    SynchronizationPointAnnounced,
    TimeAdvanceGrant,
)
from rti1516e.fom import parse

RL_FOM = Path(__file__).resolve().parents[1] / "pyjevsim_bridge" / "rl" / "pyjevsim-rl-fom.xml"

ROLE_PUBLICATIONS: dict[Role, tuple[str, ...]] = {
    Role.COORDINATOR: (ACTION_CLASS, CONTROL_CLASS, POLICY_CLASS),
    Role.WORKER: (TRANSITION_CLASS, RECEIPT_CLASS),
    Role.ACTOR: (TRANSITION_CLASS, RECEIPT_CLASS),
    Role.LEARNER: (ACTION_CLASS, POLICY_CLASS),
    Role.EVALUATOR: (ACTION_CLASS, CONTROL_CLASS),
}

ROLE_SUBSCRIPTIONS: dict[Role, tuple[str, ...]] = {
    Role.COORDINATOR: (TRANSITION_CLASS, RECEIPT_CLASS),
    Role.WORKER: (ACTION_CLASS, CONTROL_CLASS, POLICY_CLASS),
    Role.ACTOR: (ACTION_CLASS, CONTROL_CLASS, POLICY_CLASS),
    Role.LEARNER: (TRANSITION_CLASS,),
    Role.EVALUATOR: (TRANSITION_CLASS, POLICY_CLASS),
}

INTERACTION_SEND_METHODS = {
    ACTION_CLASS: "send_action",
    TRANSITION_CLASS: "send_transition",
    CONTROL_CLASS: "send_control",
    POLICY_CLASS: "send_policy_announcement",
    RECEIPT_CLASS: "send_receipt",
}

INTERACTION_RECEIVERS = {
    ACTION_CLASS: Role.WORKER,
    TRANSITION_CLASS: Role.COORDINATOR,
    CONTROL_CLASS: Role.WORKER,
    POLICY_CLASS: Role.WORKER,
    RECEIPT_CLASS: Role.COORDINATOR,
}


def envelope(**updates: object) -> dict[str, object]:
    value: dict[str, object] = {
        "schema_version": 1,
        "run_id": "run-1",
        "generation": 3,
        "worker_id": "worker-1",
        "episode_id": "episode-1",
        "step_id": 0,
        "policy_version": 0,
        "idempotency_key": "episode-1:0",
        "logical_time": 2.0,
        "payload": {"action": 1},
    }
    value.update(updates)
    return value


class FakeSync:
    def __init__(self, calls: list[tuple[object, ...]]) -> None:
        self.calls = calls

    async def register_synchronization_point(self, label: str) -> None:
        self.calls.append(("register_sync", label))

    async def synchronization_point_achieved(self, label: str) -> None:
        self.calls.append(("achieve_sync", label))


class FakeFederate:
    def __init__(self, batches: list[list[object]] | None = None) -> None:
        self.calls: list[tuple[object, ...]] = []
        self._batches = deque(batches or [])
        self.sync = FakeSync(self.calls)

    async def publish_interaction_class(self, name: str) -> None:
        self.calls.append(("publish", name))

    async def subscribe_interaction_class(self, name: str) -> None:
        self.calls.append(("subscribe", name))

    async def enable_time_regulation(self, lookahead: float) -> None:
        self.calls.append(("regulating", lookahead))

    async def enable_time_constrained(self) -> None:
        self.calls.append(("constrained",))

    async def send_interaction(
        self,
        name: str,
        parameters: dict[str, object],
        *,
        timestamp: float,
    ) -> None:
        self.calls.append(("send", name, parameters, timestamp))

    async def next_message_request(self, time: float) -> None:
        self.calls.append(("ner", time))

    async def events(self):  # type: ignore[no-untyped-def]
        for event in self._batches.popleft() if self._batches else []:
            yield event


def action_callback(
    timestamp: float,
    *,
    step_id: int,
) -> ReceiveInteraction:
    value = envelope(
        logical_time=timestamp,
        step_id=step_id,
        idempotency_key=f"episode-1:{step_id}",
    )
    return ReceiveInteraction(
        ACTION_CLASS,
        {"payload": canonical_json(value)},
        timestamp,
    )


def test_canonical_codec_and_validation() -> None:
    assert canonical_json({"b": 2, "a": 1}) == b'{"a":1,"b":2}'
    assert validate_envelope(envelope(), generation=3)["logical_time"] == 2.0
    with pytest.raises(ValueError, match="stale federation generation"):
        validate_envelope(envelope(), generation=4)


@pytest.mark.asyncio
async def test_role_declaration_and_explicit_time_enable() -> None:
    fake = FakeFederate()
    channel = GortiRolloutChannel(fake, "coordinator", generation=3)
    await channel.declare()
    await channel.enable_time(lookahead=1.0)
    assert ("publish", ACTION_CLASS) in fake.calls
    assert ("subscribe", TRANSITION_CLASS) in fake.calls
    assert fake.calls[-2:] == [("regulating", 1.0), ("constrained",)]


@pytest.mark.parametrize("role", list(Role), ids=lambda role: role.value)
@pytest.mark.asyncio
async def test_each_role_declares_exact_publish_subscribe_matrix(role: Role) -> None:
    fake = FakeFederate()
    channel = GortiRolloutChannel(fake, role, generation=3)

    await channel.declare()

    publications = tuple(call[1] for call in fake.calls if call[0] == "publish")
    subscriptions = tuple(call[1] for call in fake.calls if call[0] == "subscribe")
    assert publications == ROLE_PUBLICATIONS[role]
    assert subscriptions == ROLE_SUBSCRIPTIONS[role]


@pytest.mark.parametrize("role", list(Role), ids=lambda role: role.value)
@pytest.mark.parametrize(
    ("class_name", "method_name"),
    INTERACTION_SEND_METHODS.items(),
    ids=INTERACTION_SEND_METHODS,
)
@pytest.mark.asyncio
async def test_public_send_api_enforces_complete_role_matrix(
    role: Role,
    class_name: str,
    method_name: str,
) -> None:
    assert rl_api.GortiRolloutChannel is GortiRolloutChannel
    assert method_name in rl_api.GortiRolloutChannel.__dict__
    fake = FakeFederate()
    channel = GortiRolloutChannel(fake, role, generation=3)
    await channel.enable_time(lookahead=1.0)
    sender = getattr(channel, method_name)

    if class_name in ROLE_PUBLICATIONS[role]:
        await sender(envelope())
        sends = [call for call in fake.calls if call[0] == "send"]
        assert len(sends) == 1
        assert sends[0][1] == class_name
        return

    with pytest.raises(FederationProtocolError, match=class_name):
        await sender(envelope())
    assert not [call for call in fake.calls if call[0] == "send"]


@pytest.mark.parametrize("role", list(Role), ids=lambda role: role.value)
@pytest.mark.parametrize(
    "class_name",
    INTERACTION_SEND_METHODS,
    ids=INTERACTION_SEND_METHODS,
)
@pytest.mark.asyncio
async def test_tso_receive_enforces_complete_subscription_matrix(
    role: Role,
    class_name: str,
) -> None:
    payload: dict[str, object] = {"kind": class_name}
    if class_name == TRANSITION_CLASS:
        payload["simulation_time"] = 1.0
    wire = canonical_json(envelope(payload=payload))
    fake = FakeFederate(
        [
            [
                ReceiveInteraction(class_name, {"payload": wire}, 2.0),
                TimeAdvanceGrant(2.0),
            ]
        ]
    )
    channel = GortiRolloutChannel(fake, role, generation=3)

    if class_name in ROLE_SUBSCRIPTIONS[role]:
        batch = await channel.advance_to(2.0)
        assert len(batch.interactions) == 1
        assert batch.interactions[0].interaction_class == class_name
        assert batch.interactions[0].envelope["schema_version"] == 1
        return

    with pytest.raises(FederationProtocolError, match="may not receive"):
        await channel.advance_to(2.0)


@pytest.mark.parametrize(
    ("class_name", "receiver_role"),
    INTERACTION_RECEIVERS.items(),
    ids=INTERACTION_RECEIVERS,
)
@pytest.mark.asyncio
async def test_each_tso_interaction_rejects_unsupported_schema_version(
    class_name: str,
    receiver_role: Role,
) -> None:
    payload: dict[str, object] = {"kind": class_name}
    if class_name == TRANSITION_CLASS:
        payload["simulation_time"] = 1.0
    wire = json.dumps(
        envelope(schema_version=2, payload=payload),
        separators=(",", ":"),
    ).encode("utf-8")
    fake = FakeFederate(
        [
            [
                ReceiveInteraction(class_name, {"payload": wire}, 2.0),
                TimeAdvanceGrant(2.0),
            ]
        ]
    )
    channel = GortiRolloutChannel(fake, receiver_role, generation=3)

    with pytest.raises(EnvelopeValidationError, match="schema_version"):
        await channel.advance_to(2.0)


@pytest.mark.asyncio
async def test_receive_rejects_interaction_outside_rl_fom_profile() -> None:
    wire = canonical_json(envelope())
    fake = FakeFederate(
        [
            [
                ReceiveInteraction("RLUnknown", {"payload": wire}, 2.0),
                TimeAdvanceGrant(2.0),
            ]
        ]
    )
    channel = GortiRolloutChannel(fake, Role.COORDINATOR, generation=3)

    with pytest.raises(EnvelopeValidationError, match="unsupported rollout interaction"):
        await channel.advance_to(2.0)


@pytest.mark.asyncio
async def test_tso_send_and_interactions_precede_grant() -> None:
    wire = canonical_json(envelope(payload={"simulation_time": 1.0}))
    fake = FakeFederate(
        [
            [
                ReceiveInteraction(TRANSITION_CLASS, {"payload": wire}, 2.0),
                TimeAdvanceGrant(2.0),
            ]
        ]
    )
    channel = GortiRolloutChannel(fake, "coordinator", generation=3)
    await channel.enable_time(lookahead=1.0)
    await channel.send_action(envelope())
    batch = await channel.advance_to(2.0)
    assert fake.calls[-2][0:2] == ("send", ACTION_CLASS)
    assert batch.granted_time == 2.0
    assert [item.interaction_class for item in batch.interactions] == [TRANSITION_CLASS]


@pytest.mark.parametrize(
    "target",
    [True, "1.0", None],
    ids=["bool", "numeric-string", "none"],
)
@pytest.mark.asyncio
async def test_advance_target_rejects_coercion_before_nmr(target: object) -> None:
    fake = FakeFederate([[TimeAdvanceGrant(1.0)]])
    channel = GortiRolloutChannel(fake, "worker", generation=3)

    with pytest.raises(ValueError, match="numeric and non-boolean"):
        await channel.advance_to(target)

    assert not [call for call in fake.calls if call[0] == "ner"]
    batch = await channel.advance_to(1.0)
    assert batch.granted_time == 1.0
    assert [call for call in fake.calls if call[0] == "ner"] == [("ner", 1.0)]


@pytest.mark.parametrize(
    ("raw_grant", "previous_grant", "target"),
    [
        (True, 0.0, 1.0),
        (float("nan"), 0.0, 1.0),
        (float("inf"), 0.0, 1.0),
        (float("-inf"), 0.0, 1.0),
        (1.0, 2.0, 3.0),
        (2.0, 0.0, 1.0),
    ],
    ids=[
        "bool",
        "nan",
        "positive-infinity",
        "negative-infinity",
        "regression",
        "beyond-target",
    ],
)
@pytest.mark.asyncio
async def test_invalid_grant_poison_is_typed_and_does_not_contaminate_clock(
    raw_grant: object,
    previous_grant: float,
    target: float,
) -> None:
    fake = FakeFederate([[TimeAdvanceGrant(raw_grant)]])
    channel = GortiRolloutChannel(fake, "worker", generation=3)
    channel.logical_time = previous_grant

    with pytest.raises(FederationProtocolError, match="invalid time grant"):
        await channel.advance_to(target)

    assert channel.logical_time == previous_grant
    with pytest.raises(FederationProtocolError, match="channel is failed"):
        await channel.advance_to(target)
    assert [call for call in fake.calls if call[0] == "ner"] == [("ner", target)]


@pytest.mark.asyncio
async def test_delivery_timestamp_accepts_inclusive_grant_boundaries() -> None:
    fake = FakeFederate(
        [
            [
                action_callback(1.0, step_id=1),
                action_callback(2.0, step_id=2),
                TimeAdvanceGrant(2.0),
            ]
        ]
    )
    channel = GortiRolloutChannel(fake, "worker", generation=3)
    channel.logical_time = 1.0

    batch = await channel.advance_to(2.0)

    assert batch.granted_time == 2.0
    assert [item.timestamp for item in batch.interactions] == [1.0, 2.0]


@pytest.mark.parametrize(
    "delivery_timestamp",
    [0.5, 3.0],
    ids=["before-previous-grant", "after-new-grant"],
)
@pytest.mark.asyncio
async def test_delivery_outside_grant_window_poison_preserves_valid_grant(
    delivery_timestamp: float,
) -> None:
    fake = FakeFederate([[action_callback(delivery_timestamp, step_id=1), TimeAdvanceGrant(2.0)]])
    channel = GortiRolloutChannel(fake, "worker", generation=3)
    channel.logical_time = 1.0

    with pytest.raises(FederationProtocolError, match="outside grant window"):
        await channel.advance_to(2.0)

    # The RTI grant is valid and committed even though its delivered batch is not.
    assert channel.logical_time == 2.0
    with pytest.raises(FederationProtocolError, match="channel is failed"):
        await channel.advance_to(3.0)
    assert [call for call in fake.calls if call[0] == "ner"] == [("ner", 2.0)]


@pytest.mark.parametrize(
    ("delivery_timestamp", "wire_logical_time", "message"),
    [
        (True, 1.0, "numeric"),
        (float("nan"), 1.0, "finite and non-negative"),
        (float("inf"), 1.0, "finite and non-negative"),
        (float("-inf"), 1.0, "finite and non-negative"),
        (-1.0, -1.0, "finite and non-negative"),
    ],
    ids=["bool", "nan", "positive-infinity", "negative-infinity", "negative"],
)
@pytest.mark.asyncio
async def test_invalid_delivery_timestamp_poison_is_typed(
    delivery_timestamp: object,
    wire_logical_time: float,
    message: str,
) -> None:
    callback = ReceiveInteraction(
        ACTION_CLASS,
        {"payload": canonical_json(envelope(logical_time=wire_logical_time))},
        delivery_timestamp,
    )
    fake = FakeFederate([[callback, TimeAdvanceGrant(1.0)]])
    channel = GortiRolloutChannel(fake, "worker", generation=3)

    with pytest.raises(EnvelopeValidationError, match=message):
        await channel.advance_to(1.0)

    assert channel.logical_time == 0.0
    with pytest.raises(FederationProtocolError, match="channel is failed"):
        await channel.advance_to(1.0)
    assert [call for call in fake.calls if call[0] == "ner"] == [("ner", 1.0)]


@pytest.mark.asyncio
async def test_nmr_cancellation_poison_prohibits_retry() -> None:
    class BlockingNmrFederate(FakeFederate):
        def __init__(self) -> None:
            super().__init__([[TimeAdvanceGrant(1.0)]])
            self.started = asyncio.Event()
            self.release = asyncio.Event()

        async def next_message_request(self, time: float) -> None:
            self.calls.append(("ner", time))
            self.started.set()
            await self.release.wait()

    fake = BlockingNmrFederate()
    channel = GortiRolloutChannel(fake, "worker", generation=3)
    request = asyncio.create_task(channel.advance_to(1.0))
    await fake.started.wait()

    request.cancel()
    with pytest.raises(asyncio.CancelledError):
        await request

    with pytest.raises(FederationProtocolError, match="channel is failed"):
        await channel.advance_to(1.0)
    assert [call for call in fake.calls if call[0] == "ner"] == [("ner", 1.0)]


@pytest.mark.asyncio
async def test_nmr_exception_poison_prohibits_retry() -> None:
    class RaisingNmrFederate(FakeFederate):
        async def next_message_request(self, time: float) -> None:
            self.calls.append(("ner", time))
            raise RuntimeError("NMR transport outcome is unknown")

    fake = RaisingNmrFederate()
    channel = GortiRolloutChannel(fake, "worker", generation=3)

    with pytest.raises(RuntimeError, match="outcome is unknown"):
        await channel.advance_to(1.0)

    with pytest.raises(FederationProtocolError, match="channel is failed"):
        await channel.advance_to(1.0)
    assert [call for call in fake.calls if call[0] == "ner"] == [("ner", 1.0)]


@pytest.mark.asyncio
async def test_halt_and_stream_exhaustion_are_errors() -> None:
    halted = FakeFederate([[FederationHalted("stall", 9)]])
    with pytest.raises(FederationHaltedError):
        await GortiRolloutChannel(halted, "worker", generation=0).advance_to(1.0)
    with pytest.raises(EventStreamExhaustedError):
        await GortiRolloutChannel(FakeFederate([[]]), "worker", generation=0).advance_to(1.0)


@pytest.mark.asyncio
async def test_sync_rendezvous() -> None:
    fake = FakeFederate(
        [
            [SynchronizationPointAnnounced("ready", b"")],
            [FederationSynchronized("ready")],
        ]
    )
    channel = GortiRolloutChannel(fake, "coordinator", generation=0)
    await channel.rendezvous("ready", register=True)
    assert fake.calls == [
        ("register_sync", "ready"),
        ("achieve_sync", "ready"),
    ]


@pytest.mark.asyncio
async def test_transition_record_round_trips_with_separate_delivery_time() -> None:
    fake = FakeFederate()
    channel = GortiRolloutChannel(fake, "actor", generation=3)
    await channel.enable_time(lookahead=1.0)
    record = TransitionRecord(
        run_id="run-1",
        generation=3,
        worker_id="worker-1",
        episode_id="episode-1",
        step_id=1,
        policy_version=0,
        idempotency_key="episode-1:1",
        logical_time=0.25,
        previous_observation={"nested": [0]},
        action=1,
        next_observation={"nested": [1]},
        reward=1.0,
        terminated=False,
        truncated=False,
    )

    await channel.send_transition(record)

    send = fake.calls[-1]
    assert send[0:2] == ("send", TRANSITION_CLASS)
    assert send[3] == 1.0
    payload = send[2]["payload"]
    assert isinstance(payload, bytes)
    decoded = validate_envelope(json.loads(payload))
    assert decoded["logical_time"] == 1.0
    assert decoded["payload"]["simulation_time"] == 0.25


@pytest.mark.asyncio
async def test_transition_batch_uses_one_wire_interaction_and_expands_on_receive() -> None:
    sender_federate = FakeFederate()
    sender = GortiRolloutChannel(sender_federate, "worker", generation=3)
    await sender.enable_time(lookahead=1.0)
    records = [
        envelope(
            step_id=1,
            logical_time=0.25,
            idempotency_key="episode-1:1",
            payload={"observation": 1},
        ),
        envelope(
            step_id=2,
            logical_time=0.5,
            idempotency_key="episode-1:2",
            payload={"observation": 2},
        ),
    ]

    await sender.send_transition_batch(records)

    sends = [call for call in sender_federate.calls if call[0] == "send"]
    assert len(sends) == 1
    assert sends[0][1] == TRANSITION_CLASS
    wire = sends[0][2]["payload"]
    timestamp = sends[0][3]
    assert isinstance(wire, bytes)
    receiver_federate = FakeFederate(
        [
            [
                ReceiveInteraction(TRANSITION_CLASS, {"payload": wire}, timestamp),
                TimeAdvanceGrant(timestamp),
            ]
        ]
    )
    receiver = GortiRolloutChannel(receiver_federate, "coordinator", generation=3)

    batch = await receiver.advance_to(timestamp)

    assert [item.envelope["step_id"] for item in batch.interactions] == [1, 2]
    assert [item.envelope["logical_time"] for item in batch.interactions] == [0.25, 0.5]
    assert [item.timestamp for item in batch.interactions] == [timestamp, timestamp]


@pytest.mark.asyncio
async def test_transition_batch_explicit_delivery_preserves_inner_model_times() -> None:
    fake = FakeFederate()
    channel = GortiRolloutChannel(fake, Role.WORKER, generation=3)
    await channel.enable_time(lookahead=1.0)
    records = [
        envelope(step_id=1, logical_time=0.25, idempotency_key="episode-1:1"),
        envelope(step_id=2, logical_time=0.5, idempotency_key="episode-1:2"),
    ]

    await channel.send_transition_batch(records, delivery_time=2.5)

    send = [call for call in fake.calls if call[0] == "send"][0]
    assert send[3] == 2.5
    outer = decode_envelope(send[2]["payload"], generation=3)
    payload = outer["payload"]
    assert isinstance(payload, dict)
    inner = payload["batch_records"]
    assert isinstance(inner, list)
    assert [item["logical_time"] for item in inner] == [0.25, 0.5]
    assert [item["payload"]["simulation_time"] for item in inner] == [0.25, 0.5]


@pytest.mark.asyncio
@pytest.mark.parametrize("delivery_time", [True, float("nan"), -1.0, 0.5])
async def test_transition_batch_rejects_invalid_or_regressed_explicit_delivery(
    delivery_time: object,
) -> None:
    fake = FakeFederate()
    channel = GortiRolloutChannel(fake, Role.WORKER, generation=3)
    await channel.enable_time(lookahead=1.0)
    records = [envelope(step_id=1, logical_time=0.5, idempotency_key="episode-1:1")]

    with pytest.raises((ValueError, FederationProtocolError)):
        await channel.send_transition_batch(records, delivery_time=delivery_time)  # type: ignore[arg-type]
    assert not [call for call in fake.calls if call[0] == "send"]


@pytest.mark.asyncio
async def test_transition_batch_preflights_every_record_before_send() -> None:
    fake = FakeFederate()
    channel = GortiRolloutChannel(fake, "worker", generation=3)
    await channel.enable_time(lookahead=1.0)

    with pytest.raises(EnvelopeValidationError, match="must share"):
        await channel.send_transition_batch(
            [
                envelope(step_id=1, idempotency_key="episode-1:1"),
                envelope(
                    worker_id="worker-2",
                    step_id=2,
                    idempotency_key="episode-1:2",
                ),
            ]
        )

    assert not [call for call in fake.calls if call[0] == "send"]


def test_adaptive_batch_policy_is_closed_and_public() -> None:
    assert rl_api.AdaptiveBatchPolicy is AdaptiveBatchPolicy
    assert rl_api.AdaptiveTransitionBatcher is AdaptiveTransitionBatcher
    assert rl_api.BatchFlushReason is BatchFlushReason
    for updates in (
        {"max_records": True},
        {"max_records": 0},
        {"max_payload_bytes": 0},
        {"max_payload_bytes": 1024 * 1024 + 1},
        {"max_logical_time_span": float("nan")},
        {"max_logical_time_span": -1.0},
        {"max_wait_ns": 0},
    ):
        with pytest.raises(ValueError):
            AdaptiveBatchPolicy(**updates)


def test_adaptive_batcher_flushes_on_count_and_reports_telemetry() -> None:
    batcher = AdaptiveTransitionBatcher(
        AdaptiveBatchPolicy(max_records=2, max_wait_ns=100), generation=3
    )
    assert (
        batcher.add(
            envelope(step_id=1, logical_time=1.0, idempotency_key="episode-1:1"),
            now_ns=10,
        )
        == ()
    )
    emitted = batcher.add(
        envelope(step_id=2, logical_time=2.0, idempotency_key="episode-1:2"),
        now_ns=20,
    )
    assert len(emitted) == 1
    assert emitted[0].flush_reason is BatchFlushReason.MAX_RECORDS
    assert [item["step_id"] for item in emitted[0].records] == [1, 2]
    assert emitted[0].logical_time_span == 1.0
    telemetry = batcher.telemetry
    assert telemetry.records == 2
    assert telemetry.interactions == 1
    assert telemetry.maximum_batch_records == 2
    assert telemetry.flush_counts == (("max-records", 1),)


def test_adaptive_batcher_flushes_each_semantic_and_resource_boundary() -> None:
    first = envelope(step_id=1, logical_time=1.0, idempotency_key="episode-1:1")
    first_size = len(canonical_json([validate_envelope(first, generation=3)]))

    bytes_batcher = AdaptiveTransitionBatcher(
        AdaptiveBatchPolicy(
            max_records=4,
            max_payload_bytes=first_size + 10,
            max_logical_time_span=10.0,
            max_wait_ns=100,
        ),
        generation=3,
    )
    bytes_batcher.add(first, now_ns=0)
    emitted = bytes_batcher.add(
        envelope(step_id=2, logical_time=2.0, idempotency_key="episode-1:2"),
        now_ns=1,
    )
    assert emitted[0].flush_reason is BatchFlushReason.MAX_BYTES

    time_batcher = AdaptiveTransitionBatcher(
        AdaptiveBatchPolicy(max_logical_time_span=0.5, max_wait_ns=100),
        generation=3,
    )
    time_batcher.add(first, now_ns=0)
    emitted = time_batcher.add(
        envelope(step_id=2, logical_time=2.0, idempotency_key="episode-1:2"),
        now_ns=1,
    )
    assert emitted[0].flush_reason is BatchFlushReason.MAX_LOGICAL_TIME_SPAN

    identity_batcher = AdaptiveTransitionBatcher(AdaptiveBatchPolicy(max_wait_ns=100), generation=3)
    identity_batcher.add(first, now_ns=0)
    emitted = identity_batcher.add(
        envelope(
            episode_id="episode-2",
            step_id=1,
            logical_time=1.0,
            idempotency_key="episode-2:1",
        ),
        now_ns=1,
    )
    assert emitted[0].flush_reason is BatchFlushReason.IDENTITY_CHANGE


def test_adaptive_batcher_wait_and_explicit_flush_are_deterministic() -> None:
    batcher = AdaptiveTransitionBatcher(AdaptiveBatchPolicy(max_wait_ns=10), generation=3)
    batcher.add(
        envelope(step_id=1, logical_time=1.0, idempotency_key="episode-1:1"),
        now_ns=5,
    )
    assert batcher.flush_due(now_ns=14) == ()
    emitted = batcher.flush_due(now_ns=15)
    assert emitted[0].flush_reason is BatchFlushReason.MAX_WAIT
    assert emitted[0].waited_ns == 10
    batcher.add(
        envelope(step_id=2, logical_time=2.0, idempotency_key="episode-1:2"),
        now_ns=16,
    )
    assert batcher.flush(now_ns=17)[0].flush_reason is BatchFlushReason.EXPLICIT
    assert batcher.flush(now_ns=18) == ()
    with pytest.raises(ValueError, match="monotonic"):
        batcher.flush_due(now_ns=17)


def test_adaptive_batcher_preserves_order_across_physical_flushes() -> None:
    batcher = AdaptiveTransitionBatcher(AdaptiveBatchPolicy(max_records=1), generation=3)
    assert (
        batcher.add(
            envelope(step_id=2, logical_time=2.0, idempotency_key="episode-1:2"),
            now_ns=0,
        )[0].flush_reason
        is BatchFlushReason.MAX_RECORDS
    )
    with pytest.raises(EnvelopeValidationError, match="step IDs"):
        batcher.add(
            envelope(step_id=2, logical_time=3.0, idempotency_key="episode-1:2-again"),
            now_ns=1,
        )
    with pytest.raises(EnvelopeValidationError, match="logical times"):
        batcher.add(
            envelope(step_id=3, logical_time=1.0, idempotency_key="episode-1:3"),
            now_ns=2,
        )


@pytest.mark.asyncio
async def test_channel_sends_planned_batches_as_exact_physical_interactions() -> None:
    fake = FakeFederate()
    channel = GortiRolloutChannel(fake, "worker", generation=3)
    await channel.enable_time(lookahead=1.0)
    batcher = AdaptiveTransitionBatcher(
        AdaptiveBatchPolicy(max_records=2, max_wait_ns=100), generation=3
    )
    batcher.add(
        envelope(step_id=1, logical_time=1.0, idempotency_key="episode-1:1"),
        now_ns=0,
    )
    planned = batcher.add(
        envelope(step_id=2, logical_time=2.0, idempotency_key="episode-1:2"),
        now_ns=1,
    )[0]

    await channel.send_planned_transition_batch(planned)

    sends = [call for call in fake.calls if call[0] == "send"]
    assert len(sends) == 1
    payload = sends[0][2]["payload"]
    assert isinstance(payload, bytes)
    decoded = decode_envelope(payload, generation=3)
    assert decoded["payload"]["batch_count"] == 2


@pytest.mark.asyncio
async def test_transition_batch_rejects_aggregate_payload_before_send() -> None:
    fake = FakeFederate()
    channel = GortiRolloutChannel(fake, "worker", generation=3)
    await channel.enable_time(lookahead=1.0)
    large = "x" * 600_000

    with pytest.raises(EnvelopeValidationError, match="exceeds"):
        await channel.send_transition_batch(
            [
                envelope(
                    step_id=1,
                    idempotency_key="episode-1:1",
                    payload={"value": large},
                ),
                envelope(
                    step_id=2,
                    idempotency_key="episode-1:2",
                    payload={"value": large},
                ),
            ]
        )

    assert not [call for call in fake.calls if call[0] == "send"]


@pytest.mark.asyncio
async def test_transition_rejects_conflicting_simulation_time() -> None:
    fake = FakeFederate()
    channel = GortiRolloutChannel(fake, "worker", generation=3)
    await channel.enable_time(lookahead=1.0)
    value = envelope(payload={"simulation_time": 0.5})
    with pytest.raises(EnvelopeValidationError, match="conflicts"):
        await channel.send_transition(value)
    assert not [call for call in fake.calls if call[0] == "send"]


@pytest.mark.asyncio
async def test_transition_accepts_matching_user_supplied_simulation_time() -> None:
    fake = FakeFederate()
    channel = GortiRolloutChannel(fake, "worker", generation=3)
    await channel.enable_time(lookahead=1.0)
    value = envelope(
        logical_time=2.0,
        payload={"simulation_time": 2, "model_metric": 7},
    )

    await channel.send_transition(value)

    send = fake.calls[-1]
    encoded = send[2]["payload"]
    assert isinstance(encoded, bytes)
    decoded = validate_envelope(json.loads(encoded))
    assert decoded["payload"] == {"model_metric": 7, "simulation_time": 2.0}


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "simulation_time",
    [None, True, "2.0", -0.5, float("nan"), float("inf"), float("-inf")],
    ids=[
        "none",
        "bool",
        "string",
        "negative",
        "nan",
        "positive-infinity",
        "negative-infinity",
    ],
)
async def test_transition_send_rejects_invalid_simulation_time(
    simulation_time: object,
) -> None:
    fake = FakeFederate()
    channel = GortiRolloutChannel(fake, "worker", generation=3)
    await channel.enable_time(lookahead=1.0)

    with pytest.raises(EnvelopeValidationError):
        await channel.send_transition(envelope(payload={"simulation_time": simulation_time}))
    assert not [call for call in fake.calls if call[0] == "send"]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"simulation_time": None},
        {"simulation_time": True},
        {"simulation_time": "1.0"},
        {"simulation_time": -0.5},
        {"simulation_time": float("nan")},
        {"simulation_time": float("inf")},
        {"simulation_time": float("-inf")},
        {"simulation_time": 2.5},
    ],
    ids=[
        "missing",
        "none",
        "bool",
        "string",
        "negative",
        "nan",
        "positive-infinity",
        "negative-infinity",
        "later-than-delivery",
    ],
)
async def test_transition_receive_rejects_invalid_simulation_time(
    payload: dict[str, object],
) -> None:
    # Use the stdlib encoder here so non-finite wire values can exercise the
    # receiver's canonical/semantic rejection path.
    wire = json.dumps(envelope(payload=payload), allow_nan=True).encode("utf-8")
    fake = FakeFederate(
        [
            [
                ReceiveInteraction(TRANSITION_CLASS, {"payload": wire}, 2.0),
                TimeAdvanceGrant(2.0),
            ]
        ]
    )
    channel = GortiRolloutChannel(fake, "coordinator", generation=3)

    with pytest.raises(EnvelopeValidationError):
        await channel.advance_to(2.0)


@pytest.mark.asyncio
async def test_advance_preserves_unrelated_sync_callback_for_rendezvous() -> None:
    fake = FakeFederate(
        [
            [SynchronizationPointAnnounced("ready", b""), TimeAdvanceGrant(1.0)],
            [FederationSynchronized("ready")],
        ]
    )
    channel = GortiRolloutChannel(fake, "coordinator", generation=0)

    await channel.advance_to(1.0)
    await channel.rendezvous("ready")

    assert ("achieve_sync", "ready") in fake.calls


@pytest.mark.asyncio
async def test_rendezvous_preserves_time_grant_for_next_advance() -> None:
    fake = FakeFederate(
        [
            [TimeAdvanceGrant(1.0), SynchronizationPointAnnounced("ready", b"")],
            [FederationSynchronized("ready")],
        ]
    )
    channel = GortiRolloutChannel(fake, "coordinator", generation=0)

    await channel.rendezvous("ready")
    batch = await channel.advance_to(1.0)

    assert batch.granted_time == 1.0


def test_rl_fom_parses_and_declares_the_vertical_slice_interactions() -> None:
    result = parse([RL_FOM])
    assert not result.diagnostics, result.diagnostics
    assert result.fom is not None
    for class_name in (
        ACTION_CLASS,
        TRANSITION_CLASS,
        RECEIPT_CLASS,
        "RLControl",
        "RLPolicyAnnouncement",
    ):
        interaction = result.fom.find_interaction_class(class_name)
        assert interaction is not None
        assert interaction.order == "TimeStamp"
        assert interaction.transportation == "HLAreliable"
        assert len(interaction.parameters) == 1
        assert interaction.parameters[0].name == "payload"
        assert interaction.parameters[0].data_type == "HLAopaqueData"
