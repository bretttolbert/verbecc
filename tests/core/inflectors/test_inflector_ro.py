# pyright: reportPrivateUsage=false

import pytest

from typing import Generator

from verbecc.core.conjugator.complete_conjugator import CompleteConjugator
from verbecc.core.conjugator.mood_conjugator import MoodConjugator
from verbecc.core.conjugator.tense_conjugator import TenseConjugator
from verbecc.core.defs.types.conjugation import Conjugation
from verbecc.core.defs.types.conjugation import TenseConjugation
from verbecc.core.defs.types.gender import Gender
from verbecc.core.defs.types.lang_code import LangCodeISO639_1 as Lang
from verbecc.core.defs.types.mood import Moods
from verbecc.core.defs.types.mood import Mood
from verbecc.core.defs.types.number import Number
from verbecc.core.defs.types.person import Person
from verbecc.core.defs.types.tense import Tenses
from verbecc.core.defs.types.tense import Tense
from verbecc.core.defs.types.pronoun import Pronouns


@pytest.fixture(scope="module")
def ccg() -> Generator[CompleteConjugator, None, None]:
    # Setup
    ccg = CompleteConjugator(lang=Lang.ro)
    yield ccg
    # Teardown


@pytest.fixture(scope="module")
def mcg():
    mcg = MoodConjugator(lang=Lang.ro)
    yield mcg


@pytest.fixture(scope="module")
def tcg():
    tcg = TenseConjugator(lang=Lang.ro)
    yield tcg


def test_all_verbs_have_templates(ccg: CompleteConjugator):
    verbs = ccg.get_verbs()
    template_names = ccg.get_template_names()
    missing_templates: set[str] = set()
    for verb in verbs:
        if verb.template not in template_names:
            missing_templates.add(verb.template)
    assert len(missing_templates) == 0


@pytest.mark.parametrize(
    "infinitive,form",
    [("rade", "razi"), ("pasa", "pasezi"), ("comanda", "comanzi"), ("râde", "râzi")],
)
@pytest.mark.parametrize(
    "mood,tense,prefix",
    [
        (Moods.ro.Indicativ, Tenses.ro.Prezent, "tu "),
        (Moods.ro.Conjunctiv, Tenses.ro.Prezent, "tu să "),
        (Moods.ro.Indicativ, Tenses.ro.Viitor1Popular, "tu o să "),
    ],
)
def test_diacritic_pairs_second_person(
    ccg: CompleteConjugator, infinitive: str, form: str, mood: Mood, tense: Tense, prefix: str
):
    result = ccg.conjugate_mood_tense(infinitive, mood, tense)
    assert result[1][0] == prefix + form


@pytest.mark.parametrize(
    "infinitive,present,participle",
    [
        (
            "râde",
            ["eu râd", "tu râzi", "el râde", "ea râde", "noi râdem", "voi râdeţi", "ei râd", "ele râd"],
            "râs",
        ),
        ("păsa", ["-", "-", "el pasă", "ea pasă", "-", "-", "-", "-"], "păsat"),
        (
            "comânda",
            ["eu comând", "tu comânzi", "el comândă", "ea comândă",
             "noi comândăm", "voi comândaţi", "ei comândă", "ele comândă"],
            "comândat",
        ),
        (
            "dogorî",
            ["eu dogoresc", "tu dogorești", "el dogorește", "ea dogorește",
             "noi dogorim", "voi dogoriţi", "ei dogoresc", "ele dogoresc"],
            "dogorit",
        ),
        (
            "horî",
            ["eu horesc", "tu horești", "el horește", "ea horește",
             "noi horim", "voi horiţi", "ei horesc", "ele horesc"],
            "horit",
        ),
    ],
)
def test_diacritic_infinitives(
    ccg: CompleteConjugator, infinitive: str, present: list[str], participle: str
):
    assert ccg.conjugate(infinitive)
    result = ccg.conjugate_mood_tense(infinitive, Moods.ro.Indicativ, Tenses.ro.Prezent)
    assert [c[0] for c in result] == present
    result = ccg.conjugate_mood_tense(infinitive, Moods.ro.Participiu, Tenses.ro.Participiu)
    assert result[0][0] == participle


