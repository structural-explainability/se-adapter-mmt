"""Compare frozen predictions with the output of the official MMT system.

WHY: The comparison reads only frozen data and MMT's own output,
     so it never depends on mutable research code (REQ-P01).
REQ: Standard library only.
REQ: Observations and comparisons are written separately;
     interpretation belongs in interpretations/, never here.
OBS: OMDoc and error formats follow MMT's source at the pinned commit:
     View.toNode (view name, base, from, to), Constant.toNode (constant name),
     Error.toNode (error type, shortMsg, level; sref for source errors),
     and BuildTarget.getErrorFile (errors/<target>/<path>.err).
"""

from __future__ import annotations

import argparse
from collections.abc import Iterator, Mapping, Sequence
import hashlib
import json
from pathlib import Path
import re
import tomllib
from typing import Any
import xml.etree.ElementTree as ET

# === Frozen inputs ===

FREEZE = Path(__file__).resolve().parents[2]
EXPERIMENT = FREEZE / "experiments" / "e01"
PREDICTIONS = EXPERIMENT / "predictions.toml"
ENVIRONMENT = EXPERIMENT / "environment.toml"
OUTCOMES = FREEZE / "policies" / "outcomes.toml"

AGREEMENT = "AGREEMENT"
DISAGREEMENT = "DISAGREEMENT"
ADDITIONAL_INFORMATION = "ADDITIONAL_INFORMATION"
INDETERMINATE = "INDETERMINATE"
NOT_APPLICABLE = "NOT_APPLICABLE"

# WHY: Declarations that bring in other modules rather than assign a symbol.
INCLUDE_TAGS = frozenset({"import", "include", "structure"})
# WHY: A LocalName step for a module is written [module]; MMT names a view's
#      assignment by the domain module it comes from and the symbol name.
COMPLEX_NAME = re.compile(r"^\[(?P<module>[^\]]+)\]/(?P<name>.+)$")
# WHY: A source region is written offset.line.column-offset.line.column
#      or with a colon; the start line is the second number.
SOURCE_REGION = re.compile(r"#(\d+)\.(\d+)\.(\d+)[:-](\d+)\.(\d+)\.(\d+)$")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _load_toml(path: Path) -> dict[str, Any]:
    with path.open("rb") as handle:
        return tomllib.load(handle)


# === Native observations ===


def _source_line(element: ET.Element) -> int | None:
    """Return the start line in the element's own metadata, if recorded."""
    for child in element:
        if _local(child.tag) != "metadata":
            continue
        for node in child.iter():
            for value in node.attrib.values():
                match = SOURCE_REGION.search(value)
                if match:
                    return int(match.group(2))
    return None


def _term(element: ET.Element, role: str) -> str | None:
    """Return a module reference given as an attribute or a child element."""
    if role in element.attrib:
        return element.attrib[role]
    for child in element:
        if _local(child.tag) == role:
            for node in child.iter():
                if "base" in node.attrib and "module" in node.attrib:
                    return f"{node.attrib['base']}?{node.attrib['module']}"
            return "".join(child.itertext()).strip() or None
    return None


def _declaration(element: ET.Element) -> dict[str, Any]:
    name = element.attrib.get("name", "")
    match = COMPLEX_NAME.match(name)
    children = {_local(child.tag) for child in element}
    return {
        "tag": _local(element.tag),
        "name": name,
        "local_name": match.group("name") if match else name,
        "module": match.group("module") if match else None,
        "has_type": "type" in children,
        "has_definition": "definition" in children,
        "line": _source_line(element),
        "attributes": dict(sorted(element.attrib.items())),
    }


def _modules(path: Path) -> Iterator[dict[str, Any]]:
    root = ET.parse(path).getroot()
    for element in root.iter():
        kind = _local(element.tag)
        if kind not in {"view", "theory"}:
            continue
        declarations = [
            _declaration(child)
            for child in element
            if "name" in child.attrib or _local(child.tag) in INCLUDE_TAGS
        ]
        yield {
            "kind": kind,
            "name": element.attrib.get("name", ""),
            "base": element.attrib.get("base"),
            "from": _term(element, "from"),
            "to": _term(element, "to"),
            "implicit": element.attrib.get("implicit") == "true",
            "line": _source_line(element),
            "file": path.as_posix(),
            "declarations": declarations,
        }


def _errors(path: Path) -> list[dict[str, Any]]:
    root = ET.parse(path).getroot()
    return [
        {
            "level": node.attrib.get("level"),
            "type": node.attrib.get("type"),
            "message": node.attrib.get("shortMsg"),
            "source": node.attrib.get("sref"),
        }
        for node in root.iter()
        if _local(node.tag) == "error"
    ]


