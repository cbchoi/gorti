"""Contract tests for the dependency-free RL executor driver."""

from __future__ import annotations

import hashlib
import math
import os
import subprocess
import sys
import tempfile
from collections import deque
from dataclasses import FrozenInstanceError, replace
from pathlib import Path

import pytest

from pyjevsim_bridge.rl.contracts import ExecutorContractError
from pyjevsim_bridge.rl.executor import (
    PINNED_PYJEVSIM_2_1_2_PROFILE,
    ExecutorDriver,
    ExecutorQualificationPolicy,
    ExecutorQualificationProfile,
    ExecutorSemanticCapability,
    ExecutorSemanticEvidence,
    ExecutorSemanticRequirement,
    FixedDeltaBoundary,
    NextEventBoundary,
)


class FakeExecutor:
    def __init__(self, *, now: float = 0.0, next_event: float = 2.0) -> None:
        self.now = now
        self.next_event = next_event
        self.targets: list[float] = []
        self.terminate_calls = 0
        self.terminated = False

    def get_global_time(self) -> float:
        return self.now

    def get_next_event_time(self) -> float:
        return self.next_event

    def insert_external_event(
        self, port: str, payload: object, scheduled_time: float = 0
    ) -> None:
        del port, payload, scheduled_time

    def step(self, granted_time: float) -> object:
        self.targets.append(granted_time)
        self.now = granted_time
        return ("event", granted_time)

    def is_terminated(self) -> bool:
        return self.terminated

    def terminate_simulation(self) -> None:
        self.terminate_calls += 1


def test_fixed_boundary_advances_from_committed_global_time() -> None:
    executor = FakeExecutor(now=3.0)
    result = ExecutorDriver(executor).advance(FixedDeltaBoundary(0.5))
    assert result.previous_time == 3.0
    assert result.logical_time == 3.5
    assert result.external_events == ("event", 3.5)
    assert executor.targets == [3.5]


def test_next_event_boundary_uses_executor_schedule() -> None:
    executor = FakeExecutor(now=1.0, next_event=7.25)
    result = ExecutorDriver(executor).advance(NextEventBoundary())
    assert result.logical_time == 7.25


def test_boundary_rejects_time_regression_before_executor_step() -> None:
    executor = FakeExecutor(now=4.0, next_event=3.0)
    with pytest.raises(ExecutorContractError, match="regressed"):
        ExecutorDriver(executor).advance(NextEventBoundary())
    assert executor.targets == []


@pytest.mark.parametrize("delta", [0.0, -1.0, math.inf, math.nan])
def test_fixed_boundary_requires_positive_finite_delta(delta: float) -> None:
    with pytest.raises(ValueError, match="finite and positive"):
        FixedDeltaBoundary(delta)


def test_close_is_idempotent_and_prevents_advance() -> None:
    executor = FakeExecutor()
    driver = ExecutorDriver(executor)
    driver.close()
    driver.close()
    assert executor.terminate_calls == 1
    with pytest.raises(ExecutorContractError, match="closed"):
        driver.advance(FixedDeltaBoundary(1.0))


def test_non_finite_executor_time_is_rejected() -> None:
    executor = FakeExecutor(now=math.inf)
    with pytest.raises(ExecutorContractError, match="global time must be finite"):
        ExecutorDriver(executor).advance(FixedDeltaBoundary(1.0))


def test_executor_must_commit_the_requested_decision_time() -> None:
    executor = FakeExecutor()

    def under_advance(granted_time: float) -> object:
        executor.now = granted_time - 0.5
        return ()

    executor.step = under_advance  # type: ignore[method-assign]
    with pytest.raises(ExecutorContractError, match="stopped before"):
        ExecutorDriver(executor).advance(FixedDeltaBoundary(1.0))


def test_executor_rejects_even_sub_picosecond_boundary_mismatch() -> None:
    executor = FakeExecutor()

    def under_advance(granted_time: float) -> object:
        executor.now = granted_time - 5e-13
        return ()

    executor.step = under_advance  # type: ignore[method-assign]
    with pytest.raises(ExecutorContractError, match="stopped before"):
        ExecutorDriver(executor).advance(FixedDeltaBoundary(1.0))


