from verbecc.core.defs.types.exceptions import ConjugatorError
from verbecc.core.defs.types.lang_code import LangCodeISO639_1
from verbecc.core.utils.string_utils import get_common_letter_count, strip_accents


def get_verb_stem(infinitive: str, template_name: str, lang: LangCodeISO639_1) -> str:
    """Validate a template ending and return its stem, using Catalan's looser rules."""
    _, template_ending = template_name.split(":")
    if lang == LangCodeISO639_1.ca:
        infinitive_no_accents = strip_accents(infinitive)
        template_ending_no_accents = strip_accents(template_ending)
        infinitive_ending_no_accents = infinitive_no_accents[-len(template_ending) :]
        if (
            infinitive_ending_no_accents != template_ending_no_accents
            and infinitive_no_accents[1:] != template_ending_no_accents[1:]
            and get_common_letter_count(
                infinitive_ending_no_accents, template_ending_no_accents
            )
            < len(template_ending) - 1
        ):
            raise ConjugatorError(
                "Template '{}' ending doesn't match infinitive '{}', "
                "not even a little bit".format(template_name, infinitive)
            )
    elif not infinitive.endswith(template_ending):
        raise ConjugatorError(
            "Template {} ending doesn't match infinitive {}".format(
                template_name, infinitive
            )
        )
    return infinitive[: len(infinitive) - len(template_ending)]
