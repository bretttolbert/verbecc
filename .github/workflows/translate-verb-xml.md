---
description: Translate missing verb meanings and propose reviewed XML updates.
on:
  workflow_dispatch:
    inputs:
      lang:
        description: "Language (random selects one supported language)"
        type: choice
        default: random
        options: [random, es, ca, fr, it, pt, ro]
      count:
        description: "Maximum number of verbs to process"
        type: number
        default: 3000
      timeout_minutes:
        description: "Translation timeout in minutes (1-300)"
        type: number
        default: 300
  schedule:
    - cron: "42 */6 * * *"
permissions:
  contents: read
  pull-requests: read
environment: copilot
engine:
  id: copilot
  agent: translate-verb-xml
timeout-minutes: 30
jobs:
  agent:
    timeout-minutes: 360
excluded-env:
  - OPENAI_API_KEY
  - GH_TOKEN
network:
  allowed:
    - defaults
    - python
tools:
  bash: ["uv:*", "git:*", "timeout:*"]
  edit:
steps:
  - name: Set up uv
    uses: astral-sh/setup-uv@d0d8abe699bfb85fec6de9f7adb5ae17292296ff # v6
    with:
      version: "0.13.7"
      enable-cache: false
pre-agent-steps:
  - name: Verify Copilot access
    env:
      COPILOT_GITHUB_TOKEN: ${{ secrets.COPILOT_GITHUB_TOKEN }}
    run: |
      set -eu
      if [ -z "$COPILOT_GITHUB_TOKEN" ]; then
        echo "::error::The Actions secret COPILOT_GITHUB_TOKEN is required."
        exit 1
      fi
      cd "$RUNNER_TEMP"
      if ! timeout 90s copilot -p 'Respond with OK.' --no-ask-user --disable-builtin-mcps > /dev/null; then
        echo "::error::Copilot authentication or inference check failed."
        exit 1
      fi
  - name: Translate and validate one language
    env:
      OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
      GH_TOKEN: ${{ github.token }}
      INPUT_LANG: ${{ inputs.lang }}
      INPUT_COUNT: ${{ inputs.count }}
      INPUT_TIMEOUT_MINUTES: ${{ inputs.timeout_minutes }}
    run: |
      set -eu
      mkdir -p /tmp/gh-aw/agent
      report=/tmp/gh-aw/agent/translation-run-summary.txt
      gh pr list --state open --limit 1000 --search '"[translations] Verb XML" in:title' --json title > /tmp/gh-aw/agent/translation-open-prs.json
      existing="$(python3 - <<'PY'
      import json
      from pathlib import Path

      pull_requests = json.loads(Path("/tmp/gh-aw/agent/translation-open-prs.json").read_text(encoding="utf-8"))
      titles = {"[translations] Verb XML"} | {
          f"[translations] Verb XML ({lang})" for lang in ("es", "ca", "fr", "it", "pt", "ro")
      }
      print(sum(pr["title"] in titles for pr in pull_requests))
      PY
      )"
      if [ "$existing" -gt 0 ]; then
        printf '%s\n' 'An earlier translation pull request is still open; skipped this run.' > "$report"
        exit 0
      fi
      if [ -z "$OPENAI_API_KEY" ]; then
        echo "::error::The Actions secret OPENAI_API_KEY is required."
        exit 1
      fi
      python3 - <<'PY'
      import os
      import secrets
      from pathlib import Path

      languages = ("es", "ca", "fr", "it", "pt", "ro")
      lang = os.environ["INPUT_LANG"] or "random"
      if lang == "random":
          lang = secrets.choice(languages)
      if lang not in languages:
          raise ValueError("Invalid language")
      count = os.environ["INPUT_COUNT"] or "3000"
      if not count.isascii() or not count.isdecimal():
          raise ValueError("Count must be a non-negative integer")
      timeout_minutes = os.environ["INPUT_TIMEOUT_MINUTES"] or "300"
      if (not timeout_minutes.isascii() or not timeout_minutes.isdecimal()
              or not 1 <= int(timeout_minutes) <= 300):
          raise ValueError("Timeout must be a whole number of minutes from 1 to 300")
      Path("/tmp/gh-aw/agent/translation-parameters.txt").write_text(
          f"{lang} {count} {timeout_minutes}\n", encoding="utf-8"
      )
      PY
      read -r lang count timeout_minutes < /tmp/gh-aw/agent/translation-parameters.txt
      git switch -c "translate-verbs-${GITHUB_RUN_ID}"
      path="src/verbecc/data/xml/verbs/verbs-${lang}.xml"
      if timeout --signal=TERM --kill-after=30s "${timeout_minutes}m" \
        uv run --locked --extra dev python dev/scripts/xml/verb_xml_auto_translate/verb_xml_auto_translate.py --lang "$lang" --count "$count" --sleep 2; then
        status=0
      else
        status=$?
      fi
      printf '%s: count limit %s, timeout %s minutes, translator exit status %s\n' "$lang" "$count" "$timeout_minutes" "$status" > "$report"
      if ! git diff --quiet -- "$path"; then
        git diff --check -- "$path"
        uv run --locked --extra dev pytest "tests/core/parsers/test_verbs_parser.py::test_verb_dtd_allows_optional_translation[${lang}]"
        git -c user.name='github-actions[bot]' -c user.email='41898282+github-actions[bot]@users.noreply.github.com' \
          commit --only -m "Translate ${lang} verb meanings" \
          -m 'Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>' -- "$path"
      elif [ "$status" -ne 0 ]; then
        echo "::error::Translation failed before any changes were saved."
        exit "$status"
      fi
safe-outputs:
  create-pull-request:
    draft: true
    fallback-as-issue: false
    title-prefix: "[translations] "
    allowed-files:
      - src/verbecc/data/xml/verbs/verbs-*.xml
---

# Translate verb XML

The trusted preparation step has already run the translator for one language,
validated the XML, and committed any changes. Exit status 124 means the run
timed out; status 137 may mean it required forcible termination. Either means
the run is incomplete.
Read `/tmp/gh-aw/agent/translation-run-summary.txt` for the results. Do not
rerun the translator: its credential is available only to the preparation step.

Review the translation commit against its parent, verifying that it contains
only intended translation additions. If any change is unexpected or invalid,
report it as incomplete and do not publish a pull request.

If there is a verified commit, use create-pull-request to publish it in one
draft pull request titled `Verb XML (<lang>)`, replacing `<lang>` with the
language code from the run summary (the configured prefix is added
automatically). Include the language, count limit, timeout, any
failures or timeouts, and
validation performed. If there are no commits, report the outcomes with noop.
Never push directly or include credentials in output.
