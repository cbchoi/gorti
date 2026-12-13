# Architecture

gorti runs one authoritative RTI server and connects independent federate
processes through a versioned Protobuf/gRPC protocol. Go, Python, and Java
SDKs translate service calls and callbacks. The Go LocalLRC also maintains
client-side admission state and a send queue; the server owns federation state
and validates committed operations.

```mermaid
flowchart LR
    M["Simulation model"] --> SDK["Go / Python / Java SDK"]
    SDK --> W["gRPC + Protobuf"]
    W --> A["Network adapters"]
    A --> H["HLA service modules"]
    H --> D["Delivery adapter"]
    D --> W
    H -. optional ports .-> P["Audit and save adapters"]
```

## Follow a Java interaction

1. The publisher calls `sendInteraction` with the class handle, encoded
   parameters and a user tag. The Java SDK sends the request to `rtid`.
2. The server decodes the request, checks publication and selects subscribers.
   The delivery adapter reserves space for the whole group before it queues
   any callback. If one queue lacks room, the reservation fails.
3. The publisher's call returns on the server reply. The subscriber receives
   the event on its callback stream and calls `evokeMultipleCallbacks` to
   dispatch `receiveInteraction`. The [Java control](https://github.com/cbchoi/gorti/blob/17cef88bef2d1be176f62cde35ce3adbe4834439/verification/cross-rti/RESULTS.md)
   checks four parameter bytes, a four-byte tag and exactly one delivery.

The Go [LocalLRC](local-lrc.md) can accept a call locally. For those calls,
`FlushLocalLRC` waits for the server acknowledgement. Neither acknowledgement
reports when the subscriber's application code finished.

## Protocol and model changes

The SDKs generate bindings from `rti.v1`. The server loads FOM modules when
the federation is created or a federate joins. Adding a FOM class therefore
changes the model definition without rebuilding the service protocol.

The HLA 4 Federate Protocol and gorti both use Protobuf messages. A client
still needs the matching RPCs, session rules and acknowledgements. A gorti
client uses `rti.v1`, not an HLA 4 endpoint. Reconnecting resumes communication;
[restoring a checkpoint](recovery.md) resets the federation to saved state.

## Server modules

The server keeps HLA behavior separate from transport and storage concerns:

| Area | Modules | Purpose |
|---|---|---|
| HLA services | `federation`, `declaration`, `object`, `time`, `ownership`, `ddm`, `synchronization`, `save_restore`, `mom`, `support` | Validate and apply federation state transitions |
| Application | `configuration`, `composition`, `lifecycle`, `server` | Select policies and assemble a runnable process |
| Adapters | `grpc`, `protobuf`, `delivery`, `eventlog`, `savebundle`, `sdkstate`, `auth`, `observability`, `dds` | Transport, storage, SDK checkpoint translation, security, and operations |
| Extensions | `rti/experiments/algorithms`, `rti/internal/compatibility/researchconfig` | Compile and select optional algorithm variants |

HLA services produce typed domain callbacks. The gRPC adapter converts those
callbacks to wire messages. The delivery adapter manages reservations, outboxes,
and batching; the gRPC and SDK stream code handle acknowledgements. Snapshot and
event-log adapters preserve the existing persisted formats without introducing
Protobuf or filesystem dependencies into HLA service code.

## Dependency rule

`go test ./tests/architecture` checks that HLA service packages import no
gRPC, generated Protobuf, metrics, HTTP or filesystem packages. It also
compares the wire descriptor and RPC list with a stored fingerprint.

## Time and recovery

Each federation selects `HLAfloat64Time` or `HLAinteger64Time`. Typed managers
preserve that representation through service calls, callbacks, and snapshots.
Save bundles include federation state and supported SDK checkpoints. Callback
entry, completion, and acknowledged results are tracked separately so restore
can replay pending callbacks and report known outcomes without rerunning their
application handlers.

The default HLA core profile has no audit journal. The optional `auditreplay`
plugin supplies event recording and replay. Save/restore uses the savebundle
and SDK-state adapters independently of that plugin.

## Algorithm extensions

Default HLA algorithms remain with their service modules. Experimental LBTS,
grant, or ownership strategies live outside the core and are selected when the
server is composed. Algorithm changes can retain the existing wire interface.

## Read the implementation

The [education guide](education.md) connects these modules to the current
SRS, SDD, IDD, and STD and provides exercises in model reuse, test design,
and algorithm changes. [Test-case design](test-cases.md) follows a concrete
time-management requirement into a live SDK assertion.

The diagram shows runtime message flow. Service packages depend on domain
types and ports; application composition supplies their adapters.
