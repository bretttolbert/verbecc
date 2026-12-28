# Scripts

These scripts are for development purposes only and are excluded from the
verbecc package and source distribution.

From the repository root, install the project with its `dev` optional
dependencies:

```bash
uv sync --locked --extra dev
```

See the [developer setup](../../README.md#developer-clone-github-repo-and-install)
for details. Run the examples below from the repository root.

## Romanian conjugation comparison

[`test_conjugare_ro.py`](test_conjugare_ro.py) compares a Romanian infinitive
with its matching variant on conjugare.ro:

```bash
uv run --locked --extra dev python dev/scripts/test_conjugare_ro.py dogori
```

Add `-q` (or `--quiet`) to omit matches and slots missing from conjugare.ro.
The summary and exit status still count all differences, including omitted slots.

Provide the infinitive without `a`. The script requires network access and reports
forms and missing slots on either side. A `-` from conjugare.ro denotes an
unavailable form, not a conjugation. Romanian cedilla and comma-below spellings
are treated as equivalent. Exit status is 0 if all slots match, 1 if any differ,
and 2 for lookup or parsing errors.

## XML modifier

[`xml_modifier.py`](xml_modifier.py) provides functions for batch editing
conjugation XML, including removing moods, tenses, or selected elements.
It has no command-line entry point; import its functions and supply input and
output paths. For example, to preview removal of the second `<p>` element from
Spanish infinitive and gerund templates:

```bash
uv run --locked --extra dev python - <<'PY'
from pathlib import Path
from dev.scripts.xml_modifier import do_spanish_mods

do_spanish_mods(
    Path("src/verbecc/data/xml/conjugations/conjugations-es.xml"),
    Path("conjugations-es.preview.xml"),
    dry_run=True,
)
PY
```

The Spanish and Portuguese helpers default to `dry_run=True`; use
`dry_run=False` to apply the removals. **Even a dry run writes the output
file**, so choose a separate output path. Development examples for these
helpers are in [`tests/scripts/test_xml_modifier.py`](../../tests/scripts/test_xml_modifier.py).
