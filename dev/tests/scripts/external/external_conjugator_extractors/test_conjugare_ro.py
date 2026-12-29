from io import BytesIO
from typing import NoReturn
from urllib.error import URLError

import pytest

from dev.scripts.external import compare_verbecc_conjugation_with_externals as comparison
from dev.scripts.external.external_conjugator_extractors import conjugare_ro


PAGE = """
<html><body>
<div class="box_conj"><b>Infinitiv</b><div class="cont_conj">dogori</div></div>
<div class="box_conj"><b>Prezent</b>
  <div class="cont_conj"><i>el/ea</i> dogorește</div>
  <div class="cont_conj"><i>voi</i> dogoriți</div>
</div>
<div class="box_conj"><b>Conjunctiv Prezent</b>
  <div class="cont_conj"><i>eu (să)</i> dogoresc</div>
</div>
<div class="box_conj"><b>Conjunctiv Perfect</b>
  <div class="cont_conj"><i>ei/ele să fi</i> dogorit</div>
</div>
<div class="box_conj"><b>Imperativ persoana a doua</b>
  <div class="cont_conj"><i>singular negativ</i> nu dogori</div>
  <div class="cont_conj"><i>plural</i> dogoriți</div>
</div>
<div class="box_conj"><b>Infinitiv</b><div class="cont_conj">dogorî</div></div>
<div class="box_conj"><b>Prezent</b>
  <div class="cont_conj"><i>el/ea</i> dogorăște</div>
</div>
</body></html>
""".encode()

DEFECTIVE_PAGE = """
<html><body>
<div class="box_conj"><b>Infinitiv</b><div class="cont_conj">ninge</div></div>
<div class="box_conj"><b>Imperativ persoana a doua</b>
  <div class="cont_conj">-</div>
  <div class="cont_conj">- </div>
  <div class="cont_conj">-</div>
  <div class="cont_conj">- </div>
</div>
<div class="box_conj"><b>Prezent</b>
  <div class="cont_conj">-</div>
  <div class="cont_conj">-</div>
  <div class="cont_conj"><i>el/ea</i> ninge</div>
  <div class="cont_conj">-</div>
  <div class="cont_conj">-</div>
  <div class="cont_conj">-</div>
</div>
</body></html>
""".encode()


def test_parse_site_selects_variant_and_expands_persons():
    forms = conjugare_ro.parse_site(PAGE, "dogori")
    assert forms[("indicativ", "prezent", "el")] == {"el dogorește"}
    assert forms[("indicativ", "prezent", "ea")] == {"ea dogorește"}
    assert forms[("conjunctiv", "prezent", "eu")] == {"eu să dogoresc"}
    assert forms[("conjunctiv", "perfect", "ele")] == {"ele să fi dogorit"}
    assert forms[("imperativ", "negativ", "tu")] == {"nu dogori"}
    assert forms[("imperativ", "imperativ", "voi")] == {"dogoriți"}
    assert conjugare_ro.parse_site(PAGE, "dogorî")[("indicativ", "prezent", "el")] == {"el dogorăște"}
    with pytest.raises(ValueError, match="No unique"):
        conjugare_ro.parse_site(PAGE, "absent")


def test_parse_site_omits_unavailable_forms():
    forms = conjugare_ro.parse_site(DEFECTIVE_PAGE, "ninge")
    assert forms == {
        ("infinitiv", "afirmativ", ""): {"ninge"},
        ("indicativ", "prezent", "el"): {"el ninge"},
        ("indicativ", "prezent", "ea"): {"ea ninge"},
    }


def test_unknown_imperative_label_is_still_an_error():
    page = DEFECTIVE_PAGE.replace(b'<div class="cont_conj">-</div>', b'<div class="cont_conj">unexpected</div>', 1)
    with pytest.raises(ValueError, match="Unknown imperative label"):
        conjugare_ro.parse_site(page, "ninge")


