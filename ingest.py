"""Περνά τα έγγραφα του knowledge/ στη βάση: κομμάτια → embeddings → Chroma (φάκελος db/). Τοπικά, κόστος 0.

Χρήση:  python ingest.py
        python ingest.py --size 500 --overlap 100
Τρέξτε το ξανά κάθε φορά που αλλάζετε ή προσθέτετε έγγραφο.
"""
import sys
import time
from collections import Counter
from rag import EMBED_MODEL, ingest, option

start = time.perf_counter()
chunks = ingest(int(option(sys.argv, "--size", "800")), int(option(sys.argv, "--overlap", "150")))
counts = Counter(c["source"] for c in chunks)
for source, n in counts.items():
    print(f"{n:>4} κομμάτια  {source}")
print(f"\nΣύνολο: {len(chunks)} κομμάτια από {len(counts)} έγγραφα | {time.perf_counter() - start:.1f}s | {EMBED_MODEL}")
