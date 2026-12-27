"""Checks the test questions against the PDF before any model is run.

    uv run python -m evals.check_questions

Needs the `pdftotext` command (poppler). It checks that:
  - there are 10 easy, 10 hard and 5 not-in-document questions, plus 18 dev questions, with no repeats
  - every evidence quote really is on the PDF page it names
  - every gold answer passes its own must_include / must_not_include rules
  - the key words of each not-in-document question really are missing from the PDF
"""
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

from evals.scoring import auto_label

EVALS = Path(__file__).resolve().parent
PDF = EVALS.parent / "data" / "aicte_aids.pdf"

# Words that would have to be in the PDF if it answered the question.
ABSENT = {
    "N01": ["75%", "minimum attendance", "attendance percentage"],
    "N02": ["honours degree", "with honours", "minor degree", "additional credits", "extra credits"],
    "N03": ["stipend", "remuneration", "salary"],
    "N04": ["chatgpt", "gpt", "language model", "transformer architecture", "self-attention"],
    "N05": ["maximum duration", "maximum period", "maximum number of years"],
    "D05": ["lateral entry", "lateral", "exempted"],
    "D06": ["nvidia", "cuda", "vram", "workstation"],
    "D16": ["tuition fee", "fee structure"],
    "D17": ["laptop"],
    "D18": ["cgpa"],
}


def squash(text):
    return " ".join(text.split())


def main():
    pages = subprocess.run(["pdftotext", "-layout", str(PDF), "-"], capture_output=True, encoding="utf-8", check=True).stdout
    pages = [squash(p) for p in pages.split("\f")]
    whole = " ".join(pages).lower()
    main_set = json.loads((EVALS / "questions.json").read_text(encoding="utf-8"))
    dev_set = json.loads((EVALS / "dev_questions.json").read_text(encoding="utf-8"))
    problems = []

    def check(ok, message):
        if not ok:
            problems.append(message)

    counts = Counter(q["difficulty"] for q in main_set)
    check(counts == {"easy": 10, "hard": 10, "not_in_document": 5}, f"wrong question counts: {dict(counts)}")
    check(len(dev_set) == 18, f"expected 18 dev questions, found {len(dev_set)}")
    everything = main_set + dev_set
    for field in ("id", "question"):
        repeats = [v for v, n in Counter(q[field] for q in everything).items() if n > 1]
        check(not repeats, f"repeated {field}: {repeats}")

    quotes = 0
    for q in everything:
        if q["difficulty"] == "not_in_document":
            check(not q["must_include"] and not q["evidence"], f"{q['id']}: should have no must_include or evidence")
            check(q["id"] in ABSENT, f"{q['id']}: no absent words listed")
            for word in ABSENT.get(q["id"], []):
                check(word not in whole, f"{q['id']}: '{word}' is in the PDF")
            continue
        check(q["must_include"] and q["evidence"], f"{q['id']}: needs must_include and evidence")
        check(auto_label(q, q["gold_answer"], refused=False) == "correct", f"{q['id']}: gold answer fails its own rules")
        for e in q["evidence"]:
            quotes += 1
            check(squash(e["quote"]) in pages[e["page"] - 1], f"{q['id']}: quote not on PDF page {e['page']}: {e['quote']}")

    print(f"{len(main_set)} test questions, {len(dev_set)} dev questions, {quotes} quotes checked")
    print("\n".join(problems) if problems else "All checks passed")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
