# Paired Java service tests and processor affinity

These tables come from [verification-v1](https://github.com/cbchoi/gorti-recovery-evidence/releases/tag/verification-v1). The ZIP also contains the Java test overlay, 1,376 redacted JUnit reports, an external example launcher and parser patch, trial summaries and GC logs. Use the named ZIP attachment; GitHub's automatic source archive contains an earlier experiment.

| File | Rows | How to use it |
|---|---:|---|
| [cases.csv](cases.csv) | 688 | Follow a Java method to the inputs, oracle, paired outcome and first failure. Report paths are relative to the ZIP's `common/reports/`. |
| [requirements.csv](requirements.csv) | 712 | Find a clause, its applicability and the service tests that exercise it. |
| [affinity.csv](affinity.csv) | 18 | Compare the three conditions within each of six short diagnostic blocks. JVM pause overlap is in milliseconds. Blank GC fields are not zeros. |

The CSVs have the same fields and values as the ZIP entries with LF line endings. Original JUnit hashes in cases.csv refer to the unredacted XML. The included SHA256SUMS covers the exported copies. The ZIP SHA-256 is `7b9edd1a78c89e1f892e156556456e1af60a1a578e62cc1f7d9585f0848206cf`.

After extraction run `python -B check.py` with Python 3.12 or newer. In a working copy run `python -B affinity/summary.py` to regenerate the diagnostic table.

The 600 service tests include 98 in the `save_restore` group. Of the 502 assigned to other services, 20 require an active save or restore and 482 do not. The [Java results](../../docs/java-verification.md#which-tests-depend-on-save-or-restore) identify those 20 tests by case name. The split leaves the recorded outcomes unchanged.

See [performance](../../docs/performance.md) for the separate crossover experiment. For the earlier Linux tests and mapping corrections use [evidence-r1](../evidence-r1/README.md).
