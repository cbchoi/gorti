"""Behavior tests for rebuild reset and the Gym-like RL environment."""

from __future__ import annotations

import hashlib
import struct
import sys
import threading
from collections.abc import Iterator, Mapping
from concurrent.futures import ThreadPoolExecutor
from dataclasses import FrozenInstanceError, dataclass, replace
from enum import Enum
from pathlib import Path

import pytest

from pyjevsim_bridge.rl.contracts import (
    ArraySnapshot,
    EnumSnapshot,
    EnvironmentClosedError,
    EpisodeCleanupError,
    EpisodeContext,
    EpisodeLifecycleError,
    EpisodeStateError,
    EpisodeStepError,
    ExecutorContractError,
    StepView,
    StepViewSnapshotError,
)
from pyjevsim_bridge.rl.environment import PyJevSimEnv
from pyjevsim_bridge.rl.executor import (
    PINNED_PYJEVSIM_2_1_2_PROFILE,
    ExecutorQualificationPolicy,
    ExecutorQualificationProfile,
    ExecutorSemanticCapability,
    ExecutorSemanticEvidence,
    FixedDeltaBoundary,
)


class FakeExecutor:
    def __init__(self) -> None:
        self.now = 0.0
        self.terminate_calls = 0
        self.terminated = False
        self.action: object = None

    def get_global_time(self) -> float:
        return self.now

    def get_next_event_time(self) -> float:
        return self.now + 1.0

    def insert_external_event(
        self, port: str, payload: object, scheduled_time: float = 0
    ) -> None:
        del port, scheduled_time
        self.action = payload

    def step(self, granted_time: float) -> object:
        self.now = granted_time
        return {"time": self.now, "action": self.action}

    def is_terminated(self) -> bool:
        return self.terminated

    def terminate_simulation(self) -> None:
        self.terminate_calls += 1


@dataclass
class FakeBinding:
    context: EpisodeContext

    def __post_init__(self) -> None:
        self.executor = FakeExecutor()
        self.closed = 0
        self.transitions: list[StepView] = []

    def apply_action(self, action: object) -> None:
        if not isinstance(action, int):
            raise ValueError("action must be an int")
        self.executor.insert_external_event("action", action)

    def next_decision_time(self) -> float:
        return self.executor.now + 1.0

    def observe(self, external_events: object) -> object:
        if external_events == ():
            return {"time": 0.0, "seed": self.context.seed}
        return external_events

    def reward(self, transition: StepView) -> float:
        self.transitions.append(transition)
        return float(transition.action)

    def terminated(self, transition: StepView) -> bool:
        return transition.action == 9

    def info(self, transition: StepView) -> dict[str, object]:
        return {
            "model": "fake",
            "step_id": -100,
            "logical_time": -100.0,
        }

    def close(self) -> None:
        self.closed += 1


class FakeFactory:
    def __init__(self) -> None:
        self.contexts: list[EpisodeContext] = []
        self.bindings: list[FakeBinding] = []

    def __call__(self, context: EpisodeContext) -> FakeBinding:
        self.contexts.append(context)
        binding = FakeBinding(context)
        self.bindings.append(binding)
        return binding


def _fake_qualification_policy(
    *, supported: frozenset[ExecutorSemanticCapability]
) -> ExecutorQualificationPolicy:
    module_name = FakeExecutor.__module__
    module = sys.modules[module_name]
    source = Path(module.__file__ or "").read_bytes().replace(b"\r\n", b"\n")
    capability = ExecutorSemanticCapability.ZERO_TIME_CASCADE
    profile = ExecutorQualificationProfile(
        profile_id="test_rl_environment/fake/v1",
        issuer="test-suite",
        executor_module=module_name,
        executor_qualname=FakeExecutor.__qualname__,
        implementation="contract-test",
        version="1",
        revision="test-revision",
        qualification_source="test_rl_environment",
        source_sha256=((module_name, hashlib.sha256(source).hexdigest()),),
        supported=supported,
        limitations=(
            ()
            if capability in supported
            else ((capability, "not qualified by the production policy"),)
        ),
        capability_modules=((capability, (module_name,)),),
    )
    return ExecutorQualificationPolicy(
        semantic_evidence=profile.issue(FakeExecutor),
        required_semantics=(capability,),
        additional_trusted_profiles=(profile,),
    )


def test_local_policy_applies_before_observation_but_remains_non_claim() -> None:
    factory = FakeFactory()
    observe_calls = 0

    def factory_with_observe_spy(context: EpisodeContext) -> FakeBinding:
        nonlocal observe_calls
        binding = factory(context)
        original_observe = binding.observe

        def observe(events: object) -> object:
            nonlocal observe_calls
            observe_calls += 1
            return original_observe(events)

        binding.observe = observe  # type: ignore[method-assign]
        return binding

    env = PyJevSimEnv(
        factory_with_observe_spy,
        executor_qualification=_fake_qualification_policy(
            supported=frozenset({ExecutorSemanticCapability.ZERO_TIME_CASCADE})
        ),
    )

    _observation, info = env.reset()

    assert observe_calls == 1
    assert info["executor_qualified"] is False
    assert info["executor_qualification_policy_id"].startswith(
        "executor-policy/sha256:"
    )
    env.close()


def test_environment_qualification_failure_is_typed_and_cleans_before_observe() -> None:
    factory = FakeFactory()
    observe_calls = 0

    def factory_with_observe_spy(context: EpisodeContext) -> FakeBinding:
        nonlocal observe_calls
        binding = factory(context)
        binding.executor = type("UnqualifiedFakeExecutor", (FakeExecutor,), {})()

        def observe(events: object) -> object:
            nonlocal observe_calls
            observe_calls += 1
            return events

        binding.observe = observe  # type: ignore[method-assign]
        return binding

    env = PyJevSimEnv(
        factory_with_observe_spy,
        run_id="qualified-run",
        executor_qualification=_fake_qualification_policy(
            supported=frozenset({ExecutorSemanticCapability.ZERO_TIME_CASCADE})
        ),
    )

    with pytest.raises(EpisodeLifecycleError) as failure:
        env.reset()

    binding = factory.bindings[0]
    assert failure.value.phase == "reset.executor_qualification"
    assert failure.value.completion_boundary == "pre-episode"
    assert isinstance(failure.value.causes[0], ExecutorContractError)
    assert "type mismatch" in str(failure.value.causes[0])
    assert observe_calls == 0
    assert binding.executor.terminate_calls == 1
    assert binding.closed == 1


