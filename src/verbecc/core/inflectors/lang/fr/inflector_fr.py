from typing import Optional, Tuple

from verbecc.core.conjugator.conjugation_object import ConjugationObjects
from verbecc.core.defs.types.gender import Gender
from verbecc.core.defs.types.lang_code import LangCodeISO639_1
from verbecc.core.defs.types.mood import Mood, Moods
from verbecc.core.defs.types.person import Person
from verbecc.core.defs.types.number import Number
from verbecc.core.defs.types.tense import Tense, Tenses
from verbecc.core.defs.types.lang_specific_options import (
    LangSpecificOptions,
)
from verbecc.core.inflectors.inflector import Inflector
from verbecc.core.utils import string_utils
from verbecc.core.defs.types.pronoun import Pronoun, Pronouns

"""
DR & MRS VANDERTRAMPP verbs
"""
VERBS_CONJUGATED_WITH_ETRE = [
    "aller",
    "arriver",
    "descendre",
    "redescendre",
    "entrer",
    "rentrer",
    "monter",
    "remonter",
    "mourir",
    "naître",
    "renaître",
    "partir",
    "repartir",
    "passer",
    "rester",
    "retourner",
    "sortir",
    "ressortir",
    "tomber",
    "retomber",
    "venir",
    "devenir",
    "parvenir",
    "revenir",
]

VERBS_THAT_CANNOT_BE_REFLEXIVE_OTHER_THAN_IMPERSONAL_VERBS = ["être", "aller", "avoir"]

