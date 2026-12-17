# Freeze 01

**Status: DRAFT. Still editable.**
It becomes immutable when `SHA256SUMS` exists and its tag
`freeze-01-a01` is on `main`.

Freeze 01 is a self-contained experimental commitment:
native verification of se-adapter-mmt with the official MMT system.
It runs without the adapter's code.

## What Is Where

| Path                             | Contents                                                  | After finalization |
| -------------------------------- | --------------------------------------------------------- | ------------------ |
| `experiments/e01/PROTOCOL.md`    | The experiment: question, predictions, rules, boundaries  | Never changes      |
| `experiments/e01/predictions.toml` | Reader observations and predictions, recorded before any run | Never changes |
| `experiments/e01/environment.toml` | Pinned Java, MMT, and archive revisions                 | Never changes      |
| `experiments/e01/verify.msl`     | The MMT commands                                          | Never changes      |
| `experiments/e01/execute.ps1`    | Runs the experiment and writes the run record             | Never changes      |
| `policies/outcomes.toml`         | The five comparison outcomes                              | Never changes      |
| `src/`                           | The comparison instrument (standard library only)        | Never changes      |
| `tests/`, `fixtures/`            | Engineering validation on SYNTHETIC output                | Never changes      |
| `contracts/RECORD_PRESERVATION.md` | The governing contract, version 0.1.0                   | Never changes      |
| `RUN.md`                         | How to run it                                             | Never changes      |

Everything else lives outside the freeze:

| Path                                    | Contents                                        | Rule                       |
| --------------------------------------- | ----------------------------------------------- | -------------------------- |
| `registrations/freeze-01/RUN_ID.toml`   | A run announced before it happens               | Never changes once on main |
| `results/freeze-01/RUN_ID/`             | What a run observed, including failed runs      | Never changes after finalization |
| `interpretations/`                      | What the results mean; corrections              | New records only           |

## Changing a Commitment

Before finalization, edit freely.
After finalization, never edit: a corrected commitment is a new freeze (`freeze-02`).
A disconfirmed prediction is a result, not a defect.

See [RUN.md](RUN.md) to run it.
