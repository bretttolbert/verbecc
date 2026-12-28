import pytest
from typing import Generator

from verbecc.core.conjugator.complete_conjugator import CompleteConjugator
from verbecc.core.conjugator.mood_conjugator import MoodConjugator
from verbecc.core.conjugator.tense_conjugator import TenseConjugator
from verbecc.core.defs.types.exceptions import InvalidMoodError
from verbecc.core.defs.types.exceptions import InvalidTenseError
from verbecc.core.defs.types.exceptions import TemplateNotFoundError
from verbecc.core.defs.types.conjugation.complete_conjugation import CompleteConjugation
from verbecc.core.defs.types.lang_code import LangCodeISO639_1 as Lang
from verbecc.core.utils.config.verbecc_config_util import VerbeccConfigUtil
from verbecc.core.defs.types.tense import Tense, Tenses
from verbecc.core.defs.types.mood import Mood, Moods
from verbecc.core.inflectors.lang.fr.inflector_fr import DEFECTIVE_VERBS

config = VerbeccConfigUtil().load_config()


@pytest.fixture(scope="module")
def ccg() -> Generator[CompleteConjugator, None, None]:
    ccg = CompleteConjugator(lang=Lang.fr)
    yield ccg


@pytest.fixture(scope="module")
def mcg():
    mcg = MoodConjugator(lang=Lang.fr)
    yield mcg


@pytest.fixture(scope="module")
def tcg():
    tcg = TenseConjugator(lang=Lang.fr)
    yield tcg


def test_get_infinitives(ccg: CompleteConjugator):
    infinitives = ccg.get_infinitives()
    assert len(infinitives) > 7000
    assert "parler" in infinitives


def test_get_template_names(ccg: CompleteConjugator):
    template_names = ccg.get_template_names()
    assert len(template_names) >= 146
    assert "aim:er" in template_names


test_verbs = [
    ("manger"),
    ("venir"),
    ("être"),
    ("aller"),
    ("pouvoir"),
    ("finir"),
    ("pleuvoir"),
]


@pytest.mark.parametrize("infinitive", test_verbs)
def test_conjugate_basic(ccg: CompleteConjugator, infinitive: str):
    cc = ccg.conjugate(infinitive)
    assert cc


@pytest.fixture(scope="module")
def gesir_conjugation(ccg: CompleteConjugator) -> CompleteConjugation:
    return ccg.conjugate("gésir")


@pytest.mark.parametrize(
    "mood,tense",
    [
        (Moods.fr.Indicatif, Tenses.fr.FuturSimple),
        (Moods.fr.Indicatif, Tenses.fr.PasséSimple),
        (Moods.fr.Indicatif, Tenses.fr.PasséComposé),
        (Moods.fr.Indicatif, Tenses.fr.PasséAntérieur),
        (Moods.fr.Indicatif, Tenses.fr.PlusQueParfait),
        (Moods.fr.Indicatif, Tenses.fr.FuturAntérieur),
        (Moods.fr.Subjonctif, Tenses.fr.Présent),
        (Moods.fr.Subjonctif, Tenses.fr.Imparfait),
        (Moods.fr.Subjonctif, Tenses.fr.Passé),
        (Moods.fr.Subjonctif, Tenses.fr.PlusQueParfait),
        (Moods.fr.Conditionnel, Tenses.fr.Présent),
        (Moods.fr.Conditionnel, Tenses.fr.Passé),
        (Moods.fr.Imperatif, Tenses.fr.ImperatifPrésent),
        (Moods.fr.Imperatif, Tenses.fr.ImperatifPassé),
        (Moods.fr.Infinitif, Tenses.fr.Passé),
        (Moods.fr.Participe, Tenses.fr.ParticipePassé),
    ],
)
def test_gesir_unused_tenses_are_present_and_empty(
    ccg: CompleteConjugator,
    gesir_conjugation: CompleteConjugation,
    mood: Mood,
    tense: Tense,
) -> None:
    assert mood in gesir_conjugation
    mood_conjugation = gesir_conjugation[mood]
    assert tense in mood_conjugation
    assert mood_conjugation[tense].get_data() == []
    assert ccg.conjugate_mood_tense("gésir", mood, tense).get_data() == []