def observe(archive: Path, log: Path | None) -> dict[str, Any]:
    """Collect MMT's observable output for the examples archive."""
    content = archive / "content"
    modules = (
        [
            module
            for path in sorted(content.rglob("*.omdoc"))
            if content.is_dir()
            for module in _modules(path)
        ]
        if content.is_dir()
        else []
    )
    errors_root = archive / "errors" / "mmt-omdoc"
    errors = (
        {
            path.relative_to(errors_root).as_posix(): _errors(path)
            for path in sorted(errors_root.rglob("*.err"))
        }
        if errors_root.is_dir()
        else {}
    )
    loaded: list[str] = []
    if log is not None and log.is_file():
        text = log.read_text(encoding="utf-8", errors="replace")
        loaded = sorted(set(re.findall(r"\b(?:MMT|sTeX)/[\w.-]+", text)))
    return {
        "modules": modules,
        "errors": errors,
        "archives_named_in_log": loaded,
        "omdoc_digests": {
            path.relative_to(archive).as_posix(): _sha256(path)
            for path in sorted(content.rglob("*.omdoc"))
        }
        if content.is_dir()
        else {},
    }


# === Comparisons ===


def _comparison(
    observation: str, axis: str, outcome: str, basis: str, evidence: Any = None
) -> dict[str, Any]:
    return {
        "observation": observation,
        "axis": axis,
        "outcome": outcome,
        "basis": basis,
        "evidence": evidence,
    }


def _find(
    native: Mapping[str, Any], kind: str, name: str, base: str | None
) -> dict[str, Any] | None:
    for module in native["modules"]:
        if (
            module["kind"] == kind
            and module["name"] == name
            and (base is None or module["base"] in {base, base + "/"})
        ):
            return module
    return None


def _explicit(module: Mapping[str, Any]) -> list[dict[str, Any]]:
    return [d for d in module["declarations"] if d["tag"] not in INCLUDE_TAGS]


def _no_reader_claim(item: Mapping[str, Any]) -> bool:
    reader = item.get("reader")
    return isinstance(reader, dict) and reader.get("claim") == "none"


def _compare_view(item, ns, native) -> list[dict[str, Any]]:
    view = _find(native, "view", item["view"], ns)
    if view is None:
        return [
            _comparison(item["id"], axis, INDETERMINATE, "no native view found")
            for axis in ("reader", "prediction")
        ]
    found = {"from": view["from"], "to": view["to"]}
    reader = item["reader"]
    expected_reader = {"from": ns + reader["domain"], "to": ns + reader["codomain"]}
    return [
        _comparison(
            item["id"],
            "reader",
            AGREEMENT if found == expected_reader else DISAGREEMENT,
            "domain and codomain qualified with the document namespace",
            found,
        ),
        _comparison(
            item["id"],
            "prediction",
            AGREEMENT if found == item["prediction"] else DISAGREEMENT,
            "from and to equal the predicted module identifiers",
            found,
        ),
    ]


def _compare_names(item, ns, native) -> list[dict[str, Any]]:
    view = _find(native, "view", item["view"], ns)
    if view is None:
        return [
            _comparison(item["id"], axis, INDETERMINATE, "no native view found")
            for axis in ("reader", "prediction")
        ]
    names = sorted(d["local_name"] for d in _explicit(view))
    results = []
    for axis, expected in (
        ("reader", item["reader"]["names"]),
        ("prediction", item["prediction"]["names"]),
    ):
        missing = sorted(set(expected) - set(names))
        extra = sorted(set(names) - set(expected))
        if missing:
            outcome, basis = DISAGREEMENT, f"absent natively: {missing}"
        elif extra:
            outcome, basis = INDETERMINATE, f"further native declarations: {extra}"
        else:
            outcome, basis = AGREEMENT, "same explicit declarations"
        results.append(_comparison(item["id"], axis, outcome, basis, names))
    return results


def _compare_resolution(item, ns, native) -> list[dict[str, Any]]:
    view = _find(native, "view", item["view"], ns)
    modules = {d["local_name"]: d["module"] for d in _explicit(view)} if view else {}
    predicted = item["prediction"]["modules"]
    observed = {name: modules.get(name) for name in predicted}
    if not view or any(value is None for value in observed.values()):
        outcome, basis = INDETERMINATE, "native names do not all carry a module"
    elif observed == predicted:
        outcome, basis = AGREEMENT, "every name resolves to the predicted module"
    else:
        wrong = sorted(n for n in predicted if observed[n] != predicted[n])
        outcome, basis = DISAGREEMENT, f"resolved differently: {wrong}"
    reader_outcome = (
        ADDITIONAL_INFORMATION if outcome != INDETERMINATE else INDETERMINATE
    )
    return [
        _comparison(
            item["id"],
            "reader",
            reader_outcome,
            "the reader makes no resolution claim",
            observed,
        ),
        _comparison(item["id"], "prediction", outcome, basis, observed),
    ]


