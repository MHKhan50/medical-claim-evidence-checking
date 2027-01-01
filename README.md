# Medical claim evidence checking: drug-label claims and a PubMedQA shortcut study

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25132830.svg)](https://doi.org/10.5281/zenodo.25132830)

Version 0.1.0

A lightweight, reproducible **Agentic NLP** benchmark for checking whether medication-safety claims are supported by evidence in official Structured Product Label (SPL) documents.

**Main finding (real data):** The question alone gives as much as the evidence.

## Real-data study: can an evidence label be predicted without the evidence?

`pubmedqa_study/pubmedqa_study.py` uses PubMedQA-L (Jin et al., 2019; MIT licence): 1,000 research questions from
PubMed titles, each with the abstract's context paragraphs, its conclusion, and an expert label (yes 55%,
no 34%, maybe 11%). A claim checker should need the evidence, so the same simple classifier
(TF-IDF words and bigrams, logistic regression, 10-fold cross-validation) is trained on different inputs.
95% bootstrap intervals over questions in brackets.

| Input | Accuracy | Macro-F1 | F1 on "maybe" |
|---|---|---|---|
| Majority label | 0.552 (0.52-0.58) | 0.237 (0.23-0.25) | 0.00 |
| Question only | 0.519 (0.49-0.55) | 0.396 (0.37-0.43) | 0.11 |
| Evidence only (abstract context) | 0.567 (0.54-0.60) | 0.386 (0.36-0.41) | 0.03 |
| Question + evidence | 0.569 (0.54-0.60) | 0.392 (0.36-0.42) | 0.05 |
| Conclusion only | 0.673 (0.64-0.70) | 0.519 (0.49-0.55) | 0.15 |

![PubMedQA inputs](pubmedqa_study/results/pubmedqa_inputs.png)

Findings:

1. **The question alone gives as much as the evidence.** Question-only macro-F1 is 0.40 and evidence-only
   0.39, with overlapping intervals; adding the evidence to the question does not help (0.39). A word-level
   model reads the label from how the question is phrased about as well as from the study it asks about.
2. **The two inputs get different questions right.** Of the 1,000 questions, 36% are right from both, 16% only from
   the question and 21% only from the evidence, so the question carries a separate cue, not a weaker copy of the
   evidence.
3. **Only the conclusion clearly helps** (macro-F1 0.52, accuracy 0.67), and "maybe" stays hard from every
   input (F1 at most 0.15).
4. For claim-checking systems this means a score on PubMedQA should be read against a question-only baseline; a
   system that matches it has not shown that it uses the evidence.

Limits: one simple classifier, not a language model; 1,000 questions; the expert-labelled split only. Kaggle CPU
notebook: `notebooks/pubmedqa_inputs_cpu.ipynb`.

## Research objective
Evaluate a tool-using agent pipeline that plans a search, retrieves DailyMed label passages, verifies a claim against the retrieved text, and audits whether the final answer is properly grounded.

**This is a research prototype, not a medical device.** It does not diagnose, prescribe, recommend treatment, or make patient-specific decisions. A result of `insufficient_evidence` means the retrieved material did not establish the claim; it does not mean the claim is false.

## Agent architecture
1. **Planner agent**: decomposes a claim into medication and evidence-search terms.
2. **Retrieval agent**: calls the public DailyMed REST API and fetches an SPL record.
3. **Evidence verifier**: ranks label sections/passages with TF-IDF similarity and assigns a conservative research label.
4. **Citation auditor**: checks that each evidence item retains its label URL and source identity.
5. **Orchestrator**: runs the agents in sequence and emits a machine-readable trace.

The benchmark intentionally exposes the intermediate trace so tool use and evidence provenance can be evaluated.

