# Retained verification and benchmark evidence

Download `gorti-softwarex-evidence-r1.zip` from the
[evidence-r1 release](https://github.com/cbchoi/gorti/releases/tag/evidence-r1).
The reports are in this attachment. GitHub's automatic ZIP contains the source tree.

Archive size: 72,380,707 bytes. SHA-256:

```text
f41baa119b20c2a90015c676684dfc37a022019ec52d99acf701c93d5dd37ed2
```

## Contents

| Evidence | Scope |
|---|---|
| Historical service tests | 75 retained report files; Go, Python, Java, and internal IVCT-inspired scenarios |
| Model integration | Nine runs, 900 jobs, 1,800 data callbacks |
| Performance | Two Portico/gorti sessions and a separate gorti client-build comparison; 300 trials including warm-up |
| Requirements mapping | Historical inventory, corrected inventory, and correction ledger; unresolved interpretations remain open |
| Provenance | Original/public hashes, path-redaction records, selected test sources, and recorded execution settings |

The archive has 1,979 files, including a manifest for 1,978 payload files. Local
paths and host metadata have been redacted in identified public copies. No RTI
binaries, JDK, dependency cache, IEEE PDFs, manuscript/reviewer PDFs, credentials,
student records, or private redaction map are included.

The labels "publication candidate" and "not published" in the archived notes
predate the public release. The original notices still apply to software,
third-party material and standards.

## Recalculate the results

Extract the ZIP into a new directory. From the extracted
`gorti-softwarex-evidence-r1` folder, use Python 3.12+ and the standard library:

```text
python -B verify_package.py
python -B reanalyze.py --output reanalysis-output
```

Python 3.14.0 was used for the recorded check. Use a new output directory.
Neither command runs an RTI or downloads dependencies. The reanalysis recounts
test reports, checks model trajectories, recalculates the three performance
comparisons, and checks the mapping records. The output is `results.json` and
regenerated historical mapping tables. A failed hash or numerical comparison
returns a nonzero exit status.

For source inspection without downloading all raw reports, [`package/`](https://github.com/cbchoi/gorti/tree/evidence-r1/verification/evidence-r1/package/)
contains byte-identical copies of the archive's two entry-point scripts, retained
estimator, and each performance session's settings, schedule, workload, and
summary. These are selected files, not a complete extracted package. Run the
commands above from the full extraction; the scripts deliberately resolve
their inputs relative to that package root.

## Reading the results

The [verification tables](../../docs/verification.md) count test invocations
and requirement records separately. The corrected inventory links 637 of 639
applicable records to tests. Two disconnect records lack a test, and 25
records await an applicability decision.

The two RTI sessions give different orderings. Their gorti/Portico throughput
ratios are 0.791331 and 1.607678, with within-session 95% intervals
[0.581295, 1.045097] and [1.319672, 1.924452]. The separate client-build comparison
gives a 4.88% difference [1.38%, 8.84%]. Complete source snapshots for the measured
modified builds are unavailable. The comparison measures the difference between two binaries.
See the [performance methods](https://github.com/cbchoi/gorti/blob/17cef88bef2d1be176f62cde35ce3adbe4834439/benchmark/callback-reporting/historical-results-20261007-08.md).

The [archive index](../../docs/reproducibility.md) links the later Java
transfer, same-name recovery, three fixed-build repeats and public release
measurements to their own reports.
