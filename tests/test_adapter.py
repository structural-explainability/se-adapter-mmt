"""Tests for the MMT adapter: contract, discovery, inspection, and CLI use.

REQ: Tests on examples/ use independently developed MMT documents.
REQ: Synthetic documents are written inline, named SYNTHETIC_*, and used
     only for cases the independent examples do not contain.
"""

from dataclasses import replace
import json
from pathlib import Path
import shutil

import pytest
from se_mapspec.adapters import discover_adapters
from se_mapspec.cli import main
from se_mapspec.configuration import ConfigError, load_inspection_config
from se_mapspec.testing import check_adapter

from se_adapter_mmt import ADAPTER, CONFIG, SYNTAX, inspect_mmt, read_document
from se_adapter_mmt.structure import (
    KIND_COMPOUND,
    KIND_PLACEHOLDER,
    KIND_SINGLE_TOKEN,
    load_syntax,
)

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
COMPLETE = EXAMPLES / "3-literalsrules.mmt"
COMPLETE_SHA256 = "b814e428c0eb6e24802f23830e4d94013e0dc6eeb49a75ecf568084969b1a9a2"
WITH_HOLE = EXAMPLES / "IFIP21_tutorial.mmt"
WITH_HOLE_SHA256 = "780f3736fcfbeeca8665dc13c271ab99c679680394d1596b2fdc182be7451a7f"
TUTORIAL_NS = "http://cds.omdoc.org/examples/tutorial"
IFIP_NS = "http://foswiki.cs.uu.nl/foswiki/IFIP21/Goteborg/MMT-tutorial-final"
BOTH = ("strict", "permissive")


def write(tmp_path: Path, text: str | bytes, name: str = "synthetic.mmt") -> Path:
    """Write a synthetic document and return its path."""
    path = tmp_path / name
    if isinstance(text, bytes):
        path.write_bytes(text)
    else:
        # REQ: encoding = "utf-8"; newline = "\n"
        path.write_text(text, encoding="utf-8", newline="\n")
    return path


# === CONTRACT, DISCOVERY, AND CONFIGURATION ===


def test_adapter_meets_mapspec_contract() -> None:
    assert check_adapter(ADAPTER, COMPLETE) == []


def test_adapter_is_discovered_through_entry_point() -> None:
    discovery = discover_adapters()
    assert "mmt" in discovery.adapters
    installed = discovery.adapters["mmt"]
    assert installed.distribution == "se-adapter-mmt"
    assert installed.adapter is ADAPTER


def test_configuration_is_packaged_and_consistent() -> None:
    assert CONFIG.id == "mmt"
    assert CONFIG.format == "mmt-surface-syntax"
    assert CONFIG.parser_distribution == "se-adapter-mmt"
    assert CONFIG.required_projection == {
        "assignment.name": "source",
        "view.uri": "relation",
        "assignment.definiens": "target",
    }
    assert CONFIG.optional_projection == {}
    features = {item.feature: item.reason for item in CONFIG.limitations}
    assert features["native_verification_with_mmt_system"] == "pending"
    assert features["relation_is_enclosing_view_uri"]


def test_syntax_is_read_from_configuration() -> None:
    assert SYNTAX.module_delimiters == ("❚", "\x1d", "\x1c")
    assert SYNTAX.declaration_delimiters == ("❙", "\x1e")
    assert SYNTAX.object_delimiters == ("❘", "\x1f")
    assert SYNTAX.opaque_prefixes == ("/",)
    assert SYNTAX.placeholder == "_"
    assert "view_include" in SYNTAX.strict_reject


def test_syntax_configuration_rejects_unknown_strict_code(tmp_path: Path) -> None:
    text = (ROOT / "src" / "se_adapter_mmt" / "mmt.toml").read_text(encoding="utf-8")
    bad = write(
        tmp_path,
        text.replace('"nested_module",', '"nested_module", "made_up",'),
        "mmt.toml",
    )
    with pytest.raises(ConfigError, match="made_up"):
        load_syntax(bad)


# === NATIVE PRESERVATION ===