@pytest.mark.parametrize(
    "mood,tense,expected",
    [
        (Moods.ro.Indicativ, Tenses.ro.Prezent, [
            ("eu dogoresc", "eu dogorăsc"), ("tu dogorești", "tu dogorăști"),
            ("el dogorește", "el dogorăște"), ("ea dogorește", "ea dogorăște"),
            ("noi dogorim", "noi dogorâm"), ("voi dogoriţi", "voi dogorâţi"),
            ("ei dogoresc", "ei dogorăsc"), ("ele dogoresc", "ele dogorăsc"),
        ]),
        (Moods.ro.Indicativ, Tenses.ro.Imperfect, [
            ("eu dogoream", "eu dogoram"), ("tu dogoreai", "tu dogorai"),
            ("el dogorea", "el dogora"), ("ea dogorea", "ea dogora"),
            ("noi dogoream", "noi dogoram"), ("voi dogoreaţi", "voi dogoraţi"),
            ("ei dogoreau", "ei dogorau"), ("ele dogoreau", "ele dogorau"),
        ]),
        (Moods.ro.Indicativ, Tenses.ro.PerfectSimplu, [
            ("eu dogorâi",), ("tu dogorâși",), ("el dogorî",), ("ea dogorî",),
            ("noi dogorârăm",), ("voi dogorârăţi",), ("ei dogorâră",), ("ele dogorâră",),
        ]),
        (Moods.ro.Indicativ, Tenses.ro.MaiMultCaPerfect, [
            ("eu dogorisem", "eu dogorâsem"), ("tu dogoriseși", "tu dogorâseși"),
            ("el dogorise", "el dogorâse"), ("ea dogorise", "ea dogorâse"),
            ("noi dogoriserăm", "noi dogorâserăm"), ("voi dogoriserăţi", "voi dogorâserăţi"),
            ("ei dogoriseră", "ei dogorâseră"), ("ele dogoriseră", "ele dogorâseră"),
        ]),
        (Moods.ro.Conjunctiv, Tenses.ro.Prezent, [
            ("eu să dogoresc", "eu să dogorăsc"), ("tu să dogorești", "tu să dogorăști"),
            ("el să dogorească", "el să dogorască"), ("ea să dogorească", "ea să dogorască"),
            ("noi să dogorim", "noi să dogorâm"), ("voi să dogoriţi", "voi să dogorâţi"),
            ("ei să dogorească", "ei să dogorască"), ("ele să dogorească", "ele să dogorască"),
        ]),
        (Moods.ro.Imperativ, Tenses.ro.Imperativ, [
            ("dogorește", "dogorăște"), ("dogoriţi", "dogorâţi"),
        ]),
        (Moods.ro.Imperativ, Tenses.ro.Negativ, [
            ("nu dogorî",), ("nu dogoriţi", "nu dogorâţi"),
        ]),
        (Moods.ro.Gerunziu, Tenses.ro.Gerunziu, [("dogorind", "dogorând")]),
        (Moods.ro.Infinitiv, Tenses.ro.Lung, [("dogorâre",)]),
        (Moods.ro.Participiu, Tenses.ro.Participiu, [("dogorit", "dogorât")]),
    ],
)
def test_dogori_template_variants(
    ccg: CompleteConjugator, mood: Mood, tense: Tense, expected: list[tuple[str, ...]]
):
    assert [tuple(form) for form in ccg.conjugate_mood_tense("dogorî", mood, tense)] == expected


@pytest.mark.parametrize(
    "mood,tense,first_person",
    [
        (Moods.ro.Indicativ, Tenses.ro.PerfectCompus, "eu am"),
        (Moods.ro.Indicativ, Tenses.ro.Viitor2, "eu voi fi"),
        (Moods.ro.Indicativ, Tenses.ro.Viitor2Popular, "eu am să fi"),
        (Moods.ro.Conjunctiv, Tenses.ro.Perfect, "eu să fi"),
        (Moods.ro.Condițional, Tenses.ro.Perfect, "eu aş fi"),
    ],
)
def test_dogori_participle_variants_in_compound_tenses(
    ccg: CompleteConjugator, mood: Mood, tense: Tense, first_person: str
):
    forms = ccg.conjugate("dogorî")[mood][tense]
    assert list(forms[0]) == [f"{first_person} dogorit", f"{first_person} dogorât"]
    for form in forms:
        assert len(form) == 2
        assert form[0].endswith(" dogorit")
        assert form[1] == form[0].removesuffix("dogorit") + "dogorât"


def test_dogori_popular_future_variants(ccg: CompleteConjugator):
    forms = ccg.conjugate("dogorî")[Moods.ro.Indicativ][Tenses.ro.Viitor1Popular]
    assert list(forms[0]) == ["eu o să dogoresc", "eu o să dogorăsc"]
    assert list(forms[3]) == ["ea o să dogorească", "ea o să dogorască"]


@pytest.mark.parametrize(
    "mood,tense,expected",
    [
        (Moods.ro.Indicativ, Tenses.ro.Prezent, ["ei zuzuie", "ele zuzuie"]),
        (Moods.ro.Indicativ, Tenses.ro.Imperfect, ["ei zuzuiau", "ele zuzuiau"]),
        (Moods.ro.Indicativ, Tenses.ro.PerfectSimplu, ["ei zuzuiră", "ele zuzuiră"]),
        (Moods.ro.Indicativ, Tenses.ro.MaiMultCaPerfect, ["ei zuzuiseră", "ele zuzuiseră"]),
        (Moods.ro.Conjunctiv, Tenses.ro.Prezent, ["ei să zuzuie", "ele să zuzuie"]),
    ],
)
def test_zuzui_consensus_third_person_plural_forms(
    ccg: CompleteConjugator, mood: Mood, tense: Tense, expected: list[str]
):
    forms = ccg.conjugate_mood_tense("zuzui", mood, tense)
    assert [form[0] for form in forms[-2:]] == expected


def test_zuzui_consensus_long_infinitive(ccg: CompleteConjugator):
    forms = ccg.conjugate_mood_tense("zuzui", Moods.ro.Infinitiv, Tenses.ro.Lung)
    assert [form[0] for form in forms] == ["zuzuire"]


@pytest.mark.parametrize(
    "infinitive,expected",
    [("cosorî", "cosorâre"), ("amărî", "amărâre")],
)
def test_ur_î_template_long_infinitive(ccg: CompleteConjugator, infinitive: str, expected: str):
    forms = ccg.conjugate_mood_tense(infinitive, Moods.ro.Infinitiv, Tenses.ro.Lung)
    assert [tuple(form) for form in forms] == [(expected,)]


@pytest.mark.parametrize(
    "mood,tense,expected",
    [
        (Moods.ro.Indicativ, Tenses.ro.Prezent, "hidroplanează"),
        (Moods.ro.Indicativ, Tenses.ro.Imperfect, "hidroplanau"),
        (Moods.ro.Indicativ, Tenses.ro.PerfectSimplu, "hidroplanară"),
        (Moods.ro.Indicativ, Tenses.ro.MaiMultCaPerfect, "hidroplanaseră"),
        (Moods.ro.Conjunctiv, Tenses.ro.Prezent, "să hidroplaneze"),
    ],
)
def test_hidroplana_consensus_third_person_plural_forms(
    ccg: CompleteConjugator, mood: Mood, tense: Tense, expected: str
):
    forms = ccg.conjugate_mood_tense("hidroplana", mood, tense)
    assert [form[0] for form in forms[-2:]] == [f"ei {expected}", f"ele {expected}"]


