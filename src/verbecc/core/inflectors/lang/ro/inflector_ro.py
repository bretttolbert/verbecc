from typing import Optional, Tuple

from verbecc.core.conjugator.conjugation_object import ConjugationObjects
from verbecc.core.defs.types.gender import Gender
from verbecc.core.defs.types.person import Person
from verbecc.core.defs.types.number import Number
from verbecc.core.defs.types.lang_code import LangCodeISO639_1
from verbecc.core.defs.types.mood import Mood, Moods
from verbecc.core.defs.types.tense import Tense, Tenses
from verbecc.core.defs.types.lang_specific_options import (
    LangSpecificOptions,
)
from verbecc.core.inflectors.inflector import Inflector
from verbecc.core.defs.types.pronoun import Pronoun, Pronouns


def _third_person_tenses() -> dict[Mood, dict[Tense, list[tuple[str, str]]]]:
    return {
        Moods.ro.Indicativ: {
            tense: [("3", "s"), ("3", "p")]
            for tense in (
                Tenses.ro.Prezent,
                Tenses.ro.Imperfect,
                Tenses.ro.PerfectSimplu,
                Tenses.ro.MaiMultCaPerfect,
                Tenses.ro.PerfectCompus,
                Tenses.ro.Viitor1,
                Tenses.ro.Viitor1Popular,
                Tenses.ro.Viitor2,
                Tenses.ro.Viitor2Popular,
            )
        },
        Moods.ro.Conjunctiv: {
            tense: [("3", "s"), ("3", "p")]
            for tense in (Tenses.ro.Prezent, Tenses.ro.Perfect)
        },
        Moods.ro.Condițional: {
            tense: [("3", "s"), ("3", "p")]
            for tense in (Tenses.ro.Prezent, Tenses.ro.Perfect)
        },
        Moods.ro.Imperativ: {
            Tenses.ro.Imperativ: [],
            Tenses.ro.Negativ: [],
        },
    }


def _no_participle_tenses() -> dict[Mood, dict[Tense, list[tuple[str, str]]]]:
    return {
        Moods.ro.Indicativ: {
            Tenses.ro.PerfectSimplu: [],
            Tenses.ro.MaiMultCaPerfect: [],
            Tenses.ro.PerfectCompus: [],
            Tenses.ro.Viitor2: [],
            Tenses.ro.Viitor2Popular: [],
        },
        Moods.ro.Conjunctiv: {Tenses.ro.Perfect: []},
        Moods.ro.Condițional: {Tenses.ro.Perfect: []},
        Moods.ro.Participiu: {Tenses.ro.Participiu: []},
    }


# DOOM 3 and DEX entries: https://dexonline.ro/
DEFECTIVE_VERBS: dict[str, dict[Mood, dict[Tense, list[tuple[str, str]]]]] = {
    verb: _third_person_tenses()
    for verb in (
        "apune",
        "burnița",
        "burniţa",
        "consta",
        "germina",
        "grindina",
        "ninge",
        "oua",
        "ploua",
        "reieși",
        "viscoli",
    )
}
DEFECTIVE_VERBS.update(
    {
        verb: _no_participle_tenses()
        for verb in ("divide", "inflige", "transcende", "transige")
    }
)
DEFECTIVE_VERBS["divide"][Moods.ro.Indicativ][Tenses.ro.Imperfect] = []


