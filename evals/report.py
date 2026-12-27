"""Turns saved runs into results/REPORT.md and results/evaluation_sheet.xlsx. Needs no model.

    uv run python -m evals.report baseline labels improved
"""
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from statistics import mean, median

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from evals.scoring import LABELS, RESULTS, REVIEWS, apply_reviews

COLOURS = {"correct": "C6EFCE", "incomplete": "FFEB9C", "refused": "D9E1F2", "made_up": "FFC7CE"}


def load_run(folder, name):
    """Read one saved run and put the reviewer's labels into it."""
    path = folder / f"{name}.json"
    if not path.exists():
        sys.exit(f"No results for {name} in {folder}. First run: uv run python -m evals.run_eval --preset {name}")
    run = json.loads(path.read_text(encoding="utf-8"))
    apply_reviews(name, run["rows"])
    path.write_text(json.dumps(run, indent=2, ensure_ascii=False), encoding="utf-8")

    changed = sum(row["final_label"] != row["auto_label"] for row in run["rows"])
    print(f"{name}: {len(run['rows'])} questions, labels changed by the reviewer: {changed}")
    if REVIEWS.exists() and datetime.fromisoformat(run["finished_at"]).timestamp() > REVIEWS.stat().st_mtime:
        print(f"  WARNING: {name} was run again after reviews.json was written. Check the reviews still fit.")
    return run


def measure(run):
    """Every line of the summary table, as {name: (number, unit, text to show)}."""
    rows = run["rows"]
    easy, hard, absent = ([r for r in rows if r["difficulty"] == d] for d in ("easy", "hard", "not_in_document"))
    answerable = easy + hard
    seconds = [r["seconds"] for r in rows]

    def share(group, field, value):
        if not group:
            return 0, "points", "n/a"
        count = sum(r[field] == value for r in group)
        percent = 100 * count / len(group)
        return percent, "points", f"{count}/{len(group)} ({percent:.0f}%)"

    def amount(number, unit):
        return number, unit, f"{number:.1f} {unit}"

    return {
        "Accuracy, all questions": share(rows, "final_label", "correct"),
        "Accuracy, easy": share(easy, "final_label", "correct"),
        "Accuracy, hard": share(hard, "final_label", "correct"),
        "Accuracy, not in the document": share(absent, "final_label", "correct"),
        "Accuracy by the automatic check alone": share(rows, "auto_label", "correct"),
        "Made up, all questions": share(rows, "final_label", "made_up"),
        "Made up, not in the document": share(absent, "final_label", "made_up"),
        "Incomplete": share(answerable, "final_label", "incomplete"),
        "Wrongly refused": share(answerable, "final_label", "refused"),
        "Retrieval found every page needed": share(answerable, "retrieval_hit", True),
        "Cited a page that holds the answer": share(
            [{**r, "good_citation": bool(set(r["cited_pages"]) & set(r["gold_pages"]))}
             for r in answerable if r["auto_label"] != "refused"], "good_citation", True),
        "Response time, mean": amount(mean(seconds), "s"),
        "Response time, median": amount(median(seconds), "s"),
        "Response time, slowest": amount(max(seconds), "s"),
        "Time to first token, mean": amount(mean(r["first_token_s"] for r in rows), "s"),
        "Cold start (first question, model loading)": amount(run["cold_start_s"], "s"),
        "Peak memory, total": amount(run["memory"]["total_gb"], "GB"),
    }


def summary_table(runs):
    """Header and rows of the before and after table. The change column needs exactly two runs."""
    measures = [measure(run) for run in runs]
    header = ["Measure"] + [run["preset"] for run in runs] + (["Change"] if len(runs) == 2 else [])
    table = []
    for name in measures[0]:
        cells = [m[name] for m in measures]
        row = [name] + [text for _, _, text in cells]
        if len(runs) == 2:
            (before, unit, _), (after, _, _) = cells
            row.append(f"{round(after - before, 1) + 0:+g} {unit}")     # + 0 turns -0.0 into 0
        table.append(row)
    return header, table


def changed_settings(runs):
    """Compare the settings saved with each run and the one before it, so the report can't claim another change."""
    changes = []
    for before, after in zip(runs, runs[1:]):
        old, new = before["settings"], after["settings"]
        changes += [f"{before['preset']} → {after['preset']}: {key} from {old.get(key)} to {new.get(key)}"
                    for key in {**old, **new} if old.get(key) != new.get(key)]
    return changes


def markdown_table(header, rows):
    lines = [header, ["---"] * len(header), *rows]
    return "\n".join("| " + " | ".join(str(cell).replace("|", "\\|") for cell in line) + " |" for line in lines)