def test_hidroplana_consensus_long_infinitive(ccg: CompleteConjugator):
    forms = ccg.conjugate_mood_tense("hidroplana", Moods.ro.Infinitiv, Tenses.ro.Lung)
    assert [form[0] for form in forms] == ["hidroplanare"]


@pytest.mark.parametrize(
    "infinitive,expected",
    [
        ("retrograda", "retrogradare"),
        ("dansa", "dansare"),
        ("coregrafia", "coregrafiere"),
        ("abrevia", "abreviere"),
    ],
)
def test_dans_a_long_infinitive(
    ccg: CompleteConjugator, infinitive: str, expected: str
):
    forms = ccg.conjugate_mood_tense(infinitive, Moods.ro.Infinitiv, Tenses.ro.Lung)
    assert [tuple(form) for form in forms] == [(expected,)]


@pytest.mark.parametrize(
    "infinitive",
    [
        "afla", "bosumfla", "consacra", "contempla", "continua", "dezumfla",
        "insufla", "intra", "izafla", "mustra", "reafla", "răsufla", "sufla",
        "umbla", "umfla", "urla",
    ],
)
def test_afla_a_long_infinitive(ccg: CompleteConjugator, infinitive: str):
    forms = ccg.conjugate_mood_tense(infinitive, Moods.ro.Infinitiv, Tenses.ro.Lung)
    assert [tuple(form) for form in forms] == [(infinitive.removesuffix("a") + "are",)]


@pytest.mark.parametrize(
    "infinitive,expected",
    [("educa", "educare"), ("abdica", "abdicare")],
)
def test_abdic_a_long_infinitive(
    ccg: CompleteConjugator, infinitive: str, expected: str
):
    forms = ccg.conjugate_mood_tense(infinitive, Moods.ro.Infinitiv, Tenses.ro.Lung)
    assert [tuple(form) for form in forms] == [(expected,)]


@pytest.mark.parametrize(
    "infinitive,expected",
    [("aboli", "abolire"), ("obârși", "obârșire")],
)
def test_fer_i_long_infinitive(
    ccg: CompleteConjugator, infinitive: str, expected: str
):
    forms = ccg.conjugate_mood_tense(infinitive, Moods.ro.Infinitiv, Tenses.ro.Lung)
    assert [tuple(form) for form in forms] == [(expected,)]


@pytest.mark.parametrize(
    "infinitive,expected",
    [("bărdui", "bărduire"), ("locui", "locuire")],
)
def test_locui_template_long_infinitive(
    ccg: CompleteConjugator, infinitive: str, expected: str
):
    forms = ccg.conjugate_mood_tense(infinitive, Moods.ro.Infinitiv, Tenses.ro.Lung)
    assert [tuple(form) for form in forms] == [(expected,)]


@pytest.mark.parametrize(
    "infinitive,expected",
    [("circula", "circulare"), ("alunga", "alungare")],
)
def test_abdic_a_long_infinitive(
    ccg: CompleteConjugator, infinitive: str, expected: str
):
    forms = ccg.conjugate_mood_tense(infinitive, Moods.ro.Infinitiv, Tenses.ro.Lung)
    assert [tuple(form) for form in forms] == [(expected,)]


@pytest.mark.parametrize(
    "infinitive,expected",
    [("încheia", "încheiere"), ("descheia", "descheiere")],
)
def test_deschei_a_long_infinitive(
    ccg: CompleteConjugator, infinitive: str, expected: str
):
    forms = ccg.conjugate_mood_tense(infinitive, Moods.ro.Infinitiv, Tenses.ro.Lung)
    assert [tuple(form) for form in forms] == [(expected,)]


@pytest.mark.parametrize(
    "tense,expected",
    [
        (
            Tenses.ro.Prezent,
            [
                "eu aş dogorî", "tu ai dogorî", "el ar dogorî", "ea ar dogorî",
                "noi am dogorî", "voi aţi dogorî", "ei ar dogorî", "ele ar dogorî",
            ],
        ),
        (
            Tenses.ro.Perfect,
            [
                "eu aş fi dogorit", "tu ai fi dogorit", "el ar fi dogorit", "ea ar fi dogorit",
                "noi am fi dogorit", "voi aţi fi dogorit", "ei ar fi dogorit", "ele ar fi dogorit",
            ],
        ),
    ],
)
def test_conditional_compound_only_mood(
    ccg: CompleteConjugator, tense: Tense, expected: list[str]
):
    complete = ccg.conjugate("dogorî")
    mood = ccg.conjugate_mood("dogorî", Moods.ro.Condițional)
    assert set(mood) == {Tenses.ro.Prezent, Tenses.ro.Perfect}
    assert [form[0] for form in mood[tense]] == expected
    assert [form[0] for form in complete[Moods.ro.Condițional][tense]] == expected
    assert [form[0] for form in ccg.conjugate_mood(
        "dogorî", Moods.ro.Condițional, conjugate_pronouns=False
    )[tense]] == [form.split(" ", 1)[1] for form in expected]
    assert Tenses.ro.Viitor1Popular in complete[Moods.ro.Indicativ]
    assert Tenses.ro.Viitor2Popular in complete[Moods.ro.Indicativ]


