# MMT Interoperability Examples

## Purpose

Inspect independently developed MMT theory morphisms (views)
while preserving their native representation,
and observe what MapSpec can and cannot expose.

Both native documents are independently developed:
they come from the MathHub `MMT/examples` archive, unmodified.
They were written by MMT's developers as tutorials,
so they are independent of Structural Explainability, not of MMT.
Synthetic documents for edge cases live only in
[tests](https://github.com/structural-explainability/se-adapter-mmt/blob/main/tests/test_adapter.py)
and are named `SYNTHETIC_*` there.

## Sources

| Item                | `3-literalsrules.mmt` (default)                                    | `IFIP21_tutorial.mmt`                                                 |
| ------------------- | ------------------------------------------------------------------ | --------------------------------------------------------------------- |
| Archive             | [MMT/examples](https://gl.mathhub.info/MMT/examples)               | [MMT/examples](https://gl.mathhub.info/MMT/examples)                  |
| Upstream path       | `source/tutorial/3-literalsrules.mmt`                              | `source/demos/IFIP21_tutorial.mmt`                                    |
| Archive revision    | `6a71e8ad3703410366cf02e0f288ef81f7dadc3b` (2025-11-26)            | `6a71e8ad3703410366cf02e0f288ef81f7dadc3b` (2025-11-26)               |
| Last file change    | `a5d9539fd850e25a0a9ba40072bb4a3bb210057f` (2022-04-03)            | `3bc44164fbb2572c680e8183c303208b157a4f01` (2022-04-03)               |
| Namespace           | `http://cds.omdoc.org/examples/tutorial`                           | `http://foswiki.cs.uu.nl/foswiki/IFIP21/Goteborg/MMT-tutorial-final`  |
| View inspected      | `NatAsMonoid : ?Monoid → ?Nat`                                     | `ListMonad : ?Monad -> ?List`, `EtaExt : ?Eta -> ?Extensionality`     |
| SHA-256             | `b814e428c0eb6e24802f23830e4d94013e0dc6eeb49a75ecf568084969b1a9a2` | `780f3736fcfbeeca8665dc13c271ab99c679680394d1596b2fdc182be7451a7f`    |
| Size                | 4,187 bytes, 74 lines, LF                                          | 3,200 bytes, 94 lines, LF                                             |
| Required, not here  | `?NatDed` (meta-theory), `?Monoid` (in `2-algebra.mmt`)            | `ur:?LF` (meta-theory, in `MMT/urtheories`)                           |

Archive license:
[Creative Commons Attribution-ShareAlike 4.0 International](https://gl.mathhub.info/MMT/examples/-/raw/master/LICENSE)
(CC BY-SA 4.0).
The archive's [MANIFEST.MF](https://gl.mathhub.info/MMT/examples/-/raw/master/META-INF/MANIFEST.MF)
declares `responsible: florian.rabe@kwarc.info`
and dependencies `MMT/meta-inf,MMT/urtheories,sTeX/meta-inf`.
Both files are redistributed here unmodified under that license, with this attribution;
the rest of this repository is MIT licensed.

### Consulted, Not Distributed

The manual investigation of `NatAsMonoid` used a third file from the same archive.
It is not distributed with the examples.

| Item             | `2-algebra.mmt`                                                    |
| ---------------- | ------------------------------------------------------------------ |
| Upstream path    | `source/tutorial/2-algebra.mmt`                                    |
| Archive revision | `6a71e8ad3703410366cf02e0f288ef81f7dadc3b` (2025-11-26)            |
| Last file change | `b30e62f15ceb687d3b4c4ac7d8ecca00d5d9d762` (2018-07-14)            |
| SHA-256          | `b5d725b15a9d8cc8f6d1c0d40a2ee8e6263c4707d348158aeffc974880df8a3d` |
| Size             | 4,223 bytes, 101 lines                                             |

### Manually Traced Resolution

A trace by hand through `2-algebra.mmt`, not performed by the adapter
and not yet confirmed by the MMT system.
`Monoid` (line 17) includes `Semigroup` (line 18),
so three of the five names are declared in `Semigroup`, not in `Monoid`.

| Name in `NatAsMonoid` | Declared at (`2-algebra.mmt`) | Manually traced identifier  | Syntactic qualification |
| --------------------- | ----------------------------- | --------------------------- | ----------------------- |
| `u`                   | line 6, theory `Semigroup`    | `?Semigroup?u`              | `?Monoid?u`, incorrect  |
| `comp`                | line 8, theory `Semigroup`    | `?Semigroup?comp`           | `?Monoid?comp`, incorrect |
| `assoc`               | line 10, theory `Semigroup`   | `?Semigroup?assoc`          | `?Monoid?assoc`, incorrect |
| `unit`                | line 23, theory `Monoid`      | `?Monoid?unit`              | agrees                  |
| `unit_axiom`          | line 26, theory `Monoid`      | `?Monoid?unit_axiom`        | agrees                  |

Identifiers are relative to `http://cds.omdoc.org/examples/tutorial`.
Qualifying a name by the view's domain manufactures an identifier
that MMT does not declare: constructing a fully qualified identifier
requires interpretation. The adapter therefore keeps each name as written.
These traced identifiers are predictions for native verification
([Freeze 01](https://github.com/structural-explainability/se-adapter-mmt/blob/main/freezes/freeze-01/README.md)).

## Setup

Acquired the native documents at the pinned archive revision:

```powershell
$rev = "6a71e8ad3703410366cf02e0f288ef81f7dadc3b"
$raw = "https://gl.mathhub.info/MMT/examples/-/raw/$rev/source"
Invoke-WebRequest -Uri "$raw/tutorial/3-literalsrules.mmt" -OutFile "examples/3-literalsrules.mmt"
Invoke-WebRequest -Uri "$raw/demos/IFIP21_tutorial.mmt" -OutFile "examples/IFIP21_tutorial.mmt"
```

Computed the hashes:

```powershell
Get-FileHash examples/*.mmt -Algorithm SHA256
```

The observed SHA-256 values are in the Sources table.
Both files use LF line endings and no byte order mark,
so the repository's `eol=lf` setting stores them unchanged.

No parser dependency is needed:
the adapter's structural reader uses only the Python standard library.

## Inspection

| Configuration            | Native document       | Parsing modes              | Result                          |
| ------------------------ | --------------------- | -------------------------- | ------------------------------- |
| `inspection.toml`        | `3-literalsrules.mmt` | `["strict", "permissive"]` | `output/inspection.json`        |
| `inspection-ifip21.toml` | `IFIP21_tutorial.mmt` | `["strict", "permissive"]` | `output/inspection-ifip21.json` |

Paths in a configuration resolve relative to the configuration file.

### Parsing Policy

Parsing modes are inspection policies defined by this adapter,
not MMT's acceptance or rejection of a document.

Malformed documents are rejected under every policy.
The strict policy also rejects any construct the reader cannot enumerate
or does not recognize, listed in `mmt.toml` `[mmt.strict]`.
The permissive policy accepts such documents and reports each construct.
Inspection stops at the first mode that accepts the document.

### Execute

Run from the repository root.

Dry run (writes nothing):

```powershell
uv run se-mapspec inspect examples/inspection.toml
uv run se-mapspec inspect examples/inspection-ifip21.toml
```

Write the result file, replacing any existing result:

```powershell
uv run se-mapspec inspect examples/inspection.toml --write
```

### Expected Observations

`inspection.toml`, exit status 0:

- The strict policy accepts the document.
- The reader identifies 5 explicit assignment declarations in `NatAsMonoid`:
  5 filled, no explicit hole.
  All 5 become mapping views, for example `u` with target `Nat`.
- Warnings: the domain `?Monoid` and meta-theory `?NatDed`
  are not declared in this document, so the 5 assignment names are unresolved.
- Not observable from this document: `Monoid` includes `Semigroup`,
  and the 5 assignments cover all 5 of their constants
  (traced by hand above).
- `assoc` (line 73) is a proof term using `plus_assoc`,
  which theory `Nat` declares as an axiom at line 66; the document says it omits the proof.
  A declared axiom is a legitimate assumption of the theory,
  not a missing proof, so the assignment depends on that assumption.
  Three findings stay distinct: syntactic completeness (every declared slot is filled,
  observed here), derivability relative to the declared assumptions
  (whether the proof term type-checks, for MMT to establish),
  and independent verification (pending).

`inspection-ifip21.toml`, exit status 1:

- The strict policy rejects the document: view `EtaExt` (line 44) includes `?STT`,
  whose assignments are implicit and are not enumerated.
- The permissive policy accepts it.
- The reader identifies 7 explicit assignment declarations in two views
  and accounts for each one:
  `EtaExt` has 1 (filled) and `ListMonad` has 6 (5 filled, 1 explicit hole).
  The 6 filled declarations become mapping views.
  The explicit hole `assoc = _` (line 88)
  is counted as a native row, never as a mapping.
- Implicit assignments from `EtaExt`'s include of `?STT`
  are kept separate: neither enumerated nor counted.
- The accounting is complete relative to the reader's segmentation of the document.
  Whether MMT recognizes the same 7 explicit declarations is a verification prediction.
  se-mapspec reports this as a row with no mapping view,
  which is why the inspection exits 1.

### Exit Status

| Status | Meaning                                                                         |
| ------ | ------------------------------------------------------------------------------- |
| 0      | A declared mode accepted the document; every declared assignment has a view.     |
| 1      | Every mode rejected it, or a declared assignment has no view (for example, a hole). |
| 2      | Configuration or input missing or invalid.                                      |

### Result

The JSON result records the configuration and native document digests,
tool versions, every parsing attempt with the reader's warnings,
projection coverage, the adapter's declared limitations, and all mapping views.
Results contain no timestamps: the same inputs and tools
produce the same bytes.

## Native Verification

Pending. No run of the official MMT system has been performed on these documents,
so agreement between this adapter's structural reading
and MMT's own interpretation is not claimed.
The protocol, pinned environment, and predictions recorded before any run are in
[Freeze 01](https://github.com/structural-explainability/se-adapter-mmt/blob/main/freezes/freeze-01/README.md).

See [MapSpec Limitations](https://structural-explainability.github.io/se-adapter-mmt/en/mapspec-limitations/)
for what these observations show about the shared representation.
