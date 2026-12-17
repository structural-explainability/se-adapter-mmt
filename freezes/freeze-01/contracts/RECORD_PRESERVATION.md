# Scientific Record Preservation

Version: 0.1.0

Status: Draft

## 1. Principle

Finalized commitments and observations are immutable.
Interpretations may be revised, and each recorded revision
identifies what it supersedes.
The scientific record grows by addition, never by silent replacement.

The key words MUST, MUST NOT, SHOULD and MAY indicate
requirement levels.

## 2. Definitions

### Freeze

An independently executable experimental commitment,
including instrument, inputs, ground truth and predictions.

### Registration

a prospective record of an intended formal run.

### Run

the record of a registered execution, or of its
disposition if not executed.

### Interpretation

A recorded conclusion or correction.

### Finalized

Complete, listed in a checksum manifest and
identified by a finalization tag.

### Manifest

A SHA256SUMS file covering every file in a
finalized directory except itself.

### Terminal status

Completed, failed, aborted or not-executed.

## 3. Record Locations

1. `freezes/freeze-NN/`: immutable after finalization
2. `registrations/freeze-NN/RUN_ID.toml`: immutable once on main
3. `results/freeze-NN/RUN_ID/`: immutable after finalization
4. `interpretations/`: new records only
5. `docs/`: living documentation

**RUN_ID** is a UTC timestamp assigned at registration: `YYYYMMDDTHHMMSSZ`.

RUN_ID MUST be unique within its freeze and MUST NOT be reused.

Finalization tags:

1. `freeze-NN-aNN`
2. `freeze-NN-run-RUN_ID-aNN`

The `aNN` suffix identifies a finalization attempt,
beginning with `a01`.

A finalization attempt does not change the identity
of the freeze, registration or run.

### Development and Finalization Workflow

Ordinary research development MAY occur directly on main.

Draft freeze directories MAY exist on main.

Formal finalization of freezes and runs MUST occur through
a dedicated branch and validated pull request.

Registrations, recorded interpretations and changes to
the preservation infrastructure MUST also undergo
pre-merge integrity validation.

Finalization merges MUST preserve tagged commit history.

Every published change to main MUST undergo
scientific record integrity verification.

Previously finalized records MUST remain unchanged
regardless of the development workflow.

## 4. Requirements

### Finalization and Integrity

#### REQ-F01

Finalized freezes MUST have commitment tags and
checksum manifests.

#### REQ-F02

Finalized runs MUST have execution tags, checksum
manifests and terminal statuses.

#### REQ-F03

CI MUST verify finalized directories against their
tagged contents.

#### REQ-F04

CI MUST detect missing tags, missing directories,
modifications and unauthorized additions.

#### REQ-F05

New freeze and run directories MAY be added without
altering existing records.

#### REQ-F06

Checksummed files MUST remain byte-stable across
platforms.

#### REQ-F07

Draft freeze directories MAY exist on main.

Every run directory on main MUST be finalized.

A previously finalized freeze or run MUST NOT revert
to draft status through removal of its manifest or tag.

### Provenance and Independence

#### REQ-P01

Each freeze MUST be independently executable without
historical results or mutable research code.

#### REQ-P02

Each run MUST identify its freeze's accepted finalization
tag and full commit hash.

CI MUST verify that the recorded tag resolves to
the recorded commit.

#### REQ-P03

Each freeze MUST preserve the version and contents of
the research conventions under which it was committed.

#### REQ-P04

Historical records MUST be validated against the
preservation contract governing their freeze.

### Runs and Interpretations

#### REQ-R01

Failed and aborted formal runs MUST be preserved.

#### REQ-R02

Interpretations MUST identify supporting runs and any
superseded interpretations.

#### REQ-R03

Existing interpretations MUST NOT be modified or
deleted. CI MUST compare them with a trusted prior state.

#### REQ-R04

Referenced runs MUST exist and be finalized.
Referenced interpretations MUST exist.

#### REQ-R05

Every formal run MUST be registered on main before
execution. Registrations MUST NOT be modified or deleted.
CI MUST compare them with a trusted prior state.
Each MUST eventually receive exactly one linked run record
with a terminal status. A run record MUST identify its
registration using the same freeze identifier and RUN_ID.

### Governance and History

#### REQ-H01

Branch protection, tag protection and independent
archival releases SHOULD supplement CI.

#### REQ-H02

Finalization tags reachable from main MUST have
corresponding directories.

Each finalized directory MUST have exactly one
finalization tag reachable from main.

Unreachable pending and rejected finalization
attempt tags are permitted.

#### REQ-H03

Finalized records MUST not rewrite tagged history.
Squash and rebase merges MUST NOT be used.
Every finalized directory's tag MUST be reachable from main
after merging.

#### REQ-H04

Pull request integrity checks MUST use a trusted
workflow and checker from the protected base.
Proposed files MUST be treated as data.

### Safeguards

The preservation strategy uses complementary safeguards.

| Safeguard                     | Purpose                                                              |
| ----------------------------- | -------------------------------------------------------------------- |
| Local integrity checks        | Detect accidental changes before publication.                        |
| Finalization pull requests    | Validate proposed scientific records before acceptance.              |
| Trusted workflow and checker  | Prevent proposed changes from weakening their own validation.        |
| Push-triggered CI             | Verify every published change to main.                               |
| Checksum manifests            | Detect changes to preserved artifact bytes.                          |
| Protected finalization tags   | Prevent unauthorized movement or deletion of established references. |
| Protected branch history      | Prevent force pushes and rewriting of published history.             |
| Prospective run registration  | Expose registered executions without recorded dispositions.          |
| Independent archival releases | Preserve scientific records outside the repository.                  |