@pytest.mark.parametrize(
    "infinitive,mood,tense,index,expected",
    [
        ("râde", Moods.ro.Indicativ, Tenses.ro.Imperfect, 0, "eu râdeam"),
        ("râde", Moods.ro.Indicativ, Tenses.ro.PerfectSimplu, 2, "el râse"),
        ("râde", Moods.ro.Gerunziu, Tenses.ro.Gerunziu, 0, "râzând"),
        ("păsa", Moods.ro.Conjunctiv, Tenses.ro.Prezent, 2, "el să pese"),
        ("păsa", Moods.ro.Indicativ, Tenses.ro.Imperfect, 2, "el păsa"),
        ("păsa", Moods.ro.Indicativ, Tenses.ro.PerfectSimplu, 2, "el păsă"),
        ("comânda", Moods.ro.Conjunctiv, Tenses.ro.Prezent, 1, "tu să comânzi"),
        ("dogorî", Moods.ro.Infinitiv, Tenses.ro.Afirmativ, 0, "dogorî"),
        ("horî", Moods.ro.Infinitiv, Tenses.ro.Afirmativ, 0, "horî"),
    ],
)
def test_diacritic_infinitives_other_tenses(
    ccg: CompleteConjugator, infinitive: str, mood: Mood, tense: Tense, index: int, expected: str
):
    result = ccg.conjugate_mood_tense(infinitive, mood, tense)
    assert result[index][0] == expected


@pytest.mark.parametrize(
    "infinitive,mood,tense,expected_result",
    [
        (
            "avea",
            Moods.ro.Indicativ,
            Tenses.ro.PerfectSimplu,
            [
                "eu avui",
                "tu avuși",
                "el avu",
                "ea avu",
                "noi avurăm",
                "voi avurăţi",
                "ei avură",
                "ele avură",
            ],
        ),
        (
            "avea",
            Moods.ro.Indicativ,
            Tenses.ro.PerfectCompus,
            [
                "eu am avut",
                "tu ai avut",
                "el a avut",
                "ea a avut",
                "noi am avut",
                "voi aţi avut",
                "ei au avut",
                "ele au avut",
            ],
        ),
        (
            "avea",
            Moods.ro.Indicativ,
            Tenses.ro.MaiMultCaPerfect,
            [
                "eu avusem",
                "tu avuseși",
                "el avuse",
                "ea avuse",
                "noi avuserăm",
                "voi avuserăţi",
                "ei avuseră",
                "ele avuseră",
            ],
        ),
        (
            "face",
            Moods.ro.Indicativ,
            Tenses.ro.Prezent,
            [
                "eu fac",
                "tu faci",
                "el face",
                "ea face",
                "noi facem",
                "voi faceţi",
                "ei fac",
                "ele fac",
            ],
        ),
        (
            "face",
            Moods.ro.Indicativ,
            Tenses.ro.Imperfect,
            [
                "eu făceam",
                "tu făceai",
                "el făcea",
                "ea făcea",
                "noi făceam",
                "voi făceaţi",
                "ei făceau",
                "ele făceau",
            ],
        ),
        (
            "face",
            Moods.ro.Indicativ,
            Tenses.ro.PerfectSimplu,
            [
                "eu făcui",
                "tu făcuși",
                "el făcu",
                "ea făcu",
                "noi făcurăm",
                "voi făcurăţi",
                "ei făcură",
                "ele făcură",
            ],
        ),
        (
            "face",
            Moods.ro.Indicativ,
            Tenses.ro.Viitor1,
            [
                "eu voi face",
                "tu vei face",
                "el va face",
                "ea va face",
                "noi vom face",
                "voi veţi face",
                "ei vor face",
                "ele vor face",
            ],
        ),
        (
            "face",
            Moods.ro.Indicativ,
            "viitor-2",
            [
                "eu voi fi făcut",
                "tu vei fi făcut",
                "el va fi făcut",
                "ea va fi făcut",
                "noi vom fi făcut",
                "voi veţi fi făcut",
                "ei vor fi făcut",
                "ele vor fi făcut",
            ],
        ),
        (
            "face",
            Moods.ro.Conjunctiv,
            Tenses.ro.Prezent,
            [
                "eu să fac",
                "tu să faci",
                "el să facă",
                "ea să facă",
                "noi să facem",
                "voi să faceţi",
                "ei să facă",
                "ele să facă",
            ],
        ),
        (
            "face",
            Moods.ro.Conjunctiv,
            Tenses.ro.Perfect,
            [
                "eu să fi făcut",
                "tu să fi făcut",
                "el să fi făcut",
                "ea să fi făcut",
                "noi să fi făcut",
                "voi să fi făcut",
                "ei să fi făcut",
                "ele să fi făcut",
            ],
        ),
        (
            "face",
            Moods.ro.Condițional,
            Tenses.ro.Perfect,
            [
                "eu aş fi făcut",
                "tu ai fi făcut",
                "el ar fi făcut",
                "ea ar fi făcut",
                "noi am fi făcut",
                "voi aţi fi făcut",
                "ei ar fi făcut",
                "ele ar fi făcut",
            ],
        ),
        (
            "face",
            Moods.ro.Indicativ,
            Tenses.ro.Viitor1Popular,
            [
                "eu o să fac",
                "tu o să faci",
                "el o să facă",
                "ea o să facă",
                "noi o să facem",
                "voi o să faceţi",
                "ei o să facă",
                "ele o să facă",
            ],
        ),
        (
            "face",
            Moods.ro.Indicativ,
            Tenses.ro.Viitor2Popular,
            [
                "eu am să fi făcut",
                "tu ai să fi făcut",
                "el are să fi făcut",
                "ea are să fi făcut",
                "noi avem să fi făcut",
                "voi aveţi să fi făcut",
                "ei au să fi făcut",
                "ele au să fi făcut",
            ],
        ),
        (
            "avea",
            Moods.ro.Conjunctiv,
            Tenses.ro.Prezent,
            [
                "eu să am",
                "tu să ai",
                "el să aibă",
                "ea să aibă",
                "noi să avem",
                "voi să aveţi",
                "ei să aibă",
                "ele să aibă",
            ],
        ),
        (
            "avea",
            Moods.ro.Condițional,
            Tenses.ro.Prezent,
            [
                "eu aş avea",
                "tu ai avea",
                "el ar avea",
                "ea ar avea",
                "noi am avea",
                "voi aţi avea",
                "ei ar avea",
                "ele ar avea",
            ],
        ),
        (
            "avea",
            Moods.ro.Condițional,
            Tenses.ro.Perfect,
            [
                "eu aş fi avut",
                "tu ai fi avut",
                "el ar fi avut",
                "ea ar fi avut",
                "noi am fi avut",
                "voi aţi fi avut",
                "ei ar fi avut",
                "ele ar fi avut",
            ],
        ),
    ],
)
def test_inflector_ro_conjugate_mood_tense_str_only(
    ccg: CompleteConjugator, infinitive: str, mood: Mood, tense: Tense, expected_result: list[str]
):
    tc = ccg.conjugate_mood_tense(infinitive, mood, tense)
    assert [c[0] for c in tc] == expected_result


