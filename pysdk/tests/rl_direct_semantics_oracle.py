"""Independent, synthetic pinned-PyJevSim semantic oracles for CORE-003.

This module deliberately imports no framework environment, driver or event
canonicalizer. The pytest caller loads it only after qualifying the actual
PyJevSim source. Fixtures are deterministic and own no random generator.
"""

from typing import Any

from pyjevsim.behavior_model import BehaviorModel
from pyjevsim.definition import ExecutionType
from pyjevsim.system_executor import SysExecutor
from pyjevsim.system_message import SysMessage


class NoncommutativeProbe(BehaviorModel):
    """One collision: output x, then x := 2*x, then each input adds to x."""

    def __init__(self, executor: Any) -> None:
        super().__init__("noncommutative-probe")
        self.insert_state("active", 1.0)
        self.insert_state("done")
        self.init_state("active")
        self.insert_input_port("action")
        self.insert_output_port("out")
        self.executor = executor
        self.value = 1
        self.trace: list[tuple[str, float, int, int]] = []

    def output(self, deliverer: Any) -> None:
        self.trace.append(
            ("output", float(self.executor.global_time), self.value, self.value)
        )
        message = SysMessage(self.get_name(), "out")
        message.insert(self.value)
        deliverer.insert_message(message)

    def int_trans(self) -> None:
        before = self.value
        self.value *= 2
        self.trace.append(
            ("internal", float(self.executor.global_time), before, self.value)
        )
        self._cur_state = "done"

    def ext_trans(self, port: str, message: Any) -> None:
        assert port == "action"
        for payload in message.retrieve():
            before = self.value
            self.value += int(payload)
            self.trace.append(
                ("external", float(self.executor.global_time), before, self.value)
            )


class ReversedConfluentProbe(NoncommutativeProbe):
    """Test-only mutant; the engine and its default con_trans are untouched."""

    def con_trans(self, port_messages: Any) -> None:
        for port, message in port_messages:
            self.ext_trans(port, message)
        self.int_trans()


def build_noncommutative(
    *, reversed_order: bool = False,
) -> tuple[Any, NoncommutativeProbe]:
    executor = SysExecutor(1.0, ex_mode=ExecutionType.HLA_TIME)
    model_type = ReversedConfluentProbe if reversed_order else NoncommutativeProbe
    model = model_type(executor)
    executor.register_entity(model)
    executor.insert_input_port("action")
    executor.coupling_relation(None, "action", model, "action")
    executor.insert_output_port("out")
    executor.coupling_relation(model, "out", None, "out")
    return executor, model


def run_direct_noncommutative(
    actions: tuple[int, ...], *, reversed_order: bool = False,
) -> dict[str, object]:
    """Use only the original engine and public SysMessage accessors."""
    executor, model = build_noncommutative(reversed_order=reversed_order)
    try:
        executor.step(0.0)  # Same declared initialization as the wrapper binding.
        initial = model.value
        previous_time = float(executor.get_global_time())
        for action in actions:
            executor.insert_external_event("action", action, scheduled_time=1.0)
        raw_outputs = executor.step(1.0)
        return {
            "action": actions,
            "initial": initial,
            "observation": model.value,
            "reward": float(model.value - initial),
            "flags": (bool(executor.is_terminated()), False),
            "times": (previous_time, float(executor.get_global_time())),
            "trace": tuple(model.trace),
            "outputs": tuple(
                (
                    float(instant),
                    message.get_src(),
                    message.get_dst(),
                    message.get_msg_time(),
                    tuple(message.retrieve()),
                )
                for instant, message in raw_outputs
            ),
        }
    finally:
        executor.terminate_simulation()


def assert_single_collision_oracle(projection: dict[str, object]) -> None:
    """Literal hand oracle, not an expectation learned from either driver."""
    assert projection == {
        "action": (3,),
        "initial": 1,
        "observation": 5,
        "reward": 4.0,
        "flags": (False, False),
        "times": (0.0, 1.0),
        "trace": (
            ("output", 1.0, 1, 1),
            ("internal", 1.0, 1, 2),
            ("external", 1.0, 2, 5),
        ),
        "outputs": ((1.0, "noncommutative-probe", "out", -1, (1,)),),
    }


def assert_bag_collision_oracle(projection: dict[str, object]) -> None:
    """x1 -> int2 -> +3=5 -> -1=4 -> +3=7; duplicates/order retained."""
    assert projection == {
        "action": (3, -1, 3),
        "initial": 1,
        "observation": 7,
        "reward": 6.0,
        "flags": (False, False),
        "times": (0.0, 1.0),
        "trace": (
            ("output", 1.0, 1, 1),
            ("internal", 1.0, 1, 2),
            ("external", 1.0, 2, 5),
            ("external", 1.0, 5, 4),
            ("external", 1.0, 4, 7),
        ),
        "outputs": ((1.0, "noncommutative-probe", "out", -1, (1,)),),
    }


class TwoEventClockProbe(BehaviorModel):
    """Events at3 and7; callback-local clock is recorded, never trusted."""

    def __init__(self, executor: Any) -> None:
        super().__init__("two-event-clock-probe")
        self.insert_state("first", 3.0)
        self.insert_state("second", 4.0)
        self.insert_state("done")
        self.init_state("first")
        self.executor = executor
        self.callbacks: list[tuple[str, float, float]] = []
        self.transitions = 0

    def output(self, deliverer: Any) -> None:
        del deliverer
        self.callbacks.append(
            ("output", float(self.executor.global_time), float(self.global_time))
        )

    def int_trans(self) -> None:
        self.callbacks.append(
            ("transition", float(self.executor.global_time), float(self.global_time))
        )
        self.transitions += 1
        self._cur_state = "second" if self.transitions == 1 else "done"

    def ext_trans(self, port: str, message: Any) -> None:
        raise AssertionError("clock probe has no input ports")


def build_clock_probe() -> tuple[Any, TwoEventClockProbe]:
    executor = SysExecutor(1.0, ex_mode=ExecutionType.HLA_TIME)
    probe = TwoEventClockProbe(executor)
    executor.register_entity(probe)
    return executor, probe


def run_direct_clock_probe() -> dict[str, object]:
    executor, probe = build_clock_probe()
    try:
        executor.step(0.0)
        previous = float(executor.get_global_time())
        assert not executor.step(10.0)
        return {
            "callbacks": tuple(probe.callbacks),
            "model_time_after_step": float(probe.global_time),
            "decision_times": (previous, float(executor.get_global_time())),
            "transitions": probe.transitions,
        }
    finally:
        executor.terminate_simulation()


def assert_two_event_clock_oracle(projection: dict[str, object]) -> None:
    assert projection == {
        "callbacks": (
            ("output", 3.0, 0.0),
            ("transition", 3.0, 0.0),
            ("output", 7.0, 3.0),
            ("transition", 7.0, 3.0),
        ),
        "model_time_after_step": 7.0,
        "decision_times": (0.0, 10.0),
        "transitions": 2,
    }
