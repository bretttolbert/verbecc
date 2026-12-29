"""Compare verbecc's Romanian conjugations with external sources."""

import argparse
import sys
from collections import defaultdict
from itertools import zip_longest
from typing import cast
from urllib.error import URLError

from lxml import etree

from verbecc import CompleteConjugator
from verbecc.core.defs.types.conjugation.moods_conjugation_data import MoodsConjugationData
from verbecc.core.defs.types.lang_code import LangCodeISO639_1

if __package__:
    from .external_conjugator_extractors import conjugare_ro, dexonline
else:
    from external_conjugator_extractors import conjugare_ro, dexonline

Forms = conjugare_ro.Forms
Slot = conjugare_ro.Slot


def project_forms(moods: MoodsConjugationData) -> Forms:
    result: Forms = defaultdict(set)
    for mood, tenses in moods.items():
        for tense, entries in tenses.items():
            for entry in entries:
                forms = entry.get("c")
                if not isinstance(forms, list) or not all(isinstance(form, str) for form in cast(list[object], forms)):
                    raise ValueError(f"Invalid project conjugation for {mood}/{tense}")
                pronoun = entry.get("pr")
                person = str(pronoun) if pronoun is not None else ""
                if str(mood) == "imperativ":
                    number = entry.get("n")
                    if number is not None:
                        person = {"s": "tu", "p": "voi"}.get(str(number), str(number))
                for form in forms:
                    result[(str(mood), str(tense), person)].add(form)
    return dict(result)


def align_forms(columns: list[set[str]]) -> list[tuple[str | None, ...]]:
    grouped: list[dict[str, list[str]]] = []
    for forms in columns:
        groups: dict[str, list[str]] = defaultdict(list)
        for form in sorted(forms):
            groups[conjugare_ro.normalize(form)].append(form)
        grouped.append(groups)

    rows: list[list[str | None]] = []
    keys = {key for groups in grouped for key in groups}
    for key in sorted(keys):
        if sum(key in groups for groups in grouped) < 2:
            continue
        matching = [groups.pop(key, []) for groups in grouped]
        for i in range(max(len(values) for values in matching)):
            rows.append([values[min(i, len(values) - 1)] if values else None for values in matching])

    remaining = [sorted(form for values in groups.values() for form in values) for groups in grouped]
    for column, forms in enumerate(remaining):
        for row in rows:
            if row[column] is None and forms:
                row[column] = forms.pop(0)
    return [*(tuple(row) for row in rows), *zip_longest(*remaining)]


def compare(project: Forms, externals: dict[str, Forms], quiet: bool = False) -> int:
    if not externals:
        raise ValueError("At least one external source is required")
    slots: set[Slot] = set(project)
    for forms in externals.values():
        slots.update(forms)
    headers = ["verbecc", *externals, "mood / tense / person", "result"]
    table: list[list[str]] = []
    differences = 0
    for slot in sorted(slots):
        columns = [project.get(slot, set()), *(forms.get(slot, set()) for forms in externals.values())]
        normalized = [{conjugare_ro.normalize(value) for value in values} for values in columns]
        match = all(values == normalized[0] for values in normalized[1:])
        if not match:
            differences += 1
        if quiet and (match or not any(columns[1:])):
            continue
        for row in align_forms(columns):
            row_match = all(value is not None for value in row) and len(
                {conjugare_ro.normalize(value) for value in row if value is not None}
            ) == 1
            if quiet and row_match:
                continue
            table.append([
                *(value if value is not None else "(missing)" for value in row),
                " / ".join(part for part in slot if part),
                "MATCH" if row_match else "DIFFERENT",
            ])

    widths = [max(len(row[i]) for row in [headers, *table]) for i in range(len(headers))]
    print(" | ".join(value.ljust(widths[i]) for i, value in enumerate(headers)))
    print("-+-".join("-" * width for width in widths))
    for row in table:
        print(" | ".join(value.ljust(widths[i]) for i, value in enumerate(row)))
    print(f"\nCompared {len(slots)} slots; {differences} differ.")
    return 1 if differences else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("infinitive", help="Romanian infinitive without 'a'")
    parser.add_argument(
        "--source", action="append", choices=("conjugare.ro", "dexonline"),
        help="external source to compare; repeat for both (default: conjugare.ro)",
    )
    parser.add_argument("-q", "--quiet", action="store_true", help="show differences only where an external source has a form")
    args = parser.parse_args(argv)
    infinitive = args.infinitive.strip()
    if not infinitive or len(infinitive.split()) != 1:
        parser.error("provide a single infinitive without 'a'")

    sources = {"conjugare.ro": conjugare_ro, "dexonline": dexonline}
    selected = dict.fromkeys(args.source or ["conjugare.ro"])
    try:
        externals = {name: sources[name].extract(infinitive) for name in selected}
        conjugation = CompleteConjugator(LangCodeISO639_1.ro).conjugate(infinitive)
        project = project_forms(conjugation.get_moods().get_data())
    except (URLError, TimeoutError, ValueError, etree.ParserError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    print(f"Comparing {infinitive}: {', '.join(sources[name].get_url(infinitive) for name in selected)}")
    return compare(project, externals, quiet=args.quiet)


if __name__ == "__main__":
    sys.exit(main())