@pytest.mark.parametrize(
    ("path", "digest"), [(COMPLETE, COMPLETE_SHA256), (WITH_HOLE, WITH_HOLE_SHA256)]
)
def test_native_bytes_and_digest_are_preserved(path: Path, digest: str) -> None:
    result = inspect_mmt(path, modes=BOTH)
    assert result.native.content == path.read_bytes()
    assert result.native.digest == digest
    assert result.native.format == "mmt-surface-syntax"


def test_inspection_is_deterministic() -> None:
    assert inspect_mmt(WITH_HOLE, modes=BOTH) == inspect_mmt(WITH_HOLE, modes=BOTH)


# === INDEPENDENT EXAMPLE: COMPLETE VIEW ===


def test_complete_view_is_fully_inspected() -> None:
    result = inspect_mmt(COMPLETE, modes=BOTH)
    assert result.accepted_mode == "strict"
    assert result.ok
    assert result.native_row_count == 5
    view_uri = f"{TUTORIAL_NS}?NatAsMonoid"
    assert [(v.source, v.relation, v.target) for v in result.mappings[:3]] == [
        ("u", view_uri, "Nat"),
        ("comp", view_uri, "plus"),
        ("unit", view_uri, "zero"),
    ]
    assert all(v.justification is None and v.modifier is None for v in result.mappings)


def test_unresolved_names_and_dependencies_are_reported() -> None:
    warnings = inspect_mmt(COMPLETE, modes=BOTH).parse_attempts[-1].warnings
    assert any(
        "domain ?Monoid is not declared" in w
        and "5 assignment name(s) are unresolved" in w
        for w in warnings
    )
    assert any("meta-theory ?NatDed is not declared" in w for w in warnings)


def test_unprojected_native_structure_is_reported() -> None:
    result = inspect_mmt(COMPLETE, modes=BOTH)
    assert result.projected_fields == (
        "assignment.definiens",
        "assignment.name",
        "view.uri",
    )
    for role in (
        "assignment.kind",
        "assignment.location",
        "view.domain",
        "view.codomain",
    ):
        assert role in result.unprojected_fields
    assert result.metadata_fields == ("document.namespace", "document.import")


# === INDEPENDENT EXAMPLE: NATIVE HOLE AND VIEW INCLUDE ===


def test_native_hole_is_counted_but_not_mapped() -> None:
    result = inspect_mmt(WITH_HOLE, modes=BOTH)
    assert result.native_row_count == 7
    assert len(result.mappings) == 6
    assert result.rows_not_viewed == 1
    assert not result.ok
    assert all(view.target != "_" for view in result.mappings)
    assert 6 not in {view.index for view in result.mappings}
    assert any(
        "line 88: native hole: view ListMonad assigns assoc" in w
        for w in result.parse_attempts[-1].warnings
    )


def test_every_explicit_assignment_declaration_is_accounted_for() -> None:
    # WHY: 7 explicit declarations: 6 filled (each projected), 1 explicit hole.
    #      Implicit assignments from EtaExt's include are named, never counted.
    result = inspect_mmt(WITH_HOLE, modes=BOTH)
    warnings = result.parse_attempts[-1].warnings
    assert (
        "line 75: view ListMonad: 6 explicit assignment declaration(s) identified "
        "by the structural reader: 5 filled, 1 explicit hole(s)"
    ) in warnings
    assert (
        "line 43: view EtaExt: 1 explicit assignment declaration(s) identified "
        "by the structural reader: 1 filled, 0 explicit hole(s); implicit "
        "assignments from 1 include(s) are neither enumerated nor counted"
    ) in warnings
    assert result.native_row_count == 6 + 1
    assert len(result.mappings) == 5 + 1


def test_view_include_is_rejected_in_strict_mode_and_reported() -> None:
    result = inspect_mmt(WITH_HOLE, modes=BOTH)
    strict, permissive = result.parse_attempts
    assert not strict.accepted
    assert strict.diagnostic is not None
    assert "line 44: view EtaExt includes ?STT" in strict.diagnostic
    assert "not MMT's acceptance or rejection" in strict.diagnostic
    assert permissive.accepted
    assert "view.include" in result.unprojected_fields