@pytest.mark.parametrize("tense", [Tenses.fr.Présent, Tenses.fr.PasséComposé])
@pytest.mark.parametrize("conjugate_pronouns", [True, False])
def test_defective_tense_whitelist(
    ccg: CompleteConjugator,
    monkeypatch: pytest.MonkeyPatch,
    tense: Tense,
    conjugate_pronouns: bool,
) -> None:
    unrestricted = ccg.conjugate_mood_tense(
        "manger", Moods.fr.Indicatif, tense, conjugate_pronouns
    )
    expected = [
        conjugation.get_data()
        for conjugation in unrestricted
        if (conjugation.get_person(), conjugation.get_number()) in [("1", "s"), ("3", "p")]
    ]
    assert len(expected) == 3
    monkeypatch.setitem(
        DEFECTIVE_VERBS,
        "manger",
        {Moods.fr.Indicatif: {tense: [("1", "s"), ("3", "p")]}},
    )
    assert ccg.conjugate_mood_tense(
        "manger", Moods.fr.Indicatif, tense, conjugate_pronouns
    ).get_data() == expected
    assert ccg.conjugate(
        "manger", conjugate_pronouns
    )[Moods.fr.Indicatif][tense].get_data() == expected


def test_gesir_used_tenses_remain_available(ccg: CompleteConjugator) -> None:
    conjugation = ccg.conjugate("gésir")
    assert conjugation[Moods.fr.Indicatif][Tenses.fr.Présent].get_data()
    assert conjugation[Moods.fr.Infinitif][Tenses.fr.InfinitifPrésent].get_data()
    assert conjugation[Moods.fr.Participe][Tenses.fr.ParticipePresent].get_data()


@pytest.mark.parametrize(
    "mood,tense",
    [
        (Moods.fr.Indicatif, Tenses.fr.PasséSimple),
        (Moods.fr.Indicatif, Tenses.fr.PasséAntérieur),
        (Moods.fr.Subjonctif, Tenses.fr.Imparfait),
        (Moods.fr.Subjonctif, Tenses.fr.PlusQueParfait),
    ],
)
def test_abstraire_unused_tenses_are_present_and_empty(
    ccg: CompleteConjugator, mood: Mood, tense: Tense
) -> None:
    conjugation = ccg.conjugate("abstraire")
    assert tense in conjugation[mood]
    assert conjugation[mood][tense].get_data() == []
    assert ccg.conjugate_mood_tense("abstraire", mood, tense).get_data() == []


def test_abstraire_used_tenses_remain_available(ccg: CompleteConjugator) -> None:
    conjugation = ccg.conjugate("abstraire")
    assert conjugation[Moods.fr.Indicatif][Tenses.fr.Présent].get_data()
    assert conjugation[Moods.fr.Indicatif][Tenses.fr.PasséComposé].get_data()


@pytest.fixture(scope="module")
def accroire_conjugation(ccg: CompleteConjugator) -> CompleteConjugation:
    return ccg.conjugate("accroire")


