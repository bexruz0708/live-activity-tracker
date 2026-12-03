"""Baholash: ball hisoblash, odamlar bo'yicha cross-validation, eng yomon xatolar ro'yxati."""
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_recall_fscore_support
from sklearn.model_selection import GroupKFold, train_test_split

from ml import ACTIVITIES


def scores(y_true, y_pred) -> dict:
    """Asosiy metrika macro F1 (har faoliyat teng vaznda). Qo'shimcha: aniqlik, har faoliyat bo'yicha, chalkashlik jadvali."""
    labels = [a for a in ACTIVITIES if a in set(y_true) | set(y_pred)]
    precision, recall, f1, support = precision_recall_fscore_support(
        y_true, y_pred, labels=labels, zero_division=0)
    return {
        "macro_f1": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "per_class": {
            label: {"precision": float(p), "recall": float(r), "f1": float(f), "support": int(s)}
            for label, p, r, f, s in zip(labels, precision, recall, f1, support)
        },
        "labels": labels,
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=labels).tolist(),  # qatorlar = haqiqiy, ustunlar = bashorat
    }


def group_cv(estimator, X, y, groups, n_splits: int) -> dict:
    """Odamlar bo'yicha cross-validation: bir odam bir vaqtda yo faqat o'qitishda, yo faqat tekshirishda bo'ladi.

    Qaytaradi: fold ballari, o'rtacha/og'ish va 'out-of-fold' bashoratlar (har oyna o'zi ko'rmagan odamlar
    ustida o'qitilgan model tomonidan baholangan). Ular xatolar tahlili uchun kerak.
    """
    X, y, groups = np.asarray(X), np.asarray(y), np.asarray(groups)
    classes = np.unique(y)
    oof_pred = np.empty(len(y), dtype=object)
    oof_proba = np.zeros((len(y), len(classes)))
    fold_f1, fold_acc = [], []

    for train_idx, test_idx in GroupKFold(n_splits=n_splits).split(X, y, groups):
        model = clone(estimator).fit(X[train_idx], y[train_idx])
        pred = model.predict(X[test_idx])
        oof_pred[test_idx] = pred
        proba = model.predict_proba(X[test_idx])
        for col, label in enumerate(model.classes_):          # fold o'quvida bo'lmagan klass bo'lsa, ehtimoli 0 qoladi
            oof_proba[test_idx, int(np.where(classes == label)[0][0])] = proba[:, col]
        fold_f1.append(f1_score(y[test_idx], pred, average="macro", zero_division=0))
        fold_acc.append(accuracy_score(y[test_idx], pred))

    return {
        "macro_f1_mean": float(np.mean(fold_f1)),
        "macro_f1_std": float(np.std(fold_f1)),
        "accuracy_mean": float(np.mean(fold_acc)),
        "n_splits": n_splits,
        "classes": [str(c) for c in classes],
        "oof_pred": oof_pred,
        "oof_proba": oof_proba,
    }


def random_split_f1(estimator, X, y, seed: int = 0) -> float:
    """Tasodifiy bo'linish (oynalar bo'yicha). Bir yozuvdagi oynalar bir-biriga juda o'xshaydi, shuning uchun
    bu ball odatda yolg'on yaxshi chiqadi. Odamlar bo'yicha balldan qanchalik katta ekanini ko'rsatish uchun."""
    X_tr, X_te, y_tr, y_te = train_test_split(np.asarray(X), np.asarray(y), test_size=0.25, random_state=seed, stratify=y)
    pred = clone(estimator).fit(X_tr, y_tr).predict(X_te)
    return float(f1_score(y_te, pred, average="macro", zero_division=0))


def worst_predictions(meta: pd.DataFrame, y, oof_pred, oof_proba, classes, n: int = 20) -> pd.DataFrame:
    """Xatolar tahlili varag'i uchun: haqiqiy javobga eng kam ehtimol bergan n ta oyna.

    Error = 1 - (haqiqiy klassga berilgan ehtimol). Cause va Note ustunlarini qo'lda to'ldirasiz."""
    y = np.asarray(y)
    classes = list(classes)
    p_true = np.array([oof_proba[i, classes.index(label)] for i, label in enumerate(y)])
    order = np.argsort(p_true)[:n]
    rows = meta.reset_index(drop=True).iloc[order]
    return pd.DataFrame({
        "Example ID": rows["id"].to_numpy(),
        "True value": y[order],
        "Predicted": np.asarray(oof_pred)[order],
        "Error": np.round(1 - p_true[order], 3),
        "Cause": "",
        "Note": "",
        "Person": rows["user_id"].to_numpy(),
        "Phone": rows["phone_model"].to_numpy(),
        "Session": rows["session_id"].to_numpy(),
    })
