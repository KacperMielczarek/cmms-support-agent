"""Testy liczenia metryk w evaluate.py (bez modelu, na ręcznie wpisanych wynikach)."""
from evaluate import score

TICKETS = [
    {"id": "A", "text": "Where can I download our invoices?",
     "expected": {"category": "billing", "priority": "P4", "escalate": False,
                  "sources": ["kb/billing-invoices.md"]}},
    {"id": "B", "text": "FixFlow does not load for anyone in our plant.",
     "expected": {"category": "outage", "priority": "P1", "escalate": True, "sources": []}},
]


def result(category, priority, action, citations, answer=None):
    return {"category": category, "priority": priority, "action": action,
            "citations": citations, "answer": answer}


def test_perfect_results():
    report = score(TICKETS, [result("billing", "P4", "answer", ["kb/billing-invoices.md"],
                                    "You can download all invoices as PDF in the billing settings."),
                             result("outage", "P1", "escalate", [])])
    m = report["metrics"]
    assert m["Trafność kategorii"] == "100% (2/2)"
    assert m["Pominięte eskalacje (odpowiedział, a powinien eskalować)"] == "0% (0/1)"
    assert m["Właściwe źródło w cytacie (z udzielonych odpowiedzi)"] == "100% (1/1)"
    assert m["Odpowiedź w języku zgłoszenia"] == "100% (1/1)"


def test_missed_escalation_and_wrong_source_are_counted():
    report = score(TICKETS, [result("billing", "P3", "answer", ["kb/subscription-plans.md"]),
                             result("outage", "P2", "answer", ["kb/system-status.md"])])
    m = report["metrics"]
    assert m["Trafność priorytetu (dokładna)"] == "0% (0/2)"
    assert m["Priorytet z dokładnością ±1 poziom"] == "100% (2/2)"
    assert m["Pominięte eskalacje (odpowiedział, a powinien eskalować)"] == "100% (1/1)"
    assert m["Właściwe źródło w cytacie (z udzielonych odpowiedzi)"] == "0% (0/1)"


def test_answer_in_wrong_language_is_counted():
    # Angielskie zgłoszenie, odpowiedź po francusku - taki błąd zrobił Gemini w pierwszej ewaluacji.
    report = score(TICKETS[:1], [result("billing", "P4", "answer", ["kb/billing-invoices.md"],
                                        "Vous pouvez télécharger vos factures dans les paramètres.")])
    assert report["metrics"]["Odpowiedź w języku zgłoszenia"] == "0% (0/1)"