@pytest.mark.parametrize(
    "mood,tense",
    [
        (Moods.fr.Indicatif, Tenses.fr.Présent),
        (Moods.fr.Indicatif, Tenses.fr.PasséComposé),
        (Moods.fr.Indicatif, Tenses.fr.Imparfait),
        (Moods.fr.Indicatif, Tenses.fr.PlusQueParfait),
        (Moods.fr.Indicatif, Tenses.fr.PasséSimple),
        (Moods.fr.Indicatif, Tenses.fr.PasséAntérieur),
        (Moods.fr.Indicatif, Tenses.fr.FuturSimple),
        (Moods.fr.Indicatif, Tenses.fr.FuturAntérieur),
        (Moods.fr.Conditionnel, Tenses.fr.Présent),
        (Moods.fr.Conditionnel, Tenses.fr.Passé),
        (Moods.fr.Subjonctif, Tenses.fr.Présent),
        (Moods.fr.Subjonctif, Tenses.fr.Passé),
        (Moods.fr.Subjonctif, Tenses.fr.Imparfait),
        (Moods.fr.Subjonctif, Tenses.fr.PlusQueParfait),
        (Moods.fr.Imperatif, Tenses.fr.ImperatifPrésent),
        (Moods.fr.Imperatif, Tenses.fr.ImperatifPassé),
        (Moods.fr.Participe, Tenses.fr.ParticipePresent),
        (Moods.fr.Participe, Tenses.fr.ParticipePassé),
    ],
)
def test_accroire_unused_tenses_are_present_and_empty(
    ccg: CompleteConjugator,
    accroire_conjugation: CompleteConjugation,
    mood: Mood,
    tense: Tense,
) -> None:
    assert tense in accroire_conjugation[mood]
    assert accroire_conjugation[mood][tense].get_data() == []
    assert ccg.conjugate_mood_tense("accroire", mood, tense).get_data() == []


def test_accroire_is_known_and_preserves_infinitive(
    ccg: CompleteConjugator, accroire_conjugation: CompleteConjugation
) -> None:
    assert "accroire" in ccg.get_infinitives()
    assert accroire_conjugation[Moods.fr.Infinitif][
        Tenses.fr.InfinitifPrésent
    ].get_data() == [{"c": ["accroire"]}]


@pytest.mark.parametrize(
    "infinitive,mood,tense",
    [
        ("déchoir", Moods.fr.Indicatif, Tenses.fr.Imparfait),
        ("faillir", Moods.fr.Imperatif, Tenses.fr.ImperatifPassé),
        ("frire", Moods.fr.Subjonctif, Tenses.fr.Présent),
        ("clore", Moods.fr.Indicatif, Tenses.fr.PasséSimple),
        ("déclore", Moods.fr.Subjonctif, Tenses.fr.Imparfait),
        ("éclore", Moods.fr.Indicatif, Tenses.fr.Imparfait),
        ("enclore", Moods.fr.Indicatif, Tenses.fr.Imparfait),
        ("distraire", Moods.fr.Indicatif, Tenses.fr.PasséSimple),
        ("extraire", Moods.fr.Subjonctif, Tenses.fr.Imparfait),
        ("soustraire", Moods.fr.Indicatif, Tenses.fr.PasséSimple),
        ("traire", Moods.fr.Subjonctif, Tenses.fr.Imparfait),
        ("impartir", Moods.fr.Conditionnel, Tenses.fr.Présent),
        ("messeoir", Moods.fr.Indicatif, Tenses.fr.PasséComposé),
        ("paître", Moods.fr.Indicatif, Tenses.fr.PasséSimple),
        ("sourdre", Moods.fr.Subjonctif, Tenses.fr.Présent),
        ("forclore", Moods.fr.Indicatif, Tenses.fr.Présent),
        ("malfaire", Moods.fr.Indicatif, Tenses.fr.Présent),
        ("méfaire", Moods.fr.Participe, Tenses.fr.ParticipePassé),
        ("quérir", Moods.fr.Infinitif, Tenses.fr.Passé),
        ("chaloir", Moods.fr.Indicatif, Tenses.fr.Imparfait),
        ("venter", Moods.fr.Imperatif, Tenses.fr.ImperatifPrésent),
        ("bruire", Moods.fr.Indicatif, Tenses.fr.PasséSimple),
        ("forfaire", Moods.fr.Indicatif, Tenses.fr.Présent),
        ("poindre", Moods.fr.Subjonctif, Tenses.fr.Présent),
        ("seoir", Moods.fr.Indicatif, Tenses.fr.PasséComposé),
        ("reclore", Moods.fr.Indicatif, Tenses.fr.Imparfait),
        ("revaloir", Moods.fr.Indicatif, Tenses.fr.Présent),
        ("avenir", Moods.fr.Participe, Tenses.fr.ParticipePassé),
        ("férir", Moods.fr.Imperatif, Tenses.fr.ImperatifPrésent),
        ("occire", Moods.fr.Indicatif, Tenses.fr.Présent),
        ("issir", Moods.fr.Subjonctif, Tenses.fr.Présent),
        ("se condouloir", Moods.fr.Indicatif, Tenses.fr.Présent),
    ],
)
def test_french_unused_tenses_are_empty(
    ccg: CompleteConjugator, infinitive: str, mood: Mood, tense: Tense
) -> None:
    conjugation = ccg.conjugate(infinitive)
    assert tense in conjugation[mood]
    assert conjugation[mood][tense].get_data() == []
    assert ccg.conjugate_mood_tense(infinitive, mood, tense).get_data() == []


