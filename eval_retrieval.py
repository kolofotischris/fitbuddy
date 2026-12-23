"""Πόσο καλά βρίσκει η αναζήτηση το σωστό κομμάτι; hit@1, hit@k και MRR στο rag_cases.json. Τοπικά, κόστος 0.

Χρήση:  python eval_retrieval.py                   (hybrid, k=4)
        python eval_retrieval.py --method vector   (vector, bm25 ή hybrid)
        python eval_retrieval.py --all             (και οι τρεις μέθοδοι σε έναν πίνακα)
"""
import json
import sys
from pathlib import Path
from rag import METHODS, build_index, embed, load_all, option, search
from tools import normalize

CASES = json.loads((Path(__file__).parent / "rag_cases.json").read_text(encoding="utf-8"))


def position(results, case):
    """Σε ποια θέση (1, 2, ...) βρέθηκε το σωστό κομμάτι; 0 αν δεν βρέθηκε."""
    for i, (_, chunk) in enumerate(results, start=1):
        if chunk["source"] == case["source"] and normalize(case["must_contain"]) in normalize(chunk["text"]):
            return i
    return 0


def evaluate(index, method, k, verbose=True):
    positions = []
    for case in CASES:
        pos = position(search(index, case["question"], method, k), case)
        positions.append(pos)
        if verbose:
            print(f"{'✓' if pos == 1 else '~' if pos else '✗'} {pos or '-':>2}  {case['question']}")
    return sum(p == 1 for p in positions), sum(p > 0 for p in positions), sum(1 / p for p in positions if p) / len(CASES)


def main():
    k = int(option(sys.argv, "--k", "4"))
    chunks = load_all()
    index = build_index(chunks, embed([c["text"] for c in chunks]))     # στη μνήμη: η βάση δεν πειράζεται
    methods = list(METHODS) if "--all" in sys.argv else [option(sys.argv, "--method", "hybrid")]
    rows = [(m, *evaluate(index, m, k, verbose=len(methods) == 1)) for m in methods]
    print(f"\n{len(chunks)} κομμάτια, {len(CASES)} ερωτήσεις\n{'μέθοδος':<10}{'hit@1':>8}{f'hit@{k}':>8}{'MRR':>8}")
    for m, hit1, hitk, mrr in rows:
        print(f"{m:<10}{f'{hit1}/{len(CASES)}':>8}{f'{hitk}/{len(CASES)}':>8}{mrr:>8.2f}")


if __name__ == "__main__":
    main()
