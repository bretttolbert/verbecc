from typing import Optional, Tuple

from verbecc.core.defs.types.gender import Gender
from verbecc.core.defs.types.person import Person
from verbecc.core.defs.types.number import Number
from verbecc.core.defs.types.mood import Mood, Moods
from verbecc.core.defs.types.tense import Tense, Tenses
from verbecc.core.defs.types.lang_code import LangCodeISO639_1
from verbecc.core.defs.types.lang_specific_options import (
    LangSpecificOptions,
)
from verbecc.core.inflectors import inflector
from verbecc.core.conjugator.conjugation_object import ConjugationObjects
from verbecc.core.defs.types.pronoun import Pronoun, Pronouns
from verbecc.core.defs.types.data.verb import Verb
from verbecc.core.utils.string_utils import starts_with_vowel


def _third_person_tenses() -> dict[Mood, dict[Tense, list[tuple[str, str]]]]:
    persons = [("3", "s"), ("3", "p")]
    return {
        Moods.ca.Indicatiu: {
            tense: persons.copy()
            for tense in (
                Tenses.ca.Present,
                Tenses.ca.Imperfet,
                Tenses.ca.PassatSimple,
                Tenses.ca.Futur,
            )
        },
        Moods.ca.Subjuntiu: {
            tense: persons.copy() for tense in (Tenses.ca.Present, Tenses.ca.Imperfet)
        },
        Moods.ca.Condicional: {Tenses.ca.Present: persons.copy()},
        Moods.ca.Imperatiu: {Tenses.ca.ImperatiuPresent: []},
    }


# Softcatalà's paradigms for caldre and ploure; Viccionari's paradigm for soler.
DEFECTIVE_VERBS: dict[str, dict[Mood, dict[Tense, list[tuple[str, str]]]]] = {
    "caldre": _third_person_tenses(),
    "ploure": _third_person_tenses(),
    "soler": {
        Moods.ca.Indicatiu: {Tenses.ca.PassatSimple: [], Tenses.ca.Futur: []},
        Moods.ca.Subjuntiu: {Tenses.ca.Present: [], Tenses.ca.Imperfet: []},
        Moods.ca.Condicional: {Tenses.ca.Present: []},
        Moods.ca.Imperatiu: {Tenses.ca.ImperatiuPresent: []},
        Moods.ca.Gerundi: {Tenses.ca.Gerundi: []},
        Moods.ca.Participi: {Tenses.ca.Participi: []},
    },
}