def test_qualification_preflight_rejects_before_factory_mutation() -> None:
    factory = FakeFactory()
    env = PyJevSimEnv(
        factory,
        executor_qualification=_fake_qualification_policy(supported=frozenset()),
    )

    with pytest.raises(EpisodeLifecycleError) as failure:
        env.reset()

    assert failure.value.phase == "reset.executor_qualification_preflight"
    assert "not qualified by the production policy" in str(failure.value.causes[0])
    assert factory.bindings == []


def test_environment_none_policy_is_explicit_non_claim_mode() -> None:
    env = PyJevSimEnv(FakeFactory(), executor_qualification=None)

    _observation, info = env.reset()

    assert info["executor_qualified"] is False
    assert info["executor_qualification_policy_id"] is None
    env.close()


def test_claim_grade_mode_rejects_none_and_self_issued_policy() -> None:
    local_policy = _fake_qualification_policy(
        supported=frozenset({ExecutorSemanticCapability.ZERO_TIME_CASCADE})
    )
    assert local_policy.claim_grade is False

    with pytest.raises(ValueError, match="controlled pinned"):
        PyJevSimEnv(FakeFactory(), require_claim_grade=True)
    with pytest.raises(ValueError, match="controlled pinned"):
        PyJevSimEnv(
            FakeFactory(),
            executor_qualification=local_policy,
            require_claim_grade=True,
        )


def test_claim_grade_mode_rejects_value_equal_profile_clone_before_factory() -> None:
    factory = FakeFactory()
    cloned_profile = replace(PINNED_PYJEVSIM_2_1_2_PROFILE)
    cloned_policy = ExecutorQualificationPolicy(
        semantic_evidence=ExecutorSemanticEvidence(object, cloned_profile),
        required_semantics=(ExecutorSemanticCapability.ZERO_TIME_CASCADE,),
    )
    assert cloned_policy.claim_grade is False

    with pytest.raises(ValueError, match="controlled pinned"):
        PyJevSimEnv(
            factory,
            executor_qualification=cloned_policy,
            require_claim_grade=True,
        )

    assert factory.bindings == []


def test_qualification_cleanup_failure_retains_both_resources_for_retry() -> None:
    factory = FakeFactory()

    def factory_with_failed_cleanup(context: EpisodeContext) -> FakeBinding:
        binding = factory(context)
        binding.executor = type("UnqualifiedFakeExecutor", (FakeExecutor,), {})()

        def fail_executor_cleanup() -> None:
            raise RuntimeError("executor qualification cleanup failed")

        def fail_binding_cleanup() -> None:
            raise RuntimeError("binding qualification cleanup failed")

        binding.executor.terminate_simulation = fail_executor_cleanup  # type: ignore[method-assign]
        binding.close = fail_binding_cleanup  # type: ignore[method-assign]
        return binding

    env = PyJevSimEnv(
        factory_with_failed_cleanup,
        executor_qualification=_fake_qualification_policy(
            supported=frozenset({ExecutorSemanticCapability.ZERO_TIME_CASCADE})
        ),
    )

    with pytest.raises(EpisodeCleanupError) as failure:
        env.reset()

    assert failure.value.phase == "reset.cleanup_failed_initialization"
    assert failure.value.completion_boundary == (
        "executor_qualification:cleanup-incomplete"
    )
    assert failure.value.failed_resources == ("executor", "binding")
    assert [str(cause) for cause in failure.value.causes] == [
        "executor semantic evidence type mismatch: evidence was issued for "
        f"{FakeExecutor.__module__}.FakeExecutor",
        "executor qualification cleanup failed",
        "binding qualification cleanup failed",
    ]

    binding = factory.bindings[0]
    binding.executor.terminate_simulation = lambda: None  # type: ignore[method-assign]
    binding.close = lambda: None  # type: ignore[method-assign]
    env.close()


def test_reset_rebuilds_executor_and_records_episode_provenance() -> None:
    factory = FakeFactory()
    env = PyJevSimEnv(factory, instance_id="worker-2", run_id="run-a")
    first_observation, first_info = env.reset(seed=41, options={"difficulty": 2})
    first = factory.bindings[0]
    second_observation, second_info = env.reset(seed=42)

    assert first_observation == {"time": 0.0, "seed": 41}
    assert second_observation == {"time": 0.0, "seed": 42}
    assert first_info["episode_id"] == "worker-2:episode-1"
    assert second_info["episode_id"] == "worker-2:episode-2"
    assert second_info["run_id"] == "run-a"
    assert factory.bindings[0] is not factory.bindings[1]
    assert first.executor.terminate_calls == 1
    assert first.closed == 1
    assert factory.contexts[0].options["difficulty"] == 2
    env.close()


def test_reset_options_materialization_failure_has_typed_metadata() -> None:
    class ExplodingOptions(Mapping[str, object]):
        def __getitem__(self, key: str) -> object:
            raise KeyError(key)

        def __iter__(self) -> Iterator[str]:
            raise RuntimeError("options iteration failed")

        def __len__(self) -> int:
            return 1

    factory = FakeFactory()
    env = PyJevSimEnv(
        factory,
        instance_id="options-worker",
        run_id="options-run",
        plugin_version="options-plugin",
    )
    with pytest.raises(EpisodeLifecycleError) as failure:
        env.reset(seed=12, options=ExplodingOptions())

    assert type(failure.value) is EpisodeLifecycleError
    assert failure.value.phase == "reset.options_materialization"
    assert failure.value.completion_boundary == "pre-episode"
    assert failure.value.run_id == "options-run"
    assert failure.value.instance_id == "options-worker"
    assert failure.value.episode_id == "options-worker:episode-1"
    assert failure.value.step_id == 0
    assert failure.value.logical_time is None
    assert failure.value.recoverable is True
    assert failure.value.plugin_version == "options-plugin"
    assert failure.value.failed_resources == ()
    assert [str(error) for error in failure.value.causes] == [
        "options iteration failed"
    ]
    assert factory.contexts == []

    observation, _ = env.reset(seed=13, options={"valid": True})
    assert observation == {"time": 0.0, "seed": 13}
    assert factory.contexts[0].episode_id == "options-worker:episode-2"
    env.close()