def test_inflector_ro_compound_keeps_forms_for_misclassified_present(ccg: CompleteConjugator):
    tc = ccg.conjugate_mood_tense("aprova", Moods.ro.Indicativ, Tenses.ro.PerfectCompus)
    assert [c[0] for c in tc] == [
        "eu am aprovat",
        "tu ai aprovat",
        "el a aprovat",
        "ea a aprovat",
        "noi am aprovat",
        "voi aţi aprovat",
        "ei au aprovat",
        "ele au aprovat",
    ]


@pytest.mark.parametrize(
    "infinitive",
    [
        "apune", "burnița", "burniţa", "consta", "germina", "grindina",
        "ninge", "oua", "ploua", "reieși", "viscoli",
    ],
)
@pytest.mark.parametrize("conjugate_pronouns", [True, False])
def test_defective_third_person_simple_and_compound(
    ccg: CompleteConjugator, infinitive: str, conjugate_pronouns: bool
):
    for tense in (Tenses.ro.Prezent, Tenses.ro.PerfectCompus):
        result = ccg.conjugate_mood_tense(
            infinitive, Moods.ro.Indicativ, tense, conjugate_pronouns
        )
        assert {(form.get_person(), form.get_number()) for form in result} == {
            (Person.Third, Number.Singular),
            (Person.Third, Number.Plural),
        }
    assert ccg.conjugate_mood_tense(
        infinitive, Moods.ro.Imperativ, Tenses.ro.Imperativ, conjugate_pronouns
    ).get_data() == []


@pytest.mark.parametrize("infinitive", ["divide", "inflige", "transcende", "transige"])
@pytest.mark.parametrize(
    "mood,tense",
    [
        (Moods.ro.Indicativ, Tenses.ro.PerfectSimplu),
        (Moods.ro.Indicativ, Tenses.ro.MaiMultCaPerfect),
        (Moods.ro.Indicativ, Tenses.ro.PerfectCompus),
        (Moods.ro.Indicativ, Tenses.ro.Viitor2),
        (Moods.ro.Indicativ, Tenses.ro.Viitor2Popular),
        (Moods.ro.Conjunctiv, Tenses.ro.Perfect),
        (Moods.ro.Condițional, Tenses.ro.Perfect),
        (Moods.ro.Participiu, Tenses.ro.Participiu),
    ],
)
def test_defective_missing_participle_and_dependent_tenses(
    ccg: CompleteConjugator, infinitive: str, mood: Mood, tense: Tense
):
    assert ccg.conjugate_mood_tense(infinitive, mood, tense).get_data() == []


def test_defective_complete_conjugation_and_unrestricted_forms(ccg: CompleteConjugator):
    result = ccg.conjugate("divide")
    assert result[Moods.ro.Indicativ][Tenses.ro.Imperfect].get_data() == []
    assert result[Moods.ro.Indicativ][Tenses.ro.PerfectCompus].get_data() == []
    assert result[Moods.ro.Participiu][Tenses.ro.Participiu].get_data() == []
    assert result[Moods.ro.Gerunziu][Tenses.ro.Gerunziu].get_data()
    assert result[Moods.ro.Condițional][Tenses.ro.Perfect].get_data() == []
    assert result[Moods.ro.Condițional][Tenses.ro.Prezent][0][0] == "eu aş divide"
    rain = ccg.conjugate("ploua")
    assert rain[Moods.ro.Imperativ][Tenses.ro.Imperativ].get_data() == []
    assert len(rain[Moods.ro.Indicativ][Tenses.ro.PerfectCompus]) == 4
    assert ccg.conjugate_mood_tense(
        "discerne", Moods.ro.Indicativ, Tenses.ro.PerfectCompus
    ).get_data()
    assert ccg.conjugate_mood_tense(
        "tuna", Moods.ro.Indicativ, Tenses.ro.Prezent
    )[0][0] == "eu tun"
    assert ccg._get_inflector().get_defective_tenses("derapa", Moods.ro.Indicativ) == {}
    assert [
        form[0]
        for form in ccg.conjugate_mood_tense(
            "reieși", Moods.ro.Indicativ, Tenses.ro.Prezent
        )
    ] == ["el reiese", "ea reiese", "ei reies", "ele reies"]


