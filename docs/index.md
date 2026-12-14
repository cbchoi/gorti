# gorti documentation

gorti is an open-source RTI written in Go, targeting the IEEE 1516-2010 HLA
family. One server coordinates federates written in Go, Python, and Java.
Models retain their own logic; federate adapters connect their inputs,
outputs, and execution steps to HLA services.

## Start here

| Task | Guide |
|---|---|
| Install the server and an SDK | [Installation](installation.md) |
| Run a server and two time-coordinated federates | [Quickstart](quickstart.md) |
| Connect existing Python models to a Go model | [Model integration](model-integration.md) |
| Write or adapt a federate | [Runtime and SDKs](user-guide.md) |
| Look up SDK calls and callbacks | [Go](api-go.md), [Python](api-python.md), [Java](api-java.md) |
| Configure a server for other hosts | [Operations and security](operations.md) |
| Study or change a service algorithm | [Architecture](architecture.md) and [education](education.md) |

The [example catalog](https://github.com/cbchoi/gorti/blob/main/examples/README.md)
provides Windows and Linux launchers, including Java object and interaction
exchange.

## Services and deployment

The supported topology is one authoritative `rtid` process with local or remote
federates. It provides federation, declaration, object, time, ownership, DDM,
synchronization, save/restore, MOM, and Support services. Federations select
Float64 or Integer64 logical time. The default HLA core profile runs without
the optional audit journal.

For a first run, bind all endpoints to `127.0.0.1`. The unqualified federate
and metrics defaults, `:8442` and `:9090`, listen on all interfaces; the admin
default is plaintext on `localhost:8443`.
Read [operations](operations.md) before exposing them.

## Test cases and experiments

- Trace a [lookahead bound](test-cases.md) to a Java assertion and check the
  [original and corrected requirement links](verification.md).
- Inspect [688 paired Java methods and the Restaurant example](java-verification.md).
- Compare a [replacement subscriber](recovery.md) with a subscriber that
  stayed connected. Check which values, tags and time grants each received.
- Compare [receive-order throughput](performance.md) by client build and session.
- Download the [reports and analysis scripts](reproducibility.md) to check
  model trajectories, test outcomes and rates offline.

## Project links

- [Source and issue tracker](https://github.com/cbchoi/gorti)
- [Release 1.0.1](releases/1.0.1.md)
- [Release 1.0.0](releases/1.0.0.md)
- [Citation metadata](citation.md)
- [Development roadmap](roadmap.md)
