from typing import Tuple, Union, Any

from sklearn.feature_selection import SelectFromModel
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.linear_model import SGDClassifier

TRAINING_RANDOM_SEED = 42
VerbTemplatePair = Tuple[str, str]  # (verb, template)
Vectorizer = Union[CountVectorizer, Any]
FeatureSelector = Union[SelectFromModel, Any]
Classifier = Union[SGDClassifier, Any]