def test_complete_conjugation_ninge(ccg: CompleteConjugator):
    complete = ccg.conjugate("ninge")
    forms = {
        mood: {
            tense: [list(conjugation) for conjugation in complete[mood][tense]]
            for tense in complete[mood]
        }
        for mood in complete
    }
    assert forms == {
        Moods.ro.Indicativ: {
            Tenses.ro.Prezent: [["el ninge"], ["ea ninge"], ["-"], ["-"]],
            Tenses.ro.Imperfect: [["el ningea"], ["ea ningea"], ["-"], ["-"]],
            Tenses.ro.PerfectSimplu: [["el ninse"], ["ea ninse"], ["-"], ["-"]],
            Tenses.ro.MaiMultCaPerfect: [
                ["el ninsese"], ["ea ninsese"], ["-"], ["-"]
            ],
            Tenses.ro.PerfectCompus: [
                ["el a nins"], ["ea a nins"], ["ei au nins"], ["ele au nins"]
            ],
            Tenses.ro.Viitor1: [
                ["el va ninge"], ["ea va ninge"], ["ei vor ninge"], ["ele vor ninge"]
            ],
            Tenses.ro.Viitor2: [
                ["el va fi nins"], ["ea va fi nins"],
                ["ei vor fi nins"], ["ele vor fi nins"],
            ],
            Tenses.ro.Viitor1Popular: [
                ["el o să ningă"], ["ea o să ningă"], ["-"], ["-"]
            ],
            Tenses.ro.Viitor2Popular: [
                ["el are să fi nins"], ["ea are să fi nins"],
                ["ei au să fi nins"], ["ele au să fi nins"],
            ],
        },
        Moods.ro.Conjunctiv: {
            Tenses.ro.Prezent: [["el să ningă"], ["ea să ningă"], ["-"], ["-"]],
            Tenses.ro.Perfect: [
                ["el să fi nins"], ["ea să fi nins"],
                ["ei să fi nins"], ["ele să fi nins"],
            ],
        },
        Moods.ro.Infinitiv: {Tenses.ro.Afirmativ: [["ninge"]]},
        Moods.ro.Imperativ: {Tenses.ro.Imperativ: [], Tenses.ro.Negativ: []},
        Moods.ro.Gerunziu: {Tenses.ro.Gerunziu: [["ningând"]]},
        Moods.ro.Participiu: {Tenses.ro.Participiu: [["nins"]]},
        Moods.ro.Condițional: {
            Tenses.ro.Prezent: [
                ["el ar ninge"], ["ea ar ninge"], ["ei ar ninge"], ["ele ar ninge"],
            ],
            Tenses.ro.Perfect: [
                ["el ar fi nins"], ["ea ar fi nins"], ["ei ar fi nins"], ["ele ar fi nins"],
            ],
        },
    }


@pytest.mark.parametrize(
    "infinitive,expected_result",
    [
        ("merge", ["mergi", "mergeţi"]),
        ("trece", ["treci", "treceţi"]),
        ("tăcea", ["taci", "tăceţi"]),
    ],
)
def test_inflector_ro_imperative_2sg_exceptions(
    ccg: CompleteConjugator, infinitive: str, expected_result: list[str]
):
    tc = ccg.conjugate_mood_tense(
        infinitive, Moods.ro.Imperativ, Tenses.ro.Imperativ
    )
    assert [c[0] for c in tc] == expected_result


