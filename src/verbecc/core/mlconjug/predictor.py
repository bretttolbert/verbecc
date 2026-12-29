from typing import Callable, Tuple, cast
import numpy as np

from verbecc.core.defs.types.lang_code import LangCodeISO639_1
from verbecc.core.defs.types.exceptions import ConjugatorError, VerbNotFoundError

from verbecc.core.mlconjug.model import Model
from verbecc.core.mlconjug.model_utils import load_model, save_model
from verbecc.core.mlconjug.data_set import DataSet
from verbecc.core.mlconjug.mltypes import VerbTemplatePair
from verbecc.core.utils.logging_utils import LoggingUtils
from verbecc.core.utils.template_utils import get_verb_stem

# cspell:ignore proba


class TemplatePredictor:
    def __init__(
        self, verb_template_pairs: list[VerbTemplatePair], lang: LangCodeISO639_1
    ) -> None:
        self._logger = LoggingUtils.get_logger(self.__class__.__name__)
        self.lang = lang
        self.data_set = DataSet(verb_template_pairs)
        model = load_model(lang)
        if model:
            self._logger.info("Loaded existing model from zip file.")
        else:
            self._logger.info("Could not load existing model, training new model...")
            model = Model(lang=lang)
            model.train(self.data_set.train_input, self.data_set.train_labels)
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
        for column in np.argsort(-scores, kind="stable"):
            template = self.data_set.templates[int(classes[column])]
            try:
                if stem_for_template is None:
                    get_verb_stem(original, template, self.lang)
                else:
                    stem_for_template(original, template)
            except ConjugatorError:
                continue
            return (template, float(scores[column]))
        raise VerbNotFoundError(f"No compatible conjugation template found for {original}")
