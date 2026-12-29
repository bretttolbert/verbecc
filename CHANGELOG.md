# verbecc Changelog

- 2.1.1 [Unreleased]
  - Conjugation
    - Added defective-verb rules for French, Romanian, Spanish, Portuguese,
      Italian, and Catalan. Unused tenses are returned as empty lists; partially
      used tenses retain only allowed person/number combinations.
    - Added French verbs and corrected verb-template assignments in several
      languages to support the new rules.
    - Corrected French aspirated-*h* handling so pronouns do not elide before
      verbs marked with an aspirated *h*. Fixed compound conjugations for
      impersonal verbs and verbs such as `clore`, `frire`, and `choir`.
    - Corrected Romanian second-person singular present endings for `rade`,
      `comanda`, and `pasa`; added distinct templates for diacritic variants
      including `râde`, `păsa`, `dogorî`, and `horî`. Fixed singular imperative
      forms for `merge`, `trece`, and `tăcea`.
    - Fixed compound auxiliary person/number filtering, including Romanian
      verbs with incomplete present-tense templates.
    - Include Romanian conditional present and perfect in complete and
      mood-level conjugations, including for defective verbs.
    - Added standard and alternate `dogorî` forms, including its long infinitive
      and compound tenses, and corrected its simple perfect endings.
    - Corrected Portuguese regular `-ar` first-person plural preterite endings.
    - Corrected Italian compound-tense auxiliary selection and past participles
      for several verbs.
    - Corrected Catalan `caldre` template endings and fixed `adir-se`
      conjugation, preserving its distinct template and reflexive forms.
    - Defective-verb coverage is incomplete, and existing templates may still
      contain `-` or malformed forms. See [Defective Verbs](./README.md#defective-verbs)
      for language-specific limitations and unsupported inputs.
  - Machine-learning prediction
    - Select the highest-scoring template compatible with the language's
      inflection rules, including Catalan's looser matching. Raise
      `VerbNotFoundError` if none matches; the reported score remains the
      selected template's original model score.
    - Make new training runs reproducible with fixed random seeds and log
      estimator iteration limits without suppressing convergence warnings.
      Results may still vary across environments.
    - Store template mappings and training metadata with cached models.
      Legacy or mismatched caches are retrained, which may take some time.
    - Preserve accents in unknown-verb prediction to match the training data;
      known verbs remain searchable with or without accents.
    - Train production models on all available verbs and add a
      [held-out evaluation script](./dev/scripts/README.md#evaluate-verb-models)
      covering all six languages, rare templates, and incompatible predictions.
      Singleton templates remain in training and are not evaluated as held-out
      examples.
  - Auto-translation
    - Added `verb_xml_auto_translate.py` to fill missing English translations using OpenAI.
    - Added language selection, dry runs, request pacing, retries, error logging, and model-aware settings. Existing translations and XML formatting are preserved.
    - Ran translation across supported languages, adding entries in `<xr><en>` blocks.
    - Formatted verb XML files
    - Disabled cspell in main body of all XML files
  - Development and documentation
    - Added a Romanian conjugation comparison script with quiet output and
      handling of unavailable forms; organized XML tools under `dev/scripts/xml`
      and excluded development scripts from the source distribution.
    - Separated conjugare.ro extraction from comparison and display individual
      inflections in a table with verbecc first and the external source second.
    - Added a dexonline paradigm extractor as an optional comparison source.
    - Require a language for external comparisons and add Softcatalà and
      Catalan Wiktionary extractors.
    - Added a quick start, French JSON example, and reorganized language examples
      and defective-verb documentation in the README.
    - Added regression tests for the conjugation fixes and complete current
      outputs for French `neiger` and Romanian `ninge`; improved type annotations
      and corrected iterator return types.
    - Added `.envrc` for the project virtual environment.
  - Internal API changes
    - Renamed `DataSet.dict_conjug` to `DataSet.conjugation_templates_dict` and
      `Vectorizor` to `Vectorizer`. Code importing these internal names must
      update its references.
<!-- cspell:ignore Vectorizor conjug -->

- 2.1.0 [7 November 2026]
  - In a nutshell
    - This PR (2.1.0) modernizes the project layout and drops Python 3.9 support. The biggest user-facing changes are a move to a standard src/ layout and a package rename/restructure (verbecc.src → verbecc.core). Development and CI now use uv with locked dependencies. Several __init__.py files were simplified, which may break some import paths, but `from verbecc import CompleteConjugator` remains supported. Fixed missing wheel data and added installed-wheel smoke tests.
  - Summary (key data points)
    - PR: 2.1.0 — "Misc. modernization" (author: bretttolbert)
    - URL: https://github.com/bretttolbert/verbecc/pull/54
    - State: open (draft)
    - Description highlights:
      - Dropping support for Python 3.9
      - Restructured repository to standard src layout (verbecc/src/verbecc)
      - Renamed package/namespace from verbecc.src to verbecc.core
      - Simplified multiple __init__.py files (potential import breakages)
      - Transitioned development and CI to uv with `uv.lock`
      - Fixed wheel resource packaging and preserved the public `CompleteConjugator` import
      - Added clean-environment wheel smoke tests for all six supported languages
      - CHANGELOG link included in PR description
    - Size: 252 files changed, +2,214 additions, −2,006 deletions (large refactor)
    - Risk assessment: Medium–High
      - Why: Large movement of files + package renames and __init__ simplifications are likely to break downstream imports, packaging, and third-party integrations. Dropping Python 3.9 reduces the test surface but may require CI and packaging updates.
    - Validation: 36 targeted public API, conjugator, and import-style tests passed. The installed-wheel smoke test passed locally on Python 3.14 for all six languages; CI runs it across Python 3.10–3.14. Coverage and full matrix results are not reported here.
    - Breaking-change likelihood: High for consumers who imported using old package paths or relied on package layout; moderate for internal code once imports are updated.
  - Details
    - Fixed packaging, misc. modernization
      - **Dropping support for python3.9** (it has been EOL for nearly a year)
        - Migrated from `importlib_resources`to `importlib.resources`
        - Eliminates python39 import resource hacks
        - Eliminates backports (e.g., `importlib_resources` for Python <3.13). Dependencies simplified and updated accordingly.
      - Changed structure from `verbecc/verbecc/src` to more standard `verbecc/src/verbecc`
        - Before data was at `verbecc/verbecc/data`
        - After data is at `verbecc/src/verbecc/data`
        - Source is now at `verbecc/src/verbecc/core`
        - `verbecc.src` is now `verbecc.core`
      - Modified `pyproject.toml` to scan for packages inside `src`
      - Fixed wheels missing YAML configuration, XML conjugation/verb data, trained models, and `py.typed`
        - Replaced the non-package `trained_models` package-data key with patterns relative to the `verbecc` package
        - Preserved existing icon and font resources
      - Removed `verbecc/__init__.py` which should not exist because this project is using a `src` layout
      - Modified (simplified) contents of a many `__init__.py` files
        - Restored `from verbecc import CompleteConjugator` through one-level re-exports via `core` and `core.conjugator`, preserving R005/R006 compliance
        - Added public API regression tests for re-export identity and conjugation
        - **This will likely break some things**, consequently bumping minor rev
        - Doing this to comply with new style guide rule:
          - [R006 - `__init__.py` files shall not contain imports deeper than one level](./CONTRIBUTING.md#r006---__init__py-files-shall-not-contain-imports-deeper-than-one-level)
      - Changed `setup.cfg` `description-file` to `description_file` to fix warning
    - Added numerous missing type annotations
      - Fixed all VSCode warnings with strict type checking enabled
      - Added `str` as optional type for public API methods, e.g. so that either specific types like `Mood` or generic strings are explicitly allowed e.g.
        - Before: `mood: Mood`
        - After: `mood: Mood | str`
    - Contd. cleaning up (removing) excessive `__init__.py` imports
    - Modernized Python syntax
      - Systematic updates across the codebase
      - Converted from `List` to modern `list`
      - Converted from `Dict` to modern `dict`
    - Modified build configuration to generate type stubs
    - Transitioned development and GitHub Actions CI to uv
      - Added `uv.lock` for reproducible development dependency resolution
      - Use `uv sync --locked --extra dev` to set up the project-root `.venv`
      - Run linting and tests with `uv run --locked --extra dev ruff check .` and `uv run --locked --extra dev pytest`
      - Run `uv lock` after changing dependencies and commit the updated lockfile
      - Updated the [development environment instructions](./CONTRIBUTING.md#development-environment)
    - Modernized GitHub Actions CI config (`.github/workflows/python-package.yml`)
      - Test Python 3.10–3.14 with uv-managed environments
      - Build the wheel, install it and its runtime dependencies into a fresh virtual environment, and conjugate one verb per supported language
      - Run the wheel smoke test outside the checkout with `python -I` so editable installs and source-tree imports cannot hide missing package data or broken public imports
    - Migrated linter from `flake8` to `ruff`
    - Updated dependencies to explicitly specify `pytest` and `ruff` as optional `dev` dependencies
      - E.g. install verbecc including optional dev deps:
        - From PyPi: `pip install "verbecc[dev]"`
        - From GitHub: `pip install "git+https://github.com/bretttolbert/verbecc.git[dev]"`
        - Local development: `uv sync --locked --extra dev`
    - Updated dependencies to explicitly pull optional `yaml` deps for `dataclass-wizard`
      - I.e. `"dataclass-wizard[yaml]>=0.39.1",`

<!-- cSpell:ignore contraf vrea dezmi -->

- 2.0.3 [26 August 2026]
  - PR #51 [Peter Abolins]
    - Fixes [#49](https://github.com/bretttolbert/verbecc/issues/49) [ro] Four damaged templates in conjugations-ro.xml produce non-words: contraf:ace, a:vea, :vrea, dezmi:nţi
  - PR #48 [dependabot] Updated pytest from 8.4.2 to 9.0.3 for python > py39 (py39 will remain on pytest 8.4.2 for compatibility)
    - To fix intermittent "failed to converge" error:
      - Increased `LinearSVC` `max_iter` from 12000 to 20000
      - Increased `SGDClassifier` `max_iter` from 40000 to 100000
        - TODO: Make configurable
  - PR #47:
    - Fixed Bug [#46](https://github.com/bretttolbert/verbecc/issues/46): [it] Missing alphabet for Italian
    - Fixed `IMPERATIVE_PERSONS_RO` vs. `IMPERATIVE_PERSONS_IT` mixup--one of several bugs reported by Peter Abolins
    - Fixed misc. other issues in [grammar_defines.py](./verbecc/src/defs/constants/grammar_defines.py)
    - Changed `List` constants to `tuple`s to make them explicitly immutable
  - PR #44 [dependabot] Updated lxml from 6.0.2 to 6.1.0

- 2.0.2 [24 November 2025]
  - Fixed Portuguese and Spanish infinitivo and gerundio tense verb conjugation issues

- 2.0.1 [23 November 2025]
  - Fixed Portuguese and Spanish reflexive verb conjugation issues

- 2.0.0 [22 November 2025]
  - Major re-write, backwards incompatible (see updated [README](./README.md#whats-new-in-verbecc-20))

- 1.11.7 [29 October 2025]
  - Cont. refactoring
  - Separating XML parsing code from logical types

- 1.11.6 [26 October 2025]
  - Fixed Voseo conjugation for irregular verb `ser` for the subjuntivo (no vowel accents)
  - Misc. cleanup
  - Promoted applicable `Inflector` methods to public

- 1.11.5 [24 October 2025]
  - Fixed Spanish Voseo imperativo afirmativo

- 1.11.4 [24 October 2025]
  - Added support for Spanish Voseo

- 1.11.3 [19 October 2025]
  - improved typing
  - changed `Language` enum to `LangCodeISO639_1` (suggest `from verbecc import LangCodeISO639_1 as Lang`)

- 1.12.2 [17 October 2025]
  - Added typing for mood and tense using `StrEnum` (backwards-compatible with string values)
  - Fixed typo in new `Language` enum
  - Corrected Romanian conditional tense spelling from `conditional` to `condițional`

- 1.11.1 [13 October 2025]
  - Fixed issues with Italian
  - Further typing improvements
  - Added `gender` option to top-level `conjugate` method

- 1.11.0 [12 October 2025]
  - (mega refactor)
  - **Changes should be transparent to users of top level `Conjugator.conjugate` function, however in sub-level conjugate methods the `alternate: bool` parameter has been replaced with the `alternate_options: AlternateOptions` parameter.**
  - **Officially dropping support for python <=3.8. Python 3.8 has been EOL for over a year now. Update to python 3.9 or later. Now supporting Python 3.9, 3.10, 3.11, 3.12, 3.13 and 3.14.**
  - Significant refactoring
    - Eliminated a lot of code duplication introduced during initial implementation of `include_alternates` option
    - Moved most language-specific conjugation logic into the `Inflector` sub-classes
    - Moved most language-agnostic conjugation logic into `Conjugator`
  - Improved typing, now have typehint definitions for all returned data structures
  - Organized source tree into subdirectories
  - Added fixtures to optimize unit tests
  - Updated dependencies

- 1.10.5 [5 October 2025]
  - Fixed issue #26 (issue with compound verb conjugations with `include_alternates=True`)

- 1.10.4
  - Improved French conjugation templates

- 1.10.3 [28 September 2025]
  - GitLab actions integration
  - added `importlib_resources` to `requirements.txt`

- 1.10.2 [28 September 2025]
  - Improved Italian conjugation template (split participle into _presente_ and _passato_)
  - Improved Italian conjugation (verbs conjugated with _essere_)

- 1.10.1 [28 September 2025]
  - Properly conjugate h non aspiré en FR
  - Reverted back to uncompressed XML files

- 1.10.0 [28 September 2025]
  - Switched from deprecated `pkg_resources` library to new `importlib_resources` library
  - Compressed XML files

- 1.9.7 [5 January 2024]
  - Added option to include alternate conjugations
  - Added option to not conjugate pronouns e.g. return _apprends_ rather than _j'apprends_
  - Example: `include_alternates=False, conjugate_pronouns=True` (equivalent to classic verbecc behavior)
    ```json
                "condicional": {
                    "present": [
                        "jo seria",
                        "tu series",
                        "ell seria",
                        "nosaltres seríem",
                        "vosaltres seríeu",
                        "ells serien",
                    ]
                },
    ```
  - Example: `include_alternates=True, conjugate_pronouns=False` (observe now a list of one or more conjugations is returned in place of the scalar value)
    ```json
                "condicional": {
                    "present": [
                        ["seria", "fora"],
                        ["series", "fores"],
                        ["seria", "fora"],
                        ["seríem", "fórem"],
                        ["seríeu", "fóreu"],
                        ["serien", "foren"],
                    ]
                },
    ```

- 1.9.6 [26 December 2023]
  - Improved Catalan Support
    - Added remaining missing templates for all 8616 verbs
    - See `test_inflector_ca.test_all_verbs_have_templates`

- 1.9.5 [24 December 2023]
  - Improved Catalan Support
    - Added more missing templates (7+)
    - TODO: Still missing 9 templates for 28 out of 8616 verbs
    - See `test_inflector_ca.test_all_verbs_have_templates`

- 1.9.4 [23 December 2023]
  - Improved Catalan Support
    - Added more missing templates (8+)
    - TODO: Still missing 26 templates for 172 out of 8616 verbs
    - See `test_inflector_ca.test_all_verbs_have_templates`

- 1.9.3 [22 December 2023]
  - Improved Catalan support
    - Added more missing verb conjugation templates
      - Can now conjugate 8578 verbs using 42 templates
      - TODO: Still missing 38 templates for 200+ verbs
      - See `test_inflector_ca.test_all_verbs_have_templates`
    - Made Catalan inflector template matching more loose
      - Added `verbecc.string_utils.get_common_letter_count`
      - Now matches if template ending has len()-1 chars in common with infinitive ending (not counting accents)
      - E.g. Not just `aure` and `eure` match, but also `çar` and `cer`
  - Enhanced conjugation template syntax: now supports stem-changing verbs through two new features:
    - 1. New stem-modifying XML attribute: `modify-stem="strip-accents"`
    - 2. Stem-modifying delete operator '`-`'
    - e.g. 
    ```xml
    <template name="conèix:er" modify-stem="strip-accents">
    		<passat-simple>
			<p><i>--guí</i></p>
    ```
    - With the above template, `conèix` + `--guí` = `jo coneguí` and `reconèix` + `--guí` = `jo reconeguí`
  - Added `gender` flag to support F pronouns
  - Modified to put `-` placeholder in conjugation for tenses that aren't conjugated e.g.
  ```python
    "caldre",
    "indicatiu",
    "present",
    False,
    "f",
    [
        "-",
        "-",
        "ella cal",
        "-",
        "-",
        "elles calen",
    ]
  ```

- 1.9.2 [17 December 2023]
  - Fixed bug in new `localization` module
  - Renamed `localize_mood` and `localize_tense` to `xmood` and `xtense`
  - Added `localization` example
  - Fixed Catalan verbs: mentir, pagar, naixer, néixer
  - Ran autoformatter

- 1.9.1 [17 December 2023]
  - Renamed Catalan 'preterit' to 'passat-simple'
  - Cont. added more missing conjugation templates for Catalan, decent support for most Catalan verbs now
  - Added `localization` module with localization functions `localize_mood` and `localize_tense`
  - Removed pre-generated model .zip files
  - Added dummy file in models directory as workaround for installation issue
  - fixed KeyError with Spanish verb abolir

- 1.9.0 [December 2023]
  - Added limited support for Catalan language
  - Please help improve support for Catalan verb conjugation, PRs welcome
  - Modernization: added type hints
  - Modernization: switched from setup.py to pyproject.toml
  - Updated dependencies (scikit-learn, etc.)
  - Now targeting Python 3.11

- 1.8.1 [28 December 2022]
  - Updated from Python 3.7 to Python 3.10
  - Updated dependencies
  - Increased SGDClassifier max_iter from 4000 to 40000
  - Regenerated models