def test_failed_executor_close_can_be_retried() -> None:
    executor = FakeExecutor()
    attempts = 0

    def flaky_terminate() -> None:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise RuntimeError("terminate failed")

    executor.terminate_simulation = flaky_terminate  # type: ignore[method-assign]
    driver = ExecutorDriver(executor)
    with pytest.raises(RuntimeError, match="terminate failed"):
        driver.close()
    driver.close()
    assert attempts == 2


def _fake_evidence(
    *,
    supported: frozenset[ExecutorSemanticCapability],
    limitations: tuple[tuple[ExecutorSemanticCapability, str], ...] = (),
    scopes: tuple[tuple[ExecutorSemanticCapability, str], ...] = (),
    executor_type: type[object] = FakeExecutor,
    source_sha256: tuple[tuple[str, str], ...] | None = None,
) -> tuple[ExecutorSemanticEvidence, ExecutorQualificationProfile]:
    module_name = executor_type.__module__
    module = sys.modules[module_name]
    source = Path(module.__file__ or "").read_bytes().replace(b"\r\n", b"\n")
    claims = supported | {capability for capability, _reason in limitations}
    profile = ExecutorQualificationProfile(
        profile_id="test_rl_executor/fake/v1",
        issuer="test-suite",
        executor_module=module_name,
        executor_qualname=executor_type.__qualname__,
        implementation="contract-test",
        version="1",
        revision="test-revision",
        qualification_source="test_rl_executor",
        source_sha256=source_sha256
        or ((module_name, hashlib.sha256(source).hexdigest()),),
        supported=supported,
        limitations=limitations,
        scopes=scopes,
        capability_modules=tuple(
            (capability, (module_name,))
            for capability in sorted(claims, key=lambda item: item.value)
        ),
    )
    return profile.issue(executor_type), profile


def test_required_semantics_fail_closed_without_evidence() -> None:
    with pytest.raises(ExecutorContractError, match="evidence is required"):
        ExecutorDriver(
            FakeExecutor(),
            required_semantics=(ExecutorSemanticCapability.ZERO_TIME_CASCADE,),
        )


def test_qualification_policy_is_frozen_and_requires_a_semantic_claim() -> None:
    evidence, profile = _fake_evidence(
        supported=frozenset({ExecutorSemanticCapability.ZERO_TIME_CASCADE})
    )
    policy = ExecutorQualificationPolicy(
        semantic_evidence=evidence,
        required_semantics=(ExecutorSemanticCapability.ZERO_TIME_CASCADE,),
        additional_trusted_profiles=(profile,),
    )

    with pytest.raises(FrozenInstanceError):
        policy.policy_id = "replacement"  # type: ignore[misc]
    assert policy.policy_id.startswith("executor-policy/sha256:")
    assert policy.claim_grade is False
    equivalent = ExecutorQualificationPolicy(
        semantic_evidence=evidence,
        required_semantics=(ExecutorSemanticCapability.ZERO_TIME_CASCADE,),
        additional_trusted_profiles=(profile,),
    )
    assert equivalent.policy_id == policy.policy_id
    with pytest.raises(ValueError, match="at least one semantic"):
        ExecutorQualificationPolicy(
            semantic_evidence=evidence,
            required_semantics=(),
        )


