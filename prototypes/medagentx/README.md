# MedAgentX: clinical text evidence agents (prototype)

**Local multi-agent research prototype for evidence-grounded clinical decision support.**

MedAgentX demonstrates a six-stage workflow over user-provided, de-identified clinical text. It is an educational/research prototype, not a medical device, diagnostic system, or substitute for a licensed clinician.

## Features
- Six transparent analysis stages: patient-data summary, literature context, risk-flag screening, differential-support summary, evidence verification, and clinical report drafting.
- Local LLM inference through Ollama.
- Markdown report export.
- Synthetic example data included.
- No external patient-data upload by this application.

## Requirements
- macOS
- Python 3.10+
- Ollama installed and running
- An installed model, e.g. `qwen2.5:7b`, `mistral:7b`, or `llama3.2:3b`

## Run
```bash
ollama serve
# Skip the next command if qwen2.5:7b is already installed:
ollama pull qwen2.5:7b

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
streamlit run app.py
```

## Safe-use rules
- Use synthetic or properly de-identified data only. Do not enter names, dates of birth, addresses, medical record numbers, or other identifiers.
- Do not use outputs to diagnose, prescribe, triage, or make treatment decisions.
- Risk labels are exploratory flags generated from text, not validated clinical scores.
- Verify every medical statement against current authoritative guidance and qualified clinical review.
- Do not claim clinical accuracy or safety without a properly designed and approved validation study.

## Suggested GitHub repository
`prototypes/medagentx`
