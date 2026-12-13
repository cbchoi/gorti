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
| Services except save/restore | 83 | 340 | 4 | 75 | 502 |
| Save/restore | 0 | 88 | 0 | 10 | 98 |
| Helpers and encodings | 30 | 22 | 0 | 0 | 52 |
| API shape | 36 | 0 | 0 | 0 | 36 |
| Total | 149 | 450 | 4 | 85 | 688 |

The Portico 2.1.4 Java 1516e provider does not implement the tested save or restore requests. Those 98 methods remain in the inventory but are separate from the other service cases. Even outside that group, a missing prerequisite can stop several tests. For example, a time comparison can fail before the method requests a grant. The table counts methods, not independent defects or conformance rates.

Of 639 applicable requirement records, 580 link to common Java cases, 34 lack a common case and 25 require observations outside this suite. Those 25 applicable records are different from the 25 whose **applicability** remains unresolved. The [Linux campaign and corrected mappings](verification.md) use different tests and counts. The [earlier five invocations](recovery.md) are a separate convenience sample, not a subset to add to these totals.

## Running an external federate

The Restaurant example from Portico 2.1.4 provides two Java files and four FOM modules. The launcher compiles with Portico's JAR but runs the resulting classes with the gorti Java provider and its dependencies. The class and FOM hashes match across the two launches.

- The 1.0.0 server rejected a synchronization point and dimension types declared in another module during federation creation.
- With the parser patch, one federate joined, registered an object, advanced through 20 grants, deleted the object, resigned and destroyed the federation. This run did not test communication between two federates.

The patch is not in the 1.0.0 release. The ZIP includes `restaurant/fom.patch`, the launcher, hashes and logs for both builds. Supply the upstream distribution separately. For a two-participant example, see [same-name rejoin and federation restore](recovery.md).
