import pytest

from dev.scripts.external import compare_verbecc_conjugation_with_externals as comparison
from dev.scripts.external.external_conjugator_extractors import ca_wiktionary, conjugare_ro, softcatala


def test_language_is_required(capsys: pytest.CaptureFixture[str]):
    with pytest.raises(SystemExit) as exc:
        comparison.main(["parlar"])
    assert exc.value.code == 2
    assert "--lang" in capsys.readouterr().err


def test_catalan_sources_use_selected_language(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
    def fake_extract(infinitive: str) -> comparison.Forms:
        assert infinitive == "adir-se"
        return {("indicatiu", "present", "jo"): {"jo m'adic"}}

    monkeypatch.setattr(softcatala, "extract", fake_extract)
    monkeypatch.setattr(ca_wiktionary, "extract", fake_extract)
    assert comparison.main([
        "--lang", "ca", "--source", "softcatala.org", "--source", "ca.wiktionary.org", "adir-se"
    ]) == 1
    output = capsys.readouterr().out
    assert "softcatala.org" in output and "ca.wiktionary.org" in output
    assert "jo m'adic" in output and "MATCH" in output


def test_incompatible_source_is_not_rejected(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
    def fake_extract(infinitive: str) -> comparison.Forms:
        assert infinitive == "se laver"
        return {("indicatif", "présent", "je"): {"je me lave"}}

    monkeypatch.setattr(conjugare_ro, "extract", fake_extract)
    comparison.main(["--lang", "fr", "--source", "conjugare.ro", "se laver"])
    output = capsys.readouterr().out
    assert "je me lave" in output and "MATCH" in output