def test_step_returns_gym_five_tuple_and_authoritative_provenance() -> None:
    factory = FakeFactory()
    env = PyJevSimEnv(
        factory,
        instance_id="env-7",
        boundary=FixedDeltaBoundary(0.25),
        run_id="run-z",
    )
    env.reset(seed=8)
    observation, reward, terminated, truncated, info = env.step(3)

    assert observation == {"time": 0.25, "action": 3}
    assert reward == 3.0
    assert terminated is False
    assert truncated is False
    assert info == {
        "model": "fake",
        "run_id": "run-z",
        "episode_id": "env-7:episode-1",
        "instance_id": "env-7",
        "step_id": 1,
        "logical_time": 0.25,
        "seed": 8,
        "executor_qualified": False,
        "executor_qualification_policy_id": None,
    }
    transition = factory.bindings[0].transitions[0]
    assert transition.previous_logical_time == 0.0
    assert transition.previous_observation == {"time": 0.0, "seed": 8}
    env.close()


def test_step_after_termination_requires_reset() -> None:
    env = PyJevSimEnv(FakeFactory())
    env.reset()
    _, _, terminated, truncated, _ = env.step(9)
    assert terminated is True
    assert truncated is False
    with pytest.raises(EpisodeStateError, match="reset required"):
        env.step(1)
    env.reset()
    assert env.step(1)[2:4] == (False, False)
    env.close()


def test_max_steps_sets_truncated_and_blocks_further_steps() -> None:
    env = PyJevSimEnv(FakeFactory(), max_steps=1)
    env.reset()
    assert env.step(1)[2:4] == (False, True)
    with pytest.raises(EpisodeStateError, match="reset required"):
        env.step(1)
    env.close()


def test_step_requires_reset_and_valid_action_is_delegated() -> None:
    env = PyJevSimEnv(
        FakeFactory(), run_id="run-step", plugin_version="plugin-step"
    )
    with pytest.raises(EpisodeStateError, match="reset must be called"):
        env.step(1)
    env.reset()
    with pytest.raises(EpisodeStepError, match="action must be an int") as failure:
        env.step("invalid")
    assert failure.value.phase == "apply_action"
    assert failure.value.completion_boundary == "pre-commit"
    assert failure.value.run_id == "run-step"
    assert failure.value.instance_id == "env-0"
    assert failure.value.episode_id == "env-0:episode-1"
    assert failure.value.step_id == 1
    assert failure.value.logical_time == 0.0
    assert failure.value.recoverable is False
    assert failure.value.plugin_version == "plugin-step"
    assert [str(error) for error in failure.value.causes] == [
        "action must be an int"
    ]
    env.close()


def test_pre_step_clock_failure_is_typed_before_action_callback() -> None:
    factory = FakeFactory()
    env = PyJevSimEnv(
        factory,
        instance_id="clock-worker",
        run_id="clock-run",
        plugin_version="clock-plugin",
    )
    env.reset()
    binding = factory.bindings[0]

    def fail_clock() -> float:
        raise RuntimeError("clock read failed")

    binding.executor.get_global_time = fail_clock  # type: ignore[method-assign]
    with pytest.raises(EpisodeStepError, match="clock read failed") as failure:
        env.step(1)
    assert failure.value.phase == "pre_step_clock"
    assert failure.value.completion_boundary == "pre-commit"
    assert failure.value.run_id == "clock-run"
    assert failure.value.instance_id == "clock-worker"
    assert failure.value.episode_id == "clock-worker:episode-1"
    assert failure.value.step_id == 1
    assert failure.value.logical_time is None
    assert failure.value.recoverable is False
    assert failure.value.plugin_version == "clock-plugin"
    assert [str(error) for error in failure.value.causes] == [
        "clock read failed"
    ]
    assert binding.executor.action is None
    with pytest.raises(EpisodeStateError, match="episode failed"):
        env.step(1)
    env.close()


def test_close_is_idempotent_and_rejects_future_operations() -> None:
    factory = FakeFactory()
    env = PyJevSimEnv(factory)
    env.reset()
    binding = factory.bindings[0]
    env.close()
    env.close()
    assert binding.closed == 1
    assert binding.executor.terminate_calls == 1
    with pytest.raises(EnvironmentClosedError, match="closed"):
        env.reset()
    with pytest.raises(EnvironmentClosedError, match="closed"):
        env.step(1)


def test_concurrent_close_serializes_cleanup_exactly_once() -> None:
    factory = FakeFactory()
    env = PyJevSimEnv(factory)
    env.reset()
    binding = factory.bindings[0]
    terminate_started = threading.Event()
    release_terminate = threading.Event()
    second_started = threading.Event()
    terminate_calls = 0

    def blocking_terminate() -> None:
        nonlocal terminate_calls
        terminate_calls += 1
        terminate_started.set()
        if not release_terminate.wait(timeout=3):
            raise TimeoutError("test did not release termination")

    def second_close() -> None:
        second_started.set()
        env.close()

    binding.executor.terminate_simulation = blocking_terminate  # type: ignore[method-assign]
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(env.close)
        assert terminate_started.wait(timeout=3)
        second = pool.submit(second_close)
        assert second_started.wait(timeout=3)
        release_terminate.set()
        first.result(timeout=3)
        second.result(timeout=3)

    assert terminate_calls == 1
    assert binding.closed == 1


def test_reentrant_close_from_cleanup_callbacks_does_not_repeat_resources() -> None:
    factory = FakeFactory()
    env = PyJevSimEnv(factory)
    env.reset()
    binding = factory.bindings[0]
    terminate_calls = 0
    binding_close_calls = 0

    def reentrant_terminate() -> None:
        nonlocal terminate_calls
        terminate_calls += 1
        env.close()

    def reentrant_binding_close() -> None:
        nonlocal binding_close_calls
        binding_close_calls += 1
        env.close()

    binding.executor.terminate_simulation = reentrant_terminate  # type: ignore[method-assign]
    binding.close = reentrant_binding_close  # type: ignore[method-assign]
    env.close()
    env.close()

    assert terminate_calls == 1
    assert binding_close_calls == 1
    with pytest.raises(EnvironmentClosedError):
        env.reset()


def test_reentrant_close_during_reset_cleanup_prevents_rebuild() -> None:
    factory = FakeFactory()
    env = PyJevSimEnv(factory)
    env.reset()
    binding = factory.bindings[0]
    terminate_calls = 0
    binding_close_calls = 0

    def close_from_executor_cleanup() -> None:
        nonlocal terminate_calls
        terminate_calls += 1
        env.close()

    def close_from_binding_cleanup() -> None:
        nonlocal binding_close_calls
        binding_close_calls += 1
        env.close()

    binding.executor.terminate_simulation = close_from_executor_cleanup  # type: ignore[method-assign]
    binding.close = close_from_binding_cleanup  # type: ignore[method-assign]

    with pytest.raises(
        EnvironmentClosedError, match="closed during reset cleanup"
    ):
        env.reset()

    assert terminate_calls == 1
    assert binding_close_calls == 1
    assert len(factory.bindings) == 1
    with pytest.raises(EnvironmentClosedError):
        env.reset()


