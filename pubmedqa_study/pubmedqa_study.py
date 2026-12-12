"""How much of a medical evidence label can be predicted without reading the evidence?

Data: PubMedQA-L (Jin et al., 2019; MIT licence): 1,000 research questions from PubMed titles, each with the
abstract's context paragraphs, its conclusion, and an expert label yes / no / maybe.

A claim checker should need the evidence. We train the same simple classifier (TF-IDF word and bigram features,
logistic regression, 10-fold cross-validation) on different inputs:
  majority        always the most common label
  question        the question alone (no evidence)
  context         the abstract's context paragraphs (the evidence, without the conclusion)
  question+context
  conclusion      the abstract's conclusion sentence(s) alone
If the question alone does well, the labels carry wording cues that a model can use without checking evidence.
Metrics: accuracy and macro-F1, with 95% bootstrap intervals over questions.
"""
from __future__ import annotations

import argparse
import json
import os

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import StratifiedKFold

PARQUET = "https://huggingface.co/datasets/qiaojin/PubMedQA/resolve/main/pqa_labeled/train-00000-of-00001.parquet"
INPUTS = ("majority", "question", "context", "question+context", "conclusion")
LABELS = ("yes", "no", "maybe")
SEED = 0


def load() -> pd.DataFrame:
    try:
        from datasets import load_dataset
        d = load_dataset("qiaojin/PubMedQA", "pqa_labeled", split="train").to_pandas()
    except Exception as e:  # noqa: BLE001
        print("datasets load failed, reading parquet:", e, flush=True)
        d = pd.read_parquet(PARQUET)
    return frame(d)


def frame(d: pd.DataFrame) -> pd.DataFrame:
    def ctx(c):
        c = c.get("contexts") if isinstance(c, dict) else c
        return " ".join(list(c)) if c is not None else ""
    return pd.DataFrame({"question": d["question"].astype(str), "context": d["context"].map(ctx),
                         "conclusion": d["long_answer"].astype(str),
                         "label": d["final_decision"].astype(str).str.lower()})


def text_for(df: pd.DataFrame, inp: str) -> pd.Series:
    if inp == "question+context":
        return df["question"] + " [SEP] " + df["context"]
    return df[inp]


def cv_predict(df: pd.DataFrame, inp: str, folds: int = 10) -> np.ndarray:
    y = df["label"].to_numpy()
    pred = np.empty(len(df), dtype=object)
    skf = StratifiedKFold(n_splits=folds, shuffle=True, random_state=SEED)
    for tr, te in skf.split(np.zeros(len(y)), y):
        if inp == "majority":
            vals, cnt = np.unique(y[tr], return_counts=True)
            pred[te] = vals[np.argmax(cnt)]
            continue
        X = text_for(df, inp)
        vec = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True, stop_words=None)
        Xtr = vec.fit_transform(X.iloc[tr]); Xte = vec.transform(X.iloc[te])
        m = LogisticRegression(max_iter=2000, C=4.0, class_weight="balanced")
        m.fit(Xtr, y[tr]); pred[te] = m.predict(Xte)
    return pred


def boot(y, p, metric, n=2000):
    rng = np.random.default_rng(SEED)
    idx = np.arange(len(y)); vals = []
    for _ in range(n):
        s = rng.choice(idx, len(idx))
        vals.append(metric(y[s], p[s]))
    return [float(np.quantile(vals, 0.025)), float(np.quantile(vals, 0.975))]


def run(df: pd.DataFrame, out: str, folds: int = 10) -> dict:
    os.makedirs(out, exist_ok=True)
    y = df["label"].to_numpy()
    macro = lambda a, b: f1_score(a, b, average="macro", labels=list(LABELS), zero_division=0)  # noqa: E731
    res = {"n": int(len(df)), "label_share": {k: float((y == k).mean()) for k in LABELS}, "folds": folds,
           "results": {}}
    preds = {}
    for inp in INPUTS:
        p = cv_predict(df, inp, folds)
        preds[inp] = p
        r = {"accuracy": float(accuracy_score(y, p)), "accuracy_ci": boot(y, p, accuracy_score),
             "macro_f1": float(macro(y, p)), "macro_f1_ci": boot(y, p, macro),
             "per_label_f1": {k: float(f1_score(y, p, labels=[k], average="macro", zero_division=0)) for k in LABELS}}
        res["results"][inp] = r
        print(f"{inp:17s} acc {r['accuracy']:.3f} {np.round(r['accuracy_ci'], 3)}  macro-F1 {r['macro_f1']:.3f}",
              flush=True)
    pd.DataFrame({"label": y, **{f"pred_{k}": v for k, v in preds.items()}}).to_csv(
        os.path.join(out, "predictions.csv"), index=False)
    with open(os.path.join(out, "summary.json"), "w") as fh:
        json.dump(res, fh, indent=1)
    return res


def figure(res: dict, path: str):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    names = {"majority": "Majority label", "question": "Question only", "context": "Evidence only",
             "question+context": "Question +\nevidence", "conclusion": "Conclusion only"}
    k = list(res["results"]); x = np.arange(len(k)); w = 0.38
    fig, ax = plt.subplots(figsize=(9, 4.2))
    for i, (m, c, lab) in enumerate([("accuracy", "#1f5fbf", "Accuracy"), ("macro_f1", "#f2c12e", "Macro-F1")]):
        v = [res["results"][j][m] for j in k]
        ci = np.array([res["results"][j][f"{m}_ci"] for j in k])
        ax.bar(x + (i - 0.5) * w, v, w, color=c, label=lab, edgecolor="white",
               yerr=[np.array(v) - ci[:, 0], ci[:, 1] - np.array(v)], capsize=3)
    ax.set_xticks(x); ax.set_xticklabels([names[j] for j in k]); ax.set_ylim(0, 1)
    ax.set_title(f"PubMedQA-L (n = {res['n']}): what the same classifier gets from each input (95% CI)")
    ax.spines[["top", "right"]].set_visible(False); ax.grid(axis="y", alpha=0.3); ax.legend(frameon=False)
    fig.tight_layout(); fig.savefig(path, dpi=160)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="pubmedqa_study/results")
    a = ap.parse_args()
    df = load()
    print("questions", len(df), df["label"].value_counts().to_dict(), flush=True)
    res = run(df, a.out)
    figure(res, os.path.join(a.out, "pubmedqa_inputs.png"))


if __name__ == "__main__":
    main()
