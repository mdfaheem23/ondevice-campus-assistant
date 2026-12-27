"""Checks that every passage gets the name of its own course, not of its neighbour."""
import json

from campus_rag.config import CHUNKS
from campus_rag.labels import add_labels

HEADER = "| Course Code | : | {} |\n|---|---|---|\n| Course Title | : | {} |"


def record(page, text, heading=""):
    return {"page": page, "pages": [page], "text": text, "embed_text": f"{heading}\n{text}" if heading else text}


def test_a_title_glued_to_the_course_before_is_cut_off():
    labelled = add_labels([
        record(103, HEADER.format("PC301", "Big Data Lab")),
        record(104, "Run Spark jobs.\n" + HEADER.format("PC303", "IoT"), heading="Course Outcomes:"),
        record(105, "Use an Arduino.", heading="Practicals:"),
    ])
    assert [r["embed_text"].split("\n")[0] for r in labelled] == [
        "[Semester V: PC301 Big Data Lab]", "[Semester V: PC301 Big Data Lab]",
        "[Semester V: PC303 IoT]", "[Semester V: PC303 IoT]"]


def test_a_new_part_of_the_document_forgets_the_last_course():
    labelled = add_labels([record(142, HEADER.format("XXNNN", "Neural Networks")), record(150, "Mentoring.")])
    assert labelled[0]["embed_text"].startswith("[Appendix I, elective courses: Neural Networks]")
    assert labelled[1]["embed_text"].startswith("[Appendix II, student induction program]\n")


def test_labels_lose_no_text():
    plain, labelled = (json.loads((CHUNKS / name).read_text(encoding="utf-8")) for name in ("512.json", "512-labelled.json"))
    letters = lambda records: "".join(c for r in records for c in r["text"] if c.isalnum())
    assert letters(plain) == letters(labelled)
