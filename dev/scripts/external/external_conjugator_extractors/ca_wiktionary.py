"""Extract Catalan conjugations from ca.wiktionary.org."""

from typing import cast
from urllib.parse import quote
from urllib.request import Request, urlopen

from lxml import etree, html

from verbecc.core.defs.types.data.xml_types import XmlElement
from verbecc.core.utils.xml_utils import xml_element_xpath

from .catalan import NONPERSONAL, add_personal, split_forms, tense_slot
from .conjugare_ro import Forms, element_text, normalize


def _text(element: XmlElement) -> str:
    return " ".join(element_text(element).split())


def parse_site(page: bytes, infinitive: str) -> Forms:
    document = cast(XmlElement | None, etree.HTML(page, parser=html.HTMLParser(encoding="utf-8")))
    if document is None:
        raise etree.ParserError("Document is empty")
    sections = xml_element_xpath(
        document, '//section[h2[@id="Català"] or div/h2[@id="Català"]]'
    )
    if not sections:
        raise ValueError(f"No Catalan Wiktionary section for {infinitive!r}")

    tables: list[XmlElement] = []
    for section in sections:
        tables.extend(xml_element_xpath(
            section, './/table[contains(concat(" ", normalize-space(@class), " "), " conjugacions ")]'
        ))
    if not tables:
        raise ValueError(f"No Catalan Wiktionary conjugation for {infinitive!r}")

    result: Forms = {}
    for table in tables:
        mood = ""
        slot: tuple[str, str] | None = None
        remaining = 0
        compound = False
        anterior_or_periphrastic = False
        suffixes: list[str] = []
        for row in xml_element_xpath(table, "./tr | ./tbody/tr"):
            headers = xml_element_xpath(row, "./th")
            cells = [
                cell for cell in xml_element_xpath(row, "./td")
                if "conj-notes" not in cell.get("class", "").split()
            ]
            if headers:
                header = headers[0]
                text_nodes = cast(list[str], header.xpath(".//text()"))
                label = " ".join(" ".join(text_nodes).casefold().split())
                classes = header.get("class", "").split()
                if label in {"indicatiu", "subjuntiu", "imperatiu"} and any(
                    item.startswith("conj-header") for item in classes
                ):
                    mood = label
                    compound = any(
                        _text(item).casefold() == "verb" for item in headers[1:]
                    )
                    slot = None
                    remaining = 0
                    continue
                if "conj-tensNotPers" in classes and label in NONPERSONAL:
                    slot = NONPERSONAL[label]
                elif any(item.startswith("conj-tens") for item in classes) and mood:
                    anterior_or_periphrastic = label == "passat anterior o perifràstic"
                    slot = tense_slot(
                        mood, "passat anterior" if anterior_or_periphrastic else label
                    )
                else:
                    slot = None
                    remaining = 0
                    continue
                try:
                    remaining = int(header.get("rowspan", "1"))
                except ValueError as exc:
                    raise ValueError(f"Invalid Catalan Wiktionary rowspan: {label}") from exc
                if remaining < 1:
                    raise ValueError(f"Invalid Catalan Wiktionary rowspan: {label}")
                suffixes = []
            if slot is None or remaining <= 0:
                continue
            remaining -= 1
            slot_mood, tense = slot
            if slot_mood in {"infinitiu", "gerundi", "participi"}:
                if not cells:
                    raise ValueError(f"Missing Catalan Wiktionary form for {slot_mood}")
                result.setdefault((slot_mood, tense, ""), set()).update(
                    split_forms(_text(cells[0]))
                )
                if len(cells) > 1 and slot_mood in {"infinitiu", "gerundi"}:
                    compound_tense = "infinitiu-compost" if slot_mood == "infinitiu" else "gerundi-compost"
                    result.setdefault((slot_mood, compound_tense, ""), set()).update(
                        split_forms(_text(cells[1]))
                    )
                continue
            if len(cells) < 6:
                raise ValueError(f"Unexpected Catalan Wiktionary person row for {slot_mood}/{tense}")
            if compound and len(cells) > 6:
                suffix = _text(cells[6])
                if not suffix.startswith("..."):
                    raise ValueError(f"Unexpected Catalan Wiktionary compound suffix: {suffix}")
                suffixes = split_forms(suffix[3:])
            if compound and not suffixes:
                raise ValueError(f"Missing Catalan Wiktionary compound suffix for {slot_mood}/{tense}")
            for index, cell in enumerate(cells[:6]):
                forms = split_forms(_text(cell))
                if compound:
                    for form in forms:
                        form_tense = (
                            "passat-anterior-perifràstic"
                            if anterior_or_periphrastic and "haver" in form.split()
                            else tense
                        )
                        add_personal(
                            result, slot_mood, form_tense, index,
                            (f"{form} {suffix}" for suffix in suffixes),
                        )
                else:
                    add_personal(result, slot_mood, tense, index, forms)

    infinitives = result.get(("infinitiu", "infinitiu-present", ""), set())
    if not any(normalize(form) == normalize(infinitive) for form in infinitives):
        raise ValueError(f"No Catalan Wiktionary infinitive matching {infinitive!r}")
    return {slot: forms for slot, forms in result.items() if forms}


def get_url(infinitive: str) -> str:
    return "https://ca.wiktionary.org/wiki/" + quote(infinitive.replace(" ", "_"), safe="")


def extract(infinitive: str) -> Forms:
    request = Request(get_url(infinitive), headers={"User-Agent": "verbecc-conjugation-comparison/1.0"})
    with urlopen(request, timeout=30) as response:
        return parse_site(response.read(), infinitive)
