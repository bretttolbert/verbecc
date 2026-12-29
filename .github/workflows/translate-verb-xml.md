---
description: Translate missing verb meanings and propose reviewed XML updates.
on:
  workflow_dispatch:
  schedule:
    - cron: "37 6 * * 1"
permissions:
  contents: read
  pull-requests: read
  copilot-requests: write
engine:
  id: copilot
  agent: translate-verb-xml
timeout-minutes: 350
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
  - name: Translate and validate each language
    env:
      OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
      GH_TOKEN: ${{ github.token }}
    run: |
      set -eu
      mkdir -p /tmp/gh-aw/agent
      report=/tmp/gh-aw/agent/translation-run-summary.txt
      existing="$(gh pr list --state open --search '"[translations] Verb XML" in:title' --json title --jq '[.[] | select(.title == "[translations] Verb XML")] | length')"
      if [ "$existing" -gt 0 ]; then
        printf '%s\n' 'An earlier translation pull request is still open; skipped this run.' > "$report"
        exit 0
      fi
      if [ -z "$OPENAI_API_KEY" ]; then
        echo "::error::The Actions secret OPENAI_API_KEY is required."
        exit 1
      fi
      git switch -c "translate-verbs-${GITHUB_RUN_ID}"
      : > "$report"
      for lang in es ca fr it pt ro; do
        path="src/verbecc/data/xml/verbs/verbs-${lang}.xml"
        if timeout --signal=TERM --kill-after=30s 45m \
          uv run --locked --extra dev python dev/scripts/xml/verb_xml_auto_translate/verb_xml_auto_translate.py --lang "$lang" --sleep 2; then
          status=0
        else
          status=$?
        fi
        printf '%s: translator exit status %s\n' "$lang" "$status" >> "$report"
        if ! git diff --quiet -- "$path"; then
          git diff --check -- "$path"
          uv run --locked --extra dev pytest "tests/core/parsers/test_verbs_parser.py::test_verb_dtd_allows_optional_translation[${lang}]"
          git -c user.name='github-actions[bot]' -c user.email='41898282+github-actions[bot]@users.noreply.github.com' \
            commit --only -m "Translate ${lang} verb meanings" \
            -m 'Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>' -- "$path"
        fi
      done
safe-outputs:
  create-pull-request:
    draft: true
    fallback-as-issue: false
    title-prefix: "[translations] "
    allowed-files:
      - src/verbecc/data/xml/verbs/verbs-*.xml
---

# Translate verb XML

The trusted preparation step has already run the translator, validated XML,
and committed each changed language separately. It limits each language to
45 minutes; exit status 124 means the language timed out and is incomplete.
Read `/tmp/gh-aw/agent/translation-run-summary.txt` for the results. Do not
rerun the translator: its credential is available only to the preparation step.

Review every language commit against its parent, verifying that it contains
only intended translation additions. If any change is unexpected or invalid,
report it as incomplete and do not publish a pull request.

If there are verified commits, use create-pull-request to publish them in one
draft pull request titled `Verb XML` (the configured prefix is added
automatically). Include each language's outcome, failures or timeouts, and
validation performed. If there are no commits, report the outcomes with noop.
Never push directly or include credentials in output.
