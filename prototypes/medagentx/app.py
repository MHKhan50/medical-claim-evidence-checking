import os

import requests
import streamlit as st
from agents import run_pipeline
from dotenv import load_dotenv

load_dotenv()
st.set_page_config(page_title="MedAgentX AI", page_icon="🏥", layout="wide")
st.title("🏥 MedAgentX AI")
st.caption("Local multi-agent clinical research assistant — educational prototype only")

st.warning(
    "Not for diagnosis, treatment, prescribing, or clinical triage. "
    "Use synthetic/de-identified data only. A qualified clinician must independently review all output."
)

with st.sidebar:
    st.header("Local Ollama settings")
    base_url = st.text_input("Ollama URL", os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"))
    model = st.text_input("Model", os.getenv("OLLAMA_MODEL", "qwen2.5:7b"))
    if st.button("Check Ollama connection"):
        try:
            response = requests.get(base_url.rstrip("/") + "/api/tags", timeout=5)
            response.raise_for_status()
            models = [m.get("name", "") for m in response.json().get("models", [])]
            st.success("Ollama is reachable.")
            st.write("Installed models:", ", ".join(models) if models else "None listed")
        except Exception as exc:
            st.error(f"Connection failed: {exc}")

sample = """[SYNTHETIC EXAMPLE — NOT A REAL PATIENT]
Age group: adult
Presenting context: fatigue reported for several weeks.
Synthetic laboratory values:
- Haemoglobin: 10.8 g/dL
- MCV: 74 fL
- Ferritin: 8 ng/mL
No personal identifiers or real patient details are included.
"""
clinical_text = st.text_area(
    "Enter synthetic or de-identified clinical information",
    value=sample,
    height=220,
    help="Do not enter identifiable patient information."
)

if st.button("Run MedAgentX analysis", type="primary"):
    if not clinical_text.strip():
        st.warning("Enter some text first.")
    else:
        with st.spinner("Running six local analysis stages..."):
            try:
                st.session_state["medagentx_report"] = run_pipeline(clinical_text, base_url, model)
            except Exception as exc:
                st.error(f"Analysis failed: {exc}")

if "medagentx_report" in st.session_state:
    st.subheader("Draft clinical research summary")
    st.markdown(st.session_state["medagentx_report"])
    st.download_button(
        "Download Markdown report",
        st.session_state["medagentx_report"],
        file_name="medagentx_clinical_research_summary.md",
        mime="text/markdown"
    )