def test_policy_rejects_duplicate_and_conflicting_semantic_requirements() -> None:
    evidence, profile = _fake_evidence(
        supported=frozenset({ExecutorSemanticCapability.ZERO_TIME_CASCADE})
    )
    capability = ExecutorSemanticCapability.ZERO_TIME_CASCADE
    scoped = ExecutorSemanticRequirement(capability, "controlled-scope")

    with pytest.raises(ValueError, match="duplicate.*zero_time_cascade"):
        ExecutorQualificationPolicy(
            semantic_evidence=evidence,
            required_semantics=(capability, capability),
            additional_trusted_profiles=(profile,),
        )
    with pytest.raises(ValueError, match="duplicate.*zero_time_cascade"):
        ExecutorQualificationPolicy(
            semantic_evidence=evidence,
            required_semantics=(scoped, scoped),
            additional_trusted_profiles=(profile,),
        )
    with pytest.raises(ValueError, match="conflicting scopes.*zero_time_cascade"):
        ExecutorQualificationPolicy(
            semantic_evidence=evidence,
            required_semantics=(capability, scoped),
            additional_trusted_profiles=(profile,),
        )


def test_value_equal_clone_of_controlled_profile_is_not_claim_grade() -> None:
    clone = replace(PINNED_PYJEVSIM_2_1_2_PROFILE)
    assert clone == PINNED_PYJEVSIM_2_1_2_PROFILE
    assert clone is not PINNED_PYJEVSIM_2_1_2_PROFILE
    policy = ExecutorQualificationPolicy(
        semantic_evidence=ExecutorSemanticEvidence(object, clone),
        required_semantics=(ExecutorSemanticCapability.ZERO_TIME_CASCADE,),
    )

    assert policy.claim_grade is False


def test_driver_applies_one_environment_owned_qualification_policy() -> None:
    evidence, profile = _fake_evidence(
        supported=frozenset({ExecutorSemanticCapability.ZERO_TIME_CASCADE})
    )
    policy = ExecutorQualificationPolicy(
        semantic_evidence=evidence,
        required_semantics=(ExecutorSemanticCapability.ZERO_TIME_CASCADE,),
        additional_trusted_profiles=(profile,),
    )
    driver = ExecutorDriver(FakeExecutor())

    driver.apply_qualification_policy(policy)
    driver.apply_qualification_policy(policy)

    assert driver.qualification_policy is policy
    assert driver.semantic_evidence is evidence

    replacement = ExecutorQualificationPolicy(
        semantic_evidence=evidence,
        required_semantics=(ExecutorSemanticCapability.CONFLUENT_TRANSITION,),
        additional_trusted_profiles=(profile,),
    )
    with pytest.raises(ExecutorContractError, match="already fixed"):
        driver.apply_qualification_policy(replacement)

    late_driver = ExecutorDriver(FakeExecutor())
    late_driver.advance(FixedDeltaBoundary(1.0))
    with pytest.raises(ExecutorContractError, match="before advance"):
        late_driver.apply_qualification_policy(policy)


def test_semantic_evidence_is_tied_to_exact_runtime_type() -> None:
    class DerivedFakeExecutor(FakeExecutor):
        pass

    evidence, profile = _fake_evidence(
        supported=frozenset({ExecutorSemanticCapability.ZERO_TIME_CASCADE})
    )
    with pytest.raises(ExecutorContractError, match="type mismatch"):
        ExecutorDriver(
            DerivedFakeExecutor(),
            semantic_evidence=evidence,
            required_semantics=(ExecutorSemanticCapability.ZERO_TIME_CASCADE,),
            additional_trusted_profiles=(profile,),
        )


def test_unsupported_semantic_reports_qualification_limitation() -> None:
    evidence, profile = _fake_evidence(
        supported=frozenset(),
        limitations=((ExecutorSemanticCapability.MODEL_CALLBACK_TIME, "stale"),),
    )
    with pytest.raises(ExecutorContractError, match="model_callback_time: stale"):
        ExecutorDriver(
            FakeExecutor(),
            semantic_evidence=evidence,
            required_semantics=(ExecutorSemanticCapability.MODEL_CALLBACK_TIME,),
            additional_trusted_profiles=(profile,),
        )


