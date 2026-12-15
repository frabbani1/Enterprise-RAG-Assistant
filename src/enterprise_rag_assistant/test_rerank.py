import numpy as np
from ingest import chunk, load_config, load_pages
from llama_index.retrievers.bm25 import BM25Retriever
from sentence_transformers import CrossEncoder

RERANK_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"


def rerank(question, found, top_k, model):
    scores = model.predict([(question, c.text) for c in found])
    order = np.argsort(scores)[::-1][:top_k]
    return [found(i) for i in order]


def show(label, found):
    print(" ", label)
    for c in found:
        m = c.metadata
        print(f"    {m['file']} p{m['page']}  {c.text[:80]!r}")


if __name__ == "__main__":
    config = load_config()
    chunks = chunk(load_pages(), config)
    bm25 = BM25Retriever.from_defaults(nodes=chunks, similarity_top_k=20)
    model = CrossEncoder(RERANK_MODEL)

    for q in [
        "How many days notice to terminate the BluePeak agreement?",
        "What is the home office stipend?",
        "How fast must a Severity 1 incident get a response?",
    ]:
        print("\nQ:", q)
        candidates = [r.node for r in bm25.retrieve(q)]
        show("before rerank (BM25 top 5)", candidates[:5])
        show("after rerank", rerank(q, candidates, 5, model))
