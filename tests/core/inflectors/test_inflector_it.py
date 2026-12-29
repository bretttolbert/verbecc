# pyright: reportPrivateUsage=false

import pytest

from verbecc.core.conjugator.complete_conjugator import CompleteConjugator
from verbecc.core.conjugator.mood_conjugator import MoodConjugator
from verbecc.core.conjugator.tense_conjugator import TenseConjugator
from verbecc.core.defs.types.gender import Gender
from verbecc.core.defs.types.lang_code import LangCodeISO639_1 as Lang
from verbecc.core.defs.types.mood import Moods
from verbecc.core.defs.types.number import Number
from verbecc.core.defs.types.person import Person
from verbecc.core.defs.types.tense import Tenses
from verbecc.core.inflectors.lang.it.inflector_it import DEFECTIVE_VERBS


@pytest.fixture(scope="module")
def ccg():
    ccg = CompleteConjugator(lang=Lang.it)
    yield ccg


@pytest.fixture(scope="module")
def mcg():
    mcg = MoodConjugator(lang=Lang.it)
    yield mcg


@pytest.fixture(scope="module")
def tcg():
    tcg = TenseConjugator(lang=Lang.it)
    yield tcg


def test_all_verbs_have_templates(ccg: CompleteConjugator):
    verbs = ccg.get_verbs()
    template_names = ccg.get_template_names()
    missing_templates: set[str] = set()
    for verb in verbs:
        if verb.template not in template_names:
            missing_templates.add(verb.template)
    assert len(missing_templates) == 0


