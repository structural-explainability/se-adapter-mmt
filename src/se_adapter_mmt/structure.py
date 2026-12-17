"""Read the structure of MMT surface syntax without interpreting it.

MMT marks the structure of a document with three documented delimiters:
one ends a module, one ends a declaration, and one separates the parts of
a declaration (https://uniformal.github.io/doc/language/delimiters.html).
This module segments a document at those delimiters, as MMT's own reader
does, and records what it observes: namespaces, imports, theories, views,
and view assignments.

REQ: Observe syntax only. Never parse terms, resolve notations or
     references, type-check, or decide whether a view is total.
REQ: Keep every definiens exactly as written (surrounding whitespace removed).
REQ: Report every construct the reader does not recognize, with its line,
     so nothing is omitted silently.
REQ: Read recognized syntax from mmt.toml [mmt], not from constants here.

OBS: An assignment's source name is recorded as written. MMT resolves it
     against the domain's dependency closure, which can lie in other files.
OBS: Assignment kinds describe observed syntax, not meaning: a single token
     can still be notation for a compound term.
OBS: MMT counts \r\n, \r, and \n each as one line break; so does this reader.

USAGE
    from se_adapter_mmt.structure import SYNTAX, read_document
    document = read_document(text, SYNTAX)
"""

from bisect import bisect_right
from collections.abc import Mapping
from dataclasses import dataclass, field
from importlib.resources import files
from importlib.resources.abc import Traversable
import re
import tomllib
from typing import Any, Final

from se_mapspec.configuration import ConfigError

__all__ = [
    "KIND_COMPOUND",
    "KIND_PLACEHOLDER",
    "KIND_SINGLE_TOKEN",
    "SYNTAX",
    "Assignment",
    "Document",
    "Finding",
    "ModuleReference",
    "StructureError",
    "Syntax",
    "Theory",
    "View",
    "load_syntax",
    "read_document",
]

# === OBSERVED ASSIGNMENT KINDS ===
# WHY: Name what the definiens looks like, never what it means.

KIND_PLACEHOLDER: Final[str] = "placeholder"
KIND_SINGLE_TOKEN: Final[str] = "single-token"
KIND_COMPOUND: Final[str] = "compound"

# WHY: A single token has no whitespace and no grouping or separating
#      characters; anything else is compound.
_SINGLE_TOKEN = re.compile(r"[^\s()\[\]{},]+")

# === FINDING CODES ===
# REQ: Keep in step with mmt.toml [mmt.strict] reject.

UNSUPPORTED_TOP_LEVEL: Final[str] = "unsupported_top_level"
UNSUPPORTED_VIEW_DECLARATION: Final[str] = "unsupported_view_declaration"
VIEW_INCLUDE: Final[str] = "view_include"
NESTED_MODULE: Final[str] = "nested_module"
NO_NAMESPACE: Final[str] = "no_namespace"


class StructureError(ValueError):
    """The document cannot be segmented with the declared structural syntax."""


# === SYNTAX ===


@dataclass(frozen=True, slots=True)
class Syntax:
    """Recognized MMT structural syntax, read from mmt.toml [mmt]."""

    module_delimiters: tuple[str, ...]
    declaration_delimiters: tuple[str, ...]
    object_delimiters: tuple[str, ...]
    escapes: tuple[str, ...]
    namespace: str
    import_: str
    theory: str
    view: str
    implicit: str
    include: str
    arrows: tuple[str, ...]
    opaque_prefixes: tuple[str, ...]
    placeholder: str
    strict_reject: frozenset[str]


