# Scripts

These scripts are for development purposes only and are excluded from the
verbecc package and source distribution. XML tools are under
[`dev/scripts/xml`](xml).

From the repository root, install the project with its `dev` optional
dependencies:

```bash
uv sync --locked --extra dev
```

See the [developer setup](../../README.md#developer-clone-github-repo-and-install)
for details and the [developer workflows guide](../README.md) for GitHub Actions
authentication. Run the examples below from the repository root.

## Evaluate verb models

```bash
uv run --locked --extra dev python dev/scripts/ml/evaluate_verb_models.py
```

Use `--lang fr` to evaluate one language. The script trains separate,
deterministic models on a stratified half of each template's verbs; it does not
read or write model caches. It emits JSON counts for held-out accuracy,
templates with 2–8 verbs ("rare"), incompatible top-ranked predictions and
cases with no compatible prediction. Singleton templates stay in training and
are reported separately because they cannot be held out while retaining their
class. The evaluation does not measure singleton-template generalization.

## Conjugation comparison

[`compare_verbecc_conjugation_with_externals.py`](external/compare_verbecc_conjugation_with_externals.py)
compares a verb with external conjugation sources. Separate extractors handle
[conjugare.ro](external/external_conjugator_extractors/conjugare_ro.py) and
[dexonline](external/external_conjugator_extractors/dexonline.py) for Romanian,
and [Softcatalà](external/external_conjugator_extractors/softcatala.py) and
[Catalan Wiktionary](external/external_conjugator_extractors/ca_wiktionary.py)
for Catalan:

```bash
uv run --locked --extra dev python dev/scripts/external/compare_verbecc_conjugation_with_externals.py --lang ro dogori
uv run --locked --extra dev python dev/scripts/external/compare_verbecc_conjugation_with_externals.py --lang ro --source dexonline dogorî
uv run --locked --extra dev python dev/scripts/external/compare_verbecc_conjugation_with_externals.py --lang ca --source softcatala.org --source ca.wiktionary.org adir-se
```

`--lang` is required and accepts `ca`, `es`, `fr`, `it`, `pt`, or `ro`.
Repeat `--source` to compare multiple sources; without it, conjugare.ro is used.
The script does not check whether a source supports the selected language.
For a reusable Romanian two-source correction workflow, select the
[Romanian conjugation fixer](../../.github/agents/romanian-conjugation.agent.md)
agent and provide an infinitive.
The [Romanian conjugation agentic workflow](../../.github/workflows/romanian-conjugation.md)
runs daily at 07:23 UTC, selecting one entry from the Romanian verb list based
on the UTC date. It can also be started manually in Actions with an optional
`infinitive` input; leave it blank to use that day's selection. Enter the verb
without `a`, preserving its diacritics. Scheduled runs skip processing while
a previous `[romanian]` pull request remains open; manual runs can still
target a verb. Selection advances with the calendar, so skipped days are not
retried automatically.

The workflow compares both sources and opens a draft pull request only for
consensus-backed fixes. Source failures and source disagreements are not
evidence of an error. It uses the GitHub Actions `copilot` environment and
its `COPILOT_GITHUB_TOKEN` secret, a personal fine-grained PAT with the
account-level Copilot Requests read permission. The token owner needs Copilot
access. Repository permission for Actions to create pull requests is also
required. The sites must be reachable from the agent.
The workflow can incur Copilot charges; its pull requests do not trigger CI by
default, so run checks before merging.

The dexonline extractor selects the paradigm whose infinitive matches the input,
including paradigms nested under another entry. It omits forms marked
unrecommended or elided, and only reports forms provided by the site.
Softcatalà looks up reflexive infinitives without `-se` and reports the forms
shown on the site, which may omit reflexive pronouns. Wiktionary includes
listed regional and nonstandard variants.
Add `-q` (or `--quiet`) to omit matches and slots missing from all selected sources.
The summary and exit status still count all differences, including omitted slots.

For Romanian, provide the infinitive without `a`. The script requires network access. Its
table puts verbecc first and each selected source next, with one inflection per row;
additional columns identify the mood, tense, person, and whether the row
matches. The default verbecc form is shown first without a number; additional
rows for that inflection are marked `[1]`, `[2]`, and so on. Numbers remain
unchanged when `--quiet` hides a row. If verbecc has no form, external forms
are displayed in sorted order. Missing forms are shown explicitly. A `-` from
conjugare.ro denotes an unavailable form, not a conjugation. Romanian cedilla and comma-below
spellings are treated as equivalent. Exit status is 0 if all slots match, 1 if
any differ, and 2 for lookup or parsing errors.

## XML modifier

[`xml_modifier.py`](xml/xml_modifier.py) provides functions for batch editing
conjugation XML, including removing moods, tenses, or selected elements.
It has no command-line entry point; import its functions and supply input and
output paths. For example, to preview removal of the second `<p>` element from
Spanish infinitive and gerund templates:

```bash
uv run --locked --extra dev python - <<'PY'
from pathlib import Path
from dev.scripts.xml.xml_modifier import do_spanish_mods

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
helpers are in [`dev/tests/scripts/xml/test_xml_modifier.py`](../tests/scripts/xml/test_xml_modifier.py).

## Translate verb XML

[`verb_xml_auto_translate.py`](xml/verb_xml_auto_translate/verb_xml_auto_translate.py) fills missing
English translations using the OpenAI API. Set `OPENAI_API_KEY` (or
`LLM_API_KEY`), then run, for example:

```bash
uv run --locked --extra dev python dev/scripts/xml/verb_xml_auto_translate/verb_xml_auto_translate.py --lang fr --count 5 --sleep 5 --dry-run
```

The [Translate verb XML agent](../../.github/agents/translate-verb-xml.agent.md)
runs the translator for a chosen language and count, commits verified changes,
and opens a draft pull request. The count limit defaults to 100.

The [translation agentic workflow](../../.github/workflows/translate-verb-xml.md)
runs weekly on Monday at 06:37 UTC and can also be started from the Actions
tab with optional `lang`, `count`, and `timeout_minutes` inputs. When no
language is specified, it chooses one of the six languages at random. The
count limit defaults to 100; the translation timeout defaults to 10 minutes
and accepts whole minutes from 1 to 300. The preparation step validates and
commits saved progress, including after a translation timeout. The agent
reviews the commit and proposes it in a draft pull request. A timeout or
nonzero script exit leaves the run incomplete. A job-level timeout, cancellation,
or validation failure can prevent the saved progress from being committed.
The workflow skips translation
while its earlier draft pull request is open; merge or close it before the
next run. Runs can incur OpenAI API and Copilot charges.

The workflow uses the GitHub Actions `copilot` environment. Configure its
environment secrets `OPENAI_API_KEY` and `COPILOT_GITHUB_TOKEN`; an Agents
secret alone is not available to GitHub Actions. The latter must be a
fine-grained personal access token with account-level Copilot Requests read
permission, and its owner needs Copilot access. The environment secret takes
precedence over a repository secret with the same name, so updating only the
repository secret does not change the token used by this workflow. Environment
protection rules and deployment branch restrictions also apply. Before translating,
the workflow makes a small Copilot inference request to check that token; this
may incur a charge. An OpenAI 401 or 403 stops translation immediately rather
than trying more verbs. Enable GitHub
Actions and allow it to create pull requests in the repository settings.
The OpenAI key is passed to the trusted preparation step, not the agent
sandbox. That step executes repository code and installs locked dependencies
outside the agent firewall, so changes to it and its dependencies require review.
The workflow's PRs do not trigger CI by default; run checks separately before
merging. See the [gh-aw authentication documentation](https://github.github.com/gh-aw/reference/auth/).

Omit `--lang` to process all supported languages, and omit `--count` for no
limit. Failed verbs count toward `--count`. `--dry-run` still makes paid API
requests but does not modify files.
The script logs request progress and the original and proposed `<v>` XML for
each translation, including during a dry run. It removes the infinitive marker
`to` at the start of generated translations and after semicolons; existing
translations are not changed.
The default model is `gpt-6-luna`; select another with `--model` or
`LLM_MODEL`. The script sends `temperature=0.2` for known supporting GPT-4.1,
GPT-4o (excluding search), legacy GPT, and `gpt-5-chat-latest` models. Known
GPT-5.1, GPT-5.2, GPT-5.4, GPT-5.6, GPT-6, and GPT-6.1 models receive it only
with `--reasoning-effort none`, which also sends `reasoning_effort=none` to the
Chat Completions API. With no reasoning option, the API default is retained;
unknown model names omit temperature. Specify `--reasoning-effort` only when
the chosen model supports that effort.
Use `--max-attempts`, `--retry-delay`, and `--max-retry-delay`
to configure exponential retries for transient errors. The minimum `--sleep`
interval applies between requests, including retries. Numeric `Retry-After`
headers may extend the retry delay beyond its cap.

Existing translations and unrelated XML formatting are preserved. Each
successful translation is saved immediately, without a backup, so a stopped
run can be resumed. Errors are logged and the affected verb or unreadable file
is skipped; remaining verbs and languages continue. HTTP 400 errors include
the API's reason message when available. The exit status is 1 if anything was
skipped due to an error. Model-generated translations should be reviewed before
committing.