def test_reflexive_defective_rules_inherit_and_can_override(
    ccg: CompleteConjugator, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setitem(
        DEFECTIVE_VERBS,
        "alzare",
        {Moods.it.Indicativo: {Tenses.it.Presente: [("3", "s")]}},
    )
    reflexive = ccg.conjugate_mood_tense(
        "alzarsi", Moods.it.Indicativo, Tenses.it.Presente
    )
    assert {(c.get_person(), c.get_number()) for c in reflexive} == {
        (Person.Third, Number.Singular)
    }
    monkeypatch.setitem(
        DEFECTIVE_VERBS,
        "alzarsi",
        {Moods.it.Indicativo: {Tenses.it.Presente: []}},
    )
    assert list(
        ccg.conjugate_mood_tense("alzarsi", Moods.it.Indicativo, Tenses.it.Presente)
    ) == []
    assert len(
        ccg.conjugate_mood_tense("alzare", Moods.it.Indicativo, Tenses.it.Presente)
    ) == 2


@pytest.mark.parametrize(
    "verb",
    [
        "competere",
        "concernere",
        "divergere",
        "fervere",
        "fulgere",
        "incombere",
        "ostare",
        "tangere",
        "urgere",
        "vertere",
        "vigere",
    ],
)
def test_missing_past_participle_and_compound_tenses(
    ccg: CompleteConjugator, verb: str
):
    complete = ccg.conjugate(verb)
    for mood, tense in (
        (Moods.it.Participio, Tenses.it.ParticipioPassato),
        (Moods.it.Indicativo, Tenses.it.PassatoProssimo),
        (Moods.it.Indicativo, Tenses.it.TrapassatoProssimo),
        (Moods.it.Indicativo, Tenses.it.TrapassatoRemoto),
        (Moods.it.Indicativo, Tenses.it.FuturoAnteriore),
        (Moods.it.Congiuntivo, Tenses.it.Passato),
        (Moods.it.Congiuntivo, Tenses.it.Trapassato),
        (Moods.it.Condizionale, Tenses.it.Passato),
    ):
        assert list(complete[mood][tense]) == []
        assert list(ccg.conjugate_mood_tense(verb, mood, tense)) == []


@pytest.mark.parametrize("verb", ["concernere", "ostare", "tangere", "urgere"])
def test_unused_remote_past_is_empty(ccg: CompleteConjugator, verb: str):
    tense = ccg.conjugate(verb)[Moods.it.Indicativo][Tenses.it.PassatoRemoto]
    assert list(tense) == []


def test_solere_preserves_attested_forms(ccg: CompleteConjugator):
    complete = ccg.conjugate("solere")
    assert "io soglio" in [
        c[0] for c in complete[Moods.it.Indicativo][Tenses.it.Presente]
    ]
    assert "io solei" in [
        c[0] for c in complete[Moods.it.Indicativo][Tenses.it.PassatoRemoto]
    ]
    assert "solito" in [
        c[0] for c in complete[Moods.it.Participio][Tenses.it.ParticipioPassato]
    ]
    for mood, tense in (
        (Moods.it.Indicativo, Tenses.it.Futuro),
        (Moods.it.Indicativo, Tenses.it.PassatoProssimo),
        (Moods.it.Indicativo, Tenses.it.TrapassatoProssimo),
        (Moods.it.Indicativo, Tenses.it.TrapassatoRemoto),
        (Moods.it.Indicativo, Tenses.it.FuturoAnteriore),
        (Moods.it.Congiuntivo, Tenses.it.Passato),
        (Moods.it.Congiuntivo, Tenses.it.Trapassato),
        (Moods.it.Condizionale, Tenses.it.Presente),
        (Moods.it.Condizionale, Tenses.it.Passato),
        (Moods.it.Imperativo, Tenses.it.Affermativo),
        (Moods.it.Imperativo, Tenses.it.negativo),
        (Moods.it.Imperativo, Tenses.it.Negativo),
    ):
        assert list(complete[mood][tense]) == []


def test_consumere_remote_and_compound_forms(ccg: CompleteConjugator):
    complete = ccg.conjugate("consumere")
    remote = complete[Moods.it.Indicativo][Tenses.it.PassatoRemoto]
    assert {(c.get_person(), c.get_number()) for c in remote} == {
        (Person.First, Number.Singular),
        (Person.Third, Number.Singular),
        (Person.Third, Number.Plural),
    }
    assert [c[0] for c in remote] == [
        "io consunsi",
        "lui consunse",
        "lei consunse",
        "loro consunsero",
    ]
    for mood, tense in (
        (Moods.it.Indicativo, Tenses.it.Presente),
        (Moods.it.Indicativo, Tenses.it.Imperfetto),
        (Moods.it.Indicativo, Tenses.it.Futuro),
        (Moods.it.Congiuntivo, Tenses.it.Presente),
        (Moods.it.Congiuntivo, Tenses.it.Imperfetto),
        (Moods.it.Condizionale, Tenses.it.Presente),
        (Moods.it.Imperativo, Tenses.it.Affermativo),
        (Moods.it.Imperativo, Tenses.it.negativo),
        (Moods.it.Imperativo, Tenses.it.Negativo),
        (Moods.it.Participio, Tenses.it.ParticipioPresente),
    ):
        assert list(complete[mood][tense]) == []
    assert "io ho consunto" in [
        c[0] for c in complete[Moods.it.Indicativo][Tenses.it.PassatoProssimo]
    ]


@pytest.mark.parametrize("verb,plural", [("calere", False), ("aggradare", True)])
def test_third_person_simple_and_compound(
    ccg: CompleteConjugator, verb: str, plural: bool
):
    complete = ccg.conjugate(verb)
    expected = {(Person.Third, Number.Singular)}
    if plural:
        expected.add((Person.Third, Number.Plural))
    for mood, tense in (
        (Moods.it.Indicativo, Tenses.it.Presente),
        (Moods.it.Indicativo, Tenses.it.PassatoProssimo),
        (Moods.it.Congiuntivo, Tenses.it.Presente),
        (Moods.it.Condizionale, Tenses.it.Passato),
    ):
        assert {
            (c.get_person(), c.get_number()) for c in complete[mood][tense]
        } == expected
    assert list(complete[Moods.it.Imperativo][Tenses.it.Affermativo]) == []
    assert list(complete[Moods.it.Imperativo][Tenses.it.negativo]) == []
    assert list(complete[Moods.it.Imperativo][Tenses.it.Negativo]) == []
    participle = "caluto" if verb == "calere" else "aggradato"
    assert f"lui è {participle}" in [
        c[0] for c in complete[Moods.it.Indicativo][Tenses.it.PassatoProssimo]
    ]


def test_concernere_personal_and_plural_forms(ccg: CompleteConjugator):
    complete = ccg.conjugate("concernere")
    forms = [c[0] for c in complete[Moods.it.Indicativo][Tenses.it.Presente]]
    assert "io concerno" in forms
    assert "loro concernono" in forms
    assert "concerni" in [
        c[0] for c in complete[Moods.it.Imperativo][Tenses.it.Affermativo]
    ]


def test_preserves_attested_rare_and_personal_forms(ccg: CompleteConjugator):
    examples = [
        ("divergere", Moods.it.Indicativo, Tenses.it.PassatoRemoto, "io diversi"),
        ("piovere", Moods.it.Indicativo, Tenses.it.Presente, "tu piovi"),
        ("calere", Moods.it.Indicativo, Tenses.it.Futuro, "lui calerà"),
        ("calere", Moods.it.Condizionale, Tenses.it.Presente, "lui carrebbe"),
        ("aggradare", Moods.it.Indicativo, Tenses.it.PassatoRemoto, "loro aggradarono"),
        ("rifulgere", Moods.it.Indicativo, Tenses.it.PassatoProssimo, "io ho rifulso"),
        ("stridere", Moods.it.Indicativo, Tenses.it.PassatoProssimo, "io ho striduto"),
    ]
    for verb, mood, tense, expected in examples:
        assert expected in [
            c[0] for c in ccg.conjugate_mood_tense(verb, mood, tense)
        ]


@pytest.mark.parametrize(
    "infinitive,mood,tense,expected_result",
    [
        (
            "avere",
            Moods.it.Indicativo,
            Tenses.it.Presente,
            [
                "io ho",
                "tu hai",
                "lui ha",
                "lei ha",
                "noi abbiamo",
                "voi avete",
                "loro hanno",
            ],
        ),
        (
            "avere",
            Moods.it.Indicativo,
            Tenses.it.Imperfetto,
            [
                "io avevo",
                "tu avevi",
                "lui aveva",
                "lei aveva",
                "noi avevamo",
                "voi avevate",
                "loro avevano",
            ],
        ),
        (
            "avere",
            Moods.it.Indicativo,
            Tenses.it.PassatoRemoto,
            [
                "io ebbi",
                "tu avesti",
                "lui ebbe",
                "lei ebbe",
                "noi avemmo",
                "voi aveste",
                "loro ebbero",
            ],
        ),
        (
            "avere",
            Moods.it.Indicativo,
            Tenses.it.Futuro,
            [
                "io avrò",
                "tu avrai",
                "lui avrà",
                "lei avrà",
                "noi avremo",
                "voi avrete",
                "loro avranno",
            ],
        ),
    ],
)
def test_inflector_it_conjugate_mood_tense(
    ccg: CompleteConjugator,
    infinitive: str,
    mood: str,
    tense: str,
    expected_result: list[str],
):
    tc = ccg.conjugate_mood_tense(infinitive, mood, tense)
    assert [c[0] for c in tc] == expected_result


def test_inflector_it_conjugate(ccg: CompleteConjugator):
    assert ccg.conjugate("avere") is not None


def test_inflector_itadd_subjunctive_relative_pronoun(ccg: CompleteConjugator):
    assert (
        ccg._get_inflector().add_subjunctive_relative_pronoun("io abbia", "")
        == "che io abbia"
    )


@pytest.mark.parametrize(
    "person,number,gender,is_reflexive,expected_result",
    [
        (Person.First, Number.Singular, Gender.m, False, "io"),
        (Person.First, Number.Singular, Gender.m, True, "io mi"),
        (Person.Second, Number.Singular, Gender.m, False, "tu"),
        (Person.Second, Number.Singular, Gender.m, True, "tu ti"),
        (Person.Third, Number.Singular, Gender.m, False, "lui"),
        (Person.Third, Number.Singular, Gender.m, True, "lui si"),
        (Person.Third, Number.Singular, Gender.f, False, "lei"),
        (Person.Third, Number.Singular, Gender.f, True, "lei si"),
        (Person.First, Number.Plural, Gender.m, False, "noi"),
        (Person.First, Number.Plural, Gender.m, True, "noi ci"),
        (Person.Second, Number.Plural, Gender.m, False, "voi"),
        (Person.Second, Number.Plural, Gender.m, True, "voi vi"),
        (Person.Third, Number.Plural, Gender.m, False, "loro"),
        (Person.Third, Number.Plural, Gender.m, True, "loro si"),
        (Person.Third, Number.Plural, Gender.f, False, "loro"),
        (Person.Third, Number.Plural, Gender.f, True, "loro si"),
    ],
)
def test_inflector_it_get_pronouns(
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


@pytest.mark.parametrize(
    "infinitive,expected_result",
    [
        (
            "avere",
            [
                "io ho",
                "tu hai",
                "lui ha",
                "lei ha",
                "noi abbiamo",
                "voi avete",
                "loro hanno",
            ],
        ),
        (
            "essere",
            [
                "io sono",
                "tu sei",
                "lui è",
                "lei è",
                "noi siamo",
                "voi siete",
                "loro sono",
            ],
        ),
        (
            "alzare",
            [
                "io alzo",
                "tu alzi",
                "lui alza",
                "lei alza",
                "noi alziamo",
                "voi alzate",
                "loro alzano",
            ],
        ),
    ],
)
def test_indicative_present(
    ccg: CompleteConjugator, infinitive: str, expected_result: list[str]
):
    cc = ccg.conjugate(infinitive)
    mc = cc[Moods.it.Indicativo]
    tc = mc[Tenses.it.Presente]
    assert [c[0] for c in tc] == expected_result


@pytest.mark.parametrize(
    "infinitive,expected_result",
    [
        (
            "avere",
            [
                "io ho avuto",
                "tu hai avuto",
                "lui ha avuto",
                "lei ha avuto",
                "noi abbiamo avuto",
                "voi avete avuto",
                "loro hanno avuto",
            ],
        ),
        (
            "essere",
            [
                "io sono stata",
                "io sono stato",
                "tu sei stata",
                "tu sei stato",
                "lui è stato",
                "lei è stata",
                "noi siamo state",
                "noi siamo stati",
                "voi siete state",
                "voi siete stati",
                "loro sono state",
                "loro sono stati",
            ],
        ),
        (
            "alzare",
            [
                "io ho alzato",
                "tu hai alzato",
                "lui ha alzato",
                "lei ha alzato",
                "noi abbiamo alzato",
                "voi avete alzato",
                "loro hanno alzato",
            ],
        ),
    ],
)
def test_passato_prossimo(
    ccg: CompleteConjugator, infinitive: str, expected_result: list[str]
):
    cc = ccg.conjugate(infinitive)
    mc = cc[Moods.it.Indicativo]
    tc = mc[Tenses.it.PassatoProssimo]
    assert [c[0] for c in tc] == expected_result


@pytest.mark.parametrize(
    "infinitive,expected_result",
    [
        ("vedere", "lui ha visto/veduto"),
        ("prevedere", "lui ha previsto/preveduto"),
        ("rivedere", "lui ha rivisto/riveduto"),
        ("intravedere", "lui ha intravisto/intraveduto"),
        ("cuocere", "lui ha cotto/cociuto"),
        ("perdere", "lui ha perso/perduto"),
        ("apparire", "lui è apparso/apparito"),
        ("comparire", "lui è comparso/comparito"),
        ("scomparire", "lui è scomparso/scomparito"),
    ],
)
def test_passato_prossimo_prefers_standard_participle(
    ccg: CompleteConjugator, infinitive: str, expected_result: str
):
    tc = ccg.conjugate_mood_tense(
        infinitive, Moods.it.Indicativo, Tenses.it.PassatoProssimo
    )
    assert [c[0] for c in tc if c[0].startswith("lui ")] == [expected_result]


@pytest.mark.parametrize(
    "infinitive,expected_result",
    [
        ("restare", "lui è restato"),
        ("apparire", "lui è apparso/apparito"),
        ("comparire", "lui è comparso/comparito"),
        ("scomparire", "lui è scomparso/scomparito"),
        ("sparire", "lui è sparito"),
        ("piacere", "lui è piaciuto"),
        ("sembrare", "lui è sembrato"),
        ("bastare", "lui è bastato"),
        ("risultare", "lui è risultato"),
        ("esistere", "lui è esistito"),
        ("riuscire", "lui è riuscito"),
        ("occorrere", "lui è occorso"),
        ("parere", "lui è parso/paruto"),
        ("bisognare", "lui è bisognato"),
    ],
)
def test_passato_prossimo_uses_essere(
    ccg: CompleteConjugator, infinitive: str, expected_result: str
):
    tc = ccg.conjugate_mood_tense(
        infinitive, Moods.it.Indicativo, Tenses.it.PassatoProssimo
    )
    assert [c[0] for c in tc if c[0].startswith("lui ")] == [expected_result]


@pytest.mark.parametrize(
    "infinitive,expected_result",
    [
        (
            "alzarsi",
            [
                "io mi alzo",
                "tu ti alzi",
                "lui si alza",
                "lei si alza",
                "noi ci alziamo",
                "voi vi alzate",
                "loro si alzano",
            ],
        ),
    ],
)
def test_alzarsi_indicative_present(
    ccg: CompleteConjugator, infinitive: str, expected_result: list[str]
):
    cc = ccg.conjugate(infinitive)
    mc = cc[Moods.it.Indicativo]
    tc = mc[Tenses.it.Presente]
    assert [c[0] for c in tc] == expected_result


@pytest.mark.parametrize(
    "infinitive,expected_result",
    [
        (
            "alzarsi",
            [
                "io mi sono alzata",
                "io mi sono alzato",
                "tu ti sei alzata",
                "tu ti sei alzato",
                "lui si è alzato",
                "lei si è alzata",
                "noi ci siamo alzate",
                "noi ci siamo alzati",
                "voi vi siete alzate",
                "voi vi siete alzati",
                "loro si sono alzate",
                "loro si sono alzati",
            ],
        ),
    ],
)
def test_inflector_it_alzarsi_indicativo_passato_prossimo(
    ccg: CompleteConjugator, infinitive: str, expected_result: list[str]
):
    cc = ccg.conjugate(infinitive)
    mc = cc[Moods.it.Indicativo]
    tc = mc[Tenses.it.PassatoProssimo]
    assert [c[0] for c in tc] == expected_result


def test_inflector_it_conjugate_compound_essere_indicativo_passato_prossimo(tcg: TenseConjugator):
    infinitive = "essere"
    co = tcg._get_conj_objs(infinitive)
    tc = tcg._get_tense_conjugator_compound()._conjugate_compound_mood_tense(
        co,
        Moods.it.Indicativo,
        Tenses.it.PassatoProssimo,
        Moods.it.Indicativo,
        Tenses.it.Presente,
        False,
        True,
    )
    assert [list(c) for c in tc] == [
        ["io sono stata"],
        ["io sono stato"],
        ["tu sei stata"],
        ["tu sei stato"],
        ["lui è stato"],
        ["lei è stata"],
        ["noi siamo state"],
        ["noi siamo stati"],
        ["voi siete state"],
        ["voi siete stati"],
        ["loro sono state"],
        ["loro sono stati"],
    ]