@pytest.mark.parametrize("infinitive", ["clore", "déclore", "éclore"])
def test_clore_family_present_limits_persons(
    ccg: CompleteConjugator, infinitive: str
) -> None:
    conjugations = ccg.conjugate_mood_tense(
        infinitive, Moods.fr.Indicatif, Tenses.fr.Présent
    )
    assert {(c.get_person(), c.get_number()) for c in conjugations} == {
        ("1", "s"),
        ("2", "s"),
        ("3", "s"),
        ("3", "p"),
    }


@pytest.mark.parametrize(
    "infinitive", ["bruire", "échoir", "messeoir", "poindre", "seoir", "sourdre"]
)
def test_french_defective_present_preserves_third_persons(
    ccg: CompleteConjugator, infinitive: str
) -> None:
    conjugations = ccg.conjugate_mood_tense(
        infinitive, Moods.fr.Indicatif, Tenses.fr.Présent
    )
    assert {(c.get_person(), c.get_number()) for c in conjugations} == {
        ("3", "s"),
        ("3", "p"),
    }


def test_chaloir_present_only_preserves_third_person_singular(
    ccg: CompleteConjugator,
) -> None:
    conjugations = ccg.conjugate_mood_tense(
        "chaloir", Moods.fr.Indicatif, Tenses.fr.Présent
    )
    assert {(c.get_person(), c.get_number()) for c in conjugations} == {("3", "s")}


@pytest.mark.parametrize(
    "infinitive,expected",
    [
        ("s'agir", {("3", "s")}),
        ("s'ensuivre", {("3", "s"), ("3", "p")}),
        ("s'entraider", {("3", "s"), ("1", "p"), ("2", "p"), ("3", "p")}),
        ("s'entretuer", {("3", "s"), ("1", "p"), ("2", "p"), ("3", "p")}),
    ],
)
@pytest.mark.parametrize("tense", [Tenses.fr.Présent, Tenses.fr.PasséComposé])
def test_reflexive_defective_tenses_preserve_allowed_persons(
    ccg: CompleteConjugator,
    infinitive: str,
    expected: set[tuple[str, str]],
    tense: Tense,
) -> None:
    conjugations = ccg.conjugate_mood_tense(infinitive, Moods.fr.Indicatif, tense)
    assert {(c.get_person(), c.get_number()) for c in conjugations} == expected
    full_conjugation = ccg.conjugate(infinitive)[Moods.fr.Indicatif][tense]
    assert full_conjugation.get_data() == conjugations.get_data()


def test_reflexive_defect_does_not_limit_non_reflexive_verb(
    ccg: CompleteConjugator,
) -> None:
    ordinary = ccg.conjugate_mood_tense("agir", Moods.fr.Indicatif, Tenses.fr.Présent)
    assert ("1", "s") in {(c.get_person(), c.get_number()) for c in ordinary}
    assert ccg.conjugate_mood_tense(
        "s'agir", Moods.fr.Imperatif, Tenses.fr.ImperatifPrésent
    ).get_data() == []
    assert ccg.conjugate_mood_tense(
        "agir", Moods.fr.Imperatif, Tenses.fr.ImperatifPrésent
    ).get_data()


@pytest.mark.parametrize("infinitive", ["s'entraider", "s'entretuer"])
def test_reciprocal_imperative_retains_plural_forms(
    ccg: CompleteConjugator, infinitive: str
) -> None:
    conjugations = ccg.conjugate_mood_tense(
        infinitive, Moods.fr.Imperatif, Tenses.fr.ImperatifPrésent
    )
    assert {(c.get_person(), c.get_number()) for c in conjugations} == {
        ("1", "p"),
        ("2", "p"),
    }


