# Rejoin and restore

Can a new subscriber resume at a saved logical time without repeating its
subscriptions? Compare its received data and grants with those of a subscriber
that ran without interruption.

## Which tests ran on both RTIs?

The [common Java suite](java-verification.md) has 688 methods. The five
invocations below came from an earlier exercise using three classes with
separable provider setup. They are not a sample of the Linux pass count.

The [first Java transfer](https://github.com/cbchoi/gorti/blob/17cef88bef2d1be176f62cde35ce3adbe4834439/verification/cross-rti/RESULTS.md)
used multiple ambassadors in one JVM. Only the provider setup changed. The
five invocations passed on gorti. The table shows where the corresponding
Portico 2.1.4 invocations stopped after TCP discovery was configured.

| Case | First difference on Portico | What remained untested |
|---|---|---|
| Duplicate join | `FederateAlreadyExecutionMember` instead of `FederateNameAlreadyInUse` | Peer-dependent grants |
| Object and interaction exchange | `null` instead of `HLAreliable` | Later exchanges |
| Synchronization | Announcement outside the expected evoked-callback context | Completion sequence |
| Lookahead at 1 and at 2^53 (two cases) | `queryGALT` raised `RTIinternalError` | Numeric bound and send checks |

A separate control delivered the expected four-byte payload and tag once on
each RTI. The recovery experiment below uses two JVMs and a different driver.

## Checkpoint and replay

A defense practitioner assessed which services matter in training and
whether this restart scenario reflects an operational need.
The research team selected 30 candidate requirements: six for save/restore
and eight each for declaration, object and time management. Each run checks
several outcomes together. The 30 candidates are not 30 independent runs.

For gorti, use seeds 1516, 1517 and 1518 with Time Advance Request
(TAR) and Next Message Request (NMR). Each combination has one uninterrupted
control and one recovery attempt. Both use the same Java participant code,
FOM bytes, model inputs and assertions.

| Logical time | Action and expected observation |
|---|---|
| 1, 2 | A updates two attributes and sends two interaction classes. B receives one subscribed attribute and one subscribed class per step. |
| 2 | Save the federation with empty queues. Each federate saves its model state. |
| 4, recovery arm only | Process a different input. Stop B without resigning. Leave A and the RTI running. Start a new JVM and join under B's original name and type. |
| Back to 2 | Restore the whole federation. Check both clocks, lookahead 0.5, the object name and the restored identities. Neither participant repeats its declarations. |
| 3, 4, 5 | Replay the control inputs. Check the model states, three attribute reflections and three interactions, including values, recipients and tags. |
| 6 | Send two interactions timestamped 7. Neither may arrive before B requests time 8. Both must arrive before the first grant. |
| 7, 8 | TAR grants 8. NMR first grants 7, then grants 8 on a second request for 8. |

## Observations

All six gorti recovery runs matched their uninterrupted controls. The server
stayed up throughout; the replacement subscriber recovered its subscriptions.

## Separate Java binding diagnostics

The Portico 2.1.4 Java 1516e binding routes both save overloads and the
restore request to `featureNotSupported`. It is not a recovery comparator.
Under MS949, 12 diagnostic runs stopped at the same tag check at time 1,
before any save. This is one repeated observation. Values matched, but the
attribute tag ended in `3F` instead of `E9`, and the interaction tag ended in
`3F` instead of `D1`. The driver stopped on the first unequal tag check.

The [verification archive](https://github.com/cbchoi/gorti-recovery-evidence/releases/tag/verification-v1) includes
`portico-tag-report.md`. It traces the two tags through IEEE 1516.1-2010
clauses 6.10–6.11 and 6.12–6.13 and identifies the Java conversions that
depend on the default character set.

Repeating seed 1516 with ISO-8859-1 on both RTIs preserved the tag bytes.
Both gorti pairs matched. Both Portico recovery attempts reached time 2.
The save request returned, but the publisher received no initiation callback
within 15 seconds. The tested binding routes this request to
`featureNotSupported`. Neither run reached rejoin. The uninterrupted Portico
controls received the expected first grants; the timed callback overload
under test recorded neither interaction.

## Inspect a run

1. Open the [primary comparison](https://github.com/cbchoi/gorti-recovery-evidence/blob/recovery-v1/primary/cross-comparison.json).
   Select the seed, request mode and provider before comparing arms.
2. Follow the [gorti NMR transcript](https://github.com/cbchoi/gorti-recovery-evidence/blob/recovery-v1/primary/gorti/NMR-1516-restore/commands.jsonl)
   from the original subscriber process to the replacement and the two grants.
3. Inspect the [Portico diagnostic result](https://github.com/cbchoi/gorti-recovery-evidence/blob/recovery-v1/latin1/portico/TAR-1516-restore/result.json)
   for the first unmet condition. A missing restore trace means the run stopped
   earlier. Compare only stages that both arms reached.

Use the [archive commands](reproducibility.md) to check the recorded results.
For new runs, follow the [Java setup](https://github.com/cbchoi/gorti-recovery-evidence/blob/recovery-v1/overlay/verification/cross-rti/recovery-resume/README.md)
and [provider settings](https://github.com/cbchoi/gorti-recovery-evidence/blob/recovery-v1/overlay/verification/cross-rti/recovery-resume/portico-comparison.md).
