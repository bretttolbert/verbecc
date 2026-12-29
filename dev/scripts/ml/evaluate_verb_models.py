"""Evaluate template prediction on a deterministic, stratified holdout."""

import argparse
from collections import Counter
from importlib.resources import files
import json
from typing import Callable, cast

import numpy as np
from lxml import etree

from verbecc.core.defs.constants.grammar_defines import SUPPORTED_LANGUAGES
from verbecc.core.defs.types.exceptions import ConjugatorError, VerbNotFoundError
from verbecc.core.defs.types.lang_code import LangCodeISO639_1
from verbecc.core.mlconjug.data_set import DataSet
from verbecc.core.mlconjug.mltypes import VerbTemplatePair
from verbecc.core.mlconjug.model import Model
from verbecc.core.mlconjug.predictor import select_template
from verbecc.core.parsers.verb_parser import VerbParser
from verbecc.core.utils.template_utils import get_verb_stem


def load_pairs(lang: LangCodeISO639_1) -> list[VerbTemplatePair]:
    source = files("verbecc.data.xml.verbs").joinpath(f"verbs-{lang}.xml")
    root = etree.fromstring(source.read_bytes())
    if root.tag != f"verbs-{lang}":
        raise ValueError(f"Unexpected root element in {source}: {root.tag}")
    parser = VerbParser()
    verbs = [parser.parse(child) for child in root if child.tag == "v"]
    return sorted((verb.infinitive, verb.template) for verb in verbs)


def evaluate(pairs: list[VerbTemplatePair], lang: LangCodeISO639_1) -> dict[str, int | str]:
    # Keep one or more examples of every template in training, including singletons.
    dataset = DataSet(pairs, threshold=1)
    if not dataset.test_input:
        raise ValueError(f"No held-out examples for {lang}")
    counts = Counter(template for _, template in pairs)
    model = Model(lang=lang)
    model.train(dataset.train_input, dataset.train_labels)
    predict_proba = cast(Callable[[list[str]], np.ndarray], getattr(model.pipeline, "predict_proba"))
    probabilities = predict_proba(dataset.test_input)
    classes: np.ndarray = model.pipeline.classes_
    templates = tuple(dataset.templates)
    result: dict[str, int] = {
        "train": len(dataset.train_input),
        "held_out": len(dataset.test_input),
        "singleton_templates_not_held_out": sum(count == 1 for count in counts.values()),
        "rare_held_out": 0,
        "rare_correct": 0,
        "raw_incompatible": 0,
        "no_compatible_template": 0,
        "correct": 0,
    }
    for verb, label, scores in zip(dataset.test_input, dataset.test_labels, probabilities):
        expected = templates[label]
        rare = counts[expected] <= 8
        if rare:
            result["rare_held_out"] += 1
        top = templates[int(classes[int(np.argmax(scores))])]
        try:
            get_verb_stem(verb, top, lang)
        except ConjugatorError:
            result["raw_incompatible"] += 1
        try:
            predicted, _ = select_template(scores, classes, templates, verb, lang)
        except VerbNotFoundError:
            result["no_compatible_template"] += 1
            continue
        if predicted == expected:
            result["correct"] += 1
            if rare:
                result["rare_correct"] += 1
    return {"language": str(lang), **result}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lang", choices=list(SUPPORTED_LANGUAGES), help="evaluate one language (default: all)")
    args = parser.parse_args()
    languages = [LangCodeISO639_1(args.lang)] if args.lang else SUPPORTED_LANGUAGES
    for lang in languages:
        print(json.dumps(evaluate(load_pairs(lang), lang), ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
