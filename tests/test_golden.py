import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


with open(ROOT / "eval" / "golden.csv") as f:
    ROWS = list(csv.DictReader(f))


def test_enough_questions():
    assert len(ROWS) >= 30


def test_ids_are_unique():
    ids = [r["id"] for r in ROWS]
    assert len(ids) == len(set(ids))


def test_both_splits_exist():
    assert {r["split"] for r in ROWS} == {"dev", "hidden"}


def test_expected_files_exist():
    for r in ROWS:
        for name in filter(None, r["expected_files"].split("|")):
            assert (ROOT / "data" / "pdfs" / name).exists(), name


def test_unanswerable_questions_expect_no_files():
    for r in ROWS:
        if r["answerable"] == "False":
            assert r["expected_files"] == ""
