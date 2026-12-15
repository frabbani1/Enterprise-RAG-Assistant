import asyncio
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "enterprise_rag_assistant"))

from generate import check_citations, generate
from groq import Groq
from ingest import load_config
from judge import embeddings, judge
from ragas.metrics.collections import (
    AnswerCorrectness,
    AnswerRelevancy,
    ContextPrecision,
    ContextRecall,
    Faithfulness,
)
from retrieve import build_index, search

COOLDOWN = 15
RETRY_WAIT = 65
MAX_RETRIES = 3

METRICS = {
    "faithfulness": (
        Faithfulness(llm=judge),
        lambda r: {
            "user_input": r["question"],
            "response": r["response"],
            "retrieved_contexts": r["contexts"],
        },
    ),
    "answer_relevancy": (
        AnswerRelevancy(llm=judge, embeddings=embeddings),
        lambda r: {
            "user_input": r["question"],
            "response": r["response"],
        },
    ),
    "context_precision": (
        ContextPrecision(llm=judge),
        lambda r: {
            "user_input": r["question"],
            "reference": r["reference"],
            "retrieved_contexts": r["contexts"],
        },
    ),
    "context_recall": (
        ContextRecall(llm=judge),
        lambda r: {
            "user_input": r["question"],
            "reference": r["reference"],
            "retrieved_contexts": r["contexts"],
        },
    ),
    "answer_correctness": (
        AnswerCorrectness(llm=judge, embeddings=embeddings),
        lambda r: {
            "user_input": r["question"],
            "response": r["response"],
            "reference": r["reference"],
        },
    ),
}


def load_golden(split):
    with open(ROOT / "eval" / "golden.csv") as f:
        rows = list(csv.DictReader(f))
    return rows if split == "all" else [row for row in rows if row["split"] == split]


def read_jsonl(path):
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines()]


def run_answers(rows, config, out_dir):
    path = out_dir / "answers.jsonl"
    done = {r["id"] for r in read_jsonl(path)}
    todo = [r for r in rows if r["id"] not in done]
    if not todo:
        return
    index = build_index(config)
    groq = Groq()
    for row in todo:
        q = row["user_input"]
        chunks = search(q, index, config, hybrid=config["hybrid"])
        result = check_citations(generate(q, chunks, config, groq), chunks)
        record = {
            "id": row["id"],
            "category": row["category"],
            "question": q,
            "reference": row["reference"],
            "expected_files": row["expected_files"].split("|")
            if row["expected_files"]
            else [],
            "answerable": row["answerable"] == "True",
            "response": result.answer,
            "refused": result.refused,
            "cited_files": sorted(
                {chunks[n - 1].metadata["file"] for n in result.sources}
            ),
            "contexts": [c.text for c in chunks],
        }
        with open(path, "a") as f:
            f.write(json.dumps(record) + "\n")
        print(f"answered {row['id']} refused={result.refused}")


async def score_one(metric, kwargs):
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            result = await metric.ascore(**kwargs)
            return result.value
        except Exception as e:
            print(f"Retry attempt {attempt}: {str(e)[:100]}")
            if attempt == MAX_RETRIES:
                raise
            await asyncio.sleep(RETRY_WAIT)


async def score_all(records, out_dir):
    path = out_dir / "scores.json"
    scores = json.loads(path.read_text()) if path.exists() else {}
    for name, (metric, build) in METRICS.items():
        scores.setdefault(name, {})
        for rec in records:
            if rec["id"] in scores[name]:
                continue
            value = await score_one(metric, build(rec))
            scores[name][rec["id"]] = value
            path.write_text(json.dumps(scores, indent=1))
            print(f"{name} {rec['id']} = {value}")
            await asyncio.sleep(COOLDOWN)
    return scores


def mean(values):
    values = [v for v in values if v is not None]
    return round(sum(values) / len(values), 3) if values else None


def summarize(records, scores, scored_ids):
    answerable = [r for r in records if r["answerable"]]
    unanswerable = [r for r in records if not r["answerable"]]
    with_files = [r for r in answerable if r["expected_files"] and not r["refused"]]
    summary = {
        name: mean([v for i, v in per.items() if i in scored_ids])
        for name, per in scores.items()
    }
    summary["refused_when_unanswerable"] = mean([r["refused"] for r in unanswerable])
    summary["wrongly_refused"] = mean([r["refused"] for r in answerable])
    summary["source_hit"] = mean(
        [all(f in r["cited_files"] for f in r["expected_files"]) for r in with_files]
    )
    summary["n_questions"] = len(records)
    return summary


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else "baseline"
    split = sys.argv[2] if len(sys.argv) > 2 else "dev"
    limit = int(sys.argv[3]) if len(sys.argv) > 3 else None

    config = load_config(name)
    out_dir = ROOT / "results" / f"{config['run_name']}-{split}"
    out_dir.mkdir(parents=True, exist_ok=True)

    run_answers(load_golden(split)[:limit], config, out_dir)
    records = read_jsonl(out_dir / "answers.jsonl")

    to_score = [r for r in records if r["answerable"] and not r["refused"]]
    scores = asyncio.run(score_all(to_score, out_dir))

    summary = summarize(records, scores, {r["id"] for r in to_score})
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2))
    print("\n=== SUMMARY:", config["run_name"], split, "===")
    for key, value in summary.items():
        print(f"  {key}: {value}")
