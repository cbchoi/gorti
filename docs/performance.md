# Performance

## Workload

DEVStone-HLA generates receive-order object updates and interactions from a
deterministic model hierarchy. HI width/depth 10 with 100 external events
produces 40,600 attribute reflections and 40,600 received interactions per trial.

The primary metrics are receiver completion time and received-callback
throughput. API return, local queue admission, and remote acknowledgement are
separate completion boundaries.

## Compare the public build with Portico

Each trial used two fresh federate processes on a Windows 11 host (Intel
Core i7-12700, 20 logical CPUs) over loopback TCP. Portico 2.1.4 ran Java
federates. gorti ran Go federates and a separate server with the HLA core
profile, `callback_async` and LocalLRC batches of 32. Both sides used the
same FOM and binary plans. Each event carried a four-byte sequence and a
20-byte HLAASCIIstring.

Both Go executables in this experiment came from tag `1.0.0` (Go 1.26.5,
Windows amd64, CGO disabled). The Java verifier exported the receive
timestamps it already captured. The public archive includes that patch.

| Same-day session | Portico callbacks/s | gorti callbacks/s | gorti / Portico [95% CI] |
|---|---:|---:|---|
| S2 | 47,645 | 71,887 | 1.509 [1.205, 1.791] |
| S3 | 34,311 | 72,666 | 2.118 [1.901, 2.303] |

