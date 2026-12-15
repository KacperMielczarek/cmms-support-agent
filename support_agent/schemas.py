"""Modele danych używane w całym projekcie (walidowane przez pydantic)."""
from typing import Literal, Optional

from pydantic import BaseModel

Category = Literal["outage", "account_access", "data_import", "reports", "billing", "other"]
Priority = Literal["P1", "P2", "P3", "P4"]


class Decision(BaseModel):
    """To, co zwraca „mózg” (LLM albo reguły baseline) dla jednego zgłoszenia."""

    category: Category
    priority: Priority
    confidence: float  # 0.0 - 1.0, jak bardzo model jest pewny triage i odpowiedzi
    answerable_from_kb: bool  # czy fragmenty bazy wiedzy w pełni odpowiadają na zgłoszenie?
    answer: str  # odpowiedź dla klienta (pusta, jeśli nie da się odpowiedzieć)
    citations: list[str]  # np. ["kb/import-csv.md"]
    summary: str  # podsumowanie w jednej linii, tytuł ticketu w Jirze
    steps_to_reproduce: list[str]  # kroki wyciągnięte ze zgłoszenia, mogą być puste


class JiraDraft(BaseModel):
    """Szkic ticketu w Jirze dla człowieka (w v1 nigdzie nie wysyłany)."""

    project: str = "SUP"
    issue_type: str = "Bug"
    summary: str
    description: str
    steps_to_reproduce: list[str]
    priority: Priority
    component: str
    labels: list[str]


class RetrievedChunk(BaseModel):
    source: str  # np. "kb/import-csv.md"
    section: str
    score: float  # podobieństwo do zgłoszenia, 0..1


class AgentResult(BaseModel):
    """Wynik końcowy: jeden obiekt JSON na zgłoszenie."""

    ticket_id: str
    mode: str
    category: Category
    priority: Priority
    confidence: float
    action: Literal["answer", "escalate"]
    answer: Optional[str]
    citations: list[str]
    escalation_reasons: list[str]
    jira_draft: Optional[JiraDraft]
    retrieved: list[RetrievedChunk]
    input_tokens: int = 0
    output_tokens: int = 0
