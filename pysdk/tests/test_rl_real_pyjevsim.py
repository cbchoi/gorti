"""Qualification tests for the pinned real pyjevsim ``SysExecutor`` seam.

The optional dependency is not silently import-skipped.  When it is absent,
pytest reports an evidence-specific reason and the exact reviewed revision to
install.  When it is present, source digests prevent an unreviewed 2.1.2 build
from being mistaken for the qualified runtime. Release qualification sets
``PYJEVSIM_REQUIRE_QUALIFICATION=1`` so absence is a collection failure rather
than an optional-development skip.
"""

from __future__ import annotations

import hashlib
import os
from importlib import metadata
from importlib.util import find_spec
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from pyjevsim_bridge.rl import (
    FixedDeltaBoundary,
    FunctionalEpisodeBinding,
    PyJevSimEnv,
)
from pyjevsim_bridge.rl.contracts import ExecutorContractError
from pyjevsim_bridge.rl.executor import (
    PINNED_PYJEVSIM_2_1_2_PROFILE,
    ExecutorDriver,
    ExecutorQualificationPolicy,
    ExecutorSemanticCapability,
    ExecutorSemanticEvidence,
    ExecutorSemanticRequirement,
)

_PINNED_REVISION = "9893099b47aae89a3432c668b18ec4b6b15c043e"
_PINNED_INSTALL = (
    "pyjevsim @ git+https://github.com/eventsim/pyjevsim.git@"
    f"{_PINNED_REVISION}"
)
_EXPECTED_SOURCE_SHA256 = dict(PINNED_PYJEVSIM_2_1_2_PROFILE.source_sha256)

_PYJEVSIM_IMPORT_ERROR: ModuleNotFoundError | None = None
_SOURCE_MODULES: dict[str, ModuleType] = {}
_PYJEVSIM_SPEC = find_spec("pyjevsim")
if _PYJEVSIM_SPEC is None:
    _PYJEVSIM_IMPORT_ERROR = ModuleNotFoundError(
        "No module named 'pyjevsim'", name="pyjevsim"
    )
    if os.environ.get("PYJEVSIM_REQUIRE_QUALIFICATION") == "1":
        pytest.fail(
            "PYJEVSIM_CAPABILITY_EVIDENCE_REQUIRED: release qualification "
            f"requires `{_PINNED_INSTALL}` ({_PYJEVSIM_IMPORT_ERROR})",
            pytrace=False,
        )
    _BehaviorModel = object  # type: ignore[assignment,misc]
    _ExecutionType = None  # type: ignore[assignment]
    _SysExecutor = None  # type: ignore[assignment,misc]
    _SysMessage = None  # type: ignore[assignment,misc]
else:
    # Once the top-level package is discoverable, every import error is a
    # broken qualification runtime (for example missing ``dill``), not an
    # optional-dependency skip. Do not catch it.
    import pyjevsim as _pyjevsim

    del _pyjevsim
    import pyjevsim.behavior_executor as _behavior_executor_module
    import pyjevsim.behavior_model as _behavior_model_module
    import pyjevsim.definition as _definition_module
    import pyjevsim.message_deliverer as _message_deliverer_module
    import pyjevsim.schedule_queue as _schedule_queue_module
    import pyjevsim.system_executor as _system_executor_module
    import pyjevsim.system_message as _system_message_module
    import pyjevsim.system_object as _system_object_module
    from pyjevsim.behavior_model import BehaviorModel as _BehaviorModel
    from pyjevsim.definition import ExecutionType as _ExecutionType
    from pyjevsim.system_executor import SysExecutor as _SysExecutor
    from pyjevsim.system_message import SysMessage as _SysMessage

    _SOURCE_MODULES = {
        "pyjevsim.system_executor": _system_executor_module,
        "pyjevsim.schedule_queue": _schedule_queue_module,
        "pyjevsim.behavior_executor": _behavior_executor_module,
        "pyjevsim.behavior_model": _behavior_model_module,
        "pyjevsim.system_message": _system_message_module,
        "pyjevsim.message_deliverer": _message_deliverer_module,
        "pyjevsim.system_object": _system_object_module,
        "pyjevsim.definition": _definition_module,
    }


