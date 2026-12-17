"""Inspect native MMT views with a structural reader.

The adapter configuration (mmt.toml, beside this module) is the single
source of truth for which native structural roles project to which view
fields, and for the MMT syntax the reader recognizes.

REQ: Never parse terms, resolve references, or type-check; report
     these as limitations, not as results.
REQ: Count every declared assignment as a native row, including holes,
     and never count a hole as a mapping.
REQ: Report every unrecognized construct, unresolved name, and module
     the document depends on but does not declare.

OBS: No Python implementation of MMT exists. The MMT system is Scala on
     the JVM and its license forbids modified redistribution, so this
     adapter reads structure itself and does not bundle or call MMT.
OBS: MappingInspection.ok is False both when a view contains a native hole
     and when an assignment cannot be projected; the warnings distinguish
     them, the shared result fields do not.

USAGE
    from se_adapter_mmt import ADAPTER
    result = ADAPTER.inspect(path, modes=("strict", "permissive"), config=ADAPTER.config)
"""

from collections.abc import Mapping
from importlib.metadata import version
from importlib.resources import files
from pathlib import Path
from typing import Final

from se_mapspec.adapters import Adapter
from se_mapspec.configuration import AdapterConfig, load_adapter_config
from se_mapspec.interop import (
    MappingInspection,
    MappingView,
    NativeArtifact,
    ParseAttempt,
)

from se_adapter_mmt.structure import (
    KIND_PLACEHOLDER,
    SYNTAX,
    Document,
    Finding,
    StructureError,
    Syntax,
    View,
    read_document,
)

__all__ = ["ADAPTER", "CONFIG", "inspect_mmt"]

# === NATIVE STRUCTURAL ROLES ===
# WHY: The roles the reader can supply; mmt.toml projects some of them.
#      Roles not projected are reported, so their loss is visible.

ROLE_VIEW_URI: Final[str] = "view.uri"
ROLE_NAME: Final[str] = "assignment.name"
ROLE_DEFINIENS: Final[str] = "assignment.definiens"

ASSIGNMENT_ROLES: Final[tuple[str, ...]] = (
    ROLE_NAME,
    ROLE_DEFINIENS,
    "assignment.kind",
    "assignment.location",
    "view.codomain",
    "view.domain",
    "view.implicit",
    "view.location",
    ROLE_VIEW_URI,
)


def inspect_mmt(
    path: Path,
    *,
    modes: tuple[str, ...] = ("strict",),
    config: AdapterConfig | None = None,
    specification_version: str | None = None,
    syntax: Syntax = SYNTAX,
) -> MappingInspection:
    """Inspect one MMT surface-syntax document.

    Attempts each parsing mode in order and stops at the first accepted one.
    A rejected document returns an inspection with no mappings, not an error.

    Args:
        path: The native .mmt file.
        modes: Parsing modes to attempt, in order ("strict", "permissive").
        config: Adapter configuration; defaults to the packaged mmt.toml.
        specification_version: MMT version the document targets, if known.
        syntax: Recognized structural syntax; defaults to mmt.toml [mmt].
    """
    adapter = config or CONFIG
    artifact = NativeArtifact.read(
        path,
        format=adapter.format,
        specification_version=specification_version,
    )
    parser = f"se-adapter-mmt structural reader/{version(adapter.parser_distribution)}"
    missing = tuple(sorted(set(adapter.required_projection) - set(ASSIGNMENT_ROLES)))

    try:
        document = read_document(artifact.content.decode("utf-8"), syntax)
    except UnicodeDecodeError as exc:
        return _rejected(artifact, parser, modes, missing, f"not UTF-8: {exc}")
    except StructureError as exc:
        return _rejected(artifact, parser, modes, missing, str(exc))

    warnings = _observations(document)
    blocking = [f for f in document.findings if f.code in syntax.strict_reject]
    attempts: list[ParseAttempt] = []
    accepted = False
    for mode in modes:
        if mode == "strict" and blocking:
            attempts.append(
                ParseAttempt(mode, False, _strict_diagnostic(blocking), warnings)
            )
            continue
        attempts.append(ParseAttempt(mode, True, None, warnings))
        accepted = True
        break

    rows = document.assignments
    mappings: tuple[MappingView, ...] = ()
    if accepted and not missing:
        mappings = tuple(
            view
            for index, (enclosing, assignment) in enumerate(rows)
            if assignment.kind != KIND_PLACEHOLDER
            and (
                view := _view(
                    index, enclosing, assignment.name, assignment.definiens, adapter
                )
            )
        )
    observed = set(ASSIGNMENT_ROLES) if rows else set()
    if any(view.includes for view in document.views):
        observed.add("view.include")
    if document.theories:
        observed.add("theory.declaration")

    return MappingInspection(
        native=artifact,
        parser=parser,
        mappings=mappings,
        parse_attempts=tuple(attempts),
        projected_fields=tuple(sorted(observed & adapter.projection.keys())),
        unprojected_fields=tuple(sorted(observed - adapter.projection.keys())),
        metadata_fields=_metadata_fields(document),
        missing_required_fields=missing,
        native_row_count=len(rows),
    )


