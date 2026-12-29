# pyright: reportPrivateUsage=false

import pytest
import numpy as np
import logging
import random
import pickle
from collections import Counter
from types import SimpleNamespace
from typing import Callable, cast
from pathlib import Path
from sklearn.exceptions import ConvergenceWarning

from verbecc.core.conjugator.complete_conjugator import CompleteConjugator
from verbecc.core.defs.types.lang_code import LangCodeISO639_1 as Lang
from verbecc.core.defs.types.data.verb import Verb
from verbecc.core.defs.types.data.verbs import Verbs
from verbecc.core.defs.types.exceptions import VerbNotFoundError
from verbecc.core.defs.types.exceptions import ConjugatorError
from verbecc.core.defs.types.mood import Moods
from verbecc.core.defs.types.tense import Tenses
from verbecc.core.mlconjug.data_set import DataSet
from verbecc.core.mlconjug.model import Model
from verbecc.core.mlconjug.predictor import TemplatePredictor
from verbecc.core.mlconjug import predictor as predictor_module
from verbecc.core.mlconjug import model_utils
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


def test_training_split_is_reproducible_without_mutating_input_or_global_random() -> None:
    pairs = [(f"verb{i:02d}", "first" if i < 12 else "second") for i in range(24)]
    original = pairs.copy()
    initial_state = random.getstate()
    try:
        random.seed(731)
        state = random.getstate()
        first = DataSet(pairs)
        assert pairs == original
        assert random.getstate() == state
        random.seed(913)
        second = DataSet(pairs)
    finally:
        random.setstate(initial_state)
    assert first.train_input == second.train_input
    assert first.train_labels == second.train_labels
    assert first.test_input == second.test_input
    assert first.test_labels == second.test_labels


def test_model_training_is_reproducible() -> None:
    samples = ["parler", "manger", "chanter", "aimer", "finir", "grandir", "rougir", "choisir"]
    labels = [0, 0, 0, 0, 1, 1, 1, 1]
    first, second = Model(lang=Lang.fr), Model(lang=Lang.fr)
    initial_state = np.random.get_state()
    try:
        np.random.seed(123)
        first.train(samples, labels)
        np.random.seed(987)
        second.train(samples, labels)
    finally:
        np.random.set_state(initial_state)
    assert first.predict(["sourir", "jouer"]) == second.predict(["sourir", "jouer"])
    first_proba = cast(Callable[[list[str]], np.ndarray], getattr(first.pipeline, "predict_proba"))
    second_proba = cast(Callable[[list[str]], np.ndarray], getattr(second.pipeline, "predict_proba"))
    np.testing.assert_array_equal(first_proba(["sourir", "jouer"]), second_proba(["sourir", "jouer"]))


@pytest.mark.parametrize(
    ("stage", "parameter"),
    [
        ("feature selector", "feature_selector__estimator__max_iter"),
        ("classifier", "classifier__max_iter"),
    ],
)
def test_training_logs_iteration_limit_without_suppressing_convergence_warning(
    caplog: pytest.LogCaptureFixture,
    stage: str,
    parameter: str,
) -> None:
    samples = ["parler", "manger", "chanter", "aimer", "finir", "grandir", "rougir", "choisir"]
    labels = [0, 0, 0, 0, 1, 1, 1, 1]
    model = Model(lang=Lang.fr)
    set_params = cast(Callable[..., object], getattr(model.pipeline, "set_params"))
    set_params(**{parameter: 1})
    caplog.set_level(logging.INFO, logger="verbecc")
    with pytest.warns(ConvergenceWarning):
        model.train(samples, labels)
    assert "fr" in caplog.text
    assert f"{stage} reached its iteration limit" in caplog.text


@pytest.fixture
def temporary_model_cache(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "data" / "models").mkdir(parents=True)
    monkeypatch.chdir(tmp_path)

    def files(_package: str) -> Path:
        return tmp_path

    monkeypatch.setattr(model_utils, "files", files)


@pytest.fixture
def small_training_pairs() -> list[tuple[str, str]]:
    return [
        ("parler", "aim:er"), ("chanter", "aim:er"),
        ("manger", "aim:er"), ("aimer", "aim:er"),
        ("finir", "fin:ir"), ("grandir", "fin:ir"),
        ("rougir", "fin:ir"), ("choisir", "fin:ir"),
    ]


