"""Demo w Streamlit: streamlit run app.py"""
import json
import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from support_agent.agent import SupportAgent

load_dotenv()
st.set_page_config(page_title="FixFlow Support Agent", page_icon="🛠️", layout="wide")


@st.cache_resource
def get_agent(mode: str) -> SupportAgent:
    """Agent tworzony raz na tryb (Streamlit uruchamia skrypt od nowa po każdym kliknięciu)."""
    return SupportAgent("kb", mode=mode)


# Przykładowe zgłoszenia z danych testowych do wyboru w panelu bocznym.
examples = {t["id"] + " - " + t["text"][:60]: t
            for t in json.loads(Path("data/tickets.json").read_text(encoding="utf-8"))}

st.title("🛠️ FixFlow Support Agent")
st.caption("Triage → odpowiedź z bazy wiedzy z cytatami → albo eskalacja ze szkicem ticketu do Jiry. "
           "FixFlow to fikcyjny system CMMS, wszystkie dane są zmyślone.")

with st.sidebar:
    # Tryby LLM pokazujemy tylko wtedy, gdy w .env jest odpowiedni klucz API.
    modes = [m for m, key in [("gemini", "GEMINI_API_KEY"), ("claude", "ANTHROPIC_API_KEY")] if os.getenv(key)]
    mode = st.radio("Tryb", modes + ["baseline"],
                    help="gemini / claude = LLM ze strukturalnym wyjściem, baseline = reguły na słowach kluczowych (bez klucza API)")
    if not modes:
        st.info("Brak GEMINI_API_KEY lub ANTHROPIC_API_KEY w .env - dostępny jest tylko tryb baseline.")
    choice = st.selectbox("Wczytaj przykładowe zgłoszenie", ["(napisz własne)"] + list(examples))

default = examples[choice]["text"] if choice in examples else ""
text = st.text_area("Zgłoszenie klienta", value=default, height=120)

if st.button("Uruchom agenta", type="primary", disabled=not text.strip()):
    with st.spinner("Agent analizuje zgłoszenie..."):
        result = get_agent(mode).handle({"id": "UI-1", "customer": "Klient demo", "text": text})

    c1, c2, c3, c4 = st.columns([3, 1, 1, 3])  # szersze kolumny na dłuższe nazwy (np. account_access)
    c1.metric("Kategoria", result.category)
    c2.metric("Priorytet", result.priority)
    c3.metric("Pewność", f"{result.confidence:.2f}")
    c4.metric("Akcja", "✅ odpowiedź" if result.action == "answer" else "🙋 eskalacja")

    if result.action == "answer":
        st.subheader("Odpowiedź dla klienta")
        st.markdown(result.answer)
        st.write("Źródła: " + ", ".join(f"`{c}`" for c in result.citations))
    else:
        st.subheader("Przekazane do człowieka")
        for reason in result.escalation_reasons:
            st.write(f"- {reason}")
        st.subheader("Szkic ticketu do Jiry")
        st.json(result.jira_draft.model_dump())

    with st.expander("Wyszukane fragmenty bazy wiedzy"):
        st.table([r.model_dump() for r in result.retrieved])
    with st.expander("Surowy wynik JSON"):
        st.json(result.model_dump())
