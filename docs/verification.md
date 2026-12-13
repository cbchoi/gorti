# Verification results

The first table counts test executions. The second counts requirement records.
One test can check more than one requirement. The [save example](test-cases.md)
shows how to follow a record to a specific assertion and its test report.

## Linux service tests

The [19 October 2026 Linux campaign](https://github.com/cbchoi/gorti/blob/main/engineering/verification/linux-publication-validation-20261019.md)
assessed commit `4b11da478f423c0776f6ba6ae580f1670b61f2a9`.
It ran on Ubuntu 24.04 under WSL 2 with sources on the native Linux filesystem,
Go 1.22.2, Python 3.12.3, Temurin JDK 11.0.32.1, and Maven 3.9.16.

| Selection | Passed | Failed/errors | Skipped | Counting unit |
|---|---:|---:|---:|---|
| Go default build with race detector | 3,533 | 0 | 19 | Top-level tests in 80 packages |
| Go asynchronous build with race detector | 972 | 0 | 0 | Top-level tests in three packages |
| Python SDK and selected HLA services | 2,127 | 0 | 0 | Reported tests |
| Java SDK and live services | 581 | 0 | 7 | Reported invocations |
| Internal IVCT-inspired scenarios | 35 | 0 | 0 | Reported cases |

The Go counts exclude 7,020 passing subtests in the default build and 2,357
in the asynchronous build. The selections overlap. The 35 Python scenarios
call a live `rtid`; five use gorti wire helpers. They draw on the Integration,
Verification, and Certification Tool (IVCT) and run without that tool.

Sixteen default Go skips are asynchronous-only cases exercised in the tagged
run; three require FDD-schema resources. Java skips comprise one comparison
against an external IEEE API archive, three FDD-schema checks, and three
cross-binding fixtures. Static/protocol checks, lint, the strict documentation
build, and ten repeated determinism runs also passed. This campaign ran locally.

## Original mapping

The [23 October reconciliation](https://github.com/cbchoi/gorti/blob/main/engineering/verification/ieee1516-2010-execution-reconciliation-20261023.md)
checked all 205 linked test-source files against the retained campaign source.
They matched byte for byte. It added one focused reporting-guard execution;
it did not repeat the complete service campaign.

| Status | Records |
|---|---:|
| Applicable, passing linked invocations only | 635 |
| Applicable, linked results include skips | 4 |
| Not applicable | 48 |
| Unresolved | 25 |
| Total records | 712 |

In the original inventory, 639 applicable records had linked results.
Of 877 links, 870 led only to passing invocations and seven included skips.
One link with a skip belonged to a record classified as not applicable.

The four applicable records with skips are
`JAVA2010-API-EXACT-PACKAGE`, `JAVA2010-FDD-SCHEMA-VALIDITY`,
`JAVA2010-VALID-FDD-ADMISSION`, and `OMTSLICE2010-DIF-VALID-XML`.
Their missing resources are the external API archive or FDD schemas.

The unresolved records retain questions about source interpretation,
callback-exception responsibilities, custom-time conditions, and the
decomposition of state charts and tables.

## Corrected mapping

The audit compared the recorded requirement with the input and assertions of
each linked test, then located the invocation in a report. The AI-assisted
check covered 712 records and 464 original test targets. The authors reviewed
selected links. The inventory counts links, not independent human judgments.

| Inventory | Links | Distinct targets | Applicable records with a link |
|---|---:|---:|---:|
| Original | 877 | 464 | 639 of 639 |
| After removing five links and adding four | 876 | 463 | 637 of 639 |

Two disconnect records lack a supporting test: `FM2010-S3-PRE-A` (connection
precondition) and `FM2010-S3-EXCEPTION-B` (exception when disconnected).
The correction changes which assertions support a record. It reuses the
existing test reports. Grouping the active links in
`mapping-corrections/execution_reuse.json` by applicable requirement ID yields
633 records with only passing invocations, four with a skip (two also have
passing-only links), and two without a test. These counts describe which
results the records point to, not whether each requirement is fully satisfied.

The [evidence package](reproducibility.md) contains both inventories,
the change ledger and the report locator for each retained link.

## Original evidence classes

| Primary class | Requirement-test links | Distinct named targets |
|---|---:|---:|
| Service/SDK behavior | 766 | 388 |
| API/structure | 110 | 75 |
| Documentation/reporting | 1 | 1 |
| Total | 877 | 464 |

Behavioral evidence includes controlled unit/SDK tests and live service tests.
API/structure checks cover interface shape, encodings, time/handle helpers,
and FOM/MIM/XML parsing. The reporting guard tests the report tool, not an
RTI service. MOM reporting remains a service case.

The [classification guide](https://github.com/cbchoi/gorti/blob/main/engineering/verification/ieee1516-2010-test-case-guide.md)
identifies the sources and rules used for each class. A passing invocation
establishes the observations tested for those inputs.

## Service and cross-language coverage

Internal tests exercise federation, declaration, object, time, ownership, DDM,
synchronization, save/restore, MOM, Support, FOM handling, and encodings.
Live cases include dynamic FOM joins, Float64 and Integer64 time, timed saves,
callback recovery, SDK state restoration, and session controls.

Go/Python cases check timestamped delivery and grants under controlled peer
bounds. Java/Python cases check opaque parameter bytes, tags, order,
transport, producer identity, and evoked dispatch. The
[model integration example](model-integration.md) compares simulation trajectories
with an independent reference.

The [common Java suite](java-verification.md) pairs 688 methods across providers.
For [federation recovery](recovery.md), each gorti run is compared with its own
uninterrupted control. Neither experiment contributes to the Linux counts above.

## Run checks for your checkout

From the repository root, after [installing the required SDK tools](installation.md):

```text
go test ./...
python -m pytest pysdk/tests verification/common verification/gorti
mvn -f javasdk/pom.xml verify
```

To reproduce the table, also match its live endpoints, fixtures, build tags,
race settings, and selection filters. Use the
[Linux campaign commands](https://github.com/cbchoi/gorti/blob/main/engineering/verification/linux-publication-validation-20261019.md)
and SDK guides for those settings.

[Reproducibility](reproducibility.md) separates fresh executions from
aggregation of archived results. The
[STD](https://github.com/cbchoi/gorti/blob/main/engineering/specifications/current/STD.md)
records test design and acceptance criteria.