def test_semantic_evidence_rejects_loaded_source_drift() -> None:
    evidence, profile = _fake_evidence(
        supported=frozenset({ExecutorSemanticCapability.ZERO_TIME_CASCADE}),
        source_sha256=((FakeExecutor.__module__, "0" * 64),),
    )
    with pytest.raises(ExecutorContractError, match="source mismatch"):
        ExecutorDriver(
            FakeExecutor(),
            semantic_evidence=evidence,
            required_semantics=(ExecutorSemanticCapability.ZERO_TIME_CASCADE,),
            additional_trusted_profiles=(profile,),
        )


def test_supported_semantics_can_be_required_at_construction_or_later() -> None:
    capabilities = frozenset(
        {
            ExecutorSemanticCapability.CONFLUENT_TRANSITION,
            ExecutorSemanticCapability.ZERO_TIME_CASCADE,
        }
    )
    evidence, profile = _fake_evidence(supported=capabilities)
    driver = ExecutorDriver(
        FakeExecutor(),
        semantic_evidence=evidence,
        required_semantics=(ExecutorSemanticCapability.CONFLUENT_TRANSITION,),
        additional_trusted_profiles=(profile,),
    )
    driver.require_semantics(ExecutorSemanticCapability.ZERO_TIME_CASCADE)


def test_scoped_evidence_requires_the_same_explicit_scope() -> None:
    capability = ExecutorSemanticCapability.SAME_TIME_MESSAGE_ORDERING
    qualified_scope = "one receiver/input port at one timestamp"
    evidence, profile = _fake_evidence(
        supported=frozenset({capability}),
        scopes=((capability, qualified_scope),),
    )
    driver = ExecutorDriver(
        FakeExecutor(),
        semantic_evidence=evidence,
        additional_trusted_profiles=(profile,),
    )

    with pytest.raises(ExecutorContractError, match="exact scope must be requested"):
        driver.require_semantics(capability)
    with pytest.raises(ExecutorContractError, match="does not match qualified scope"):
        driver.require_semantics(
            ExecutorSemanticRequirement(capability, "all same-time messages")
        )

    driver.require_semantics(
        ExecutorSemanticRequirement(capability, qualified_scope)
    )


def test_unscoped_evidence_does_not_satisfy_a_scoped_requirement() -> None:
    capability = ExecutorSemanticCapability.ZERO_TIME_CASCADE
    evidence, profile = _fake_evidence(supported=frozenset({capability}))
    driver = ExecutorDriver(
        FakeExecutor(),
        semantic_evidence=evidence,
        additional_trusted_profiles=(profile,),
    )

    with pytest.raises(ExecutorContractError, match="is not qualified"):
        driver.require_semantics(
            ExecutorSemanticRequirement(capability, "within one grant")
        )


def test_conflicting_scopes_for_one_capability_are_rejected() -> None:
    capability = ExecutorSemanticCapability.SAME_TIME_MESSAGE_ORDERING
    evidence, profile = _fake_evidence(
        supported=frozenset({capability}),
        scopes=((capability, "scope-a"),),
    )
    driver = ExecutorDriver(
        FakeExecutor(),
        semantic_evidence=evidence,
        additional_trusted_profiles=(profile,),
    )

    with pytest.raises(ValueError, match="conflicting scopes"):
        driver.require_semantics(
            ExecutorSemanticRequirement(capability, "scope-a"),
            ExecutorSemanticRequirement(capability, "scope-b"),
        )


def test_semantic_evidence_requires_explicitly_trusted_issuer_profile() -> None:
    evidence, _profile = _fake_evidence(
        supported=frozenset({ExecutorSemanticCapability.ZERO_TIME_CASCADE})
    )
    with pytest.raises(ExecutorContractError, match="untrusted qualification"):
        ExecutorDriver(
            FakeExecutor(),
            semantic_evidence=evidence,
            required_semantics=(ExecutorSemanticCapability.ZERO_TIME_CASCADE,),
        )