# Listed tenses are unused except for the person/number pairs in their whitelist.
# An empty whitelist indicates the verb is defective for all person/number combinations in that tense.
# This list is incomplete, and is a work-in-progress.
# Please report any inaccuracies or missing defective verbs to the maintainers
# by opening an issue on the project's GitHub repository.
# Even better, submit a pull request with the missing defective verbs.
DEFECTIVE_VERBS: dict[str, dict[Mood, dict[Tense, list[tuple[str, str]]]]] = {
    **{
        infinitive: {
            Moods.fr.Indicatif: {
                tense: persons.copy()
                for tense in (
                    Tenses.fr.Présent,
                    Tenses.fr.PasséComposé,
                    Tenses.fr.Imparfait,
                    Tenses.fr.PlusQueParfait,
                    Tenses.fr.PasséSimple,
                    Tenses.fr.PasséAntérieur,
                    Tenses.fr.FuturSimple,
                    Tenses.fr.FuturAntérieur,
                )
            },
            Moods.fr.Subjonctif: {
                tense: persons.copy()
                for tense in (
                    Tenses.fr.Présent,
                    Tenses.fr.Passé,
                    Tenses.fr.Imparfait,
                    Tenses.fr.PlusQueParfait,
                )
            },
            Moods.fr.Conditionnel: {
                Tenses.fr.Présent: persons.copy(),
                Tenses.fr.Passé: persons.copy(),
            },
            Moods.fr.Imperatif: {
                Tenses.fr.ImperatifPrésent: (
                    [("1", "p"), ("2", "p")] if reciprocal else []
                ),
                Tenses.fr.ImperatifPassé: [],
            },
        }
        for infinitive, persons, reciprocal in (
            ("s'agir", [("3", "s")], False),
            ("s'ensuivre", [("3", "s"), ("3", "p")], False),
            (
                "s'entraider",
                [("3", "s"), ("1", "p"), ("2", "p"), ("3", "p")],
                True,
            ),
            (
                "s'entretuer",
                [("3", "s"), ("1", "p"), ("2", "p"), ("3", "p")],
                True,
            ),
        )
    },
    **{
        infinitive: {
            Moods.fr.Indicatif: {
                Tenses.fr.Présent: [],
                Tenses.fr.PasséComposé: [],
                Tenses.fr.Imparfait: [],
                Tenses.fr.PlusQueParfait: [],
                Tenses.fr.PasséSimple: [],
                Tenses.fr.PasséAntérieur: [],
                Tenses.fr.FuturSimple: [],
                Tenses.fr.FuturAntérieur: [],
            },
            Moods.fr.Subjonctif: {
                Tenses.fr.Présent: [],
                Tenses.fr.Passé: [],
                Tenses.fr.Imparfait: [],
                Tenses.fr.PlusQueParfait: [],
            },
            Moods.fr.Conditionnel: {Tenses.fr.Présent: [], Tenses.fr.Passé: []},
            Moods.fr.Imperatif: {
                Tenses.fr.ImperatifPrésent: [],
                Tenses.fr.ImperatifPassé: [],
            },
            Moods.fr.Infinitif: {Tenses.fr.Passé: []},
            Moods.fr.Participe: {
                Tenses.fr.ParticipePresent: [],
                Tenses.fr.ParticipePassé: [],
            },
        }
        for infinitive in (
            "assavoir",
            "condouloir",
            "courre",
            "ester",
            "malfaire",
            "méfaire",
            "quérir",
            "ravoir",
            "se condouloir",
        )
    },
    **{
        infinitive: {
            Moods.fr.Indicatif: {
                Tenses.fr.Présent: [],
                Tenses.fr.PasséComposé: [],
                Tenses.fr.Imparfait: [],
                Tenses.fr.PlusQueParfait: [],
                Tenses.fr.PasséSimple: [],
                Tenses.fr.PasséAntérieur: [],
                Tenses.fr.FuturSimple: [],
                Tenses.fr.FuturAntérieur: [],
            },
            Moods.fr.Subjonctif: {
                Tenses.fr.Présent: [],
                Tenses.fr.Passé: [],
                Tenses.fr.Imparfait: [],
                Tenses.fr.PlusQueParfait: [],
            },
            Moods.fr.Conditionnel: {Tenses.fr.Présent: [], Tenses.fr.Passé: []},
            Moods.fr.Imperatif: {
                Tenses.fr.ImperatifPrésent: [],
                Tenses.fr.ImperatifPassé: [],
            },
            Moods.fr.Participe: {Tenses.fr.ParticipePresent: []},
        }
        for infinitive in ("férir", "forclore", "issir", "occire", "tistre")
    },
    "abstraire": {
        Moods.fr.Indicatif: {
            Tenses.fr.PasséSimple: [],
            Tenses.fr.PasséAntérieur: [],
        },
        Moods.fr.Subjonctif: {
            Tenses.fr.Imparfait: [],
            Tenses.fr.PlusQueParfait: [],
        },
    },
    "accroire": {
        Moods.fr.Indicatif: {
            Tenses.fr.Présent: [],
            Tenses.fr.PasséComposé: [],
            Tenses.fr.Imparfait: [],
            Tenses.fr.PlusQueParfait: [],
            Tenses.fr.PasséSimple: [],
            Tenses.fr.PasséAntérieur: [],
            Tenses.fr.FuturSimple: [],
            Tenses.fr.FuturAntérieur: [],
        },
        Moods.fr.Conditionnel: {
            Tenses.fr.Présent: [],
            Tenses.fr.Passé: [],
        },
        Moods.fr.Subjonctif: {
            Tenses.fr.Présent: [],
            Tenses.fr.Passé: [],
            Tenses.fr.Imparfait: [],
            Tenses.fr.PlusQueParfait: [],
        },
        Moods.fr.Imperatif: {
            Tenses.fr.ImperatifPrésent: [],
            Tenses.fr.ImperatifPassé: [],
        },
        Moods.fr.Participe: {
            Tenses.fr.ParticipePresent: [],
            Tenses.fr.ParticipePassé: [],
        },
    },
    "advenir": {
        Moods.fr.Imperatif: {
            Tenses.fr.ImperatifPrésent: [],
            Tenses.fr.ImperatifPassé: [],
        },
    },
    "avenir": {
        Moods.fr.Indicatif: {
            Tenses.fr.Présent: [],
            Tenses.fr.PasséComposé: [],
            Tenses.fr.Imparfait: [],
            Tenses.fr.PlusQueParfait: [],
            Tenses.fr.PasséSimple: [],
            Tenses.fr.PasséAntérieur: [],
            Tenses.fr.FuturSimple: [],
            Tenses.fr.FuturAntérieur: [],
        },
        Moods.fr.Subjonctif: {
            Tenses.fr.Présent: [],
            Tenses.fr.Passé: [],
            Tenses.fr.Imparfait: [],
            Tenses.fr.PlusQueParfait: [],
        },
        Moods.fr.Conditionnel: {Tenses.fr.Présent: [], Tenses.fr.Passé: []},
        Moods.fr.Imperatif: {
            Tenses.fr.ImperatifPrésent: [],
            Tenses.fr.ImperatifPassé: [],
        },
        Moods.fr.Infinitif: {Tenses.fr.Passé: []},
        Moods.fr.Participe: {Tenses.fr.ParticipePassé: []},
    },
    "braire": {
        Moods.fr.Indicatif: {Tenses.fr.PasséSimple: []},
        Moods.fr.Subjonctif: {Tenses.fr.Imparfait: []},
    },
    "bruire": {
        Moods.fr.Indicatif: {
            Tenses.fr.Présent: [("3", "s"), ("3", "p")],
            Tenses.fr.Imparfait: [("3", "s"), ("3", "p")],
            Tenses.fr.PasséSimple: [],
        },
        Moods.fr.Subjonctif: {
            Tenses.fr.Présent: [("3", "s"), ("3", "p")],
            Tenses.fr.Imparfait: [],
        },
        Moods.fr.Imperatif: {
            Tenses.fr.ImperatifPrésent: [],
            Tenses.fr.ImperatifPassé: [],
        },
    },
    "chaloir": {
        Moods.fr.Indicatif: {
            Tenses.fr.Présent: [("3", "s")],
            Tenses.fr.PasséComposé: [],
            Tenses.fr.Imparfait: [],
            Tenses.fr.PlusQueParfait: [],
            Tenses.fr.PasséSimple: [],
            Tenses.fr.PasséAntérieur: [],
            Tenses.fr.FuturSimple: [],
            Tenses.fr.FuturAntérieur: [],
        },
        Moods.fr.Subjonctif: {
            Tenses.fr.Présent: [],
            Tenses.fr.Passé: [],
            Tenses.fr.Imparfait: [],
            Tenses.fr.PlusQueParfait: [],
        },
        Moods.fr.Conditionnel: {Tenses.fr.Présent: [], Tenses.fr.Passé: []},
        Moods.fr.Imperatif: {
            Tenses.fr.ImperatifPrésent: [],
            Tenses.fr.ImperatifPassé: [],
        },
        Moods.fr.Infinitif: {Tenses.fr.Passé: []},
        Moods.fr.Participe: {
            Tenses.fr.ParticipePresent: [],
            Tenses.fr.ParticipePassé: [],
        },
    },
    "choir": {
        Moods.fr.Indicatif: {Tenses.fr.Imparfait: []},
        Moods.fr.Subjonctif: {Tenses.fr.Présent: []},
        Moods.fr.Imperatif: {Tenses.fr.ImperatifPrésent: []},
        Moods.fr.Participe: {Tenses.fr.ParticipePresent: []},
    },
    "clore": {
        Moods.fr.Indicatif: {
            Tenses.fr.Présent: [("1", "s"), ("2", "s"), ("3", "s"), ("3", "p")],
            Tenses.fr.Imparfait: [],
            Tenses.fr.PasséSimple: [],
        },
        Moods.fr.Subjonctif: {Tenses.fr.Imparfait: []},
        Moods.fr.Imperatif: {Tenses.fr.ImperatifPrésent: [("2", "s")]},
    },
    "comparoir": {
        Moods.fr.Indicatif: {
            Tenses.fr.Présent: [],
            Tenses.fr.PasséComposé: [],
            Tenses.fr.Imparfait: [],
            Tenses.fr.PlusQueParfait: [],
            Tenses.fr.PasséSimple: [],
            Tenses.fr.PasséAntérieur: [],
            Tenses.fr.FuturSimple: [],
            Tenses.fr.FuturAntérieur: [],
        },
        Moods.fr.Subjonctif: {
            Tenses.fr.Présent: [],
            Tenses.fr.Passé: [],
            Tenses.fr.Imparfait: [],
            Tenses.fr.PlusQueParfait: [],
        },
        Moods.fr.Conditionnel: {Tenses.fr.Présent: [], Tenses.fr.Passé: []},
        Moods.fr.Imperatif: {
            Tenses.fr.ImperatifPrésent: [],
            Tenses.fr.ImperatifPassé: [],
        },
    },
    "déchoir": {
        Moods.fr.Indicatif: {Tenses.fr.Imparfait: []},
        Moods.fr.Imperatif: {Tenses.fr.ImperatifPrésent: []},
        Moods.fr.Participe: {Tenses.fr.ParticipePresent: []},
    },
    "déclore": {
        Moods.fr.Indicatif: {
            Tenses.fr.Présent: [("1", "s"), ("2", "s"), ("3", "s"), ("3", "p")],
            Tenses.fr.Imparfait: [],
            Tenses.fr.PasséSimple: [],
        },
        Moods.fr.Subjonctif: {Tenses.fr.Imparfait: []},
        Moods.fr.Imperatif: {Tenses.fr.ImperatifPrésent: [("2", "s")]},
    },
    "distraire": {
        Moods.fr.Indicatif: {Tenses.fr.PasséSimple: []},
        Moods.fr.Subjonctif: {Tenses.fr.Imparfait: []},
    },
    "échoir": {
        Moods.fr.Indicatif: {
            Tenses.fr.Présent: [("3", "s"), ("3", "p")],
            Tenses.fr.PasséComposé: [("3", "s"), ("3", "p")],
            Tenses.fr.Imparfait: [("3", "s"), ("3", "p")],
            Tenses.fr.PlusQueParfait: [("3", "s"), ("3", "p")],
            Tenses.fr.PasséSimple: [("3", "s"), ("3", "p")],
            Tenses.fr.PasséAntérieur: [("3", "s"), ("3", "p")],
            Tenses.fr.FuturSimple: [("3", "s"), ("3", "p")],
            Tenses.fr.FuturAntérieur: [("3", "s"), ("3", "p")],
        },
        Moods.fr.Subjonctif: {
            Tenses.fr.Présent: [("3", "s"), ("3", "p")],
            Tenses.fr.Passé: [("3", "s"), ("3", "p")],
            Tenses.fr.Imparfait: [("3", "s"), ("3", "p")],
            Tenses.fr.PlusQueParfait: [("3", "s"), ("3", "p")],
        },
        Moods.fr.Conditionnel: {
            Tenses.fr.Présent: [("3", "s"), ("3", "p")],
            Tenses.fr.Passé: [("3", "s"), ("3", "p")],
        },
        Moods.fr.Imperatif: {
            Tenses.fr.ImperatifPrésent: [],
            Tenses.fr.ImperatifPassé: [],
        },
    },
    "éclore": {
        Moods.fr.Indicatif: {
            Tenses.fr.Présent: [("1", "s"), ("2", "s"), ("3", "s"), ("3", "p")],
            Tenses.fr.Imparfait: [],
            Tenses.fr.PasséSimple: [],
        },
        Moods.fr.Subjonctif: {Tenses.fr.Imparfait: []},
        Moods.fr.Imperatif: {Tenses.fr.ImperatifPrésent: [("2", "s")]},
    },
    "embatre": {
        Moods.fr.Indicatif: {
            Tenses.fr.PasséSimple: [],
            Tenses.fr.PasséAntérieur: [],
        },
        Moods.fr.Subjonctif: {
            Tenses.fr.Imparfait: [],
            Tenses.fr.PlusQueParfait: [],
        },
    },
    "enclore": {
        Moods.fr.Indicatif: {
            Tenses.fr.Imparfait: [],
            Tenses.fr.PasséSimple: [],
        },
        Moods.fr.Subjonctif: {Tenses.fr.Imparfait: []},
    },
    "extraire": {
        Moods.fr.Indicatif: {Tenses.fr.PasséSimple: []},
        Moods.fr.Subjonctif: {Tenses.fr.Imparfait: []},
    },
    "faillir": {
        Moods.fr.Imperatif: {
            Tenses.fr.ImperatifPrésent: [],
            Tenses.fr.ImperatifPassé: [],
        },
    },
    "falloir": {
        Moods.fr.Indicatif: {
            Tenses.fr.Présent: [("3", "s")],
            Tenses.fr.PasséComposé: [("3", "s")],
            Tenses.fr.Imparfait: [("3", "s")],
            Tenses.fr.PlusQueParfait: [("3", "s")],
            Tenses.fr.PasséSimple: [("3", "s")],
            Tenses.fr.PasséAntérieur: [("3", "s")],
            Tenses.fr.FuturSimple: [("3", "s")],
            Tenses.fr.FuturAntérieur: [("3", "s")],
        },
        Moods.fr.Subjonctif: {
            Tenses.fr.Présent: [("3", "s")],
            Tenses.fr.Passé: [("3", "s")],
            Tenses.fr.Imparfait: [("3", "s")],
            Tenses.fr.PlusQueParfait: [("3", "s")],
        },
        Moods.fr.Conditionnel: {
            Tenses.fr.Présent: [("3", "s")],
            Tenses.fr.Passé: [("3", "s")],
        },
        Moods.fr.Imperatif: {
            Tenses.fr.ImperatifPrésent: [],
            Tenses.fr.ImperatifPassé: [],
        },
    },
    "forfaire": {
        Moods.fr.Indicatif: {
            Tenses.fr.Présent: [],
            Tenses.fr.Imparfait: [],
            Tenses.fr.PasséSimple: [],
            Tenses.fr.FuturSimple: [],
        },
        Moods.fr.Subjonctif: {
            Tenses.fr.Présent: [],
            Tenses.fr.Imparfait: [],
        },
        Moods.fr.Conditionnel: {Tenses.fr.Présent: []},
        Moods.fr.Imperatif: {Tenses.fr.ImperatifPrésent: []},
        Moods.fr.Participe: {Tenses.fr.ParticipePresent: []},
    },
    "frire": {
        Moods.fr.Indicatif: {
            Tenses.fr.Présent: [("1", "s"), ("2", "s"), ("3", "s")],
            Tenses.fr.Imparfait: [],
            Tenses.fr.PasséSimple: [],
        },
        Moods.fr.Subjonctif: {
            Tenses.fr.Présent: [],
            Tenses.fr.Imparfait: [],
        },
        Moods.fr.Imperatif: {
            Tenses.fr.ImperatifPrésent: [("2", "s")],
        },
        Moods.fr.Participe: {
            Tenses.fr.ParticipePresent: [],
        },
    },
    "gésir": {
        Moods.fr.Indicatif: {
            Tenses.fr.FuturSimple: [],
            Tenses.fr.PasséSimple: [],
            Tenses.fr.PasséComposé: [],
            Tenses.fr.PasséAntérieur: [],
            Tenses.fr.PlusQueParfait: [],
            Tenses.fr.FuturAntérieur: [],
        },
        Moods.fr.Subjonctif: {
            Tenses.fr.Présent: [],
            Tenses.fr.Imparfait: [],
            Tenses.fr.Passé: [],
            Tenses.fr.PlusQueParfait: [],
        },
        Moods.fr.Conditionnel: {
            Tenses.fr.Présent: [],
            Tenses.fr.Passé: [],
        },
        Moods.fr.Imperatif: {
            Tenses.fr.ImperatifPrésent: [],
            Tenses.fr.ImperatifPassé: [],
        },
        Moods.fr.Infinitif: {
            Tenses.fr.Passé: [],
        },
        Moods.fr.Participe: {
            Tenses.fr.ParticipePassé: [],
        },
    },
    "impartir": {
        Moods.fr.Indicatif: {
            Tenses.fr.Imparfait: [],
            Tenses.fr.PasséSimple: [],
            Tenses.fr.FuturSimple: [],
        },
        Moods.fr.Subjonctif: {
            Tenses.fr.Présent: [],
            Tenses.fr.Imparfait: [],
        },
        Moods.fr.Conditionnel: {Tenses.fr.Présent: []},
        Moods.fr.Imperatif: {Tenses.fr.ImperatifPrésent: []},
    },
    "incomber": {
        Moods.fr.Imperatif: {
            Tenses.fr.ImperatifPrésent: [],
            Tenses.fr.ImperatifPassé: [],
        },
    },
    "messeoir": {
        Moods.fr.Indicatif: {
            Tenses.fr.Présent: [("3", "s"), ("3", "p")],
            Tenses.fr.PasséComposé: [],
            Tenses.fr.Imparfait: [("3", "s"), ("3", "p")],
            Tenses.fr.PlusQueParfait: [],
            Tenses.fr.PasséSimple: [],
            Tenses.fr.PasséAntérieur: [],
            Tenses.fr.FuturSimple: [("3", "s"), ("3", "p")],
            Tenses.fr.FuturAntérieur: [],
        },
        Moods.fr.Subjonctif: {
            Tenses.fr.Présent: [("3", "s"), ("3", "p")],
            Tenses.fr.Passé: [],
            Tenses.fr.Imparfait: [],
            Tenses.fr.PlusQueParfait: [],
        },
        Moods.fr.Conditionnel: {
            Tenses.fr.Présent: [("3", "s"), ("3", "p")],
            Tenses.fr.Passé: [],
        },
        Moods.fr.Imperatif: {
            Tenses.fr.ImperatifPrésent: [],
            Tenses.fr.ImperatifPassé: [],
        },
    },
    "neiger": {
        Moods.fr.Imperatif: {
            Tenses.fr.ImperatifPrésent: [],
            Tenses.fr.ImperatifPassé: [],
        },
    },
    "pleuvoir": {
        Moods.fr.Imperatif: {
            Tenses.fr.ImperatifPrésent: [],
            Tenses.fr.ImperatifPassé: [],
        },
    },
    "paître": {
        Moods.fr.Indicatif: {
            Tenses.fr.PasséComposé: [],
            Tenses.fr.PlusQueParfait: [],
            Tenses.fr.PasséSimple: [],
            Tenses.fr.PasséAntérieur: [],
            Tenses.fr.FuturAntérieur: [],
        },
        Moods.fr.Subjonctif: {
            Tenses.fr.Passé: [],
            Tenses.fr.Imparfait: [],
            Tenses.fr.PlusQueParfait: [],
        },
        Moods.fr.Conditionnel: {Tenses.fr.Passé: []},
        Moods.fr.Imperatif: {Tenses.fr.ImperatifPassé: []},
    },
    "poindre": {
        Moods.fr.Indicatif: {
            Tenses.fr.Présent: [("3", "s"), ("3", "p")],
            Tenses.fr.PasséComposé: [("3", "s"), ("3", "p")],
            Tenses.fr.Imparfait: [("3", "s"), ("3", "p")],
            Tenses.fr.PlusQueParfait: [("3", "s"), ("3", "p")],
            Tenses.fr.PasséSimple: [],
            Tenses.fr.PasséAntérieur: [],
            Tenses.fr.FuturSimple: [("3", "s"), ("3", "p")],
            Tenses.fr.FuturAntérieur: [("3", "s"), ("3", "p")],
        },
        Moods.fr.Subjonctif: {
            Tenses.fr.Présent: [],
            Tenses.fr.Passé: [],
            Tenses.fr.Imparfait: [],
            Tenses.fr.PlusQueParfait: [],
        },
        Moods.fr.Conditionnel: {Tenses.fr.Présent: [], Tenses.fr.Passé: []},
        Moods.fr.Imperatif: {
            Tenses.fr.ImperatifPrésent: [],
            Tenses.fr.ImperatifPassé: [],
        },
    },
    "reclore": {
        Moods.fr.Indicatif: {
            Tenses.fr.Présent: [("1", "s"), ("2", "s"), ("3", "s"), ("3", "p")],
            Tenses.fr.Imparfait: [],
            Tenses.fr.PasséSimple: [],
        },
        Moods.fr.Subjonctif: {Tenses.fr.Imparfait: []},
        Moods.fr.Imperatif: {Tenses.fr.ImperatifPrésent: [("2", "s")]},
    },
    "revaloir": {
        Moods.fr.Indicatif: {
            Tenses.fr.Présent: [],
            Tenses.fr.PasséComposé: [],
            Tenses.fr.Imparfait: [],
            Tenses.fr.PlusQueParfait: [],
            Tenses.fr.PasséSimple: [],
            Tenses.fr.PasséAntérieur: [],
        },
        Moods.fr.Subjonctif: {
            Tenses.fr.Présent: [],
            Tenses.fr.Passé: [],
            Tenses.fr.Imparfait: [],
            Tenses.fr.PlusQueParfait: [],
        },
        Moods.fr.Imperatif: {
            Tenses.fr.ImperatifPrésent: [],
            Tenses.fr.ImperatifPassé: [],
        },
    },
    "seoir": {
        Moods.fr.Indicatif: {
            Tenses.fr.Présent: [("3", "s"), ("3", "p")],
            Tenses.fr.PasséComposé: [],
            Tenses.fr.Imparfait: [("3", "s"), ("3", "p")],
            Tenses.fr.PlusQueParfait: [],
            Tenses.fr.PasséSimple: [],
            Tenses.fr.PasséAntérieur: [],
            Tenses.fr.FuturSimple: [("3", "s"), ("3", "p")],
            Tenses.fr.FuturAntérieur: [],
        },
        Moods.fr.Subjonctif: {
            Tenses.fr.Présent: [("3", "s"), ("3", "p")],
            Tenses.fr.Passé: [],
            Tenses.fr.Imparfait: [],
            Tenses.fr.PlusQueParfait: [],
        },
        Moods.fr.Conditionnel: {
            Tenses.fr.Présent: [("3", "s"), ("3", "p")],
            Tenses.fr.Passé: [],
        },
        Moods.fr.Imperatif: {
            Tenses.fr.ImperatifPrésent: [],
            Tenses.fr.ImperatifPassé: [],
        },
    },
    "sourdre": {
        Moods.fr.Indicatif: {
            Tenses.fr.Présent: [("3", "s"), ("3", "p")],
            Tenses.fr.PasséComposé: [],
            Tenses.fr.Imparfait: [("3", "s"), ("3", "p")],
            Tenses.fr.PlusQueParfait: [],
            Tenses.fr.PasséSimple: [],
            Tenses.fr.PasséAntérieur: [],
            Tenses.fr.FuturSimple: [],
            Tenses.fr.FuturAntérieur: [],
        },
        Moods.fr.Subjonctif: {
            Tenses.fr.Présent: [],
            Tenses.fr.Passé: [],
            Tenses.fr.Imparfait: [],
            Tenses.fr.PlusQueParfait: [],
        },
        Moods.fr.Conditionnel: {Tenses.fr.Présent: [], Tenses.fr.Passé: []},
        Moods.fr.Imperatif: {
            Tenses.fr.ImperatifPrésent: [],
            Tenses.fr.ImperatifPassé: [],
        },
        Moods.fr.Infinitif: {Tenses.fr.Passé: []},
        Moods.fr.Participe: {
            Tenses.fr.ParticipePresent: [],
            Tenses.fr.ParticipePassé: [],
        },
    },
    "soustraire": {
        Moods.fr.Indicatif: {Tenses.fr.PasséSimple: []},
        Moods.fr.Subjonctif: {Tenses.fr.Imparfait: []},
    },
    "traire": {
        Moods.fr.Indicatif: {Tenses.fr.PasséSimple: []},
        Moods.fr.Subjonctif: {Tenses.fr.Imparfait: []},
    },
    "venter": {
        Moods.fr.Imperatif: {
            Tenses.fr.ImperatifPrésent: [],
            Tenses.fr.ImperatifPassé: [],
        },
    },
}