def _normalized_source_digest(module: ModuleType) -> str:
    source = Path(module.__file__ or "").read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(source).hexdigest()


@pytest.fixture(scope="module", autouse=True)
def _require_reviewed_pyjevsim_runtime() -> None:
    if _PYJEVSIM_IMPORT_ERROR is not None:
        pytest.skip(
            "PYJEVSIM_CAPABILITY_EVIDENCE_NOT_EXECUTED: optional runtime "
            f"unavailable ({_PYJEVSIM_IMPORT_ERROR}); install `{_PINNED_INSTALL}`"
        )

    try:
        observed_version = metadata.version("pyjevsim")
    except metadata.PackageNotFoundError:
        pytest.fail(
            "PYJEVSIM_CAPABILITY_EVIDENCE_REJECTED: module is importable but "
            "distribution metadata is unavailable; install the pinned package",
            pytrace=False,
        )
    assert observed_version == "2.1.2", (
        "PYJEVSIM_CAPABILITY_EVIDENCE_REJECTED: expected version 2.1.2 at "
        f"{_PINNED_REVISION}"
    )
    observed = {
        name: _normalized_source_digest(module)
        for name, module in _SOURCE_MODULES.items()
    }
    assert observed == _EXPECTED_SOURCE_SHA256, (
        "PYJEVSIM_CAPABILITY_EVIDENCE_REJECTED: installed source does not match "
        f"reviewed revision {_PINNED_REVISION}; observed={observed!r}"
    )


class _ControlledCounter(_BehaviorModel):  # type: ignore[misc]
    def __init__(self) -> None:
        super().__init__("controlled-counter")
        self.insert_state("active", deadline=1.0)
        self.insert_input_port("action")
        self.insert_output_port("unused")
        self.init_state("active")
        self.value = 0
        self.confluent_calls = 0
        self.confluent_model_times: list[float] = []

    def output(self, deliverer: Any) -> None:
        del deliverer

    def int_trans(self) -> None:
        self.value += 1

    def ext_trans(self, port: str, message: Any) -> None:
        assert port == "action"
        self.value += sum(int(item) for item in message.retrieve())

    def con_trans(self, port_messages: Any) -> None:
        self.confluent_calls += 1
        self.confluent_model_times.append(float(self.global_time))
        super().con_trans(port_messages)


class _OneShotEmitter(_BehaviorModel):  # type: ignore[misc]
    def __init__(self, name: str = "seed") -> None:
        super().__init__(name)
        self.insert_state("active", 0)
        self.insert_state("done")
        self.init_state("active")
        self.insert_output_port("out")

    def ext_trans(self, port: str, message: Any) -> None:
        del port, message

    def int_trans(self) -> None:
        if self._cur_state == "active":
            self._cur_state = "done"

    def output(self, deliverer: Any) -> None:
        if self._cur_state == "active":
            message = _SysMessage(self.get_name(), "out")
            message.insert("seed")
            deliverer.insert_message(message)


class _CascadeAtomic(_BehaviorModel):  # type: ignore[misc]
    def __init__(self, name: str) -> None:
        super().__init__(name)
        self.insert_state("passive")
        self.insert_state("active", 0)
        self.init_state("passive")
        self.insert_input_port("in")
        self.insert_output_port("out")
        self.internal_calls = 0
        self.external_calls = 0
        self.confluent_calls = 0

    def ext_trans(self, port: str, message: Any) -> None:
        del port, message
        self.external_calls += 1
        self._cur_state = "active"

    def int_trans(self) -> None:
        self.internal_calls += 1
        self._cur_state = "passive"

    def con_trans(self, port_messages: Any) -> None:
        self.confluent_calls += 1
        self._cur_state = "passive"
        for _port, _message in port_messages:
            self._cur_state = "active"

    def output(self, deliverer: Any) -> None:
        if self._cur_state == "active":
            message = _SysMessage(self.get_name(), "out")
            message.insert(self.get_name())
            deliverer.insert_message(message)


