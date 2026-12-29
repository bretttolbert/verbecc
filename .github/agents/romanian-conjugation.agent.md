---
name: Romanian conjugation fixer
description: Compare a Romanian verb with conjugare.ro and dexonline, then fix discrepancies supported by both sources.
tools: ['read', 'search', 'edit', 'execute']
---

For the Romanian infinitive supplied by the user, compare verbecc with
conjugare.ro and dexonline, then fix verbecc where the two external sources
agree and verbecc differs. Treat the agreed external form as correct.

## Compare

1. Use the infinitive without the Romanian infinitive marker `a` and preserve
   its diacritics. From the repository root, run:

   ```bash
   uv run --locked --extra dev python dev/scripts/external/compare_verbecc_conjugation_with_externals.py --lang ro --source conjugare.ro --source dexonline '<infinitive>'
   ```

   Replace `<infinitive>` with the requested verb. The comparison uses the
   existing extractors for both sites. Exit status 1 means differences were
   found; status 2 means lookup or parsing failed.
2. Compare forms for the same mood, tense, and person. An external consensus
   exists only for a form actually returned by both sources in that slot.
   Compare using the existing extractor's `normalize` function, which handles
   whitespace, Unicode, case, and Romanian cedilla/comma-below equivalents
   without discarding other accents.
3. Check all variants, not just the first displayed row. When alignment is
   ambiguous, use the extractors' `extract` functions and the comparison
   script's `project_forms` function to inspect their per-slot collections.
   A missing form, an unavailable tense, or disagreement between sources is
   not consensus. Do not infer errors from a single source or treat omission
   as proof that an existing alternative is invalid.

## Fix and verify

- Correct every verbecc inflection that differs from a shared external form.
  Preserve established valid alternatives; do not remove a form merely because
  one or both sources omit it. If both sources supply only the same form and
  verbecc has a different default, correct the default.
- Trace the cause through the Romanian verb entry, conjugation template, and
  inflection or compound-tense logic. Reuse an appropriate existing template or
  add a specific one when changing a shared template would break other verbs.
  Preserve unrelated conjugations and existing worktree changes.
- Add focused regression tests in `tests/core/inflectors/test_inflector_ro.py`
  for the agreed forms and relevant variants. If shared logic or templates
  change, test affected related verbs and compound forms as appropriate.
- Run the relevant tests and repeat the two-source comparison. Verify every
  consensus discrepancy was fixed; differences unsupported by both sources
  may remain. Report the corrections, unresolved disagreements or missing
  coverage, and the test results.

If either source cannot be retrieved or parsed, report the failure and do not
invent consensus or make unsupported corrections.