def load_syntax(resource: Traversable) -> Syntax:
    """Load the [mmt] table of the adapter configuration.

    Args:
        resource: The adapter's mmt.toml.
    """
    label = f"adapter configuration {resource.name} [mmt]"
    try:
        data = tomllib.loads(resource.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise ConfigError(f"{label}: {exc}") from exc
    mmt = _table(data, "mmt", label)
    delimiters = _table(mmt, "delimiters", label)
    keywords = _table(mmt, "keywords", label)
    assignments = _table(mmt, "assignments", label)
    strict = _table(mmt, "strict", label)
    syntax = Syntax(
        module_delimiters=_texts(delimiters, "module", label),
        declaration_delimiters=_texts(delimiters, "declaration", label),
        object_delimiters=_texts(delimiters, "object", label),
        escapes=_texts(delimiters, "escapes", label),
        namespace=_text(keywords, "namespace", label),
        import_=_text(keywords, "import", label),
        theory=_text(keywords, "theory", label),
        view=_text(keywords, "view", label),
        implicit=_text(keywords, "implicit", label),
        include=_text(keywords, "include", label),
        arrows=_texts(keywords, "arrows", label),
        opaque_prefixes=_texts(keywords, "opaque_prefixes", label),
        placeholder=_text(assignments, "placeholder", label),
        strict_reject=frozenset(_texts(strict, "reject", label)),
    )
    levels = (
        syntax.module_delimiters,
        syntax.declaration_delimiters,
        syntax.object_delimiters,
    )
    every = [mark for level in levels for mark in level]
    if len(every) != len(set(every)) or any(len(mark) != 1 for mark in every):
        raise ConfigError(f"{label}: delimiters must be single, distinct characters.")
    known = {
        UNSUPPORTED_TOP_LEVEL,
        UNSUPPORTED_VIEW_DECLARATION,
        VIEW_INCLUDE,
        NESTED_MODULE,
    }
    unknown = sorted(syntax.strict_reject - known)
    if unknown:
        raise ConfigError(
            f"{label}: unknown strict reject codes {unknown}; allowed: {sorted(known)}."
        )
    return syntax


# === OBSERVATIONS ===


@dataclass(frozen=True, slots=True)
class Finding:
    """A construct the reader observed but does not interpret."""

    code: str
    line: int
    message: str


@dataclass(frozen=True, slots=True)
class ModuleReference:
    """A reference to a module, as written, and where it appears."""

    text: str
    line: int
    role: str


@dataclass(frozen=True, slots=True)
class Assignment:
    """One assignment declared in a view: name = definiens."""

    name: str
    definiens: str
    kind: str
    line: int


@dataclass(frozen=True, slots=True)
class View:
    """A view (theory morphism) as declared, with its explicit assignments."""

    name: str
    uri: str
    domain: str
    codomain: str
    implicit: bool
    line: int
    assignments: tuple[Assignment, ...]
    includes: tuple[ModuleReference, ...]


@dataclass(frozen=True, slots=True)
class Theory:
    """A theory as declared: its name, meta-theory, and declared names."""

    name: str
    meta: str | None
    line: int
    declared_names: frozenset[str]
    includes: tuple[ModuleReference, ...]


@dataclass(frozen=True, slots=True)
class Document:
    """Everything the reader observed in one MMT document."""

    namespaces: tuple[str, ...]
    imports: Mapping[str, str]
    theories: tuple[Theory, ...]
    views: tuple[View, ...]
    references: tuple[ModuleReference, ...]
    findings: tuple[Finding, ...]
    comment_count: int = 0
    module_names: frozenset[str] = field(default_factory=frozenset)

    @property
    def assignments(self) -> tuple[tuple[View, Assignment], ...]:
        """Return every explicit assignment with its enclosing view, in order."""
        return tuple((view, item) for view in self.views for item in view.assignments)

    def external_references(self) -> tuple[ModuleReference, ...]:
        """Return module references not declared in this document, first use only."""
        seen: set[str] = set()
        found: list[ModuleReference] = []
        for reference in self.references:
            if (
                _local_name(reference.text) in self.module_names
                or reference.text in seen
            ):
                continue
            seen.add(reference.text)
            found.append(reference)
        return tuple(found)


# === READER ===


def read_document(text: str, syntax: Syntax) -> Document:
    """Segment an MMT document and record its observable structure.

    Args:
        text: The document, decoded from UTF-8.
        syntax: The recognized structural syntax.

    Raises:
        StructureError: The document cannot be segmented honestly, for example
            an unrecognized view header or text after the last module delimiter.
    """
    for escape in syntax.escapes:
        if (offset := text.find(escape)) != -1:
            raise StructureError(
                f"line {_line_starts(text).count_before(offset)}: escape character "
                f"U+{ord(escape):04X} found; escaped regions are not interpreted, "
                "so the document cannot be segmented reliably"
            )
    reader = _Reader(text, syntax)
    reader.read()
    return reader.document()


class _Reader:
    """Single-use reader that walks one document's modules in order."""

    def __init__(self, text: str, syntax: Syntax) -> None:
        self.text = text
        self.syntax = syntax
        self.namespace: str | None = None
        self.namespaces: list[str] = []
        self.imports: dict[str, str] = {}
        self.theories: list[Theory] = []
        self.views: list[View] = []
        self.references: list[ModuleReference] = []
        self.findings: list[Finding] = []
        self.comments = 0
        self.lines = _line_starts(text)
        # WHY: A higher-level delimiter also ends every lower level.
        self.module_end = _any_of(syntax.module_delimiters)
        self.declaration_end = _any_of(
            syntax.declaration_delimiters + syntax.module_delimiters
        )
        arrows = "|".join(re.escape(arrow) for arrow in syntax.arrows)
        self.view_header = re.compile(
            rf"(?:(?P<implicit>{re.escape(syntax.implicit)})\s+)?"
            rf"{re.escape(syntax.view)}\s+(?P<name>[^\s:=]+)\s*:\s*"
            rf"(?P<domain>\S+?)\s*(?:{arrows})\s*(?P<codomain>\S+?)\s*="
        )
        self.theory_header = re.compile(
            rf"{re.escape(syntax.theory)}\s+(?P<name>[^\s:=]+)"
            rf"(?:\s*:\s*(?P<meta>[^\s=]+))?\s*(?P<eq>=)?"
        )

    def read(self) -> None:
        """Walk every module-level segment."""
        segments, rest = _split(self.text, 0, len(self.text), self.module_end)
        if rest[1] > rest[0] and self.text[rest[0] : rest[1]].strip():
            raise StructureError(
                f"line {self._line(_skip_space(self.text, rest[0]))}: text after the last "
                f"module delimiter {self.syntax.module_delimiters[0]} is not terminated"
            )
        for start, end in segments:
            begin = _skip_space(self.text, start)
            if begin < end:
                self._module(begin, end)

    def document(self) -> Document:
        """Return what was observed."""
        names = {theory.name for theory in self.theories} | {
            view.name for view in self.views
        }
        return Document(
            namespaces=tuple(self.namespaces),
            imports=dict(self.imports),
            theories=tuple(self.theories),
            views=tuple(self.views),
            references=tuple(self.references),
            findings=tuple(self.findings),
            comment_count=self.comments,
            module_names=frozenset(names),
        )

    # === MODULE LEVEL ===

    def _module(self, start: int, end: int) -> None:
        """Classify one module-level segment."""
        segment = self.text[start:end]
        line = self._line(start)
        if self._is_comment(segment):
            self.comments += 1
            return
        word = segment.split(maxsplit=1)[0]
        if word == self.syntax.namespace:
            self.namespace = segment[len(word) :].strip()
            self.namespaces.append(self.namespace)
        elif word == self.syntax.import_:
            self._import(segment, line)
        elif word == self.syntax.theory:
            self._theory(start, end, line)
        elif word in (self.syntax.view, self.syntax.implicit):
            self._view(start, end, line)
        else:
            self.findings.append(
                Finding(
                    UNSUPPORTED_TOP_LEVEL,
                    line,
                    f"module-level declaration '{word}' is not recognized; "
                    "its content was not inspected",
                )
            )

    def _import(self, segment: str, line: int) -> None:
        """Record a namespace abbreviation: import <prefix> <uri>."""
        parts = segment.split()
        if len(parts) != 3:
            self.findings.append(
                Finding(
                    UNSUPPORTED_TOP_LEVEL,
                    line,
                    "import declaration is not 'import <prefix> <uri>'",
                )
            )
            return
        self.imports[parts[1]] = parts[2]

    def _theory(self, start: int, end: int, line: int) -> None:
        """Record a theory's name, meta-theory, declared names, and includes."""
        match = self.theory_header.match(self.text, start, end)
        if match is None:
            raise StructureError(f"line {line}: theory header is not recognized")
        meta = match.group("meta")
        if meta:
            self.references.append(ModuleReference(meta, line, "meta-theory"))
        names: set[str] = set()
        includes: list[ModuleReference] = []
        if match.group("eq"):
            for decl_start, decl_end in self._declarations(match.end(), end):
                decl = self.text[decl_start:decl_end]
                decl_line = self._line(decl_start)
                if self._is_comment(decl):
                    self.comments += 1
                    continue
                word = decl.split(maxsplit=1)[0]
                if word == self.syntax.include:
                    reference = ModuleReference(
                        decl[len(word) :].strip(), decl_line, "include"
                    )
                    includes.append(reference)
                    self.references.append(reference)
                elif word in (
                    self.syntax.theory,
                    self.syntax.view,
                    self.syntax.implicit,
                ):
                    self._nested(word, decl_line)
                elif name := _declared_name(decl, self.syntax.object_delimiters):
                    names.add(name)
        self.theories.append(
            Theory(match.group("name"), meta, line, frozenset(names), tuple(includes))
        )

    def _view(self, start: int, end: int, line: int) -> None:
        """Record a view header and each of its declarations."""
        match = self.view_header.match(self.text, start, end)
        if match is None:
            header = self.text[start:end].split("=", 1)[0].strip()
            raise StructureError(
                f"line {line}: view header '{header}' is not recognized; expected "
                f"'view <name> : <domain> {self.syntax.arrows[0]} <codomain> ='"
            )
        name = match.group("name")
        if self.namespace is None:
            self.findings.append(
                Finding(
                    NO_NAMESPACE,
                    line,
                    f"view {name} is declared before any namespace; its URI is relative",
                )
            )
        uri = f"{self.namespace or ''}?{name}"
        domain, codomain = match.group("domain"), match.group("codomain")
        self.references.append(ModuleReference(domain, line, "domain"))
        self.references.append(ModuleReference(codomain, line, "codomain"))
        assignments: list[Assignment] = []
        includes: list[ModuleReference] = []
        for decl_start, decl_end in self._declarations(match.end(), end):
            decl = self.text[decl_start:decl_end]
            decl_line = self._line(decl_start)
            if self._is_comment(decl):
                self.comments += 1
                continue
            word = decl.split(maxsplit=1)[0]
            if word == self.syntax.include:
                reference = ModuleReference(
                    decl[len(word) :].strip(), decl_line, "include"
                )
                includes.append(reference)
                self.references.append(reference)
                self.findings.append(
                    Finding(
                        VIEW_INCLUDE,
                        decl_line,
                        f"view {name} includes {reference.text}; the assignments this "
                        "include adds are implicit and are not enumerated",
                    )
                )
            elif word in (self.syntax.theory, self.syntax.view, self.syntax.implicit):
                self._nested(word, decl_line)
            elif assignment := self._assignment(decl, decl_line):
                assignments.append(assignment)
            else:
                first = decl.splitlines()[0].strip()
                self.findings.append(
                    Finding(
                        UNSUPPORTED_VIEW_DECLARATION,
                        decl_line,
                        f"view {name}: declaration '{first}' is not a plain "
                        "'name = definiens' assignment; it was not counted or projected",
                    )
                )
        self.views.append(
            View(
                name=name,
                uri=uri,
                domain=domain,
                codomain=codomain,
                implicit=match.group("implicit") is not None,
                line=line,
                assignments=tuple(assignments),
                includes=tuple(includes),
            )
        )

    # === DECLARATION LEVEL ===

    def _assignment(self, decl: str, line: int) -> Assignment | None:
        """Return the declaration as an assignment, or None if it is not one."""
        match = re.fullmatch(
            r"(?P<name>[^\s=:]+)\s*=(?P<definiens>.*)", decl, re.DOTALL
        )
        if match is None:
            return None
        definiens = match.group("definiens").strip()
        if not definiens or any(
            mark in definiens for mark in self.syntax.object_delimiters
        ):
            return None
        if definiens == self.syntax.placeholder:
            kind = KIND_PLACEHOLDER
        elif _SINGLE_TOKEN.fullmatch(definiens):
            kind = KIND_SINGLE_TOKEN
        else:
            kind = KIND_COMPOUND
        return Assignment(match.group("name"), definiens, kind, line)

    def _declarations(self, start: int, end: int) -> list[tuple[int, int]]:
        """Return the non-blank declarations between start and end.

        WHY: The last declaration before a module delimiter may omit
             its own declaration delimiter, so the remainder counts too.
        """
        segments, rest = _split(self.text, start, end, self.declaration_end)
        found = [*segments, rest]
        result: list[tuple[int, int]] = []
        for seg_start, seg_end in found:
            begin = _skip_space(self.text, seg_start)
            stop = seg_end
            while stop > begin and self.text[stop - 1].isspace():
                stop -= 1
            if begin < stop:
                result.append((begin, stop))
        return result

    def _nested(self, word: str, line: int) -> None:
        """Record a module declared inside another module."""
        self.findings.append(
            Finding(
                NESTED_MODULE,
                line,
                f"nested module declaration '{word}' is not supported",
            )
        )

    def _is_comment(self, text: str) -> bool:
        """Report whether a declaration is an opaque element (comment or text)."""
        return text.startswith(self.syntax.opaque_prefixes)

    def _line(self, offset: int) -> int:
        """Return the 1-based line number of a character offset."""
        return self.lines.count_before(offset)


# === HELPERS ===


def _any_of(marks: tuple[str, ...]) -> re.Pattern[str]:
    """Return a pattern matching any one of the given delimiter characters."""
    return re.compile("[" + "".join(re.escape(mark) for mark in marks) + "]")


def _split(
    text: str, start: int, end: int, delimiter: re.Pattern[str]
) -> tuple[list[tuple[int, int]], tuple[int, int]]:
    """Split text[start:end] at each delimiter character.

    Returns:
        The terminated segments, and the unterminated remainder.
    """
    segments: list[tuple[int, int]] = []
    position = start
    while (found := delimiter.search(text, position, end)) is not None:
        segments.append((position, found.start()))
        position = found.end()
    return segments, (position, end)


@dataclass(frozen=True, slots=True)
class _LineStarts:
    """Offsets at which lines start, counting \\r\\n, \\r, and \\n as one break."""

    starts: tuple[int, ...]

    def count_before(self, offset: int) -> int:
        """Return the 1-based line number containing offset."""
        return bisect_right(self.starts, offset)


def _line_starts(text: str) -> _LineStarts:
    """Index the start of every line."""
    return _LineStarts((0, *(m.end() for m in re.finditer(r"\r\n|\r|\n", text))))


def _skip_space(text: str, position: int) -> int:
    """Return the first non-whitespace offset at or after position."""
    while position < len(text) and text[position].isspace():
        position += 1
    return position


def _declared_name(decl: str, object_delimiters: tuple[str, ...]) -> str | None:
    """Return the name a theory declaration introduces, if it has the usual form."""
    marks = "".join(re.escape(mark) for mark in object_delimiters)
    match = re.match(rf"([^\s:={marks}]+)\s*[:={marks}]", decl)
    return match.group(1) if match else None


def _local_name(reference: str) -> str | None:
    """Return the module name of a relative reference such as ?Monoid."""
    return (
        reference[1:]
        if reference.startswith("?") and "?" not in reference[1:]
        else None
    )


def _table(data: Mapping[str, Any], key: str, label: str) -> Mapping[str, Any]:
    """Return a required TOML table."""
    value = data.get(key)
    if not isinstance(value, dict):
        raise ConfigError(f"{label}: missing required table [{key}].")
    return value


def _text(data: Mapping[str, Any], key: str, label: str) -> str:
    """Return a required non-empty string."""
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"{label}: '{key}' must be a non-empty string.")
    return value


def _texts(data: Mapping[str, Any], key: str, label: str) -> tuple[str, ...]:
    """Return a required non-empty list of non-empty strings."""
    value = data.get(key)
    if (
        not isinstance(value, list)
        or not value
        or not all(isinstance(v, str) and v for v in value)
    ):
        raise ConfigError(f"{label}: '{key}' must be a non-empty list of strings.")
    return tuple(value)


# WHY: Load the syntax shipped inside this package, so it always travels
#      with the reader that uses it.
SYNTAX = load_syntax(files("se_adapter_mmt").joinpath("mmt.toml"))
