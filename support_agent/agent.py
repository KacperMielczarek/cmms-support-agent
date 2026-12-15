"""Pipeline: wyszukanie -> decyzja (LLM albo baseline) -> reguły bezpieczeństwa -> odpowiedź albo eskalacja."""
from pathlib import Path

from .baseline import baseline_decide
from .kb import KnowledgeBase
from .schemas import AgentResult, Decision, JiraDraft, RetrievedChunk

MIN_CONFIDENCE = 0.6  # poniżej tej pewności agent nie odpowiada sam
MIN_RETRIEVAL_SCORE = 0.15  # poniżej tego wyniku uznajemy, że w bazie wiedzy nie ma pasującego źródła
TOP_K = 4  # ile fragmentów bazy wiedzy dostaje model

# Komponent w Jirze dla każdej kategorii zgłoszenia.
COMPONENTS = {
    "outage": "Platform", "account_access": "Auth & Users", "data_import": "Import",
    "reports": "Reporting", "billing": "Billing", "other": "General",
}

# Agent JEST supportem. Odpowiedź „skontaktuj się z supportem” to brak odpowiedzi,
# więc takie zgłoszenie od razu przekazujemy człowiekowi.
CONTACT_SUPPORT_PHRASES = ["contact support", "contact our support", "contact the support",
                           "skontaktuj się z supportem", "skontaktuj się z pomocą techniczną",
                           "skontaktuj się z działem wsparcia"]


def escalation_reasons(decision: Decision, retrieved, valid_sources: set[str]) -> list[str]:
    """Reguły w kodzie, a nie w prompcie: model nie może ich „przegadać”.

    Każda reguła, która się spełni, dodaje powód. Jeśli lista nie jest pusta, zgłoszenie
    trafia do człowieka.
    """
    reasons = []
    if decision.priority == "P1":
        reasons.append("Incydent P1: zawsze obsługuje go dyżurny inżynier")
    if decision.category == "outage":
        # Awarie i błędy (np. powtarzający się błąd 500) naprawia zespół techniczny.
        # Pierwsza linia nie powinna odpowiadać klientowi ogólnikiem z bazy wiedzy.
        reasons.append("Awaria lub błąd aplikacji: wymaga zespołu technicznego")
    if not retrieved or retrieved[0][1] < MIN_RETRIEVAL_SCORE:
        reasons.append("Brak pasującego artykułu w bazie wiedzy")
    if not decision.answerable_from_kb:
        reasons.append("Model ocenił, że baza wiedzy nie odpowiada na to zgłoszenie")
    if decision.answerable_from_kb and any(p in decision.answer.lower() for p in CONTACT_SUPPORT_PHRASES):
        reasons.append("Odpowiedź odsyła klienta do supportu: sprawę musi przejąć człowiek")
    if decision.confidence < MIN_CONFIDENCE:
        reasons.append(f"Niska pewność modelu ({decision.confidence:.2f} < {MIN_CONFIDENCE})")
    if decision.answerable_from_kb and not any(c in valid_sources for c in decision.citations):
        # Chroni przed zmyślonymi źródłami: cytat musi być jednym z artykułów, które model naprawdę dostał.
        reasons.append("Odpowiedź nie cytuje żadnego z wyszukanych artykułów")
    return reasons


def build_jira_draft(ticket: dict, decision: Decision, reasons: list[str]) -> JiraDraft:
    """Szkic ticketu do Jiry dla człowieka. W v1 nigdzie go nie wysyłamy, to tylko JSON."""
    return JiraDraft(
        issue_type="Incident" if decision.category == "outage" else "Support request",
        summary=f"[{ticket.get('customer', 'Klient')}] {decision.summary}",
        description=(
            f"Wiadomość klienta:\n{ticket['text']}\n\n"
            f"Dlaczego agent eskalował: {'; '.join(reasons)}"
        ),
        steps_to_reproduce=decision.steps_to_reproduce,
        priority=decision.priority,
        component=COMPONENTS[decision.category],
        labels=["ai-triage", decision.category],
    )


class SupportAgent:
    def __init__(self, kb_dir: str | Path = "kb", mode: str = "baseline", decide_fn=None):
        self.kb = KnowledgeBase(kb_dir)
        self.mode = mode
        if decide_fn is not None:  # w testach podstawiamy tu udawany LLM
            self.decide_fn = decide_fn
        elif mode == "claude":
            from .llm import claude_decide
            self.decide_fn = claude_decide
        elif mode == "gemini":
            from .llm import gemini_decide
            self.decide_fn = gemini_decide
        else:
            self.decide_fn = lambda text, retrieved: (baseline_decide(text, retrieved), {})

    def handle(self, ticket: dict) -> AgentResult:
        """Obsługuje jedno zgłoszenie i zwraca jeden obiekt wyniku (później zapisywany jako JSON)."""
        retrieved = self.kb.search(ticket["text"], k=TOP_K)
        decision, usage = self.decide_fn(ticket["text"], retrieved)

        if decision is None:  # model odmówił albo nie zwrócił poprawnej odpowiedzi
            decision = Decision(category="other", priority="P3", confidence=0.0,
                                answerable_from_kb=False, answer="", citations=[],
                                summary=ticket["text"][:80], steps_to_reproduce=[])
            reasons = ["Model odmówił albo nie zwrócił poprawnej odpowiedzi"]
        else:
            valid_sources = {c.source for c, _ in retrieved}
            reasons = escalation_reasons(decision, retrieved, valid_sources)

        escalate = bool(reasons)
        return AgentResult(
            ticket_id=ticket["id"],
            mode=self.mode,
            category=decision.category,
            priority=decision.priority,
            confidence=round(decision.confidence, 2),
            action="escalate" if escalate else "answer",
            answer=None if escalate else decision.answer,
            citations=[] if escalate else decision.citations,
            escalation_reasons=reasons,
            jira_draft=build_jira_draft(ticket, decision, reasons) if escalate else None,
            retrieved=[RetrievedChunk(source=c.source, section=c.section, score=round(s, 3))
                       for c, s in retrieved],
            input_tokens=usage.get("input_tokens", 0),
            output_tokens=usage.get("output_tokens", 0),
        )
