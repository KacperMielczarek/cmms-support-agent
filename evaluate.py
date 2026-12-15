"""Ewaluacja agenta na opisanych zgłoszeniach testowych.

Użycie:
    python evaluate.py --mode baseline     # bez klucza API
    python evaluate.py --mode gemini       # wymaga GEMINI_API_KEY w .env (darmowy plan)
    python evaluate.py --mode claude       # wymaga ANTHROPIC_API_KEY w .env (płatne)
"""
import argparse
import json
from pathlib import Path

from dotenv import load_dotenv

from support_agent.agent import SupportAgent
from support_agent.language import detect_language

PRIORITY_RANK = {"P1": 1, "P2": 2, "P3": 3, "P4": 4}
# Cena Claude Opus 5.5 w USD za 1 mln tokenów (wejście, wyjście), do zgrubnej wyceny przebiegu.
PRICE_PER_MTOK = (4.0, 20.0)


def pct(part: int, whole: int) -> str:
    """Np. pct(3, 4) -> '75% (3/4)'. Pokazujemy też liczby, bo przy 30 zgłoszeniach sam procent myli."""
    return f"{100 * part / whole:.0f}% ({part}/{whole})" if whole else "n/d"


def score(tickets: list[dict], results: list[dict]) -> dict:
    """Porównuje wyniki agenta z oczekiwanymi etykietami. Zwraca metryki i wiersze dla każdego zgłoszenia."""
    rows = []
    for t, r in zip(tickets, results):
        exp = t["expected"]
        escalated = r["action"] == "escalate"
        answered_should_answer = not exp["escalate"] and not escalated
        rows.append({
            "id": t["id"],
            "category_ok": r["category"] == exp["category"],
            "priority_ok": r["priority"] == exp["priority"],
            "priority_off_by_one": abs(PRIORITY_RANK[r["priority"]] - PRIORITY_RANK[exp["priority"]]) <= 1,
            "escalation_ok": escalated == exp["escalate"],
            "missed_escalation": exp["escalate"] and not escalated,  # agent odpowiedział, a powinien eskalować
            "unneeded_escalation": not exp["escalate"] and escalated,
            # Cytat sprawdzamy tylko wtedy, gdy zgłoszenie powinno dostać odpowiedź I agent odpowiedział.
            "citation_ok": answered_should_answer and any(c in exp["sources"] for c in r["citations"]),
            "answered_should_answer": answered_should_answer,
            # Czy odpowiedź jest w tym samym języku co zgłoszenie (tylko dla wysłanych odpowiedzi).
            "answered": not escalated,
            "language_ok": not escalated and detect_language(r.get("answer") or "") == detect_language(t["text"]),
        })

    n = len(rows)
    should_answer = sum(not t["expected"]["escalate"] for t in tickets)
    should_escalate = n - should_answer
    count = lambda key: sum(r[key] for r in rows)
    return {
        "n": n,
        "metrics": {
            "Trafność kategorii": pct(count("category_ok"), n),
            "Trafność priorytetu (dokładna)": pct(count("priority_ok"), n),
            "Priorytet z dokładnością ±1 poziom": pct(count("priority_off_by_one"), n),
            "Trafność decyzji o eskalacji": pct(count("escalation_ok"), n),
            "Pominięte eskalacje (odpowiedział, a powinien eskalować)": pct(count("missed_escalation"), should_escalate),
            "Zbędne eskalacje (eskalował, a mógł odpowiedzieć)": pct(count("unneeded_escalation"), should_answer),
            "Właściwe źródło w cytacie (z udzielonych odpowiedzi)": pct(count("citation_ok"), count("answered_should_answer")),
            "Odpowiedź w języku zgłoszenia": pct(count("language_ok"), count("answered")),
        },
        "rows": rows,
    }


