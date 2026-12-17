# Experiment E01: Native Verification of the MMT Adapter

Status: Draft

## 1. Research Question

What changes between the explicit declarations a structural reader observes
in MMT surface syntax and the structures the official MMT system elaborates?

This serves the central question: can MapSpec expose meaningful correspondence
across independently developed knowledge representation systems while
preserving their native authority, structural distinctions, and
interpretive limitations?

## 2. Objective

Compare the adapter's structural reading of two independently developed
MMT documents with the official MMT system's output, observation by observation.
This is an engineering verification of the adapter, not a test of
the mathematics in the documents.

## 3. Scope

- Systems: se-adapter-mmt's structural reader (recorded as data);
  the official MMT system, release v27.0.0, unmodified.
- Representations: MMT surface syntax; MMT's OMDoc and error output.
- Operations: MMT's `mmt-omdoc` build target, which parses and type-checks.
- Out of scope: changes to se-mapspec, se-adapter-sssom, or the adapter.

## 4. Identity Criterion

A view is the same view when its namespace and name agree.
An assignment is the same assignment when its view and local name agree.
A source name's identity is its resolved module and name:
`u` in `NatAsMonoid` is not identified by its spelling alone.

## 5. Unit of Analysis

One comparison: one observation (`predictions.toml`) on one axis.
Axis `reader` compares the structural reader with MMT;
axis `prediction` compares the independent prediction with MMT;
axis `implicit` records structure MMT elaborates beyond explicit declarations.
Two documents yield 15 observations and about 30 comparisons.

## 6. Experimental Population

Two documents from MathHub `MMT/examples`, revision `6a71e8ad`:
`3-literalsrules.mmt` (complete view `NatAsMonoid`) and
`IFIP21_tutorial.mmt` (views `ListMonad`, with an explicit hole,
and `EtaExt`, with an include). Chosen as the adapter's examples:
written by MMT's developers, independent of Structural Explainability.
Both were examined by the reader before this protocol was written.
`2-algebra.mmt` was consulted for the manual resolution trace.

## 7. Ground Truth

None is assumed. MMT's output is authoritative for MMT's interpretation
but is itself observed, not presumed correct.
Predictions were stated before any MMT run and are compared with it.

## 8. Evidence Model

- OMDoc under `MMT/examples/content/`: views, their `from` and `to`,
  declarations and their names, source references.
- Error files under `errors/mmt-omdoc/`: level, type, message, source.
- MMT's console logs: archives loaded.
- Formats are taken from MMT's source at commit `fca5d7e`;
  where the output differs, the comparison reports INDETERMINATE,
  never a guess.

## 9. Experimental Conditions

Fixed: MMT v27.0.0 (`mmt.jar` digest pinned), archive revisions,
build order (that of `MMT/examples`' own `source/tutorial/build.msl`).
Recorded, not controlled: Java distribution and version, operating system.

## 10. Predictions

Recorded in `predictions.toml` before execution. Key predictions:

- The same views, with domains and codomains qualified by the document namespace.
- The same explicit assignment declarations: 5 in `NatAsMonoid`,
  6 in `ListMonad`, 1 in `EtaExt`.
- Manual resolution: `u`, `comp`, `assoc` resolve to `?Semigroup`;
  `unit`, `unit_axiom` to `?Monoid`. The reader itself makes no resolution claim.
- No error or fatal error for `3-literalsrules.mmt`:
  the proof term for `assoc` type-checks relative to the declared axiom `plus_assoc`.
- `plus_assoc` is declared with a type and no definition:
  a declared assumption, not a missing proof.

Uncommitted, recorded only: how MMT treats the explicit hole `assoc = _`,
line conventions, and which dependencies MMT loads.

## 11. Instruments

- `execute.ps1`: acquires pinned inputs, verifies digests, runs MMT, writes the record.
- `verify.msl`: the MMT commands.
- `src/mmt_native_verification/compare.py`: reads MMT's output,
  applies the rules in section 14. Standard library only.

## 12. Engineering Validation

`tests/` runs the instrument on SYNTHETIC output (`fixtures/`):
matching output agrees; wrong resolution and errors disagree;
missing output is INDETERMINATE, never DISAGREEMENT;
extra declarations need interpretation; mismatched inputs are refused.
A rehearsal run (`RUN.md`) checks the procedure with real MMT before a formal run.

## 13. Execution Protocol

See `RUN.md`. Commands, versions, exit statuses, and digests are recorded
in `EXECUTION.toml`. A failed step ends the run with `status = "failed"`
and its reason; the run is preserved. A retry is a new registration.

## 14. Judgment and Scoring Rules

Outcomes (`policies/outcomes.toml`): AGREEMENT, DISAGREEMENT,
ADDITIONAL_INFORMATION, INDETERMINATE, NOT_APPLICABLE.

- Information beyond the reader's capabilities is ADDITIONAL_INFORMATION,
  not disagreement.
- Explicit declarations are compared separately from elaborated or implicit ones.
- MMT is not required to report an error for the explicit hole;
  what it does is recorded.
- Dependencies are recorded by category (direct, declared, transitive, loaded);
  the sets are not required to agree.
- Each observation's criterion is stated in `predictions.toml`.

## 15. Evidence Preservation

Preserved in the run record: logs, `EXECUTION.toml`, `observations.json`,
`comparisons.json`, digests of frozen inputs and generated OMDoc.
Not preserved in Git: `mmt.jar`, cloned archives, generated OMDoc;
they are reproducible from the pins and identified by digest.

## 16. Interpretation Boundaries

- Successful execution is not successful mathematical verification.
- AGREEMENT shows the reader and MMT agree on that observation,
  for these two documents, with this MMT release; nothing more.
- MMT accepting a proof shows derivability relative to the declared
  assumptions, not the truth of those assumptions.
- This is engineering validation with a controlled demonstration;
  it is not held-out generalization to other MMT documents.
