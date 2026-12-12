import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pubmedqa_study"))
import pubmedqa_study as pq  # noqa: E402


def _fake(n=300, seed=0):
    rng = np.random.default_rng(seed)
    lab = rng.choice(["yes", "no", "maybe"], n, p=[0.55, 0.33, 0.12])
    word = {"yes": "improved outcomes", "no": "no difference found", "maybe": "unclear results"}
    raw = pd.DataFrame({
        "question": [f"Does drug {i % 7} help patients?" for i in range(n)],
        "context": [{"contexts": [f"We studied {i} patients.", "Methods were standard."], "labels": ["A", "B"]}
                    for i in range(n)],
        "long_answer": [f"Treatment showed {word[l]} in trial {i}." for i, l in enumerate(lab)],
        "final_decision": lab})
    return pq.frame(raw)


def test_frame_and_inputs():
    df = _fake(20)
    assert list(df.columns) == ["question", "context", "conclusion", "label"]
    assert "Methods" in df.context.iloc[0]
    assert "[SEP]" in pq.text_for(df, "question+context").iloc[0]


def test_run_conclusion_beats_question(tmp_path):
    res = pq.run(_fake(), str(tmp_path), folds=5)
    R = res["results"]
    assert R["conclusion"]["accuracy"] > 0.9
    assert R["question"]["macro_f1"] < 0.6
    assert R["majority"]["accuracy"] > 0.4
    pq.figure(res, str(tmp_path / "f.png"))