class _MultiOutputEmitter(_BehaviorModel):  # type: ignore[misc]
    def __init__(self) -> None:
        super().__init__("multi-output")
        self.insert_state("active", 0)
        self.insert_state("done")
        self.init_state("active")
        self.insert_output_port("out")

    def ext_trans(self, port: str, message: Any) -> None:
        del port, message

    def int_trans(self) -> None:
        self._cur_state = "done"

    def output(self, deliverer: Any) -> None:
        for payload in ("first", "second", "second"):
            message = _SysMessage(self.get_name(), "out")
            message.insert(payload)
            deliverer.insert_message(message)


class _OrderedReceiver(_BehaviorModel):  # type: ignore[misc]
    def __init__(self, name: str = "ordered-receiver") -> None:
        super().__init__(name)
        self.insert_state("passive")
        self.init_state("passive")
        self.insert_input_port("in")
        self.received: list[object] = []
        self.messages: list[object] = []

    def ext_trans(self, port: str, message: Any) -> None:
        assert port == "in"
        self.messages.append(message)
        self.received.extend(message.retrieve())

    def int_trans(self) -> None:
        pass

    def output(self, deliverer: Any) -> None:
        del deliverer


class _ClockProbe(_BehaviorModel):  # type: ignore[misc]
    def __init__(self, executor: Any) -> None:
        super().__init__("clock-probe")
        self.insert_state("active", 3.0)
        self.insert_state("done")
        self.init_state("active")
        self.executor = executor
        self.callbacks: list[tuple[str, float, float]] = []

    def ext_trans(self, port: str, message: Any) -> None:
        del port, message

    def int_trans(self) -> None:
        self.callbacks.append(
            ("transition", float(self.executor.global_time), float(self.global_time))
        )
        self._cur_state = "done"

    def output(self, deliverer: Any) -> None:
        del deliverer
        self.callbacks.append(
            ("output", float(self.executor.global_time), float(self.global_time))
        )


def _setup_hla(*entities: Any, couplings: tuple[tuple[Any, str, Any, str], ...] = ()) -> Any:
    executor = _SysExecutor(1.0, ex_mode=_ExecutionType.HLA_TIME)
    for entity in entities:
        executor.register_entity(entity)
    for source, source_port, destination, destination_port in couplings:
        executor.coupling_relation(
            source, source_port, destination, destination_port
        )
    executor.init_sim()
    return executor


@pytest.fixture
def pinned_semantic_evidence() -> ExecutorSemanticEvidence:
    return PINNED_PYJEVSIM_2_1_2_PROFILE.issue(_SysExecutor)


def test_optional_import_guard_uses_top_level_package_discovery() -> None:
    assert _PYJEVSIM_SPEC is not None


def test_controlled_profile_binds_every_claim_to_reviewed_source_modules() -> None:
    profile = PINNED_PYJEVSIM_2_1_2_PROFILE
    fingerprints = dict(profile.source_sha256)
    claim_modules = dict(profile.capability_modules)
    assert profile.executor_module in fingerprints
    assert {
        "pyjevsim.system_executor",
        "pyjevsim.schedule_queue",
        "pyjevsim.behavior_executor",
        "pyjevsim.behavior_model",
        "pyjevsim.system_message",
        "pyjevsim.message_deliverer",
        "pyjevsim.system_object",
        "pyjevsim.definition",
    } == set(fingerprints)
    assert set(claim_modules) == profile.supported | {
        capability for capability, _reason in profile.limitations
    }
    assert all(set(modules) <= set(fingerprints) for modules in claim_modules.values())


