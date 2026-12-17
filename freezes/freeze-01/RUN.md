# Run Freeze 01

Two kinds of run exist.

| Kind      | Purpose                                   | Registration | Record goes to                 |
| --------- | ----------------------------------------- | ------------ | ------------------------------ |
| Rehearsal | Check the procedure works (engineering)   | None         | the work folder; not evidence  |
| Formal    | Produce evidence                          | Required, on main first | `results/freeze-01/RUN_ID/` |

## Requirements

- PowerShell 7 (`pwsh`), git, and uv.
- Java on `PATH`. Proposed: Eclipse Temurin 21 LTS.
  Java is needed only here, never by the adapter.
- About 100 MB of downloads into the work folder:
  the unmodified `mmt.jar` and two MathHub archives.

Running MMT's setup writes MMT configuration in your home folder,
as MMT's own CI does.

## Rehearsal

From the repository root, with a work folder outside the repository:

```powershell
pwsh freezes/freeze-01/experiments/e01/execute.ps1 -Work "$env:TEMP/mmt-e01" -Rehearsal
```

## Formal Run

1. Finalize the freeze (tag `freeze-01-a01`), as the contract requires.
2. Register the run on main: `registrations/freeze-01/RUN_ID.toml`,
   where RUN_ID is the UTC time of registration, `YYYYMMDDTHHMMSSZ`:

   ```toml
   freeze = "freeze-01"
   run_id = "20270101T120000Z"
   ```

3. Run:

   ```powershell
   pwsh freezes/freeze-01/experiments/e01/execute.ps1 -Work "$env:TEMP/mmt-e01" -RunId 20270101T120000Z -FreezeTag freeze-01-a01
   ```

4. Finalize the run record, including a failed run.

Step 3 can instead run in GitHub Actions, which needs no local Java:
start the manual workflow `verify-mmt-native.yml`, then download its
record artifact into `results/freeze-01/RUN_ID/`.

## What a Run Writes

| File               | Contents                                                        |
| ------------------ | --------------------------------------------------------------- |
| `RUN.toml`         | Freeze, run, tag and commit, and status: `completed` or `failed` with the reason |
| `EXECUTION.toml`   | Java, OS, and tool versions; jar digest; archive commits; exact MMT commands and exit statuses |
| `mmt-*.log`        | MMT's console output for setup, urtheories, and the verification build |
| `observations.json` | What MMT's output shows, with digests of frozen inputs and generated OMDoc |
| `comparisons.json` | One outcome per observation and axis                            |

`completed` means the steps ran. It does not mean MMT accepted the documents
or that any prediction held. Those are in `comparisons.json`.
Generated OMDoc and cloned archives stay in the work folder, outside Git;
their digests are in `observations.json`.