class InflectorFr(Inflector):

    # public:

    def __init__(
        self, lang_specific_options: Optional[LangSpecificOptions] = None
    ) -> None:
        super(InflectorFr, self).__init__()

    def get_lang(self) -> LangCodeISO639_1:
        return LangCodeISO639_1.fr

    def get_defective_tenses(
        self, infinitive: str, mood: Mood, is_reflexive: bool = False
    ) -> dict[Tense, list[tuple[str, str]]]:
        if is_reflexive:
            reflexive = DEFECTIVE_VERBS.get(self.add_reflexive_pronoun(infinitive))
            if reflexive is not None:
                return reflexive.get(mood, {})
        return DEFECTIVE_VERBS.get(infinitive, {}).get(mood, {})

    def get_verbs_that_start_with(self, query: str, max_results: int) -> list[str]:
        query = query.lower()
        is_reflexive, query = self.split_reflexive(query)
        matches = self._verbs.get_verbs_that_start_with(query, max_results)
        if is_reflexive:
            matches = [
                self.add_reflexive_pronoun(m)
                for m in matches
                if self.verb_can_be_reflexive(m)
            ]
        return matches

    def verb_can_be_reflexive(self, infinitive: str) -> bool:
        return (
            not self.private_is_impersonal_verb(infinitive)
            and infinitive
            not in VERBS_THAT_CANNOT_BE_REFLEXIVE_OTHER_THAN_IMPERSONAL_VERBS
        )

    def split_reflexive(self, infinitive: str) -> Tuple[bool, str]:
        """
        "se raser" => (True, "raser")
        "s'habiller" => (True, "habiller")
        "parler" => (False, "parler")
        """
        is_reflexive = False
        if infinitive.startswith("se "):
            is_reflexive = True
            infinitive = infinitive[3:]
        elif infinitive.startswith("s'"):
            is_reflexive = True
            infinitive = infinitive[2:]
        return is_reflexive, infinitive

    def add_reflexive_pronoun(self, s: str) -> str:
        if string_utils.starts_with_vowel(s, h_is_vowel=True):
            return "s'" + s
        else:
            return "se " + s

    def add_subjunctive_relative_pronoun(
        self, s: str, tense: Tense | str | None
    ) -> str:
        if string_utils.starts_with_vowel(s, h_is_vowel=True):
            return "qu'" + s
        else:
            return "que " + s

    def get_pronoun_gender(self, pronoun: Pronoun) -> Optional[Gender]:
        if pronoun in (Pronouns.fr.elle, Pronouns.fr.elles):
            return Gender.f
        elif pronoun in (Pronouns.fr.il, Pronouns.fr.ils):
            return Gender.m
        return None

    def get_pronouns(
        self,
        person: Optional[Person] = None,
        number: Optional[Number] = None,
        gender: Optional[Gender] = None,
        imperative: bool = False,
    ) -> list[Pronoun]:
        """
        Returns a list of all pronouns matching the provided filters,
        in the typical order, with the default pronoun first.
        E.g. Person.Second, Number.Singular => ["tú", "vos"]
        """
        ret: list[Pronoun] = []
        if (person is None or person == Person.First) and (
            number is None or number == Number.Singular
        ):
            p = Pronouns.fr.je
            ret.append(p)
        if (person is None or person == Person.Second) and (
            number is None or number == Number.Singular
        ):
            p = Pronouns.fr.tu
            ret.append(p)
        if (person is None or person == Person.Third) and (
            number is None or number == Number.Singular
        ):
            pronouns = [Pronouns.fr.il, Pronouns.fr.elle, Pronouns.fr.on]
            if gender is not None:
                if gender == Gender.m:
                    pronouns = [Pronouns.fr.il]
                else:
                    pronouns = [Pronouns.fr.elle]
            ret.extend(pronouns)
        if (person is None or person == Person.First) and (
            number is None or number == Number.Plural
        ):
            p = Pronouns.fr.nous
            ret.append(p)
        if (person is None or person == Person.Second) and (
            number is None or number == Number.Plural
        ):
            p = Pronouns.fr.vous
            ret.append(p)
        if (person is None or person == Person.Third) and (
            number is None or number == Number.Plural
        ):
            pronouns = [Pronouns.fr.ils, Pronouns.fr.elles]
            if gender is not None:
                if gender == Gender.m:
                    pronouns = [Pronouns.fr.ils]
                else:
                    pronouns = [Pronouns.fr.elles]
            ret.extend(pronouns)
        return ret

    def make_pronoun_reflexive(self, pronoun: Pronoun) -> str:
        if pronoun == Pronouns.fr.je:
            return pronoun + " me"
        elif pronoun == Pronouns.fr.tu:
            return pronoun + " te"
        elif pronoun == Pronouns.fr.vous:
            return pronoun + " vous"
        elif pronoun == Pronouns.fr.nous:
            return pronoun + " nous"
        else:
            return pronoun + " se"

    def get_tenses_conjugated_without_pronouns(self) -> list[Tense]:
        return [
            Tenses.fr.InfinitifPrésent,
            Tenses.fr.ParticipePresent,
            Tenses.fr.ImperatifPrésent,
            Tenses.fr.ImperatifPassé,
            Tenses.fr.ParticipePassé,
        ]

    def get_auxiliary_verb(
        self,
        co: ConjugationObjects,
        mood: Mood,
        tense: Tense,
    ) -> str:
        ret = "avoir"
        if co.verb.infinitive in VERBS_CONJUGATED_WITH_ETRE or co.is_reflexive:
            ret = "être"
        return ret

    def is_auxiliary_verb_inflected(self, auxiliary_verb: str) -> bool:
        return auxiliary_verb == "être"

    def get_infinitive_mood(self) -> Mood:
        return Moods.fr.Infinitif

    def get_imperative_mood(self) -> Mood:
        return Moods.fr.Imperatif

    def get_indicative_mood(self) -> Mood:
        return Moods.fr.Indicatif

    def get_subjunctive_mood(self) -> Mood:
        return Moods.fr.Subjonctif

    def get_conditional_mood(self) -> Mood:
        return Moods.fr.Conditionnel

    def get_participle_mood(self) -> Mood:
        return Moods.fr.Participe

    def get_participle_tense(self) -> Tense:
        return Tenses.fr.ParticipePassé

    def combine_pronoun_and_conj(
        self,
        pronoun: str,
        conj: str,
        mood: Optional[Mood] = None,
        tense: Optional[Tense] = None,
        reflexive: bool = False,
        aspirate_h: bool = False,
    ) -> str:
        """
        Combine the pronoun with the verb conjugation.
        E.g. "je" + "mange" = "je mange"
        E.g. "elle" + "a " = "elle a"
        E.g. "je" + "ai" = "j'ai"
        E.g. "je me" + "habille" = "je m'habille"
        E.g. "tu te" + "habilles" = "tu t'habilles"
        E.g. "il se" = "habille" = "il s'habille"
        E.g. "ils se" + "étaient" = "ils s'étaient
        """
        ret = ""
        if (
            pronoun != "elle" and pronoun.endswith("e")
        ) and string_utils.starts_with_vowel(
            conj, h_is_vowel=not (aspirate_h and conj.lower().startswith("h"))
        ):
            ret += pronoun[:-1] + "'"
        else:
            ret += pronoun + " "
        ret += conj
        return ret

    def add_present_participle_if_applicable(
        self, s: str, is_reflexive: bool, tense: Tense
    ) -> str:
        ret = s
        if is_reflexive and tense == self.get_participle_tense():
            ret += "étant "
        return ret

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
        if is_reflexive:
            if mood != Moods.fr.Imperatif:
                s = self.add_reflexive_pronoun(s)
            else:
                s += self._get_pronoun_suffix(person, number, gender)
        return s

    def compound_conjugation_not_applicable(
        self, is_reflexive: bool, mood: Mood, aux_tense: Tense
    ) -> bool:
        return (
            is_reflexive
            and mood == Moods.fr.Imperatif
            and aux_tense == Tenses.fr.ImperatifPrésent
        )

    def get_compound_conjugations_aux_verb_map(
        self,
    ) -> dict[Mood, dict[Tense, Tuple[Mood, Tense]]]:
        """
        compound conjugations are formed using an auxiliary
        verb (aka helping verb)
        this method returns a Dictionary mapping of
        [compound-mood][compound-tense] to (aux-verb-mood, aux-verb-tense)
        """
        return {
            Moods.fr.Indicatif: {
                Tenses.fr.PasséComposé: (Moods.fr.Indicatif, Tenses.fr.Présent),
                Tenses.fr.PlusQueParfait: (Moods.fr.Indicatif, Tenses.fr.Imparfait),
                Tenses.fr.FuturAntérieur: (Moods.fr.Indicatif, Tenses.fr.FuturSimple),
                Tenses.fr.PasséAntérieur: (Moods.fr.Indicatif, Tenses.fr.PasséSimple),
            },
            Moods.fr.Subjonctif: {
                Tenses.fr.Passé: (Moods.fr.Subjonctif, Tenses.fr.Présent),
                Tenses.fr.PlusQueParfait: (Moods.fr.Subjonctif, Tenses.fr.Imparfait),
            },
            Moods.fr.Conditionnel: {
                Tenses.fr.Passé: (Moods.fr.Conditionnel, Tenses.fr.Présent)
            },
            Moods.fr.Imperatif: {
                Tenses.fr.ImperatifPassé: (
                    Moods.fr.Imperatif,
                    Tenses.fr.ImperatifPrésent,
                )
            },
        }

    # private:

    def _get_pronoun_suffix(
        self,
        person: Person,
        number: Number,
        gender: Gender = Gender.m,
        imperative: bool = True,
    ) -> str:
        return "-" + self.get_pronouns(person, number, gender)[0].replace("tu", "toi")

    def private_is_impersonal_verb(self, infinitive: str) -> bool:
        verb = self.find_verb_by_infinitive(infinitive)
        template = self.find_template(verb.template)
        person_endings = (
            template.mood_templates[Moods.fr.Indicatif]
            .tense_templates[Tenses.fr.Présent]
            .person_endings
        )
        return bool(person_endings) and all(
            pe.person == Person.Third for pe in person_endings
        )
