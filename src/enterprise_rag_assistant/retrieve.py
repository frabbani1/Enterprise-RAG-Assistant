import numpy as np
from dotenv import load_dotenv
from google import genai
from index import embed
from ingest import chunk, load_config, load_pages
from llama_index.retrievers.bm25 import BM25Retriever
from sentence_transformers import CrossEncoder

load_dotenv()

POOL = 20  # results each search hands to the fusion step
RERANK_POOL = 30  # fused candidates the reranker reads
RERANK_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"


def build_index(config):
    chunks = chunk(load_pages(), config)
    return {
        "chunks": chunks,
        "vectors": embed(chunks, config),
        "bm25": BM25Retriever.from_defaults(nodes=chunks, similarity_top_k=POOL),
        "id_to_index": {c.node_id: i for i, c in enumerate(chunks)},
        "gemini": genai.Client(),
        "reranker": CrossEncoder(RERANK_MODEL) if config["reranker"] else None,
    }


def vector_ranking(question, index, config):
    result = index["gemini"].models.embed_content(
        model=config["embed_model"], contents=question
    )
    q = np.array(result.embeddings[0].values)
    q = q / np.linalg.norm(q)
    scores = index["vectors"] @ q
    return [int(i) for i in np.argsort(scores)[::-1][:POOL]]


def bm25_ranking(question, index):
    return [
        index["id_to_index"][r.node.node_id] for r in index["bm25"].retrieve(question)
    ]


def fuse(rankings, k=60):
    scores = {}
    for ranking in rankings:
        for rank, i in enumerate(ranking, 1):
            scores[i] = scores.get(i, 0) + 1 / (k + rank)
    return sorted(scores, key=scores.get, reverse=True)


def rerank(question, found, top_k, model):
    scores = model.predict([(question, c.text) for c in found])
    order = np.argsort(scores)[::-1][:top_k]
    return [found[int(i)] for i in order]


def search(question, index, config, hybrid):
    rankings = [vector_ranking(question, index, config)]
    if hybrid:
        rankings.append(bm25_ranking(question, index))
    fused = fuse(rankings)
    if config["reranker"]:
        candidates = [index["chunks"][i] for i in fused[:RERANK_POOL]]
        return rerank(question, candidates, config["retrieve_k"], index["reranker"])
    return [index["chunks"][i] for i in fused[: config["retrieve_k"]]]


def show(label, found):
    print(" ", label)
    for c in found:
        m = c.metadata
        print(f"    {m['file']} p{m['page']}  {c.text[:80]!r}")


if __name__ == "__main__":
    config = load_config()
    index = build_index(config)

    for q in [
        "What is the home office stipend in Version 2.0 of the Remote Work Policy?",
        "How many days notice to terminate the BluePeak agreement?",
    ]:
        print("\nQ:", q)
        show("vector only", search(q, index, config, hybrid=False))
        show("hybrid", search(q, index, config, hybrid=True))
