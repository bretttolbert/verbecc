"""Extract Catalan conjugations from Softcatalà."""

from typing import cast
from urllib.parse import quote
from urllib.request import Request, urlopen

from lxml import etree, html

from verbecc.core.defs.types.data.xml_types import XmlElement
from verbecc.core.utils.xml_utils import xml_element_xpath

from .catalan import NONPERSONAL, add_personal, split_forms, tense_slot
from .conjugare_ro import Forms, element_text, normalize


def _lookup_infinitive(infinitive: str) -> str:
    return infinitive[:-3] if infinitive.casefold().endswith("-se") else infinitive


def _forms(cell: XmlElement) -> list[str]:
    text = cast(
        list[str],
        cell.xpath(
            './/text()[not(ancestor::span[contains(concat(" ", normalize-space(@class), " "), " variant ")])]'
        ),
    )
    return split_forms("".join(text))


def parse_site(page: bytes, infinitive: str) -> Forms:
    document = cast(XmlElement | None, etree.HTML(page, parser=html.HTMLParser(encoding="utf-8")))
    if document is None:
        raise etree.ParserError("Document is empty")
    containers = xml_element_xpath(document, '//*[@id="conjugador-verb-caixa"]')
    if len(containers) != 1:
        raise ValueError(f"No Softcatalà conjugation for {infinitive!r}")
    container = containers[0]
    headings = xml_element_xpath(container, "./h3")
    if len(headings) != 1 or normalize(
        _lookup_infinitive(element_text(headings[0]).strip())
    ) != normalize(_lookup_infinitive(infinitive)):
        raise ValueError(f"Softcatalà infinitive does not match {infinitive!r}")

    result: Forms = {}
    seen_sections: set[str] = set()
    for section in xml_element_xpath(
        container, './div[contains(concat(" ", normalize-space(@class), " "), " result-conjugador ")]'
    ):
        section_id = section.get("id", "")
        if section_id not in {"indicatiu", "subjuntiu", "imperatiu", "nopersonals"}:
            continue
        seen_sections.add(section_id)
        panels = xml_element_xpath(
            section, './/div[contains(concat(" ", normalize-space(@class), " "), " panel-primary ")]'
        )
        if not panels:
            raise ValueError(f"Empty Softcatalà section: {section_id}")
        for panel in panels:
            titles = xml_element_xpath(
                panel, './div[contains(concat(" ", normalize-space(@class), " "), " panel-heading ")]'
            )
            tables = xml_element_xpath(panel, "./table")
            if len(titles) != 1 or len(tables) != 1:
                raise ValueError(f"Unexpected Softcatalà panel in {section_id}")
            heading = element_text(titles[0]).strip()
            rows = xml_element_xpath(tables[0], "./tr | ./tbody/tr")
            if section_id == "nopersonals":
                for row in rows:
                    labels = xml_element_xpath(row, "./th")
                    cells = xml_element_xpath(row, "./td")
                    if len(labels) != 1 or len(cells) != 1:
                        raise ValueError("Unexpected Softcatalà non-personal form")
                    label = " ".join(element_text(labels[0]).casefold().split())
                    if label not in NONPERSONAL:
                        raise ValueError(f"Unknown Softcatalà non-personal form: {label}")
                    mood, tense = NONPERSONAL[label]
                    result.setdefault((mood, tense, ""), set()).update(_forms(cells[0]))
            else:
                if len(rows) != 6:
                    raise ValueError(f"Unexpected Softcatalà person rows for {section_id}/{heading}")
                mood, tense = tense_slot(section_id, heading)
                for index, row in enumerate(rows):
                    cells = xml_element_xpath(row, "./td")
                    if len(cells) != 1:
                        raise ValueError(f"Unexpected Softcatalà person cell for {section_id}/{heading}")
                    add_personal(result, mood, tense, index, _forms(cells[0]))
    if seen_sections != {"indicatiu", "subjuntiu", "imperatiu", "nopersonals"}:
        raise ValueError(f"Incomplete Softcatalà conjugation for {infinitive!r}")
    if not result.get(("infinitiu", "infinitiu-present", "")):
        raise ValueError(f"Missing Softcatalà infinitive for {infinitive!r}")
    return {slot: forms for slot, forms in result.items() if forms}


def get_url(infinitive: str) -> str:
    return "https://www.softcatala.org/conjugador-de-verbs/verb/" + quote(_lookup_infinitive(infinitive), safe="") + "/"


def extract(infinitive: str) -> Forms:
    request = Request(get_url(infinitive), headers={"User-Agent": "verbecc-conjugation-comparison/1.0"})
    with urlopen(request, timeout=30) as response:
        return parse_site(response.read(), infinitive)