These safeguards provide complementary protection.

Permission to push directly to main permits bypassing
pull request validation.
Push-triggered CI detects violations after publication
rather than preventing them.

The safeguards remain proposed until their implementation
and effectiveness have been validated.

## 5. Finalization

### Procedure

1. Prepare the freeze or run directory.
2. Create a dedicated finalization branch.
3. Record the terminal status, for a run.
4. Generate the manifest and validate the content.
5. Commit, tag that commit and push the branch and tag.
6. Open a pull request.
7. Validate the proposed merge against the trusted base.
   Apply the directory, tag and reachability requirements
   to the proposed merged state.
8. Merge with a merge commit after successful validation.
9. Verify main after merging.
10. Return to main for ordinary research development.

### Rejected Finalization Attempts

A published tag on a rejected candidate MUST be retained.
Its name MUST NOT be reused.

A subsequent finalization attempt MUST:

1. Begin from the current main.
2. Preserve the original scientific record and its identity.
3. Correct the identified finalization defect.
4. Use the next unused finalization attempt number.
5. Undergo the complete finalization validation procedure.

Rejected finalization commits MUST NOT become reachable
from main.

Correcting a finalization defect does not authorize
changes to scientific observations, predictions or
other experimental commitments.

A new execution requires a new registration.
A correction to a finalized experimental commitment
requires a successor freeze.

### Freeze Lifecycle

```mermaid
flowchart TD
    A["Develop draft freeze on main"]
    B["Prepare instrument, inputs and predictions"]
    C["Complete engineering validation"]
    D["Create finalization branch"]
    E["Generate checksum manifest"]
    F["Commit and tag"]
    G["Push branch and tag"]
    H["Open pull request"]
    I{"Integrity validation passes?"}
    J["Merge with merge commit"]
    K{"Published integrity verified?"}
    L["Freeze finalized and immutable"]
    M["Return to main"]
    N["Register formal run"]
    O["Execute registered run"]
    P["Finalize run record"]
    Q["Record interpretation"]
    R["Reject candidate and retain tag"]
    S["Investigate integrity violation"]

    A --> B --> C --> D --> E --> F --> G --> H --> I
    I -->|Yes| J --> K
    I -->|No| R
    K -->|Yes| L --> M
    K -->|No| S
    M --> N --> O --> P --> Q
```

Formal run registration MUST reach main before execution.

Run finalization follows the same branch, validation,
merge and verification procedure as freeze finalization.

A finalized freeze may support multiple registered runs.
Each run has its own immutable execution record.

A successor freeze begins a new lifecycle without
modifying the earlier freeze.

## 6. Corrections

1. Instrument, input, ground truth or prediction defect:
   create a successor freeze.
   A disconfirmed prediction is a scientific outcome,
   not itself a defect.
2. Execution failure: preserve the run.
   Register a new run if execution is retried.
   If a frozen commitment requires correction,
   use a successor freeze.
3. Registered execution not undertaken: finalize a run record
   with status not-executed and record the reason.
4. Interpretation error: add an interpretation that identifies
   what it supersedes.

## 7. Byte Stability

The `.gitattributes` file includes:

```text
freezes/** -text
registrations/** -text
results/** -text
interpretations/** -text
```

## 8. Bootstrap

The first integrity checker and workflow are reviewed and
pushed before any scientific record exists on main.

Validation in a disposable repository precedes Freeze 01.

## 9. Validation

Each rejection test confirms the expected reason.

### Must Fail

1. modified, added or deleted files in finalized records
2. coordinated changes to a file and its manifest
3. missing or moved tags
4. a missing governing contract or terminal status
5. an incorrect freeze commit
6. a changed or deleted registration or interpretation
7. a run without a prior registration
8. multiple run records referencing the same registration
9. a run identifier that differs from its registration
10. reuse of a registration for a retry
11. an invalid run or interpretation reference
12. weakening the checker while altering a record
13. a record merged without its tagged history
14. multiple finalization tags for the same record
    reachable from main
15. reuse of a published finalization attempt tag
16. incorporation of rejected finalization commits into main

### Must Pass

1. new finalized freezes and runs, including failed runs
2. correctly finalized not-executed runs
3. outstanding registrations without finalized run records
   (reported as outstanding)
4. completed runs with disconfirmed predictions
5. new registrations and interpretations
6. living documentation updates
7. pending unreachable tags
8. checksum verification on Windows and Linux
9. reproduction without historical results
10. retained unreachable rejected finalization attempt tags
11. successful finalization following a rejected attempt
    without changing the record identity

## 10. Limits and Open Verification

1. Unregistered executions cannot be detected.
2. Outstanding registrations can be identified, but CI alone
   cannot guarantee their eventual disposition.
3. Commit order alone does not establish execution time.
4. Tags and CI do not alone guarantee immutability.
5. Lockfiles alone do not guarantee reproducibility.
6. To verify: validation results apply to the exact merge
   candidate and cannot become stale before merging.
7. To verify: GitHub policy can authorize the trusted workflow
   without broadly enabling pull_request_target.
8. To verify: tag protection behaves as required.
9. To verify: rejected finalization attempts remain
   preserved without preventing subsequent valid
   finalization of the same scientific record.
