# gorti

[![Manual validation](https://github.com/cbchoi/gorti/actions/workflows/ci.yml/badge.svg)](https://github.com/cbchoi/gorti/actions/workflows/ci.yml)
[![Documentation](https://github.com/cbchoi/gorti/actions/workflows/docs.yml/badge.svg)](https://github.com/cbchoi/gorti/actions/workflows/docs.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.23619048.svg)](https://doi.org/10.5281/zenodo.23619048)

gorti is an open-source Run-Time Infrastructure (RTI) written in Go, targeting
the IEEE 1516-2010 High Level Architecture (HLA) family. It connects Go, Python,
and Java federates through a standalone server.

In the [queue example](docs/model-integration.md), Python generates jobs and
collects completions while a Go workstation runs the queue. The models keep
their own transition functions. The federates exchange timestamps and job
data through `rtid`.

[Documentation](https://gorti.readthedocs.io/en/latest/) |
[Release 1.0.1](https://github.com/cbchoi/gorti/releases/tag/1.0.1) |
[Installation](docs/installation.md) |
[Examples](examples/README.md)

## Quickstart

Install Git and Go 1.22 or later:

```bash
git clone --branch 1.0.1 https://github.com/cbchoi/gorti.git
cd gorti
```

Linux:

```bash
bash examples/go-tar-wait/run.sh
```

Windows PowerShell:

```powershell
.\examples\go-tar-wait\run.ps1
```

The launcher starts an RTI server and two independent federates. One requests
time 5 while its peer stays at time 0 for three seconds. It checks that the
grant waits for the peer, then stops its child processes. A successful run
ends with `go-tar-wait: PASS`.

See the [quickstart guide](docs/quickstart.md) for separate-terminal commands.

## Services and SDKs

One authoritative `rtid` process manages local or remote federates. Services
include federation, declaration, object, time, ownership, DDM, synchronization,
save/restore, MOM, and Support. Federations use Float64 or Integer64 logical time.

| SDK | Interface |
|---|---|
| [Go](rti/pkg/federate/) | Native federate API, LocalLRC, and confirmed calls |
| [Python](pysdk/README.md) | Async API, ambassador adapter, and pyjevsim bridge |
| [Java](javasdk/README.md) | `hla.rti1516e` provider, evoked callbacks, and encoding helpers |

The [runtime guide](docs/user-guide.md) covers FOMs, callbacks, and the SDK
lifecycle. [Operations](docs/operations.md) covers configuration, security,
save storage, and the optional audit/replay plugin.

## Connect existing models

The [Python-Go queue example](docs/model-integration.md) reuses pyjevsim source
and sink models and connects them to a Go FCFS workstation. Timestamped
interactions carry jobs and completions. The runner checks each trajectory
against an independent reference.

From an activated Python 3.11+ environment:

```bash
python -m pip install -e './pysdk[dev,pyjevsim]'
python -m rti1516e._proto
bash examples/multilanguage-queue/run.sh --output /tmp/gorti-model-results
```

On Windows, replace the last command with:

```powershell
.\examples\multilanguage-queue\run.ps1 --output D:\results\gorti-model-results
```

Use a new output directory outside the repository. The guide explains the
FOM, encodings, time coordination, and recorded model results.

## SDK references

Look up [Go methods](docs/api-go.md), [Python calls](docs/api-python.md)
and [Java service and callback signatures](docs/api-java.md).
The [queue example](examples/multilanguage-queue/) connects Python models
to a Go workstation. See [Java service cases](docs/java-verification.md)
for a test that uses the same input and assertion with two providers.

## Tests and performance

| Question | Where to look |
|---|---|
| How does a clause become a test? | [Lookahead and save examples](docs/test-cases.md) and [verification results](docs/verification.md), including corrections and skips |
| Which Java checks ran on both RTIs? | [688 paired methods and requirement links](verification/verification-v1/) and the [initial five invocations](verification/cross-rti/RESULTS.md) |
| Can a replacement subscriber resume? | [Same-name rejoin after interruption](docs/recovery.md) and uninterrupted gorti controls |
| Can I run a third-party federate? | [Portico Restaurant example](docs/java-verification.md#running-an-external-federate) with the 1.0.1 server |
| How did 1.0.0 perform? | [DEVStone-HLA results](docs/performance.md) for tag 1.0.0, earlier builds and the separate Go client comparison |
| Where are the inputs and raw reports? | [Archive index and commands](docs/reproducibility.md) for recalculating the results without installing either RTI |

## Development and education

Follow a [Java interaction](docs/architecture.md) from the publisher to the
subscriber. In the [time-management exercise](docs/education.md), change
one strategy and check whether a request for time 7 waits or receives a grant.
The [design goals](https://github.com/cbchoi/gorti/blob/17cef88bef2d1be176f62cde35ce3adbe4834439/engineering/specifications/current/SRS.md#11-users-and-design-goals)
link each task to its implementation and tests.

| Document | Contents |
|---|---|
| [SRS](engineering/specifications/current/SRS.md) | Requirements and constraints |
| [SDD](engineering/specifications/current/SDD.md) | Architecture and algorithms |
| [IDD](engineering/specifications/current/IDD.md) | Service and wire interfaces |
| [STD](engineering/specifications/current/STD.md) | Test design and expected results |

See [CONTRIBUTING.md](CONTRIBUTING.md) for development tools and checks.

## Repository layout

| Path | Contents |
|---|---|
| [`rti/`](rti/) | Server, HLA services, adapters, and Go SDK |
| [`pysdk/`](pysdk/) / [`javasdk/`](javasdk/) | Python and Java SDKs |
| [`examples/`](examples/) | Federations and model adapters |
| [`tests/`](tests/) / [`verification/`](verification/) | Tests and service comparison tools |
| [`benchmark/`](benchmark/) | Performance experiments |
| [`docs/`](docs/) | User documentation |
| [`engineering/`](engineering/) | Specifications, traceability, and technical reports |

Report problems through [GitHub Issues](https://github.com/cbchoi/gorti/issues).
Citation metadata is in [CITATION.cff](CITATION.cff).
The project license is [MIT](LICENSE); third-party components retain their own
licenses.
