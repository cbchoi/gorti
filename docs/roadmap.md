# Roadmap

## Service verification

- Add disconnect tests for `FM2010-S3-PRE-A` and `FM2010-S3-EXCEPTION-B`.
- Resolve the 25 open interpretation records in the requirements inventory.
- Review clause coverage and obtain independent service and language-mapping
  assessment.
- Run the remaining external API archive, FDD-schema, and cross-binding cases.
- Extend platform coverage beyond the retained Linux campaign.

Current results are in [verification](verification.md).

## Performance

- Evaluate a sliding callback-report window.
- Measure long-lived participants across separate sessions.
- Add matched multi-host, larger-federation, and time-management workloads.
- Reduce callback serialization and scheduling costs while preserving ordering,
  error reporting, and checkpoint behavior.
- Evaluate asynchronous completion interfaces across SDKs.
- Measure audit/replay overhead separately from the core profile.

Compare each change with the previous build under the same workload and run
the affected service tests. Existing measurements are in
[performance](performance.md).

## Configurable RTI service profiles (SES/MB)

Evolve gorti into a composable RTI rather than maintaining a separate fork for
each application. Preserve the supported HLA profile and use the existing
domain, composition, configuration, runtime-plugin, and adapter boundaries.
The first additional profile targets lightweight federation status exchange
for distributed research collaboration; subsequent profiles can serve IoT
and digital-twin applications.

### Service selection

The following table describes candidate profiles; dependency closure must be
verified against the current implementation before any service is omitted.

| Service or capability | Full HLA profile | Lightweight federation profile |
|---|---|---|
| Federation, membership, generation and common Support/FOM services | Existing | Required |
| Declaration, receive-order delivery and callback lifecycle | Existing | Required |
| Object and interaction management | Existing | Required interaction subset; object state optional |
| MOM and operational observability | Existing | Membership and status subset |
| Logical time, LBTS and TSO | Existing | Excluded after separating shared RO queue/lifecycle contracts |
| Ownership and DDM | Existing | Optional, subject to dependency closure |
| Synchronization points | Existing | Optional |
| HLA save/restore | Existing | Optional |
| Audit/replay plugin | Optional | Optional |

The current time package also owns receive-order queues and delivery eligibility;
therefore removing logical-time services does not imply removing that package
unchanged. Extract the common delivery boundary first. Application persistence
does not replace HLA save/restore. A reduced profile declares its service surface
and is not presented as the full HLA profile.

### SES/MB composition model

- System Entity Structure (SES): describe services, required and alternative
  capabilities, dependencies, lifecycle order, conflicts and profile invariants.
- Model Base (MB): catalogue existing implementations and explicit interfaces,
  including baseline implementations and test fixtures. Reuse existing code
  rather than duplicate service logic.
- Pruned Entity Structure (PES): select the module set for a named use case and
  resolve transitive dependencies. A deterministic profile manifest records
  selected versions, supported features and configuration identity.
- RTI Builder: validate the selection, construct the Go service composition and
  expose its capabilities through existing supported configuration conventions.
  Begin with static, build-time composition; evaluate runtime configuration
  separately where lifecycle and state compatibility are demonstrated.

### Development milestones

| Milestone | Deliverable | Acceptance evidence |
|---|---|---|
| MP0: Baseline | Inventory the actual service dependencies, shared state, callback paths, lifecycle hooks and published APIs; freeze full-profile reference | Reviewed dependency graph, current full-profile regression baseline |
| MP1: Composition | Introduce typed capability contracts and validated immutable profile manifests using the existing application composition layer | Deterministic selections; tests for missing dependencies, cycles, conflicts and unsupported combinations |
| MP2: Core separation | Separate shared receive-order delivery, callback lifecycle and federation identity from optional logical-time, ownership and DDM services as dependencies permit | Full-profile service and SDK regression results; equivalent supported RO behavior |
| MP3: Lightweight profile | Build a reduced status-exchange profile from the same source; retain federation lifecycle, FOM, declared interactions and MOM observations | Actual isolated multi-participant join, receive-order status exchange, exact membership observations and leave/rejoin; unsupported capabilities explicitly reported |
| MP4: Reproducibility | Verify versioned profile identities, start/stop and recovery behavior for each supported profile | Repeated isolated tests, cross-platform coverage, compatible state boundaries and independent review |
| MP5: Evaluation | Compare full gorti, reduced gorti and a lightweight message-broker baseline (NATS) for equivalent status-exchange workloads | Matched workloads, startup time, memory, CPU, join/resign latency, latency distribution, throughput, correctness and implementation effort; report cost and tradeoffs |
| MP6: Integration and documentation | Document supported profiles, capability differences, dependency rules and optional Agent Hub status-transport adapter | Existing full-profile release checks preserved; separate adapter conformance and documented profile-specific evidence |

The December 2026 single-host gorti 1.0.1 feasibility experiment established
receive-order status callbacks, exact sender and MOM identity checks, explicit
resign and same-name rejoin using isolated logical participants. It provides a
baseline witness for MP3, not an implementation of a reduced profile. The
Agent Hub remains the owner of approved membership, job state, accepted results
and durable application records. Compare profiles against their specified
capabilities rather than mixing incompatible guarantees.

## Experimental algorithms

Cluster/failover deployment and alternative time/ownership algorithms remain
experimental. The supported deployment uses one authoritative server.
