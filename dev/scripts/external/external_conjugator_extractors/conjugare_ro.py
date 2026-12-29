"""Extract Romanian conjugations from conjugare.ro."""

import unicodedata
from collections import defaultdict
from typing import cast
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from lxml import etree, html

from verbecc.core.defs.types.data.xml_types import XmlElement
from verbecc.core.utils.xml_utils import xml_element_xpath


Slot = tuple[str, str, str]
Forms = dict[Slot, set[str]]
HEADINGS = {
    "Infinitiv": ("infinitiv", "afirmativ"),
    "Infinitiv Lung": ("infinitiv", "lung"),
    "Participiu": ("participiu", "participiu"),
    "Gerunziu": ("gerunziu", "gerunziu"),
    "Prezent": ("indicativ", "prezent"),
    "Imperfect": ("indicativ", "imperfect"),
    "Perfect Simplu": ("indicativ", "perfect-simplu"),
    "Mai Mult Ca Perfectul": ("indicativ", "mai-mult-ca-perfect"),
    "Perfectul Compus": ("indicativ", "perfect-compus"),
    "Viitor": ("indicativ", "viitor-1"),
    "Viitor Anterior": ("indicativ", "viitor-2"),
    "Conjunctiv Prezent": ("conjunctiv", "prezent"),
    "Conjunctiv Perfect": ("conjunctiv", "perfect"),
    "Condițional Prezent": ("condițional", "prezent"),
    "Condițional Perfect": ("condițional", "perfect"),
}
PRONOUNS = {"eu", "tu", "el", "ea", "noi", "voi", "ei", "ele"}


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    text = text.translate(str.maketrans("şŞţŢ", "șȘțȚ"))
    return " ".join(text.split()).casefold()


def element_text(element: XmlElement) -> str:
    return etree.tostring(element, encoding="unicode", method="text", with_tail=False)


def parse_site(page: bytes, infinitive: str) -> Forms:
    document = cast(XmlElement | None, etree.HTML(page, parser=html.HTMLParser(encoding="utf-8")))
    if document is None:
        raise etree.ParserError("Document is empty")
    boxes = xml_element_xpath(
        document,
        '//div[contains(concat(" ", normalize-space(@class), " "), " box_conj ")]'
    )
    variants: list[tuple[str, list[XmlElement]]] = []
    for box in boxes:
        headings = xml_element_xpath(box, "./b")
        if not headings:
            raise ValueError("A conjugare.ro conjugation section has no heading")
        heading = element_text(headings[0]).strip()
        if heading == "Infinitiv":
            rows = xml_element_xpath(box, './div[contains(concat(" ", normalize-space(@class), " "), " cont_conj ")]')
            if len(rows) != 1:
                raise ValueError("Unexpected infinitive section on conjugare.ro")
            variants.append((element_text(rows[0]).strip(), []))
        if not variants:
            raise ValueError("Conjugare.ro returned sections before the infinitive")
        variants[-1][1].append(box)

    matching = [sections for verb, sections in variants if normalize(verb) == normalize(infinitive)]
    if len(matching) != 1:
        found = ", ".join(verb for verb, _ in variants) or "none"
        raise ValueError(f"No unique conjugare.ro infinitive matching {infinitive!r}; found: {found}")

    result: Forms = defaultdict(set)
    for box in matching[0]:
        heading = element_text(xml_element_xpath(box, "./b")[0]).strip()
        if heading != "Imperativ persoana a doua" and heading not in HEADINGS:
            raise ValueError(f"Unknown conjugare.ro section: {heading}")
        rows = xml_element_xpath(box, './div[contains(concat(" ", normalize-space(@class), " "), " cont_conj ")]')
        if not rows:
            raise ValueError(f"Empty conjugare.ro section: {heading}")
        for row in rows:
            labels = xml_element_xpath(row, "./i")
            label = element_text(labels[0]).strip() if labels else ""
            text = " ".join(element_text(row).split())
            if not text or (label and text == label):
                raise ValueError(f"Empty conjugare.ro form in section: {heading}")
            if not labels and text == "-":
                continue
            if heading == "Imperativ persoana a doua":
                imperative = {
                    "singular": ("imperativ", "tu"),
                    "plural": ("imperativ", "voi"),
                    "singular negativ": ("negativ", "tu"),
                    "plural negativ": ("negativ", "voi"),
                }
                if label not in imperative:
                    raise ValueError(f"Unknown imperative label: {label!r}")
                tense, pronoun = imperative[label]
                result[("imperativ", tense, pronoun)].add(text[len(label):].strip())
            else:
                mood, tense = HEADINGS[heading]
                if not label:
                    result[(mood, tense, "")].add(text)
                    continue
                label_parts = label.split(maxsplit=1)
                pronouns = label_parts[0].split("/")
                if not set(pronouns) <= PRONOUNS:
                    raise ValueError(f"Unknown conjugare.ro person: {label!r}")
                suffix = text[len(label):].strip()
                auxiliary = label_parts[1].replace("(", "").replace(")", "") if len(label_parts) > 1 else ""
                for pronoun in pronouns:
                    result[(mood, tense, pronoun)].add(" ".join(part for part in (pronoun, auxiliary, suffix) if part))
    return dict(result)


def get_url(infinitive: str) -> str:
    return "https://www.conjugare.ro/romana.php?" + urlencode({"conjugare": infinitive})


def extract(infinitive: str) -> Forms:
    request = Request(get_url(infinitive), headers={"User-Agent": "verbecc-conjugation-comparison/1.0"})
    with urlopen(request, timeout=30) as response:
        return parse_site(response.read(), infinitive)
