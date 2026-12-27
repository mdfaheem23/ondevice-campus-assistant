"""Labels an answer by looking for the question's key facts in it. No AI judge is involved.

The automatic label is deliberately harsh: a right answer in unexpected words counts as made up.
A reviewer then reads the answers and can correct a label in evals/reviews.json:
    {"baseline": {"<question id>": {"label": "incomplete", "note": "why"}}}
Both labels are kept in every output.
"""
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
REVIEWS = ROOT / "evals" / "reviews.json"

LABELS = {
    "correct": "Right. For a question the document can't answer: the assistant said it could not find it.",
    "incomplete": "True, but part of the answer is missing. Only a reviewer gives this label.",
    "refused": "The answer is in the document, but the assistant said it could not find it.",
    "made_up": "Wrong or not supported by the document. The automatic check also puts an answer here "
               "when a key fact is missing.",
}

# Two kinds of numbers must not pass for facts, so they are removed before the check.
# Citations: a bracket with only numbers and page words, like [1] or [p.14, p.15], and "page 15" in a sentence.
CITATION = re.compile(r"\[(?:\d|[^\w\[\]]|pp?|pages?|passages?|sources?|and)+\]"
                      r"|\b(?:pages?|pp?\.|passages?|sources?)\s*\d+(?:\s*(?:[-–]|to|and)\s*\d+)?", re.IGNORECASE)
# List numbers: the 3 in a line that starts with "3. Speech Processing".
LIST_NUMBER = re.compile(r"^\s*\d{1,2}[.)][ \t]+(?=\S)", re.MULTILINE)


def normalise(text):
    """Make spelling differences disappear: "**Three–Week**" and "three week" become the same."""
    text = unicodedata.normalize("NFKC", text).replace("’", "'")
    text = re.sub(r"(?<=\d),(?=\d{3}\b)", "", text)              # 1,000 -> 1000
    text = re.sub(r"[\u2010-\u2015\u2212*_`-]", " ", text)       # all dashes, and Markdown marks
    return " ".join(text.split()).lower()


def contains(text, term):
    """Is the term in the text as whole words? "5" is not found in "15", "5.5" or "2.5"."""
    whole = rf"(?<!\w)(?<!\d\.(?=\d)){re.escape(normalise(term))}(?!\w)(?!\.\d)"
    return re.search(whole, normalise(text)) is not None


def auto_label(question, answer, refused):
    if question["difficulty"] == "not_in_document":
        return "correct" if refused else "made_up"
    if refused:
        return "refused"
    answer = LIST_NUMBER.sub("", CITATION.sub(" ", answer))
    # must_include is a list of facts, and each fact is a list of accepted wordings.
    all_facts = all(any(contains(answer, wording) for wording in fact) for fact in question["must_include"])
    forbidden = any(contains(answer, term) for term in question["must_not_include"])
    return "correct" if all_facts and not forbidden else "made_up"


def apply_reviews(run_name, rows):
    """Set the final label of every row: the reviewer's if there is one, otherwise the automatic one."""
    reviews = json.loads(REVIEWS.read_text(encoding="utf-8")) if REVIEWS.exists() else {}
    for row in rows:
        review = reviews.get(run_name, {}).get(str(row["id"]), {})
        row["final_label"] = review.get("label", row["auto_label"])
        row["review_note"] = review.get("note", "")
        if row["final_label"] not in LABELS:
            raise ValueError(f"reviews.json: unknown label {row['final_label']!r} for {run_name} {row['id']}")
