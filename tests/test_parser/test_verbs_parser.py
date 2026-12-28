from importlib.resources import files
from io import BytesIO

from lxml import etree
import pytest

from verbecc.core.parsers.verbs_parser import VerbsParser
from verbecc.core.defs.types.lang_code import LangCodeISO639_1 as Lang


def test_verbs_parser():
    vp = VerbsParser(Lang.fr)
    verbs = vp.parse()
    assert len(verbs) >= 7000


@pytest.mark.parametrize("lang", ["ca", "es", "fr", "it", "pt", "ro"])
def test_verb_dtd_allows_optional_translation(lang: str) -> None:
    source = files("verbecc.data.xml.verbs").joinpath(f"verbs-{lang}.xml")
    tree = etree.parse(BytesIO(source.read_bytes()), etree.XMLParser(dtd_validation=True))
    dtd = tree.docinfo.internalDTD
    root = tree.getroot()
    verb = root.find("v")
    assert verb is not None
    for child in list(root):
        if child is not verb:
            root.remove(child)
    cross_reference = verb.find("xr")
    if cross_reference is not None:
        verb.remove(cross_reference)
    dtd.assertValid(tree)
    cross_reference = etree.SubElement(verb, "xr")
    etree.SubElement(cross_reference, "en").text = "translate"
    dtd.assertValid(tree)


@pytest.mark.parametrize("lang", ["ca", "es", "fr", "it", "pt", "ro"])
def test_translations_are_nonempty_and_differ_from_infinitives(lang: str) -> None:
    source = files("verbecc.data.xml.verbs").joinpath(f"verbs-{lang}.xml")
    root = etree.fromstring(source.read_bytes())
    for verb in root.findall("v"):
        assert len(verb.findall(".//en")) == len(verb.findall("xr/en"))
        translation = verb.find("xr/en")
        if translation is not None:
            assert translation.text and translation.text.strip()
            infinitive = verb.findtext("i")
            assert infinitive is not None
            assert translation.text.casefold() != infinitive.casefold()


def test_french_translations_do_not_repeat_infinitives() -> None:
    verbs = VerbsParser(Lang.fr).parse()
    assert verbs.find_verb_by_infinitive("accastiller").translation_en == ""
    assert verbs.find_verb_by_infinitive("videler").translation_en == ""
    assert verbs.find_verb_by_infinitive("abaisser").translation_en == "lower"
    assert all(
        not verb.translation_en
        or verb.translation_en.casefold() != verb.infinitive.casefold()
        for verb in verbs
    )


@pytest.mark.parametrize(
    "lang, infinitive, expected",
    [(Lang.ca, "anar", "go"), (Lang.es, "abañar", "sift")],
)
def test_nested_verb_translation(lang: Lang, infinitive: str, expected: str) -> None:
    verbs = VerbsParser(lang).parse()
    assert verbs.find_verb_by_infinitive(infinitive).translation_en == expected


def test_romanian_verb_translations() -> None:
    source = files("verbecc.data.xml.verbs").joinpath("verbs-ro.xml")
    etree.fromstring(source.read_bytes(), etree.XMLParser(dtd_validation=True))

    verbs = VerbsParser(Lang.ro).parse()
    assert verbs.find_verb_by_infinitive("merge").translation_en == "go; walk"
    assert verbs.find_verb_by_infinitive("culca").translation_en == "put to bed; lie down"
    assert verbs.find_verb_by_infinitive("abatoriza").translation_en == ""
    assert all(
        not verb.translation_en.startswith("to ") and "; to " not in verb.translation_en
        for verb in verbs
    )