def test_model_cache_reuses_persisted_template_labels(
    temporary_model_cache: None,
    small_training_pairs: list[tuple[str, str]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    first = TemplatePredictor(small_training_pairs, Lang.fr)
    first_result = first.predict("jouer")

    def unexpected_train(_self: Model, _samples: list[str], _labels: list[int]) -> None:
        pytest.fail("A valid cached model should not be retrained")

    monkeypatch.setattr(Model, "train", unexpected_train)
    second = TemplatePredictor(small_training_pairs, Lang.fr)
    assert second.predict("jouer") == first_result
    assert second.model.template_names == tuple(second.data_set.templates)
    second.data_set.templates.reverse()
    assert second.predict("jouer") == first_result


def test_production_model_trains_on_all_examples(
    temporary_model_cache: None,
    small_training_pairs: list[tuple[str, str]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    pairs = small_training_pairs + [(f"verb{i}er", "aim:er") for i in range(10)]
    calls: list[list[tuple[str, str]]] = []
    original_train = Model.train

    def tracked_train(self: Model, samples: list[str], labels: list[int]) -> None:
        templates = sorted({template for _, template in pairs})
        calls.append([(sample, templates[label]) for sample, label in zip(samples, labels)])
        original_train(self, samples, labels)

    monkeypatch.setattr(Model, "train", tracked_train)
    predictor = TemplatePredictor(pairs, Lang.fr)
    assert predictor.data_set.test_input
    assert len(calls) == 1
    assert Counter(calls[0]) == Counter(pairs)


@pytest.mark.parametrize(
    "change",
    [
        "new_template", "remove_template", "changed_verb", "changed_assignment",
        "reordered", "legacy", "version", "sklearn_version", "language", "mapping",
    ],
)
def test_model_cache_retrains_when_training_data_or_metadata_changes(
    temporary_model_cache: None,
    small_training_pairs: list[tuple[str, str]],
    monkeypatch: pytest.MonkeyPatch,
    change: str,
) -> None:
    previous = TemplatePredictor(small_training_pairs, Lang.fr)
    cached = pickle.loads(pickle.dumps(previous.model))
    changed = small_training_pairs.copy()
    if change == "new_template":
        changed.append(("xyzre", "aaa:re"))
    elif change == "remove_template":
        changed = [(verb, "aim:er") for verb, _ in changed]
        changed += [("vendre", "ven:dre"), ("prendre", "ven:dre")]
    elif change == "changed_verb":
        changed[0] = ("jouer", "aim:er")
    elif change == "changed_assignment":
        changed[0] = ("parler", "fin:ir")
    elif change == "reordered":
        changed.reverse()
    elif change == "legacy":
        del cached.template_names
    elif change == "version":
        cached.training_version = -1
    elif change == "sklearn_version":
        cached.sklearn_version = "old-version"
    elif change == "language":
        cached.lang = Lang.es
    elif change == "mapping":
        assert cached.template_names is not None
        cached.template_names = tuple(reversed(cached.template_names))

    def load_model(_lang: Lang) -> Model:
        return cached

    monkeypatch.setattr(predictor_module, "load_model", load_model)
    calls: list[Model] = []
    original_train = Model.train

    def tracked_train(self: Model, samples: list[str], labels: list[int]) -> None:
        calls.append(self)
        original_train(self, samples, labels)

    monkeypatch.setattr(Model, "train", tracked_train)
    updated = TemplatePredictor(changed, Lang.fr)
    assert calls == [updated.model]
    assert updated.model is not cached
    assert updated.model.template_names == tuple(updated.data_set.templates)


@pytest.fixture
def mock_prediction_model(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("verbecc.core.defs.types.data.verbs.config.ENABLE_ML_PREDICTION", True)

    def predict_proba(_verbs: list[str]) -> np.ndarray:
        return np.array([[0.1, 0.7, 0.2]])

    def train(_verbs: list[str], _labels: list[int]) -> None:
        pass

    pipeline = SimpleNamespace(
        classes_=np.array([2, 0, 1]),
        predict_proba=predict_proba,
    )
    def make_model(lang: Lang) -> SimpleNamespace:
        return SimpleNamespace(pipeline=pipeline, train=train)

    def load_model(_lang: Lang) -> None:
        return None

    def save_model(_model: object) -> str:
        return "mock"

    monkeypatch.setattr(predictor_module, "load_model", load_model)
    monkeypatch.setattr(predictor_module, "Model", make_model)
    monkeypatch.setattr(predictor_module, "save_model", save_model)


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


@pytest.mark.parametrize(
    ("infinitive", "expected"),
    [("ÉXOTISER", "éxotiser"), ("EXOTISER", "exotiser")],
)
def test_unknown_verb_prediction_preserves_accents(
    mock_prediction_model: None,
    monkeypatch: pytest.MonkeyPatch,
    infinitive: str,
    expected: str,
) -> None:
    verbs = Verbs(
        Lang.fr,
        [Verb("aimer", "aim:er"), Verb("finir", "fin:ir"), Verb("parler", "parl:er")],
    )
    assert verbs.template_predictor is not None
    inputs: list[str] = []

    def predict_proba(words: list[str]) -> np.ndarray:
        inputs.extend(words)
        return np.array([[0.1, 0.7, 0.2]])

    monkeypatch.setattr(verbs.template_predictor.model.pipeline, "predict_proba", predict_proba)
    result = verbs.find_verb_by_infinitive(infinitive)
    assert inputs == [expected]
    assert result.infinitive == expected
    assert result.predicted


@pytest.mark.parametrize("infinitive", ["ÊTRE", "ETRE"])
def test_known_verb_lookup_still_ignores_accents_before_prediction(
    mock_prediction_model: None, infinitive: str
) -> None:
    verbs = Verbs(
        Lang.fr,
        [Verb("aimer", "aim:er"), Verb("finir", "fin:ir"), Verb("être", "êt:re")],
    )
    result = verbs.find_verb_by_infinitive(infinitive)
    assert result.infinitive == "être"
    assert not result.predicted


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
