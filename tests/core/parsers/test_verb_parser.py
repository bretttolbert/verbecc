from unittest.mock import MagicMock, patch

import pytest
from lxml import etree

from verbecc.core.parsers.verb_parser import VerbParser
from verbecc.core.defs.types.exceptions import VerbsParserError


@patch("lxml.etree._Element")
def test_verb_invalid_xml(mock_v_elem: MagicMock):
    v = VerbParser()
    mock_v_elem.tag.return_value = "not-v"
    with pytest.raises(VerbsParserError):
        v.parse(mock_v_elem)


@pytest.mark.parametrize(
    "translation, expected",
    [("<xr><en>eat</en></xr>", "eat"), ("<xr><en/></xr>", ""), ("", "")],
)
def test_verb_nested_translation(translation: str, expected: str) -> None:
    elem = etree.fromstring(f"<v><i>manger</i><t>man:ger</t>{translation}</v>")
    assert VerbParser().parse(elem).translation_en == expected
