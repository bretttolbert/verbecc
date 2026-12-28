from importlib.resources import files

from lxml import etree

from verbecc.core.parsers.verbs_parser import VerbsParser
from verbecc.core.defs.types.lang_code import LangCodeISO639_1 as Lang


def test_verbs_parser():
    vp = VerbsParser(Lang.fr)
    verbs = vp.parse()
    assert len(verbs) >= 7000


def test_french_verbs_xml_matches_dtd() -> None:
    source = files("verbecc.data.xml.verbs").joinpath("verbs-fr.xml")
    etree.fromstring(source.read_bytes(), etree.XMLParser(dtd_validation=True))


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
