from io import BytesIO
from typing import NoReturn
from urllib.error import URLError

import pytest

from dev.scripts import test_conjugare_ro as comparison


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
    forms = comparison.parse_site(PAGE, "dogori")
    assert forms[("indicativ", "prezent", "el")] == {"el dogorește"}
    assert forms[("indicativ", "prezent", "ea")] == {"ea dogorește"}
    assert forms[("conjunctiv", "prezent", "eu")] == {"eu să dogoresc"}
    assert forms[("conjunctiv", "perfect", "ele")] == {"ele să fi dogorit"}
    assert forms[("imperativ", "negativ", "tu")] == {"nu dogori"}
    assert forms[("imperativ", "imperativ", "voi")] == {"dogoriți"}
    assert comparison.parse_site(PAGE, "dogorî")[("indicativ", "prezent", "el")] == {"el dogorăște"}
    with pytest.raises(ValueError, match="No unique"):
        comparison.parse_site(PAGE, "absent")


def test_parse_site_omits_unavailable_forms():
    forms = comparison.parse_site(DEFECTIVE_PAGE, "ninge")
    assert forms == {
        ("infinitiv", "afirmativ", ""): {"ninge"},
        ("indicativ", "prezent", "el"): {"el ninge"},
        ("indicativ", "prezent", "ea"): {"ea ninge"},
    }


def test_unknown_imperative_label_is_still_an_error():
    page = DEFECTIVE_PAGE.replace(b'<div class="cont_conj">-</div>', b'<div class="cont_conj">unexpected</div>', 1)
    with pytest.raises(ValueError, match="Unknown imperative label"):
        comparison.parse_site(page, "ninge")


def test_main_handles_defective_verb(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
    def fake_urlopen(*args: object, **kwargs: object) -> BytesIO:
        return BytesIO(DEFECTIVE_PAGE)

    monkeypatch.setattr(comparison, "urlopen", fake_urlopen)
    assert comparison.main(["ninge"]) == 1
    captured = capsys.readouterr()
    assert "Comparing ninge:" in captured.out
    assert "Compared " in captured.out
    assert captured.err == ""


def test_compare_normalizes_diacritics_and_reports_missing_slots(capsys: pytest.CaptureFixture[str]):
    slot = ("indicativ", "prezent", "voi")
    assert comparison.compare({slot: {"voi dogoriți"}}, {slot: {"voi dogoriţi"}}) == 0
    assert "MATCH" in capsys.readouterr().out
    assert comparison.compare({slot: {"voi dogoriți"}}, {}) == 1
    assert "(missing)" in capsys.readouterr().out


def test_quiet_comparison_only_shows_differences(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
    page = PAGE.replace("dogorește".encode(), "dogorăște".encode(), 1)

    def fake_urlopen(*args: object, **kwargs: object) -> BytesIO:
        return BytesIO(page)

    monkeypatch.setattr(comparison, "urlopen", fake_urlopen)
    assert comparison.main(["-q", "dogori"]) == 1
    output = capsys.readouterr().out
    assert "MATCH " not in output
    assert "DIFFERENT " in output
    assert "conjugare.ro: (missing)" not in output
    assert "indicativ / prezent / voi" not in output
    assert "Compared " in output


def test_quiet_comparison_with_no_differences(capsys: pytest.CaptureFixture[str]):
    forms = {("indicativ", "prezent", "eu"): {"eu dogoresc"}}
    assert comparison.compare(forms, forms, quiet=True) == 0
    output = capsys.readouterr().out
    assert "MATCH " not in output
    assert "DIFFERENT " not in output
    assert "1 slots; 0 differ" in output


def test_quiet_hides_slots_missing_from_site_but_counts_them(capsys: pytest.CaptureFixture[str]):
    site_only = ("indicativ", "prezent", "eu")
    project_only = ("indicativ", "prezent", "tu")
    site: comparison.Forms = {site_only: {"eu dogoresc"}}
    project: comparison.Forms = {project_only: {"tu dogorești"}}

    assert comparison.compare(site, project, quiet=True) == 1
    output = capsys.readouterr().out
    assert "indicativ / prezent / tu" not in output
    assert "conjugare.ro: (missing)" not in output
    assert "indicativ / prezent / eu" in output
    assert "verbecc:      (missing)" in output
    assert "2 slots; 2 differ" in output

    assert comparison.compare(site, project) == 1
    assert "conjugare.ro: (missing)" in capsys.readouterr().out


def test_project_forms_assigns_imperatives_by_number():
    conjugation = comparison.CompleteConjugator(comparison.LangCodeISO639_1.ro).conjugate("dogori")
    forms = comparison.project_forms(conjugation.get_moods().get_data())
    assert forms[("imperativ", "imperativ", "tu")] == {"dogorește"}
    assert forms[("imperativ", "negativ", "voi")] == {"nu dogoriţi"}


def test_invalid_site_response_and_network_error(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
    with pytest.raises(ValueError, match="No unique"):
        comparison.parse_site(b"<html><body>Verbul nu a fost gasit.</body></html>", "dogori")

    def fail(*args: object, **kwargs: object) -> NoReturn:
        raise URLError("unavailable")

    monkeypatch.setattr(comparison, "urlopen", fail)
    assert comparison.main(["dogori"]) == 2
    assert "unavailable" in capsys.readouterr().err