@pytest.mark.parametrize("close_phase", ["factory", "observation", "time"])
def test_reentrant_close_during_reset_construction_cleans_without_publish(
    close_phase: str,
) -> None:
    bindings: list[FakeBinding] = []
    env: PyJevSimEnv

    def factory(context: EpisodeContext) -> FakeBinding:
        binding = FakeBinding(context)
        bindings.append(binding)
        if close_phase == "factory":
            env.close()
        elif close_phase == "observation":
            original_observe = binding.observe

            def close_then_observe(external_events: object) -> object:
                env.close()
                return original_observe(external_events)

            binding.observe = close_then_observe  # type: ignore[method-assign]
        else:
            original_clock = binding.executor.get_global_time

            def close_then_read_time() -> float:
                env.close()
                return original_clock()

            binding.executor.get_global_time = close_then_read_time  # type: ignore[method-assign]
        return binding

    env = PyJevSimEnv(factory)
    with pytest.raises(
        EnvironmentClosedError, match="closed during reset construction"
    ):
        env.reset()

    binding = bindings[0]
    assert binding.executor.terminate_calls == 1
    assert binding.closed == 1
    assert env._driver is None  # noqa: SLF001
    assert env._binding is None  # noqa: SLF001

    env.close()
    assert binding.executor.terminate_calls == 1
    assert binding.closed == 1


def test_post_advance_failure_requires_rebuild_reset() -> None:
    factory = FakeFactory()
    env = PyJevSimEnv(factory)
    env.reset()
    binding = factory.bindings[0]

    def broken_observe(external_events: object) -> object:
        del external_events
        raise RuntimeError("observation failed after commit")

    binding.observe = broken_observe  # type: ignore[method-assign]
    with pytest.raises(EpisodeStepError, match="observation failed") as failure:
        env.step(1)
    assert failure.value.phase == "observe"
    assert failure.value.completion_boundary == "committed"
    assert failure.value.logical_time == 1.0
    with pytest.raises(EpisodeStateError, match="episode failed"):
        env.step(1)

    env.reset()
    assert factory.bindings[1] is not binding
    assert env.step(1)[1] == 1.0
    env.close()


def test_executor_raise_after_possible_commit_reports_unknown_boundary() -> None:
    factory = FakeFactory()
    env = PyJevSimEnv(factory, boundary=FixedDeltaBoundary(1.0))
    env.reset()
    executor = factory.bindings[0].executor

    def commit_then_raise(granted_time: float) -> object:
        executor.now = granted_time
        raise RuntimeError("executor raised after committing time")

    executor.step = commit_then_raise  # type: ignore[method-assign]
    with pytest.raises(EpisodeStepError) as failure:
        env.step(1)

    assert failure.value.phase == "executor_advance"
    assert failure.value.completion_boundary == "commit-unknown"
    assert failure.value.logical_time == 1.0
    assert [str(error) for error in failure.value.causes] == [
        "executor raised after committing time"
    ]
    env.close()


def test_step_view_deeply_snapshots_plugin_inputs() -> None:
    factory = FakeFactory()
    env = PyJevSimEnv(factory)
    env.reset()
    tuple_key = ("channel", 2)
    action = {1: {"values": [1]}, tuple_key: "secondary"}
    binding = factory.bindings[0]
    binding.apply_action = lambda value: binding.executor.insert_external_event(  # type: ignore[method-assign]
        "action", value
    )
    binding.reward = lambda transition: 0.0  # type: ignore[method-assign]
    captured: list[StepView] = []
    binding.info = lambda view: captured.append(view) or {}  # type: ignore[method-assign]

    env.step(action)
    action[1]["values"][0] = 99  # type: ignore[index]
    assert list(captured[0].action) == [1, tuple_key]  # type: ignore[arg-type]
    assert captured[0].action[1]["values"][0] == 1  # type: ignore[index]
    with pytest.raises(TypeError):
        captured[0].observation["time"] = -1  # type: ignore[index]
    with pytest.raises(TypeError):
        captured[0].action[1]["values"] = ()  # type: ignore[index]
    env.close()


def test_step_view_canonicalizes_enum_keys_and_rejects_mutable_custom_keys() -> None:
    class Channel(Enum):
        PRIMARY = "primary"

    class MutableKey:
        def __init__(self) -> None:
            self.value = 1

        def __hash__(self) -> int:
            return 1

    accepted = StepView(
        episode_id="episode-1",
        instance_id="env-1",
        step_id=1,
        previous_logical_time=0.0,
        logical_time=1.0,
        action={Channel.PRIMARY: 1},
        previous_observation=None,
        observation=None,
        external_events=(),
    )
    frozen_channel = EnumSnapshot(
        enum_type=f"{Channel.__module__}.{Channel.__qualname__}",
        name="PRIMARY",
        value="primary",
    )
    assert isinstance(accepted.action, Mapping)
    assert accepted.action[frozen_channel] == 1
    assert Channel.PRIMARY not in accepted.action

    with pytest.raises(StepViewSnapshotError, match="mapping key") as failure:
        StepView(
            episode_id="episode-1",
            instance_id="env-1",
            step_id=1,
            previous_logical_time=0.0,
            logical_time=1.0,
            action={MutableKey(): 1},
            previous_observation=None,
            observation=None,
            external_events=(),
        )
    assert failure.value.path == "action.key[0]"
    assert failure.value.value_type.endswith("MutableKey")


def test_step_view_enum_snapshot_isolated_from_value_and_member_sidecars() -> None:
    class MutableChannel(Enum):
        PRIMARY = ["primary"]

    MutableChannel.PRIMARY.sidecar = ["original"]  # type: ignore[attr-defined]
    view = StepView(
        episode_id="episode-1",
        instance_id="env-1",
        step_id=1,
        previous_logical_time=0.0,
        logical_time=1.0,
        action=MutableChannel.PRIMARY,
        previous_observation=None,
        observation=None,
        external_events=(),
    )
    assert view.action == EnumSnapshot(
        enum_type=f"{MutableChannel.__module__}.{MutableChannel.__qualname__}",
        name="PRIMARY",
        value=("primary",),
    )

    MutableChannel.PRIMARY.value.append("mutated")
    MutableChannel.PRIMARY.sidecar.append("mutated")  # type: ignore[attr-defined]
    assert isinstance(view.action, EnumSnapshot)
    assert view.action.value == ("primary",)


