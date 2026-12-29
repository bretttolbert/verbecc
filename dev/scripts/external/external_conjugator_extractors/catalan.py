"""Helpers shared by Catalan conjugation extractors."""

import re
from collections.abc import Iterable

from .conjugare_ro import Forms


PERSONS = (
    ("jo",),
    ("tu",),
    ("ell", "ella"),
    ("nosaltres",),
    ("vosaltres",),
    ("ells", "elles"),
)

NONPERSONAL = {
    "infinitiu": ("infinitiu", "infinitiu-present"),
    "infinitiu compost": ("infinitiu", "infinitiu-compost"),
    "gerundi": ("gerundi", "gerundi"),
    "gerundi compost": ("gerundi", "gerundi-compost"),
    "participi": ("participi", "participi"),
}

TENSES = {
    "present": "present",
    "imperfet": "imperfet",
    "passat simple": "passat-simple",
    "passat perifràstic": "passat-perifràstic",
    "passat anterior": "pretèrit-anterior",
    "passat anterior perifràstic": "passat-anterior-perifràstic",
    "plusquamperfet": "pretèrit-pluscuamperfet",
    "perfet": "pretèrit-perfet-compuest",
    "futur": "futur",
    "futur perfet": "futur-perfet",
    "condicional perfet": "perfet",
}


def tense_slot(mood: str, heading: str) -> tuple[str, str]:
    heading = " ".join(heading.casefold().split())
    if heading == "condicional":
        return "condicional", "present"
    if heading == "condicional perfet":
        return "condicional", "perfet"
    if mood == "imperatiu" and heading == "present":
        return mood, "imperatiu-present"
    return mood, TENSES.get(heading, heading.replace(" ", "-"))


def split_forms(text: str) -> list[str]:
    """Split listed forms and expand parenthesized alternative words."""
    text = re.sub(r"\([^)]*(?:cent\.|val\.|bal\.|ort\.)[^)]*\)", "", text)
    segments = re.split(r"\s*,\s*|\s*;\s*|\s+o\s+|\s+/\s+", text)
    result: list[str] = []
    for segment in segments:
        segment = " ".join(segment.split())
        if segment in ("", "-", "–", "—"):
            continue
        match = re.search(r"(\S+)\s+\(([^()\s]+)\)", segment)
        if match:
            for alternative in match.groups():
                result.append(segment[:match.start()] + alternative + segment[match.end():])
        else:
            result.append(segment)
    return result


def add_personal(
    result: Forms, mood: str, tense: str, index: int, forms: Iterable[str]
) -> None:
    for form in forms:
        for pronoun in PERSONS[index]:
            value = form if mood == "imperatiu" else f"{pronoun} {form}"
            result.setdefault((mood, tense, pronoun), set()).add(value)