def test_real_executor_preserves_same_time_confluent_and_reset_isolation(
    pinned_semantic_evidence: ExecutorSemanticEvidence,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    built: list[_ControlledCounter] = []
    admission_order: list[str] = []
    original_preflight = ExecutorQualificationPolicy.preflight

    def tracked_preflight(policy: ExecutorQualificationPolicy) -> None:
        original_preflight(policy)
        admission_order.append("preflight")

    monkeypatch.setattr(
        ExecutorQualificationPolicy, "preflight", tracked_preflight
    )

    def factory(context: object) -> FunctionalEpisodeBinding:
        del context
        assert admission_order and admission_order[-1] == "preflight"
        admission_order.append("factory")
        model = _ControlledCounter()
        executor = _SysExecutor(1.0, ex_mode=_ExecutionType.HLA_TIME)
        executor.register_entity(model)
        executor.insert_input_port("action")
        executor.coupling_relation(None, "action", model, "action")
        admission_order.append("semantic-step")
        executor.step(0.0)  # activate waiting entities and seed request times
        built.append(model)
        return FunctionalEpisodeBinding(
            executor=executor,
            apply_action_fn=lambda ex, action: ex.insert_external_event(
                "action", action, scheduled_time=1.0
            ),
            observe_fn=lambda _ex, _events: model.value,
            reward_fn=lambda step: float(step.observation - step.previous_observation),
        )

    policy = ExecutorQualificationPolicy(
        semantic_evidence=pinned_semantic_evidence,
        required_semantics=(
            ExecutorSemanticCapability.CONFLUENT_TRANSITION,
            ExecutorSemanticCapability.ZERO_TIME_CASCADE,
        ),
    )
    env = PyJevSimEnv(
        factory,
        boundary=FixedDeltaBoundary(1.0),
        executor_qualification=policy,
        require_claim_grade=True,
    )
    assert policy.claim_grade is True
    observation, info = env.reset(seed=1516)
    assert observation == 0
    assert info["logical_time"] == 0.0
    assert info["executor_qualified"] is True
    assert info["executor_qualification_policy_id"] == policy.policy_id
    assert admission_order[:3] == ["preflight", "factory", "semantic-step"]

    observation, reward, terminated, truncated, info = env.step(5)
    assert observation == 6  # default confluent order: internal (+1), external (+5)
    assert reward == 6.0
    assert (terminated, truncated) == (False, False)
    assert info["logical_time"] == 1.0
    assert built[0].confluent_calls == 1
    assert built[0].confluent_model_times == [0.0]

    first_model = built[0]
    env.reset(seed=1516)
    assert built[1] is not first_model
    assert built[1].value == 0
    env.close()


def test_real_executor_drains_zero_time_internal_cascade_in_one_grant() -> None:
    seed = _OneShotEmitter()
    first = _CascadeAtomic("first")
    second = _CascadeAtomic("second")
    third = _CascadeAtomic("third")
    executor = _setup_hla(
        seed,
        first,
        second,
        third,
        couplings=(
            (seed, "out", first, "in"),
            (first, "out", second, "in"),
            (second, "out", third, "in"),
        ),
    )

    executor.step(1.0)

    for model in (first, second, third):
        transitions = (
            model.internal_calls + model.external_calls + model.confluent_calls
        )
        assert transitions >= 2, f"zero-time cascade stopped at {model.get_name()}"
    assert executor.get_global_time() == 1.0


def test_driver_preserves_multi_output_bag_duplicates_and_order() -> None:
    emitter = _MultiOutputEmitter()
    executor = _setup_hla(emitter)
    executor.insert_output_port("out")
    executor.coupling_relation(emitter, "out", None, "out")
    driver = ExecutorDriver(executor)

    step = driver.advance(FixedDeltaBoundary(1.0))

    assert step.external_events == (
        (
            0,
            {
                "source": "multi-output",
                "destination": "out",
                "message_time": -1,
                "payload": ("first",),
            },
        ),
        (
            0,
            {
                "source": "multi-output",
                "destination": "out",
                "message_time": -1,
                "payload": ("second",),
            },
        ),
        (
            0,
            {
                "source": "multi-output",
                "destination": "out",
                "message_time": -1,
                "payload": ("second",),
            },
        ),
    )
    assert isinstance(step.external_events, tuple)


def test_same_time_external_messages_keep_insertion_order() -> None:
    receiver = _OrderedReceiver()
    executor = _setup_hla(receiver)
    executor.insert_input_port("in")
    executor.coupling_relation(None, "in", receiver, "in")
    for payload in ("first", "second", "third"):
        executor.insert_external_event("in", payload, scheduled_time=1.0)

    executor.step(1.0)

    assert receiver.received == ["first", "second", "third"]


def test_fanout_exposes_shared_message_reference_without_mutation_isolation() -> None:
    emitter = _OneShotEmitter()
    left = _OrderedReceiver("left")
    right = _OrderedReceiver("right")
    executor = _setup_hla(
        emitter,
        left,
        right,
        couplings=(
            (emitter, "out", left, "in"),
            (emitter, "out", right, "in"),
        ),
    )

    executor.step(0.0)

    assert left.messages[0] is right.messages[0]
    left.messages[0].retrieve().append("mutated-after-delivery")
    assert right.messages[0].retrieve() == ["seed", "mutated-after-delivery"]


def test_callback_clock_probe_records_supported_and_limited_time_views() -> None:
    executor = _SysExecutor(1.0, ex_mode=_ExecutionType.HLA_TIME)
    probe = _ClockProbe(executor)
    executor.register_entity(probe)
    executor.init_sim()

    executor.step(10.0)

    assert probe.callbacks == [
        ("output", 3.0, 0.0),
        ("transition", 3.0, 0.0),
    ]
    assert probe.global_time == 3.0
    assert executor.global_time == 10.0


def test_same_time_model_order_has_no_qualified_total_order() -> None:
    left = _OrderedReceiver("left")
    right = _OrderedReceiver("right")
    executor = _setup_hla(left, right)
    executor.create_entity()
    left_executor = executor.product_port_map[left]
    right_executor = executor.product_port_map[right]

    bucket = executor.min_schedule_item._mapped[float("inf")]
    assert isinstance(bucket, set)
    assert left_executor in bucket
    assert right_executor in bucket


def test_capability_gate_accepts_observed_core_and_rejects_upstream_limits(
    pinned_semantic_evidence: ExecutorSemanticEvidence,
) -> None:
    executor = _SysExecutor(1.0, ex_mode=_ExecutionType.HLA_TIME)
    driver = ExecutorDriver(
        executor,
        semantic_evidence=pinned_semantic_evidence,
        required_semantics=(
            ExecutorSemanticCapability.CONFLUENT_TRANSITION,
            ExecutorSemanticCapability.ZERO_TIME_CASCADE,
            ExecutorSemanticCapability.MULTI_OUTPUT_BAG,
            ExecutorSemanticRequirement(
                ExecutorSemanticCapability.SAME_TIME_MESSAGE_ORDERING,
                "insertion order for one receiver/input port at one timestamp",
            ),
            ExecutorSemanticCapability.EXECUTOR_CALLBACK_TIME,
        ),
    )
    assert pinned_semantic_evidence.scope(
        ExecutorSemanticCapability.SAME_TIME_MESSAGE_ORDERING
    ) == "insertion order for one receiver/input port at one timestamp"
    with pytest.raises(ExecutorContractError, match="exact scope must be requested"):
        driver.require_semantics(
            ExecutorSemanticCapability.SAME_TIME_MESSAGE_ORDERING
        )

    with pytest.raises(
        ExecutorContractError,
        match="same_time_model_ordering: ScheduleQueue uses unordered set buckets",
    ):
        driver.require_semantics(
            ExecutorSemanticCapability.SAME_TIME_MODEL_ORDERING,
            ExecutorSemanticCapability.MESSAGE_MUTATION_ISOLATION,
            ExecutorSemanticCapability.MODEL_CALLBACK_TIME,
        )


def test_controlled_pinned_profile_is_trusted_without_caller_override(
    pinned_semantic_evidence: ExecutorSemanticEvidence,
) -> None:
    driver = ExecutorDriver(
        _SysExecutor(1.0, ex_mode=_ExecutionType.HLA_TIME),
        semantic_evidence=pinned_semantic_evidence,
        required_semantics=(ExecutorSemanticCapability.EXECUTOR_CALLBACK_TIME,),
    )
    assert driver.semantic_evidence is pinned_semantic_evidence


def _run_wrapped_noncommutative(
    evidence: ExecutorSemanticEvidence,
    actions: tuple[int, ...],
    *,
    reversed_order: bool = False,
    repetitions: int = 1,
) -> list[dict[str, object]]:
    # Imported only after the autouse real-runtime source gate. The helper's
    # direct route does not import or call any framework component.
    from .rl_direct_semantics_oracle import build_noncommutative

    built: list[Any] = []
    views: list[Any] = []

    def reward(step: Any) -> float:
        views.append(step)
        return float(step.observation - step.previous_observation)

    def apply_action(executor: Any, action: Any) -> None:
        for payload in action:
            executor.insert_external_event("action", payload, scheduled_time=1.0)

    def factory(context: Any) -> FunctionalEpisodeBinding:
        assert context.seed == 1516
        executor, model = build_noncommutative(reversed_order=reversed_order)
        built.append(model)
        return FunctionalEpisodeBinding(
            executor=executor,
            apply_action_fn=apply_action,
            observe_fn=lambda _ex, _events: model.value,
            reward_fn=reward,
            initialize_fn=lambda ex: ex.step(0.0),
        )

    env = PyJevSimEnv(
        factory,
        boundary=FixedDeltaBoundary(1.0),
        executor_qualification=ExecutorQualificationPolicy(
            semantic_evidence=evidence,
            required_semantics=(
                ExecutorSemanticCapability.CONFLUENT_TRANSITION,
                ExecutorSemanticCapability.EXECUTOR_CALLBACK_TIME,
            ),
        ),
        require_claim_grade=True,
    )
    projections: list[dict[str, object]] = []
    try:
        for _ in range(repetitions):
            initial, _info = env.reset(seed=1516)
            assert built[-1].trace == []
            assert all(model is not built[-1] for model in built[:-1])
            observation, value, terminated, truncated, info = env.step(actions)
            view = views[-1]
            assert info["logical_time"] == view.logical_time
            projections.append({
                "action": view.action,
                "initial": initial,
                "observation": observation,
                "reward": value,
                "flags": (terminated, truncated),
                "times": (view.previous_logical_time, view.logical_time),
                "trace": tuple(built[-1].trace),
                "outputs": tuple(
                    (
                        float(instant),
                        event["source"],
                        event["destination"],
                        event["message_time"],
                        tuple(event["payload"]),
                    )
                    for instant, event in view.external_events
                ),
            })
        return projections
    finally:
        env.close()


def test_noncommutative_confluent_direct_and_wrapper_match_hand_oracle(
    pinned_semantic_evidence: ExecutorSemanticEvidence,
) -> None:
    from .rl_direct_semantics_oracle import (
        assert_single_collision_oracle,
        run_direct_noncommutative,
    )

    direct = run_direct_noncommutative((3,))
    wrapped = _run_wrapped_noncommutative(pinned_semantic_evidence, (3,))[0]

    # Both routes must independently satisfy literal x1 -> output1 -> 2 -> 5.
    assert_single_collision_oracle(direct)
    assert_single_collision_oracle(wrapped)
    assert direct == wrapped


@pytest.mark.parametrize("route", ["direct", "wrapper"])
def test_noncommutative_oracle_rejects_reversed_test_mutant(
    route: str,
    pinned_semantic_evidence: ExecutorSemanticEvidence,
) -> None:
    from .rl_direct_semantics_oracle import (
        assert_single_collision_oracle,
        run_direct_noncommutative,
    )

    if route == "direct":
        mutant = run_direct_noncommutative((3,), reversed_order=True)
    else:
        mutant = _run_wrapped_noncommutative(
            pinned_semantic_evidence, (3,), reversed_order=True
        )[0]

    assert mutant["observation"] == 8  # (1 + 3) * 2, not 1 * 2 + 3.
    assert mutant["outputs"] == ((1.0, "noncommutative-probe", "out", -1, (1,)),)
    assert mutant["trace"] == (
        ("output", 1.0, 1, 1),
        ("external", 1.0, 1, 4),
        ("internal", 1.0, 4, 8),
    )
    with pytest.raises(AssertionError):
        assert_single_collision_oracle(mutant)


def test_noncommutative_same_time_bag_and_reset_preserve_hand_trace(
    pinned_semantic_evidence: ExecutorSemanticEvidence,
) -> None:
    from .rl_direct_semantics_oracle import (
        assert_bag_collision_oracle,
        run_direct_noncommutative,
    )

    direct = run_direct_noncommutative((3, -1, 3))
    assert_bag_collision_oracle(direct)
    wrapped = _run_wrapped_noncommutative(
        pinned_semantic_evidence, (3, -1, 3), repetitions=2
    )
    for projection in wrapped:
        assert_bag_collision_oracle(projection)
        assert projection == direct


def test_two_event_clock_direct_and_wrapper_keep_three_time_views_distinct(
    pinned_semantic_evidence: ExecutorSemanticEvidence,
) -> None:
    from .rl_direct_semantics_oracle import (
        assert_two_event_clock_oracle,
        build_clock_probe,
        run_direct_clock_probe,
    )

    direct = run_direct_clock_probe()
    assert_two_event_clock_oracle(direct)
    built: list[Any] = []
    views: list[Any] = []

    def reward(step: Any) -> float:
        views.append(step)
        return 0.0

    def factory(context: Any) -> FunctionalEpisodeBinding:
        del context
        executor, probe = build_clock_probe()
        built.append(probe)
        return FunctionalEpisodeBinding(
            executor=executor,
            apply_action_fn=lambda _ex, _action: None,
            observe_fn=lambda _ex, _events: probe.transitions,
            reward_fn=reward,
            initialize_fn=lambda ex: ex.step(0.0),
        )

    env = PyJevSimEnv(
        factory,
        boundary=FixedDeltaBoundary(10.0),
        executor_qualification=ExecutorQualificationPolicy(
            semantic_evidence=pinned_semantic_evidence,
            required_semantics=(ExecutorSemanticCapability.EXECUTOR_CALLBACK_TIME,),
        ),
        require_claim_grade=True,
    )
    try:
        initial, _info = env.reset(seed=1516)
        assert initial == 0
        observation, reward_value, terminated, truncated, info = env.step(None)
        assert (observation, reward_value, terminated, truncated) == (2, 0.0, False, False)
        view = views[-1]
        assert view.external_events == ()
        assert info["logical_time"] == 10.0
        wrapped = {
            "callbacks": tuple(built[0].callbacks),
            "model_time_after_step": float(built[0].global_time),
            "decision_times": (view.previous_logical_time, view.logical_time),
            "transitions": observation,
        }
        assert_two_event_clock_oracle(wrapped)
        assert wrapped == direct
    finally:
        env.close()


def test_direct_semantics_oracle_imports_no_framework_components() -> None:
    import ast

    source = Path(__file__).with_name("rl_direct_semantics_oracle.py")
    tree = ast.parse(source.read_text(encoding="utf-8"))
    imported_modules = [
        node.module or "" for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)
    ] + [
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    ]
    assert imported_modules
    assert all(not name.startswith("pyjevsim_bridge") for name in imported_modules)