def test_step_view_canonicalizes_scalar_and_snapshot_subclasses() -> None:
    class StatefulInt(int):
        def __new__(cls, value: int) -> StatefulInt:
            instance = super().__new__(cls, value)
            instance.sidecar = ["original"]
            return instance

    class StatefulStr(str):
        def __new__(cls, value: str) -> StatefulStr:
            instance = super().__new__(cls, value)
            instance.sidecar = ["original"]
            return instance

    class StatefulArraySnapshot(ArraySnapshot):
        __slots__ = ("sidecar",)

        def __init__(self) -> None:
            super().__init__(dtype="u1", shape=(1,), data=b"\x01")
            object.__setattr__(self, "sidecar", ["original"])

    class StatefulEnumSnapshot(EnumSnapshot):
        __slots__ = ("sidecar",)

        def __init__(self) -> None:
            super().__init__(enum_type="example.Channel", name="A", value=1)
            object.__setattr__(self, "sidecar", ["original"])

    key = StatefulInt(3)
    scalar = StatefulStr("value")
    array = StatefulArraySnapshot()
    enum = StatefulEnumSnapshot()
    view = StepView(
        episode_id="episode-1",
        instance_id="env-1",
        step_id=1,
        previous_logical_time=0.0,
        logical_time=1.0,
        action={key: (scalar, array, enum)},
        previous_observation=None,
        observation=None,
        external_events=(),
    )
    assert isinstance(view.action, Mapping)
    frozen_key = next(iter(view.action))
    frozen_scalar, frozen_array, frozen_enum = view.action[frozen_key]
    assert type(frozen_key) is int
    assert type(frozen_scalar) is str
    assert type(frozen_array) is ArraySnapshot
    assert type(frozen_enum) is EnumSnapshot

    key.sidecar.append("mutated")
    scalar.sidecar.append("mutated")
    array.sidecar.append("mutated")
    enum.sidecar.append("mutated")
    assert not hasattr(frozen_array, "sidecar")
    assert not hasattr(frozen_enum, "sidecar")


def test_enum_value_scalar_subclass_is_canonicalized_without_sidecar() -> None:
    class StatefulStr(str):
        def __new__(cls, value: str) -> StatefulStr:
            instance = super().__new__(cls, value)
            instance.sidecar = ["original"]
            return instance

    source = StatefulStr("primary")

    class Channel(Enum):
        PRIMARY = source

    view = StepView(
        episode_id="episode-1",
        instance_id="env-1",
        step_id=1,
        previous_logical_time=0.0,
        logical_time=1.0,
        action=Channel.PRIMARY,
        previous_observation=None,
        observation=None,
        external_events=(),
    )
    source.sidecar.append("mutated")
    assert isinstance(view.action, EnumSnapshot)
    assert type(view.action.value) is str
    assert view.action.value == "primary"


def test_step_view_rejects_canonical_mapping_key_collisions() -> None:
    class Channel(Enum):
        PRIMARY = "primary"

    enum_key = EnumSnapshot(
        enum_type=f"{Channel.__module__}.{Channel.__qualname__}",
        name="PRIMARY",
        value="primary",
    )

    class IdentityStr(str):
        __hash__ = object.__hash__

        def __eq__(self, other: object) -> bool:
            return self is other

    class IdentityArraySnapshot(ArraySnapshot):
        __slots__ = ()
        __hash__ = object.__hash__

        def __eq__(self, other: object) -> bool:
            return self is other

    array_subclass = IdentityArraySnapshot(
        dtype="u1", shape=(1,), data=b"\x01"
    )
    array_base = ArraySnapshot(dtype="u1", shape=(1,), data=b"\x01")
    collision_cases = (
        {Channel.PRIMARY: 1, enum_key: 2},
        {IdentityStr("same"): 1, "same": 2},
        {array_subclass: 1, array_base: 2},
    )
    for mapping in collision_cases:
        assert len(mapping) == 2
        with pytest.raises(
            StepViewSnapshotError, match="canonical mapping key collision"
        ) as failure:
            StepView(
                episode_id="episode-1",
                instance_id="env-1",
                step_id=1,
                previous_logical_time=0.0,
                logical_time=1.0,
                action=mapping,
                previous_observation=None,
                observation=None,
                external_events=(),
            )
        assert failure.value.path == "action.key[1]"


def test_step_view_rejects_canonical_set_and_frozenset_key_collisions() -> None:
    class IdentityStr(str):
        __hash__ = object.__hash__

        def __eq__(self, other: object) -> bool:
            return self is other

    identity = IdentityStr("same")
    source_set = {identity, "same"}
    assert len(source_set) == 2

    with pytest.raises(
        StepViewSnapshotError, match="canonical set element collision"
    ) as value_failure:
        StepView(
            episode_id="episode-1",
            instance_id="env-1",
            step_id=1,
            previous_logical_time=0.0,
            logical_time=1.0,
            action=source_set,
            previous_observation=None,
            observation=None,
            external_events=(),
        )
    assert value_failure.value.path.startswith("action{item[")

    source_key = frozenset(source_set)
    with pytest.raises(
        StepViewSnapshotError, match="canonical frozenset key collision"
    ) as key_failure:
        StepView(
            episode_id="episode-1",
            instance_id="env-1",
            step_id=1,
            previous_logical_time=0.0,
            logical_time=1.0,
            action={source_key: 1},
            previous_observation=None,
            observation=None,
            external_events=(),
        )
    assert key_failure.value.path.startswith("action.key[0]{item[")


def test_snapshot_subclass_reconstruction_failure_is_typed() -> None:
    class BrokenArraySnapshot(ArraySnapshot):
        __slots__ = ("_broken",)

        def __init__(self) -> None:
            object.__setattr__(self, "_broken", False)
            super().__init__(dtype="u1", shape=(1,), data=b"\x01")
            object.__setattr__(self, "_broken", True)

        def __getattribute__(self, name: str) -> object:
            if name == "dtype" and object.__getattribute__(self, "_broken"):
                raise RuntimeError("broken snapshot attribute")
            return super().__getattribute__(name)

    with pytest.raises(
        StepViewSnapshotError, match="snapshot reconstruction failed"
    ) as failure:
        StepView(
            episode_id="episode-1",
            instance_id="env-1",
            step_id=1,
            previous_logical_time=0.0,
            logical_time=1.0,
            action=BrokenArraySnapshot(),
            previous_observation=None,
            observation=None,
            external_events=(),
        )
    assert failure.value.path == "action"
    assert failure.value.value_type.endswith("BrokenArraySnapshot")


