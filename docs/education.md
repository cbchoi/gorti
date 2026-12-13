# Development and educational use

Start with two federates that wait for a time grant. The last exercise
changes the rule that decides when to issue that grant.

## Read the design with the code

| Document | Use it to answer |
|---|---|
| [SRS](https://github.com/cbchoi/gorti/blob/main/engineering/specifications/current/SRS.md) | What behavior and constraints does the software require? |
| [SDD](https://github.com/cbchoi/gorti/blob/main/engineering/specifications/current/SDD.md) | Which module owns a state transition, algorithm, or invariant? |
| [IDD](https://github.com/cbchoi/gorti/blob/main/engineering/specifications/current/IDD.md) | Which service, wire message, or callback crosses a boundary? |
| [STD](https://github.com/cbchoi/gorti/blob/main/engineering/specifications/current/STD.md) | Which input and observation test that behavior? |

Current specifications live under `engineering/specifications/current`;
[historical versions](https://github.com/cbchoi/gorti/tree/main/engineering/specifications/history)
preserve earlier baselines. Use the version associated with the source being
studied.

## Module responsibilities

| Location | Responsibility | Suitable study or change |
|---|---|---|
| `rti/internal/hla/` | Federation state and service behavior | Time bounds, ownership transitions, declaration and DDM rules |
| `rti/internal/application/` | Configuration, composition, and lifecycle | Select and connect implementations for a server process |
| `rti/internal/adapters/grpc/` and `protobuf/` | Requests, wire conversion, callback transport | Follow an SDK call to a domain operation |
| `rti/internal/adapters/delivery/` | Reservations, outboxes, batching, and backpressure | Follow accepted callbacks into transport queues |
| `rti/internal/adapters/savebundle/` and `sdkstate/` | Persisted federation and SDK state | Study recovery separately from model-state persistence |
| `rti/pkg/federate/`, `pysdk/`, `javasdk/` | Language interfaces and dispatch | Compare the same interaction in different languages |
| `rti/experiments/algorithms/` | Experimental strategies | Add an alternative implementation for an explicit experiment |

Dependencies point toward the HLA service layer: service code does not import
gRPC or generated Protobuf types to implement its decisions.
See [architecture](architecture.md) for module boundaries and dependency checks.

## Exercise 1: explain a delayed time grant

Run the [two-federate quickstart](quickstart.md). Identify the time requested
by the waiter, the peer's regulating bound, and the point at which the peer
allows progress. Change the peer delay and check that wall-clock waiting
changes while the requested logical time remains 5.

Deliverable: a sequence diagram of requests and grants, with logical time
distinguished from elapsed time.

## Exercise 2: reuse a model across languages

Run the [Python-Go queue](model-integration.md), then change a service-duration
profile. Compare the source and sink transition functions before and after
integration, and locate the adapter code that performs the HLA mapping.

Explain why duration 2 grows the queue, how lookahead constrains sends, and
why the one-unit transfer delay is a model assumption.

Deliverable: a FOM mapping table and observed/reference job trajectories.

## Exercise 3: derive a boundary test

Follow the [lookahead test-case example](test-cases.md). Write down the
preconditions, the invalid timestamp, the accepted timestamp, and the expected
exception or return value before reading the assertions.

Add an input near another representation boundary. Distinguish a requirement
interpretation from a bug in its implementation, and keep the test's oracle
independent of the function being tested.

Deliverable: a requirement record, named test, and recorded result.

## Exercise 4: change one service algorithm

Predict each result before running the tests. The two alternatives deliberately
break IEEE 1516.1 time-management rules so that a single input exposes each
difference.

| Strategy | Input | Default | Experimental |
|---|---|---|---|
| `GrantStrategy` | Current time 5, lower bound on time stamp (LBTS) 5, request 7, sole pending request | Wait | Eager: grant 7 |
| `LBTSStrategy` | Regulating peers at 10, 20, 30 with lookaheads 1, 2, 3 | Minimum projection: 11 | Maximum projection: 33 |

Run the comparisons from the repository root:

```text
go test -v ./rti/experiments/algorithms/time -run 'Test(EagerGrant|MaxProjectedLBTS)_DiffersFromDefault'
go test ./tests/architecture
```

Inspect `eager_grant_test.go` and `max_projected_test.go` under
`rti/experiments/algorithms/time/`. The tests pass when the decisions
**differ as predicted**. Add a case where every peer projects to 11. Explain
why that input cannot distinguish the two LBTS strategies.

Implement a third strategy in the experiment package, select it in application
composition, and run the same inputs. Report the first decision that changes
and which peer could still send an earlier timestamp. Keep the production
default and the network adapter unchanged.

## Add an example

Keep model code, federate adaptation, and result validation distinguishable.
Provide a FOM, prerequisites, Windows and Linux entry points, expected results,
and cleanup that stops only processes started by the example. Store source,
configuration, and maintained summaries in Git; keep raw runs outside it.

See the [example catalog](https://github.com/cbchoi/gorti/blob/main/examples/README.md)
and [contribution guide](https://github.com/cbchoi/gorti/blob/main/CONTRIBUTING.md).
