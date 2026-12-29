from io import BytesIO
from urllib.error import URLError

import pytest

from dev.scripts.external import compare_verbecc_conjugation_with_externals as comparison
from dev.scripts.external.external_conjugator_extractors import conjugare_ro, dexonline


def _table(verb: str, participle: str, present: str) -> str:
    labels = ["I (eu)", "a II-a (tu)", "a III-a (el, ea)", "I (noi)", "a II-a (voi)", "a III-a (ei, ele)"]
    rows = "".join(
        f'<tr><td class="person">{label}</td>'
        f'<td class="form"><ul><li>{present}</li>'
        '<li class="notRecommended">incorrect</li></ul></td>'
        + ''.join('<td class="form"><ul><li>form</li></ul></td>' for _ in range(4))
        + '</tr>'
        for label in labels
    )
    return f"""
    <table class="lexeme">
      <tr><td>verb</td><td>infinitiv</td><td>infinitiv lung</td><td>participiu</td>
          <td>gerunziu</td><td>imperativ pers. a II-a</td></tr>
      <tr><td class="form"><ul><li>{verb}</li></ul></td>
          <td class="form"><ul><li>lung</li></ul></td>
          <td class="form"><ul><li>{participle}</li><li class="elision">elided</li></ul></td>
          <td class="form"><ul><li>gerunziu</li></ul></td></tr>
      <tr><td class="form"><ul><li>imperativ</li><li>variant</li></ul></td>
          <td class="form"> — </td></tr>
      <tr><td class="inflection">numărul</td><td class="inflection">persoana</td>
          <td class="inflection">prezent</td><td class="inflection">conjunctiv prezent</td>
          <td class="inflection">imperfect</td><td class="inflection">perfect simplu</td>
          <td class="inflection">mai mult ca perfect</td></tr>
      {rows}
    </table>
    """


PAGE = ("<html><body>" + _table("dogori", "dogorit", "dogoresc")
        + _table("dogorî", "dogorât", "dogorăsc") + "</body></html>").encode()


def test_extracts_only_matching_paradigm_and_usable_variants():
    forms = dexonline.parse_site(PAGE, "dogorî")
    assert forms[("infinitiv", "afirmativ", "")] == {"dogorî"}
    assert forms[("participiu", "participiu", "")] == {"dogorât"}
    assert forms[("indicativ", "prezent", "ea")] == {"ea dogorăsc"}
    assert forms[("conjunctiv", "prezent", "ei")] == {"ei să form"}
    assert forms[("imperativ", "imperativ", "tu")] == {"imperativ", "variant"}
    assert ("imperativ", "imperativ", "voi") not in forms
    assert dexonline.parse_site(PAGE, "dogori")[("participiu", "participiu", "")] == {"dogorit"}


def test_missing_or_changed_paradigm_is_reported():
    with pytest.raises(ValueError, match="No dexonline verb paradigm"):
        dexonline.parse_site(PAGE, "absent")
    with pytest.raises(ValueError, match="tense headings"):
        dexonline.parse_site(PAGE.replace(b"perfect simplu", b"unexpected"), "dogorî")


def test_comparison_can_use_dexonline(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]):
    monkeypatch.setattr(dexonline, "urlopen", lambda *args, **kwargs: BytesIO(PAGE))
    assert comparison.main(["--source", "dexonline", "dogorî"]) == 1
    output = capsys.readouterr().out
    assert "https://dexonline.ro/definitie/dogor%C3%AE" in output
    assert "dexonline" in output
    assert "dogorât" in output


def test_comparison_can_use_both_sources(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]):
    monkeypatch.setattr(dexonline, "extract", lambda word: dexonline.parse_site(PAGE, word))
    monkeypatch.setattr(conjugare_ro, "extract", lambda word: {("infinitiv", "afirmativ", ""): {word}})
    assert comparison.main(["--source", "conjugare.ro", "--source", "dexonline", "dogorî"]) == 1
    output = capsys.readouterr().out
    assert "conjugare.ro" in output
    assert "dexonline" in output


def test_dexonline_lookup_error_is_reported(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]):
    def fail(*args: object, **kwargs: object) -> None:
        raise URLError("unavailable")

    monkeypatch.setattr(dexonline, "urlopen", fail)
    assert comparison.main(["--source", "dexonline", "dogorî"]) == 2
    assert "unavailable" in capsys.readouterr().err
