#!/usr/bin/env python3
"""Validate the manual logical-form review and reproduce its three tables.

Run from any directory; inputs and results-form.md live beside this script.
The original J classes, rather than the proposed revisions, define table rows.
No source files are changed, and no third-party packages are required.
"""

import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parent
CLASSES = (
    "J1-local", "J2-caller", "J3-callee", "J4-type", "J5-shared",
    "J6-context", "J7-structure", "J8-environment", "J9-none",
)
FORMS = (
    "F0-none", "F1-unary", "F2-intra", "F3-cross", "F4-quantified",
    "F5-temporal",
)
EXPECTED_COUNT = 165


def read_jsonl(path):
    rows = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            raise ValueError(f"{path.name}:{number}: unexpected blank line")
        try:
            row = json.loads(line)
        except json.JSONDecodeError as error:
            raise ValueError(f"{path.name}:{number}: invalid JSON: {error}") from error
        if not isinstance(row, dict):
            raise ValueError(f"{path.name}:{number}: expected a JSON object")
        rows.append(row)
    return rows


def unique_by_id(rows, label):
    indexed = {}
    for row in rows:
        site_id = row.get("id")
        if type(site_id) is not int:
            raise ValueError(f"{label}: invalid integer ID {site_id!r}")
        if site_id in indexed:
            raise ValueError(f"{label}: duplicate ID {site_id}")
        indexed[site_id] = row
    return indexed


def load_and_validate():
    originals = [
        row
        for part in range(3)
        for row in read_jsonl(ROOT / f"classified-{part}.jsonl")
        if row.get("is_panic_site") is True
    ]
    reviewed = read_jsonl(ROOT / "form.jsonl")
    if len(originals) != EXPECTED_COUNT or len(reviewed) != EXPECTED_COUNT:
        raise ValueError(
            f"Expected {EXPECTED_COUNT} real sites and review lines; "
            f"found {len(originals)} original sites and {len(reviewed)} reviews"
        )
    source = unique_by_id(originals, "classified inputs")
    target = unique_by_id(reviewed, "form.jsonl")
    if source.keys() != target.keys():
        raise ValueError(
            f"ID coverage differs: missing={sorted(source.keys() - target.keys())}, "
            f"extra={sorted(target.keys() - source.keys())}"
        )

    required = {
        "id", "file", "line", "class", "form", "qf_local", "note", "agree_class",
    }
    for row in reviewed:
        site_id = row["id"]
        if not required <= row.keys() or row.keys() - required - {"your_class"}:
            raise ValueError(f"ID {site_id}: incorrect review fields")
        for field in ("file", "line", "class"):
            if row[field] != source[site_id][field]:
                raise ValueError(f"ID {site_id}: original {field} was changed")
        if row["class"] not in CLASSES or row["form"] not in FORMS:
            raise ValueError(f"ID {site_id}: invalid class or form")
        if type(row["line"]) is not int or row["line"] < 1:
            raise ValueError(f"ID {site_id}: invalid source line")
        if type(row["qf_local"]) is not bool or type(row["agree_class"]) is not bool:
            raise ValueError(f"ID {site_id}: verdicts must be JSON booleans")
        note = row["note"]
        if not isinstance(note, str) or not note.strip() or len(note.split()) > 25:
            raise ValueError(f"ID {site_id}: note must contain 1 to 25 words")
        if row["agree_class"]:
            if "your_class" in row:
                raise ValueError(f"ID {site_id}: agreeing review has your_class")
        elif row.get("your_class") not in CLASSES or row["your_class"] == row["class"]:
            raise ValueError(f"ID {site_id}: disagreement needs a different valid your_class")
        if row["form"] == "F0-none" and row["qf_local"]:
            raise ValueError(f"ID {site_id}: F0 cannot have a sufficient local refinement")
    return reviewed


def markdown_table(headers, rows):
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    lines.extend("| " + " | ".join(map(str, row)) + " |" for row in rows)
    return "\n".join(lines)


def percentage(count, total):
    return f"{100 * count / total:.1f}%" if total else "n/a"


def render_results(rows):
    total = len(rows)
    cross = Counter((row["class"], row["form"]) for row in rows)
    class_counts = Counter(row["class"] for row in rows)
    form_counts = Counter(row["form"] for row in rows)
    qf_counts = Counter(row["class"] for row in rows if row["qf_local"])
    qf_total = sum(qf_counts.values())
    agreed = sum(row["agree_class"] for row in rows)
    confusion = Counter(
        (row["class"], row["your_class"])
        for row in rows if not row["agree_class"]
    )

    cross_rows = [
        [cls[:2], *(cross[cls, form] for form in FORMS), class_counts[cls]]
        for cls in CLASSES
    ]
    cross_rows.append(["Total", *(form_counts[form] for form in FORMS), total])
    qf_rows = [
        [cls[:2], qf_counts[cls], class_counts[cls], percentage(qf_counts[cls], class_counts[cls])]
        for cls in CLASSES
    ]
    qf_rows.append(["Overall", qf_total, total, percentage(qf_total, total)])
    confusion_rows = [
        [old[:2], new[:2], count]
        for (old, new), count in sorted(confusion.items())
    ]
    confusion_rows.append(["Total disagreements", "", total - agreed])

    return "\n\n".join([
        "Counts use the original J classes; proposed revisions do not move table rows.",
        "**Class × logical form** (F0 none; F1 unary; F2 intra; F3 cross; F4 quantified; F5 temporal)",
        markdown_table(["Class", *(form[:2] for form in FORMS), "Total"], cross_rows),
        "**Local quantifier-free refinements**",
        markdown_table(["Class", "qf_local = true", "Sites", "Percent"], qf_rows),
        f"**Class agreement:** {agreed}/{total} ({percentage(agreed, total)}). "
        "Confusion pairs below include disagreements only.",
        markdown_table(["Existing", "Proposed", "Count"], confusion_rows),
    ]) + "\n"


def main():
    rows = load_and_validate()
    result = render_results(rows)
    (ROOT / "results-form.md").write_text(result, encoding="utf-8")
    print(result, end="")


if __name__ == "__main__":
    main()
