import json
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[1] / "results"
COLS = [
    "faithfulness",
    "answer_relevancy",
    "context_precision",
    "context_recall",
    "answer_correctness",
    "refused_when_unanswerable",
    "wrongly_refused",
    "source_hit",
    "n_questions",
]

print("| run | " + " | ".join(COLS) + " |")
print("|" + "---|" * (len(COLS) + 1))
for path in sorted(RESULTS.glob("*/summary.json")):
    s = json.loads(path.read_text())
    cells = ["-" if s.get(c) is None else str(s[c]) for c in COLS]
    print(f"| {path.parent.name} | " + " | ".join(cells) + " |")