def test_reflexive_rules_override_ordinary_rules(
    ccg: CompleteConjugator, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(
        DEFECTIVE_VERBS, "agir", {Moods.fr.Indicatif: {Tenses.fr.Présent: []}}
    )
    assert ccg.conjugate_mood_tense(
        "agir", Moods.fr.Indicatif, Tenses.fr.Présent
    ).get_data() == []
    assert ccg.conjugate_mood_tense(
        "s'agir", Moods.fr.Indicatif, Tenses.fr.Présent
    ).get_data()


@pytest.mark.parametrize(
    "infinitive",
    ["assavoir", "condouloir", "ester", "malfaire", "méfaire", "quérir", "ravoir"],
)
def test_infinitive_only_verbs_preserve_present_infinitive(
    ccg: CompleteConjugator, infinitive: str
) -> None:
    assert infinitive in ccg.get_infinitives()
    assert ccg.conjugate(infinitive)[Moods.fr.Infinitif][
        Tenses.fr.InfinitifPrésent
    ].get_data() == [{"c": [infinitive]}]


@pytest.mark.parametrize(
    "infinitive,mood,tense,expected",
    [
        ("avenir", Moods.fr.Participe, Tenses.fr.ParticipePresent, "avenant"),
        ("férir", Moods.fr.Participe, Tenses.fr.ParticipePassé, "féru"),
        ("issir", Moods.fr.Participe, Tenses.fr.ParticipePassé, "issu"),
        ("occire", Moods.fr.Participe, Tenses.fr.ParticipePassé, "occis"),
        ("reclore", Moods.fr.Indicatif, Tenses.fr.Présent, "je reclos"),
        ("revaloir", Moods.fr.Indicatif, Tenses.fr.FuturSimple, "je revaudrai"),
    ],
)
def test_new_known_defective_verbs_preserve_available_forms(
    ccg: CompleteConjugator, infinitive: str, mood: Mood, tense: Tense, expected: str
) -> None:
    assert infinitive in ccg.get_infinitives()
    conjugations = ccg.conjugate_mood_tense(infinitive, mood, tense)
    assert any(expected in c.get_conjugations() for c in conjugations)


def test_conjugator_predict_conjugation_er_verb_indicative_present(ccg: CompleteConjugator):
    if config.ENABLE_ML_PREDICTION:
        tc = ccg.conjugate_mood_tense("ubériser", Moods.fr.Indicatif, Tenses.fr.Présent)
        assert [c[0] for c in tc] == [
            "j'ubérise",
            "tu ubérises",
            "il ubérise",
            "elle ubérise",
            "on ubérise",
            "nous ubérisons",
            "vous ubérisez",
            "ils ubérisent",
            "elles ubérisent",
        ]


def test_conjugator_predict_conjugation_re_verb_indicative_present(ccg: CompleteConjugator):
    if config.ENABLE_ML_PREDICTION:
        tc = ccg.conjugate_mood_tense("brettre", Moods.fr.Indicatif, Tenses.fr.Présent)
        assert [c[0] for c in tc] == [
            "je brets",
            "tu brets",
            "il bret",
            "elle bret",
            "on bret",
            "nous brettons",
            "vous brettez",
            "ils brettent",
            "elles brettent",
        ]


def test_conjugate_passe_compose_with_avoir(ccg: CompleteConjugator):
    tc = ccg.conjugate_mood_tense("manger", Moods.fr.Indicatif, Tenses.fr.PasséComposé)
    assert [c[0] for c in tc] == [
        "j'ai mangé",
        "tu as mangé",
        "il a mangé",
        "elle a mangé",
        "on a mangé",
        "nous avons mangé",
        "vous avez mangé",
        "ils ont mangé",
        "elles ont mangé",
    ]


def test_conjugate_passe_compose_impersonal_neiger(ccg: CompleteConjugator):
    tc = ccg.conjugate_mood_tense("neiger", Moods.fr.Indicatif, Tenses.fr.PasséComposé)
    assert [c[0] for c in tc] == [
        "il a neigé",
        "elle a neigé",
        "on a neigé",
    ]


@pytest.mark.parametrize(
    "infinitive,participle",
    [
        ("clore", "clos"),
        ("déclore", "déclos"),
        ("éclore", "éclos"),
        ("enclore", "enclos"),
    ],
)
def test_conjugate_passe_compose_clore_family(
    ccg: CompleteConjugator, infinitive: str, participle: str
):
    tc = ccg.conjugate_mood_tense(
        infinitive, Moods.fr.Indicatif, Tenses.fr.PasséComposé
    )
    assert [c[0] for c in tc] == [
        f"j'ai {participle}",
        f"tu as {participle}",
        f"il a {participle}",
        f"elle a {participle}",
        f"on a {participle}",
        f"nous avons {participle}",
        f"vous avez {participle}",
        f"ils ont {participle}",
        f"elles ont {participle}",
    ]


def test_conjugate_passe_compose_frire(ccg: CompleteConjugator):
    tc = ccg.conjugate_mood_tense("frire", Moods.fr.Indicatif, Tenses.fr.PasséComposé)
    assert [c[0] for c in tc] == [
        "j'ai frit",
        "tu as frit",
        "il a frit",
        "elle a frit",
        "on a frit",
        "nous avons frit",
        "vous avez frit",
        "ils ont frit",
        "elles ont frit",
    ]


def test_conjugate_imperatif_passe_frire(ccg: CompleteConjugator):
    tc = ccg.conjugate_mood_tense(
        "frire", Moods.fr.Imperatif, Tenses.fr.ImperatifPassé
    )
    assert [c[0] for c in tc] == [
        "aie frit",
        "ayons frit",
        "ayez frit",
    ]


def test_conjugate_subjonctif_plus_que_parfait_choir(ccg: CompleteConjugator):
    tc = ccg.conjugate_mood_tense(
        "choir", Moods.fr.Subjonctif, Tenses.fr.PlusQueParfait
    )
    assert [c[0] for c in tc] == [
        "que j'eusse chu",
        "que tu eusses chu",
        "qu'il eût chu",
        "qu'elle eût chu",
        "qu'on eût chu",
        "que nous eussions chu",
        "que vous eussiez chu",
        "qu'ils eussent chu",
        "qu'elles eussent chu",
    ]


def test_conjugate_passe_compose_with_etre(ccg: CompleteConjugator):
    tc = ccg.conjugate_mood_tense("aller", Moods.fr.Indicatif, Tenses.fr.PasséComposé)
    assert [c[0] for c in tc] == [
        "je suis allée",
        "je suis allé",
        "tu es allée",
        "tu es allé",
        "il est allé",
        "elle est allée",
        "on est allée",
        "on est allé",
        "nous sommes allées",
        "nous sommes allés",
        "vous êtes allées",
        "vous êtes allés",
        "ils sont allés",
        "elles sont allées",
    ]


def test_conjugate_subjonctif_passe_with_avoir(ccg: CompleteConjugator):
    tc = ccg.conjugate_mood_tense("manger", Moods.fr.Subjonctif, Tenses.fr.Passé)
    assert [c[0] for c in tc] == [
        "que j'aie mangé",
        "que tu aies mangé",
        "qu'il ait mangé",
        "qu'elle ait mangé",
        "qu'on ait mangé",
        "que nous ayons mangé",
        "que vous ayez mangé",
        "qu'ils aient mangé",
        "qu'elles aient mangé",
    ]


def test_conjugate_subjonctif_passe_with_etre(ccg: CompleteConjugator):
    tc = ccg.conjugate_mood_tense("aller", Moods.fr.Subjonctif, Tenses.fr.Passé)
    assert [c[0] for c in tc] == [
        "que je sois allée",
        "que je sois allé",
        "que tu sois allée",
        "que tu sois allé",
        "qu'il soit allé",
        "qu'elle soit allée",
        "qu'on soit allée",
        "qu'on soit allé",
        "que nous soyons allées",
        "que nous soyons allés",
        "que vous soyez allées",
        "que vous soyez allés",
        "qu'ils soient allés",
        "qu'elles soient allées",
    ]


def test_conjugate_conditionnel_passe_with_avoir(ccg: CompleteConjugator):
    tc = ccg.conjugate_mood_tense("manger", Moods.fr.Conditionnel, Tenses.fr.Passé)
    assert [c[0] for c in tc] == [
        "j'aurais mangé",
        "tu aurais mangé",
        "il aurait mangé",
        "elle aurait mangé",
        "on aurait mangé",
        "nous aurions mangé",
        "vous auriez mangé",
        "ils auraient mangé",
        "elles auraient mangé",
    ]


def test_conjugate_conditionnel_passe_with_etre(ccg: CompleteConjugator):
    tc = ccg.conjugate_mood_tense("aller", Moods.fr.Conditionnel, Tenses.fr.Passé)
    assert [c[0] for c in tc] == [
        "je serais allée",
        "je serais allé",
        "tu serais allée",
        "tu serais allé",
        "il serait allé",
        "elle serait allée",
        "on serait allée",
        "on serait allé",
        "nous serions allées",
        "nous serions allés",
        "vous seriez allées",
        "vous seriez allés",
        "ils seraient allés",
        "elles seraient allées",
    ]


def test_conjugate_plusqueparfait_with_avoir(ccg: CompleteConjugator):
    tc = ccg.conjugate_mood_tense(
        "manger", Moods.fr.Indicatif, Tenses.fr.PlusQueParfait
    )
    assert [c[0] for c in tc] == [
        "j'avais mangé",
        "tu avais mangé",
        "il avait mangé",
        "elle avait mangé",
        "on avait mangé",
        "nous avions mangé",
        "vous aviez mangé",
        "ils avaient mangé",
        "elles avaient mangé",
    ]


def test_conjugate_plusqueparfait_with_etre(ccg: CompleteConjugator):
    tc = ccg.conjugate_mood_tense("aller", Moods.fr.Indicatif, Tenses.fr.PlusQueParfait)
    assert [c[0] for c in tc] == [
        "j'étais allée",
        "j'étais allé",
        "tu étais allée",
        "tu étais allé",
        "il était allé",
        "elle était allée",
        "on était allée",
        "on était allé",
        "nous étions allées",
        "nous étions allés",
        "vous étiez allées",
        "vous étiez allés",
        "ils étaient allés",
        "elles étaient allées",
    ]


def test_conjugate_subjonctif_plusqueparfait_with_avoir(ccg: CompleteConjugator):
    tc = ccg.conjugate_mood_tense(
        "manger", Moods.fr.Subjonctif, Tenses.fr.PlusQueParfait
    )
    assert [c[0] for c in tc] == [
        "que j'eusse mangé",
        "que tu eusses mangé",
        "qu'il eût mangé",
        "qu'elle eût mangé",
        "qu'on eût mangé",
        "que nous eussions mangé",
        "que vous eussiez mangé",
        "qu'ils eussent mangé",
        "qu'elles eussent mangé",
    ]


def test_conjugate_subjonctif_plusqueparfait_with_etre(ccg: CompleteConjugator):
    tc = ccg.conjugate_mood_tense(
        "aller", Moods.fr.Subjonctif, Tenses.fr.PlusQueParfait
    )
    assert [c[0] for c in tc] == [
        "que je fusse allée",
        "que je fusse allé",
        "que tu fusses allée",
        "que tu fusses allé",
        "qu'il fût allé",
        "qu'elle fût allée",
        "qu'on fût allée",
        "qu'on fût allé",
        "que nous fussions allées",
        "que nous fussions allés",
        "que vous fussiez allées",
        "que vous fussiez allés",
        "qu'ils fussent allés",
        "qu'elles fussent allées",
    ]


def test_conjugate_futur_anterieur_with_avoir(ccg: CompleteConjugator):
    tc = ccg.conjugate_mood_tense(
        "manger", Moods.fr.Indicatif, Tenses.fr.FuturAntérieur
    )
    assert [c[0] for c in tc] == [
        "j'aurai mangé",
        "tu auras mangé",
        "il aura mangé",
        "elle aura mangé",
        "on aura mangé",
        "nous aurons mangé",
        "vous aurez mangé",
        "ils auront mangé",
        "elles auront mangé",
    ]


def test_conjugate_futur_anterieur_with_etre(ccg: CompleteConjugator):
    tc = ccg.conjugate_mood_tense("aller", Moods.fr.Indicatif, Tenses.fr.FuturAntérieur)
    assert [c[0] for c in tc] == [
        "je serai allée",
        "je serai allé",
        "tu seras allée",
        "tu seras allé",
        "il sera allé",
        "elle sera allée",
        "on sera allée",
        "on sera allé",
        "nous serons allées",
        "nous serons allés",
        "vous serez allées",
        "vous serez allés",
        "ils seront allés",
        "elles seront allées",
    ]


def test_conjugate_passe_anterieur_with_avoir(ccg: CompleteConjugator):
    tc = ccg.conjugate_mood_tense(
        "manger", Moods.fr.Indicatif, Tenses.fr.PasséAntérieur
    )
    assert [c[0] for c in tc] == [
        "j'eus mangé",
        "tu eus mangé",
        "il eut mangé",
        "elle eut mangé",
        "on eut mangé",
        "nous eûmes mangé",
        "vous eûtes mangé",
        "ils eurent mangé",
        "elles eurent mangé",
    ]


def test_conjugate_passe_anterieur_with_être(ccg: CompleteConjugator):
    tc = ccg.conjugate_mood_tense("aller", Moods.fr.Indicatif, Tenses.fr.PasséAntérieur)
    assert [c[0] for c in tc] == [
        "je fus allée",
        "je fus allé",
        "tu fus allée",
        "tu fus allé",
        "il fut allé",
        "elle fut allée",
        "on fut allée",
        "on fut allé",
        "nous fûmes allées",
        "nous fûmes allés",
        "vous fûtes allées",
        "vous fûtes allés",
        "ils furent allés",
        "elles furent allées",
    ]


def test_conjugate_imperatif_passe_with_avoir(ccg: CompleteConjugator):
    tc = ccg.conjugate_mood_tense(
        "manger", Moods.fr.Imperatif, Tenses.fr.ImperatifPassé
    )
    assert [c[0] for c in tc] == [
        "aie mangé",
        "ayons mangé",
        "ayez mangé",
    ]


def test_conjugate_imperatif_passe_with_etre(ccg: CompleteConjugator):
    tc = ccg.conjugate_mood_tense("aller", Moods.fr.Imperatif, Tenses.fr.ImperatifPassé)
    assert [c[0] for c in tc] == [
        "sois allée",
        "sois allé",
        "soyons allées",
        "soyons allés",
        "soyez allées",
        "soyez allés",
    ]


def test_conjugate_invalid_mood(ccg: CompleteConjugator):
    with pytest.raises(InvalidMoodError):
        ccg.conjugate_mood("manger", "oops")


def test_conjugate_invalid_tense(ccg: CompleteConjugator):
    with pytest.raises(InvalidTenseError):
        ccg.conjugate_mood_tense("manger", Moods.fr.Indicatif, "oops")


def test_conjugator_find_template_template_not_found(ccg: CompleteConjugator):
    with pytest.raises(TemplateNotFoundError):
        ccg.find_template("oops")


@pytest.mark.parametrize(
    "query,expected_value",
    [
        ("lev", ["lever", "léviger", "levretter"]),
        ("Se lev", ["se lever", "se léviger", "se levretter"]),
        ("s'aim", ["s'aimanter", "s'aimer"]),
    ],
)
def test_conjugator_get_verbs_that_start_with(
    ccg: CompleteConjugator, query: str, expected_value: list[str]
):
    assert set(ccg.get_verbs_that_start_with(query, max_results=10)) == set(
        expected_value
    )


def test_conjugator_construct():
    CompleteConjugator(lang=Lang.fr)
