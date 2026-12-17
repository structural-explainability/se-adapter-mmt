# MapSpec Limitations

An assessment of where the shared MapSpec representation cannot yet express
correspondences that the MMT adapter observes.
It proposes no change to se-mapspec.
Each limitation is shown with independent MMT evidence
and checked against SSSOM, so that MapSpec is not generalized
for one specification alone.

Evidence comes from the two independently developed examples in
[examples](https://github.com/structural-explainability/se-adapter-mmt/blob/main/examples/README.md),
inspected with se-mapspec 0.3.0.
Line numbers refer to those files.

## 1. Correspondence Context

**Example.** `3-literalsrules.mmt` line 69:
`view NatAsMonoid : ?Monoid → ?Nat`.
Its five assignments (`u = Nat`, `comp = plus`, ...) are correspondences
only as parts of this view: the view fixes the domain, the codomain,
and the namespace against which every name is read.

**Correspondence kind and enclosing context are distinct.**
The kind says what sort of correspondence holds;
the context is the structure that contains it and fixes how it is read.

| Concept                     | SSSOM                       | MMT                           |
| --------------------------- | --------------------------- | ----------------------------- |
| Correspondence kind         | Predicate (`predicate_id`)  | Assignment (fixed by syntax)  |
| Enclosing structure         | Mapping set                 | View                          |
| Source                      | Identifier                  | Declared name, as written     |
| Target                      | Identifier                  | Native term                   |
| Interpretation dependencies | Prefixes, ontology context  | Theories, includes, notation  |

In SSSOM, `relation` carries the kind and the context is not exposed.
In MMT the kind is the same for every assignment, so `relation`
carries the context instead. One field holds two different responsibilities.

**Existing behavior.** `MappingView` has no field for an enclosing structure.
The adapter projects the view's MMT URI into `relation`,
documented in `mmt.toml` as `relation_is_enclosing_view_uri`.
The domain, codomain, and view location are listed in `unprojected_fields`.

**Information lost.** Which theories the correspondence connects;
that `relation` names a morphism rather than a predicate.
A consumer reading `u http://cds.omdoc.org/examples/tutorial?NatAsMonoid Nat`
cannot tell that the middle term is an identifier, not a relation type.

**SSSOM.** A mapping set carries context too.
`mp_hp_eye_impc.sssom.tsv` declares `curie_map`, `license`, `creator_id`,
and `mapping_provider`; `MP:0001289` means something only through `curie_map`.
se-adapter-sssom declares `mapping_set_metadata_projection` as not implemented.
The limitation is shared, not specific to MMT.

**Scientific consequences.** Correspondences that depend on their context
are exposed as if self-contained. Comparing relations across adapters would
compare a morphism identifier with a predicate.

**Alternatives.**

| Design                                                              | Gains                                    | Costs                                                    |
| ------------------------------------------------------------------- | ---------------------------------------- | -------------------------------------------------------- |
| Keep `relation` = view URI (current)                                | No interface change                      | Overloads `relation`; meaning differs by adapter         |
| Optional `context` field on `MappingView` (an identifier)           | Small; SSSOM can use `mapping_set_id`    | Context properties (domain, codomain) still need a home  |
| Contexts listed once on `MappingInspection`, referenced by each view | Records domain, codomain, set metadata once | Larger change; result format changes                    |
| Adapter-specific extension data in results                          | No shared vocabulary needed              | Not comparable across adapters                           |

## 2. Endpoint Representation

**Example.** `IFIP21_tutorial.mmt`, view `ListMonad` (line 75):

| Line | Assignment                  | Observed kind | What the target is                              |
| ---- | --------------------------- | ------------- | ----------------------------------------------- |
| 76   | `operator = list`           | single token  | a name of the codomain                          |
| 77   | `unit = [A] [x] x,nil`      | compound      | a term; `nil` is notation for `nilOf` with an implicit argument |
| 80   | `neutral_left = [A,B,F,X] induction ...` | compound | a proof term for an axiom of the domain |
| 88   | `assoc = _`                 | placeholder   | nothing yet: a native hole                      |

**Existing behavior.** `MappingView.target` is one string.
The adapter keeps each definiens verbatim and records its observed kind
in the adapter's own structure (`read_document`), not in MapSpec.
`assignment.kind` is listed in `unprojected_fields`.

**Source endpoints.** A source name is resolved in the domain's
dependency closure, not in the domain alone.
In `NatAsMonoid`, `u` is declared in `Semigroup` and arrives through
`Monoid`'s include, so qualifying it as `?Monoid?u` manufactures an identifier
that MMT does not declare. A manual trace predicts `?Semigroup?u`
([examples](https://github.com/structural-explainability/se-adapter-mmt/blob/main/examples/README.md));
confirmation by the MMT system is pending.
Constructing a fully qualified identifier can itself require interpretation,
so the adapter keeps each name as written.

**Information lost.** Whether a target is an identifier, a term,
or a proof; which symbols a term references; where a source name is declared.
Even "single token" is only syntax: a token can be notation
for a compound term, so only the MMT system can say what it denotes.

**SSSOM.** SSSOM declares `subject_type` and `object_type` per mapping
(sssom-py 0.4.23 lists both as mapping slots), so endpoint kind
is native information in SSSOM as well.

**Scientific consequences.** A symbol-to-term assignment looks like
a binary correspondence between two identifiers.
An axiom-to-proof assignment discharges a proof obligation;
presented as a correspondence, it reads as an equivalence claim it is not.

**Alternatives.**

| Design                                                          | Gains                                  | Costs                                         |
| --------------------------------------------------------------- | -------------------------------------- | --------------------------------------------- |
| Native text only (current)                                      | Nothing invented                       | Kinds invisible in MapSpec results            |
| Optional `target_kind` (and `source_kind`) with a small vocabulary | SSSOM types and MMT kinds both fit   | Vocabulary must stay syntactic, not semantic  |
| Structured endpoints (identifier, or term with references)      | Expressions become first class         | Requires term parsing this adapter does not do |

## 3. Inspection Completeness

Five situations are distinct. The table shows how each appears today.

| Situation                                          | Example                                                  | `native_row_count` | Mapping view | `ok`  | Where the reason appears                       |
| -------------------------------------------------- | -------------------------------------------------------- | ------------------ | ------------ | ----- | ---------------------------------------------- |
| Declared assignment containing a native hole       | `IFIP21_tutorial.mmt` line 88, `assoc = _`               | counted            | none         | False | warning "native hole"                          |
| Assignment missing from the native representation | none here: `NatAsMonoid` is total (checked by hand against `2-algebra.mmt`) | not counted | none | unaffected | not detectable from one document |
| Assignment omitted by the structural reader        | synthetic: `a : x = a` in a view                         | not counted        | none         | unaffected | warning, and strict mode rejects            |
| Assignment that cannot be projected                | synthetic: projection naming an unknown role             | counted            | none         | False | `missing_required_fields`                      |
| Assignment whose mathematical validity is unverified | every assignment, for example `assoc` at line 73 of `3-literalsrules.mmt`, a proof term that depends on the declared axiom `plus_assoc` (line 66) | counted | yes | True | `mmt.toml` limitations only |

**Accounting of explicit declarations.** Within those situations,
the adapter distinguishes, per view, explicit assignment declarations,
filled declarations, projected declarations, and explicit holes,
and reports implicit assignments from includes separately, never counted.

| Observation                         | `NatAsMonoid` | `IFIP21_tutorial.mmt` |
| ----------------------------------- | ------------- | --------------------- |
| Explicit assignment declarations    | 5             | 7                     |
| Filled                              | 5             | 6                     |
| Projected as mapping views          | 5             | 6                     |
| Explicit holes                      | 0             | 1                     |
| Views with includes (implicit, not counted) | 0     | 1 (`EtaExt`)          |
| Structural inspection completed     | yes           | yes (permissive policy) |
| se-mapspec exit status              | 0             | 1                     |
| Native MMT verification             | pending       | pending               |
| Mathematical correctness            | not established | not established     |

`IFIP21_tutorial.mmt` shows a complete accounting of an incomplete
native construction: all 7 explicit declarations the reader identifies
are accounted for, 6 yield mapping views, and 1 is an explicit hole.
Completeness of the accounting and completeness of the native view
are different properties.

**Existing behavior.** `MappingInspection.ok` is False whenever
`rows_not_viewed > 0`. The se-mapspec CLI then prints:
"native row(s) produced no mapping view (dropped by the parser or incomplete)".

**Counterexamples.**

- For `IFIP21_tutorial.mmt`, `ok` is False and the message says rows were
  dropped or incomplete. Nothing was dropped: the native view is incomplete.
  The shared fields cannot distinguish this from a parser losing a row,
  as sssom-py does with rows missing required values.
- An assignment omitted by the reader is never counted, so `ok` can be True
  while the native document declares more than was inspected.
  The adapter's strict policy rejects such documents;
  its permissive policy accepts them with a warning.
  Neither policy is MMT's acceptance or rejection.
- `ok` is True for `NatAsMonoid`, yet its totality, its references,
  and whether the proof term for `assoc` type-checks are unverified.
  That proof depends on `plus_assoc`, which `Nat` declares as an axiom:
  a legitimate assumption of the theory, not a missing proof.
  Syntactic completeness (observed), derivability relative to declared
  assumptions (for MMT to establish), and independent verification (pending)
  are distinct findings.
  `ok` means "every counted row produced a view", nothing more.

**Scientific consequences.** A single boolean conflates native
incompleteness, projection loss, and reader limits.
Results cannot be aggregated across documents or adapters
without reading free-text warnings.

**Alternatives.**

| Design                                                                 | Gains                                       | Costs                                   |
| ---------------------------------------------------------------------- | ------------------------------------------- | --------------------------------------- |
| Free-text warnings (current)                                           | No interface change                         | Not machine-comparable                  |
| Separate counts: native incomplete rows, unprojected rows, unread constructs | Each situation reported independently | New fields; `ok` must be redefined       |
| A status per native row (viewed, native hole, not projectable)          | Precise, auditable                          | Larger result format change             |

## Native Verification

Agreement with MMT's own interpretation has not been established.
An independent run of the official MMT system on both examples
is required before claiming it; until then it is recorded as pending in
[mmt.toml](https://github.com/structural-explainability/se-adapter-mmt/blob/main/src/se_adapter_mmt/mmt.toml).
The protocol and the predictions recorded before any run are in
[Freeze 01](https://github.com/structural-explainability/se-adapter-mmt/blob/main/freezes/freeze-01/README.md).

## Compatibility

Any change above would be made in se-mapspec, tested against both adapters,
and would keep existing SSSOM results valid by making new fields optional.
No change is made until it is reviewed.