def _compare_locations(item, ns, native) -> list[dict[str, Any]]:
    view = _find(native, "view", item["view"], ns)
    reader = item["reader"]
    expected = {"(view)": reader["view"], **reader["lines"]}
    observed: dict[str, int | None] = {"(view)": view["line"] if view else None}
    if view:
        lines = {d["local_name"]: d["line"] for d in _explicit(view)}
        observed.update({name: lines.get(name) for name in reader["lines"]})
    present = {k: v for k, v in observed.items() if v is not None}
    if not view or len(present) != len(observed):
        outcome, basis = INDETERMINATE, "source references absent"
    else:
        found = [
            convention
            for convention, shift in (("1-based", 0), ("0-based", 1))
            if all(present[k] + shift == expected[k] for k in expected)
        ]
        outcome = AGREEMENT if found else DISAGREEMENT
        basis = f"convention: {found[0]}" if found else "no single convention fits"
    return [
        _comparison(item["id"], "reader", outcome, basis, observed),
        _comparison(item["id"], "prediction", NOT_APPLICABLE, "uncommitted"),
    ]


def _error_file(item, artifacts) -> str:
    path = artifacts[item["artifact"]]["path"].removeprefix("source/")
    return str(Path(path).with_suffix(".err").as_posix())


def _compare_errors(item, artifacts, native, levels) -> list[dict[str, Any]]:
    key = _error_file(item, artifacts)
    errors = native["errors"].get(key)
    results = [_comparison(item["id"], "reader", NOT_APPLICABLE, "no reader claim")]
    if not isinstance(item["prediction"], dict):
        results.append(
            _comparison(item["id"], "prediction", NOT_APPLICABLE, "uncommitted", errors)
        )
    elif errors is None:
        results.append(
            _comparison(item["id"], "prediction", INDETERMINATE, f"{key} absent")
        )
    else:
        limit = levels.index(item["prediction"]["max_level"])
        over = [e for e in errors if e["level"] in levels[limit + 1 :]]
        results.append(
            _comparison(
                item["id"],
                "prediction",
                DISAGREEMENT if over else AGREEMENT,
                f"errors above {item['prediction']['max_level']}: {len(over)}",
                errors,
            )
        )
    return results


def _compare_axiom(item, ns, native) -> list[dict[str, Any]]:
    theory = _find(native, "theory", item["theory"], ns)
    constant = next(
        (
            d
            for d in (theory["declarations"] if theory else [])
            if d["local_name"] == item["constant"]
        ),
        None,
    )
    if constant is None:
        outcome, basis = INDETERMINATE, "constant not found"
    elif constant["has_definition"]:
        outcome, basis = DISAGREEMENT, "constant has a definition"
    elif constant["has_type"]:
        outcome, basis = AGREEMENT, "declared with a type and no definition"
    else:
        outcome, basis = INDETERMINATE, "constant has no type component"
    return [
        _comparison(item["id"], "reader", NOT_APPLICABLE, "no reader claim"),
        _comparison(item["id"], "prediction", outcome, basis, constant),
    ]


def _compare_hole(item, ns, native, artifacts) -> list[dict[str, Any]]:
    view = _find(native, "view", item["view"], ns)
    declaration = next(
        (
            d
            for d in (_explicit(view) if view else [])
            if d["local_name"] == item["name"]
        ),
        None,
    )
    errors = [
        e
        for e in native["errors"].get(_error_file(item, artifacts)) or []
        if item["name"] in (e["message"] or "")
    ]
    evidence = {"declaration": declaration, "errors_naming_it": errors}
    outcome = AGREEMENT if declaration else INDETERMINATE
    basis = (
        "an explicit declaration exists; its native treatment is recorded"
        if declaration
        else "MMT kept no declaration; recorded for interpretation"
    )
    return [
        _comparison(item["id"], "reader", outcome, basis, evidence),
        _comparison(item["id"], "prediction", NOT_APPLICABLE, "uncommitted"),
    ]


def _compare_include(item, ns, native) -> list[dict[str, Any]]:
    view = _find(native, "view", item["view"], ns)
    target = item["target"].lstrip("?")
    includes = [
        d
        for d in (view["declarations"] if view else [])
        if d["tag"] in INCLUDE_TAGS
        and any(target in str(v) for v in d["attributes"].values())
    ]
    elaborated = len(_explicit(view)) if view else 0
    return [
        _comparison(
            item["id"],
            "reader",
            AGREEMENT if includes else INDETERMINATE,
            "explicit include present" if includes else "no include element found",
            includes,
        ),
        _comparison(
            item["id"],
            "implicit",
            ADDITIONAL_INFORMATION if view else INDETERMINATE,
            "declarations MMT records in the view, explicit and elaborated",
            elaborated,
        ),
        _comparison(item["id"], "prediction", NOT_APPLICABLE, "uncommitted"),
    ]