S1 stopped before any measured trial. A diagnostic timing file in the
participant directory caused the verifier to reject the output. In S2 and
S3 the file was written outside that directory. The
[release-build-v1 archive](https://github.com/cbchoi/gorti-recovery-evidence/releases/tag/release-build-v1)
contains the two completed sessions. The sessions ran on the same day with
120 seconds between them. From S2 to S3 gorti's rate rose 1.1%
and Portico's fell 28.0%. The drop in the denominator explains most of the
increase in the ratio.

### What changed in the Java processes?

The collector sampled process CPU time and matched garbage-collection (GC)
pauses to each subscriber receive window. Means below use only windows
with recorded samples. Counts in parentheses are out of 40 Portico trials.

| Session | JVM | Mean process CPU seconds | Mean GC overlap, ms |
|---|---|---:|---:|
| S2 | Publisher | 4.264 (38) | 31.124 (39) |
| S2 | Subscriber | 2.824 (38) | 19.431 (39) |
| S3 | Publisher | 4.133 (32) | 38.014 (33) |
| S3 | Subscriber | 2.770 (32) | 23.548 (33) |

The recorded subscriber pauses overlapped the receive window by about
4 ms more in S3. Process CPU time sums work across cores. These samples
cover different subsets of trials and do not isolate the cause of the slowdown.
Use `window-diagnostics.csv` in the archive for individual windows.

## Earlier Go clients

The original sessions used different Go client binaries. The gorti server,
Portico JAR, Java runtime, Java participants and FOM stayed fixed. The later
client came from a modified checkout at `4852206bdfcf`. Its executable hash
identifies the measured build; the commit alone cannot recreate it.

| Campaign | Portico mean time (s) | gorti mean time (s) | Portico callbacks/s | gorti callbacks/s | gorti/Portico throughput ratio, 95% CI |
|---|---:|---:|---:|---:|---|
| Original 1, earlier client | 0.920 | 1.162 | 88,284 | 69,862 | 0.791 [0.581, 1.045] |
| Original 2, later client | 2.272 | 1.413 | 35,742 | 57,462 | 1.608 [1.320, 1.924] |
| Repeat 1, later client | 1.322 | 1.102 | 61,400 | 73,653 | 1.200 [0.953, 1.452] |
| Repeat 2, later client | 2.107 | 1.057 | 38,542 | 76,799 | 1.993 [1.932, 2.054] |
| Repeat 3, later client | 2.063 | 1.056 | 39,352 | 76,868 | 1.953 [1.919, 1.987] |

From original session 1 to 2, Portico's throughput fell 59.5% and gorti's
fell 17.7%. The **60.8%** difference compares the two RTIs within original
session 2. In a [separate client comparison](https://github.com/cbchoi/gorti/blob/17cef88bef2d1be176f62cde35ce3adbe4834439/benchmark/callback-reporting/historical-results-20261007-08.md),
the later Go client delivered **4.88%** more callbacks per second than the
earlier client against the same server (95% CI: 1.38% to 8.84%).

The [fixed-build-v1 archive](https://github.com/cbchoi/gorti-recovery-evidence/releases/tag/fixed-build-v1)
labels the three repeats S1, S2 and S3. These are different sessions from
the public-build measurements above. All three repeated original session 2
with the same binaries, inputs and trial order. The first interval includes
equal throughput; the next two lie above one.

## Measurement boundary

The receiver starts timing before `VERIFY_START`. Go timestamps each event
at dequeue before `DispatchEvent`; Java timestamps it at callback entry.
The last validated event sets the endpoint. Final validation, teardown and
gorti's report-acknowledgement drain must succeed outside that interval.

Each trial uses fresh processes and 128 warm-up operations per channel.
Portico logging is off, gorti logs errors, and participants write compact
summaries. The results concern same-host, two-federate receive-order traffic.

Five warm-up blocks precede 20 measured blocks. Ten run Portico, gorti,
gorti, Portico (ABBA); ten reverse that order (BAAB). Each RTI therefore
contributes 40 measured trials and 3,248,000 callbacks per completed session.

Divide that count by the sum of the 40 receive times in seconds. Divide
gorti's rate by Portico's rate **in the same session**. For each of 10,000
bootstrap draws (seed 1516), sample ten whole blocks with replacement from
each order and recompute the ratio. The 2.5th and 97.5th percentiles describe
variation within that session. The [archive guide](reproducibility.md)
lists the files and commands for checking each estimate.

## Processor affinity diagnostic

These six short blocks used a single plan (seed 1521) and fresh processes
for each trial. They used the public-build binaries, but not the 20-block
crossover design. Each condition ran once per block, with 128 warm-up
operations per channel. All 18 trials delivered 81,200 callbacks each.

- **A:** Portico, all 20 logical CPUs available.
- **P:** Portico, restricted to 16 logical CPUs on the eight performance cores.
- **G:** gorti, restricted to the same 16 logical CPUs.

| Block | Order | A (callbacks/s) | P (callbacks/s) | G (callbacks/s) |
|---|---|---:|---:|---:|
| 1 | APG | 129,501 | 98,123 | 59,296 |
| 2 | PGA | 15,050 | 123,227 | 67,119 |
| 3 | GAP | 133,637 | 129,234 | 52,986 |
| 4 | GPA | 120,884 | 124,320 | 72,517 |
| 5 | PAG | 130,661 | 130,270 | 73,364 |
| 6 | AGP | 130,267 | 115,784 | 71,549 |
| Median | | 129,884 | 123,773 | 69,334 |

Both Java conditions used G1, a fixed 512 MiB heap and ActiveProcessorCount=16.
Go used GOMAXPROCS=16. Each child process's affinity mask was checked.
P exceeded G in all six blocks but exceeded A in only two. The median of
the six paired P/A ratios was 0.982. In A2, publisher and subscriber GC
pauses overlapped the 5.395 s receive interval by about 110 and 25 ms.
The two pause totals can overlap and do not account for the delay.

The masks describe eligible CPUs, not thread placement. Restricting the mask
also changes the CPU count. Concurrent host activity was not controlled.
These observations do not identify the cause of the earlier session reversal.
The [18 trial records](https://github.com/cbchoi/gorti/blob/main/verification/verification-v1/affinity.csv)
give the actual timings. The [verification package](https://github.com/cbchoi/gorti-recovery-evidence/releases/tag/verification-v1) supplies
the input plan, receiver summaries, 24 JVM logs and calculation script.

## Runtime settings

The default `gorti-hla-core` profile runs without audit journaling. The optional
`auditreplay` plugin adds event encoding and storage. Measure that profile
separately.

Confirmed calls wait for a server result. LocalLRC calls return on local
admission and expose remote completion through await/drain operations.
Callback reporting is synchronous by default; the `callback_async` build
pipelines eligible reports.

Record the following settings when comparing runs:

| Setting | Required detail |
|---|---|
| Server | HLA core or audit/replay; logging level |
| Producer | Confirmed or LocalLRC; batch size and ACK counters |
| Callback reporting | Build tag and binary hashes |
| Timing | Receiver completion, callback-body completion, or report drain |
| Workload | FOM, payload size/seed, counts, RO or TSO |
| Topology | Federate count, process placement, hosts, and network |

Use the [LocalLRC guide](local-lrc.md) for completion behavior, the
[callback-reporting guide](https://github.com/cbchoi/gorti/blob/main/benchmark/callback-reporting/README.md)
for build commands, and the [benchmark guide](benchmark.md) for execution.
