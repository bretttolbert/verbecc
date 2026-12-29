"""Extract Romanian verb paradigms from dexonline.ro."""

import re
from collections import defaultdict
from typing import cast
from urllib.parse import quote
from urllib.request import Request, urlopen

from lxml import etree, html

from verbecc.core.defs.types.data.xml_types import XmlElement
from verbecc.core.utils.xml_utils import xml_element_xpath

from .conjugare_ro import Forms, element_text, normalize


_FORM_CELLS = './td[contains(concat(" ", normalize-space(@class), " "), " form ")]'
_PERSON_CELLS = './td[contains(concat(" ", normalize-space(@class), " "), " person ")]'
_TENSES = (
    ("indicativ", "prezent"),
    ("conjunctiv", "prezent"),
    ("indicativ", "imperfect"),
    ("indicativ", "perfect-simplu"),
    ("indicativ", "mai-mult-ca-perfect"),
)
_PRONOUNS = {"eu", "tu", "el", "ea", "noi", "voi", "ei", "ele"}


def _forms(cell: XmlElement) -> list[str]:
    items = xml_element_xpath(cell, ".//li")
    if not items:
        if element_text(cell).strip() in {"-", "—"}:
            return []
        raise ValueError("A dexonline form cell has no form list")
    return [
        text
        for item in items
        if not {"elision", "notRecommended"} & set(item.get("class", "").split())
        and (text := " ".join(element_text(item).split())) not in {"", "-", "—"}
    ]


def parse_site(page: bytes, infinitive: str) -> Forms:
    document = cast(XmlElement | None, etree.HTML(page, parser=html.HTMLParser(encoding="utf-8")))
    if document is None:
        raise etree.ParserError("Document is empty")
    tables = xml_element_xpath(
        document, '//table[contains(concat(" ", normalize-space(@class), " "), " lexeme ")]'
    )
    matching: list[XmlElement] = []
    for table in tables:
        headers = [" ".join(element_text(cell).split()) for cell in xml_element_xpath(table, "./tr[1]/td")]
        if "infinitiv" not in headers:
            continue
        first_row = xml_element_xpath(table, "./tr[2]")
        if len(first_row) != 1:
            raise ValueError("Unexpected dexonline infinitive row")
        cells = xml_element_xpath(first_row[0], _FORM_CELLS)
        if len(cells) != 4:
            raise ValueError("Unexpected dexonline infinitive fields")
        if any(normalize(form) == normalize(infinitive) for form in _forms(cells[0])):
            matching.append(table)
    if not matching:
        raise ValueError(f"No dexonline verb paradigm matching {infinitive!r}")

    result: Forms = defaultdict(set)
    for table in matching:
        rows = xml_element_xpath(table, "./tr")
        headings = [" ".join(element_text(cell).split()) for cell in xml_element_xpath(rows[0], "./td")[1:]]
        if headings != ["infinitiv", "infinitiv lung", "participiu", "gerunziu", "imperativ pers. a II-a"]:
            raise ValueError(f"Unexpected dexonline verb headings: {headings}")
        cells = xml_element_xpath(rows[1], _FORM_CELLS)
        for cell, slot in zip(cells, (
            ("infinitiv", "afirmativ", ""), ("infinitiv", "lung", ""),
            ("participiu", "participiu", ""), ("gerunziu", "gerunziu", ""),
        )):
            result[slot].update(_forms(cell))

        imperative_cells = xml_element_xpath(rows[2], _FORM_CELLS)
        if len(imperative_cells) != 2:
            raise ValueError("Unexpected dexonline imperative fields")
        for cell, pronoun in zip(imperative_cells, ("tu", "voi")):
            result[("imperativ", "imperativ", pronoun)].update(_forms(cell))

        tense_headers = [
            " ".join(element_text(cell).split())
            for row in rows
            for cell in xml_element_xpath(row, "./td")
            if "inflection" in cell.get("class", "").split()
            and " ".join(element_text(cell).split()) in {
                "numărul", "persoana", "prezent", "conjunctiv prezent",
                "imperfect", "perfect simplu", "mai mult ca perfect",
            }
        ]
        if tense_headers != [
            "numărul", "persoana", "prezent", "conjunctiv prezent",
            "imperfect", "perfect simplu", "mai mult ca perfect",
        ]:
            raise ValueError(f"Unexpected dexonline tense headings: {tense_headers}")
        person_rows = [row for row in rows if xml_element_xpath(row, _PERSON_CELLS)]
        if len(person_rows) != 6:
            raise ValueError("Unexpected dexonline person rows")
        for row in person_rows:
            label = element_text(xml_element_xpath(row, _PERSON_CELLS)[0])
            match = re.search(r"\(([^)]+)\)", label)
            if match is None:
                raise ValueError(f"Unknown dexonline person: {label!r}")
            pronouns = [pronoun.strip() for pronoun in match.group(1).split(",")]
            if not set(pronouns) <= _PRONOUNS:
                raise ValueError(f"Unknown dexonline person: {label!r}")
            cells = xml_element_xpath(row, _FORM_CELLS)
            if len(cells) != len(_TENSES):
                raise ValueError(f"Unexpected dexonline tense fields for {label!r}")
            for cell, (mood, tense) in zip(cells, _TENSES):
                for pronoun in pronouns:
                    prefix = f"{pronoun} să" if mood == "conjunctiv" else pronoun
                    result[(mood, tense, pronoun)].update(
                        f"{prefix} {form}" for form in _forms(cell)
                    )
    return {slot: forms for slot, forms in result.items() if forms}


def get_url(infinitive: str) -> str:
    return "https://dexonline.ro/definitie/" + quote(infinitive, safe="")


def extract(infinitive: str) -> Forms:
    request = Request(get_url(infinitive), headers={"User-Agent": "verbecc-conjugation-comparison/1.0"})
    with urlopen(request, timeout=30) as response:
        return parse_site(response.read(), infinitive)
