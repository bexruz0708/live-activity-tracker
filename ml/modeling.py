"""Taqqoslanadigan modellar: ikkita baseline va uchta kurs modeli (kNN, decision tree, Gaussian NB).

Hammasi feature massivi (n, 31) ustida ishlaydi. Yakuniy modelga `full_pipeline` WindowFeatures qadamini
qo'shib, bitta Pipeline qiladi.
"""
from dataclasses import dataclass

import numpy as np
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.dummy import DummyClassifier
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

from ml.features import FEATURE_NAMES, WindowFeatures

STILL = ("sitting", "standing")   # qimirlamay turish
MOVING = ("walking", "stairs_up", "stairs_down")


class ThresholdBaseline(BaseEstimator, ClassifierMixin):
    """Handbook'dagi 'smart baseline': harakat kuchi bo'yicha BITTA chegara.

    Kuchsiz harakat -> 'qimirlamayapti', kuchli -> 'harakatda'. Chegara o'quv ma'lumotida topiladi.
    Beshta faoliyatdan birini aytish uchun: past tomonga o'quvda eng ko'p uchragan 'tinch' faoliyat
    (o'tirish yoki turish), yuqori tomonga eng ko'p uchragan 'harakatdagi' faoliyat beriladi.
    """

    def __init__(self, feature="mag_std"):
        self.feature = feature

    def fit(self, X, y):
        X, y = np.asarray(X), np.asarray(y)
        column = X[:, FEATURE_NAMES.index(self.feature)]
        self.classes_ = np.unique(y)
        still = np.isin(y, STILL)

        # Eng yaxshi chegara: ikki guruhni (tinch / harakatda) eng yaxshi ajratadigani (balanslangan aniqlik)
        best_score, self.threshold_ = -1.0, float(np.median(column))
        if still.any() and (~still).any():
            for threshold in np.quantile(column, np.linspace(0.02, 0.98, 97)):
                below = column <= threshold
                recall_still = np.mean(below[still])
                recall_moving = np.mean(~below[~still])
                score = (recall_still + recall_moving) / 2
                if score > best_score:
                    best_score, self.threshold_ = score, float(threshold)

        self.low_label_ = self._most_common(y, STILL) or self.classes_[0]
        self.high_label_ = self._most_common(y, MOVING) or self.classes_[-1]
        return self

    @staticmethod
    def _most_common(y, group):
        labels, counts = np.unique(y[np.isin(y, group)], return_counts=True)
        return labels[np.argmax(counts)] if len(labels) else None

    def predict(self, X):
        column = np.asarray(X)[:, FEATURE_NAMES.index(self.feature)]
        return np.where(column <= self.threshold_, self.low_label_, self.high_label_)

    def predict_proba(self, X):
        predicted = self.predict(X)
        return (predicted[:, None] == self.classes_[None, :]).astype(float)


@dataclass
class Candidate:
    estimator: object   # feature massivi ustida ishlaydigan sklearn estimator
    what: str           # tajriba jurnali uchun: nima o'zgardi
    why: str            # ... nega sinab ko'rdik
    is_baseline: bool = False


def candidates() -> dict[str, Candidate]:
    """Hamma sinaladigan variantlar. Tajriba jurnalida har biri bitta qator bo'ladi."""
    scaled = lambda clf: Pipeline([("scale", StandardScaler()), ("clf", clf)])  # noqa: E731
    return {
        "dummy": Candidate(
            DummyClassifier(strategy="most_frequent"),
            "Dummy baseline (most frequent class)", "Reference point", is_baseline=True),
        "smart_threshold": Candidate(
            ThresholdBaseline(),
            "Smart baseline: one threshold on movement strength (mag_std)", "The rule to beat", is_baseline=True),
        "knn_k5": Candidate(
            scaled(KNeighborsClassifier(n_neighbors=5)),
            "kNN, k=5, 31 features, standardised", "First course model"),
        "knn_k15": Candidate(
            scaled(KNeighborsClassifier(n_neighbors=15)),
            "kNN, k=15", "Larger k should be less sensitive to individual people"),
        "tree_d4": Candidate(
            scaled(DecisionTreeClassifier(max_depth=4, min_samples_leaf=5, random_state=0)),
            "Decision tree, max depth 4", "Second course model; shallow tree generalises to new people"),
        "tree_d8": Candidate(
            scaled(DecisionTreeClassifier(max_depth=8, min_samples_leaf=5, random_state=0)),
            "Decision tree, max depth 8", "Does a deeper tree help or just memorise people?"),
        "gaussian_nb": Candidate(
            scaled(GaussianNB()),
            "Gaussian Naive Bayes", "Third course model; fast, few assumptions about people"),
    }


def full_pipeline(estimator) -> Pipeline:
    """Yakuniy model: WindowFeatures + (scaler) + klassifikator = BITTA Pipeline. Kirishi: xom oynalar."""
    steps = list(estimator.steps) if isinstance(estimator, Pipeline) else [("clf", estimator)]
    return Pipeline([("features", WindowFeatures())] + steps)
