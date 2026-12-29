# pyright: reportPrivateUsage=false

import pytest
import numpy as np
from types import SimpleNamespace

from verbecc.core.conjugator.complete_conjugator import CompleteConjugator
from verbecc.core.defs.types.lang_code import LangCodeISO639_1 as Lang
from verbecc.core.defs.types.data.verb import Verb
from verbecc.core.defs.types.data.verbs import Verbs
from verbecc.core.defs.types.exceptions import VerbNotFoundError
from verbecc.core.defs.types.exceptions import ConjugatorError
from verbecc.core.defs.types.mood import Moods
from verbecc.core.defs.types.tense import Tenses
from verbecc.core.mlconjug.data_set import DataSet
from verbecc.core.mlconjug.predictor import TemplatePredictor
from verbecc.core.mlconjug import predictor as predictor_module
from verbecc.core.mlconjug.feature_extract import extract_verb_features
from verbecc.core.inflectors.lang.fr import InflectorFr
from verbecc.core.utils.config.verbecc_config_util import VerbeccConfigUtil

config = VerbeccConfigUtil().load_config()


@pytest.fixture(scope="module")
def verb_template_pairs():
    inf = InflectorFr()
    yield [(v.infinitive, v.template) for v in inf.get_verbs()]


# cspell:ignore rler arler
def test_extract_verb_features():
    if config.ENABLE_ML_PREDICTION:
        assert extract_verb_features("parler", Lang.fr, (2, 7)) == [
            "END=er",
            "END=ler",
            "END=rler",
            "END=arler",
            "END=parler",
            "START=pa",
            "START=par",
            "START=parl",
            "START=parle",
            "START=parler",
            "LEN=6",
            "VOW_NUM=2",
            "CONS_NUM=4",
            "V/C=0.5",
        ]


def test_DataSet_construct_conjugation_templates_dict(
    verb_template_pairs: list[tuple[str, str]],
):
    if config.ENABLE_ML_PREDICTION:
        conjugation_templates_dict = DataSet(verb_template_pairs).conjugation_templates_dict
        assert "abaisser" in conjugation_templates_dict["aim:er"]


def test_DataSet_split_test_train(
    verb_template_pairs: list[tuple[str, str]],
):
    if config.ENABLE_ML_PREDICTION:
        ds = DataSet(verb_template_pairs)
        assert ds.min_threshold == 8
        assert ds.split_proportion == 0.5
        assert len(ds.train_input) == len(ds.train_labels)
        assert len(ds.test_input) == len(ds.test_labels)
        for verb in ds.test_input:
            assert verb not in ds.train_input
        test_verb = ds.test_input[0]
        train_verb = ds.train_input[0]
        test_template = next(p[1] for p in verb_template_pairs if p[0] == test_verb)
        train_template = next(p[1] for p in verb_template_pairs if p[0] == train_verb)
        assert (
            ds.templates[ds.test_labels[ds.test_input.index(test_verb)]]
            == test_template
        )
        assert (
            ds.templates[ds.train_labels[ds.train_input.index(train_verb)]]
            == train_template
        )


def test_mlconjug_template_predictor(
    verb_template_pairs: list[tuple[str, str]],
):
    if config.ENABLE_ML_PREDICTION:
        predictor = TemplatePredictor(verb_template_pairs, lang=Lang.fr)
        template, prediction_score = predictor.predict("parler")
        assert template == "aim:er"
        assert prediction_score > 0.97


@pytest.fixture
def mock_prediction_model(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("verbecc.core.defs.types.data.verbs.config.ENABLE_ML_PREDICTION", True)

    def predict_proba(_verbs: list[str]) -> np.ndarray:
        return np.array([[0.1, 0.7, 0.2]])

    def predict(_verbs: list[str]) -> list[int]:
        return [0]

    pipeline = SimpleNamespace(
        classes_=np.array([2, 0, 1]),
        predict_proba=predict_proba,
    )
    model = SimpleNamespace(pipeline=pipeline, predict=predict)

    def load_model(_lang: Lang) -> SimpleNamespace:
        return model

    monkeypatch.setattr(predictor_module, "load_model", load_model)


def test_prediction_selects_highest_ranked_compatible_template(
    mock_prediction_model: None,
) -> None:
    predictor = TemplatePredictor(
        [("dépecer", "dép:ecer"), ("mettre", "m:ettre"), ("nuire", "nui:re")],
        lang=Lang.fr,
    )
    assert predictor.predict("brettre") == ("m:ettre", pytest.approx(0.2))


def test_prediction_fails_clearly_if_no_template_is_compatible(
    mock_prediction_model: None,
) -> None:
    predictor = TemplatePredictor(
        [("dépecer", "dép:ecer"), ("mettre", "m:ettre"), ("nuire", "nui:re")],
        lang=Lang.fr,
    )
    with pytest.raises(VerbNotFoundError, match="compatible.*xyz"):
        predictor.predict("xyz")


def test_prediction_preserves_catalan_loose_matching(mock_prediction_model: None) -> None:
    predictor = TemplatePredictor(
        [("jaure", "j:aure"), ("marcar", "marc:ar"), ("descendre", "ten:dre")],
        lang=Lang.ca,
    )
    assert predictor.predict("jeure") == ("j:aure", pytest.approx(0.7))


def test_prediction_checks_original_infinitive_not_stripped_query(
    mock_prediction_model: None,
) -> None:
    verbs = Verbs(
        Lang.fr,
        [Verb("dépecer", "dép:ecer"), Verb("mettre", "m:ettre"), Verb("nuire", "nu:ire")],
    )
    with pytest.raises(VerbNotFoundError, match="compatible.*bréttre"):
        verbs.find_verb_by_infinitive("bréttre")


def test_inflector_filters_with_its_own_stem_rules(
    mock_prediction_model: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    predictor = TemplatePredictor(
        [("dépecer", "dép:ecer"), ("mettre", "m:ettre"), ("nuire", "nui:re")],
        lang=Lang.fr,
    )
    inflector = InflectorFr()
    monkeypatch.setattr(inflector._verbs, "template_predictor", predictor)
    original = inflector.get_verb_stem_from_template_name

    def custom_stem(infinitive: str, template: str) -> str:
        if template == "m:ettre":
            raise ConjugatorError("Not compatible with this inflector")
        return original(infinitive, template)

    monkeypatch.setattr(inflector, "get_verb_stem_from_template_name", custom_stem)
    result = inflector.find_verb_by_infinitive("brettre")
    assert result.template == "nui:re"
    assert result.pred_score == pytest.approx(0.1)


def test_conjugation_uses_compatible_prediction(
    mock_prediction_model: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    conjugator = CompleteConjugator(lang=Lang.fr)
    predictor = TemplatePredictor(
        [("dépecer", "dép:ecer"), ("mettre", "m:ettre"), ("nuire", "nui:re")],
        lang=Lang.fr,
    )
    monkeypatch.setattr(conjugator._get_inflector()._verbs, "template_predictor", predictor)
    conjugations = conjugator.conjugate_mood_tense(
        "brettre", Moods.fr.Indicatif, Tenses.fr.Présent
    )
    assert [c[0] for c in conjugations] == [
        "je brets", "tu brets", "il bret", "elle bret", "on bret",
        "nous brettons", "vous brettez", "ils brettent", "elles brettent",
    ]
