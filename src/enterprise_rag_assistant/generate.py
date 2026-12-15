
from dotenv import load_dotenv
from groq import Groq
from ingest import chunk, load_config, load_pages
from llama_index.retrievers.bm25 import BM25Retriever
from pydantic import BaseModel, ValidationError

load_dotenv()

FORMAT = 'Reply with JSON only: {"answer": string, "sources": [source numbers you used], "refused": true or false}'

PROMPTS = {
    "loose": "Answer the question using the sources below. " + FORMAT,
    "strict": (
        "Answer ONLY from the sources below. Never use outside knowledge. "
        "If the sources do not contain the answer, set refused to true, "
        'answer to "I can\'t find this in the documents." and sources to []. '
        "Every claim must be backed by source numbers listed in sources. "
        "If sources disagree, for example two versions of one policy, say so and name each file. "
        + FORMAT
    ),
}


class Answer(BaseModel):
    answer: str
    sources: list[int]
    refused: bool


def build_context(chunks):
    parts = []
    for n, c in enumerate(chunks, 1):
        m = c.metadata
        parts.append(f"[{n}] ({m['file']}, page {m['page']})\n{c.text}")

    return "\n\n".join(parts)


def generate(question, chunks, config, groq):
    response = groq.chat.completions.create(
        model=config["chat_model"],
        messages=[
            {"role": "system", "content": PROMPTS[config["prompt_version"]]},
            {
                "role": "user",
                "content": f"Sources:\n{build_context(chunks)}\n\nQuestion: {question}",
            },
        ],
        response_format={"type": "json_object"},
        temperature=0,
    )

    try:
        return Answer.model_validate_json(response.choices[0].message.content)
    except ValidationError:
        return None

REFUSAL = "I can't find this in the documents."


def check_citations(result, chunks):
    """Refuse if the answer is missing, uncited, or cites a source that doesn't exist."""
    if result is None:
        return Answer(answer=REFUSAL, sources=[], refused=True)
    if result.refused:
        return result
    valid = all(1 <= n <= len(chunks) for n in result.sources)
    if not result.sources or not valid:
        return Answer(answer=REFUSAL, sources=[], refused=True)
    return result


def citation_labels(result, chunks):
    return [
        f"{chunks[n - 1].metadata['file']} p{chunks[n - 1].metadata['page']}"
        for n in result.sources
    ]

if __name__ == "__main__":
    config = load_config()
    chunks = chunk(load_pages(), config)
    bm25 = BM25Retriever.from_defaults(nodes=chunks, similarity_top_k=5)
    groq = Groq()

    for q in [
        "What is the home office stipend in the 2025 remote work policy?",
        "What is the company policy on bringing pets to the office?",
    ]:
        found = [r.node for r in bm25.retrieve(q)]
        for version in ["loose", "strict"]:
            result = generate(q, found, {**config, "prompt_version": version}, groq)
            print(f"\nQ: {q}\n[{version}]", result)
            if result:
                for n in result.sources:
                    m = found[n - 1].metadata
                    print("   cites:", m["file"], "page", m["page"])