def write_markdown(folder, runs, header, table, changes):
    machine, rows = runs[0]["machine"], runs[0]["rows"]
    parts = [
        "# Evaluation report",
        f"{len(rows)} questions, measured on {machine['chip']} with {machine['ram_gb']:g} GB of memory ({machine['os']}).",
        "## Before and after" if len(runs) > 1 else "## Summary",
        markdown_table(header, table),
    ]
    if len(runs) > 1:
        parts += ["## What changed", "\n".join(f"- {c}" for c in changes) or "No setting is different."]

    label_header = ["#", "Difficulty", "Question"]
    for run in runs:
        label_header += [f"{run['preset']}: automatic", f"{run['preset']}: final"]
    label_rows = []
    for same_question in zip(*(run["rows"] for run in runs)):
        first = same_question[0]
        labels = [row[kind] for row in same_question for kind in ("auto_label", "final_label")]
        label_rows.append([first["id"], first["difficulty"], first["question"], *labels])

    parts += [
        "## Question by question",
        markdown_table(label_header, label_rows),
        "## How to read this",
        "\n".join(f"- **{label}**: {meaning}" for label, meaning in LABELS.items()),
        "The automatic label only looks for key facts in the answer and is deliberately harsh. The final label is "
        "the reviewer's where one was given in `evals/reviews.json`, otherwise the automatic one. "
        "Accuracy and made-up rates use the final label.",
        "Page numbers are PDF pages. The number printed on the page itself is one lower.",
        "Peak memory is this Python process plus the model. For the model it takes the larger of what the system "
        "reports for Ollama and what Ollama reports itself, because on Apple Silicon the system can miss GPU memory.",
    ]
    (folder / "REPORT.md").write_text("\n\n".join(parts) + "\n", encoding="utf-8")


def add_sheet(book, title, header, rows, widths):
    sheet = book.create_sheet(title)
    for row in [header, *rows]:
        sheet.append(row)
    for row in sheet.iter_rows():
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            if cell.data_type == "f":       # an answer that starts with "=" is text, not a formula
                cell.data_type = "s"
            if cell.value in COLOURS:
                cell.fill = PatternFill("solid", fgColor=COLOURS[cell.value])
    for cell, width in zip(sheet[1], widths):
        cell.font = Font(bold=True)
        sheet.column_dimensions[cell.column_letter].width = width
    sheet.freeze_panes = "A2"               # keeps the header row in view


def write_excel(folder, runs, header, table, changes):
    book = Workbook()
    book.remove(book.active)
    notes = [[], *(["Changed setting", change] for change in changes), *([k, v] for k, v in LABELS.items())]
    add_sheet(book, "Summary", header, table + notes, [44] + [40] * len(runs) + [16])
    columns = ["#", "Question", "Difficulty", "Gold answer", "Gold pages", "Model answer", "Pages shown",
               "Automatic label", "Final label", "Reviewer note", "Seconds"]
    for run in runs:
        rows = [[r["id"], r["question"], r["difficulty"], r["gold_answer"], ", ".join(map(str, r["gold_pages"])),
                 r["answer"], ", ".join(map(str, r["retrieved_pages"])), r["auto_label"], r["final_label"],
                 r["review_note"], r["seconds"]] for r in run["rows"]]
        add_sheet(book, run["preset"], columns, rows, [6, 40, 16, 40, 11, 60, 14, 12, 12, 40, 10])
    book.save(folder / "evaluation_sheet.xlsx")


def main():
    parser = argparse.ArgumentParser(description="Build the evaluation report from saved runs.")
    parser.add_argument("presets", nargs="+", help="the runs to compare, in order")
    parser.add_argument("--folder", type=Path, default=RESULTS, help="where the runs were saved")
    args = parser.parse_args()
    runs = [load_run(args.folder, name) for name in args.presets]
    asked = [[(row["id"], row["question"]) for row in run["rows"]] for run in runs]
    if any(questions != asked[0] for questions in asked):
        sys.exit("These runs did not use the same questions, so they can't be compared. Run them again.")

    header, table = summary_table(runs)
    changes = changed_settings(runs)
    write_markdown(args.folder, runs, header, table, changes)
    write_excel(args.folder, runs, header, table, changes)
    if len(runs) == 2:
        print(f"settings that differ ({len(changes)}): {'; '.join(changes)}")
    print(f"wrote REPORT.md and evaluation_sheet.xlsx in {args.folder}")


if __name__ == "__main__":
    main()