def test_profile_rejects_unrelated_digest_in_place_of_executor_module() -> None:
    module = sys.modules[FakeExecutor.__module__]
    source = Path(module.__file__ or "").read_bytes().replace(b"\r\n", b"\n")
    with pytest.raises(ValueError, match="fingerprint its executor module"):
        ExecutorQualificationProfile(
            profile_id="unrelated/v1",
            issuer="untrusted",
            executor_module=FakeExecutor.__module__,
            executor_qualname=FakeExecutor.__qualname__,
            implementation="fake",
            version="1",
            revision="arbitrary",
            qualification_source="unrelated test",
            source_sha256=(("pyjevsim_bridge.rl.executor", hashlib.sha256(source).hexdigest()),),
            supported=frozenset({ExecutorSemanticCapability.ZERO_TIME_CASCADE}),
            capability_modules=(
                (
                    ExecutorSemanticCapability.ZERO_TIME_CASCADE,
                    ("pyjevsim_bridge.rl.executor",),
                ),
            ),
        )


def test_broken_internal_pyjevsim_dependency_is_not_an_optional_skip() -> None:
    repository = Path(__file__).resolve().parents[2]
    with tempfile.TemporaryDirectory(
        prefix=".pyjevsim-import-probe-", dir=repository
    ) as temporary:
        package = Path(temporary) / "pyjevsim"
        package.mkdir()
        package.joinpath("__init__.py").write_text(
            "import definitely_missing_pyjevsim_internal_dependency\n",
            encoding="utf-8",
        )
        environment = os.environ.copy()
        environment["PYTHONPATH"] = os.pathsep.join(
            (temporary, str(repository / "pysdk"))
        )
        probe = subprocess.run(  # noqa: S603 - controlled current interpreter
            (
                sys.executable,
                "-c",
                "import runpy; "
                f"runpy.run_path({str(repository / 'pysdk/tests/test_rl_real_pyjevsim.py')!r})",
            ),
            cwd=repository,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )
    assert probe.returncode != 0
    assert "definitely_missing_pyjevsim_internal_dependency" in probe.stderr
    assert "PYJEVSIM_CAPABILITY_EVIDENCE_NOT_EXECUTED" not in probe.stderr


