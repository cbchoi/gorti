# Testing Java federates across providers

The [Java API](api-java.md) defines the call signatures. To see what a test actually checks, start with its input and the first observable response. A method can stop before reaching the assertion in its name.

## Follow a service call

1. Find `declaration_object.unpublishedInteractionSendIsRejected` in the [case table](https://github.com/cbchoi/gorti/blob/main/verification/verification-v1/cases.csv). The publisher declares `Pulse`, withdraws publication, then tries to send it. Both providers raised `InteractionClassNotPublished`.
2. Look up the linked IDs in the [requirement table](https://github.com/cbchoi/gorti/blob/main/verification/verification-v1/requirements.csv). The row names the relevant clauses, test methods and scope.
3. Extract [gorti-verification-v1.zip](https://github.com/cbchoi/gorti-recovery-evidence/releases/tag/verification-v1). Resolve each report path relative to `common/reports/`. The Java source is under `common/verification/cross-rti/suite/java/`. Use `python -B check.py` in the extracted root to recalculate the counts.

In a second case, `publishRejectsUnavailableRootAttribute`, the caller tried to publish a child attribute at the root class. Portico raised the expected `AttributeNotDefined`; gorti accepted the request. Three other tests on the measured gorti server stopped when the local object deletion RPC returned `UNIMPLEMENTED`.

## Common Java suite

Each of 688 methods ran with the same inputs and assertions on both providers. The runner selected the provider and created a fresh JVM per method. Some cases share a JVM between ambassadors; others start separate processes. The catalogue describes each topology. The [base checkout](https://github.com/cbchoi/gorti/tree/81ebdf278053f22500f0e76ec8f4ceed149fb1cc) needs the test overlay in the ZIP. See its `common/verification/cross-rti/suite/RESULTS.md` for fixture corrections, rerun policy and binary hashes.

| Test group | Both passed | gorti only | Portico only | Neither | Methods |
|---|---:|---:|---:|---:|---:|
| Other services without a save or restore | 83 | 322 | 4 | 73 | 482 |
| Other services during a save or restore | 0 | 18 | 0 | 2 | 20 |
| Save and restore services | 0 | 88 | 0 | 10 | 98 |
| Helpers and encodings | 30 | 22 | 0 | 0 | 52 |
| API signatures | 36 | 0 | 0 | 0 | 36 |
| Total | 149 | 450 | 4 | 85 | 688 |

Of the 688 methods, 600 test RTI services, 52 check helpers and encodings, and 36 check API signatures. The catalogue assigns 98 service tests to `save_restore` and 502 to other services. Of those 502, 20 require a save or restore to be in progress before the test can exercise the target service. The other 482 require neither operation. Both RTIs passed 83 of those 482 tests.

Portico 2.1.4's Java 1516e binding does not implement the tested save and restore requests. For example, `fm.joinDuringRestoreRejected` timed out waiting for save initiation. It never tested whether a join during restore would be rejected. The table counts method outcomes, not independent defects or conformance rates.

### Which tests depend on save or restore?

In [cases.csv](https://github.com/cbchoi/gorti/blob/main/verification/verification-v1/cases.csv), select `service-behavior` in `evidence_kind` and exclude `save_restore` in `service`. Use the case names below to identify the 20 methods. The `java_target` column points to the source in the ZIP.

| Service under test | Case names | Methods | gorti only | Neither |
|---|---|---:|---:|---:|
| Federation management | `fm.` cases with `DuringSave` or `DuringRestore` | 6 | 6 | 0 |
| Ownership and data distribution | `ownership-ddm.` cases with `DuringSave` or `DuringRestore` | 8 | 8 | 0 |
| Support | `support.saveEntryRejectsBothCallbackSwitches`, `support.restoreEntryRejectsBothCallbackSwitches` | 2 | 2 | 0 |
| Management Object Model | `mom.advanced.` cases ending in `DuringCheckpoint` | 4 | 2 | 2 |

Of 639 applicable requirement records, 580 link to common Java cases, 34 lack a common case and 25 require observations outside this suite. Those 25 applicable records are different from the 25 whose **applicability** remains unresolved. The [Linux campaign and corrected mappings](verification.md) use different tests and counts. The [earlier five invocations](recovery.md) are a separate convenience sample, not a subset to add to these totals.

## Running an external federate

The Restaurant example from Portico 2.1.4 provides two Java files and four FOM modules. The launcher compiles with Portico's JAR but runs the resulting classes with the gorti Java provider and its dependencies. The class and FOM hashes match across the two launches.

- The 1.0.0 server rejected a synchronization point and dimension types declared in another module during federation creation.
- The 1.0.1 server loaded the same four modules. One federate joined, synchronized, published and subscribed, registered an object, received grants 1 through 20, deleted the object, resigned and destroyed the federation.

Use the [1.0.1 release attachment](https://github.com/cbchoi/gorti/releases/download/1.0.1/restaurant-1.0.1.zip) for the launcher, paired logs and hashes. Supply the upstream distribution separately. The earlier verification-v1 ZIP records a development patch; do not apply it to 1.0.1. The Java example can exit with status zero after reporting an exception, so the launcher checks the grant sequence and lifecycle messages.

This is a single-federate example. For a two-participant case, see [same-name rejoin and federation restore](recovery.md).
