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