def test_mandatory_qualification_fails_when_top_level_pyjevsim_is_absent() -> None:
    repository = Path(__file__).resolve().parents[2]
    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(repository / "pysdk")
    environment["PYJEVSIM_REQUIRE_QUALIFICATION"] = "1"
    environment["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    target = repository / "pysdk/tests/test_rl_real_pyjevsim.py"
    probe_script = (
        "import importlib.util, pytest, sys; "
        "real_find_spec = importlib.util.find_spec; "
        "importlib.util.find_spec = lambda name, *args, **kwargs: "
        "None if name == 'pyjevsim' else real_find_spec(name, *args, **kwargs); "
        "sys.exit(pytest.main(['-q', '-p', 'no:cacheprovider', "
        f"'-p', 'pytest_asyncio.plugin', {str(target)!r}]))"
    )
    probe = subprocess.run(  # noqa: S603 - controlled current interpreter
        (sys.executable, "-c", probe_script),
        cwd=repository,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )
    output = probe.stdout + probe.stderr
    assert probe.returncode != 0
    assert "PYJEVSIM_CAPABILITY_EVIDENCE_REQUIRED" in output
    assert "PYJEVSIM_CAPABILITY_EVIDENCE_NOT_EXECUTED" not in output


def test_pyjevsim_deque_output_bag_becomes_ordered_value_sequence() -> None:
    executor = FakeExecutor()

    def return_output_bag(granted_time: float) -> object:
        executor.now = granted_time
        return deque(((granted_time, ["first"]), (granted_time, ["second"])))

    executor.step = return_output_bag  # type: ignore[method-assign]
    result = ExecutorDriver(executor).advance(FixedDeltaBoundary(1.0))
    assert result.external_events == (
        (1.0, ["first"]),
        (1.0, ["second"]),
    )
    assert isinstance(result.external_events, tuple)


def test_pyjevsim_messages_are_projected_without_losing_bag_order() -> None:
    class FakeSysMessage:
        def __init__(self, payload: str) -> None:
            self.payload = payload

        def get_src(self) -> str:
            return "model"

        def get_dst(self) -> str:
            return "output"

        def get_msg_time(self) -> float:
            return -1.0

        def retrieve(self) -> list[str]:
            return [self.payload]

    executor = FakeExecutor()

    def return_output_bag(granted_time: float) -> object:
        executor.now = granted_time
        return deque(
            (
                (granted_time, FakeSysMessage("first")),
                (granted_time, FakeSysMessage("second")),
            )
        )

    executor.step = return_output_bag  # type: ignore[method-assign]
    result = ExecutorDriver(executor).advance(FixedDeltaBoundary(1.0))
    assert result.external_events == (
        (
            1.0,
            {
                "source": "model",
                "destination": "output",
                "message_time": -1.0,
                "payload": ("first",),
            },
        ),
        (
            1.0,
            {
                "source": "model",
                "destination": "output",
                "message_time": -1.0,
                "payload": ("second",),
            },
        ),
    )


def test_broken_pyjevsim_message_projection_fails_closed() -> None:
    class BrokenSysMessage:
        def get_src(self) -> str:
            raise RuntimeError("source unavailable")

        def get_dst(self) -> str:
            return "output"

        def get_msg_time(self) -> float:
            return -1.0

        def retrieve(self) -> list[str]:
            return ["payload"]

    executor = FakeExecutor()

    def return_output_bag(granted_time: float) -> object:
        executor.now = granted_time
        return deque(((granted_time, BrokenSysMessage()),))

    executor.step = return_output_bag  # type: ignore[method-assign]
    with pytest.raises(ExecutorContractError, match="cannot be projected safely"):
        ExecutorDriver(executor).advance(FixedDeltaBoundary(1.0))


def test_partial_pyjevsim_message_surface_fails_closed() -> None:
    class PartialSysMessage:
        def get_src(self) -> str:
            return "model"

        def get_dst(self) -> str:
            return "output"

        def retrieve(self) -> list[str]:
            return ["payload"]

    executor = FakeExecutor()

    def return_output_bag(granted_time: float) -> object:
        executor.now = granted_time
        return deque(((granted_time, PartialSysMessage()),))

    executor.step = return_output_bag  # type: ignore[method-assign]
    with pytest.raises(
        ExecutorContractError,
        match="incomplete SysMessage surface: get_msg_time",
    ):
        ExecutorDriver(executor).advance(FixedDeltaBoundary(1.0))


def test_noncallable_pyjevsim_message_accessor_fails_closed() -> None:
    class NoncallableSysMessage:
        get_msg_time = -1.0

        def get_src(self) -> str:
            return "model"

        def get_dst(self) -> str:
            return "output"

        def retrieve(self) -> list[str]:
            return ["payload"]

    executor = FakeExecutor()

    def return_output_bag(granted_time: float) -> object:
        executor.now = granted_time
        return deque(((granted_time, NoncallableSysMessage()),))

    executor.step = return_output_bag  # type: ignore[method-assign]
    with pytest.raises(
        ExecutorContractError,
        match="incomplete SysMessage surface: get_msg_time",
    ):
        ExecutorDriver(executor).advance(FixedDeltaBoundary(1.0))


def test_pyjevsim_accessor_discovery_failure_is_typed() -> None:
    class ExplodingMessage:
        def get_src(self) -> str:
            return "model"

        @property
        def get_dst(self) -> str:
            raise RuntimeError("destination property failed")

        def get_msg_time(self) -> float:
            return -1.0

        def retrieve(self) -> list[str]:
            return ["payload"]

    executor = FakeExecutor()

    def return_output_bag(granted_time: float) -> object:
        executor.now = granted_time
        return deque(((granted_time, ExplodingMessage()),))

    executor.step = return_output_bag  # type: ignore[method-assign]
    with pytest.raises(
        ExecutorContractError,
        match="accessor discovery failed: destination property failed",
    ):
        ExecutorDriver(executor).advance(FixedDeltaBoundary(1.0))