@pytest.mark.parametrize(
    "infinitive,mood,tense,expected_result",
    [
        (
            "avea",
            Moods.ro.Participiu,
            Tenses.ro.Participiu,
            TenseConjugation(
                Tenses.ro.Participiu, [Conjugation(None, None, None, None, ["avut"])]
            ),
        ),
        (
            "face",
            Moods.ro.Participiu,
            Tenses.ro.Participiu,
            TenseConjugation(
                Tenses.ro.Participiu, [Conjugation(None, None, None, None, ["făcut"])]
            ),
        ),
        (
            "face",
            Moods.ro.Indicativ,
            Tenses.ro.PerfectCompus,
            TenseConjugation(
                Tenses.ro.PerfectCompus,
                [
                    Conjugation(
                        Person.First, Number.Singular, None, Pronouns.ro.eu, ["eu am făcut"]
                    ),
                    Conjugation(
                        Person.Second, Number.Singular, None, Pronouns.ro.tu, ["tu ai făcut"]
                    ),
                    Conjugation(
                        Person.Third, Number.Singular, Gender.m, Pronouns.ro.el, ["el a făcut"]
                    ),
                    Conjugation(
                        Person.Third, Number.Singular, Gender.f, Pronouns.ro.ea, ["ea a făcut"]
                    ),
                    Conjugation(
                        Person.First, Number.Plural, None, Pronouns.ro.noi, ["noi am făcut"]
                    ),
                    Conjugation(
                        Person.Second, Number.Plural, None, Pronouns.ro.voi, ["voi aţi făcut"]
                    ),
                    Conjugation(
                        Person.Third, Number.Plural, Gender.m, Pronouns.ro.ei, ["ei au făcut"]
                    ),
                    Conjugation(
                        Person.Third, Number.Plural, Gender.f, Pronouns.ro.ele, ["ele au făcut"]
                    ),
                ],
            ),
        ),
        (
            "face",
            Moods.ro.Indicativ,
            Tenses.ro.MaiMultCaPerfect,
            TenseConjugation(
                Tenses.ro.MaiMultCaPerfect,
                [
                    Conjugation(
                        Person.First, Number.Singular, None, Pronouns.ro.eu, ["eu făcusem"]
                    ),
                    Conjugation(
                        Person.Second, Number.Singular, None, Pronouns.ro.tu, ["tu făcuseși"]
                    ),
                    Conjugation(
                        Person.Third, Number.Singular, Gender.m, Pronouns.ro.el, ["el făcuse"]
                    ),
                    Conjugation(
                        Person.Third, Number.Singular, Gender.f, Pronouns.ro.ea, ["ea făcuse"]
                    ),
                    Conjugation(
                        Person.First,
                        Number.Plural,
                        None,
                        Pronouns.ro.noi,
                        ["noi făcuserăm"],
                    ),
                    Conjugation(
                        Person.Second,
                        Number.Plural,
                        None,
                        Pronouns.ro.voi,
                        ["voi făcuserăţi"],
                    ),
                    Conjugation(
                        Person.Third, Number.Plural, Gender.m, Pronouns.ro.ei, ["ei făcuseră"]
                    ),
                    Conjugation(
                        Person.Third, Number.Plural, Gender.f, Pronouns.ro.ele, ["ele făcuseră"]
                    ),
                ],
            ),
        ),
        (
            Pronouns.ro.voi,
            Moods.ro.Indicativ,
            Tenses.ro.Prezent,
            TenseConjugation(
                Tenses.ro.Prezent,
                [
                    Conjugation(
                        Person.First,
                        Number.Singular,
                        None,
                        Pronouns.ro.eu,
                        ["eu voiesc", "eu voi"],
                    ),
                    Conjugation(
                        Person.Second,
                        Number.Singular,
                        None,
                        Pronouns.ro.tu,
                        ["tu voiești", "tu vei"],
                    ),
                    Conjugation(
                        Person.Third,
                        Number.Singular,
                        Gender.m,
                        Pronouns.ro.el,
                        ["el voiește", "el va"],
                    ),
                    Conjugation(
                        Person.Third,
                        Number.Singular,
                        Gender.f,
                        Pronouns.ro.ea,
                        ["ea voiește", "ea va"],
                    ),
                    Conjugation(
                        Person.First,
                        Number.Plural,
                        None,
                        Pronouns.ro.noi,
                        ["noi voim", "noi vom"],
                    ),
                    Conjugation(
                        Person.Second,
                        Number.Plural,
                        None,
                        Pronouns.ro.voi,
                        ["voi voiţi", "voi veţi"],
                    ),
                    Conjugation(
                        Person.Third,
                        Number.Plural,
                        Gender.m,
                        Pronouns.ro.ei,
                        ["ei voiesc", "ei vor"],
                    ),
                    Conjugation(
                        Person.Third,
                        Number.Plural,
                        Gender.f,
                        Pronouns.ro.ele,
                        ["ele voiesc", "ele vor"],
                    ),
                ],
            ),
        ),
        (
            "avea",
            Moods.ro.Indicativ,
            Tenses.ro.Prezent,
            TenseConjugation(
                Tenses.ro.Prezent,
                [
                    Conjugation(Person.First, Number.Singular, None, Pronouns.ro.eu, ["eu am"]),
                    Conjugation(Person.Second, Number.Singular, None, Pronouns.ro.tu, ["tu ai"]),
                    Conjugation(
                        Person.Third,
                        Number.Singular,
                        Gender.m,
                        Pronouns.ro.el,
                        ["el a", "el are"],
                    ),
                    Conjugation(
                        Person.Third,
                        Number.Singular,
                        Gender.f,
                        Pronouns.ro.ea,
                        ["ea a", "ea are"],
                    ),
                    Conjugation(
                        Person.First,
                        Number.Plural,
                        None,
                        Pronouns.ro.noi,
                        ["noi am", "noi avem"],
                    ),
                    Conjugation(
                        Person.Second,
                        Number.Plural,
                        None,
                        Pronouns.ro.voi,
                        ["voi aţi", "voi aveţi"],
                    ),
                    Conjugation(Person.Third, Number.Plural, Gender.m, Pronouns.ro.ei, ["ei au"]),
                    Conjugation(
                        Person.Third, Number.Plural, Gender.f, Pronouns.ro.ele, ["ele au"]
                    ),
                ],
            ),
        ),
        (
            "avea",
            Moods.ro.Indicativ,
            Tenses.ro.Imperfect,
            TenseConjugation(
                Tenses.ro.Imperfect,
                [
                    Conjugation(
                        Person.First, Number.Singular, None, Pronouns.ro.eu, ["eu aveam"]
                    ),
                    Conjugation(
                        Person.Second, Number.Singular, None, Pronouns.ro.tu, ["tu aveai"]
                    ),
                    Conjugation(
                        Person.Third, Number.Singular, Gender.m, Pronouns.ro.el, ["el avea"]
                    ),
                    Conjugation(
                        Person.Third, Number.Singular, Gender.f, Pronouns.ro.ea, ["ea avea"]
                    ),
                    Conjugation(
                        Person.First, Number.Plural, None, Pronouns.ro.noi, ["noi aveam"]
                    ),
                    Conjugation(
                        Person.Second, Number.Plural, None, Pronouns.ro.voi, ["voi aveaţi"]
                    ),
                    Conjugation(
                        Person.Third, Number.Plural, Gender.m, Pronouns.ro.ei, ["ei aveau"]
                    ),
                    Conjugation(
                        Person.Third, Number.Plural, Gender.f, Pronouns.ro.ele, ["ele aveau"]
                    ),
                ],
            ),
        ),
    ],
)
def test_inflector_ro_conjugate_mood_tense_tc(
    ccg: CompleteConjugator, infinitive: str, mood: Mood, tense: Tense, expected_result: TenseConjugation
):
    tc = ccg.conjugate_mood_tense(infinitive, mood, tense)
    assert tc == expected_result


