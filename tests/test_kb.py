"""Testy wyszukiwania w bazie wiedzy i rozpoznawania języka."""
from conftest import ROOT
from support_agent.kb import KnowledgeBase, tokenize
from support_agent.language import detect_language

kb = KnowledgeBase(ROOT / "kb")


def test_kb_has_all_articles():
    assert len(kb.sources()) == 15


def test_tokenize_removes_stopwords():
    assert tokenize("How do I import the CSV?") == ["import", "csv"]


def test_search_finds_import_article():
    chunk, score = kb.search("Polish letters broken after CSV import")[0]
    assert chunk.source == "kb/import-csv.md"
    assert score > 0.15


def test_search_finds_rate_limit_section():
    chunk, _ = kb.search("API returns 429 too many requests")[0]
    assert chunk.source == "kb/api-integrations.md"
    assert chunk.section == "Rate limits"


def test_polish_query_finds_english_article():
    # Baza wiedzy jest po angielsku; słownik PL -> EN pozwala znaleźć właściwy artykuł.
    chunk, _ = kb.search("Nie mogę się zalogować, hasło nie działa i konto jest zablokowane")[0]
    assert chunk.source == "kb/login-troubleshooting.md"


def test_unrelated_query_returns_nothing():
    assert kb.search("zzzz qqqq") == []


def test_detect_language():
    assert detect_language("Our import has been stuck for 2 hours and we go live tomorrow.") == "en"
    assert detect_language("Dzień dobry, nie mogę się zalogować. Co robić?") == "pl"
    assert detect_language("Si vous n'avez pas reçu l'e-mail, vérifiez le dossier spam.") == "other"