def test_step_view_rejects_mutable_leaf_and_canonicalizes_numeric_array() -> None:
    class MutableLeaf:
        pass

    class DType:
        kind = "f"
        hasobject = False
        itemsize = 8

        def __str__(self) -> str:
            return "<f8"

    class ArrayLike:
        __array_interface__ = {"version": 3}
        dtype = DType()
        shape = (1,)

        def __init__(self, value: float) -> None:
            self.storage = bytearray(struct.pack("<d", value))
            self.sidecar = {"labels": ["original"]}

        def tobytes(self, *, order: str) -> bytes:
            assert order == "C"
            return bytes(self.storage)

    with pytest.raises(StepViewSnapshotError, match="mutable value") as failure:
        StepView(
            episode_id="episode-1",
            instance_id="env-1",
            step_id=1,
            previous_logical_time=0.0,
            logical_time=1.0,
            action=MutableLeaf(),
            previous_observation=None,
            observation=None,
            external_events=(),
        )
    assert failure.value.path == "action"

    original = ArrayLike(3.0)
    frozen = StepView(
        episode_id="episode-1",
        instance_id="env-1",
        step_id=1,
        previous_logical_time=0.0,
        logical_time=1.0,
        action=original,
        previous_observation=None,
        observation=None,
        external_events=(),
    )
    assert frozen.action == ArraySnapshot(
        dtype="<f8", shape=(1,), data=struct.pack("<d", 3.0)
    )
    assert isinstance(frozen.action, ArraySnapshot)
    snapshot = frozen.action
    original.storage[:] = struct.pack("<d", 8.0)
    original.sidecar["labels"].append("mutated")
    assert snapshot.data == struct.pack("<d", 3.0)
    with pytest.raises(FrozenInstanceError):
        snapshot.data = b"changed"  # type: ignore[misc]
    with pytest.raises(TypeError):
        snapshot.data[0] = 0  # type: ignore[index]


def test_step_view_rejects_unsafe_array_metadata_and_byte_failures() -> None:
    class DType:
        def __init__(
            self,
            *,
            kind: str = "f",
            hasobject: bool = False,
            itemsize: int = 8,
        ) -> None:
            self.kind = kind
            self.hasobject = hasobject
            self.itemsize = itemsize

        def __str__(self) -> str:
            return "object" if self.kind == "O" else "<f8"

    class ArrayLike:
        __array_interface__ = {"version": 3}

        def __init__(
            self,
            *,
            dtype: DType | None = None,
            shape: tuple[int, ...] = (1,),
            fail_bytes: bool = False,
        ) -> None:
            self.dtype = dtype or DType()
            self.shape = shape
            self.fail_bytes = fail_bytes

        def tobytes(self, *, order: str) -> bytes:
            assert order == "C"
            if self.fail_bytes:
                raise RuntimeError("byte conversion failed")
            return b"\x00" * 8

    unsafe = (
        (ArrayLike(dtype=DType(kind="O", hasobject=True)), "dtype"),
        (ArrayLike(shape=(-1,)), "shape"),
        (ArrayLike(fail_bytes=True), "byte snapshot"),
    )
    for value, message in unsafe:
        with pytest.raises(StepViewSnapshotError, match=message):
            StepView(
                episode_id="episode-1",
                instance_id="env-1",
                step_id=1,
                previous_logical_time=0.0,
                logical_time=1.0,
                action=value,
                previous_observation=None,
                observation=None,
                external_events=(),
            )


def test_step_rejects_mutable_view_after_observe_before_later_callbacks() -> None:
    class MutableObservation:
        pass

    factory = FakeFactory()
    env = PyJevSimEnv(factory)
    env.reset()
    binding = factory.bindings[0]
    callback_calls = {"observe": 0, "reward": 0, "terminated": 0, "info": 0}

    def mutable_observation(external_events: object) -> object:
        del external_events
        callback_calls["observe"] += 1
        return MutableObservation()

    def reward(transition: StepView) -> float:
        del transition
        callback_calls["reward"] += 1
        return 0.0

    def terminated(transition: StepView) -> bool:
        del transition
        callback_calls["terminated"] += 1
        return False

    def info(transition: StepView) -> dict[str, object]:
        del transition
        callback_calls["info"] += 1
        return {}

    binding.observe = mutable_observation  # type: ignore[method-assign]
    binding.reward = reward  # type: ignore[method-assign]
    binding.terminated = terminated  # type: ignore[method-assign]
    binding.info = info  # type: ignore[method-assign]
    with pytest.raises(EpisodeStepError) as failure:
        env.step(1)
    assert failure.value.phase == "step_view_snapshot"
    assert failure.value.completion_boundary == "committed"
    assert len(failure.value.causes) == 1
    cause = failure.value.causes[0]
    assert isinstance(cause, StepViewSnapshotError)
    assert cause.path == "observation"
    assert callback_calls == {
        "observe": 1,
        "reward": 0,
        "terminated": 0,
        "info": 0,
    }
    with pytest.raises(EpisodeStateError, match="episode failed"):
        env.step(1)
    env.close()


