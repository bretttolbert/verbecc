from io import BytesIO
from urllib.request import Request

import pytest

from dev.scripts.external.external_conjugator_extractors import softcatala


def _panel(title: str, forms: list[str]) -> str:
    rows = "".join(f"<tr><td>{form}</td></tr>" for form in forms)
    return f'<div class="panel panel-primary"><div class="panel-heading">{title}</div><table>{rows}</table></div>'


PAGE = f"""
<div id="conjugador-verb-caixa">
  <h3>parlar</h3>
  <div id="indicatiu" class="result-conjugador"><div class="tense-grid">
    {_panel("Present", [
        'parlo<span class="variant"> (cent.)</span>, parle<span class="variant"> (val.)</span>',
        "parles", "parla", "parlem", "parleu", "parlen",
    ])}
    {_panel("Condicional", ["parlaria", "parlaries", "parlaria", "parlaríem", "parlaríeu", "parlarien"])}
    {_panel("Imperfet", ["parlava", "parlaves", "parlava", "parlàvem / parlávem", "parlàveu", "parlaven"])}
    {_panel("Passat perifràstic", ["vaig parlar", "vas (vares) parlar", "va parlar", "vam parlar", "vau parlar", "van parlar"])}
  </div></div>
  <div id="subjuntiu" class="result-conjugador">
    {_panel("Present", ["parli", "parlis", "parli", "parlem", "parleu", "parlin"])}
  </div>
  <div id="imperatiu" class="result-conjugador">
    {_panel("Present", ["", "parla", "parli", "parlem", "parleu", "parlin"])}
  </div>
  <div id="nopersonals" class="result-conjugador">
    <div class="panel panel-primary"><div class="panel-heading">Formes no personals</div><table>
      <tr><th>Infinitiu</th><td>parlar</td></tr>
      <tr><th>Infinitiu compost</th><td>haver parlat</td></tr>
      <tr><th>Gerundi</th><td>parlant</td></tr>
      <tr><th>Participi</th><td>parlat, parlada, parlats, parlades</td></tr>
    </table></div>
  </div>
</div>
""".encode()


def test_extracts_variants_and_catalan_slots():
    forms = softcatala.parse_site(PAGE, "parlar")
    assert forms[("indicatiu", "present", "jo")] == {"jo parlo", "jo parle"}
    assert forms[("indicatiu", "present", "ella")] == {"ella parla"}
    assert forms[("indicatiu", "passat-perifràstic", "tu")] == {"tu vas parlar", "tu vares parlar"}
    assert forms[("indicatiu", "imperfet", "nosaltres")] == {"nosaltres parlàvem", "nosaltres parlávem"}
    assert forms[("condicional", "present", "jo")] == {"jo parlaria"}
    assert forms[("imperatiu", "imperatiu-present", "tu")] == {"parla"}
    assert forms[("imperatiu", "imperatiu-present", "ella")] == {"parli"}
    assert ("imperatiu", "imperatiu-present", "jo") not in forms
    assert forms[("infinitiu", "infinitiu-present", "")] == {"parlar"}
    assert forms[("participi", "participi", "")] == {"parlat", "parlada", "parlats", "parlades"}


def test_rejects_missing_mismatched_and_malformed_paradigms():
    with pytest.raises(ValueError, match="No Softcatalà conjugation"):
        softcatala.parse_site(b"<html>not found</html>", "adir-se")
    with pytest.raises(ValueError, match="does not match"):
        softcatala.parse_site(PAGE, "adir-se")
    with pytest.raises(ValueError, match="person rows"):
        softcatala.parse_site(PAGE.replace(b"<tr><td>parles</td></tr>", b"", 1), "parlar")


def test_extract_requests_quoted_url(monkeypatch: pytest.MonkeyPatch):
    def fake_urlopen(*_args: object, **_kwargs: object) -> BytesIO:
        return BytesIO(PAGE)

    monkeypatch.setattr(softcatala, "urlopen", fake_urlopen)
    assert softcatala.extract("parlar")[("gerundi", "gerundi", "")] == {"parlant"}
    assert softcatala.get_url("córrer") == "https://www.softcatala.org/conjugador-de-verbs/verb/c%C3%B3rrer/"


def test_reflexive_lookup_uses_base_url_and_preserves_site_forms(monkeypatch: pytest.MonkeyPatch):
    page = PAGE.replace(b"<h3>parlar</h3>", b"<h3>adir-se</h3>")
    page = page.replace(
        b'parlo<span class="variant"> (cent.)</span>, parle<span class="variant"> (val.)</span>',
        b"adic",
    )

    def fake_urlopen(request: Request, **_kwargs: object) -> BytesIO:
        assert request.full_url == "https://www.softcatala.org/conjugador-de-verbs/verb/adir/"
        return BytesIO(page)

    monkeypatch.setattr(softcatala, "urlopen", fake_urlopen)
    forms = softcatala.parse_site(page, "adir-se")
    assert forms[("indicatiu", "present", "jo")] == {"jo adic"}
    assert softcatala.extract("adir-se") == forms
    assert softcatala.get_url("adir-se") == "https://www.softcatala.org/conjugador-de-verbs/verb/adir/"