def test_inflector_ro_conjugate_mood_tense_viitor_1(ccg: CompleteConjugator):
    assert ccg.conjugate_mood_tense(
        "face",
        Moods.ro.Indicativ,
        Tenses.ro.Viitor1,
    ) == TenseConjugation(
        Tenses.ro.Viitor1,
        [
            Conjugation(Person.First, Number.Singular, None, Pronouns.ro.eu, ["eu voi face"]),
            Conjugation(Person.Second, Number.Singular, None, Pronouns.ro.tu, ["tu vei face"]),
            Conjugation(Person.Third, Number.Singular, Gender.m, Pronouns.ro.el, ["el va face"]),
            Conjugation(Person.Third, Number.Singular, Gender.f, Pronouns.ro.ea, ["ea va face"]),
            Conjugation(Person.First, Number.Plural, None, Pronouns.ro.noi, ["noi vom face"]),
            Conjugation(Person.Second, Number.Plural, None, Pronouns.ro.voi, ["voi veţi face"]),
            Conjugation(Person.Third, Number.Plural, Gender.m, Pronouns.ro.ei, ["ei vor face"]),
            Conjugation(Person.Third, Number.Plural, Gender.f, Pronouns.ro.ele, ["ele vor face"]),
        ],
    )


def test_inflector_ro_conjugate_mood_tense_viitor_1_popular(ccg: CompleteConjugator):
    tc = ccg.conjugate_mood_tense(
        "face",
        Moods.ro.Indicativ,
        Tenses.ro.Viitor1Popular,
    )
    assert tc == TenseConjugation(
        Tenses.ro.Viitor1Popular,
        [
            Conjugation(Person.First, Number.Singular, None, Pronouns.ro.eu, ["eu o să fac"]),
            Conjugation(Person.Second, Number.Singular, None, Pronouns.ro.tu, ["tu o să faci"]),
            Conjugation(
                Person.Third, Number.Singular, Gender.m, Pronouns.ro.el, ["el o să facă"]
            ),
            Conjugation(
                Person.Third, Number.Singular, Gender.f, Pronouns.ro.ea, ["ea o să facă"]
            ),
            Conjugation(Person.First, Number.Plural, None, Pronouns.ro.noi, ["noi o să facem"]),
            Conjugation(Person.Second, Number.Plural, None, Pronouns.ro.voi, ["voi o să faceţi"]),
            Conjugation(Person.Third, Number.Plural, Gender.m, Pronouns.ro.ei, ["ei o să facă"]),
            Conjugation(
                Person.Third, Number.Plural, Gender.f, Pronouns.ro.ele, ["ele o să facă"]
            ),
        ],
    )


def test_inflector_ro_conjugate_mood_tense_condițional_perfect(ccg: CompleteConjugator):
    tc = ccg.conjugate_mood_tense("avea", Moods.ro.Condițional, Tenses.ro.Perfect)
    assert [c[0] for c in tc] == [
        "eu aş fi avut",
        "tu ai fi avut",
        "el ar fi avut",
        "ea ar fi avut",
        "noi am fi avut",
        "voi aţi fi avut",
        "ei ar fi avut",
        "ele ar fi avut",
    ]


def test_inflector_ro_conjugate_mood_tense_conjunctiv_perfect(ccg: CompleteConjugator):
    tc = ccg.conjugate_mood_tense(
        "face",
        Moods.ro.Conjunctiv,
        Tenses.ro.Perfect,
    )
    assert [c[0] for c in tc] == [
        "eu să fi făcut",
        "tu să fi făcut",
        "el să fi făcut",
        "ea să fi făcut",
        "noi să fi făcut",
        "voi să fi făcut",
        "ei să fi făcut",
        "ele să fi făcut",
    ]


@pytest.mark.parametrize(
    "person,number,gender,is_reflexive,expected_result",
    [
        (Person.First, Number.Singular, Gender.m, False, Pronouns.ro.eu),
        (Person.First, Number.Singular, Gender.m, True, "eu mă"),
        (Person.Second, Number.Singular, Gender.m, False, Pronouns.ro.tu),
        (Person.Second, Number.Singular, Gender.m, True, "tu te"),
        (Person.Third, Number.Singular, Gender.m, False, Pronouns.ro.el),
        (Person.Third, Number.Singular, Gender.m, True, "el se"),
        (Person.Third, Number.Singular, Gender.f, False, "ea"),
        (Person.Third, Number.Singular, Gender.f, True, "ea se"),
        (Person.First, Number.Plural, Gender.m, False, "noi"),
        (Person.First, Number.Plural, Gender.m, True, "noi ne"),
        (Person.Second, Number.Plural, Gender.m, False, "voi"),
        (Person.Second, Number.Plural, Gender.m, True, "voi vă"),
        (Person.Third, Number.Plural, Gender.m, False, Pronouns.ro.ei),
        (Person.Third, Number.Plural, Gender.m, True, "ei se"),
        (Person.Third, Number.Plural, Gender.f, False, Pronouns.ro.ele),
        (Person.Third, Number.Plural, Gender.f, True, "ele se"),
    ],
)
def test_inflector_ro_get_pronouns(
    ccg: CompleteConjugator,
    person: Person,
    number: Number,
    gender: Gender,
    is_reflexive: bool,
    expected_result: str,
):
    pronoun = ccg._get_inflector().get_pronouns(person, number, gender)[0]
    if is_reflexive:
        pronoun = ccg._get_inflector().make_pronoun_reflexive(pronoun)
    assert pronoun == expected_result
