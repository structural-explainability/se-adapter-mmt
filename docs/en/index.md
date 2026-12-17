# MMT Adapter

Connects theory morphisms (views) written in
[MMT](https://uniformal.github.io/doc/) surface syntax to
[Structural Explainability MapSpec](https://github.com/structural-explainability/se-mapspec).
Installing se-adapter-mmt makes the `mmt` adapter available
to `se-mapspec` commands.

## Principles

- The native MMT document is authoritative and is preserved byte for byte.
- The adapter reads structure only: it segments a document at MMT's
  structural delimiters, as MMT's own reader does,
  and records views and their declared assignments.
- Terms are kept as native text. The adapter does not parse terms,
  resolve notations or references, type-check, or decide totality;
  the MMT system does, and its verification of the examples is pending.
- Every declared assignment is counted, including holes;
  a hole is never counted as a mapping.
- Every construct the reader does not recognize is reported with its line.
- Successful structural inspection does not establish well-formedness,
  type correctness, mathematical correctness, or semantic preservation.
- Recorded results are engineering observations,
  not independent empirical confirmation.

## Records

| Work                      | Location                                                     | Rule                                                     |
| ------------------------- | ------------------------------------------------------------ | -------------------------------------------------------- |
| The adapter               | `src/`, `tests/`, `examples/`, `docs/`                       | Living; changes with each release.                       |
| Formal experiments        | `freezes/`, `registrations/`, `results/`, `interpretations/` | Prospective registration; immutable records.             |

Formal records follow the SE Scientific Record Preservation contract,
copied into each freeze. [Freeze 01](https://github.com/structural-explainability/se-adapter-mmt/blob/main/freezes/freeze-01/README.md) (draft) holds native verification
of this adapter with the official MMT system; no run has been performed.

## Where Decisions Live

These sources are authoritative; this site does not repeat them.

| Topic                                                  | Source                                                                                                                              |
| ------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------- |
| Scope: what the adapter includes and excludes          | [SE_MANIFEST.toml](https://github.com/structural-explainability/se-adapter-mmt/blob/main/SE_MANIFEST.toml)                          |
| Projection, recognized MMT syntax, known limitations   | [mmt.toml](https://github.com/structural-explainability/se-adapter-mmt/blob/main/src/se_adapter_mmt/mmt.toml)                       |
| What the reader observes and refuses to interpret      | [structure.py](https://github.com/structural-explainability/se-adapter-mmt/blob/main/src/se_adapter_mmt/structure.py) (REQ and OBS) |
| Inspection behavior; what each warning means           | [adapter.py](https://github.com/structural-explainability/se-adapter-mmt/blob/main/src/se_adapter_mmt/adapter.py) (REQ and OBS)     |
| Adapter contract                                       | [se_mapspec.testing](https://github.com/structural-explainability/se-mapspec/blob/main/src/se_mapspec/testing.py)                   |
| Examples, provenance, and recorded results             | [examples](https://github.com/structural-explainability/se-adapter-mmt/blob/main/examples/README.md)                                |
| Where MapSpec cannot yet represent MMT correspondences | [MapSpec Limitations](mapspec-limitations.md)                                                                                       |
| Installation and use                                   | [README](https://github.com/structural-explainability/se-adapter-mmt/blob/main/README.md)                                           |
| Release procedure                                      | [CHANGELOG.md](https://github.com/structural-explainability/se-adapter-mmt/blob/main/CHANGELOG.md)                                  |
| Modules, functions, and parameters                     | [API Reference](api.md)                                                                                                             |

## Primary Sources

- [MMT documentation](https://uniformal.github.io/doc/)
- [MMT modules and views](https://uniformal.github.io/doc/language/modules.html)
- [MMT structural delimiters](https://uniformal.github.io/doc/language/delimiters.html)
- [MMT URIs](https://uniformal.github.io/doc/language/uris.html)
- [Includes and implicit morphisms](https://uniformal.github.io/doc/language/implicit)
- [MMT system (UniFormal/MMT)](https://github.com/UniFormal/MMT) and its
  [license](https://uniformal.github.io/doc/setup/license.html)
- [MMT reader source at commit 71814b0](https://github.com/UniFormal/MMT/tree/71814b0fec9c1f2dbe7d677ab65bb433bc90ec08/src/mmt-api/src/main/info/kwarc/mmt/api/parser)
- [A Scalable Module System](https://arxiv.org/abs/1105.0548)
- [MathHub MMT/examples archive](https://gl.mathhub.info/MMT/examples)
