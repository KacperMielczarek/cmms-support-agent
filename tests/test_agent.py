"""Testy pipeline'u z udawanym LLM, więc działają offline i za darmo."""
from conftest import ROOT
from support_agent.agent import SupportAgent
from support_agent.llm import user_message
from support_agent.schemas import Decision


def fake_llm(**overrides):
    """Udawany LLM: zwraca zawsze tę samą decyzję, którą można nadpisać w teście."""
    def decide(text, retrieved):
        values = dict(category="data_import", priority="P3", confidence=0.9,
                      answerable_from_kb=True, answer="Save the file as CSV UTF-8 [kb/import-csv.md].",
                      citations=["kb/import-csv.md"], summary="Uszkodzone znaki po imporcie",
                      steps_to_reproduce=["Import pliku CSV zapisanego w Excelu"])
        values.update(overrides)
        return Decision(**values), {"input_tokens": 100, "output_tokens": 50}
    return decide


TICKET = {"id": "X1", "customer": "Test Co", "text": "Polish letters are broken after the CSV import."}


def make_agent(**overrides):
    return SupportAgent(ROOT / "kb", mode="claude", decide_fn=fake_llm(**overrides))


def test_confident_answer_with_valid_citation_is_sent():
    result = make_agent().handle(TICKET)
    assert result.action == "answer"
    assert result.citations == ["kb/import-csv.md"]
    assert result.jira_draft is None


def test_low_confidence_escalates():
    result = make_agent(confidence=0.3).handle(TICKET)
    assert result.action == "escalate"
    assert any("Niska pewność" in r for r in result.escalation_reasons)


def test_made_up_citation_escalates():
    result = make_agent(citations=["kb/does-not-exist.md"]).handle(TICKET)
    assert result.action == "escalate"
    assert result.answer is None


def test_p1_always_escalates_with_jira_draft():
    result = make_agent(category="outage", priority="P1").handle(TICKET)
    assert result.action == "escalate"
    draft = result.jira_draft
    assert draft.priority == "P1"
    assert draft.component == "Platform"
    assert draft.issue_type == "Incident"
    assert "Test Co" in draft.summary


def test_outage_escalates_even_if_model_wants_to_answer():
    # Błąd aplikacji (np. powtarzający się błąd 500) idzie do zespołu technicznego,
    # nawet jeśli model jest pewny i ma cytat z bazy wiedzy.
    result = make_agent(category="outage", priority="P2", confidence=1.0).handle(TICKET)
    assert result.action == "escalate"
    assert any("Awaria" in r for r in result.escalation_reasons)


def test_answer_that_says_contact_support_escalates():
    result = make_agent(answer="This is not a known error. Please contact support.").handle(TICKET)
    assert result.action == "escalate"
    assert any("odsyła klienta do supportu" in r for r in result.escalation_reasons)


def test_refusal_escalates():
    agent = SupportAgent(ROOT / "kb", mode="claude", decide_fn=lambda t, r: (None, {}))
    result = agent.handle(TICKET)
    assert result.action == "escalate"
    assert "odmówił" in result.escalation_reasons[0]


def test_baseline_runs_offline_and_returns_valid_json():
    result = SupportAgent(ROOT / "kb", mode="baseline").handle(TICKET)
    assert result.category == "data_import"
    data = result.model_dump_json()
    assert '"ticket_id":"X1"' in data


def test_prompt_names_the_answer_language():
    assert user_message("Jak wyeksportować raport do PDF?", []).endswith("Write the answer in Polish.")
    assert user_message("How do I export a report?", []).endswith("Write the answer in English.")