def test_structured_definiens_is_kept_verbatim_with_observed_kind() -> None:
    document = read_document(WITH_HOLE.read_text(encoding="utf-8"), SYNTAX)
    kinds = {a.name: a.kind for _, a in document.assignments}
    assert kinds["operator"] == KIND_SINGLE_TOKEN
    assert kinds["unit"] == KIND_COMPOUND
    assert kinds["assoc"] == KIND_PLACEHOLDER
    neutral_left = next(a for _, a in document.assignments if a.name == "neutral_left")
    assert neutral_left.definiens.startswith("[A,B,F,X] induction (F@X)")
    assert "\n     refl\n" in neutral_left.definiens
    assert neutral_left.line == 80


def test_view_context_is_kept_in_the_native_structure() -> None:
    document = read_document(WITH_HOLE.read_text(encoding="utf-8"), SYNTAX)
    view = next(v for v in document.views if v.name == "ListMonad")
    assert (view.uri, view.domain, view.codomain, view.implicit, view.line) == (
        f"{IFIP_NS}?ListMonad",
        "?Monad",
        "?List",
        False,
        75,
    )


# === SYNTHETIC FIXTURES ===

SYNTHETIC_IDENTITY = """namespace http://example.org/synthetic❚
theory T : ?M =
  a : x ❙
  b : y ❙
❚
view Id : ?T -> ?T =
  // identity on T ❙
  a = a ❙
  b = b ❙
❚
"""

SYNTHETIC_THROUGH_INCLUDE = """namespace http://example.org/synthetic❚
theory Base : ?M =
  a : x ❙
❚
theory Ext : ?M =
  include ?Base ❙
  b : y ❙
❚
view V : ?Ext -> ?Ext =
  a = a ❙
  b = b ❙
❚
"""

SYNTHETIC_UNSUPPORTED = """namespace http://example.org/synthetic❚
document D❚
theory T : ?M =
  a : x ❙
❚
view V : ?T -> ?T =
  a : x = a ❙
❚
"""


def test_equal_source_and_target_identifiers(tmp_path: Path) -> None:
    result = inspect_mmt(write(tmp_path, SYNTHETIC_IDENTITY), modes=BOTH)
    assert result.ok
    assert [(v.source, v.target) for v in result.mappings] == [("a", "a"), ("b", "b")]
    assert {v.relation for v in result.mappings} == {"http://example.org/synthetic?Id"}


def test_names_arriving_through_includes_are_reported(tmp_path: Path) -> None:
    result = inspect_mmt(write(tmp_path, SYNTHETIC_THROUGH_INCLUDE), modes=BOTH)
    assert result.ok
    assert any(
        "not declared directly in ?Ext" in w and ": a" in w
        for w in result.parse_attempts[-1].warnings
    )


def test_unsupported_constructs_are_reported_never_omitted_silently(
    tmp_path: Path,
) -> None:
    result = inspect_mmt(write(tmp_path, SYNTHETIC_UNSUPPORTED), modes=BOTH)
    strict, permissive = result.parse_attempts
    assert not strict.accepted
    assert permissive.accepted
    assert any("'document' is not recognized" in w for w in permissive.warnings)
    assert any("'a : x = a' is not a plain" in w for w in permissive.warnings)
    assert result.native_row_count == 0


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (
            "namespace http://example.org/s❚\ntheory T : ?M =\n  a : x ❙\n",
            "line 2: text after the last module delimiter",
        ),
        (
            "namespace http://example.org/s❚\nview V ?A ?B =\n  a = b ❙\n❚\n",
            "line 2: view header 'view V ?A ?B' is not recognized",
        ),
        (b"namespace \xff\xfe\xe2\x9d\x9a\n", "not UTF-8"),
    ],
)
def test_malformed_documents_are_rejected_in_every_mode(
    tmp_path: Path, text: str | bytes, expected: str
) -> None:
    result = inspect_mmt(write(tmp_path, text), modes=BOTH)
    assert [a.accepted for a in result.parse_attempts] == [False, False]
    assert all(expected in (a.diagnostic or "") for a in result.parse_attempts)
    assert result.mappings == ()
    assert result.native_row_count is None
    assert not result.ok


def test_ascii_delimiters_segment_like_unicode(tmp_path: Path) -> None:
    ascii_text = SYNTHETIC_IDENTITY.replace("❚", "\x1d").replace("❙", "\x1e")
    unicode_result = inspect_mmt(
        write(tmp_path, SYNTHETIC_IDENTITY, "u.mmt"), modes=BOTH
    )
    ascii_result = inspect_mmt(write(tmp_path, ascii_text, "a.mmt"), modes=BOTH)
    assert ascii_result.mappings == unicode_result.mappings


