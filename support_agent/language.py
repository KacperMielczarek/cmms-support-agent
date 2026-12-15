"""Proste rozpoznawanie języka tekstu: polski, angielski albo inny.

Dlaczego nie biblioteka? Potrzebujemy tylko dwóch języków, a liczenie częstych słów
(„the”, „and” kontra „nie”, „się”) wystarcza i da się to wytłumaczyć w jednym zdaniu.
Używane w dwóch miejscach:
- llm.py mówi modelowi wprost, w jakim języku ma odpowiedzieć,
- evaluate.py sprawdza, czy odpowiedź jest w języku zgłoszenia.
"""
import re

# Słowa, które często występują w danym języku, a rzadko w drugim.
# Celowo pomijamy dwuznaczne słowa, np. „i” i „to” (są i po polsku, i po angielsku).
ENGLISH_WORDS = set(
    "the and is are was were you your we our my it this that of for with not can how what "
    "when do does did have has be will there if please".split()
)
POLISH_WORDS = set(
    "nie się jest są że jak co czy na do po dla mam mamy nam mnie być może jeśli albo oraz "
    "który która które już tylko przez kiedy gdzie proszę".split()
)


def detect_language(text: str) -> str:
    """Zwraca 'pl', 'en' albo 'other' (np. francuski, niemiecki)."""
    words = re.findall(r"\w+", text.lower())
    en = sum(w in ENGLISH_WORDS for w in words)
    pl = sum(w in POLISH_WORDS for w in words)
    if max(en, pl) < 2:  # za mało sygnału, np. bardzo krótki tekst w innym języku
        return "other"
    return "pl" if pl > en else "en"


LANGUAGE_NAMES = {"pl": "Polish", "en": "English"}