@pytest.mark.parametrize(
    ("close_phase", "expected_boundary", "expected_calls"),
    [
        ("apply_action", "pre-commit", (1, 0, 0, 0, 0, 0, 0)),
        ("resolve_boundary", "pre-commit", (1, 1, 0, 0, 0, 0, 0)),
        ("executor_advance", "committed", (1, 1, 1, 0, 0, 0, 0)),
        ("observe", "committed", (1, 1, 1, 1, 0, 0, 0)),
        ("reward", "committed", (1, 1, 1, 1, 1, 0, 0)),
        ("termination", "committed", (1, 1, 1, 1, 1, 1, 0)),
        ("info", "committed", (1, 1, 1, 1, 1, 1, 1)),
    ],
)
def test_close_reentry_at_step_seam_stops_callbacks_and_cleans_once(
    close_phase: str,
    expected_boundary: str,
    expected_calls: tuple[int, int, int, int, int, int, int],
) -> None:
    factory = FakeFactory()
    env = PyJevSimEnv(factory)
    env.reset()
    binding = factory.bindings[0]
    calls = {
        "apply_action": 0,
        "resolve_boundary": 0,
        "executor_advance": 0,
        "observe": 0,
        "reward": 0,
        "termination": 0,
        "info": 0,
    }

    def apply_action(action: object) -> None:
        calls["apply_action"] += 1
        binding.executor.insert_external_event("action", action)
        if close_phase == "apply_action":
            env.close()

    class Boundary:
        def resolve(self, executor: object) -> float:
            del executor
            calls["resolve_boundary"] += 1
            if close_phase == "resolve_boundary":
                env.close()
            return 1.0

    original_advance = binding.executor.step

    def advance(target: float) -> object:
        calls["executor_advance"] += 1
        result = original_advance(target)
        if close_phase == "executor_advance":
            env.close()
        return result

    original_observe = binding.observe

    def observe(events: object) -> object:
        calls["observe"] += 1
        result = original_observe(events)
        if close_phase == "observe":
            env.close()
        return result

    def reward(transition: StepView) -> float:
        del transition
        calls["reward"] += 1
        if close_phase == "reward":
            env.close()
        return 1.0

    def terminated(transition: StepView) -> bool:
        del transition
        calls["termination"] += 1
        if close_phase == "termination":
            env.close()
        return False

    def info(transition: StepView) -> dict[str, object]:
        del transition
        calls["info"] += 1
        if close_phase == "info":
            env.close()
        return {}

    binding.apply_action = apply_action  # type: ignore[method-assign]
    binding.executor.step = advance  # type: ignore[method-assign]
    binding.observe = observe  # type: ignore[method-assign]
    binding.reward = reward  # type: ignore[method-assign]
    binding.terminated = terminated  # type: ignore[method-assign]
    binding.info = info  # type: ignore[method-assign]

    with pytest.raises(EpisodeStepError) as failure:
        env._boundary = Boundary()  # type: ignore[assignment]  # noqa: SLF001
        env.step(1)

    assert failure.value.phase == close_phase
    assert failure.value.completion_boundary == expected_boundary
    assert isinstance(failure.value.causes[0], EnvironmentClosedError)
    assert tuple(calls.values()) == expected_calls
    assert binding.executor.terminate_calls == 1
    assert binding.closed == 1
    assert env._binding is None  # noqa: SLF001
    assert env._driver is None  # noqa: SLF001

    env.close()
    assert binding.executor.terminate_calls == 1
    assert binding.closed == 1


def test_reset_and_step_reentry_from_step_callbacks_are_rejected() -> None:
    factory = FakeFactory()
    env = PyJevSimEnv(factory)
    env.reset()
    binding = factory.bindings[0]
    reentry_errors: list[EpisodeStateError] = []
    original_observe = binding.observe

    def reset_during_observe(events: object) -> object:
        try:
            env.reset()
        except EpisodeStateError as exc:
            reentry_errors.append(exc)
        return original_observe(events)

    def step_during_reward(transition: StepView) -> float:
        del transition
        try:
            env.step(2)
        except EpisodeStateError as exc:
            reentry_errors.append(exc)
        return 1.0

    binding.observe = reset_during_observe  # type: ignore[method-assign]
    binding.reward = step_during_reward  # type: ignore[method-assign]

    result = env.step(1)
    assert result[1] == 1.0
    assert len(factory.bindings) == 1
    assert [str(error).split()[0] for error in reentry_errors] == [
        "reset",
        "step",
    ]
    assert binding.executor.now == 1.0
    env.close()


def test_step_close_cleanup_failure_preserves_causes_and_retry_ownership() -> None:
    factory = FakeFactory()
    env = PyJevSimEnv(factory)
    env.reset()
    binding = factory.bindings[0]
    original_observe = binding.observe
    terminate_attempts = 0
    binding_close_attempts = 0

    def close_during_observe(events: object) -> object:
        result = original_observe(events)
        env.close()
        return result

    def fail_terminate() -> None:
        nonlocal terminate_attempts
        terminate_attempts += 1
        raise RuntimeError("step executor cleanup failed")

    def fail_binding_close() -> None:
        nonlocal binding_close_attempts
        binding_close_attempts += 1
        raise RuntimeError("step binding cleanup failed")

    binding.observe = close_during_observe  # type: ignore[method-assign]
    binding.executor.terminate_simulation = fail_terminate  # type: ignore[method-assign]
    binding.close = fail_binding_close  # type: ignore[method-assign]

    with pytest.raises(EpisodeCleanupError) as failure:
        env.step(1)

    assert failure.value.phase == "step.observe.close_requested_cleanup"
    assert failure.value.completion_boundary == "committed:cleanup-incomplete"
    assert failure.value.recoverable is True
    assert failure.value.failed_resources == ("executor", "binding")
    assert [str(cause) for cause in failure.value.causes] == [
        "close requested during step callback",
        "step executor cleanup failed",
        "step binding cleanup failed",
    ]
    assert env._driver is not None  # noqa: SLF001
    assert env._binding is not None  # noqa: SLF001

    binding.executor.terminate_simulation = (  # type: ignore[method-assign]
        lambda: setattr(binding.executor, "terminate_calls", 1)
    )
    binding.close = lambda: setattr(binding, "closed", 1)  # type: ignore[method-assign]
    env.close()
    assert terminate_attempts == 1
    assert binding_close_attempts == 1
    assert env._driver is None  # noqa: SLF001
    assert env._binding is None  # noqa: SLF001


def test_reset_failure_attempts_all_cleanup_and_preserves_causes() -> None:
    factory = FakeFactory()

    def broken_factory(context: EpisodeContext) -> FakeBinding:
        binding = FakeBinding(context)
        factory.bindings.append(binding)

        def fail_observe(events: object) -> object:
            del events
            raise RuntimeError("initial observation failed")

        def fail_terminate() -> None:
            raise RuntimeError("terminate failed")

        binding.observe = fail_observe  # type: ignore[method-assign]
        binding.executor.terminate_simulation = fail_terminate  # type: ignore[method-assign]
        return binding

    env = PyJevSimEnv(
        broken_factory,
        run_id="run-life-1",
        plugin_version="plugin-2.0",
    )
    with pytest.raises(EpisodeCleanupError) as failure:
        env.reset()
    assert [str(error) for error in failure.value.causes] == [
        "initial observation failed",
        "terminate failed",
    ]
    assert failure.value.phase == "reset.cleanup_failed_initialization"
    assert failure.value.run_id == "run-life-1"
    assert failure.value.plugin_version == "plugin-2.0"
    assert failure.value.completion_boundary == (
        "initial_observation:cleanup-incomplete"
    )
    assert failure.value.instance_id == "env-0"
    assert failure.value.episode_id == "env-0:episode-1"
    assert failure.value.step_id == 0
    assert failure.value.logical_time == 0.0
    assert failure.value.recoverable is True
    assert failure.value.failed_resources == ("executor",)
    assert factory.bindings[0].closed == 1


