"""Engineering validation of the comparison instrument on SYNTHETIC output.

REQ: These tests establish instrument behavior before formal execution.
     They are never evidence about MMT (see fixtures/README.md).
"""

from pathlib import Path
import shutil
from typing import Any

from mmt_native_verification import compare as c
import pytest

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "synthetic-examples"


@pytest.fixture
def frozen() -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """Load the frozen predictions, environment, and outcome policy."""
    return (
        c._load_toml(c.PREDICTIONS),
        c._load_toml(c.ENVIRONMENT),
        c._load_toml(c.OUTCOMES),
    )


def outcomes(results: list[dict[str, Any]]) -> dict[tuple[str, str], str]:
    """Index comparison outcomes by observation and axis."""
    return {(r["observation"], r["axis"]): r["outcome"] for r in results}


def run(frozen, archive: Path) -> dict[tuple[str, str], str]:
    """Observe an archive and compare it with the frozen predictions."""
    native = c.observe(archive, archive / "mmt-console.log")
    return outcomes(c.compare(*frozen, native))


def test_predictions_use_only_known_checks_and_unique_ids(frozen) -> None:
    """Predictions use only known checks and unique ids."""
    ids = [o["id"] for o in frozen[0]["observations"]]
    assert len(ids) == len(set(ids))
    assert {o["artifact"] for o in frozen[0]["observations"]} <= {"A1", "A2", "A1 A2"}


def test_matching_synthetic_output_agrees(frozen) -> None:
    """Matching synthetic output agrees."""
    got = run(frozen, FIXTURE)
    for key in (
        ("O01-nat-view", "prediction"),
        ("O02-nat-assignments", "prediction"),
        ("O03-nat-resolution", "prediction"),
        ("O04-nat-locations", "reader"),
        ("O05-nat-errors", "prediction"),
        ("O06-nat-axiom", "prediction"),
        ("O07-ifip-views", "reader"),
        ("O08-ifip-eta-view", "reader"),
        ("O09-ifip-assignments", "reader"),
        ("O10-ifip-eta-assignments", "reader"),
        ("O11-ifip-hole", "reader"),
        ("O12-ifip-include", "reader"),
        ("O13-ifip-locations", "reader"),
    ):
        assert got[key] == "AGREEMENT", key


def test_reader_without_a_claim_is_never_in_agreement_or_disagreement(frozen) -> None:
    """Reader without a claim is never in agreement or disagreement."""
    got = run(frozen, FIXTURE)
    assert got[("O03-nat-resolution", "reader")] == "ADDITIONAL_INFORMATION"
    assert got[("O05-nat-errors", "reader")] == "NOT_APPLICABLE"
    assert got[("O06-nat-axiom", "reader")] == "NOT_APPLICABLE"
    assert got[("O15-dependencies", "reader")] == "ADDITIONAL_INFORMATION"


def test_an_error_for_the_hole_is_recorded_not_required(frozen) -> None:
    """An error for the hole is recorded not required."""
    got = run(frozen, FIXTURE)
    assert got[("O14-ifip-errors", "prediction")] == "NOT_APPLICABLE"
    assert got[("O11-ifip-hole", "prediction")] == "NOT_APPLICABLE"


def test_missing_output_is_indeterminate_not_disagreement(frozen, tmp_path) -> None:
    """Missing output is indeterminate not disagreement."""
    got = run(frozen, tmp_path)
    assert got[("O01-nat-view", "prediction")] == "INDETERMINATE"
    assert got[("O05-nat-errors", "prediction")] == "INDETERMINATE"
    assert "DISAGREEMENT" not in got.values()


def test_wrong_resolution_and_error_are_disagreements(frozen, tmp_path) -> None:
    """Wrong resolution and error are disagreements."""
    archive = tmp_path / "a"
    shutil.copytree(FIXTURE, archive)
    tutorial = archive / "content" / "tutorial.omdoc"
    text = tutorial.read_text(encoding="utf-8")
    # REQ: encoding = "utf-8"; newline = "\n"
    tutorial.write_text(
        text.replace("tutorial?Semigroup]/u", "tutorial?Monoid]/u"),
        encoding="utf-8",
        newline="\n",
    )
    errors = archive / "errors" / "mmt-omdoc" / "tutorial" / "3-literalsrules.err"
    # REQ: encoding = "utf-8"; newline = "\n"
    errors.write_text(
        '<errors><error type="t" shortMsg="m" level="error"/></errors>\n',
        encoding="utf-8",
        newline="\n",
    )
    got = run(frozen, archive)
    assert got[("O03-nat-resolution", "prediction")] == "DISAGREEMENT"
    assert got[("O05-nat-errors", "prediction")] == "DISAGREEMENT"


def test_extra_native_declarations_need_interpretation(frozen, tmp_path) -> None:
    """Extra native declarations need interpretation."""
    archive = tmp_path / "a"
    shutil.copytree(FIXTURE, archive)
    ifip = archive / "content" / "ifip21.omdoc"
    text = ifip.read_text(encoding="utf-8")
    # REQ: encoding = "utf-8"; newline = "\n"
    ifip.write_text(
        text.replace("<import ", '<constant name="elaborated"/><import ', 1),
        encoding="utf-8",
        newline="\n",
    )
    got = run(frozen, archive)
    assert got[("O10-ifip-eta-assignments", "reader")] == "INDETERMINATE"


def test_input_digests_are_checked(frozen, tmp_path) -> None:
    """Input digests are checked."""
    problems = c.check_inputs(tmp_path, frozen[0])
    assert len(problems) == 3
    assert all("missing" in p for p in problems)
    target = tmp_path / frozen[0]["artifacts"][0]["path"]
    target.parent.mkdir(parents=True)
    target.write_bytes(b"changed")
    assert any("digest differs" in p for p in c.check_inputs(tmp_path, frozen[0]))


def test_main_refuses_mismatched_inputs(tmp_path) -> None:
    """Main refuses mismatched inputs."""
    assert c.main(["--archive", str(tmp_path), "--out", str(tmp_path / "o")]) == 1
    assert not (tmp_path / "o").exists()
