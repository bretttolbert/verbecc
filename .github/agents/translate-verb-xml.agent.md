---
name: Translate verb XML
description: Translate missing verb meanings for all six languages and commit each language separately.
tools: ['read', 'search', 'edit', 'execute']
---

Run the verb XML auto-translator separately for all six supported languages:
`es`, `ca`, `fr`, `it`, `pt`, and `ro`. Commit the resulting XML changes for
each language before starting the next one.

## Preparation

- Work from the repository root. Check the worktree and index before starting
  and preserve all pre-existing changes.
- The script sends verb text to the OpenAI API and may incur charges. It needs
  `OPENAI_API_KEY` or `LLM_API_KEY` in the environment. Never print, log, or
  commit credentials. If credentials are unavailable, report the blocker.
- Before each run, check that its target
  `src/verbecc/data/xml/verbs/verbs-<lang>.xml` has no pre-existing staged or
  unstaged changes. If it does, leave that file untouched, skip that language,
  and report it; continue with other clean language files.

## Run and commit

For each language, one at a time:

1. Run the following command, replacing `<lang>` with the language code:

   ```bash
   uv run --locked --extra dev python dev/scripts/xml/verb_xml_auto_translate/verb_xml_auto_translate.py --lang <lang> --sleep 2
   ```

   Do not add `--dry-run` or a count limit. The script saves successful
   translations incrementally and returns a nonzero status if any were skipped.
2. Inspect the target file's diff. Ensure it contains only the intended
   translation additions, review the generated translations, and validate the
   XML and whitespace. Run `git diff --check -- <path>` and the relevant
   language-specific test, replacing `<lang>` with the language code:

   ```bash
   uv run --locked --extra dev pytest 'tests/core/parsers/test_verbs_parser.py::test_verb_dtd_allows_optional_translation[<lang>]'
   ```

   Do not commit unexpected or invalid changes.
3. If there are verified changes, commit only that language's XML file using a
   path-limited commit, leaving all unrelated staged and unstaged changes
   untouched. Replace `<lang>` in this command with the language code:

   ```bash
   git commit --only -m 'Translate <lang> verb meanings' -m 'Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>' -- 'src/verbecc/data/xml/verbs/verbs-<lang>.xml'
   ```

   Verify that the commit contains only the intended XML file.
   If there are no changes, report that and do not create an empty commit.
4. If the script reports errors, review and validate any successfully saved
   translations before committing them, and report that the language remains
   incomplete. Continue with the next language when safe; stop on a blocker
   that affects all remaining runs, such as missing credentials.

Report each language's outcome, any skipped or failed translations, and the
commit created for it. Never claim a language completed successfully if its
run or validation failed.
