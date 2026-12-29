import hashlib
import json
from typing import Callable, Tuple, cast
import numpy as np
import sklearn

from verbecc.core.defs.types.lang_code import LangCodeISO639_1
from verbecc.core.defs.types.exceptions import ConjugatorError, VerbNotFoundError

from verbecc.core.mlconjug.model import Model
from verbecc.core.mlconjug.model_utils import load_model, save_model
from verbecc.core.mlconjug.data_set import DataSet
from verbecc.core.mlconjug.mltypes import TRAINING_RANDOM_SEED, VerbTemplatePair
from verbecc.core.utils.logging_utils import LoggingUtils
from verbecc.core.utils.template_utils import get_verb_stem

# cspell:ignore proba

# Increment when the model pipeline or training data selection changes.
TRAINING_VERSION = 2


class TemplatePredictor:
    def __init__(
        self, verb_template_pairs: list[VerbTemplatePair], lang: LangCodeISO639_1
    ) -> None:
        self._logger = LoggingUtils.get_logger(self.__class__.__name__)
        self.lang = lang
        self.data_set = DataSet(verb_template_pairs)
        template_names = tuple(self.data_set.templates)
        fingerprint = hashlib.sha256(
            json.dumps(
                [TRAINING_RANDOM_SEED, verb_template_pairs],
                ensure_ascii=False,
                separators=(",", ":"),
            ).encode("utf-8")
        ).hexdigest()
        model = load_model(lang)
        if model is not None and (
            model.lang != lang
            or getattr(model, "template_names", None) != template_names
            or getattr(model, "training_fingerprint", None) != fingerprint
            or getattr(model, "training_version", None) != TRAINING_VERSION
            or getattr(model, "sklearn_version", None) != sklearn.__version__
        ):
            self._logger.warning(
                "Cached model for %s is missing metadata or does not match the current "
                "training data or software version; retraining.", lang
            )
            model = None
        if model:
            self._logger.info("Loaded existing model from zip file.")
        else:
            self._logger.info("Could not load existing model, training new model...")
            model = Model(lang=lang)
            model.train(
                self.data_set.train_input + self.data_set.test_input,
                self.data_set.train_labels + self.data_set.test_labels,
            )
            model.template_names = template_names
            model.training_fingerprint = fingerprint
            model.training_version = TRAINING_VERSION
            model.sklearn_version = sklearn.__version__
            zip_filename = save_model(model)
            self._logger.info(
                "Model training complete. Model saved to %s.", zip_filename
            )
        self.model = model
        return

    def predict(
        self,
        verb: str,
        infinitive: str | None = None,
        stem_for_template: Callable[[str, str], str] | None = None,
    ) -> Tuple[str, float]:
        original = (verb if infinitive is None else infinitive).lower()
        predict_proba_fn = cast(
            Callable[[list[str]], np.ndarray],
            getattr(self.model.pipeline, "predict_proba"),
        )
        scores = predict_proba_fn([verb])[0]
        classes: np.ndarray = self.model.pipeline.classes_
        template_names = self.model.template_names
        if template_names is None:
            raise RuntimeError("Model is missing its template label mapping")
        return select_template(scores, classes, template_names, original, self.lang, stem_for_template)


def select_template(
    scores: np.ndarray,
    classes: np.ndarray,
    template_names: tuple[str, ...],
    infinitive: str,
    lang: LangCodeISO639_1,
    stem_for_template: Callable[[str, str], str] | None = None,
) -> Tuple[str, float]:
    for column in np.argsort(-scores, kind="stable"):
        template = template_names[int(classes[column])]
        try:
            if stem_for_template is None:
                get_verb_stem(infinitive, template, lang)
            else:
                stem_for_template(infinitive, template)
        except ConjugatorError:
            continue
        return (template, float(scores[column]))
    raise VerbNotFoundError(f"No compatible conjugation template found for {infinitive}")
