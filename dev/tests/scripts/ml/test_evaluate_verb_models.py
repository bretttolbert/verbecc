from types import SimpleNamespace

import numpy as np
import pytest

from dev.scripts.ml import evaluate_verb_models
from verbecc.core.defs.types.lang_code import LangCodeISO639_1 as Lang


def test_evaluation_reports_rare_and_incompatible_predictions(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    pairs = [(f"verb{i}er", "aim:er") for i in range(10)]
    pairs += [("finir", "fin:ir"), ("rougir", "fin:ir"), ("vendre", "ven:dre")]
    trained: list[str] = []

    class FakeModel:
        def __init__(self, lang: Lang) -> None:
            self.pipeline = SimpleNamespace(
                classes_=np.array([0, 1, 2]),
                predict_proba=self.predict_proba,
            )

        def predict_proba(self, words: list[str]) -> np.ndarray:
            return np.tile([0.6, 0.3, 0.1], (len(words), 1))

        def train(self, samples: list[str], labels: list[int]) -> None:
            trained.extend(samples)

    monkeypatch.setattr(evaluate_verb_models, "Model", FakeModel)
    result = evaluate_verb_models.evaluate(pairs, Lang.fr)
    assert result == {
        "language": "fr",
        "train": 7,
        "held_out": 6,
        "singleton_templates_not_held_out": 1,
        "rare_held_out": 1,
        "rare_correct": 1,
        "raw_incompatible": 1,
        "no_compatible_template": 0,
        "correct": 6,
    }
    assert len(trained) == 7
    assert "vendre" in trained


def test_evaluation_counts_missing_compatible_templates(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakeModel:
        def __init__(self, lang: Lang) -> None:
            self.pipeline = SimpleNamespace(
                classes_=np.array([0, 1]),
                predict_proba=self.predict_proba,
            )

        def predict_proba(self, words: list[str]) -> np.ndarray:
            return np.tile([0.6, 0.4], (len(words), 1))

        def train(self, samples: list[str], labels: list[int]) -> None:
            pass

    monkeypatch.setattr(evaluate_verb_models, "Model", FakeModel)
    result = evaluate_verb_models.evaluate(
        [("xyz1", "aim:er"), ("xyz2", "aim:er"), ("xyz3", "fin:ir"), ("xyz4", "fin:ir")],
        Lang.fr,
    )
    assert result["held_out"] == 2
    assert result["raw_incompatible"] == 2
    assert result["no_compatible_template"] == 2
    assert result["correct"] == 0


@pytest.mark.parametrize("lang", [Lang.ca, Lang.es, Lang.fr, Lang.it, Lang.pt, Lang.ro])
def test_evaluation_loads_each_language(lang: Lang) -> None:
    pairs = evaluate_verb_models.load_pairs(lang)
    assert pairs
    assert all(verb and template for verb, template in pairs)
