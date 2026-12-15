"""Baseline oparty na regułach: triage po słowach kluczowych + najlepsza sekcja bazy wiedzy jako odpowiedź.

Nie potrzebuje klucza API. To punkt odniesienia dla LLM: jeśli LLM nie jest wyraźnie
lepszy od tych ~60 linii reguł, nie jest wart swojego kosztu.
"""
from .kb import Chunk
from .schemas import Decision

# Słowa kluczowe dla każdej kategorii (angielskie i kilka polskich).
CATEGORY_KEYWORDS = {
    "outage": ["down", "not load", "does not load", "blank page", "error 500", "outage",
               "something went wrong", "unavailable", "awaria"],
    "account_access": ["log in", "login", "password", "locked", "2fa", "authenticator", "sso",
                       "seat", "invite", "zalogować", "hasło", "zablokowane"],
    "data_import": ["import", "csv", "upload", "e101", "e102", "e103", "e104", "e105"],
    "reports": ["report", "dashboard", "mttr", "mtbf", "export", "raport"],
    "billing": ["invoice", "payment", "card", "refund", "vat", "downgrade", "subscription",
                "faktura", "płatność"],
}
# Słowa, które sugerują wysoki priorytet.
P1_KEYWORDS = ["nobody", "no one", "anyone", "all users", "whole company", "whole plant",
               "production is waiting", "production stopped"]
P2_KEYWORDS = ["urgent", "asap", "stuck", "go live", "every time", "since your update",
               "all our sites", "by mistake"]
# Pytania „jak to zrobić?” dostają najniższy priorytet P4.
QUESTION_WORDS = ["how ", "where ", "what ", "do you", "could you", "quick question",
                  "jak ", "gdzie "]


def baseline_decide(ticket_text: str, retrieved: list[tuple[Chunk, float]]) -> Decision:
    text = ticket_text.lower()

    # Kategoria = ta, której słowa kluczowe pojawiły się najczęściej.
    hits = {cat: sum(kw in text for kw in kws) for cat, kws in CATEGORY_KEYWORDS.items()}
    category = max(hits, key=hits.get)
    total_hits = sum(hits.values())
    if total_hits == 0:
        category, confidence = "other", 0.6
    else:
        confidence = round(hits[category] / total_hits, 2)

    if any(kw in text for kw in P1_KEYWORDS):
        priority = "P1"
    elif any(kw in text for kw in P2_KEYWORDS):
        priority = "P2"
    elif any(text.startswith(q) or f" {q}" in text for q in QUESTION_WORDS):
        priority = "P4"
    else:
        priority = "P3"

    # Odpowiedź = po prostu najlepiej pasująca sekcja bazy wiedzy (bez żadnej oceny, czy pasuje).
    answer, citations = "", []
    if retrieved:
        best, _ = retrieved[0]
        answer = f"{best.section}\n{best.text}\n\nSource: [{best.source}]"
        citations = [best.source]

    return Decision(
        category=category,
        priority=priority,
        confidence=confidence,
        answerable_from_kb=bool(retrieved),
        answer=answer,
        citations=citations,
        summary=ticket_text[:80],
        steps_to_reproduce=[],
    )