def _compare_dependencies(item, native, environment) -> list[dict[str, Any]]:
    evidence = {
        "direct_references": {k: v for k, v in item["reader"].items() if k != "claim"},
        "declared_archive_dependencies": environment["manifest"]["dependencies"],
        "loaded_by_verification": [
            a["id"] for a in environment["archives"] if a.get("load")
        ],
        "archives_named_in_log": native["archives_named_in_log"],
    }
    return [
        _comparison(
            item["id"],
            "reader",
            ADDITIONAL_INFORMATION
            if native["archives_named_in_log"]
            else INDETERMINATE,
            "categories recorded; no requirement that the sets agree",
            evidence,
        ),
        _comparison(item["id"], "prediction", NOT_APPLICABLE, "uncommitted"),
    ]


def compare(
    predictions: Mapping[str, Any],
    environment: Mapping[str, Any],
    outcomes: Mapping[str, Any],
    native: Mapping[str, Any],
) -> list[dict[str, Any]]:
    """Return every comparison, in observation order."""
    artifacts = {a["id"]: a for a in predictions["artifacts"]}
    levels = list(outcomes["levels"]["order"])
    results: list[dict[str, Any]] = []
    for item in predictions["observations"]:
        artifact = artifacts.get(item["artifact"])
        ns = artifact["namespace"] if artifact else None
        check = item["check"]
        if check == "view":
            results += _compare_view(item, ns, native)
        elif check == "assignments":
            results += _compare_names(item, ns, native)
        elif check == "resolution":
            results += _compare_resolution(item, ns, native)
        elif check == "locations":
            results += _compare_locations(item, ns, native)
        elif check == "errors":
            results += _compare_errors(item, artifacts, native, levels)
        elif check == "axiom":
            results += _compare_axiom(item, ns, native)
        elif check == "hole":
            results += _compare_hole(item, ns, native, artifacts)
        elif check == "include":
            results += _compare_include(item, ns, native)
        elif check == "dependencies":
            results += _compare_dependencies(item, native, environment)
        else:
            raise ValueError(f"{item['id']}: unknown check {check!r}")
    vocabulary = set(outcomes["outcomes"])
    unknown = {r["outcome"] for r in results} - vocabulary
    if unknown:
        raise ValueError(f"outcomes outside the policy vocabulary: {sorted(unknown)}")
    return results


def check_inputs(archive: Path, predictions: Mapping[str, Any]) -> list[str]:
    """Return a problem for each native artifact whose digest differs."""
    problems = []
    for artifact in predictions["artifacts"]:
        path = archive / artifact["path"]
        if not path.is_file():
            problems.append(f"{artifact['id']}: {artifact['path']} missing")
        elif _sha256(path) != artifact["sha256"]:
            problems.append(f"{artifact['id']}: {artifact['path']} digest differs")
    return problems


def _write_json(path: Path, value: Any) -> None:
    # REQ: encoding = "utf-8"; newline = "\n"
    path.write_text(
        json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def main(argv: Sequence[str] | None = None) -> int:
    """Write observations.json and comparisons.json; exit 1 on input mismatch."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--archive", type=Path, required=True, help="MMT/examples")
    parser.add_argument("--log", type=Path, help="captured MMT console output")
    parser.add_argument("--out", type=Path, required=True, help="record directory")
    args = parser.parse_args(argv)

    predictions = _load_toml(PREDICTIONS)
    environment = _load_toml(ENVIRONMENT)
    outcomes = _load_toml(OUTCOMES)
    problems = check_inputs(args.archive, predictions)
    if problems:
        for problem in problems:
            print(f"[compare] input mismatch: {problem}")
        return 1
    native = observe(args.archive, args.log)
    args.out.mkdir(parents=True, exist_ok=True)
    _write_json(
        args.out / "observations.json",
        {
            "predictions_sha256": _sha256(PREDICTIONS),
            "environment_sha256": _sha256(ENVIRONMENT),
            "outcomes_sha256": _sha256(OUTCOMES),
            "native": native,
        },
    )
    results = compare(predictions, environment, outcomes, native)
    _write_json(args.out / "comparisons.json", results)
    for result in results:
        print(
            f"[compare] {result['observation']} {result['axis']}: {result['outcome']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