def test_main_handles_defective_verb(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
    def fake_urlopen(*args: object, **kwargs: object) -> BytesIO:
        return BytesIO(DEFECTIVE_PAGE)

    monkeypatch.setattr(conjugare_ro, "urlopen", fake_urlopen)
    assert comparison.main(["--lang", "ro", "ninge"]) == 1
    captured = capsys.readouterr()
    assert "Comparing ninge:" in captured.out
    assert "Compared " in captured.out
    assert captured.err == ""


def test_compare_normalizes_diacritics_and_reports_missing_slots(capsys: pytest.CaptureFixture[str]):
    slot = ("indicativ", "prezent", "voi")
    assert comparison.compare({slot: {"voi dogoriţi"}}, {"conjugare.ro": {slot: {"voi dogoriți"}}}) == 0
    assert "MATCH" in capsys.readouterr().out
    assert comparison.compare({}, {"conjugare.ro": {slot: {"voi dogoriți"}}}) == 1
    assert "(missing)" in capsys.readouterr().out


def test_quiet_comparison_only_shows_differences(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
    page = PAGE.replace("dogorește".encode(), "dogorăște".encode(), 1)

    def fake_urlopen(*args: object, **kwargs: object) -> BytesIO:
        return BytesIO(page)

    monkeypatch.setattr(conjugare_ro, "urlopen", fake_urlopen)
    assert comparison.main(["--lang", "ro", "-q", "dogori"]) == 1
    output = capsys.readouterr().out
    assert "MATCH" not in output
    assert "DIFFERENT" in output
    assert "indicativ / prezent / voi" not in output
    assert "Compared " in output


def test_quiet_comparison_with_no_differences(capsys: pytest.CaptureFixture[str]):
    forms = {("indicativ", "prezent", "eu"): {"eu dogoresc"}}
    assert comparison.compare(forms, {"conjugare.ro": forms}, quiet=True) == 0
    output = capsys.readouterr().out
    assert "MATCH" not in output
    assert "DIFFERENT" not in output
    assert "1 slots; 0 differ" in output


def test_quiet_hides_slots_missing_from_site_but_counts_them(capsys: pytest.CaptureFixture[str]):
    site_only = ("indicativ", "prezent", "eu")
    project_only = ("indicativ", "prezent", "tu")
    site: comparison.Forms = {site_only: {"eu dogoresc"}}
    project: comparison.Forms = {project_only: {"tu dogorești"}}

    assert comparison.compare(project, {"conjugare.ro": site}, quiet=True) == 1
    output = capsys.readouterr().out
    assert "indicativ / prezent / tu" not in output
    assert "indicativ / prezent / eu" in output
    assert "(missing)" in output
    assert "2 slots; 2 differ" in output

    assert comparison.compare(project, {"conjugare.ro": site}) == 1
    assert "(missing)" in capsys.readouterr().out


def test_comparison_table_shows_each_alternative_and_matches_by_normalized_form(
    capsys: pytest.CaptureFixture[str],
):
    slot = ("indicativ", "prezent", "voi")
    project: dict[comparison.Slot, list[str]] = {slot: ["voi dogoriţi", "voi altă formă"]}
    site: comparison.Forms = {slot: {"voi dogoriți", "voi diferit"}}
    assert comparison.compare(project, {"conjugare.ro": site}) == 1
    lines = capsys.readouterr().out.splitlines()
    assert [cell.strip() for cell in lines[0].split("|")] == [
        "verbecc", "conjugare.ro", "mood / tense / person [variant no.]", "result",
    ]
    rows = [[cell.strip() for cell in line.split("|")] for line in lines[2:] if "|" in line]
    assert rows == [
        ["voi dogoriţi", "voi dogoriți", "indicativ / prezent / voi", "MATCH"],
        ["voi altă formă", "voi diferit", "indicativ / prezent / voi [1]", "DIFFERENT"],
    ]


def test_comparison_numbers_variants_in_project_order_even_when_a_variant_matches(
    capsys: pytest.CaptureFixture[str],
):
    slot = ("condițional", "perfect", "ea")
    project: dict[comparison.Slot, list[str]] = {slot: ["ea ar fi dogorit", "ea ar fi dogorât", "ea ar fi alternativ"]}
    site: comparison.Forms = {slot: {"ea ar fi dogorât"}}
    assert comparison.compare(project, {"conjugare.ro": site}) == 1
    lines = capsys.readouterr().out.splitlines()
    rows = [[cell.strip() for cell in line.split("|")] for line in lines[2:] if "|" in line]
    assert rows == [
        ["ea ar fi dogorit", "(missing)", "condițional / perfect / ea", "DIFFERENT"],
        ["ea ar fi dogorât", "ea ar fi dogorât", "condițional / perfect / ea [1]", "MATCH"],
        ["ea ar fi alternativ", "(missing)", "condițional / perfect / ea [2]", "DIFFERENT"],
    ]


def test_quiet_comparison_preserves_hidden_default_variant_number(capsys: pytest.CaptureFixture[str]):
    slot = ("indicativ", "prezent", "eu")
    project: dict[comparison.Slot, list[str]] = {slot: ["eu dogoresc", "eu dogorăsc"]}
    site: comparison.Forms = {slot: {"eu dogoresc"}}
    assert comparison.compare(project, {"conjugare.ro": site}, quiet=True) == 1
    lines = capsys.readouterr().out.splitlines()
    rows = [[cell.strip() for cell in line.split("|")] for line in lines[2:] if "|" in line]
    assert rows == [["eu dogorăsc", "(missing)", "indicativ / prezent / eu [1]", "DIFFERENT"]]


def test_variant_numbering_restarts_per_slot_with_missing_project_forms(capsys: pytest.CaptureFixture[str]):
    site: comparison.Forms = {
        ("indicativ", "prezent", "eu"): {"eu alternativ", "eu implicit"},
        ("indicativ", "prezent", "tu"): {"tu formă"},
    }
    assert comparison.compare({}, {"conjugare.ro": site}) == 1
    lines = capsys.readouterr().out.splitlines()
    rows = [[cell.strip() for cell in line.split("|")] for line in lines[2:] if "|" in line]
    assert rows == [
        ["(missing)", "eu alternativ", "indicativ / prezent / eu", "DIFFERENT"],
        ["(missing)", "eu implicit", "indicativ / prezent / eu [1]", "DIFFERENT"],
        ["(missing)", "tu formă", "indicativ / prezent / tu", "DIFFERENT"],
    ]


def test_project_forms_preserves_default_and_variant_order():
    conjugation = comparison.CompleteConjugator(comparison.LangCodeISO639_1.ro).conjugate("dogorî")
    forms = comparison.project_forms(conjugation.get_moods().get_data())
    assert forms[("condițional", "perfect", "ea")] == ["ea ar fi dogorit", "ea ar fi dogorât"]


def test_comparison_supports_multiple_external_columns(capsys: pytest.CaptureFixture[str]):
    slot = ("indicativ", "prezent", "eu")
    project: comparison.Forms = {slot: {"eu cânt"}}
    assert comparison.compare(project, {"first": project, "second": {slot: {"eu cântă"}}}) == 1
    lines = capsys.readouterr().out.splitlines()
    assert [cell.strip() for cell in lines[0].split("|")][:3] == ["verbecc", "first", "second"]
    rows = [[cell.strip() for cell in line.split("|")] for line in lines[2:] if "|" in line]
    assert rows == [
        ["eu cânt", "eu cânt", "eu cântă", "indicativ / prezent / eu", "DIFFERENT"],
    ]


def test_comparison_preserves_equivalent_spelling_alternatives(capsys: pytest.CaptureFixture[str]):
    slot = ("indicativ", "prezent", "voi")
    project: comparison.Forms = {slot: {"voi dogoriţi", "voi dogoriți"}}
    site: comparison.Forms = {slot: {"voi dogoriți"}}
    assert comparison.compare(project, {"conjugare.ro": site}) == 0
    lines = capsys.readouterr().out.splitlines()
    rows = [[cell.strip() for cell in line.split("|")] for line in lines[2:] if "|" in line]
    assert {row[0] for row in rows} == project[slot]
    assert all(row[1] == "voi dogoriți" and row[3] == "MATCH" for row in rows)


def test_project_forms_assigns_imperatives_by_number():
    conjugation = comparison.CompleteConjugator(comparison.LangCodeISO639_1.ro).conjugate("dogori")
    forms = comparison.project_forms(conjugation.get_moods().get_data())
    assert forms[("imperativ", "imperativ", "tu")] == ["dogorește"]
    assert forms[("imperativ", "negativ", "voi")] == ["nu dogoriţi"]


def test_invalid_site_response_and_network_error(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
    with pytest.raises(ValueError, match="No unique"):
        conjugare_ro.parse_site(b"<html><body>Verbul nu a fost gasit.</body></html>", "dogori")

    def fail(*args: object, **kwargs: object) -> NoReturn:
        raise URLError("unavailable")

    monkeypatch.setattr(conjugare_ro, "urlopen", fail)
    assert comparison.main(["--lang", "ro", "dogori"]) == 2
    assert "unavailable" in capsys.readouterr().err
