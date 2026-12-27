"""uv run pytest"""
import json

import pytest

from evals import scoring
from evals.scoring import ROOT, apply_reviews, auto_label, contains

QUESTIONS = ROOT / "evals" / "questions.json"


def question(*facts, forbidden=(), difficulty="easy"):
    return {"difficulty": difficulty, "must_include": list(facts), "must_not_include": list(forbidden)}


@pytest.mark.parametrize("citation", ["[15]", "[p.15]", "[p.14, p.15]", "[1][p. 15]", "(page 15)", "on pages 14–15",
                                      "in passage 15"])
def test_a_number_that_is_only_in_a_citation_does_not_count(citation):
    assert auto_label(question(["15"]), f"It carries 23 credits {citation}.", refused=False) == "made_up"
    assert auto_label(question(["23"]), f"It carries 23 credits {citation}.", refused=False) == "correct"


def test_list_numbers_do_not_count():
    answer = "Choose from:\n1. Computer Vision\n2. Language\n3. Speech"
    assert auto_label(question(["3"]), answer, refused=False) == "made_up"
    assert auto_label(question(["54"]), "54. [1]\nThat is the total.", refused=False) == "correct"


def test_a_number_between_two_citations_is_kept():
    assert auto_label(question(["23"]), "The total [1] is 23 [2].", refused=False) == "correct"


@pytest.mark.parametrize("text, term, found", [
    ("It has 15 credits", "5", False),
    ("It has 5.5 credits", "5", False),
    ("It has 5.5.", "5.5", True),
    ("**Three–week** induction", "three week", True),
    ("1,000 hours", "1000", True),
    ("Course HS102", "102", False),
    ("1.English", "english", True),
])
def test_contains(text, term, found):
    assert contains(text, term) == found


def test_every_fact_is_needed_but_any_wording_will_do():
    q = question(["six", "6"], ["15"])
    assert auto_label(q, "Six courses, 15 credits", refused=False) == "correct"
    assert auto_label(q, "Six courses", refused=False) == "made_up"


def test_a_forbidden_term_fails_the_answer():
    assert auto_label(question(["163"], forbidden=["160"]), "160, or maybe 163", refused=False) == "made_up"


def test_refusing_is_right_only_when_the_answer_is_not_in_the_document():
    absent = question(difficulty="not_in_document")
    assert auto_label(absent, "", refused=True) == "correct"
    assert auto_label(absent, "The fee is 50,000 rupees", refused=False) == "made_up"
    assert auto_label(question(["163"]), "", refused=True) == "refused"


def test_a_review_changes_the_final_label_and_keeps_the_automatic_one(tmp_path, monkeypatch):
    reviews = tmp_path / "reviews.json"
    monkeypatch.setattr(scoring, "REVIEWS", reviews)
    reviews.write_text(json.dumps({"baseline": {"1": {"label": "incomplete", "note": "one course missing"}}}))
    rows = [{"id": 1, "auto_label": "made_up"}, {"id": 2, "auto_label": "correct"}]
    apply_reviews("baseline", rows)
    assert [(r["auto_label"], r["final_label"]) for r in rows] == [("made_up", "incomplete"), ("correct", "correct")]


@pytest.mark.skipif(not QUESTIONS.exists(), reason="questions.json is not written yet")
def test_the_gold_answers_pass_their_own_check():
    """Catches mistakes in the answer key itself."""
    for q in json.loads(QUESTIONS.read_text(encoding="utf-8")):
        if q["difficulty"] != "not_in_document":
            assert q["must_include"] and q["evidence"], f"{q['id']} has no key facts or no evidence"
            assert auto_label(q, q["gold_answer"], refused=False) == "correct", q["id"]
