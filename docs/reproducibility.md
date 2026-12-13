# Reproducibility

| Task | Guide or input |
|---|---|
| Run the Python-Go model | [Model integration](model-integration.md) |
| Run service tests | [Verification](verification.md) |
| Regenerate requirement tables | Reconciled input, classification manifest, and execution reports |
| Compare RTI performance | [Benchmark](benchmark.md) and [performance results](performance.md) |

## Find the reports for a result

The archive names identify the experiment. Session numbers repeat across
archives. Run the commands from each extracted directory with Python 3.12+.

| Result | Download | Inspect |
|---|---|---|
| Original tests, model runs, two original RTI sessions and Go client comparison | [evidence-r1](https://github.com/cbchoi/gorti/releases/tag/evidence-r1), `gorti-softwarex-evidence-r1.zip` | 75 service reports, nine trajectories, three comparisons and the corrected links |
| Five Java invocations and the separate receive-order control | [Service transfer](https://github.com/cbchoi/gorti/tree/17cef88bef2d1be176f62cde35ce3adbe4834439/verification/cross-rti/results) | `attempt-02`, `gorti-control-01` and the two delivery controls |
| Same-name rejoin, TAR and NMR | [recovery-v1](https://github.com/cbchoi/gorti-recovery-evidence/tree/recovery-v1), tagged source | `primary/` for 24 runs and `latin1/` for eight diagnostic runs |
| Three repeats with the second historical Go client | [fixed-build-v1](https://github.com/cbchoi/gorti-recovery-evidence/releases/tag/fixed-build-v1), `gorti-portico-fixed-build-v1.zip` | S1 to S3 correspond to Repeat 1 to Repeat 3 |
| Public tag 1.0.0 | [release-build-v1](https://github.com/cbchoi/gorti-recovery-evidence/releases/tag/release-build-v1), `gorti-release-build-v1.zip` | S2 and S3, CPU and GC diagnostics and the timing patch |
| Common Java suite, Restaurant and affinity | [verification-v1](https://github.com/cbchoi/gorti-recovery-evidence/releases/tag/verification-v1), `gorti-verification-v1.zip` | 688 methods, 1,376 redacted JUnit reports, two Restaurant runs and six diagnostic blocks |

### Paired Java results and affinity

After extraction run `python -B check.py` at the root. In a working copy use
`python -B affinity/summary.py` to regenerate the diagnostic CSV from the
measured intervals and JVM logs. The [table index](https://github.com/cbchoi/gorti/tree/main/verification/verification-v1)
includes the ZIP checksum, method and requirement tables, and trial data.
See [Java service cases](java-verification.md) for the first failed checks.

### Source and data archives

The [Zenodo evidence-r1 DOI](https://doi.org/10.5281/zenodo.24325816)
identifies a GitHub source snapshot. For the raw execution reports use the
separate ZIP attached to the evidence-r1 GitHub release above.

### Recovery and benchmark archives

For recovery, download the tagged source or run:

```bash
git -c core.autocrlf=false clone --depth 1 --branch recovery-v1 https://github.com/cbchoi/gorti-recovery-evidence.git
cd gorti-recovery-evidence
python -B verify.py
```

The clone command preserves line endings so that file hashes match on Windows.
For each benchmark, extract the **named ZIP asset** in a separate directory.
The automatic source download contains the recovery experiment. Run
`python -B verify.py` from the directory containing `SHA256.json` to verify
the participant reports and recalculate the rates and intervals. Use
`python -B report.py` in a second copy of the public-build extraction
to regenerate the CSV files, including CPU and GC observations.

See [recovery](recovery.md) for the first unmet assertions and
[performance](performance.md) for the calculation and trial counts.

### Original reports and corrected mapping

The [evidence-r1 data release](https://github.com/cbchoi/gorti/releases/tag/evidence-r1)
provides the retained service-test reports, nine model runs, three separate
performance campaigns, and requirements-mapping corrections. Download the named
`gorti-softwarex-evidence-r1.zip` asset, not GitHub's automatic source archive.
It is separate from the software 1.0.0 archive.

From the extracted package root, use Python 3.12+:

```text
python -B verify_package.py
python -B reanalyze.py --output reanalysis-output
```

These commands check the files and recompute results without running an RTI.
Open `reanalysis-output/results.json` for the counts and comparisons. The
[evidence guide](https://github.com/cbchoi/gorti/blob/evidence-r1/verification/evidence-r1/README.md)
gives the archive checksum, file locations, observation boundaries, and selected
analysis/configuration sources. It distinguishes the historical mapping from its
corrections and the two RTI sessions from the separate client-build comparison.

## Model and service runs

After [installing the model dependencies](model-integration.md), run from the
repository root:

=== "Linux"

    ```bash
    bash examples/multilanguage-queue/run.sh \
      --output /tmp/gorti-model-results \
      --jobs 100 --repeats 3 --seed 1516
    ```

=== "Windows PowerShell"

    ```powershell
    .\examples\multilanguage-queue\run.ps1 `
      --output D:\results\gorti-model-results `
      --jobs 100 --repeats 3 --seed 1516
    ```

Use a new output directory. Retain inputs, reference and observed trajectories,
checks, process identities, and source/binary hashes.

For service tests, match the selections, build tags, fixtures, and environment
in the [Linux validation report](https://github.com/cbchoi/gorti/blob/main/engineering/verification/linux-publication-validation-20261019.md).
Record the checkout, local changes, and execution date with each report.

## Export tables from a local report collection

The [exporter](https://github.com/cbchoi/gorti/blob/main/scripts/summarize_requirement_results.py)
aggregates existing execution results. For a new collection, supply the
reconciled input, the reports it references and the matching
[classification manifest](https://github.com/cbchoi/gorti/blob/main/engineering/verification/requirements2010-evidence-classes-20261023.json).
With those inputs, run:

=== "Linux"

    ```bash
    python scripts/summarize_requirement_results.py \
      --reconciled /path/to/archive/traceability/reconciled-input.json \
      --classes engineering/verification/requirements2010-evidence-classes-20261023.json \
      --artifact-root /path/to/archive \
      --output /tmp/gorti-requirement-tables
    ```

=== "Windows PowerShell"

    ```powershell
    python scripts/summarize_requirement_results.py `
      --reconciled D:\evidence\archive\traceability\reconciled-input.json `
      --classes engineering/verification/requirements2010-evidence-classes-20261023.json `
      --artifact-root D:\evidence\archive `
      --output D:\results\gorti-requirement-tables
    ```

Replace the input paths and use a fresh output directory; the exporter can
overwrite its output files. It checks classifications and report hashes,
then writes two CSV tables, a JSON summary, and `reproduction-checks.json`.
The optional `--source-root` checks test-file hashes against matching source.
It does not execute service tests.

## Performance designs

| Runner | Design | Primary measurement |
|---|---|---|
| [Paired DEVStone-HLA](benchmark.md) | Five warm-up pairs, 30 measured AB/BA pairs | Receiver completion |
| [Callback-reporting comparison](https://github.com/cbchoi/gorti/blob/main/benchmark/callback-reporting/README.md) | Paired or crossover; October runs used five warm-up and 20 measured ABBA/BAAB blocks | Receiver completion with report accounting |
| [Service comparison](https://github.com/cbchoi/gorti/blob/main/verification/fair-comparison/README.md) | Service-specific sequential/parallel cases | Service latency and completed delivery |

A crossover block runs each RTI twice. Twenty measured blocks therefore yield
40 measurements per RTI. Use the commands and binary identities in the
[October experiment record](https://github.com/cbchoi/gorti/blob/17cef88bef2d1be176f62cde35ce3adbe4834439/benchmark/callback-reporting/historical-results-20261007-08.md)
to reproduce that design.

## Comparison conditions

Record the same FOM bytes, workload, seed, process count, choreography, and
delivery checks for both RTIs. Also record runtime profiles, callback handling,
logging, completion boundaries, and final drains. Fix warm-up and measured-run
counts before collection and balance the execution order.

The October comparison timestamps Go event-pump dequeue before dispatch and
Java callback entry before payload validation. The final report drain is
outside the primary interval. See [performance](performance.md) for the
complete timing definition.

Accept a trial only after checking callback counts, payload/order hashes,
synchronization, terminal state, and drains. Retain failed trials.

## Analysis and records

Group the results by build and session. The [worked comparison](performance.md)
uses total callbacks divided by total receive time and resamples whole blocks.
Keep the schedule, participant reports, source and executable hashes, runtime
versions and logging settings together. Store large reports in release assets
and link the analysis code to the archive that it reads.
