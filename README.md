# se-adapter-mmt

<!--
REQ: This README is shown on PyPI; use full URLs, never relative links.
REQ: Python and license badges read from PyPI (shields.io pypi/pyversions, pypi/l).
REQ: Badge only workflows with their own triggers; a workflow that runs
     only through workflow_call shows "no status".
-->

[![PyPI](https://img.shields.io/pypi/v/se-adapter-mmt?logo=pypi&label=pypi)](https://pypi.org/project/se-adapter-mmt/)
[![Docs Site](https://img.shields.io/badge/docs-site-blue?logo=github)](https://structural-explainability.github.io/se-adapter-mmt/)
[![Repo](https://img.shields.io/badge/repo-GitHub-black?logo=github)](https://github.com/structural-explainability/se-adapter-mmt)
[![Python versions](https://img.shields.io/pypi/pyversions/se-adapter-mmt?logo=python)](https://github.com/structural-explainability/se-adapter-mmt/blob/main/pyproject.toml)
[![uv managed](https://img.shields.io/badge/uv-managed-DE5FE9)](https://docs.astral.sh/uv/)
[![ty type checked](https://img.shields.io/badge/ty-type_checked-2F80ED)](https://docs.astral.sh/ty/)
[![Zensical docs](https://img.shields.io/badge/Zensical-docs-purple)](https://zensical.org/)
[![License](https://img.shields.io/pypi/l/se-adapter-mmt?color=yellow)](https://github.com/structural-explainability/se-adapter-mmt/blob/main/LICENSE)

[![CI](https://github.com/structural-explainability/se-adapter-mmt/actions/workflows/ci-python-zensical.yml/badge.svg?branch=main)](https://github.com/structural-explainability/se-adapter-mmt/actions/workflows/ci-python-zensical.yml)
[![Docs-Deploy](https://github.com/structural-explainability/se-adapter-mmt/actions/workflows/deploy-zensical.yml/badge.svg?branch=main)](https://github.com/structural-explainability/se-adapter-mmt/actions/workflows/deploy-zensical.yml)
[![Release](https://github.com/structural-explainability/se-adapter-mmt/actions/workflows/release-pypi.yml/badge.svg)](https://github.com/structural-explainability/se-adapter-mmt/actions/workflows/release-pypi.yml)
[![Release-Versions](https://github.com/structural-explainability/se-adapter-mmt/actions/workflows/release-pypi-versions.yml/badge.svg?branch=main)](https://github.com/structural-explainability/se-adapter-mmt/actions/workflows/release-pypi-versions.yml)
[![Links](https://github.com/structural-explainability/se-adapter-mmt/actions/workflows/links.yml/badge.svg?branch=main)](https://github.com/structural-explainability/se-adapter-mmt/actions/workflows/links.yml)
[![Dependabot](https://img.shields.io/badge/Dependabot-enabled-brightgreen.svg)](https://github.com/structural-explainability/se-adapter-mmt/security)

> Inspect MMT theory morphisms, examine their declared assignments,
> and report what remains unresolved while preserving the original document.

## MMT Adapter

[MMT](https://uniformal.github.io/doc/) is a framework for representing
formal languages, logics, and the theories written in them.
A view (theory morphism) maps the symbols of one theory
to expressions over another.

This adapter connects MMT views to
[Structural Explainability MapSpec](https://github.com/structural-explainability/se-mapspec)
using a structural reader of MMT surface syntax
that needs only the Python standard library.
Java and the MMT system are not required.

## Applications

Use this adapter to investigate questions such as:

- Which views does an MMT document declare, and between which theories?
- Which assignments does each view declare explicitly?
- Which assignments are holes, declared but not filled in?
- Which declarations does the reader not recognize?
- Which names and theories are not declared in the document itself?
- Which native information remains outside the shared MapSpec mapping view?

## Approach

The adapter preserves the original MMT document byte for byte.

It segments the document at MMT's structural delimiters
and keeps every assignment's definiens as native text.

Each declared assignment, except a hole, becomes a mapping view.

| MMT structure               | MapSpec field |
| --------------------------- | ------------- |
| Assignment name             | Source        |
| Enclosing view's MMT URI    | Relation      |
| Assignment definiens (text) | Target        |
| None declared               | Justification |
| None declared               | Modifier      |

MMT declares no relation per assignment: the enclosing view is
the correspondence, so Relation identifies that view.
Domain, codomain, assignment kind, and location stay outside
the shared mapping view and are reported, with known limitations.

Structural inspection, reference resolution, type correctness,
view totality, and mathematical correctness are distinct findings.
This adapter establishes structure only.

## Use

These examples use [uv](https://docs.astral.sh/uv/).
The adapter requires Python 3.14 or later.

From your Python project directory, install the adapter.
It also installs se-mapspec.

```shell
uv add se-adapter-mmt
```

Confirm se-mapspec finds the adapter:

```shell
uv run se-mapspec capabilities
```

## Example

The [examples](https://github.com/structural-explainability/se-adapter-mmt/tree/main/examples)
include two independently developed MMT documents from the MathHub
`MMT/examples` archive, including a complete view
that interprets natural numbers with addition as a monoid.

### Download the example

Using PowerShell:

```powershell
$base = "https://raw.githubusercontent.com/structural-explainability/se-adapter-mmt/main/examples"

Invoke-WebRequest "$base/3-literalsrules.mmt" -OutFile "3-literalsrules.mmt"

Invoke-WebRequest "$base/inspection.toml" -OutFile "inspection.toml"
```

### Inspect the mappings

```shell
uv run se-mapspec inspect
```

Inspection is a dry run by default.

Review the parsing attempts, warnings, mapping counts,
and native structure outside the shared mapping view.

### Save the results

```shell
uv run se-mapspec inspect --write
```

The example writes its results to `output/inspection.json`.

The native MMT document remains unchanged.

## Parsing Modes

Parsing modes are inspection policies defined by this adapter.
They are not MMT's acceptance or rejection of a document.

| Configuration              | Behavior                                                                             |
| -------------------------- | ------------------------------------------------------------------------------------ |
| `["strict"]`               | Reject documents with constructs the reader cannot enumerate or does not recognize. |
| `["permissive"]`           | Accept them and report each construct.                                               |
| `["strict", "permissive"]` | Apply the permissive policy if the strict policy rejects the document.               |

The adapter records each attempted mode's verdict,
diagnostic, and warnings.

See the [example development record](https://github.com/structural-explainability/se-adapter-mmt/blob/main/examples/README.md)
for provenance, observed results, and limitations.

## Structural Explainability

This adapter provides MMT-specific inspection capabilities
through the shared MapSpec interface.

[MapSpec](https://github.com/structural-explainability/se-mapspec)
defines the mapping vocabulary, shared interfaces, adapter
contract, and command-line operations.

[IdentityOps](https://github.com/structural-explainability/se-identity-ops)
investigates identity judgments under declared criteria
and supporting evidence.

## Annotations

[.annotations/annotations.md](https://github.com/structural-explainability/se-adapter-mmt/blob/main/.annotations/annotations.md)

## Changelog

[CHANGELOG.md](https://github.com/structural-explainability/se-adapter-mmt/blob/main/CHANGELOG.md)

## Citation

[CITATION.cff](https://github.com/structural-explainability/se-adapter-mmt/blob/main/CITATION.cff)

## Contributing

See [CONTRIBUTING.md](https://github.com/structural-explainability/se-adapter-mmt/blob/main/CONTRIBUTING.md)
for development setup, validation, and contribution instructions.

## Documentation

- [Documentation](https://structural-explainability.github.io/se-adapter-mmt/)

## License

[MIT](https://github.com/structural-explainability/se-adapter-mmt/blob/main/LICENSE)

## Manifest

[SE_MANIFEST.toml](https://github.com/structural-explainability/se-adapter-mmt/blob/main/SE_MANIFEST.toml)
