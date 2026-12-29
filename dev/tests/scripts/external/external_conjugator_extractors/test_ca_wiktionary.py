from io import BytesIO

import pytest

from dev.scripts.external.external_conjugator_extractors import ca_wiktionary


PAGE = """
<section><div><h2 id="Català">Català</h2></div>
  <table class="conjugacions"><tbody>
    <tr><th class="conj-tensNotPers">infinitiu</th><td>adir-se</td><td>haver-se adit</td></tr>
    <tr><th class="conj-tensNotPers" rowspan="2">gerundi</th><td>adient-se</td><td>havent-se adit</td></tr>
    <tr><td>variant-se</td><td class="conj-notes">bal</td></tr>
    <tr><th class="conj-tensNotPers">participi</th><td>adit, adita, adits, adites</td></tr>
    <tr><th class="conj-headerIndicative">indicatiu</th><th>jo</th></tr>
    <tr><th class="conj-tensIndicative" rowspan="2">present</th>
      <td>m'<a>adic</a></td><td>t'adius</td><td>s'adiu</td><td>ens adiem</td><td>us adieu</td><td>s'adiuen</td>
      <td class="conj-notes"></td></tr>
    <tr><td></td><td></td><td></td><td>ens adeim</td><td>us adeis</td><td></td><td class="conj-notes">bal</td></tr>
    <tr><th class="conj-tensIndicative">condicional</th>
      <td>m'adiria</td><td>t'adiries</td><td>s'adiria</td><td>ens adiríem</td><td>us adiríeu</td><td>s'adirien</td></tr>
    <tr><th class="conj-headerImperative">imperatiu</th><th>tu</th></tr>
    <tr><th class="conj-tensImperative">present</th>
      <td>–</td><td>adigues-te</td><td>adigui's</td><td>adiguem-nos</td><td>adigueu-vos</td><td>adiguin-se</td></tr>
  </tbody></table>
  <table class="conjugacions"><tbody>
    <tr><th class="conj-headerIndicative">indicatiu</th><th>jo</th><th>verb</th></tr>
    <tr><th class="conj-tensIndicative" rowspan="2">perfet</th>
      <td>m'he</td><td>t'has</td><td>s'ha</td><td>ens hem</td><td>us heu</td><td>s'han</td>
      <td rowspan="2">... adit</td></tr>
    <tr><td></td><td></td><td></td><td>ens havem</td><td>us haveu</td><td></td></tr>
    <tr><th class="conj-tensIndicative" rowspan="2">passat anterior<br/>o perifràstic</th>
      <td>m'haguí</td><td>t'hagueres</td><td>s'hagué</td><td>ens haguérem</td><td>us haguéreu</td><td>s'hagueren</td>
      <td rowspan="2">... adit</td></tr>
    <tr><td>em vaig haver</td><td>et vas haver</td><td>es va haver</td><td>ens vam haver</td><td>us vau haver</td><td>es van haver</td></tr>
  </tbody></table>
</section>
<section><div><h2 id="Francès">Francès</h2></div>
  <table class="conjugacions"><tr><th class="conj-tensNotPers">infinitiu</th><td>wrong</td></tr></table>
</section>
""".encode()


def test_extracts_reflexive_variants_and_compounds():
    forms = ca_wiktionary.parse_site(PAGE, "adir-se")
    assert forms[("indicatiu", "present", "jo")] == {"jo m'adic"}
    assert forms[("indicatiu", "present", "ella")] == {"ella s'adiu"}
    assert forms[("indicatiu", "present", "nosaltres")] == {"nosaltres ens adiem", "nosaltres ens adeim"}
    assert forms[("condicional", "present", "jo")] == {"jo m'adiria"}
    assert forms[("indicatiu", "pretèrit-perfet-compuest", "nosaltres")] == {
        "nosaltres ens hem adit", "nosaltres ens havem adit"
    }
    assert forms[("indicatiu", "pretèrit-anterior", "jo")] == {"jo m'haguí adit"}
    assert forms[("indicatiu", "passat-anterior-perifràstic", "jo")] == {"jo em vaig haver adit"}
    assert forms[("imperatiu", "imperatiu-present", "tu")] == {"adigues-te"}
    assert forms[("imperatiu", "imperatiu-present", "ella")] == {"adigui's"}
    assert forms[("gerundi", "gerundi", "")] == {"adient-se", "variant-se"}
    assert forms[("participi", "participi", "")] == {"adit", "adita", "adits", "adites"}
    assert "wrong" not in forms[("infinitiu", "infinitiu-present", "")]


def test_rejects_missing_mismatched_and_malformed_paradigms():
    with pytest.raises(ValueError, match="No Catalan Wiktionary section"):
        ca_wiktionary.parse_site(b"<html>not found</html>", "adir-se")
    with pytest.raises(ValueError, match="infinitive matching"):
        ca_wiktionary.parse_site(PAGE, "other")
    with pytest.raises(ValueError, match="person row"):
        ca_wiktionary.parse_site(PAGE.replace(b"<td>s'adiuen</td>", b"", 1), "adir-se")


def test_extract_requests_quoted_url(monkeypatch: pytest.MonkeyPatch):
    def fake_urlopen(*_args: object, **_kwargs: object) -> BytesIO:
        return BytesIO(PAGE)

    monkeypatch.setattr(ca_wiktionary, "urlopen", fake_urlopen)
    assert ca_wiktionary.extract("adir-se")[("infinitiu", "infinitiu-present", "")] == {"adir-se"}
    assert ca_wiktionary.get_url("córrer") == "https://ca.wiktionary.org/wiki/c%C3%B3rrer"