class InflectorRo(Inflector):
    def __init__(
        self, lang_specific_options: Optional[LangSpecificOptions] = None
    ) -> None:
        super(InflectorRo, self).__init__()

    def get_lang(self) -> LangCodeISO639_1:
        return LangCodeISO639_1.ro

    def get_defective_tenses(
        self, infinitive: str, mood: Mood, is_reflexive: bool = False
    ) -> dict[Tense, list[tuple[str, str]]]:
        return DEFECTIVE_VERBS.get(infinitive, {}).get(mood, {})

    def add_subjunctive_relative_pronoun(self, s: str, tense: Tense | str | None) -> str:
        """
        :param s: a conjugation, perhaps with a pronoun e.g. "eu fac"
        :tense s: the verb tense
            New behavior: If this is a compound conjugation, tense is the tense
            of the primary verb, not the auxiliary.

        Note: Updated to handle Viitor1popular but may revisit this change.
        (with compound tense Viitor1popular the aux tense is Prezent)

        In the case of Viitor1popular, this function inserts "să" and then
        insert_compound_aux_verb_prefix_if_applicable replaced it with " o să "
        """
        tokens = s.split(" ")
        if tense == Tenses.ro.Prezent or tense == Tenses.ro.Viitor1Popular:
            tokens.insert(1, "să")
        elif tense == Tenses.ro.Perfect:
            tokens.insert(1, "să fi")
        return " ".join(tokens)

    def add_adverb_if_applicable(self, s: str, mood: Mood, tense: Tense) -> str:
        if mood == Moods.ro.Imperativ and tense == Tenses.ro.Negativ:
            return "nu " + s
        return s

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
        if (
            mood == Moods.ro.Imperativ
            and tense == Tenses.ro.Imperativ
            and person == Person.Second
            and number == Number.Singular
        ):
            s = {"merge": "mergi", "trece": "treci", "tace": "taci"}.get(s, s)
        return super().add_reflexive_pronoun_or_pronoun_suffix_if_applicable(
            s, is_reflexive, mood, tense, person, number, gender, pronoun
        )

    """TODO: There are two types of reflexive verbs in Romanian:
    preceded by the reflexive pronouns “se” (in the accusative) and “și” (in the dative).
    """

    def get_pronoun_gender(self, pronoun: str) -> Optional[Gender]:
        if pronoun in (Pronouns.ro.ea, Pronouns.ro.ele):
            return Gender.f
        elif pronoun in (Pronouns.ro.el, Pronouns.ro.ei):
            return Gender.m
        return None

    def get_pronouns(
        self,
        person: Optional[Person] = None,
        number: Optional[Number] = None,
        gender: Optional[Gender] = None,
        imperative: bool = False,
    ) -> list[Pronoun]:
        ret : list[Pronoun] = []
        if (person is None or person == Person.First) and (
            number is None or number == Number.Singular
        ):
            p = Pronouns.ro.eu
            ret.append(p)
        if (person is None or person == Person.Second) and (
            number is None or number == Number.Singular
        ):
            p = Pronouns.ro.tu
            ret.append(p)
        if (person is None or person == Person.Third) and (
            number is None or number == Number.Singular
        ):
            pronouns = [Pronouns.ro.el, Pronouns.ro.ea]
            if gender is not None:
                if gender is Gender.m:
                    pronouns = [Pronouns.ro.el]
                else:
                    pronouns = [Pronouns.ro.ea]
            ret.extend(pronouns)
        if (person is None or person == Person.First) and (
            number is None or number == Number.Plural
        ):
            p = Pronouns.ro.noi
            ret.append(p)
        if (person is None or person == Person.Second) and (
            number is None or number == Number.Plural
        ):
            p = Pronouns.ro.voi
            ret.append(p)
        if (person is None or person == Person.Third) and (
            number is None or number == Number.Plural
        ):
            pronouns = [Pronouns.ro.ei, Pronouns.ro.ele]
            if gender is not None:
                if gender is Gender.m:
                    pronouns = [Pronouns.ro.ei]
                else:
                    pronouns = [Pronouns.ro.ele]
            ret.extend(pronouns)
        return ret

    def make_pronoun_reflexive(self, pronoun: Pronoun) -> str:
        if pronoun == Pronouns.ro.eu:
            return pronoun + " mă"
        elif pronoun == Pronouns.ro.tu:
            return pronoun + " te"
        elif pronoun == Pronouns.ro.voi:
            return pronoun + " vă"
        elif pronoun == Pronouns.ro.noi:
            return pronoun + " ne"
        else:
            return pronoun + " se"

    def get_tenses_conjugated_without_pronouns(self) -> list[Tense]:
        return [
            Tenses.ro.Participiu,
            Tenses.ro.Afirmativ,
            Tenses.ro.Lung,
            Tenses.ro.Imperativ,
            Tenses.ro.Negativ,
            Tenses.ro.Gerunziu,
        ]

    def get_auxiliary_verb(
        self, co: ConjugationObjects, mood: Mood, tense: Tense
    ) -> str:
        if tense in (Tenses.ro.Viitor1, Tenses.ro.Viitor2):
            return "voi"
        elif tense == Tenses.ro.Viitor1Popular:
            return co.verb.infinitive
        return "avea"

    def get_infinitive_mood(self) -> Mood:
        return Moods.ro.Infinitiv

    def get_imperative_mood(self) -> Mood:
        return Moods.ro.Imperativ

    def get_indicative_mood(self) -> Mood:
        return Moods.ro.Indicativ

    def get_subjunctive_mood(self) -> Mood:
        return Moods.ro.Conjunctiv

    def get_conditional_mood(self) -> Mood:
        return Moods.ro.Condițional

    def get_participle_mood(self) -> Mood:
        return Moods.ro.Participiu

    def get_participle_tense(self) -> Tense:
        return Tenses.ro.Participiu

    def get_compound_conjugations_aux_verb_map(
        self,
    ) -> dict[Mood, dict[Tense, Tuple[Mood, Tense]]]:
        """
        TODO: those last three don't actually use an auxiliary verb,
        refactor to make aux verb optional

        The Romanian conjunctive perfect tense is formed by using the particle "să"
        followed by the auxiliary verb "fi" and the past participle of the main verb.

        See Inflector.compound_has_no_aux_verb()
        """
        return {
            Moods.ro.Indicativ: {
                Tenses.ro.PerfectCompus: (Moods.ro.Indicativ, Tenses.ro.Prezent),
                Tenses.ro.Viitor1: (Moods.ro.Indicativ, Tenses.ro.Prezent),
                Tenses.ro.Viitor2: (Moods.ro.Indicativ, Tenses.ro.Prezent),
                Tenses.ro.Viitor1Popular: (Moods.ro.Conjunctiv, Tenses.ro.Prezent),
                Tenses.ro.Viitor2Popular: (Moods.ro.Indicativ, Tenses.ro.Prezent),
            },
            Moods.ro.Conjunctiv: {
                Tenses.ro.Perfect: (Moods.ro.Indicativ, Tenses.ro.Prezent)
            },
            Moods.ro.Condițional: {
                Tenses.ro.Prezent: (Moods.ro.Indicativ, Tenses.ro.Prezent),
                Tenses.ro.Perfect: (Moods.ro.Indicativ, Tenses.ro.Prezent),
            },
        }

    def auxiliary_verb_uses_alternate_conjugation(self, tense: Tense) -> bool:
        return tense.startswith("viitor")

    def compound_primary_verb_conjugation_uses_infinitive(
        self, mood: Mood, tense: Tense
    ) -> bool:
        if mood == Moods.ro.Indicativ and tense == Tenses.ro.Viitor1:
            return True
        elif mood == Moods.ro.Condițional and tense == Tenses.ro.Prezent:
            return True
        return False

    def modify_aux_verb_conj_if_applicable(
        self, aux_conj: list[str], mood: Mood, tense: Tense
    ) -> list[str]:
        """E.g. for Romanian conditional present 'eu aş avea, tu ai avea, el ar avea, ...'
        and also the Romanian conditional present e.g. 'eu	aş fi avut, tu ai fi avut, ...'
        although the ' fi' is added by add_compound_aux_verb_suffix_if_applicable

        Normally Romanian aux_conj would be the indicativ prezent tense of avea i.e.
            ["eu am", "tu ai", "el a", "ea a", "noi am", "voi aţi", "ei au", "ele au"]
        but for conditional it's supposed to be
            ["eu aş", "tu ai", "el ar", "ea ar", "noi am", "voi aţi", "ei ar", "ele ar"]
        """
        if mood == Moods.ro.Condițional and tense in (Tenses.ro.Prezent, "perfect"):
            sub_aux_conj = ["aş", "ai", "ar", "ar", "am", "aţi", "ar", "ar"]
            for i, c in enumerate(aux_conj):
                prefix, separator, _ = c.rpartition(" ")
                aux_conj[i] = f"{prefix}{separator}{sub_aux_conj[i]}"
        return aux_conj

    def add_compound_aux_verb_suffix_if_applicable(
        self, s: str, mood: Mood, tense: Tense
    ) -> str:
        """
        E.g. for Romanian indicativ viitor-ii this appends " fi" to make "eu am să fi avut" etc.

        See also Inflector.insert_compound_aux_verb_prefix_if_applicable()
        which is used for adding "să fi" for Conjunctiv Perfect,
        e.g. to form "eu să fi făcut".

        The Romanian conjunctive perfect tense is formed by using the particle "să"
        followed by the auxiliary verb "fi" and the past participle of the main verb.
        """
        if (mood == Moods.ro.Indicativ and tense == Tenses.ro.Viitor2) or (
            mood == Moods.ro.Condițional and tense == Tenses.ro.Perfect
        ):
            return s + " fi"
        elif mood == Moods.ro.Indicativ and tense == Tenses.ro.Viitor2Popular:
            return s + " să fi"
        # elif mood == Moods.ro.Conjunctiv and tense == Tenses.ro.Perfect:
        #    # How was it working before without this?
        #    return "să fi " + s
        # TODO: Research. Some sources e.g. verbix.com don't include " să"
        # elif mood == Moods.ro.Indicativ and tense == "viitor-1":
        #    return s + " să"
        return s

    def insert_compound_aux_verb_prefix_if_applicable(
        self, s: str, mood: Mood, tense: Tense
    ) -> str:
        """
        Used for viitor-1-popular for inserting " o să "
        e.g. "eu o să fac, tu o să faci, ..."

        Used for Conjunctiv Perfect for inserting " să fi "
        e.g. to form "eu să fi făcut".

            The Romanian conjunctive perfect tense is formed by using the particle "să"
            followed by the auxiliary verb "fi" and the past participle of the main verb.

        """
        if mood == Moods.ro.Indicativ and tense == Tenses.ro.Viitor1Popular:
            return s.replace(" să ", " o să ")
        elif mood == Moods.ro.Conjunctiv and tense == Tenses.ro.Perfect:
            tokens = s.split()
            return tokens[0] + " să fi " + tokens[1]
        return s

    def compound_has_no_primary_verb(self, mood: Mood, tense: Tense) -> bool:
        """Used for Romanian viitor-1-popular"""
        if mood == Moods.ro.Indicativ and tense == Tenses.ro.Viitor1Popular:
            return True
        return False

    def compound_has_no_aux_verb(self, mood: Mood, tense: Tense) -> bool:
        """Used for Romanian Conjunctiv Perfect

        The Romanian conjunctive perfect tense is formed by using the particle "să"
        followed by the auxiliary verb "fi" and the past participle of the main verb.

        But for the purposes of this function, we consider that it has no aux verb,
        since "fi" is constant and not actually conjugated.
        """
        if mood == Moods.ro.Conjunctiv and tense == Tenses.ro.Perfect:
            return True
        return False
