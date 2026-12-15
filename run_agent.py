"""Uruchamia agenta supportu na zgłoszeniach z pliku CSV/JSON albo na jednym tekście.

Przykłady:
    python run_agent.py --text "My account is locked"
    python run_agent.py --input data/sample_tickets.csv --mode gemini --out results/sample_output.json
"""
import argparse
import csv
import json
from pathlib import Path

from dotenv import load_dotenv

from support_agent.agent import SupportAgent


def load_tickets(path: str) -> list[dict]:
    """CSV musi mieć kolumny id,text (customer opcjonalnie). JSON to lista obiektów z tymi samymi kluczami."""
    p = Path(path)
    if p.suffix == ".csv":
        with p.open(encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))
    return json.loads(p.read_text(encoding="utf-8"))


def main():
    load_dotenv()  # wczytuje klucze API z pliku .env
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--input", help="plik CSV albo JSON ze zgłoszeniami")
    source.add_argument("--text", help="treść jednego zgłoszenia")
    parser.add_argument("--mode", choices=["baseline", "claude", "gemini"], default="baseline",
                        help="baseline = reguły bez API, gemini / claude = LLM")
    parser.add_argument("--out", help="zapisz wyniki do tego pliku JSON")
    args = parser.parse_args()

    tickets = load_tickets(args.input) if args.input else [{"id": "CLI-1", "text": args.text}]
    agent = SupportAgent("kb", mode=args.mode)
    # Pole "retrieved" (wyszukane fragmenty) pomijamy, żeby wynik był krótszy i czytelniejszy.
    results = [agent.handle(t).model_dump(exclude={"retrieved"}) for t in tickets]

    output = json.dumps(results if len(results) > 1 else results[0], indent=2, ensure_ascii=False)
    print(output)
    if args.out:
        Path(args.out).write_text(output, encoding="utf-8")


if __name__ == "__main__":
    main()