# === ADAPTER ===

# WHY: Load the configuration shipped inside this package, so the
#      configuration always travels with the code that uses it.
CONFIG = load_adapter_config(files("se_adapter_mmt").joinpath("mmt.toml"))

# REQ: Exposed through the "se_mapspec.adapters" entry point as "mmt".
ADAPTER = Adapter(config=CONFIG, inspect=inspect_mmt)


def _view(
    index: int, enclosing: View, name: str, definiens: str, adapter: AdapterConfig
) -> MappingView | None:
    """Project one explicit assignment onto a mapping view."""
    native: Mapping[str, str] = {
        ROLE_VIEW_URI: enclosing.uri,
        ROLE_NAME: name,
        ROLE_DEFINIENS: definiens,
    }
    values = {
        view_field: native[role]
        for role, view_field in adapter.projection.items()
        if role in native
    }
    source, relation, target = (
        values.get("source"),
        values.get("relation"),
        values.get("target"),
    )
    if not (source and relation and target):
        return None
    return MappingView(
        index=index,
        source=source,
        relation=relation,
        target=target,
        modifier=values.get("modifier"),
        justification=values.get("justification"),
    )


def _rejected(
    artifact: NativeArtifact,
    parser: str,
    modes: tuple[str, ...],
    missing: tuple[str, ...],
    diagnostic: str,
) -> MappingInspection:
    """Return an inspection in which every mode rejected the document."""
    return MappingInspection(
        native=artifact,
        parser=parser,
        mappings=(),
        parse_attempts=tuple(ParseAttempt(mode, False, diagnostic) for mode in modes),
        missing_required_fields=missing,
        native_row_count=None,
    )


# === REPORTING ===


def _strict_diagnostic(blocking: list[Finding]) -> str:
    """Explain why strict mode rejected the document, and what to do."""
    lines = "; ".join(f"line {f.line}: {f.message}" for f in blocking)
    return (
        f"the adapter's strict inspection policy rejects {len(blocking)} construct(s) "
        f"the structural reader cannot enumerate or does not recognize: {lines}. "
        "This is an adapter-defined policy, not MMT's acceptance or rejection. "
        "The permissive policy inspects the remaining structure and reports each "
        "construct; see mmt.toml [mmt.strict]."
    )


def _observations(document: Document) -> tuple[str, ...]:
    """Describe what the reader observed but did not, or could not, establish.

    WHY: Each message names its category: assignment accounting, native hole,
         construct not read, unresolved name, or a module the document depends on.
    WHY: Accounting covers explicit declarations only; implicit assignments
         from includes are named but never counted.
    """
    messages = [f"line {f.line}: {f.message}" for f in document.findings]
    for view in document.views:
        if not view.assignments and not view.includes:
            continue
        holes = sum(a.kind == KIND_PLACEHOLDER for a in view.assignments)
        account = (
            f"line {view.line}: view {view.name}: {len(view.assignments)} explicit "
            "assignment declaration(s) identified by the structural reader: "
            f"{len(view.assignments) - holes} filled, {holes} explicit hole(s)"
        )
        if view.includes:
            account += (
                f"; implicit assignments from {len(view.includes)} include(s) "
                "are neither enumerated nor counted"
            )
        messages.append(account)
    for view, assignment in document.assignments:
        if assignment.kind == KIND_PLACEHOLDER:
            messages.append(
                f"line {assignment.line}: native hole: view {view.name} assigns "
                f"{assignment.name} the placeholder '{assignment.definiens}'; "
                "counted as a native row, not as a mapping"
            )
    theories = {theory.name: theory for theory in document.theories}
    for view in document.views:
        domain = view.domain[1:] if view.domain.startswith("?") else None
        names = [a.name for a in view.assignments]
        if not names:
            continue
        if domain not in theories:
            messages.append(
                f"line {view.line}: view {view.name}: domain {view.domain} is not declared "
                f"in this document; {len(names)} assignment name(s) are unresolved"
            )
            continue
        indirect = [n for n in names if n not in theories[domain].declared_names]
        if indirect:
            messages.append(
                f"line {view.line}: view {view.name}: {len(indirect)} assignment name(s) "
                f"are not declared directly in {view.domain} and may arrive through "
                f"includes: {', '.join(indirect)}"
            )
    for reference in document.external_references():
        messages.append(
            f"line {reference.line}: {reference.role} {reference.text} is not declared "
            "in this document; interpreting the document requires it"
        )
    return tuple(messages)


def _metadata_fields(document: Document) -> tuple[str, ...]:
    """Return the document-level declarations observed."""
    fields: list[str] = []
    if document.namespaces:
        fields.append("document.namespace")
    if document.imports:
        fields.append("document.import")
    return tuple(fields)