class InflectorCa(inflector.Inflector):
    def __init__(
        self, lang_specific_options: Optional[LangSpecificOptions] = None
    ) -> None:
        super(InflectorCa, self).__init__()

    def get_lang(self) -> LangCodeISO639_1:
        return LangCodeISO639_1.ca

    def split_reflexive(self, infinitive: str) -> Tuple[bool, str]:
        # Preserve the template of an explicitly listed reflexive entry.
        if infinitive.endswith("-se") and infinitive in self._verbs.infinitives:
            return True, infinitive[:-3]
        return False, infinitive

    def find_verb_for_conjugation(self, infinitive: str, is_reflexive: bool) -> Verb:
        if is_reflexive:
            return self.find_verb_by_infinitive(infinitive + "-se")
        return self.find_verb_by_infinitive(infinitive)

    def get_verb_stem_from_template_name(
        self, infinitive: str, template_name: str
    ) -> str:
        _, infinitive = self.split_reflexive(infinitive)
        return super().get_verb_stem_from_template_name(infinitive, template_name)

    def get_defective_tenses(
        self, infinitive: str, mood: Mood, is_reflexive: bool = False
    ) -> dict[Tense, list[tuple[str, str]]]:
        return DEFECTIVE_VERBS.get(infinitive, {}).get(mood, {})

    def add_adverb_if_applicable(self, s: str, mood: Mood, tense: Tense) -> str:
        return s

    def get_pronoun_gender(self, pronoun: Pronoun) -> Optional[Gender]:
        if pronoun in (Pronouns.ca.ella, Pronouns.ca.elles):
            return Gender.f
        elif pronoun in (Pronouns.ca.ell, Pronouns.ca.ells):
            return Gender.m
        return None

    def get_pronouns(
        self,
        person: Optional[Person] = None,
        number: Optional[Number] = None,
        gender: Optional[Gender] = None,
        imperative: bool = False,
    ) -> list[Pronoun]:
        ret: list[Pronoun] = []
        if (person is None or person == Person.First) and (
            number is None or number == Number.Singular
        ):
            p = Pronouns.ca.jo
            ret.append(p)
        if (person is None or person == Person.Second) and (
            number is None or number == Number.Singular
        ):
            p = Pronouns.ca.tu
            ret.append(p)
        if (person is None or person == Person.Third) and (
            number is None or number == Number.Singular
        ):
            pronouns = [Pronouns.ca.ell, Pronouns.ca.ella]
            if gender is not None:
                if gender == Gender.m:
                    pronouns = [Pronouns.ca.ell]
                else:
                    pronouns = [Pronouns.ca.ella]
            ret.extend(pronouns)
        if (person is None or person == Person.First) and (
            number is None or number == Number.Plural
        ):
            p = Pronouns.ca.nosaltres
            ret.append(p)
        if (person is None or person == Person.Second) and (
            number is None or number == Number.Plural
        ):
            p = Pronouns.ca.vosaltres
            ret.append(p)
        if (person is None or person == Person.Third) and (
            number is None or number == Number.Plural
        ):
            pronouns = [Pronouns.ca.ells, Pronouns.ca.elles]
            if gender is not None:
                if gender == Gender.m:
                    pronouns = [Pronouns.ca.ells]
                else:
                    pronouns = [Pronouns.ca.elles]
            ret.extend(pronouns)
        return ret

    def make_pronoun_reflexive(self, pronoun: Pronoun) -> str:
        if pronoun == Pronouns.ca.jo:
            return pronoun + " em"
        elif pronoun == Pronouns.ca.tu:
            return pronoun + " et"
        elif pronoun == Pronouns.ca.vosaltres:
            return pronoun + " us"
        elif pronoun == Pronouns.ca.nosaltres:
            return pronoun + " ens"
        else:
            return pronoun + " es"

    def combine_pronoun_and_conj(
        self,
        pronoun: str,
        conj: str,
        mood: Optional[Mood] = None,
        tense: Optional[Tense] = None,
        reflexive: bool = False,
        aspirate_h: bool = False,
    ) -> str:
        if reflexive and starts_with_vowel(conj, h_is_vowel=True):
            for full, elided in ((" em", " m'"), (" et", " t'"), (" es", " s'")):
                if pronoun.endswith(full):
                    return pronoun[: -len(full)] + elided + conj
        return super().combine_pronoun_and_conj(
            pronoun, conj, mood, tense, reflexive, aspirate_h
        )

    def add_reflexive_pronoun_or_pronoun_suffix_if_applicable(
        self,
        s: str,
        is_reflexive: bool,
        mood: Mood,
        tense: Tense,
        person: Person,
        number: Number,
        gender: Gender,
        pronoun: Optional[Pronoun],
    ) -> str:
        if not is_reflexive:
            return s
        if mood == Moods.ca.Imperatiu:
            if person == Person.Second and number == Number.Singular:
                return s + "-te"
            if person == Person.First and number == Number.Plural:
                return s + "-nos"
            if person == Person.Second and number == Number.Plural:
                return s + "-vos"
            if number == Number.Singular and s.endswith(("a", "e", "i", "o", "u")):
                return s + "'s"
            return s + "-se"
        if pronoun is None:
            return s
        reflexive_pronoun = self.make_pronoun_reflexive(pronoun)
        return self.combine_pronoun_and_conj(
            reflexive_pronoun, s, mood, tense, reflexive=True
        )[len(pronoun) + 1 :]

    def add_nonpersonal_reflexive_if_applicable(
        self, s: str, is_reflexive: bool, mood: Mood, tense: Tense
    ) -> str:
        if is_reflexive and mood in (Moods.ca.Infinitiu, Moods.ca.Gerundi):
            return s + "-se"
        return s

    def get_tenses_conjugated_without_pronouns(self) -> list[Tense]:
        return [
            Tenses.ca.Participi,
            Tenses.ca.Gerundi,
            Tenses.ca.InfinitiuPresent,
            Tenses.ca.ImperatiuPresent,
        ]

    def get_auxiliary_verb(
        self,
        co: ConjugationObjects,
        mood: Mood,
        tense: Tense,
    ) -> str:
        return "haver"

    def get_infinitive_mood(self) -> Mood:
        return Moods.ca.Infinitiu

    def get_imperative_mood(self) -> Mood:
        return Moods.ca.Imperatiu

    def get_indicative_mood(self) -> Mood:
        return Moods.ca.Indicatiu

    def get_subjunctive_mood(self) -> Mood:
        return Moods.ca.Subjuntiu

    def get_conditional_mood(self) -> Mood:
        return Moods.ca.Condicional

    def get_participle_mood(self) -> Mood:
        return Moods.ca.Participi

    def get_participle_tense(self) -> Tense:
        return Tenses.ca.Participi

    def get_alternate_hv_inflection(self, s: str) -> str:
        # if s.endswith('hay'):
        #     return s[:-1]
        return s

    def get_compound_conjugations_aux_verb_map(
        self,
    ) -> dict[Mood, dict[Tense, Tuple[Mood, Tense]]]:
        """
        TODO: Implement all these compound tenses (Spanish compound tenses in this comment, for reference)
        return {
            'indicatiu': {
                'pretèrit-perfet-compuest': ('indicatiu', 'present'),
                'pretèrit-pluscuamperfet': ('indicatiu', 'imperfet'),
                'pretèrit-anterior': ('indicatiu', 'pretèrit'),
                'futur-perfet': ('indicatiu', 'futuro')
            },
            'condicional': {
                'perfet': ('condicional', 'present')
            },
            'subjuntiu': {
                'pretèrit-perfet': ('subjuntiu', 'present'),
                'pretèrit-pluscuamperfet': ('subjuntiu', 'imperfet'),
                'futur-perfet': ('subjuntiu', 'futur')
            }
        }
        """
        return {}