def test_reset_failure_with_successful_cleanup_is_typed_and_retryable() -> None:
    factory = FakeFactory()

    def broken_factory(context: EpisodeContext) -> FakeBinding:
        binding = FakeBinding(context)
        factory.bindings.append(binding)

        def fail_observe(events: object) -> object:
            del events
            raise RuntimeError("initial observation failed")

        binding.observe = fail_observe  # type: ignore[method-assign]
        return binding

    env = PyJevSimEnv(broken_factory)
    with pytest.raises(EpisodeLifecycleError) as failure:
        env.reset(seed=4)
    assert type(failure.value) is EpisodeLifecycleError
    assert failure.value.run_id == "local"
    assert failure.value.plugin_version is None
    assert failure.value.phase == "reset.initial_observation"
    assert failure.value.completion_boundary == "pre-episode"
    assert failure.value.recoverable is True
    assert failure.value.failed_resources == ()
    assert [str(error) for error in failure.value.causes] == [
        "initial observation failed"
    ]


def test_reset_cleanup_failure_is_retained_and_retried_before_next_episode() -> None:
    factory = FakeFactory()
    terminate_attempts = 0

    def flaky_factory(context: EpisodeContext) -> FakeBinding:
        binding = FakeBinding(context)
        factory.bindings.append(binding)
        if len(factory.bindings) == 1:

            def fail_observe(events: object) -> object:
                del events
                raise RuntimeError("initial observation failed")

            def flaky_terminate() -> None:
                nonlocal terminate_attempts
                terminate_attempts += 1
                if terminate_attempts == 1:
                    raise RuntimeError("terminate failed")

            binding.observe = fail_observe  # type: ignore[method-assign]
            binding.executor.terminate_simulation = flaky_terminate  # type: ignore[method-assign]
        return binding

    env = PyJevSimEnv(flaky_factory)
    with pytest.raises(EpisodeCleanupError) as failure:
        env.reset()
    assert [str(error) for error in failure.value.causes] == [
        "initial observation failed",
        "terminate failed",
    ]
    with pytest.raises(EpisodeStateError, match="episode failed"):
        env.step(1)

    observation, _ = env.reset(seed=7)
    assert observation == {"time": 0.0, "seed": 7}
    assert terminate_attempts == 2
    assert len(factory.bindings) == 2
    env.close()


def test_failed_close_is_fail_closed_and_retries_only_failed_cleanup() -> None:
    factory = FakeFactory()
    env = PyJevSimEnv(factory)
    env.reset()
    binding = factory.bindings[0]
    terminate_attempts = 0

    def flaky_terminate() -> None:
        nonlocal terminate_attempts
        terminate_attempts += 1
        if terminate_attempts == 1:
            raise RuntimeError("terminate failed")

    binding.executor.terminate_simulation = flaky_terminate  # type: ignore[method-assign]

    with pytest.raises(EpisodeCleanupError, match="cleanup failed") as failure:
        env.close()
    assert failure.value.phase == "close.cleanup"
    assert failure.value.run_id == "local"
    assert failure.value.plugin_version is None
    assert failure.value.completion_boundary == (
        "close-requested:cleanup-incomplete"
    )
    assert failure.value.instance_id == "env-0"
    assert failure.value.episode_id == "env-0:episode-1"
    assert failure.value.step_id == 0
    assert failure.value.logical_time == 0.0
    assert failure.value.recoverable is True
    assert failure.value.failed_resources == ("executor",)
    assert [str(error) for error in failure.value.causes] == ["terminate failed"]
    assert binding.closed == 1
    with pytest.raises(EpisodeStateError, match="episode failed"):
        env.step(1)

    env.close()
    assert terminate_attempts == 2
    assert binding.closed == 1
    with pytest.raises(EnvironmentClosedError, match="closed"):
        env.reset()


def test_failed_close_preserves_all_failed_resource_causes() -> None:
    factory = FakeFactory()
    env = PyJevSimEnv(factory)
    env.reset()
    binding = factory.bindings[0]
    executor_attempts = 0
    binding_attempts = 0

    def flaky_terminate() -> None:
        nonlocal executor_attempts
        executor_attempts += 1
        if executor_attempts == 1:
            raise RuntimeError("executor close failed")

    def flaky_binding_close() -> None:
        nonlocal binding_attempts
        binding_attempts += 1
        if binding_attempts == 1:
            raise RuntimeError("binding close failed")

    binding.executor.terminate_simulation = flaky_terminate  # type: ignore[method-assign]
    binding.close = flaky_binding_close  # type: ignore[method-assign]

    with pytest.raises(EpisodeCleanupError) as failure:
        env.close()
    assert failure.value.failed_resources == ("executor", "binding")
    assert [str(error) for error in failure.value.causes] == [
        "executor close failed",
        "binding close failed",
    ]

    env.close()
    assert executor_attempts == 2
    assert binding_attempts == 2


def test_failed_close_preserves_clock_and_executor_fault_causes() -> None:
    factory = FakeFactory()
    env = PyJevSimEnv(factory)
    env.reset()
    binding = factory.bindings[0]
    terminate_attempts = 0

    def fail_clock() -> float:
        raise RuntimeError("cleanup clock failed")

    def flaky_terminate() -> None:
        nonlocal terminate_attempts
        terminate_attempts += 1
        if terminate_attempts == 1:
            raise RuntimeError("executor cleanup failed")

    binding.executor.get_global_time = fail_clock  # type: ignore[method-assign]
    binding.executor.terminate_simulation = flaky_terminate  # type: ignore[method-assign]

    with pytest.raises(EpisodeCleanupError) as failure:
        env.close()
    assert failure.value.logical_time is None
    assert failure.value.failed_resources == ("executor",)
    assert [str(error) for error in failure.value.causes] == [
        "cleanup clock failed",
        "executor cleanup failed",
    ]

    env.close()
    assert terminate_attempts == 2
    assert binding.closed == 1
