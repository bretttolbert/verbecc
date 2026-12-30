---
name: Translate verb XML
description: Translate missing verb meanings for a specified language and count.
tools: ['read', 'search', 'edit', 'execute']
---

Run the verb XML auto-translator for the requested language (`es`, `ca`, `fr`,
`it`, `pt`, or `ro`) and count limit. Default to a randomly selected language
and a count limit of 100 when omitted. Commit the resulting XML changes.

## Preparation

- Work from the repository root. Check the worktree and index before starting
  and preserve all pre-existing changes.
- The script sends verb text to the OpenAI API and may incur charges. It needs
  `OPENAI_API_KEY` or `LLM_API_KEY` in the environment. Never print, log, or
  commit credentials. If credentials are unavailable, report the blocker.
- Before the run, check that its target
  `src/verbecc/data/xml/verbs/verbs-<lang>.xml` has no pre-existing staged or
  unstaged changes. If it does, leave that file untouched, skip that language,
  and report it.

## Run and commit

1. Run the following command, replacing `<lang>` with the language code and
   `<count>` with the requested count limit:

   ```bash
   uv run --locked --extra dev python dev/scripts/xml/verb_xml_auto_translate/verb_xml_auto_translate.py --lang <lang> --count <count> --sleep 2
   ```

   Do not add `--dry-run`. The script saves successful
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
   translations before committing them, and report that the run was incomplete.
5. Open a draft pull request for verified commits, using the available
   pull-request tool. If there are no commits, do not open a pull request.

Report the language's outcome, any skipped or failed translations, and the
commit created for it. Never claim a run succeeded if translation or
validation failed.
