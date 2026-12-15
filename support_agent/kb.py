"""Wczytanie bazy wiedzy i mały indeks wyszukiwania TF-IDF zbudowany na numpy.

Dlaczego TF-IDF, a nie embeddingi z sieci neuronowej? Działa offline, nie wymaga
kolejnego klucza API, łatwo go wytłumaczyć i wystarcza dla 15 krótkich artykułów.
Słaby punkt: TF-IDF porównuje dokładne słowa, więc nie zna synonimów ani innych
języków. Baza wiedzy jest po angielsku, dlatego polskie zgłoszenia przechodzą
najpierw przez mały słownik PL -> EN (POLISH_GLOSSARY poniżej).
"""
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np

# Słowa bez znaczenia dla wyszukiwania („the”, „and”...). Pomijamy je przy liczeniu podobieństwa.
STOPWORDS = set(
    "a an the and or but if to of in on for with is are was were be been it its this that "
    "i we you he she they my our your me us do does did not no can could should would will "
    "what how why when where which who at by from as so than then there here have has had "
    "am get got any all some just also".split()
)

# Słownik PL -> EN dla typowych słów ze zgłoszeń do systemu CMMS.
# Klucz to początek polskiego słowa (temat), bo polskie słowa mają wiele końcówek:
# „zalogować”, „zalogowania”, „zaloguję” zaczynają się od „zalog”.
# To proste obejście, a nie prawdziwe tłumaczenie. Lepsze rozwiązanie (embeddingi
# wielojęzyczne) jest opisane w README w sekcji „Co dalej”.
POLISH_GLOSSARY = {
    "zalog": "log in login", "logow": "log in login", "hasł": "password", "hasl": "password",
    "kont": "account", "zablok": "locked", "odblok": "unlock", "użytkown": "user",
    "uprawnie": "permissions role", "plik": "file", "kolumn": "column",
    "raport": "report", "eksport": "export", "wyeksport": "export", "excel": "xlsx",
    "faktur": "invoice", "płatn": "payment", "kart": "card",
    "subskrypc": "subscription plan", "abonament": "subscription plan",
    "zleceni": "work order", "zlecen": "work order", "usun": "delete",
    "przegląd": "preventive maintenance", "aplikac": "app",
    "błąd": "error", "błęd": "error", "awari": "outage",
}


def tokenize(text: str) -> list[str]:
    """Tekst -> lista słów małymi literami, bez stopwords i jednoliterowych słów."""
    words = re.findall(r"[a-z0-9ąćęłńóśźż]+", text.lower())
    return [w for w in words if w not in STOPWORDS and len(w) > 1]


def translate_polish(tokens: list[str]) -> list[str]:
    """Dokleja angielskie odpowiedniki polskich słów znalezionych w słowniku."""
    extra = []
    for token in tokens:
        for stem, english in POLISH_GLOSSARY.items():
            if token.startswith(stem):
                extra += english.split()
                break  # wystarczy pierwsze dopasowanie
    return tokens + extra


@dataclass
class Chunk:
    source: str  # "kb/<plik>.md"
    title: str  # tytuł artykułu (pierwsza linia „# ”)
    section: str  # nagłówek sekcji („## ...”)
    text: str


def load_chunks(kb_dir: str | Path) -> list[Chunk]:
    """Dzieli każdy artykuł Markdown na sekcje (jeden fragment na każdy nagłówek „## ”)."""
    chunks = []
    for path in sorted(Path(kb_dir).glob("*.md")):
        source = f"kb/{path.name}"
        title, section, lines = path.stem, "Overview", []
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("# "):
                title = line[2:].strip()
            elif line.startswith("## "):
                if any(l.strip() for l in lines):
                    chunks.append(Chunk(source, title, section, "\n".join(lines).strip()))
                section, lines = line[3:].strip(), []
            else:
                lines.append(line)
        if any(l.strip() for l in lines):
            chunks.append(Chunk(source, title, section, "\n".join(lines).strip()))
    return chunks


class KnowledgeBase:
    def __init__(self, kb_dir: str | Path):
        self.chunks = load_chunks(kb_dir)
        docs = [tokenize(f"{c.title} {c.section} {c.text}") for c in self.chunks]
        self.vocab = {w: i for i, w in enumerate(sorted({w for d in docs for w in d}))}

        # IDF (inverse document frequency): rzadkie słowa dostają większą wagę niż częste.
        df = np.zeros(len(self.vocab))
        for d in docs:
            for w in set(d):
                df[self.vocab[w]] += 1
        self.idf = np.log((len(docs) + 1) / (df + 1)) + 1
        self.matrix = np.vstack([self._vectorize(d) for d in docs])

    def _vectorize(self, tokens: list[str]) -> np.ndarray:
        """Lista słów -> wektor TF-IDF o długości 1 (żeby iloczyn skalarny był podobieństwem cosinusowym)."""
        vec = np.zeros(len(self.vocab))
        for w in tokens:
            if w in self.vocab:
                vec[self.vocab[w]] += 1
        vec = vec * self.idf
        norm = np.linalg.norm(vec)
        return vec / norm if norm > 0 else vec

    def search(self, query: str, k: int = 4) -> list[tuple[Chunk, float]]:
        """Zwraca k najbardziej podobnych fragmentów (podobieństwo cosinusowe, 0..1)."""
        tokens = translate_polish(tokenize(query))
        scores = self.matrix @ self._vectorize(tokens)
        best = np.argsort(scores)[::-1][:k]
        return [(self.chunks[i], float(scores[i])) for i in best if scores[i] > 0]

    def sources(self) -> list[str]:
        return sorted({c.source for c in self.chunks})


if __name__ == "__main__":  # szybki test ręczny: python -m support_agent.kb "import csv"
    import sys

    kb = KnowledgeBase(Path(__file__).parent.parent / "kb")
    for chunk, score in kb.search(" ".join(sys.argv[1:]) or "import csv"):
        print(f"{score:.3f}  {chunk.source}  ## {chunk.section}")
