"""Gives every passage the name of the course and semester it belongs to.

A syllabus names its course once, in a small table at the top. Cut into passages, only one
of them keeps that name, and the chunker even glues the table to the end of the course
before it. A passage such as "The course has 28 lectures" then no longer says which course.
"""
import re

# First printed page of each part, from the document's own contents page (printed page 10).
SECTIONS = [(14, "Programme structure"), (22, "Semester-wise structure"), (28, "Semester I"), (50, "Semester II"),
            (72, "Semester III"), (86, "Semester IV"), (100, "Semester V"), (110, "Semester VI"),
            (118, "Semester VII"), (122, "Semester VIII"), (126, "Appendix I, elective courses"),
            (144, "Appendix II, student induction program")]

# The one course that starts without a course table, by its first PDF page.
NO_TABLE = {64: "HSMC (H-102) Universal Human Values-II"}

COURSE_TABLE = re.compile(r"(?=\| *Course Code +\| *: *\|)")
CODE = re.compile(r"\| *Course Code +\| *: *\| *([^|\n]+?) *\|")
TITLE = re.compile(r"\| *Course Title +\| *: *\| *([^|\n]+?) *\|")


def section_of(page):
    names = [name for first, name in SECTIONS if first <= page - 1]     # printed page = PDF page - 1
    return names[-1] if names else "Front matter"


def add_labels(records):
    """Records must be in reading order. Returns new records whose embed_text starts with a label."""
    labelled, section, course = [], None, ""
    for record in records:
        headings = record["embed_text"][:-len(record["text"])].strip()
        # Cut before every course table, so the end of one course and the start of the next are separate.
        for number, part in enumerate(COURSE_TABLE.split(record["text"])):
            if not re.search(r"\w", part):
                continue
            starts_course = CODE.match(part)
            page = record["pages"][-1] if starts_course else record["page"]
            if section_of(page) != section:
                section, course = section_of(page), ""
            course = NO_TABLE.get(page, course)
            if starts_course:
                code, title = starts_course.group(1), TITLE.search(part).group(1)
                course = title if code == "XXNNN" else f"{code} {title}"     # XXNNN means "no code yet"
            label = f"[{section}: {course}]" if course else f"[{section}]"
            above = "" if number else headings       # the headings belong to the first part only
            labelled.append({"page": page, "pages": [p for p in record["pages"] if p >= page], "text": part.strip(),
                             "embed_text": "\n".join(t for t in (label, above, part.strip()) if t)})
    return labelled