## Quick start (macOS)
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
pytest -q
medevidence --help
medevidence demo
```

## Live retrieval
```bash
medevidence check --drug "ibuprofen" --claim "The label contains a warning about gastrointestinal bleeding."
```
DailyMed access requires an internet connection. The API is read-only. API failures are reported rather than replaced with invented evidence.

## Output labels
- `supported`: retrieved label text has a strong lexical match to the claim.
- `contradicted`: **not automatically emitted in v0.1.0**; absence of a matching passage is not proof of contradiction.
- `insufficient_evidence`: evidence is missing or too weak.

The initial version favours precision and abstention over unsupported conclusions. A future study should add human-annotated claim/evidence pairs, semantic entailment models, calibration, and blinded expert review.

## Reproducibility
- Python 3.9+
- CPU-only; no GPU required
- TF-IDF retrieval baseline (scikit-learn)
- JSON trace includes agent steps, retrieved passages, source URL, and scores
- `pytest -q` runs offline tests

## Data and ethics
No patient data is collected. Live evidence is retrieved from public drug-label records. Product labels are manufacturer-submitted labeling available through the U.S. National Library of Medicine's DailyMed service. Labels are not a substitute for professional clinical judgement. The prototype must not be used to make care decisions.

## Primary references
- DailyMed Web Services (NLM): https://dailymed.nlm.nih.gov/dailymed/app-support-web-services.cfm
- What is DailyMed? (NLM): https://support.nlm.nih.gov/knowledgebase/article/KA-04892/en-us
- RxNav / NLM API documentation: https://lhncbc.nlm.nih.gov/RxNav/APIs/

## Related prototype: MedAgentX

`prototypes/medagentx/` holds an earlier local multi-agent prototype over de-identified clinical text (summary, literature context, risk flags, evidence check and report draft). It is kept here because it works on the same question as this benchmark: is a clinical claim supported by the evidence? It is a research prototype, not a medical device.

## Limitations

- **Real-data study:** One simple classifier, not a language model; 1,000 questions; the expert-labelled split only.

## Licence

MIT. See `LICENSE`.

## How to cite

```bibtex
@software{hussain2026medevidence,
  author = {Hussain, Muzammal},
  title  = {{Medical claim evidence checking: drug-label claims and a PubMedQA shortcut study}},
  year   = {2026},
  url    = {https://github.com/MHKhan50/medical-claim-evidence-checking}
}
```

## Checking claims people actually make

`medevidence post` takes a post or a question, in English, Urdu or Roman Urdu, and checks every claim in it against
the DailyMed label; the benchmark and the PubMedQA study are unchanged.

```bash
medevidence post "Ibuprofen hamal mein mehfooz hai. Bachon ko 400 mg de sakte hain." --drugs ibuprofen --lang ur-roman --html cards.html
```

| Part | What it does |
|---|---|
| Language | Roman Urdu and Urdu medical words (hamal, doodh pilana, gurde, khurak...) turned into the label's English words |
| Single claims | a post split into one claim each, each tied to the drug it names |
| Three answers | supported, contradicted (e.g. "safe in pregnancy" against "not recommended in pregnancy"), or not enough evidence, with the label sentence, section and link |
| Numbers | doses in the claim compared with the label's numbers in the same unit |
| Care | a note for any claim about children, the label's version and date, and "ask a pharmacist" in every plain answer |
| Does it read the evidence? | `evidence_sensitivity` runs any judge with the evidence, with none and with opposite evidence |
| Output | JSON and claim cards (HTML) |

## Charts and tables for a report or paper

```bash
python -m medevidence_agentbench.cli post @posts.txt --drugs ibuprofen,metformin --json checked.json
python -m medevidence_agentbench.cli report checked.json --out report/
```

The `report` command writes:
- `verdicts.png`: how many claims were supported, contradicted, had not enough evidence, or were not checked;
- `by_drug.png`: the same counts for each drug;
- the table as `table.md` (Markdown) and `table.tex` (LaTeX with booktabs), ready for a paper.

The charts use four colours only: green for supported, red for contradicted, yellow for not enough evidence, and blue
for not checked.

## A simple page

```bash
python -m medevidence_agentbench.cli serve          # http://127.0.0.1:8796
```

Write one or more medicine names and a claim, or paste a post in English, Urdu or Roman Urdu. The page shows a card
for each claim:
- whether the official label (DailyMed) supports it, contradicts it, or does not say;
- the label's own words;
- advice to ask a pharmacist or doctor.

The label is fetched live, so the computer needs internet. If DailyMed cannot be reached, the page says so and does
not guess.


## Use it as an MCP server

MCP (Model Context Protocol) is the open standard agents and AI apps use to find and call each other's tools.
`medevidence-mcp` (or `python -m medevidence_agentbench.mcp_server`) starts medevidence_agentbench as an MCP server over stdio, with no extra packages:
its commands become tools that MUAVİN, other agents, or any MCP client can call. Commands that serve, send, publish
or delete are not offered, so a person still takes those steps. A client configuration looks like:

```json
{"mcpServers": {"medevidence": {"command": "medevidence-mcp"}}}
```

## Authors

**Muzammal Hussain**

Software engineer, data scientist and AI researcher based in Glasgow, United Kingdom (ORCID: [0009-0001-2570-5686](https://orcid.org/0009-0001-2570-5686)).

## Medicine pairs from the labels

`medevidence interactions warfarin aspirin metformin` checks every pair: each label's interaction, contraindication
and warning sections are searched for the other medicine, and matching sentences are copied with the link.
"Not mentioned" is never reported as safe. MediBridge uses this for the medicines in a patient's letter
(`--labels`).

## Papers from MUAVİN's deep research

Run `muavin deepresearch "your question" --out folder`, then `medevidence check --drug metformin --claim "..." --research folder`. Related papers (title, year, venue, DOI)
are added as background reading, kept apart from the primary evidence; they never change a verdict or a figure.

## UK labels (SmPC)

`medevidence check --drug metformin --claim "..." --smpc metformin_smpc.pdf` uses a UK Summary of Product
Characteristics, downloaded by you from products.mhra.gov.uk or medicines.org.uk, as the label. It is split into its
numbered sections (4.1 indications, 4.3 contraindications, 4.5 interactions, 4.8 undesirable effects...) and cited
as `smpc:<file>#section-<n>`. The tool does not download from those sites.