def test_opaque_element_runs_to_its_delimiter_not_the_line_end(tmp_path: Path) -> None:
    # OBS: MMT reads "/" declarations to the next declaration delimiter, so the
    #      second line belongs to the comment and is not an assignment.
    text = SYNTHETIC_IDENTITY.replace(
        "  // identity on T ❙\n  a = a ❙", "  // identity on T\n  a = a ❙"
    )
    result = inspect_mmt(write(tmp_path, text), modes=BOTH)
    assert [view.source for view in result.mappings] == ["b"]
    assert result.native_row_count == 1


def test_escaped_regions_are_rejected_not_segmented(tmp_path: Path) -> None:
    text = SYNTHETIC_IDENTITY.replace("a : x ❙", "a : \x91x❙\x92 ❙")
    result = inspect_mmt(write(tmp_path, text), modes=BOTH)
    assert [a.accepted for a in result.parse_attempts] == [False, False]
    assert "line 3: escape character U+0091" in (
        result.parse_attempts[0].diagnostic or ""
    )


def test_carriage_returns_count_as_line_breaks(tmp_path: Path) -> None:
    text = SYNTHETIC_IDENTITY.replace("\n", "\r")
    document = read_document(text, SYNTAX)
    assert [a.line for _, a in document.assignments] == [8, 9]


def test_view_before_any_namespace_has_relative_uri(tmp_path: Path) -> None:
    result = inspect_mmt(
        write(tmp_path, "view V : ?A -> ?B =\n  a = b ❙\n❚\n"), modes=BOTH
    )
    assert result.mappings[0].relation == "?V"
    assert any("before any namespace" in w for w in result.parse_attempts[-1].warnings)


def test_projection_of_an_unknown_role_reports_missing_fields() -> None:
    config = replace(
        CONFIG,
        required_projection={
            "assignment.label": "source",
            "view.uri": "relation",
            "assignment.definiens": "target",
        },
    )
    result = inspect_mmt(COMPLETE, modes=BOTH, config=config)
    assert result.missing_required_fields == ("assignment.label",)
    assert result.mappings == ()
    assert not result.ok


# === CLI WITH THE INSTALLED ADAPTER ===


def test_example_configs_load() -> None:
    for name, native in (
        ("inspection.toml", COMPLETE),
        ("inspection-ifip21.toml", WITH_HOLE),
    ):
        config = load_inspection_config(EXAMPLES / name)
        assert config.adapter == "mmt"
        assert config.input_path == native.resolve()


def copy_example(tmp_path: Path, config: str, native: Path) -> Path:
    """Copy one example and its configuration, so results go to tmp_path."""
    shutil.copyfile(native, tmp_path / native.name)
    shutil.copyfile(EXAMPLES / config, tmp_path / config)
    return tmp_path / config


def test_cli_dry_run_writes_nothing(tmp_path: Path) -> None:
    config = copy_example(tmp_path, "inspection.toml", COMPLETE)
    assert main(["inspect", str(config)]) == 0
    assert not (tmp_path / "output").exists()


def test_cli_write_records_the_result(tmp_path: Path) -> None:
    config = copy_example(tmp_path, "inspection.toml", COMPLETE)
    assert main(["inspect", str(config), "--write"]) == 0
    data = json.loads(
        (tmp_path / "output" / "inspection.json").read_text(encoding="utf-8")
    )
    assert data["outcome"] == "accepted"
    assert data["adapter"]["distribution"] == "se-adapter-mmt"
    assert data["native"]["sha256"] == COMPLETE_SHA256
    assert data["mappings"]["count"] == 5
    assert data["mappings"]["rows_not_viewed"] == 0
    assert {
        "feature": "native_verification_with_mmt_system",
        "reason": "pending",
    } in data["adapter"]["limitations"]


def test_cli_native_hole_exits_rejected(tmp_path: Path) -> None:
    config = copy_example(tmp_path, "inspection-ifip21.toml", WITH_HOLE)
    assert main(["inspect", str(config)]) == 1
