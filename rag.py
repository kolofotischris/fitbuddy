"""RAG: απαντήσεις από τα δικά μας έγγραφα (φάκελος knowledge/). Ίδια δομή με το pythia_rag.py της εβδομάδας 7.

Ροή: έγγραφα .md → κομμάτια → embeddings (τοπικά, embeddinggemma) → βάση Chroma → αναζήτηση.
Η απάντηση γράφεται στο fitbuddy.py, στο ίδιο βήμα που εξηγεί και τα υπόλοιπα εργαλεία.
"""
import os
import re
from pathlib import Path
from dotenv import load_dotenv, find_dotenv

load_dotenv(find_dotenv("settings.env"))
load_dotenv(override=True)
from litellm import embedding
from rank_bm25 import BM25Okapi
from tools import normalize

BASE = Path(__file__).parent
DOCS_DIR = BASE / "knowledge"
EMBED_MODEL = os.getenv("EMBED_MODEL", "ollama/embeddinggemma")
COLLECTION = "knowledge"


# --- 1. Έγγραφα → κομμάτια ---

def read_md(path):
    """Επιστρέφει [(ενότητα, κείμενο)]. Κάθε «## ...» είναι μία ενότητα. Ο τίτλος «# ...» μπαίνει μπροστά."""
    title, heading, lines, sections = Path(path).stem, "", [], []
    for line in Path(path).read_text(encoding="utf-8").splitlines() + ["## "]:
        if line.startswith("# "):
            title = line[2:].strip()
        elif line.startswith("## "):
            text = " ".join(lines).strip()
            if text:
                sections.append((f"{title}, {heading}" if heading else title, text))
            heading, lines = line[3:].strip(), []
        elif line.strip():
            lines.append(line.strip())
    return sections


def sentences(text):
    return [s for s in re.split(r"(?<=[.;!])\s+", text) if s.strip()]


def chunk_text(text, size=800, overlap=150):
    """Κόβει σε κομμάτια έως `size` χαρακτήρες, πάντα σε τέλος πρότασης, με λίγη επικάλυψη."""
    chunks, current = [], []
    for sentence in sentences(text):
        if current and len(" ".join(current + [sentence])) > size:
            chunks.append(" ".join(current))
            keep = []
            for previous in reversed(current):
                if len(" ".join([previous] + keep)) > overlap:
                    break
                keep.insert(0, previous)
            current = keep
        current.append(sentence)
    if current:
        chunks.append(" ".join(current))
    return chunks


def load_chunks(path, size=800, overlap=150):
    source = Path(path).name
    result = []
    for place, text in read_md(path):
        for n, piece in enumerate(chunk_text(text, size, overlap)):
            # Ο τίτλος μπαίνει και στο κείμενο: έτσι το «Συχνά λάθη» ξέρουμε για ποια άσκηση είναι.
            result.append({"id": f"{source}|{place}|{n}", "text": f"{place}: {piece}", "source": source, "place": place})
    return result


def load_all(size=800, overlap=150):
    return [chunk for path in sorted(DOCS_DIR.glob("*.md")) for chunk in load_chunks(path, size, overlap)]


# --- 2. Embeddings (τοπικά) και βάση ---

def embed(texts):
    extra = {}
    if EMBED_MODEL.startswith("ollama"):
        extra["api_base"] = os.getenv("OLLAMA_API_BASE", "http://localhost:11434")
    vectors = []
    for i in range(0, len(texts), 32):
        response = embedding(model=EMBED_MODEL, input=texts[i:i + 32], **extra)
        vectors += [item["embedding"] for item in response.data]
    return vectors


def open_db():
    import chromadb       # εδώ και όχι στην αρχή: τα υπόλοιπα του FitBuddy δουλεύουν και χωρίς Chroma
    path = os.getenv("FITBUDDY_RAG_DB", str(BASE / "db"))
    return chromadb.PersistentClient(path=path).get_or_create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})


def ingest(size=800, overlap=150):
    """Όλα τα έγγραφα στη βάση. Ό,τι υπήρχε πριν αντικαθίσταται, ώστε να μη μένουν παλιά κομμάτια."""
    chunks = load_all(size, overlap)
    vectors = embed([c["text"] for c in chunks])      # πρώτα τα embeddings: αν αποτύχουν, η παλιά βάση μένει
    collection = open_db()
    old = collection.get(include=[])["ids"]
    if old:
        collection.delete(ids=old)
    collection.add(ids=[c["id"] for c in chunks], embeddings=vectors, documents=[c["text"] for c in chunks],
                   metadatas=[{"source": c["source"], "place": c["place"]} for c in chunks])
    return chunks


def build_index(chunks, vectors):
    return {"chunks": chunks, "vectors": vectors, "bm25": BM25Okapi([words(c["text"]) for c in chunks])}


def load_index():
    """Διαβάζει τη βάση. Αν είναι άδεια (πρώτη φορά), τη γεμίζει μόνη της."""
    collection = open_db()
    if collection.count() == 0:
        ingest()
    data = collection.get(include=["documents", "metadatas", "embeddings"])
    chunks = [{"id": i, "text": t, "source": m["source"], "place": m["place"]}
              for i, t, m in zip(data["ids"], data["documents"], data["metadatas"])]
    return build_index(chunks, [[float(x) for x in v] for v in data["embeddings"]])


# --- 3. Αναζήτηση ---

def words(text):
    """Λέξεις χωρίς τόνους, κομμένες στα 6 γράμματα: «επαναλήψεις» και «επανάληψη» ταιριάζουν."""
    return [w[:6] for w in re.findall(r"\w+", normalize(text).replace("ς", "σ"))]


def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    lengths = sum(x * x for x in a) ** 0.5 * sum(y * y for y in b) ** 0.5
    return dot / lengths if lengths else 0.0


def _best(scores, chunks, k):
    return sorted(zip(scores, chunks), key=lambda pair: pair[0], reverse=True)[:k]


def search_vector(index, query, k=4):
    """Με νόημα: βρίσκει και διαφορετικές λέξεις για το ίδιο πράγμα."""
    q = embed([query])[0]
    return _best([cosine(q, v) for v in index["vectors"]], index["chunks"], k)


def search_bm25(index, query, k=4):
    """Με λέξεις: δυνατό σε όρους όπως «RPE»."""
    return _best(index["bm25"].get_scores(words(query)), index["chunks"], k)


def search_hybrid(index, query, k=4):
    """Και τα δύο: ενώνει τις δύο λίστες με βάση τη θέση (reciprocal rank fusion)."""
    fused, by_id = {}, {}
    for results in (search_vector(index, query, 20), search_bm25(index, query, 20)):
        for rank, (_, chunk) in enumerate(results, start=1):
            fused[chunk["id"]] = fused.get(chunk["id"], 0) + 1 / (60 + rank)
            by_id[chunk["id"]] = chunk
    best = sorted(fused, key=fused.get, reverse=True)[:k]
    return [(fused[i], by_id[i]) for i in best]


METHODS = {"vector": search_vector, "bm25": search_bm25, "hybrid": search_hybrid}


def search(index, query, method="hybrid", k=4):
    return METHODS[method](index, query, k)


def search_docs(question, k=4):
    """Το εργαλείο του agent: τα k πιο σχετικά κομμάτια, ως λίστα από dict."""
    return [{"source": c["source"], "place": c["place"], "text": c["text"]}
            for _, c in search(load_index(), question, k=k)]


def option(argv, name, default):
    return argv[argv.index(name) + 1] if name in argv else default