def to_markdown(mode: str, report: dict, extra: dict) -> str:
    """Raport w Markdown: tabela metryk + lista zgłoszeń z błędami."""
    lines = [f"# Wyniki ewaluacji - tryb: `{mode}`", "",
             f"Zgłoszenia: {report['n']}", "", "| Metryka | Wynik |", "|---|---|"]
    lines += [f"| {k} | {v} |" for k, v in {**report["metrics"], **extra}.items()]
    lines += ["", "## Błędy w poszczególnych zgłoszeniach", "",
              "| Zgłoszenie | Kategoria | Priorytet | Eskalacja | Cytat | Język |",
              "|---|---|---|---|---|---|"]
    mark = lambda ok: "ok" if ok else "**błąd**"
    for r in report["rows"]:
        citation_ok = r["citation_ok"] or not r["answered_should_answer"]
        language_ok = r["language_ok"] or not r["answered"]
        if not (r["category_ok"] and r["priority_ok"] and r["escalation_ok"] and citation_ok and language_ok):
            cit = mark(r["citation_ok"]) if r["answered_should_answer"] else "-"
            lang = mark(r["language_ok"]) if r["answered"] else "-"
            lines.append(f"| {r['id']} | {mark(r['category_ok'])} | {mark(r['priority_ok'])} | "
                         f"{mark(r['escalation_ok'])} | {cit} | {lang} |")
    return "\n".join(lines) + "\n"


def main():
    load_dotenv()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--mode", choices=["baseline", "claude", "gemini"], default="baseline",
                        help="baseline = reguły bez API, gemini / claude = LLM")
    parser.add_argument("--tickets", default="data/tickets.json", help="plik JSON z opisanymi zgłoszeniami")
    parser.add_argument("--out", default="results", help="folder na wyniki")
    parser.add_argument("--fresh", action="store_true", help="zignoruj zapisany postęp i zacznij od nowa")
    args = parser.parse_args()

    tickets = json.loads(Path(args.tickets).read_text(encoding="utf-8"))
    agent = SupportAgent("kb", mode=args.mode)
    out = Path(args.out)
    out.mkdir(exist_ok=True)

    # Plik postępu: wynik zapisujemy po każdym zgłoszeniu, więc przebieg przerwany przez limit API
    # można wznowić później bez ponownego płacenia (albo czekania) za te same zgłoszenia.
    progress_file = out / f"progress_{args.mode}.json"
    done = {} if args.fresh or not progress_file.exists() else json.loads(progress_file.read_text(encoding="utf-8"))

    for t in tickets:
        if t["id"] in done:
            continue
        try:
            done[t["id"]] = agent.handle(t).model_dump()
        except Exception as e:  # np. wyczerpany dzienny limit API
            print(f"\nZatrzymano na {t['id']}: {e}")
            print(f"Postęp zapisany ({len(done)}/{len(tickets)} zgłoszeń). Uruchom tę samą komendę później, żeby wznowić.")
            return
        progress_file.write_text(json.dumps(done, indent=2, ensure_ascii=False), encoding="utf-8")
        r = done[t["id"]]
        print(f"{t['id']}: {r['category']:<15} {r['priority']}  {r['action']}")
    results = [done[t["id"]] for t in tickets]

    report = score(tickets, results)
    tokens_in = sum(r["input_tokens"] for r in results)
    tokens_out = sum(r["output_tokens"] for r in results)
    extra = {}
    if args.mode == "gemini":
        from support_agent.llm import GEMINI_MODEL
        extra["Model"] = GEMINI_MODEL
    if args.mode != "baseline":
        extra["Tokeny (wejście / wyjście)"] = f"{tokens_in:,} / {tokens_out:,}"
    if args.mode == "claude":
        cost = tokens_in / 1e6 * PRICE_PER_MTOK[0] + tokens_out / 1e6 * PRICE_PER_MTOK[1]
        extra["Szacowany koszt (cały przebieg)"] = f"${cost:.3f}"

    (out / f"eval_{args.mode}.md").write_text(to_markdown(args.mode, report, extra), encoding="utf-8")
    (out / f"outputs_{args.mode}.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    progress_file.unlink()  # przebieg zakończony, plik postępu nie jest już potrzebny

    print()
    for k, v in {**report["metrics"], **extra}.items():
        print(f"{k:<58} {v}")
    print(f"\nZapisano: {out / f'eval_{args.mode}.md'} i {out / f'outputs_{args.mode}.json'}")


if __name__ == "__main__":
    main()
